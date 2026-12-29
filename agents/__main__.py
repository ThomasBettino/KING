"""Un comando solo: Scout → Architect → Factory → Distributor → Community → Critic → Monetization, poi roadmap, pagine e dashboard.

    python3 -m agents                       giro completo, non pubblica niente
    python3 -m agents --senza-video         salta la produzione dei video mancanti
    python3 -m agents --solo scout,critic   soltanto alcuni agenti
    python3 -m agents --giorno domani       prova generale di un giorno preciso, anche AAAA-MM-GG
    python3 -m agents --stato               ultimo esito di ogni agente

A pubblicare e a rispondere ai commenti è «python3 -m pipelines.autoposter tick», da cron ogni cinque minuti.
"""
from __future__ import annotations

import argparse
import sys

from agents import cycle
from apps import calculator, dashboard
from pipelines import common as c
from pipelines import pages
from tools import projection


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="python3 -m agents", description="Fa lavorare i sette agenti in ordine. Non pubblica niente.")
    ap.add_argument("--solo", help=f"agenti separati da virgola: {', '.join(a.id for a in cycle.ORDER)}")
    ap.add_argument("--giorno", type=c.day_arg, default="", help="giorno della prova generale (AAAA-MM-GG, oggi o domani); senza, il primo in calendario")
    ap.add_argument("--senza-video", action="store_true", help="non produce i video mancanti")
    ap.add_argument("--stato", action="store_true", help="mostra l'ultimo giro senza eseguire niente")
    args = ap.parse_args(argv)
    known = [a.id for a in cycle.ORDER]
    only = [x.strip().lower() for x in args.solo.split(",")] if args.solo else known
    if set(only) - set(known):
        ap.error(f"agenti sconosciuti: {', '.join(sorted(set(only) - set(known)))}")
    c.load_env()

    if args.stato:
        state = cycle.load_state()
        for agent in cycle.ORDER:
            row = state["agents"].get(agent.id)
            print(f"\n{agent.name}: " + (f"{row['outcome']}, {c.parse_dt(row['at']):%d/%m %H:%M}, {row['seconds']:.0f} s" if row else "mai eseguito"))
            if row:
                cycle.show(agent, row, print)
        return 0

    print(f"Giro del {c.now():%d/%m/%Y %H:%M}", flush=True)
    state = cycle.run(only, args.giorno, not args.senza_video, lambda text: print(text, flush=True))
    found, phases = projection.report(), projection.phases()
    projection.write(found, phases)
    pages.write()
    cycle.write_readme(state)
    page = dashboard.build(state, found, phases)
    calculator.build()

    steps = cycle.todo(state, only)
    if steps:
        print("\nResta da fare a te")
        for n, text in enumerate(steps, 1):
            print(f"  {n}. {text}")
    rows = [state["agents"][ident] for ident in only]
    broken = [a.name for a in cycle.ORDER if a.id in only and state["agents"][a.id]["outcome"] == "errore"]
    wrong = sum(row.get("errors", 0) for row in rows)
    print(f"\nDashboard: {c.rel(page)}\nFinito in {state['runs'][-1]['seconds']:.0f} s" + (f", agenti con errori: {', '.join(broken)}" if broken else "") + (f", {wrong} errori nei contenuti" if wrong else ""))
    return 1 if broken or wrong else 0


if __name__ == "__main__":
    sys.exit(main())
