"""Il giorno 1 del piano: si può spostare finché non è uscito niente.

    python3 -m pipelines.launch               quando comincia, e se è già cominciato
    python3 -m pipelines.launch 2027-01-12    comincia quel giorno (vanno bene anche «oggi» e «domani»)

Calendario, prove della settimana e obiettivo a 30 giorni si spostano insieme: nessuno script già scritto va perso e la prima
settimana resta quella di confronto. Chi accende la pubblicazione a giorno 1 già passato non deve fare niente: al primo giro vero
il piano ricomincia dal primo giorno utile.
"""
from __future__ import annotations

import argparse
import re
import sys
from datetime import date, datetime, timedelta

from pipelines import build_calendar, mock_metrics, pages
from pipelines import common as c
from pipelines.autoposter import post_queue

LEAD_HOURS = 6  # per montare con calma i video del primo giorno


def started() -> bool:
    """Qualcosa è già uscito, o sta uscendo: da qui il giorno 1 non si muove più."""
    return c.P.metrics_real.exists() or any(i["status"] in ("published", "scheduled") or i["in_flight"] for i in post_queue.load()["items"].values())


def opening(day: date) -> datetime:
    """L'ora del primo post di quel giorno."""
    return c.parse_dt(f"{day}T{min(times[0] for times in build_calendar.load_plan()['times'].values())}:00")


def overdue() -> bool:
    """Il giorno 1 è passato e non è uscito niente."""
    return not started() and c.now() - opening(c.parse_day(c.day_one())) > timedelta(hours=post_queue.GRACE_HOURS)


def next_day() -> date:
    """Il primo giorno che si fa in tempo a preparare."""
    today = c.now().date()
    return today if opening(today) - c.now() >= timedelta(hours=LEAD_HOURS) else today + timedelta(days=1)


def notice() -> str:
    """Il promemoria per chi non ha ancora cominciato. Vuoto se va tutto bene."""
    if not overdue():
        return ""
    return (
        f"Il giorno 1 del piano era {c.date_it(c.parse_day(c.day_one()), prep='il')} e non risulta uscito niente. Scegli da quando ripartire: python3 -m pipelines.launch {next_day()}. "
        "Con DRY_RUN=false riparte da solo dal primo giorno utile. Se hai già pubblicato a mano, segna prima quei post: i comandi sono in python3 -m pipelines.autoposter foglio " + c.day_one()
    )


def written() -> dict:
    """{script già scritto: giorno di uscita}"""
    return {s["content_id"]: d["date"] for d in c.calendar_days() for s in d["slots"] if s["status"] == "SCRIPTED"}


def out_of_season(old: dict, new: dict) -> list:
    """Script che uscivano nei giorni in cui si parla del loro tema, e con le nuove date no."""
    out = []
    for event in c.read_json(c.P.intel / "events.json")["events"]:
        first, last = ((c.parse_day(event["date"]) + timedelta(days=n)).isoformat() for n in event["window"])
        out += [f"{sid} ({event['title']})" for sid in event["topics"] if first <= old.get(sid, "") <= last and not first <= new.get(sid, "") <= last]
    return out


def move_window(day: date) -> None:
    """Il mese dell'obiettivo comincia quel giorno, e con lui si sposta il giorno da cui si può salire a tre video."""
    first, text = c.parse_day(c.load_thresholds()["window"]["start"]), c.P.thresholds.read_text(encoding="utf-8")
    c.write_text(c.P.thresholds, re.sub(r'("(?:start|end|scale_from)": ")(\d{4}-\d\d-\d\d)', lambda m: f"{m[1]}{day + (c.parse_day(m[2]) - first)}", text))


def move(day: date) -> list:
    """Fa cominciare il piano quel giorno. Ritorna gli script da rileggere, perché il loro tema non è più di stagione."""

    def shifted(text: str, first: str) -> str:
        """Alla stessa distanza dal giorno 1. Ogni file conta dal suo, così rifare un lavoro interrotto a metà lo completa."""
        return (day + (c.parse_day(text) - c.parse_day(first))).isoformat()

    with post_queue.Lock():
        if started():
            raise ValueError("Qualcosa è già uscito: il giorno 1 non si sposta più")
        before, days = written(), c.calendar_days()
        move_window(day)
        plan, registry = build_calendar.load_plan(), build_calendar.load_registry()
        if plan["fixed"]:
            plan["fixed"] = {shifted(key, min(plan["fixed"])): contents for key, contents in plan["fixed"].items()}
            c.write_json(c.P.calendar / "plan.json", plan)
        if registry["tests"]:
            first = min(test["from"] for test in registry["tests"])
            for test in registry["tests"]:
                test.update({key: shifted(test[key], first) for key in ("from", "to", "readout")})
            c.write_json(c.P.registry, registry)
        scripts, backlog = c.load_scripts(), c.load_backlog()
        build_calendar.save([build_calendar.redate(d, c.parse_day(shifted(d["date"], days[0]["date"])), plan, registry, scripts, backlog) for d in days], plan)
        queue = {**post_queue.load(), "items": {}}  # non è uscito niente: dei post di prima restano al massimo tentativi falliti
        post_queue.sync(queue)
        post_queue.refresh(queue, scripts)
        post_queue.save(queue)
    mock_metrics.write()
    pages.write()
    return out_of_season(before, written())


def describe() -> str:
    window, first, last = c.load_thresholds()["window"], c.parse_day(c.day_one()), c.parse_day(c.calendar_days()[-1]["date"])
    out = [
        f"Giorno 1: {c.WEEKDAYS[first.weekday()]} {c.date_it(first, True)}",
        f"Obiettivo a 30 giorni: fino {c.date_it(c.parse_day(window['end']), True, 'al')}",
        f"Calendario: fino {c.date_it(last, True, 'al')}, {len(written())} video già scritti",
    ]
    if started():
        out.append("È già cominciato: il giorno 1 non si sposta più")
    else:
        out.append(notice() or "Non è ancora uscito niente: si sposta con python3 -m pipelines.launch AAAA-MM-GG")
    return "\n".join(out)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="python3 -m pipelines.launch", description="Quando comincia il piano.")
    ap.add_argument("giorno", nargs="?", type=c.day_arg, help="il nuovo giorno 1: AAAA-MM-GG, oggi o domani")
    args = ap.parse_args(argv)
    c.load_env()
    if args.giorno:
        try:
            stale = move(c.parse_day(args.giorno))
        except (ValueError, post_queue.Locked) as exc:
            print(exc)
            return 1
        if stale:
            print(f"Da rileggere, il loro tema non è più di stagione: {', '.join(stale)}\n")
    print(describe())
    if args.giorno:
        print("\nAdesso: python3 -m agents, che rifà brief e dashboard e monta i video del primo giorno")
    return 0


if __name__ == "__main__":
    sys.exit(main())
