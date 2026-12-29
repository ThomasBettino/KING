"""Calendario del mese da growth/calendar/plan.json, script, backlog e registro dei test.

    python3 -m pipelines.build_calendar --mese 2027-01          controlla quello esistente
    python3 -m pipelines.build_calendar --mese 2027-02 --scrivi  genera il file

Ogni contenuto esce su tre piattaforme con tre hook diversi (A, B, C a rotazione):
in tre contenuti ogni variante è passata su ogni piattaforma, quindi il confronto è pulito.
"""
from __future__ import annotations

import argparse
import calendar as cal
import sys
from datetime import date, timedelta
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from pipelines import common as c

MIN_GAP_HOURS = 3.5  # fra due post sulla stessa piattaforma


def load_plan() -> dict:
    return c.read_json(c.P.calendar / "plan.json")


def load_registry() -> dict:
    return c.read_json(c.P.registry)


def hook_for(order: int, platform: str) -> str:
    return c.HOOKS[(order + c.PLATFORMS.index(platform)) % 3]


def test_for(registry: dict, fmt: str, day: str) -> str | None:
    for test in registry["tests"]:
        if test["format"] == fmt and test["from"] <= day <= test["to"]:
            return test["id"]
    return None


def make_slot(n: int, content: str, order: int, day: str, plan: dict, registry: dict, scripts: dict, backlog: dict) -> dict:
    info = scripts.get(content) or backlog[content]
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
    poll = (scripts.get(second["content_id"]) or backlog[second["content_id"]])["poll"]
    ask = plan["question_stories"][day.toordinal() % len(plan["question_stories"])]
    times = plan["story_times"]
    return [
        {"type": "teaser", "time": times["teaser"], "content_id": first["content_id"], "hook": first["posts"]["instagram"]["hook"]},
        {"type": "poll", "time": times["poll"], "content_id": second["content_id"], **poll},
        {"type": "question", "time": times["question"], "content_id": first["content_id"], **ask},
    ]


def used_before(month: str) -> dict:
    """Contenuti già in calendario nei mesi precedenti, per non ripeterli."""
    out = {}
    for path in c.calendar_files():
        if path.stem < month:
            for day in c.read_json(path)["days"]:
                for slot in day["slots"]:
                    if slot.get("content_id"):
                        out[slot["content_id"]] = slot["order"]
    return out


def written_days(month: str) -> dict:
    """{data: giorno} dei giorni che nel calendario esistente hanno già uno script: rifare il mese non li tocca."""
    path = c.P.calendar / f"{month}.json"
    days = c.read_json(path)["days"] if path.exists() else []
    return {d["date"]: d for d in days if any(s["status"] not in ("TO_WRITE", "CONDITIONAL") for s in d["slots"])}


def build(month: str, plan: dict, registry: dict, scripts: dict, backlog: dict) -> dict:
    year, number = map(int, month.split("-"))
    live = {f: x for f, x in registry["formats"].items() if x["status"] != "DEPRECATED"}
    if not live:
        raise ValueError("tutti i format sono DEPRECATED: scegliere la prossima nicchia in niche_matrix.md")
    past, kept = used_before(month), written_days(month)
    placed = {**past, **{s["content_id"]: s["order"] for d in kept.values() for s in d["slots"] if s.get("content_id")}}
    taken = {*placed, *sum(plan["fixed"].values(), [])}
    topics = dict.fromkeys([*scripts, *backlog])  # chi ha già uno script resta anche nel catalogo: una volta sola
    queue = {f: [i for i in topics if i.startswith(f) and not i.endswith("T") and i not in taken] for f in c.FORMATS}
    order = {f: max([o for i, o in past.items() if i.startswith(f)], default=-1) + 1 for f in c.FORMATS}
    scale_from = c.load_thresholds()["output"]["scale_from"]
    days = []
    for n in range(1, cal.monthrange(year, number)[1] + 1):
        day = date(year, number, n)
        key = day.isoformat()
        if key in kept:
            days.append(kept[key])
            order.update({s["format"]: s["order"] + 1 for s in kept[key]["slots"] if s.get("content_id")})
            continue
        chosen = plan["fixed"].get(key)
        if not chosen:
            chosen = []
            for fmt in plan["rotation"][day.toordinal() % len(plan["rotation"])]:
                options = [fmt] if fmt in live and queue[fmt] else sorted((f for f in live if queue[f]), key=lambda f: -len(queue[f]))
                if options:
                    chosen.append(queue[options[0]].pop(0))
        if not chosen:
            raise ValueError(f"{key}: argomenti finiti, aggiungerne in growth/scripts/backlog.json")
        slots = []
        for i, content in enumerate(chosen, 1):
            slots.append(make_slot(i, content, order[content[:2]], key, plan, registry, scripts, backlog))
            order[content[:2]] += 1
        entry = {"date": key, "weekday": c.WEEKDAYS[day.weekday()], "slots": slots, "stories": make_stories(day, slots, plan, scripts, backlog)}
        if key in plan["why"]:
            entry["why"] = plan["why"][key]
        if key >= scale_from:
            slots.append({"slot": 3, "status": "CONDITIONAL", "condition": "si attiva da solo quando un format passa a SCALE", "times": {p: plan["times"][p][2] for p in c.PLATFORMS}, "posts": {}})
        days.append(entry)
    return {"schema_version": "2026.1", "month": month, "timezone": plan["timezone"], "generated_by": "pipelines/build_calendar.py", "platform_adaptation": plan["platform_adaptation"], "days": days}


def check(calendar: dict, scripts: dict, backlog: dict) -> list:
    """Errori che manderebbero online il contenuto sbagliato o sporcherebbero i test."""
    errors, seen, hooks = [], {}, {}
    year, number = map(int, calendar["month"].split("-"))
    dates = [d["date"] for d in calendar["days"]]
    if dates != [x.isoformat() for x in c.day_range(date(year, number, 1), cal.monthrange(year, number)[1])]:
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
            if len(found) < 2:
                errors.append(f"{day['date']}: meno di 2 post su {platform}")
            if any(b - a < timedelta(hours=MIN_GAP_HOURS) for a, b in zip(found, found[1:])) and len(found) < 3:
                errors.append(f"{day['date']}: post troppo vicini su {platform}")
        if {s["type"] for s in day.get("stories", [])} != {"teaser", "poll", "question"}:
            errors.append(f"{day['date']}: servono tre storie (teaser, sondaggio, domanda)")
    for (fmt, platform), used in hooks.items():
        counts = [used.count(h) for h in c.HOOKS]
        if max(counts) - min(counts) > 2 and not any(s.get("reallocated_from") for d in calendar["days"] for s in d["slots"]):
            errors.append(f"varianti sbilanciate per {fmt} su {platform}: {dict(zip(c.HOOKS, counts))}")
    return errors


def refresh_status(calendar: dict, scripts: dict) -> int:
    """Quando uno script viene scritto, il suo slot passa da TO_WRITE a SCRIPTED."""
    changed = 0
    for day in calendar["days"]:
        for slot in day["slots"]:
            if slot["status"] == "TO_WRITE" and slot["content_id"] in scripts:
                slot["status"], slot["title"] = "SCRIPTED", scripts[slot["content_id"]]["title"]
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

    def put(day, slot, ident):
        day["slots"][day["slots"].index(slot)] = make_slot(slot["slot"], ident, slot["order"], day["date"], plan, registry, scripts, backlog)
        day["stories"] = make_stories(c.parse_day(day["date"]), [s for s in day["slots"] if s.get("content_id")], plan, scripts, backlog)

    if free:
        displaced = free[1]["content_id"]
        put(*free, content)
        if mine:
            put(*mine, displaced)
    elif mine:
        put(*mine, content)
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
    ap.add_argument("--rifai", action="store_true", help="con --scrivi rifà un mese esistente, riassegnazioni del kill switch comprese: restano solo i giorni con uno script già scritto")
    args = ap.parse_args(argv)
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
    if refresh_status(data, scripts):
        c.write_json(path, data)
    errors = check(data, scripts, backlog)
    slots = [s for d in data["days"] for s in d["slots"] if s["status"] != "CONDITIONAL"]
    print(f"{args.mese}: {len(slots)} video, {sum(len(s['posts']) for s in slots)} post, {sum(len(d['stories']) for d in data['days'])} storie, {sum(s['status'] == 'TO_WRITE' for s in slots)} script da scrivere")
    for text in errors:
        print(f"  errore: {text}")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
