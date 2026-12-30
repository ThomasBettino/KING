"""Calendario del mese da growth/calendar/plan.json, script, backlog e registro dei test.

    python3 -m pipelines.build_calendar --mese 2027-01          controlla quello esistente
    python3 -m pipelines.build_calendar --mese 2027-02 --scrivi  genera il file
    python3 -m pipelines.build_calendar --ritmo 1               un video al giorno invece di due, da dopodomani

Ogni contenuto esce su tre piattaforme con tre hook diversi (A, B, C a rotazione):
in tre contenuti ogni variante è passata su ogni piattaforma, quindi il confronto è pulito.
"""
from __future__ import annotations

import argparse
import calendar as cal
import sys
from collections import defaultdict
from datetime import date, timedelta
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from pipelines import common as c
from pipelines.topics import in_play, live_formats

MIN_GAP_HOURS = 3.5  # fra due post sulla stessa piattaforma
LEAD_DAYS = 2  # sotto, non c'è il tempo di scrivere, controllare e montare
TEST_VIDEOS = 12  # quanti ne escono durante una prova, fra i tre format: quattro per ognuno


def load_plan() -> dict:
    return c.read_json(c.P.calendar / "plan.json")


def load_registry() -> dict:
    return c.read_json(c.P.registry)


def pace(plan: dict | None = None) -> int:
    """Video diversi al giorno."""
    return (plan or load_plan()).get("videos_per_day", 2)


def formats_of(day: date, plan: dict) -> list:
    """Quali format escono quel giorno, a rotazione."""
    turn, flat = day.toordinal(), sum(plan["rotation"], [])
    return plan["rotation"][turn % len(plan["rotation"])] if pace(plan) == 2 else [flat[turn % len(flat)]]


def hook_for(order: int, platform: str) -> str:
    return c.HOOKS[(order + c.PLATFORMS.index(platform)) % 3]


def test_for(registry: dict, fmt: str, day: str) -> str | None:
    """La prova di quel giorno. Quando un format ha appena cambiato nicchia può essercene ancora una della vecchia: vince la nuova."""
    found = [t for t in registry["tests"] if t["format"] == fmt and t["from"] <= day <= t["to"]]
    return min(found, key=lambda t: t["niche"] != registry["formats"][fmt]["niche"])["id"] if found else None


def make_slot(n: int, content: str, order: int, day: str, plan: dict, registry: dict, scripts: dict, backlog: dict) -> dict:
    info = c.content_info(content, scripts, backlog)
    slot = {
        "slot": n,
        "content_id": content,
        "format": info["format"],
        "niche": info["niche"],
        "title": info["title"],
        "status": "SCRIPTED" if content in scripts else "TO_WRITE",
        "test_id": test_for(registry, info["format"], day),
        "order": order,
        "posts": {},
    }
    for platform in c.PLATFORMS:
        post = {"time": plan["times"][platform][n - 1], "hook": hook_for(order, platform)}
        swap = plan.get("replace_on", {}).get(content, {}).get(platform)
        if swap:
            post["content_id"] = swap
        slot["posts"][platform] = post
    return slot


def make_stories(day: date, slots: list, plan: dict, scripts: dict, backlog: dict) -> list:
    """Teaser del primo Reel, sondaggio sul secondo, domanda che alimenta le idee."""
    first, second = slots[0], slots[1] if len(slots) > 1 else slots[0]
    poll = c.content_info(second["content_id"], scripts, backlog)["poll"]
    ask = plan["question_stories"][day.toordinal() % len(plan["question_stories"])]
    times = plan["story_times"]
    return [
        {"type": "teaser", "time": times["teaser"], "content_id": first["content_id"], "hook": first["posts"]["instagram"]["hook"]},
        {"type": "poll", "time": times["poll"], "content_id": second["content_id"], **poll},
        {"type": "question", "time": times["question"], "content_id": first["content_id"], **ask},
    ]


def make_day(day: date, slots: list, plan: dict, scripts: dict, backlog: dict) -> dict:
    """Una giornata: i video, le storie, la nota se quel contenuto esce proprio lì, lo slot in più per il format che va in SCALE."""
    key, stories = day.isoformat(), make_stories(day, slots, plan, scripts, backlog)
    if key >= c.load_thresholds()["output"]["scale_from"] and len(slots) == 2:
        extra = {"slot": 3, "status": "CONDITIONAL", "condition": "si attiva da solo quando un format passa a SCALE", "times": {p: plan["times"][p][2] for p in c.PLATFORMS}, "posts": {}}
        slots = [*slots, extra]
    out, note = {"date": key, "weekday": c.WEEKDAYS[day.weekday()], "slots": slots, "stories": stories}, plan["why"].get(key)
    if note and note["content_id"] in [s.get("content_id") for s in slots]:
        out["why"] = note["text"]
    return out


def put(day: dict, old: dict, new: dict, plan: dict, scripts: dict, backlog: dict) -> None:
    """Cambia uno slot, e con lui le storie e la nota della giornata, che parlano di quello che esce."""
    day["slots"][day["slots"].index(old)] = new
    shown = [s for s in day["slots"] if s.get("content_id")]
    day["stories"], note = make_stories(c.parse_day(day["date"]), shown, plan, scripts, backlog), plan["why"].get(day["date"])
    day.pop("why", None)
    if note and note["content_id"] in [s["content_id"] for s in shown]:
        day["why"] = note["text"]


def retest(calendars, registry: dict, after: str) -> None:
    """Scrive in ogni slot dopo quel giorno di quale prova fa parte: le prove nuove nascono quando il calendario c'è già."""
    for slot, day in [(s, d) for calendar in calendars for d in calendar["days"] if d["date"] > after for s in d["slots"] if s.get("content_id")]:
        slot["test_id"] = test_for(registry, slot["format"], day["date"])


def stretch(registry: dict, since: date, days: int) -> None:
    """Rimette in fila le prove non ancora cominciate, lunghe `days` giorni: con meno video al giorno serve più tempo per averne quattro."""
    for fmt in registry["formats"]:
        mine = sorted((t for t in registry["tests"] if t["format"] == fmt), key=lambda t: t["from"])
        waiting = [t for t in mine if t["status"] == "PLANNED" and t["from"] >= since.isoformat()]
        start = max([since, *(c.parse_day(t["to"]) + timedelta(days=1) for t in mine if t not in waiting)])
        for test in waiting:
            end = start + timedelta(days=days - 1)
            test.update({"from": start.isoformat(), "to": end.isoformat(), "readout": (end + timedelta(days=3)).isoformat()})
            start = end + timedelta(days=1)


def redate(entry: dict, day: date, plan: dict, registry: dict, scripts: dict, backlog: dict) -> dict:
    """La stessa giornata in un'altra data: contenuti e rotazione degli hook restano, prove e storie sono quelle del giorno nuovo."""
    slots = [s for s in entry["slots"] if s.get("content_id")]
    return make_day(day, [make_slot(s["slot"], s["content_id"], s["order"], day.isoformat(), plan, registry, scripts, backlog) for s in slots], plan, scripts, backlog)


def used_before(month: str) -> dict:
    """Contenuti già in calendario nei mesi precedenti, per non ripeterli."""
    return {slot["content_id"]: slot["order"] for day in c.calendar_days() if day["date"][:7] < month for slot in day["slots"] if slot.get("content_id")}


def written_days(month: str) -> dict:
    """{data: giorno} dei giorni che nel calendario esistente hanno già uno script: rifare il mese non li tocca."""
    path = c.P.calendar / f"{month}.json"
    days = c.read_json(path)["days"] if path.exists() else []
    return {d["date"]: d for d in days if any(s["status"] not in ("TO_WRITE", "CONDITIONAL") for s in d["slots"])}


def bounds(month: str) -> tuple:
    """Primo e ultimo giorno del mese che il piano può usare: prima del giorno 1 non esce niente."""
    year, number = map(int, month.split("-"))
    return max(date(year, number, 1), c.parse_day(c.day_one())), date(year, number, cal.monthrange(year, number)[1])


def month_file(month: str, days: list, plan: dict) -> dict:
    return {"schema_version": "2026.1", "month": month, "timezone": plan["timezone"], "generated_by": "pipelines/build_calendar.py", "platform_adaptation": plan["platform_adaptation"], "days": days}


def save(days: list, plan: dict) -> None:
    """Divide le giornate nei file dei mesi e toglie i mesi rimasti vuoti."""
    months = defaultdict(list)
    for day in days:
        months[day["date"][:7]].append(day)
    for month, mine in months.items():
        c.write_json(c.P.calendar / f"{month}.json", month_file(month, mine, plan))
    for path in c.calendar_files():
        if path.stem not in months:
            path.unlink()


def build(month: str, plan: dict, registry: dict, scripts: dict, backlog: dict, kept: dict | None = None, since: str = "", first_up: tuple = (), swap: bool = True) -> dict:
    """Il mese, dal giorno 1 fin dove arrivano gli argomenti. `kept` sono le giornate da non toccare, di solito quelle con uno script
    già scritto; le altre nascono solo da `since` in poi. `first_up` sono gli argomenti da usare per primi. Lo slot di un format che ha
    finito gli argomenti va a un altro; con `swap` a False il calendario si ferma lì, così il format può avere prima i suoi seguiti."""
    live = live_formats(registry)
    if not live:
        raise ValueError("tutti i format sono DEPRECATED: scegliere la prossima nicchia in niche_matrix.md")
    past, kept = used_before(month), written_days(month) if kept is None else kept
    placed = {**past, **{s["content_id"]: s["order"] for d in kept.values() for s in d["slots"] if s.get("content_id")}}
    taken = {*placed, *sum(plan["fixed"].values(), [])}
    topics = dict.fromkeys([*first_up, *scripts, *backlog])  # chi ha già uno script resta anche nel catalogo: una volta sola
    queue = {f: [i for i in topics if i.startswith(f) and not i.endswith("T") and i not in taken and in_play(c.content_info(i, scripts, backlog), registry)] for f in c.FORMATS}
    order = {f: max([o for i, o in past.items() if i.startswith(f)], default=-1) + 1 for f in c.FORMATS}
    days, (first, last) = [], bounds(month)
    for day in c.day_range(first, (last - first).days + 1):
        key = day.isoformat()
        if key in kept:
            days.append(kept[key])
            order.update({s["format"]: s["order"] + 1 for s in kept[key]["slots"] if s.get("content_id")})
            continue
        if key < since:
            continue
        chosen = plan["fixed"].get(key)
        if not chosen:
            chosen = []
            for fmt in formats_of(day, plan):
                options = [fmt] if fmt in live and queue[fmt] else sorted((f for f in live if queue[f] and (swap or fmt not in live)), key=lambda f: -len(queue[f]))
                if options:
                    chosen.append(queue[options[0]].pop(0))
        if len(chosen) < pace(plan):
            if days and not any(k > key for k in kept):
                break  # il resto del mese arriva con i prossimi argomenti: vedi extend()
            raise ValueError(f"{key}: argomenti finiti, aggiungerne in growth/scripts/backlog.json")
        slots = []
        for i, content in enumerate(chosen, 1):
            slots.append(make_slot(i, content, order[content[:2]], key, plan, registry, scripts, backlog))
            order[content[:2]] += 1
        days.append(make_day(day, slots, plan, scripts, backlog))
    if not days:
        raise ValueError(f"{month}: niente da mettere in calendario, il piano comincia {c.date_it(first, True, 'il')}")
    return month_file(month, days, plan)


def extend(since: str, swap: bool = True) -> list:
    """Allunga il calendario: finisce il mese rimasto a metà, oppure comincia il prossimo. Ritorna le date aggiunte, nessuna se mancano argomenti."""
    days = c.calendar_days()
    start = max(since, (c.parse_day(days[-1]["date"]) + timedelta(days=1)).isoformat() if days else since)
    month = start[:7]
    kept = {d["date"]: d for d in days if d["date"][:7] == month}
    try:
        data = build(month, load_plan(), load_registry(), c.load_scripts(), c.load_backlog(), kept, start, swap=swap)
    except ValueError:
        return []
    added = [d["date"] for d in data["days"] if d["date"] not in kept]
    if added:
        c.write_json(c.P.calendar / f"{month}.json", data)
    return added


def set_pace(videos: int) -> str:
    """Da dopodomani escono `videos` video al giorno. Gli script già pronti vanno avanti per primi, nell'ordine di prima. Ritorna il primo giorno nuovo."""
    plan, registry, scripts, backlog = {**load_plan(), "videos_per_day": videos}, load_registry(), c.load_scripts(), c.load_backlog()
    days, since = c.calendar_days(), max(c.now().date() + timedelta(days=LEAD_DAYS), c.parse_day(c.day_one()))
    plan["fixed"] = {day: contents for day, contents in plan["fixed"].items() if day < since.isoformat()}  # scelti a due per giorno: da lì in poi decide la rotazione
    stretch(registry, since, TEST_VIDEOS // videos)
    done, ahead = [d for d in days if d["date"] < since.isoformat()], [s for d in days if d["date"] >= since.isoformat() for s in d["slots"] if s.get("content_id")]
    first_up = [s["content_id"] for s in sorted(ahead, key=lambda s: s["status"] != "SCRIPTED")]
    for month in sorted({d["date"][:7] for d in days if d["date"] >= since.isoformat()}):
        kept = {d["date"]: d for d in done if d["date"][:7] == month}
        try:
            c.write_json(c.P.calendar / f"{month}.json", build(month, plan, registry, scripts, backlog, kept, since.isoformat(), first_up))
        except ValueError:  # argomenti finiti prima: il resto lo riallunga l'Architetto
            save([d for d in c.calendar_days() if d["date"][:7] < month or d["date"] in kept], plan)
            break
    c.write_json(c.P.calendar / "plan.json", plan)
    c.write_json(c.P.registry, registry)
    return since.isoformat()


def in_order(calendar: dict) -> bool:
    """Giorni in fila e senza buchi, da oggi in poi: una pausa già passata non è un errore. L'ultimo mese può fermarsi prima, dove finiscono gli argomenti."""
    dates, today, (first, last) = [d["date"] for d in calendar["days"]], c.now().date(), bounds(calendar["month"])
    ahead = [c.parse_day(d) for d in dates if d >= today.isoformat()]
    if ahead:
        begin = first if first >= today else ahead[0]
        end = ahead[-1] if all(path.stem <= calendar["month"] for path in c.calendar_files()) else last
        if ahead != c.day_range(begin, (end - begin).days + 1):
            return False
    return bool(dates) and dates == sorted(set(dates))


def check(calendar: dict, scripts: dict, backlog: dict) -> list:
    """Errori che manderebbero online il contenuto sbagliato o sporcherebbero i test."""
    errors, seen, hooks = [], {}, {}
    need, soon = pace(), (c.now().date() + timedelta(days=LEAD_DAYS)).isoformat()  # i giorni prima possono avere il ritmo di prima
    if not in_order(calendar):
        errors.append("giorni mancanti o fuori ordine")
    blocked = {i: set(s.get("blocked_platforms") or []) | (set(c.PLATFORMS) - set(s["only_platforms"]) if s.get("only_platforms") else set()) for i, s in scripts.items()}
    for day in calendar["days"]:
        times = {p: [] for p in c.PLATFORMS}
        for slot in [s for s in day["slots"] if s["status"] != "CONDITIONAL"]:
            content = slot["content_id"]
            if content not in scripts and content not in backlog:
                errors.append(f"{day['date']}: {content} non esiste")
                continue
            if content in seen:
                errors.append(f"{day['date']}: {content} già usato il {seen[content]}")
            seen[content] = day["date"]
            if (slot["status"] == "SCRIPTED") != (content in scripts):
                errors.append(f"{day['date']}: {content} segnato {slot['status']}, ma lo script {'esiste' if content in scripts else 'non esiste'}")
            for platform, post in slot["posts"].items():
                real = post.get("content_id", content)
                if platform in blocked.get(real, ()):
                    errors.append(f"{day['date']}: {real} non può uscire su {platform}")
                if post["hook"] not in c.HOOKS:
                    errors.append(f"{day['date']}: hook {post['hook']} inesistente")
                times[platform].append(c.parse_dt(f"{day['date']}T{post['time']}:00"))
                hooks.setdefault((slot["format"], platform), []).append(post["hook"])
        for platform, found in times.items():
            found.sort()
            if len(found) < (need if day["date"] >= soon else 1):
                errors.append(f"{day['date']}: meno di {need} post su {platform}")
            if any(b - a < timedelta(hours=MIN_GAP_HOURS) for a, b in zip(found, found[1:])) and len(found) < 3:
                errors.append(f"{day['date']}: post troppo vicini su {platform}")
        if {s["type"] for s in day.get("stories", [])} != {"teaser", "poll", "question"}:
            errors.append(f"{day['date']}: servono tre storie (teaser, sondaggio, domanda)")
    for (fmt, platform), used in hooks.items():
        counts = [used.count(h) for h in c.HOOKS]
        if max(counts) - min(counts) > 2 and not any(s.get("reallocated_from") for d in calendar["days"] for s in d["slots"]):
            errors.append(f"varianti sbilanciate per {fmt} su {platform}: {dict(zip(c.HOOKS, counts))}")
    return errors


def align(calendar: dict, scripts: dict) -> int:
    """Porta in calendario quello che è cambiato negli script: scritto o no, titolo e, per le storie da oggi in poi, il sondaggio."""
    changed, today = 0, c.now().date().isoformat()
    for day in calendar["days"]:
        pairs = [(slot, {"status": "SCRIPTED", "title": scripts[slot["content_id"]]["title"]}) for slot in day["slots"] if slot.get("content_id") in scripts]
        pairs += [(story, scripts[story["content_id"]]["poll"]) for story in day["stories"] if story["type"] == "poll" and story["content_id"] in scripts and day["date"] >= today]
        for old, new in pairs:
            if any(old[key] != value for key, value in new.items()):
                old.update(new)
                changed += 1
    return changed


def bring_forward(content: str, first_day: str) -> str:
    """Uno script pronto prende il primo slot ancora da scrivere del suo format, da first_day in poi.
    Se era già più avanti in calendario, i due contenuti si scambiano. Restituisce il giorno di uscita, o ""."""
    scripts, backlog, plan, registry = c.load_scripts(), c.load_backlog(), load_plan(), load_registry()
    calendars = {path: c.read_json(path) for path in c.calendar_files()}
    places = [(day, slot) for calendar in calendars.values() for day in calendar["days"] for slot in day["slots"] if slot.get("content_id")]
    mine = next(((d, s) for d, s in places if s["content_id"] == content), None)
    free = next(((d, s) for d, s in places if d["date"] >= first_day and s["status"] == "TO_WRITE" and s["format"] == content[:2] and s["content_id"] != content), None)
    if mine and (not free or mine[0]["date"] <= free[0]["date"]):
        free = None

    def change(day, slot, ident):
        put(day, slot, make_slot(slot["slot"], ident, slot["order"], day["date"], plan, registry, scripts, backlog), plan, scripts, backlog)

    if free:
        displaced = free[1]["content_id"]
        change(*free, content)
        if mine:
            change(*mine, displaced)
    elif mine:
        change(*mine, content)
    for path, calendar in calendars.items():
        c.write_json(path, calendar)
    return free[0]["date"] if free else mine[0]["date"] if mine else ""


def default_month() -> str:
    """Il mese in corso, oppure il primo già in calendario se questo non c'è."""
    current = c.now().strftime("%Y-%m")
    return next((path.stem for path in c.calendar_files() if path.stem >= current), current)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Genera o controlla il calendario di un mese.")
    ap.add_argument("--mese", default=default_month())
    ap.add_argument("--scrivi", action="store_true")
    ap.add_argument("--ritmo", type=int, choices=(1, 2), help="quanti video diversi al giorno, da dopodomani")
    ap.add_argument("--rifai", action="store_true", help="con --scrivi rifà un mese esistente, riassegnazioni del kill switch comprese: restano solo i giorni con uno script già scritto")
    args = ap.parse_args(argv)
    if args.ritmo and args.ritmo != pace():
        first = set_pace(args.ritmo)
        print(f"{args.ritmo} video al giorno {c.date_it(c.parse_day(first), prep='dal')}. Una prova adesso dura {TEST_VIDEOS // args.ritmo} giorni.")
    path = c.P.calendar / f"{args.mese}.json"
    scripts, backlog = c.load_scripts(), c.load_backlog()
    if args.scrivi and (args.rifai or not path.exists()):
        try:
            data = build(args.mese, load_plan(), load_registry(), scripts, backlog)
        except ValueError as exc:
            print(exc)
            return 1
        c.write_json(path, data)
    elif not path.exists():
        print(f"{c.rel(path)} non esiste: aggiungi --scrivi")
        return 1
    data = c.read_json(path)
    if align(data, scripts):
        c.write_json(path, data)
    errors = check(data, scripts, backlog)
    slots = [s for d in data["days"] for s in d["slots"] if s["status"] != "CONDITIONAL"]
    print(f"{args.mese}: {len(slots)} video, {sum(len(s['posts']) for s in slots)} post, {sum(len(d['stories']) for d in data['days'])} storie, {sum(s['status'] == 'TO_WRITE' for s in slots)} script da scrivere")
    for text in errors:
        print(f"  errore: {text}")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
