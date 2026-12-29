"""CommunityAgent: misura la conversazione e porta le idee dai commenti agli script.

A leggere, rispondere e nascondere lo spam è «autoposter tick», ogni cinque minuti: qui non parte nessuna risposta."""
from __future__ import annotations

from collections import Counter
from datetime import timedelta

from agents.base import Agent, Context, Kpi, Result
from growth.analytics import import_metrics
from pipelines import common as c
from pipelines.autoposter import post_queue
from pipelines.community import worker

ANSWERED = ("rispondi", "proposta")
OPEN = ("umano", "dopo", "errore")


def answered(state: dict) -> float | None:
    """Quota di commenti che meritavano una risposta e l'hanno avuta."""
    acts = Counter(act for post in state["posts"].values() for act in post["seen"].values())
    good, total = sum(acts[a] for a in ANSWERED), sum(acts[a] for a in (*ANSWERED, *OPEN))
    return good / total if total else None


def run(ctx: Context) -> Result:
    live = any(i["status"] == "published" and i["platform"] in worker.PLATFORMS for i in post_queue.load()["items"].values())
    quiet: list = []
    state = worker.load_state() if live else worker.run_mock(quiet.append, texts=False)["state"]
    doc = c.read_json(c.P.comment_ideas) if c.P.comment_ideas.exists() else {"ideas": []}
    born = [s["id"] for s in c.load_scripts().values() if s.get("born_from") == "commenti"]
    week = (c.now() - timedelta(days=7)).isoformat()
    speed = [x["minutes"] for x in state["speed"] if x["at"] >= week]
    rows = [r for r in import_metrics.load("REAL") if r["comments"] is not None and r["views"] and r["published_at"] >= (c.now() - timedelta(days=14)).isoformat()]
    labels = Counter(v["label"] for v in state["voices"].values())
    done = [("" if live else "prova sui commenti finti: ") + f"{sum(labels.values())} commenti in memoria, " + ", ".join(f"{n} {label}" for label, n in labels.most_common(4))]
    if doc["ideas"]:
        done.append(f"{len(doc['ideas'])} idee pronte, {len(born)} già diventate script")
    human = []
    if live and state["human"]:
        human.append(f"{len(state['human'])} commenti da leggere: python3 -m pipelines.community da-leggere")
    if live and state["pending"]:
        human.append(f"{len(state['pending'])} risposte da approvare: python3 -m pipelines.community risposte")
    target = [t["comments_per_reach"]["target"] for t in c.load_thresholds()["platforms"].values()]
    kpis = [
        Kpi("minuti fino alla risposta, mediana", c.median(speed), 60, "min", "giù"),
        Kpi("commenti a cui serviva una risposta e l'hanno avuta", answered(state), 0.85, "%"),
        Kpi("commenti ogni 1.000 views", round(1000 * sum(r["comments"] for r in rows) / sum(r["views"] for r in rows), 2) if rows else None, round(1000 * sum(target) / len(target), 1)),
        Kpi("script nati dai commenti", len(born) if live else None, 4),
    ]
    return Result(kpis, done, human, {"ideas": doc["ideas"][:8]}, mock=not live)


AGENT = Agent(
    "community", "CommunityAgent", "Tiene viva la conversazione e ne ricava i prossimi script.",
    ("commenti di YouTube e Instagram", "market_intel/cities.json"), ("market_intel/comment_ideas.json", "scripts/", "scripts/backlog.json"), run,
)  # fmt: skip
