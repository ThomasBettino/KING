"""TikTok Content Posting API: pubblicazione diretta oppure bozza nell'app.

https://developers.tiktok.com/docs/en/content-posting-api-reference-direct-post
Finché TikTok non ha verificato l'app, la pubblicazione diretta esce solo in privato:
con TIKTOK_MODE=inbox il video arriva nelle bozze dell'app e si pubblica con due tocchi.
"""
from __future__ import annotations

import os
import time

from pipelines import common as c
from pipelines.autoposter.connectors.base import ApiError, Connector, call, remember_secret

MAX_SINGLE_CHUNK = 64 * 1024 * 1024


class TikTok(Connector):
    platform = "tiktok"
    required = ("TIKTOK_CLIENT_KEY", "TIKTOK_CLIENT_SECRET", "TIKTOK_REFRESH_TOKEN", "TIKTOK_PRIVACY_LEVEL")
    api = "https://open.tiktokapis.com/v2"
    poll_seconds, poll_max = 5, 60
    _token = ("", 0.0)

    @property
    def inbox(self) -> bool:
        return os.environ.get("TIKTOK_MODE", "inbox").strip().lower() != "direct"

    def missing(self):
        keys = super().missing()
        return [k for k in keys if k != "TIKTOK_PRIVACY_LEVEL"] if self.inbox else keys

    # --- token: TikTok può sostituire il refresh token, quello nuovo va conservato ---

    @staticmethod
    def _store():
        return c.P.state / "tokens.json"

    def _refresh_token(self) -> str:
        first = os.environ["TIKTOK_REFRESH_TOKEN"]
        saved = c.read_json(self._store()) if self._store().exists() else {}
        # vale il token salvato, a meno che in .env ne sia stato messo uno diverso
        return saved["current"] if saved.get("from") == first[-8:] else first

    def headers(self) -> dict:
        value, expires = self._token
        if time.time() > expires - 60:
            used = remember_secret(self._refresh_token())
            form = {"client_key": os.environ["TIKTOK_CLIENT_KEY"], "client_secret": os.environ["TIKTOK_CLIENT_SECRET"], "grant_type": "refresh_token", "refresh_token": used}
            _, _, data = call("POST", f"{self.api}/oauth/token/", form=form)
            if "access_token" not in data:
                raise ApiError(f"TikTok non rinnova l'accesso: {data.get('error_description') or data.get('error')}. Rifare il consenso.")
            value = remember_secret(data["access_token"])
            self._token = (value, time.time() + data.get("expires_in", 86400))
            fresh = remember_secret(data.get("refresh_token", used))
            if fresh != used:
                c.write_json(self._store(), {"current": fresh, "from": os.environ["TIKTOK_REFRESH_TOKEN"][-8:], "at": c.now().isoformat()})
                os.chmod(self._store(), 0o600)
        return {"Authorization": f"Bearer {value}"}

    def _post(self, path: str, body: dict, commits: bool = False) -> dict:
        _, _, data = call("POST", f"{self.api}{path}", headers=self.headers(), body=body, commits=commits)
        err = data.get("error", {})
        if err.get("code", "ok") != "ok":
            raise ApiError(f"TikTok: {err.get('message') or err['code']}", retry=err["code"] in ("rate_limit_exceeded", "internal_error"), code=err["code"])
        return data["data"]

    # --- pubblicazione ---

    def plan(self, item, meta):
        copy, size = meta["platforms"]["tiktok"], meta["file"]["size_bytes"]
        source = {"source": "FILE_UPLOAD", "video_size": size, "chunk_size": size, "total_chunk_count": 1}
        if self.inbox:
            return {"source_info": source}
        post = {
            "title": f"{copy['caption']} {' '.join(copy.get('hashtags', []))}".strip(),
            "privacy_level": os.environ.get("TIKTOK_PRIVACY_LEVEL", "SELF_ONLY"),
            "disable_comment": False,
            "disable_duet": False,
            "disable_stitch": False,
            "video_cover_timestamp_ms": meta["cover_ms"],
            "is_aigc": bool(meta["ai_generated"]),
            "brand_content_toggle": False,
            "brand_organic_toggle": False,
        }
        return {"post_info": post, "source_info": source}

    def publish(self, item, meta, video, save, when=None):
        body = self.plan(item, meta)
        if meta["file"]["size_bytes"] > MAX_SINGLE_CHUNK:
            raise ApiError("video oltre 64 MB: ridurre la qualità di esportazione")
        username = None
        if not self.inbox:
            creator = self._post("/post/publish/creator_info/query/", {})
            username, info = creator.get("creator_username"), body["post_info"]
            if info["privacy_level"] not in creator.get("privacy_level_options", []):
                raise ApiError(f"TIKTOK_PRIVACY_LEVEL={info['privacy_level']} non è fra le opzioni dell'account: {', '.join(creator.get('privacy_level_options', []))}")
            if meta["file"]["duration_s"] > creator.get("max_video_post_duration_sec", 600):
                raise ApiError(f"video più lungo del limite dell'account ({creator['max_video_post_duration_sec']} s)")
            for key, flag in (("disable_comment", "comment_disabled"), ("disable_duet", "duet_disabled"), ("disable_stitch", "stitch_disabled")):
                info[key] = bool(creator.get(flag))
        path = "/post/publish/inbox/video/init/" if self.inbox else "/post/publish/video/init/"
        opened = self._post(path, body)
        save("upload", publish_id=opened["publish_id"], username=username)
        size = meta["file"]["size_bytes"]
        with open(video, "rb") as fh:
            headers = {"Content-Type": "video/mp4", "Content-Range": f"bytes 0-{size - 1}/{size}"}
            call("PUT", opened["upload_url"], headers=headers, data=fh.read(), timeout=300, commits=True)
        save("sent", publish_id=opened["publish_id"], username=username)
        for _ in range(self.poll_max):
            found = self._state(opened["publish_id"], username)
            if found["state"] == "failed":
                raise ApiError(found["error"])
            if found["state"] != "retry":
                return found
            time.sleep(self.poll_seconds)
        raise ApiError("TikTok sta ancora elaborando il video", retry=True, uncertain=True)

    def _state(self, publish_id: str, username: str | None) -> dict:
        data = self._post("/post/publish/status/fetch/", {"publish_id": publish_id})
        status = data.get("status")
        if status == "FAILED":
            return {"state": "failed", "error": f"TikTok ha rifiutato il video: {data.get('fail_reason')}"}
        if status == "SEND_TO_USER_INBOX":
            return {"state": "inbox", "remote_id": publish_id, "url": None}
        if status == "PUBLISH_COMPLETE":
            ids = data.get("publicaly_available_post_id") or data.get("publicly_available_post_id") or []
            url = f"https://www.tiktok.com/@{username}/video/{ids[0]}" if ids and username else None
            return {"state": "published", "remote_id": str(ids[0]) if ids else publish_id, "url": url}
        return {"state": "retry"}

    def resolve(self, item):
        flight = item.get("in_flight") or {}
        publish_id = flight.get("publish_id") or item.get("remote_id")
        if not publish_id:
            return {"state": "retry"}
        found = self._state(publish_id, flight.get("username"))
        if found["state"] == "retry" and flight.get("step") == "sent":
            return None  # inviato e in lavorazione: riaprire creerebbe un doppione
        return found

    def whoami(self):
        if self.inbox:
            self.headers()
            return "(token valido, modalità bozze)"
        return "@" + self._post("/post/publish/creator_info/query/", {}).get("creator_username", "?")
