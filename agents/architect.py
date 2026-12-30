"""ArchitectAgent: che cosa si dice, quando, e con quali tre aperture.

Legge prima growth/learnings.md: senza, si ferma. Poi controlla script e calendario, sposta gli argomenti nella finestra
in cui se ne parla, sceglie gli hook da provare e scrive growth/scripts/BRIEF.md. Con ANTHROPIC_MODEL scrive anche gli script.
"""
from __future__ import annotations

import math
import re
from collections import Counter
from datetime import timedelta

from agents import scout, writer
from agents.base import Agent, Context, Kpi, Result
from growth.analytics import compare_median
from pipelines import build_calendar, launch, next_tests, validate
from pipelines import common as c
from pipelines.build_calendar import LEAD_DAYS
from pipelines.topics import Topics, in_play

AHEAD_DAYS = 10  # quanti giorni avanti deve arrivare sempre il calendario
BRIEF_DAYS = 7  # una settimana di script
SECTIONS = {"fare": "## Da ripetere", "evitare": "## Da non rifare"}


# --- memoria ----------------------------------------------------------------------

def lessons() -> dict:
    """{"fare": [...], "evitare": [...], "verdetti": [...]} da growth/learnings.md."""
    path = c.P.growth / "learnings.md"
    if not path.exists():
        raise FileNotFoundError(f"manca {c.rel(path)}: senza sapere che cosa ha funzionato non si crea niente")
    text = path.read_text(encoding="utf-8")

    def bullets(block: str) -> list:
        return [line[2:].strip() for line in block.splitlines() if line.startswith("- ")]

    out = {}
    for key, title in SECTIONS.items():
        if title not in text:
            raise ValueError(f"{c.rel(path)}: manca la sezione «{title[3:]}»")
        out[key] = bullets(text.split(title, 1)[1].split("\n## ", 1)[0])
    out["verdetti"] = bullets(text.split("<!-- AUTO:verdetti -->", 1)[-1]) if "<!-- AUTO:verdetti -->" in text else []
    return out


# --- calendario ----------------------------------------------------------------------

def check_scripts(say) -> int:
    """Quanti script non passano la validazione."""
    broken = {}
    for sid, script in c.load_scripts().items():
        report = validate.check_script(script)
        if not report.ok:
            broken[sid] = report.errors[0]
    for sid, error in broken.items():
        say(f"  {sid}: {error}")
    return len(broken)


def lengthen() -> tuple:
    """Tiene il calendario pieno per i prossimi giorni. Un format che finisce gli argomenti continua con i seguiti dei suoi video andati
    meglio; finché non ci sono numeri, i suoi slot vanno a chi ne ha ancora. Ritorna (date aggiunte, seguiti creati)."""
    today, added, sequels = c.now().date(), [], []
    since = (today + timedelta(days=LEAD_DAYS)).isoformat()
    while not covered(today + timedelta(days=AHEAD_DAYS)):
        new = build_calendar.extend(since, swap=False)
        if not new:
            made = [] if sequels else add_sequels()  # una volta per giro
            new = [] if made else build_calendar.extend(since)
            if not made and not new:
                break
            sequels += made
        added += new
    return added, sequels


def add_sequels() -> list:
    """Seguiti dei video più forti, finché ogni format vivo ha argomenti per una settimana. Serve qualche numero vero: senza, non si sa di quali."""
    rows, registry = compare_median.prepare("REAL")[0], build_calendar.load_registry()
    topics = Topics([{"days": c.calendar_days()}], rows, registry)
    live = [f for f in next_tests.alive(registry) if topics.sources[f]] if rows else []
    week = math.ceil(BRIEF_DAYS * build_calendar.pace() / len(live)) if live else 0
    made = [topics.sequel(fmt) for fmt in live for _ in range(week - len(topics.free[fmt]))]
    topics.save()
    return made


def covered(day) -> bool:
    days = c.calendar_days()
    return bool(days) and days[-1]["date"] >= day.isoformat()


def current_calendars() -> dict:
    month = c.now().strftime("%Y-%m")
    return {path: c.read_json(path) for path in c.calendar_files() if path.stem >= month}


def check_calendars(say) -> int:
    """Errori nei mesi da oggi in poi, dopo aver allineato titoli, stato e sondaggi agli script di adesso."""
    scripts, backlog, wrong = c.load_scripts(), c.load_backlog(), 0
    for path, calendar in current_calendars().items():
        if build_calendar.align(calendar, scripts):
            c.write_json(path, calendar)
        errors = build_calendar.check(calendar, scripts, backlog)
        for text in errors:
            say(f"  {path.stem}: {text}")
        wrong += len(errors)
    return wrong


def open_slots(calendars: dict, first_day: str) -> list:
    """[(giorno, slot)] ancora da scrivere, in ordine di uscita."""
    return [(day, slot) for calendar in calendars.values() for day in calendar["days"] if day["date"] >= first_day for slot in day["slots"] if slot["status"] == "TO_WRITE"]


def assign(slots: list, events: list, score: dict, busy: set) -> dict:
    """{posizione: argomento} per gli slot di un solo format.

    Prima gli argomenti legati a un evento, dal più stretto di tempi, nello slot più vicino alla data; poi gli altri, dal segnale
    più forte. A parità di segnale l'ordine resta quello di prima, quindi rifare il calcolo non sposta niente."""
    out, topics = {}, [slot["content_id"] for _, slot in slots]
    for event in sorted(events, key=lambda e: (c.parse_day(e["last"]) - c.parse_day(e["first"]), e["date"])):
        target = c.parse_day(event["date"])
        for topic in event["topics"]:
            if topic in busy or topic in out.values():
                continue
            free = [i for i, (day, _) in enumerate(slots) if i not in out and event["first"] <= day["date"] <= event["last"]]
            if free:
                out[min(free, key=lambda i: (abs(c.parse_day(slots[i][0]["date"]) - target), i))] = topic
    rest = sorted((t for t in topics if t not in out.values()), key=lambda t: (-score.get(t, 0), topics.index(t)))
    for i in range(len(slots)):
        if i not in out:
            out[i] = rest.pop(0)
    return out


def place_topics(evidence: dict, say) -> int:
    """Sposta gli argomenti non ancora scritti. Slot, orari e rotazione degli hook non cambiano."""
    scripts, backlog, plan, registry = c.load_scripts(), c.load_backlog(), build_calendar.load_plan(), build_calendar.load_registry()
    first = (c.now().date() + timedelta(days=LEAD_DAYS)).isoformat()
    calendars = current_calendars()
    slots, events = open_slots(calendars, first), scout.next_events(days=70)
    placed = {s["content_id"] for d in c.calendar_days() for s in d["slots"] if s.get("content_id")}
    fixed = placed - {slot["content_id"] for _, slot in slots}
    score = {ident: min(evidence.get(ident, 0), 3) + 2 * bool(topic.get("from_comment")) for ident, topic in backlog.items()}
    moved = 0
    for fmt in c.FORMATS:
        mine = [(day, slot) for day, slot in slots if slot["format"] == fmt]
        wanted = [{**e, "topics": [t for t in e["topics"] if t[:2] == fmt and t in backlog and in_play(backlog[t], registry)]} for e in events]
        for i, topic in assign(mine, wanted, score, fixed | set(scripts)).items():
            day, slot = mine[i]
            if slot["content_id"] == topic:
                continue
            kept = {k: slot[k] for k in ("scale", "reallocated_from") if k in slot}
            build_calendar.put(day, slot, {**build_calendar.make_slot(slot["slot"], topic, slot["order"], day["date"], plan, registry, scripts, backlog), **kept}, plan, scripts, backlog)
            moved += 1
    if moved:
        for path, calendar in calendars.items():
            c.write_json(path, calendar)
    return moved


def covered_events(events: list) -> list:
    """Eventi che hanno almeno un nostro video in calendario dentro la loro finestra."""
    when = {s["content_id"]: d["date"] for d in c.calendar_days() for s in d["slots"] if s.get("content_id")}
    return [e for e in events if any(e["first"] <= when.get(t, "") <= e["last"] for t in e["topics"])]


def days_ready() -> int:
    """Giorni di fila, dal primo in calendario da oggi, in cui ogni slot ha già il suo script."""
    today, count = c.now().date().isoformat(), 0
    for day in (d for d in c.calendar_days() if d["date"] >= today):
        if any(s["status"] == "TO_WRITE" for s in day["slots"]):
            break
        count += 1
    return count


# --- Hook Lab ----------------------------------------------------------------------------

def usable_patterns() -> dict:
    """Le aperture che si possono scrivere oggi. COMMENTO_IN_FACCIA legge un commento vero: finché non ce ne sono, resta fuori."""
    book = {p["id"]: p for p in c.read_json(c.P.intel / "hook_patterns.json")["patterns"]}
    ideas = c.read_json(c.P.comment_ideas) if c.P.comment_ideas.exists() else {}
    if ideas.get("dataset") != "REAL" or not ideas.get("ideas"):
        book.pop("COMMENTO_IN_FACCIA", None)
    return book


def choose_patterns(fmt: str, used: Counter) -> list:
    """Tre aperture diverse: le due che rendono di più e quella provata meno. `used` conta le scelte già fatte."""
    book = {k: p for k, p in usable_patterns().items() if validate.ONLY_IN.get(k, fmt) == fmt}
    path = c.P.growth / "library" / "hooks.json"
    known = c.read_json(path)["patterns"] if path.exists() else {}
    total = sum(used[k] for k in book) + 1

    def promise(ident: str) -> float:
        seen = known.get(ident, {})
        posts, strength = seen.get("posts", 0), seen.get("strength") or 1.0
        shrunk = (posts * strength + 6) / (posts + 6)  # sei post immaginari nella media: tre colpi fortunati non bastano
        return shrunk + 0.15 * math.sqrt(math.log(total + 1) / (used[ident] + 1))

    def group(ident: str) -> tuple:
        """Prima le aperture nate per questo format, poi quelle in prestito; le bocciate tornano solo se non resta altro."""
        return known.get(ident, {}).get("status") == "BOCCIATO", fmt not in book[ident]["best_for"]

    order = list(book)
    best = sorted(book, key=lambda k: (group(k), -promise(k), order.index(k)))
    rare = min((k for k in order if k not in best[:2]), key=lambda k: (group(k), used[k], order.index(k)))
    chosen = [*best[:2], rare]
    used.update(chosen)
    return chosen


# --- brief -----------------------------------------------------------------------------------

def assignments() -> list:
    """Gli script da scrivere, in ordine di uscita: argomento, evento, aperture da provare, prova della settimana."""
    backlog, scripts, registry = c.load_backlog(), c.load_scripts(), build_calendar.load_registry()
    used = {f: Counter(h["pattern"] for s in scripts.values() if s["format"] == f for h in s["hooks"].values()) for f in c.FORMATS}
    tests, out = {t["id"]: t for t in registry["tests"]}, []
    for day, slot in open_slots(current_calendars(), c.now().date().isoformat())[: BRIEF_DAYS * build_calendar.pace()]:
        topic = backlog[slot["content_id"]]
        event = next((e for e in scout.next_events(days=70) if topic["id"] in e["topics"] and e["first"] <= day["date"] <= e["last"]), None)
        out.append({"day": day["date"], "slot": slot["slot"], "topic": topic, "event": event, "patterns": choose_patterns(topic["format"], used[topic["format"]]), "test": tests.get(slot["test_id"])})
    return out


def brief(rows: list, memory: dict) -> str:
    """Tutto quello che serve a scrivere la prossima settimana, una persona o un modello."""
    book = c.read_json(c.P.growth / "library" / "structures.json")["formats"]
    patterns = {p["id"]: p for p in c.read_json(c.P.intel / "hook_patterns.json")["patterns"]}
    out = [
        "# Brief dei prossimi script", "",
        "Lo riscrive l'Architetto a ogni ciclo. Ogni script va in `growth/scripts/ID.json`, sul modello di uno dello stesso format; poi `python3 -m pipelines.validate ID`. Ogni cifra ha una fonte aperta e controllata, oppure un calcolo in `data.checks`.", "",
        "## Prima di scrivere", "", "**Da ripetere**", "", *(f"- {x}" for x in memory["fare"]), "", "**Da non rifare**", "", *(f"- {x}" for x in memory["evitare"]), "",
    ]  # fmt: skip
    if memory["verdetti"]:
        out += ["**Che cosa dicono i nostri numeri**", "", *(f"- {x}" for x in memory["verdetti"]), ""]
    out += ["## Ossature", ""]
    for fmt in dict.fromkeys(r["topic"]["format"] for r in rows):
        shape = book[fmt]
        beats = ", ".join(f"{b['role']} {c.num_it(b['seconds'][0], 1)}-{c.num_it(b['seconds'][1], 1)} s" + (f" (da {b['times'][0]} a {b['times'][1]})" if b["times"] != [1, 1] else "") for b in shape["beats"])
        out += [f"**{fmt}, {shape['name']}** ({shape['video_seconds'][0]}-{shape['video_seconds'][1]} s): {beats}. {shape['promise']}", ""]
    for r in rows:
        topic, date = r["topic"], c.parse_day(r["day"])
        out += [f"## {topic['id']}: {topic['title']}", "", f"Esce {c.WEEKDAYS[date.weekday()]} {c.date_it(date)}, slot {r['slot']}."]
        if r["event"]:
            out.append(f"**Perché adesso:** {r['event']['title']}. {r['event']['why']}")
        out += [f"**Angolo:** {topic['angle']}", f"**Dati da trovare:** {topic['data_needed']}"]
        for key, ident in zip(c.HOOKS, r["patterns"]):
            p = patterns[ident]
            out.append(f"**Hook {key}, {ident}:** {p['template']} Primo fotogramma: {p['first_frame'][:1].lower() + p['first_frame'][1:]}")
        out += [f"**Spunto per l'hook:** «{topic['hook_seed']}»", f"**Domanda finale:** «{topic['comment_question']}» **Da mandare a:** {topic['send_to']}"]
        if r["test"]:
            out.append(f"**Prova della settimana, {r['test']['id']}:** {r['test']['change']}")
        out.append("")
    if not rows:
        out += ["Niente da scrivere: il calendario è coperto.", ""]
    return re.sub(r"(\*\*[^\n]+)\n(?=\*\*)", r"\1\n\n", "\n".join(out)).rstrip() + "\n"


# --- giro --------------------------------------------------------------------------------------

def run(ctx: Context) -> Result:
    memory, say = lessons(), ctx.say
    radar = c.read_json(scout.radar_path()) if scout.radar_path().exists() else {"topics": {}}
    broken = check_scripts(say)
    added, sequels = lengthen()
    moved = place_topics(radar["topics"], say)
    rows, human, written = assignments(), [], []
    if writer.enabled() and rows:
        written = writer.write_next(rows, memory, say)
        if written:
            moved_now = [r for r in rows if r["topic"]["id"] not in written]
            rows = moved_now
    wrong = check_calendars(say)
    c.write_text(c.P.scripts / "BRIEF.md", brief(rows, memory))
    scripts, ready, events = c.load_scripts(), days_ready(), scout.next_events()
    done = [f"letti {len(memory['fare'])} consigli da ripetere e {len(memory['evitare'])} errori da non rifare", f"{len(scripts) - broken} script validi su {len(scripts)}, {wrong} errori in calendario"]
    if added:
        done.append(f"calendario allungato di {len(added)} giorni, fino {c.date_it(c.parse_day(added[-1]), prep='al')}")
    if sequels:
        done.append(f"argomenti finiti: nel catalogo {len(sequels)} seguiti dei video andati meglio")
    if moved:
        done.append(f"{moved} slot riordinati per uscire quando se ne parla")
    if written:
        done.append(f"scritti {', '.join(written)}")
    done.append(f"brief per {len(rows)} script in {c.rel(c.P.scripts / 'BRIEF.md')}")
    week = (c.now().date() + timedelta(days=7)).isoformat()
    urgent = [r["topic"]["id"] for r in rows if r["day"] <= week]
    if urgent and not launch.overdue():
        human.append(f"Script che escono entro 7 giorni e non esistono ancora: {', '.join(urgent)}. Il brief è pronto in {c.rel(c.P.scripts / 'BRIEF.md')}")
    if not covered(c.now().date() + timedelta(days=AHEAD_DAYS)):
        human.append(f"Il calendario finisce {c.date_it(c.parse_day(c.calendar_days()[-1]['date']), prep='il')}: per andare avanti servono argomenti nuovi in {c.rel(c.P.backlog)}")
    recent = {h["pattern"] for s in scripts.values() for h in s["hooks"].values()}
    all_patterns = c.read_json(c.P.intel / "hook_patterns.json")["patterns"]
    kpis = [
        Kpi("giorni di fila con tutti gli script pronti", ready, 7),
        Kpi("script validi", (len(scripts) - broken) / max(len(scripts), 1), 1.0, "%"),
        Kpi("aperture diverse in prova", len(recent), min(5, len(all_patterns))),
        Kpi("eventi vicini con un video nella finestra giusta", len(covered_events(events)) / max(len(events), 1), 0.8, "%"),
    ]
    return Result(kpis, done, human, {"to_write": [r["topic"]["id"] for r in rows], "errors": broken + wrong})


AGENT = Agent(
    "architect", "ArchitectAgent", "Decide che cosa si dice e quando, e quali tre aperture si provano.",
    ("learnings.md", "market_intel/radar.md", "scripts/backlog.json", "library/structures.json", "library/hooks.json"), ("calendar/", "scripts/BRIEF.md", "scripts/ con ANTHROPIC_MODEL"), run,
)  # fmt: skip
