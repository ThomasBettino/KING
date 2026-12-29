"""Un comando solo: Scout → Architect → Factory → Distributor → Community → Critic → Monetization, poi roadmap e dashboard.

    python3 -m agents                       giro completo, non pubblica niente
    python3 -m agents --senza-video         salta la produzione dei video mancanti
    python3 -m agents --solo scout,critic   soltanto alcuni agenti
    python3 -m agents --giorno 2027-01-02   prova generale di un giorno preciso
    python3 -m agents --stato               ultimo esito di ogni agente

A pubblicare e a rispondere ai commenti è «python3 -m pipelines.autoposter tick», da cron ogni cinque minuti.
"""
from __future__ import annotations

import argparse
import sys
import time
import traceback

from agents import architect, community, critic, distributor, factory, monetization, scout
from agents.base import Agent, Context
from apps import dashboard
from pipelines import common as c
from pipelines.autoposter import post_queue
from pipelines.autoposter.connectors.base import mask
from tools import projection

ORDER = (scout.AGENT, architect.AGENT, factory.AGENT, distributor.AGENT, community.AGENT, critic.AGENT, monetization.AGENT)
KEEP_RUNS = 60
MARK = {True: "ok", False: "sotto", None: "·"}


def state_path():
    return c.P.state / "agents.json"


def load_state() -> dict:
    return c.read_json(state_path()) if state_path().exists() else {"schema_version": "2026.1", "agents": {}, "runs": []}


def first_day() -> str:
    """Il primo giorno in calendario da oggi in poi: è quello che si prova e si produce."""
    days = sorted(d["date"] for p in c.calendar_files() for d in c.read_json(p)["days"])
    return next((d for d in days if d >= c.now().date().isoformat()), c.now().date().isoformat())


def work(agent: Agent, ctx: Context) -> dict:
    """Esegue un agente. Se si rompe lo dice e il giro continua con gli altri."""
    started, row = time.time(), {"at": c.now().isoformat(), "outcome": "ok", "mock": False, "kpis": [], "done": [], "human": []}
    try:
        result = agent.run(ctx)
        row.update(mock=result.mock, kpis=[k.row() for k in result.kpis], done=result.done, human=result.human)
        row["errors"] = result.data.get("errors", 0)
    except post_queue.Locked as exc:
        row.update(outcome="saltato", done=[str(exc)])
    except Exception as exc:  # un agente rotto non deve fermare gli altri sei
        row.update(outcome="errore", done=[f"{type(exc).__name__}: {mask(exc)}"[:400]])
        with open(c.P.state / "agents.log", "a", encoding="utf-8") as fh:
            fh.write(f"{row['at']} {agent.name}\n{mask(traceback.format_exc())}\n")
    row["seconds"] = round(time.time() - started, 1)
    return row


def show(agent: Agent, row: dict, say) -> None:
    for kpi in row["kpis"]:
        say(f"   {MARK[kpi['ok']]:>5}  {kpi['name']}: {kpi['shown']} ({kpi['goal']})")
    for text in row["done"]:
        say(f"   - {text}")
    if row["outcome"] == "errore":
        say(f"   dettagli in {c.rel(c.P.state / 'agents.log')}")


def cycle(only: list | None = None, day: str = "", render: bool = True, say=print) -> dict:
    """Un giro. Ritorna lo stato aggiornato, lo stesso che legge la dashboard."""
    started, state = time.time(), load_state()
    ctx = Context(day or first_day(), render, lambda text: say("   " + str(text).strip().replace("\n", "\n   ")))
    chosen = [a for a in ORDER if not only or a.id in only]
    for number, agent in enumerate(chosen, 1):
        say(f"\n{number}. {agent.name}: {agent.job}")
        row = work(agent, ctx)
        say(f"   {row['seconds']:.0f} s" + (", indicatori su dati finti" if row["mock"] else "") + ("" if row["outcome"] == "ok" else f", {row['outcome']}"))
        show(agent, row, say)
        state["agents"][agent.id] = row
    state["runs"].append({
        "at": c.now().isoformat(), "day": ctx.day, "seconds": round(time.time() - started, 1),
        "agents": {a.id: {"outcome": state["agents"][a.id]["outcome"], "kpis": {k["name"]: k["value"] for k in state["agents"][a.id]["kpis"]}} for a in chosen},
    })  # fmt: skip
    state["runs"] = state["runs"][-KEEP_RUNS:]
    c.write_json(state_path(), state)
    return state


def todo(state: dict, chosen: list) -> list:
    """Quello che può fare solo una persona, senza ripetizioni, nell'ordine degli agenti."""
    return list(dict.fromkeys(text for a in ORDER if a.id in chosen and a.id in state["agents"] for text in state["agents"][a.id]["human"]))


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="python3 -m agents", description="Fa lavorare i sette agenti in ordine. Non pubblica niente.")
    ap.add_argument("--solo", help=f"agenti separati da virgola: {', '.join(a.id for a in ORDER)}")
    ap.add_argument("--giorno", help="giorno della prova generale (AAAA-MM-GG); senza, il primo in calendario")
    ap.add_argument("--senza-video", action="store_true", help="non produce i video mancanti")
    ap.add_argument("--stato", action="store_true", help="mostra l'ultimo giro senza eseguire niente")
    args = ap.parse_args(argv)
    known = [a.id for a in ORDER]
    only = [x.strip().lower() for x in args.solo.split(",")] if args.solo else known
    if set(only) - set(known):
        ap.error(f"agenti sconosciuti: {', '.join(sorted(set(only) - set(known)))}")
    c.load_env()

    if args.stato:
        state = load_state()
        for agent in ORDER:
            row = state["agents"].get(agent.id)
            print(f"\n{agent.name}: " + (f"{row['outcome']}, {c.parse_dt(row['at']):%d/%m %H:%M}, {row['seconds']:.0f} s" if row else "mai eseguito"))
            if row:
                show(agent, row, print)
        return 0

    print(f"Giro del {c.now():%d/%m/%Y %H:%M}", flush=True)
    state = cycle(only, args.giorno and c.parse_day(args.giorno).isoformat(), not args.senza_video, lambda text: print(text, flush=True))
    found, phases = projection.report(), projection.phases()
    projection.write(found, phases)
    page = dashboard.build(state, found, phases)

    steps = todo(state, only)
    if steps:
        print("\nResta da fare a te")
        for n, text in enumerate(steps, 1):
            print(f"  {n}. {text}")
    rows = [state["agents"][ident] for ident in only]
    broken = [a.name for a in ORDER if a.id in only and state["agents"][a.id]["outcome"] == "errore"]
    wrong = sum(row.get("errors", 0) for row in rows)
    print(f"\nDashboard: {c.rel(page)}\nFinito in {state['runs'][-1]['seconds']:.0f} s" + (f", agenti con errori: {', '.join(broken)}" if broken else "") + (f", {wrong} errori nei contenuti" if wrong else ""))
    return 1 if broken or wrong else 0


if __name__ == "__main__":
    sys.exit(main())
