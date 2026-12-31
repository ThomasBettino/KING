"""Attrezzi dei test: copia temporanea del progetto e piattaforme finte in locale. Nessuna richiesta esce dal computer."""
from __future__ import annotations

import atexit
import contextlib
import functools
import http.server
import io
import json
import os
import re
import shutil
import tempfile
import threading
import unittest
from datetime import date
from pathlib import Path
from unittest import mock
from urllib.parse import parse_qsl, urlsplit

from growth.analytics import import_metrics
from pipelines import build_calendar, kill_switch, launch, mock_metrics, pages, validate
from pipelines import common as c
from pipelines.autoposter import credentials, post_queue, scheduler, stories
from pipelines.autoposter.connectors import CONNECTORS
from pipelines.video_factory import factory, qa

KEYS = [key.name for group in credentials.GROUPS for key in group.keys]
DROP = object()  # risposta speciale: il server chiude la connessione senza rispondere
FIRST = date(2027, 1, 1)
PLAN = Path(__file__).with_name("piano")  # calendario, prove e regole dei mesi com'erano prima della partenza


@functools.lru_cache(maxsize=1)
def project() -> Path:
    """Una copia di growth/ com'è adesso, senza video e senza numeri dell'account."""
    root = Path(tempfile.mkdtemp(prefix="growth-modello-"))
    atexit.register(shutil.rmtree, root, ignore_errors=True)
    skip = shutil.ignore_patterns("media_ready", "data", "reports", "vo", "__pycache__", "*.py")
    shutil.copytree(c.REPO_ROOT / "growth", root / "growth", ignore=skip)
    (root / "pipelines").mkdir()
    for name in ("diagnostic_rules.json", "diagnostic_rules_extra.json"):
        shutil.copy(c.REPO_ROOT / "pipelines" / name, root / "pipelines")
    return root


@functools.lru_cache(maxsize=1)
def model() -> Path:
    """Lo stesso progetto con un piano che non cambia mai: comincia il 1° gennaio e ha i suoi 28 video. Quello vero si muove a ogni
    video aggiunto, e lo controlla test_piano."""
    root, before = Path(tempfile.mkdtemp(prefix="growth-fermo-")), c.P.root
    atexit.register(shutil.rmtree, root, ignore_errors=True)
    shutil.copytree(project(), root, dirs_exist_ok=True)
    for path in [*(root / "growth" / "calendar").glob("*.json"), *(root / "growth" / "scripts").glob("LOTTO-*.md")]:
        path.unlink()
    shutil.copytree(PLAN, root / "growth", dirs_exist_ok=True)
    c.set_root(root)
    try:
        with mock.patch.dict(os.environ, {"GROWTH_NOW": f"{FIRST}T00:00:00"}):
            launch.move_window(FIRST)
            slots = [s for d in c.calendar_days() for s in d["slots"] if s["status"] == "SCRIPTED"]
            planned = {s["content_id"] for s in slots} | {p["content_id"] for s in slots for p in s["posts"].values() if "content_id" in p}
            for sid in set(c.load_scripts()) - planned:
                (c.P.scripts / f"{sid}.json").unlink()
            for path in c.calendar_files():
                calendar = c.read_json(path)
                build_calendar.align(calendar, c.load_scripts())
                c.write_json(path, calendar)
            mock_metrics.write()
            pages.write()
    finally:
        c.set_root(before)
    return root


class Sandbox(unittest.TestCase):
    """Ogni test lavora su una copia di growth/, a un'ora fissa e senza chiavi vere."""

    now = "2027-01-02T12:00:00"
    source = staticmethod(model)

    def setUp(self):
        folder = tempfile.TemporaryDirectory(prefix="growth-test-")
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        shutil.copytree(self.source(), self.root, dirs_exist_ok=True)
        clean = {k: v for k, v in os.environ.items() if k not in KEYS}
        env = mock.patch.dict(os.environ, {**clean, "GROWTH_NOW": self.now, "KOKORO_DIR": str(self.root / "voce"), "no_proxy": "127.0.0.1", "NO_PROXY": "127.0.0.1"}, clear=True)
        env.start()
        self.addCleanup(env.stop)
        self.addCleanup(c.set_root, c.P.root)
        c.set_root(self.root)

    def at(self, moment: str) -> None:
        os.environ["GROWTH_NOW"] = moment

    def ready_video(self, sid: str, hook: str, **over) -> Path:
        """Un video già pronto e valido per la coda, senza passare da ffmpeg."""
        script = c.load_scripts()[sid]
        folder = factory.folder(sid, hook)
        folder.mkdir(parents=True, exist_ok=True)
        (folder / "video.mp4").write_bytes(bytes(range(256)) * 400 + f"{sid}{hook}".encode())
        (folder / "cover.jpg").write_bytes(b"\xff\xd8 copertina")
        video = folder / "video.mp4"
        beats = [{k: b[k] for k in ("role", "start", "end", "voice")} for b in c.timeline(script, hook)]
        meta = {
            "video_id": factory.video_id(sid, hook), "content_id": sid, "hook": hook, "format": script["format"], "niche": script["niche"], "title": script["title"],
            "script_hash": factory.script_hash(script), "publishable": True, "blockers": [], "ai_generated": True, "cover_ms": 1400, "beats": beats, "platforms": script["platforms"],
            "voice": {"engine": "prova", "synthetic": True}, "file": {"sha256": qa.sha256(video), "size_bytes": video.stat().st_size, "duration_s": beats[-1]["end"]}, **over,
        }  # fmt: skip
        c.write_json(folder / "metadata.json", meta)
        validate.confirm_facts(script)
        return folder

    def ready_story(self, item: dict) -> None:
        """Una storia già prodotta, tagliata dal Reel presente adesso."""
        path = stories.asset(item)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(b"storia")
        reel = qa.load_metadata(factory.folder(item["content_id"], item["hook"])) if item["story"]["type"] == "teaser" else None
        meta = {"story": item["story"], "reel_sha256": reel and reel["file"]["sha256"], "blockers": [], "ai_generated": True, "file": {"duration_s": 7, "size_bytes": 6}}
        c.write_json(path.parent / "metadata.json", meta)

    def item(self, status: str = "ready", platform: str = "youtube", sid: str = "QR-001", hook: str = "A", when: str = "2027-01-02T12:00:00", **over) -> dict:
        """Una voce di coda scritta sul disco."""
        ident = c.post_id(when[:10], platform, sid, hook)
        item = post_queue.new_item(ident, platform, sid, hook, c.parse_dt(when).isoformat())
        item.update(status=status, **over)
        queue = post_queue.load()
        queue["items"][ident] = item
        post_queue.save(queue)
        return item

    def queued(self, ident: str) -> dict:
        return post_queue.load()["items"][ident]

    def command(self, *args) -> tuple:
        """Un comando di «python3 -m pipelines.autoposter»: codice d'uscita e testo stampato."""
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = scheduler.main(list(args))
        return code, out.getvalue()


class Project(Sandbox):
    """Come Sandbox, ma con il calendario e gli script di adesso: controlla i contenuti, non il codice."""

    source = staticmethod(project)

    @property
    def now(self) -> str:
        return f"{c.day_one()}T00:00:00"  # il primo mattino del piano: così si guardano tutti i giorni


class FedSandbox(Sandbox):
    """Con dati «veri» generati qui, per provare verdetti e prove successive."""

    def write_scripts(self) -> None:
        """Completa gli argomenti del catalogo con copie degli script pronti: servono settimane di dati."""
        scripts = c.load_scripts()
        for ident, topic in c.load_backlog().items():
            if ident not in scripts:
                scripts[ident] = {**scripts[{"QR": "QR-001", "SM": "SM-001", "CR": "CR-001"}[ident[:2]]], "id": ident, "title": topic["title"]}
        self.scripts = scripts

    def feed(self, until: str, **quality) -> None:
        """quality["SM"] = 0.5 dimezza quota guardata e condivisioni di quel format."""
        self.write_scripts()
        rows, _ = mock_metrics.generate(c.read_json(c.P.calendar / "2027-01.json"), self.scripts, until, seed=3)
        for row in rows:
            factor = quality.get(row["content_id"][:2], 1.0)
            row.update(dataset="REAL", eligibility_flags="", avg_watch_s=round(float(row["avg_watch_s"]) * factor, 2), shares=round(int(row["shares"]) * factor**2))
        import_metrics.add_real([import_metrics.normalise(r) for r in rows])

    def run_switch(self, write=True) -> str:
        said = []
        kill_switch.run("REAL", write, said.append)
        return "\n".join(said)


class Request:
    def __init__(self, handler, body: bytes):
        url = urlsplit(handler.path)
        self.method, self.path, self.query = handler.command, url.path, dict(parse_qsl(url.query))
        self.headers, self.body = handler.headers, body

    @property
    def form(self) -> dict:
        return dict(parse_qsl(self.body.decode()))

    @property
    def json(self):
        return json.loads(self.body)

    def __repr__(self):
        return f"{self.method} {self.path}"


class FakeApi:
    """Server locale. on("POST", "/percorso", risposta): dict = 200, (stato, dict[, intestazioni]), funzione(richiesta),
    DROP, oppure una lista di risposte da dare una dopo l'altra (l'ultima si ripete)."""

    def __init__(self):
        self.routes, self.seen, self.cut_after = [], [], None
        fake = self

        class Handler(http.server.BaseHTTPRequestHandler):
            def handle_any(self):
                size = int(self.headers.get("Content-Length") or 0)
                if fake.cut_after is not None and size > fake.cut_after:  # rete caduta a metà del caricamento
                    fake.seen.append(Request(self, self.rfile.read(fake.cut_after)))
                    fake.cut_after = None
                    self.close_connection = True
                    self.connection.close()
                    return
                request = Request(self, self.rfile.read(size))
                fake.seen.append(request)
                answer = fake.answer(request)
                if answer is DROP:
                    self.close_connection = True
                    self.connection.close()
                    return
                status, data, headers = (200, answer, {}) if isinstance(answer, dict) else (*answer, {})[:3]
                raw = data if isinstance(data, bytes) else json.dumps(data).encode()
                self.send_response(status)
                for key, value in {"Content-Type": "application/json", "Content-Length": str(len(raw)), **headers}.items():
                    self.send_header(key, value)
                self.end_headers()
                self.wfile.write(raw)

            do_GET = do_POST = do_PUT = handle_any

            def log_message(self, *args):
                pass

        self.server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.server.handle_error = lambda *args: None  # le cadute volute non sporcano l'uscita dei test
        self.url = f"http://127.0.0.1:{self.server.server_port}"
        threading.Thread(target=self.server.serve_forever, kwargs={"poll_interval": 0.02}, daemon=True).start()

    def on(self, method: str, pattern: str, answer) -> None:
        """L'ultima regola aggiunta vince."""
        self.routes.insert(0, [method, re.compile(pattern + "$"), list(answer) if isinstance(answer, list) else answer])

    def answer(self, request: Request):
        for method, pattern, answer in self.routes:
            if method == request.method and pattern.match(request.path):
                if isinstance(answer, list):
                    answer = answer.pop(0) if len(answer) > 1 else answer[0]
                return answer(request) if callable(answer) else answer
        return 404, {"error": {"message": f"percorso non previsto dal test: {request}", "code": 404}}

    def calls(self, method: str, pattern: str) -> list:
        return [r for r in self.seen if r.method == method and re.match(pattern + "$", r.path)]

    def close(self) -> None:
        self.server.shutdown()
        self.server.server_close()


def claude_says(answer, stop: str = "end_turn", container: str = "") -> tuple:
    """Risposta in streaming di Claude. answer: dati (diventano un blocco di testo JSON) oppure la lista dei blocchi."""
    blocks = answer if isinstance(answer, list) else [{"type": "text", "text": json.dumps(answer, ensure_ascii=False)}]
    usage = {"input_tokens": 1, "output_tokens": 1}
    events = [{"type": "message_start", "message": {"id": "m", "type": "message", "role": "assistant", "model": "x", "content": [], "stop_reason": None, "stop_sequence": None, "usage": usage}}]
    for n, block in enumerate(blocks):
        text = block["type"] == "text"
        events.append({"type": "content_block_start", "index": n, "content_block": {**block, "text": ""} if text else block})
        if text:
            events.append({"type": "content_block_delta", "index": n, "delta": {"type": "text_delta", "text": block["text"]}})
        events.append({"type": "content_block_stop", "index": n})
    delta = {"stop_reason": stop, "stop_sequence": None, **({"container": {"id": container, "expires_at": "2027-01-01T00:00:00Z"}} if container else {})}
    events += [{"type": "message_delta", "delta": delta, "usage": usage}, {"type": "message_stop"}]
    return 200, "".join(f"event: {e['type']}\ndata: {json.dumps(e, ensure_ascii=False)}\n\n" for e in events).encode(), {"Content-Type": "text/event-stream"}


class LiveSandbox(Sandbox):
    """Come Sandbox, con chiavi finte e i connettori puntati sul server locale."""

    def setUp(self):
        super().setUp()
        self.api = FakeApi()
        self.addCleanup(self.api.close)
        os.environ.update(
            DRY_RUN="false", YOUTUBE_CLIENT_ID="yt-client", YOUTUBE_CLIENT_SECRET="yt-secret-0001", YOUTUBE_REFRESH_TOKEN="yt-refresh-0001", META_ACCESS_TOKEN="meta-token-0001", IG_USER_ID="178400",
            TIKTOK_CLIENT_KEY="tt-key-000001", TIKTOK_CLIENT_SECRET="tt-secret-0001", TIKTOK_REFRESH_TOKEN="tt-refresh-0001",
        )  # fmt: skip
        fast = {"poll_seconds": 0, "poll_max": 5}
        changes = {
            "youtube": {"api": f"{self.api.url}/yt", "upload": f"{self.api.url}/ytup", "token_url": f"{self.api.url}/token", "analytics": f"{self.api.url}/yta"},
            "instagram": {"api": f"{self.api.url}/ig", "upload_host": "127.0.0.1", **fast},
            "tiktok": {"api": f"{self.api.url}/tt", **fast},
        }
        for platform, values in changes.items():
            for name, value in values.items():
                patch = mock.patch.object(CONNECTORS[platform], name, value)
                patch.start()
                self.addCleanup(patch.stop)
        sleep = mock.patch("time.sleep")
        sleep.start()
        self.addCleanup(sleep.stop)
        self.youtube_ok()
        self.instagram_ok()
        self.tiktok_ok()

    def youtube_ok(self):
        api = self.api
        api.on("POST", "/token", {"access_token": "yt-access-0001", "expires_in": 3600})
        api.on("GET", "/yt/channels", {"items": [{"id": "CANALE", "snippet": {"title": "Quanto Resta"}}]})
        api.on("POST", "/ytup/videos", (200, {}, {"Location": f"{api.url}/sessione/1"}))
        api.on("PUT", "/sessione/1", (200, {"id": "VIDEO1"}))
        api.on("POST", "/yt/commentThreads", {"id": "commento-mio"})
        api.on("GET", "/yt/videos", {"items": [{"processingDetails": {"processingStatus": "succeeded"}, "status": {"privacyStatus": "public", "uploadStatus": "processed"}}]})
        api.on("POST", "/ytup/thumbnails/set", {})

    def instagram_ok(self):
        api = self.api
        api.on("GET", "/ig/178400", {"username": "quantoresta"})
        api.on("GET", "/ig/178400/content_publishing_limit", {"data": [{"quota_usage": 3, "config": {"quota_total": 100}}]})
        api.on("POST", "/ig/178400/media", {"id": "CONT1", "uri": f"{api.url}/rupload/CONT1"})
        api.on("POST", "/rupload/CONT1", {"success": True})
        api.on("GET", "/ig/CONT1", [{"status_code": "IN_PROGRESS"}, {"status_code": "FINISHED"}])
        api.on("POST", "/ig/178400/media_publish", {"id": "MEDIA1"})
        api.on("GET", "/ig/MEDIA1", {"permalink": "https://www.instagram.com/reel/x/"})
        api.on("POST", "/ig/MEDIA1/comments", {"id": "commento-mio"})

    def tiktok_ok(self):
        api = self.api
        api.on("POST", "/tt/oauth/token/", {"access_token": "tt-access-0001", "refresh_token": "tt-refresh-0001", "expires_in": 86400})
        api.on("POST", "/tt/post/publish/creator_info/query/", self.tt({"creator_username": "quantoresta", "privacy_level_options": ["PUBLIC_TO_EVERYONE", "SELF_ONLY"], "max_video_post_duration_sec": 600, "duet_disabled": True}))
        for path in ("video", "inbox/video"):
            api.on("POST", f"/tt/post/publish/{path}/init/", self.tt({"publish_id": "PUB1", "upload_url": f"{api.url}/ttup"}))
        api.on("PUT", "/ttup", (201, {}))
        api.on("POST", "/tt/post/publish/status/fetch/", [self.tt({"status": "PROCESSING_UPLOAD"}), self.tt({"status": "SEND_TO_USER_INBOX"})])

    @staticmethod
    def tt(data: dict) -> dict:
        return {"data": data, "error": {"code": "ok"}}
