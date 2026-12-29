"""FactoryAgent: dal calendario ai file pronti. Voce, montaggio, sottotitoli, copertina, controllo del ritmo. Non pubblica."""
from __future__ import annotations

import time
from datetime import timedelta

from agents.base import Agent, Context, Kpi, Result
from pipelines import common as c
from pipelines.autoposter import post_queue, scheduler
from pipelines.video_factory import factory, qa, voice
from tools import pacing, thumbnails

GOOD_PACE = 85


def notes_path():
    return c.P.state / "quality.json"


def pace(sid: str, hook: str, book: dict) -> dict:
    """Voto di ritmo del video, calcolato una volta sola per file."""
    folder = factory.folder(sid, hook)
    mark = qa.load_metadata(folder)["file"]["sha256"]
    if book.get(mark) is None:
        found = pacing.analyse(folder / "video.mp4")
        book[mark] = {"score": found["score"], "problems": found["problems"]}
    return book[mark]


def dress(script: dict, hook: str) -> bool:
    """Copertina ad alto contrasto al posto del fotogramma: si rifà quando cambia il video."""
    folder = factory.folder(script["id"], hook)
    done = folder / "copertine" / "copertine.json"
    if done.exists() and done.stat().st_mtime >= (folder / "metadata.json").stat().st_mtime:
        return False
    thumbnails.build(script, hook)
    return True


def run(ctx: Context) -> Result:
    scripts, made, seconds = c.load_scripts(), 0, 0.0
    start = c.parse_dt(f"{ctx.day}T00:00:00")
    with post_queue.Lock():
        queue = post_queue.load()
        post_queue.sync(queue, ctx.day)
        post_queue.refresh(queue, scripts)
        if ctx.render:
            clock = time.time()
            made = scheduler.produce(queue, scripts, start + timedelta(days=1), ctx.say, start)
            seconds = time.time() - clock
            post_queue.refresh(queue, scripts)
        post_queue.save(queue)

    wanted = sorted({(i["content_id"], i["hook"]) for i in queue["items"].values() if i["kind"] == "feed" and i["publish_at"][:10] == ctx.day})
    ready = [(sid, hook) for sid, hook in wanted if sid in scripts and factory.is_current(scripts[sid], hook)]
    old = c.read_json(notes_path()) if notes_path().exists() else {}
    pages = {"pace": old.get("pace", {}), "cost": old.get("cost", {})}
    covers = sum([dress(scripts[sid], hook) for sid, hook in ready])
    metas = [qa.load_metadata(factory.folder(sid, hook)) for sid, hook in ready]
    marks = [pace(sid, hook, pages["pace"]) for sid, hook in ready]
    if made and metas:
        pages["cost"] = {"seconds": round(seconds, 1), "video_seconds": round(sum(m["file"]["duration_s"] for m in metas), 1)}
    pages["pace"] = {m["file"]["sha256"]: mark for m, mark in zip(metas, marks)}
    c.write_json(notes_path(), pages)

    done = [f"{len(ready)} video pronti su {len(wanted)} per il {ctx.day}" + (f", {made} file prodotti adesso in {seconds:.0f} s" if made else "")]
    if covers:
        done.append(f"{covers} copertine nuove")
    for (sid, hook), mark in zip(ready, marks):
        if mark["score"] < GOOD_PACE:
            done.append(f"{sid} hook {hook}, ritmo {mark['score']}/100: {mark['problems'][0]}")
    human = []
    if not voice.publishable():
        human.append("La voce installata serve solo per le prove. Quella gratuita si scarica una volta: python3 -m pipelines.video_factory --scarica-voce")
    cost = pages["cost"]
    kpis = [
        Kpi("video pronti per la giornata in prova", len(ready) / len(wanted) if wanted else None, 1.0, "%"),
        Kpi("video senza difetti tecnici", sum(m["publishable"] for m in metas) / len(metas) if metas else None, 0.95, "%"),
        Kpi("ritmo medio", round(sum(m["score"] for m in marks) / len(marks)) if marks else None, GOOD_PACE, "su 100"),
        Kpi("secondi di calcolo per secondo di video", round(cost["seconds"] / cost["video_seconds"], 2) if cost.get("video_seconds") else None, 2.0, "s", "giù"),
    ]
    return Result(kpis, done, human, {"ready": [factory.video_id(*x) for x in ready]})


AGENT = Agent(
    "factory", "FactoryAgent", "Trasforma gli script in video verticali finiti, con copertina e controllo qualità.",
    ("scripts/", "calendar/", "library/presets.json"), ("media_ready/",), run,
)  # fmt: skip
