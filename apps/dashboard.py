"""Dashboard di controllo: un solo file HTML con i dati dentro, si apre con un doppio clic e funziona senza rete.

    python3 -m apps.dashboard        la ricostruisce dall'ultimo giro degli agenti (lo fa già «python3 -m agents»)

Finché non ci sono dati veri scrive apps/dashboard.html. Dal primo dato vero scrive apps/dashboard_reale.html, che resta fuori da git
perché il repository è pubblico.
"""
from __future__ import annotations

import base64
import io
import json
import sys
from collections import Counter, defaultdict
from datetime import timedelta
from pathlib import Path

from agents import cycle, monetization
from growth.analytics import business, followers, okr, retention_drop
from pipelines import common as c
from pipelines import diagnose, next_tests
from pipelines.autoposter import post_queue, scheduler
from pipelines.video_factory import factory
from tools import projection

HERE = Path(__file__).parent
FONT = c.REPO_ROOT / "pipelines" / "assets" / "fonts" / "Anton-Regular.ttf"
COVER_DAYS, COVER_SIZE = 3, (216, 384)  # copertine dentro la pagina: solo i giorni più vicini, per tenerla leggera
CURVES = 60  # post più recenti con la loro curva
TESTS_BACK = 35  # le prove finite da più tempo restano nel registro, non nella pagina


def thumbnail(sid: str, hook: str) -> str:
    """Copertina rimpicciolita come testo base64, "" se il video non c'è ancora."""
    path = factory.folder(sid, hook) / "cover.jpg"
    if not path.exists():
        return ""
    from PIL import Image

    out = io.BytesIO()
    with Image.open(path) as img:
        img.convert("RGB").resize(COVER_SIZE, Image.LANCZOS).save(out, "JPEG", quality=72, optimize=True)
    return "data:image/jpeg;base64," + base64.b64encode(out.getvalue()).decode()


def road(found: dict) -> dict:
    """Storia vera dei follower, in mesi dall'inizio, e simulazioni."""
    start = c.parse_day(c.day_one())
    known, history = {}, []
    for row in followers.history():
        known[row["platform"]] = row["followers"]
        history.append({"date": row["date"], "month": round((c.parse_day(row["date"]) - start).days / 30.4, 2), "total": sum(known.values())})
    per_day = {row["date"]: row for row in history}
    return {**{k: found[k] for k in ("own_data", "months", "months_best", "base", "levers", "views_needed", "views_per_post_needed")}, "start": start.isoformat(), "history": list(per_day.values()), "now": known}


def queue_days(queue: dict, scripts: dict) -> list:
    """La coda giorno per giorno, da oggi in poi, con quello che è rimasto indietro."""
    days, today, near = defaultdict(list), c.now().date(), []
    for item in sorted(queue["items"].values(), key=lambda i: i["publish_at"]):
        day = item["publish_at"][:10]
        if c.parse_day(day) < today - timedelta(days=1):
            continue
        near += [day] if day not in near and c.parse_day(day) >= today else []
        script, story = scripts.get(item["content_id"]), item.get("story") or {}
        row = {"time": item["publish_at"][11:16], "kind": item["kind"], "platform": item["platform"], "id": item["content_id"], "hook": item["hook"], "status": item["status"], "why": item["last_error"] or "; ".join(r.split(":")[0] for r in item["reasons"]), "url": item["url"] or ""}
        row["title"] = story.get("question") or (script["title"] if script else "")
        if item["kind"] == "story":
            row["type"] = {"teaser": "teaser del Reel", "poll": "sondaggio", "question": "domanda"}[story["type"]]
        elif day in near[:COVER_DAYS] and script:
            row["cover"] = thumbnail(item["content_id"], item["hook"])
            row["file"] = f"../{c.rel(factory.folder(item['content_id'], item['hook']) / 'video.mp4')}" if row["cover"] else ""
        days[day].append(row)
    return [{"date": day, "items": items} for day, items in sorted(days.items())]


def experiments() -> dict:
    registry, book = c.read_json(c.P.registry), c.P.growth / "library" / "hooks.json"
    patterns, since = c.read_json(book)["patterns"] if book.exists() else {}, (c.now().date() - timedelta(days=TESTS_BACK)).isoformat()
    tests = [t for t in registry["tests"] if t["to"] >= since] or registry["tests"][-3:]
    return {
        "from": min(t["from"] for t in tests), "to": max(t["to"] for t in tests), "limit": c.read_json(c.REPO_ROOT / "pipelines" / "diagnostic_rules.json")["kill_switch"]["consecutive_failures_to_deprecate"],
        "formats": [{"id": k, **v, "niche_name": c.NICHES[v["niche"]]} for k, v in registry["formats"].items()],
        "tests": [{k: t[k] for k in ("id", "format", "from", "to", "readout", "variable", "hypothesis", "change", "status", "result")} for t in tests],
        "proposed": registry["proposed"][-6:], "log": registry["log"][-6:], "ranking": [c.FORMATS[f] for f in next_tests.alive(registry)],
        "patterns": [{"id": k, **v} for k, v in patterns.items()],
    }  # fmt: skip


def curves(dataset: str, scripts: dict) -> dict:
    """Curva di ogni post accanto a quella tipica della piattaforma, con il punto in cui cede."""
    found = diagnose.diagnose(dataset)
    ranked = sorted((p for p in found["posts"] if p["row"]["retention_curve"] and p["row"]["index"] is not None), key=lambda p: p["row"]["published_at"], reverse=True)[:CURVES]
    usual = {}
    for platform in c.PLATFORMS:
        lines = [p["row"]["retention_curve"] for p in ranked if p["row"]["platform"] == platform]
        seconds = range(int(max((line[-1][0] for line in lines), default=0)) + 1)
        points = [(s, [retention_drop.value_at(line, s) for line in lines if line[-1][0] >= s]) for s in seconds]
        usual[platform] = [[s, round(c.median(values), 3)] for s, values in points if len(values) >= 5]
    posts = []
    for p in sorted(ranked, key=lambda p: p["row"]["index"]):
        row, median = p["row"], found["medians"][p["row"]["platform"]]
        posts.append({
            "id": row["post_id"], "platform": row["platform"], "content": row["content_id"], "title": scripts[row["content_id"]]["title"] if row["content_id"] in scripts else row["content_id"], "hook": row["hook"], "date": row["published_at"][:10],
            "index": round(row["index"], 2), "cause": found["setup"]["labels"].get(p["stage"], ""), "evidence": p.get("evidence", ""), "drop": p["drop"], "said": p["beat"]["voice"] if p["beat"] else "",
            "curve": [[s, round(v, 3)] for s, v in row["retention_curve"]], "duration": row["duration_s"],
            "metrics": [{"name": name, "value": diagnose.show(key, row[key]), "usual": diagnose.show(key, median[key]), "good": None if row[key] is None or not median[key] else (row[key] <= median[key]) == low} for name, key, low in (("Scorrono via nei primi 3 s", "skip_rate_3s", True), ("Quota guardata", "retention", False), ("Arrivano alla fine", "completion_rate", False), ("Condivisioni per persona raggiunta", "shares_per_reach", False), ("Commenti per persona raggiunta", "comments_per_reach", False))],
        })  # fmt: skip
    hooks = [{"name": x["pattern"].replace("_", " ").capitalize(), "ratio": round(x["ratio"], 3), "posts": x["posts"]} for x in found["openings"]]
    return {"posts": posts, "usual": usual, "hooks": hooks, "clear": bool(diagnose.leader(found["openings"])), "causes": Counter(p["cause"] for p in posts if p["cause"]).most_common()}


def months() -> list:
    """Calendario del mese in corso e dei prossimi."""
    out = []
    for path in c.calendar_files():
        if path.stem < c.now().strftime("%Y-%m"):
            continue
        days = []
        for day in c.read_json(path)["days"]:
            slots = [{"id": s.get("content_id", ""), "title": s.get("title", "Terzo video, solo se un format va in SCALA"), "format": s.get("format", ""), "status": s["status"], "test": s.get("test_id", ""), "posts": [{"platform": p, **post} for p, post in s.get("posts", {}).items()]} for s in day["slots"]]
            days.append({"date": day["date"], "weekday": c.parse_day(day["date"]).weekday(), "slots": slots})
        year, month = path.stem.split("-")
        out.append({"name": f"{c.MONTHS[int(month) - 1].capitalize()} {year}", "days": days})
    return out


def collect(state: dict, found: dict, phases: dict, real: bool) -> dict:
    """Tutto quello che la pagina mostra."""
    scripts, queue = c.load_scripts(), post_queue.load()
    agents = [{"id": a.id, "name": a.name, "job": a.job, **state["agents"].get(a.id, {"outcome": "mai", "kpis": [], "done": [], "human": [], "seconds": None, "at": "", "mock": False})} for a in cycle.ORDER]
    return {
        "at": c.now().isoformat(), "live": scheduler.is_live(), "real": real, "goal": phases["goal"], "phase": phases["current"], "phases": phases["phases"], "okr": okr.progress(), "road": road(found), "agents": agents, "runs": len(state["runs"]),
        "todo": cycle.todo(state, [a.id for a in cycle.ORDER]), "queue": queue_days(queue, scripts), "experiments": experiments(), "curves": curves("REAL" if c.P.metrics_real.exists() else "MOCK_ONLY", scripts), "months": months(),
        "offers": monetization.offers(monetization.measures()), "written": len([s for s in scripts if not s.endswith("T")]), "formats": c.FORMATS, "platforms": c.PLATFORM_NAMES,
    }  # fmt: skip


def build(state: dict | None = None, found: dict | None = None, phases: dict | None = None) -> Path:
    """Scrive la pagina e ne ritorna il percorso."""
    state = state or cycle.load_state()
    real = c.P.metrics_real.exists() or bool(followers.latest()) or bool(business.history())
    data = json.dumps(collect(state, found or projection.report(), phases or projection.phases(), real), ensure_ascii=False, separators=(",", ":"))
    page = (HERE / "dashboard.template.html").read_text(encoding="utf-8")
    page = page.replace("__FONT__", base64.b64encode(FONT.read_bytes()).decode()).replace("__DATA__", data.replace("<", "\\u003c"))
    path = c.P.root / "apps" / ("dashboard_reale.html" if real else "dashboard.html")
    c.write_text(path, page)
    return path


if __name__ == "__main__":
    c.load_env()
    print(f"Dashboard: {c.rel(build())}")
    sys.exit(0)
