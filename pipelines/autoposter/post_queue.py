"""Coda di pubblicazione: draft, ready, scheduled, published, failed.

draft      manca qualcosa (script, video, conferma dei fatti): il perché è in "reasons"
ready      tutto pronto, aspetta l'orario
scheduled  consegnato con il suo orario (YouTube, o Buffer se c'è "via"), oppure bozza nell'app (TikTok)
published  online
failed     tentativi finiti, rifiuto della piattaforma o slot perso
"""
from __future__ import annotations

import json
import os
import time
from datetime import timedelta

from pipelines import common as c
from pipelines import validate
from pipelines.video_factory import factory, qa

MOVES = {
    "draft": {"ready", "published", "failed"},
    "ready": {"draft", "scheduled", "published", "failed"},
    "scheduled": {"ready", "published", "failed"},
    "failed": {"draft", "ready", "published"},
    "published": set(),
}
HORIZON_DAYS, BACK_DAYS = 7, 2
GRACE_HOURS = 3  # computer spento: entro tre ore si pubblica in ritardo, poi lo slot è perso


class Locked(RuntimeError):
    pass


class Lock:
    """Un solo processo alla volta sulla coda: due cron sovrapposti farebbero doppioni."""

    stale_after = 45 * 60

    def __init__(self):
        self.path = c.P.state / ".lock"

    def __enter__(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        for _ in range(2):
            try:
                fd = os.open(self.path, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
                os.write(fd, str(os.getpid()).encode())
                os.close(fd)
                return self
            except FileExistsError:
                if time.time() - self.path.stat().st_mtime < self.stale_after:
                    raise Locked("un altro processo sta lavorando sulla coda") from None
                self.path.unlink(missing_ok=True)
        raise Locked("coda occupata")

    def __exit__(self, *exc):
        self.path.unlink(missing_ok=True)


def load() -> dict:
    return c.read_json(c.P.queue) if c.P.queue.exists() else {"schema_version": "2026.1", "items": {}}


def save(queue: dict) -> None:
    queue["items"] = dict(sorted(queue["items"].items(), key=lambda kv: (kv[1]["publish_at"], kv[0])))
    c.write_json(c.P.queue, queue)


def log(event: str, item: dict | None = None, **extra) -> None:
    """Una riga JSON per evento in pipelines/state/autoposter.log.jsonl (fuori da git)."""
    row = {"at": c.now().isoformat(), "event": event}
    if item:
        row.update(post=item["id"], platform=item["platform"], status=item["status"])
    c.P.state.mkdir(parents=True, exist_ok=True)
    with open(c.P.state / "autoposter.log.jsonl", "a", encoding="utf-8") as fh:
        fh.write(json.dumps({**row, **extra}, ensure_ascii=False) + "\n")


def move(item: dict, status: str, note: str = "") -> None:
    if status == item["status"]:
        return
    if status not in MOVES[item["status"]]:
        raise ValueError(f"{item['id']}: passaggio non ammesso da {item['status']} a {status}")
    item["history"] = (item.get("history") or [])[-9:] + [{"at": c.now().isoformat(), "from": item["status"], "to": status, **({"note": note} if note else {})}]
    item["status"] = status
    log("stato", item, note=note)


def new_item(ident: str, platform: str, content: str, hook: str, when: str, kind: str = "feed", **extra) -> dict:
    return {
        "id": ident, "kind": kind, "platform": platform, "content_id": content, "hook": hook, "publish_at": when, "status": "draft",
        "reasons": [], "attempts": 0, "next_try": None, "last_error": None, "in_flight": None, "remote_id": None, "url": None,
        "published_at": None, "history": [], **extra,
    }  # fmt: skip


def at(day: str, clock: str) -> str:
    return c.parse_dt(f"{day}T{clock}:00").isoformat()


def expected(extra: str | None = None) -> dict:
    """I post previsti dal calendario fra due giorni fa e una settimana avanti, più il giorno `extra`."""
    today, out = c.now().date(), {}
    wanted = {(today + timedelta(days=n)).isoformat() for n in range(-BACK_DAYS, HORIZON_DAYS + 1)} | {extra}
    for path in c.calendar_files():
        calendar = c.read_json(path)
        for day, slot, platform, post in c.iter_posts(calendar):
            if day["date"] in wanted:
                content = post.get("content_id", slot["content_id"])
                ident = c.post_id(day["date"], platform, content, post["hook"])
                out[ident] = new_item(ident, platform, content, post["hook"], at(day["date"], post["time"]))
        for day in calendar["days"]:
            if day["date"] in wanted:
                for story in day.get("stories", []):
                    ident = f"{day['date']}_storia_{story['type']}"
                    out[ident] = new_item(ident, "instagram", story["content_id"], story.get("hook", "A"), at(day["date"], story["time"]), "story", story=story)
    return out


def follows_calendar(item: dict) -> bool:
    """Non ancora partito: orario e presenza in coda li decide il calendario. Chi è stato rimesso in fila a mano invece esce appena può."""
    return item["status"] in ("draft", "ready") and not item["in_flight"] and not item.get("by_hand")


def sync(queue: dict, extra: str | None = None) -> None:
    """Allinea la coda al calendario. Ciò che è già partito, o rimesso in fila a mano, non si tocca."""
    items, wanted = queue["items"], expected(extra)
    for ident, fresh in wanted.items():
        if ident not in items:
            items[ident] = fresh
        elif follows_calendar(items[ident]):
            items[ident].update({k: fresh[k] for k in ("publish_at", "content_id", "hook", "story") if k in fresh})  # il nome di una storia non dice di quale Reel parla
    for ident in [i for i, x in items.items() if i not in wanted]:
        if follows_calendar(items[ident]):
            del items[ident]  # slot riassegnato dal kill switch, oppure passato senza partire


def eligibility(item: dict, script: dict, meta: dict, queue: dict) -> list:
    """Le quattro bandiere di diagnostic_rules.json, controllate prima di pubblicare."""
    flags = []
    if item["kind"] == "feed":
        path = factory.folder(item["content_id"], item["hook"]) / "video.mp4"
        if qa.sha256(path) != meta["file"]["sha256"]:
            flags.append("has_watermark: il file non è quello prodotto dalla pipeline")
        for other in queue["items"].values():
            same = (other["platform"], other["content_id"], other["hook"], other["kind"]) == (item["platform"], item["content_id"], item["hook"], "feed")
            if other["id"] != item["id"] and same and other["status"] in ("published", "scheduled"):
                flags.append(f"is_repost: stesso video già uscito ({other['id']})")
        if meta["voice"]["synthetic"] and not meta["ai_generated"]:
            flags.append("unlabeled_ai: voce sintetica non dichiarata")
    if script["niche"] not in c.NICHES:
        flags.append("topic_mismatch: nicchia fuori dal cluster dell'account")
    return flags


def is_card(item: dict) -> bool:
    """Sondaggio o domanda: una storia che non cita dati, quindi non dipende dallo script."""
    return item["kind"] == "story" and item["story"]["type"] != "teaser"


def _script_reasons(item: dict, scripts: dict, queue: dict) -> list:
    script = scripts.get(item["content_id"])
    if not script:
        return ["script da scrivere"]
    if item["platform"] not in validate.script_platforms(script):
        return [f"contenuto escluso da {c.PLATFORM_NAMES[item['platform']]}"]
    report, out = validate.check_script(script), []
    if not report.ok:
        out.append(f"script non valido: {report.errors[0]}")
    pending = len(validate.facts_pending(script))
    if pending:
        out.append(f"{pending} {'fatto' if pending == 1 else 'fatti'} da confermare: python3 -m pipelines.autoposter fatti {script['id']}")
    if not factory.is_current(script, item["hook"]):
        out.append("video da produrre")
    elif item["kind"] == "feed":
        factory.refresh_papers(script, item["hook"])
        meta = qa.load_metadata(factory.folder(item["content_id"], item["hook"]))
        out += meta["blockers"] + eligibility(item, script, meta, queue)
    return out


def _story_is_current(item: dict, meta: dict | None) -> bool:
    """Un teaser vale solo se è stato tagliato dal Reel di adesso."""
    if not meta or meta["story"] != item["story"]:
        return False
    reel = None if is_card(item) else qa.load_metadata(factory.folder(item["content_id"], item["hook"]))
    return not reel or meta.get("reel_sha256") == reel["file"]["sha256"]


def reasons(item: dict, scripts: dict, queue: dict) -> list:
    """Che cosa manca perché il post possa uscire. Lista vuota: è pronto."""
    out = [] if is_card(item) else _script_reasons(item, scripts, queue)
    if item["kind"] == "story":
        meta = qa.load_metadata(c.P.media / "storie" / item["id"])
        out += meta["blockers"] if _story_is_current(item, meta) else ["storia da produrre"]
    if c.env_flag("REQUIRE_APPROVAL", False) and not item.get("approved"):
        out.append(f"da approvare: python3 -m pipelines.autoposter approva {item['publish_at'][:10]}")
    return out


def reel_is_out(item: dict, queue: dict) -> bool:
    """Teaser e domanda rimandano a un Reel: escono solo se quel Reel è online."""
    if item["kind"] != "story" or item["story"]["type"] == "poll":
        return True
    reels = [x for x in queue["items"].values() if x["platform"] == "instagram" and x["kind"] == "feed" and x["status"] == "published"]
    return any(item["story"]["type"] == "question" or x["content_id"] == item["content_id"] for x in reels)


def refresh(queue: dict, scripts: dict) -> None:
    """Ricalcola draft / ready per tutto ciò che non è ancora partito."""
    for item in queue["items"].values():
        if item["status"] in ("draft", "ready") and not item["in_flight"]:
            item["reasons"] = reasons(item, scripts, queue)
            move(item, "draft" if item["reasons"] else "ready")
