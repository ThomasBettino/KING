"""Un giro: i sette agenti in fila, uno dopo l'altro. Se uno si rompe gli altri vanno avanti."""
from __future__ import annotations

import time
import traceback

from agents import architect, community, critic, distributor, factory, monetization, scout
from agents.base import Agent, Context
from pipelines import common as c
from pipelines.autoposter import post_queue
from pipelines.autoposter.connectors.base import mask

ORDER = (scout.AGENT, architect.AGENT, factory.AGENT, distributor.AGENT, community.AGENT, critic.AGENT, monetization.AGENT)
URGENT = ("factory", "distributor", "architect", "community", "critic", "monetization", "scout")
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
        say(f"   {MARK[kpi['ok']]:>5}  {kpi['name']}: {kpi['shown']} (obiettivo: {kpi['goal']})")
    for text in row["done"]:
        say(f"   - {text}")
    if row["outcome"] == "errore":
        say(f"   dettagli in {c.rel(c.P.state / 'agents.log')}")


def run(only: list | None = None, day: str = "", render: bool = True, say=print) -> dict:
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


def tables(state: dict) -> dict:
    """Blocchi di agents/README.md. Solo compiti e traguardi: i valori stanno nella dashboard, il repository è pubblico."""
    goals = [[agent.name if n == 0 else "", k["name"], k["goal"]] for agent in ORDER for n, k in enumerate(state["agents"][agent.id]["kpis"])]
    return {
        "compiti": c.md_table(["Agente", "Unico compito", "Legge", "Scrive"], [[a.name, a.job, ", ".join(a.reads), ", ".join(a.writes)] for a in ORDER]),
        "traguardi": c.md_table(["Agente", "Indicatore", "Traguardo"], goals),
    }


def write_readme(state: dict) -> None:
    path = c.P.root / "agents" / "README.md"
    if not path.exists() or not all(state["agents"].get(a.id, {}).get("kpis") for a in ORDER):
        return
    text = path.read_text(encoding="utf-8")
    for name, body in tables(state).items():
        text = c.replace_block(text, name, body) if f"<!-- AUTO:{name} -->" in text else text
    if text != path.read_text(encoding="utf-8"):
        c.write_text(path, text)


def todo(state: dict, chosen: list) -> list:
    """Quello che può fare solo una persona, senza ripetizioni: prima ciò che blocca le uscite."""
    return list(dict.fromkeys(text for ident in URGENT if ident in chosen and ident in state["agents"] for text in state["agents"][ident]["human"]))
