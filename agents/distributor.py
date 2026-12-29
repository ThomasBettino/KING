"""DistributorAgent: la coda, gli orari, le storie, i testi adattati. Fa la prova generale; a pubblicare è «autoposter tick»."""
from __future__ import annotations

import re
from collections import Counter, defaultdict
from datetime import timedelta

from agents.base import Agent, Context, Kpi, Result
from growth.analytics import compare_median
from pipelines import build_calendar, launch, validate
from pipelines import common as c
from pipelines.autoposter import credentials, scheduler
from pipelines.autoposter.connectors import CONNECTORS
from pipelines.video_factory import factory, qa

PUNCTUAL_MIN = 10
LOST_DAYS = 7  # un post perso da più tempo non è più una cosa da fare
SLOT_POSTS, SLOT_GAIN = 8, 1.2  # post per orario e distacco minimo prima di proporre un cambio


def twins(queue: dict) -> list:
    """Stesso file su due piattaforme: per gli algoritmi è un duplicato."""
    seen = defaultdict(set)
    for item in queue["items"].values():
        meta = qa.load_metadata(factory.folder(item["content_id"], item["hook"])) if item["kind"] == "feed" else None
        if meta:
            seen[meta["file"]["sha256"]].add(item["platform"])
    return [mark for mark, platforms in seen.items() if len(platforms) > 1]


def lateness(queue: dict) -> list:
    """Minuti fra l'orario dello slot e l'uscita vera."""
    out = [i for i in queue["items"].values() if i["status"] == "published" and i["published_at"]]
    return [(c.parse_dt(i["published_at"]) - c.parse_dt(i["publish_at"])).total_seconds() / 60 for i in out]


def best_times(rows: list, plan: dict) -> list:
    """Orari da cambiare, quando i nostri numeri bastano per dirlo. Propone soltanto."""
    groups = defaultdict(list)
    for r in rows:
        when = c.parse_dt(r["published_at"])
        minute = when.hour * 60 + when.minute
        clock = min(plan["times"][r["platform"]], key=lambda t: abs(int(t[:2]) * 60 + int(t[3:]) - minute))
        groups[r["platform"], clock].append(r["audience"])
    out = []
    for platform in c.PLATFORMS:
        seen = {clock: c.median(v) for (p, clock), v in groups.items() if p == platform and len(v) >= SLOT_POSTS}
        if len(seen) >= 2:
            best, worst = max(seen, key=seen.get), min(seen, key=seen.get)
            if seen[worst] and seen[best] / seen[worst] >= SLOT_GAIN:
                out.append(f"{c.PLATFORM_NAMES[platform]}: alle {best} la reach mediana è {c.num_it(seen[best] / seen[worst], 1)} volte quella delle {worst}. Prova a spostare lo slot più debole in calendar/plan.json")
    return out


def steps(queue: dict) -> list:
    """Quello che blocca le uscite e può fare solo una persona, in ordine di urgenza."""
    late, scripts = launch.notice(), c.load_scripts()
    out = [late] if late else []
    missing = {p: CONNECTORS[p]().missing() for p in credentials.active_platforms()}
    out += [f"{c.PLATFORM_NAMES[p]}: mancano {', '.join(keys)}. I passi li dà «python3 -m pipelines.autoposter doctor»" for p, keys in missing.items() if keys]
    if not any(missing.values()) and not scheduler.is_live():
        out.append("Le chiavi ci sono: per pubblicare davvero metti DRY_RUN=false in .env")
    drafts = {i["content_id"] for i in queue["items"].values() if i["status"] == "draft"}
    facts = [s for s in sorted(drafts) if s in scripts and validate.facts_pending(scripts[s])]
    if facts and not late:  # con la partenza spostata i prossimi a uscire sono altri
        out.append(f"Fonti da riaprire una volta prima dell'uscita: python3 -m pipelines.autoposter fatti {' '.join(facts)}")
    waiting = sum(i["platform"] == "tiktok" and i["status"] == "scheduled" for i in queue["items"].values())
    if waiting:
        out.append(f"TikTok: {waiting} video nelle bozze dell'app, da pubblicare con due tocchi")
    lost = sum(i["status"] == "failed" and c.now() - c.parse_dt(i["publish_at"]) <= timedelta(days=LOST_DAYS) for i in queue["items"].values())
    if lost:
        out.append(f"{lost} post non usciti negli ultimi {LOST_DAYS} giorni: il motivo è in «python3 -m pipelines.autoposter stato», «riprova ID» li rimette in fila")
    return out


def run(ctx: Context) -> Result:
    lines = []
    queue = scheduler.tick(ctx.day, False, lines.append)  # con un giorno indicato non invia mai niente
    path = c.P.state / "prova_generale.txt"
    c.write_text(path, f"Prova generale del {ctx.day}\n" + "\n".join(lines) + "\n")
    items = [i for i in queue["items"].values() if i["publish_at"][:10] == ctx.day]
    ready, stuck = [i for i in items if i["status"] != "draft"], [i for i in items if i["status"] == "draft"]
    done = [f"prova generale del {ctx.day}: {len(ready)} uscite pronte su {len(items)}, dettagli in {c.rel(path)}"]
    why = Counter(re.sub(r"^\d+ ", "", reason.split(":")[0]).replace("fatto", "fatti") for i in stuck for reason in i["reasons"][:1])
    if why:
        done.append("ferme: " + ", ".join(f"{n} per {reason}" for reason, n in why.most_common(3)))
    today = c.now().date()
    week = [d for d in c.calendar_days() if today <= c.parse_day(d["date"]) <= today + timedelta(days=7)]
    late, over = lateness(queue), Counter(i["status"] for i in queue["items"].values())
    done += best_times(compare_median.prepare("REAL")[0], build_calendar.load_plan())
    kpis = [
        Kpi("uscite pronte nella giornata in prova", len(ready) / len(items) if items else None, 1.0, "%"),
        Kpi("storie al giorno, il giorno più scarso", min((len(d["stories"]) for d in week), default=None), 3),
        Kpi("video identici su due piattaforme", len(twins(queue)), 0, "", "giù"),
        Kpi(f"uscite entro {PUNCTUAL_MIN} minuti dallo slot", sum(abs(m) <= PUNCTUAL_MIN for m in late) / len(late) if late else None, 0.95, "%"),
        Kpi("post non riusciti", over["failed"] / (over["failed"] + over["published"]) if over["failed"] + over["published"] else None, 0.02, "%", "giù"),
    ]
    return Result(kpis, done, steps(queue))


AGENT = Agent(
    "distributor", "DistributorAgent", "Tiene la coda, gli orari di picco e le storie, senza doppioni fra le piattaforme.",
    ("calendar/", "media_ready/"), ("pipelines/state/queue.json",), run,
)  # fmt: skip
