"""Instagram Graph API (accesso con Facebook): Reels, Storie, commenti.

https://developers.facebook.com/documentation/instagram-platform/content-publishing
"""
from __future__ import annotations

import os
import time
from urllib.parse import urlsplit

from pipelines import common as c
from pipelines.autoposter.connectors.base import ApiError, Connector, call

VERSION = "v27.0"


class Instagram(Connector):
    platform = "instagram"
    required = ("META_ACCESS_TOKEN", "IG_USER_ID")
    api = f"https://graph.facebook.com/{VERSION}"
    upload_host = "rupload.facebook.com"
    has_insights = True
    poll_seconds, poll_max = 5, 60
    _name = ""

    def headers(self) -> dict:
        return {"Authorization": f"Bearer {os.environ['META_ACCESS_TOKEN']}"}

    @property
    def user(self) -> str:
        return os.environ["IG_USER_ID"]

    def plan(self, item, meta):
        label = {"is_ai_generated": "true"} if meta["ai_generated"] else {}
        if item["kind"] == "story":
            return {"media_type": "STORIES", "upload_type": "resumable", **label}
        copy = meta["platforms"]["instagram"]
        out = {"media_type": "REELS", "upload_type": "resumable", "share_to_feed": "true", "caption": caption(copy), "thumb_offset": meta["cover_ms"], **label}
        base = os.environ.get("MEDIA_PUBLIC_BASE_URL", "").rstrip("/")
        if base:  # copertina come file a parte: Instagram la scarica da un indirizzo pubblico
            out["cover_url"] = f"{base}/{meta['video_id']}/cover.jpg"
        return out

    def publish(self, item, meta, video, save, when=None):
        flight = item.get("in_flight") or {}
        container = flight.get("container")
        if not container:
            self._check_quota()
            _, _, data = call("POST", f"{self.api}/{self.user}/media", form=self.plan(item, meta), headers=self.headers())
            container, target = data["id"], data["uri"]
            if urlsplit(target).hostname != self.upload_host:  # il token va solo a Meta
                raise ApiError(f"indirizzo di caricamento inatteso: {urlsplit(target).hostname}")
            with open(video, "rb") as fh:
                blob = fh.read()
            headers = {"Authorization": f"OAuth {os.environ['META_ACCESS_TOKEN']}", "offset": "0", "file_size": str(len(blob)), "Content-Type": "application/octet-stream"}
            call("POST", target, headers=headers, data=blob, timeout=300)
            save("container", container=container)
        self._wait(container)
        save("publish", container=container, started=c.now().isoformat())
        _, _, data = call("POST", f"{self.api}/{self.user}/media_publish", form={"creation_id": container}, headers=self.headers(), timeout=120, commits=True)
        return self._result(data["id"])

    def _check_quota(self) -> None:
        _, _, data = call("GET", f"{self.api}/{self.user}/content_publishing_limit", params={"fields": "quota_usage,config"}, headers=self.headers())
        row = (data.get("data") or [{}])[0]
        if row.get("quota_usage", 0) >= row.get("config", {}).get("quota_total", 100):
            raise ApiError("limite di pubblicazioni Instagram nelle 24 ore raggiunto", retry=True)

    def _wait(self, container: str) -> None:
        """Instagram elabora il video: si aspetta FINISHED prima di pubblicare."""
        for _ in range(self.poll_max):
            _, _, data = call("GET", f"{self.api}/{container}", params={"fields": "status_code,status"}, headers=self.headers())
            code = data.get("status_code")
            if code in ("FINISHED", "PUBLISHED"):
                return
            if code in ("ERROR", "EXPIRED"):
                raise ApiError(f"Instagram ha rifiutato il video ({code}): {data.get('status', '')}", code=code)
            time.sleep(self.poll_seconds)
        raise ApiError("Instagram sta ancora elaborando il video", retry=True)

    def _result(self, media_id: str) -> dict:
        try:
            _, _, data = call("GET", f"{self.api}/{media_id}", params={"fields": "permalink"}, headers=self.headers())
        except ApiError:  # il post è uscito: il link si può recuperare dopo
            data = {}
        return {"state": "published", "remote_id": media_id, "url": data.get("permalink")}

    def resolve(self, item):
        flight = item.get("in_flight") or {}
        if not flight.get("container"):
            return {"state": "retry"}
        _, _, data = call("GET", f"{self.api}/{flight['container']}", params={"fields": "status_code"}, headers=self.headers())
        if data.get("status_code") != "PUBLISHED":
            return {"state": "retry"}  # il contenitore è salvato: si riprende da lì
        edge = "stories" if item["kind"] == "story" else "media"
        _, _, data = call("GET", f"{self.api}/{self.user}/{edge}", params={"fields": "id,timestamp,permalink", "limit": 10}, headers=self.headers())
        started = c.parse_dt(flight["started"]) if flight.get("started") else None
        for media in data.get("data", []):
            if started is None or (c.parse_dt(fix_stamp(media["timestamp"])) - started).total_seconds() >= -120:
                return {"state": "published", "remote_id": media["id"], "url": media.get("permalink")}
        return None

    def username(self) -> str:
        if not self._name:
            _, _, data = call("GET", f"{self.api}/{self.user}", params={"fields": "username"}, headers=self.headers())
            self._name = data["username"]
        return self._name

    def whoami(self):
        return "@" + self.username()

    def find(self, url):
        """Il link di un Reel non contiene l'id che serve all'API: si cerca fra gli ultimi pubblicati."""
        code = super().find(url)
        if self.missing() or not code:
            return None
        _, _, data = call("GET", f"{self.api}/{self.user}/media", params={"fields": "id,permalink", "limit": 50}, headers=self.headers())
        return next((m["id"] for m in data.get("data", []) if super(Instagram, self).find(m.get("permalink", "")) == code), None)

    def followers(self):
        _, _, data = call("GET", f"{self.api}/{self.user}", params={"fields": "followers_count"}, headers=self.headers())
        return data.get("followers_count")

    # --- metriche: https://developers.facebook.com/documentation/instagram-platform/reference/instagram-media/insights ---

    def insights(self, item, duration):
        columns = {"views": "views", "reach": "reach", "likes": "likes", "comments": "comments", "shares": "shares", "saved": "saves", "ig_reels_avg_watch_time": "avg_watch_s", "reels_skip_rate": "skip_rate_3s_pct"}
        found = {}
        for asked in (list(columns), list(columns)[:-1]):  # lo skip è una metrica recente: se manca, le altre bastano
            try:
                _, _, data = call("GET", f"{self.api}/{item['remote_id']}/insights", params={"metric": ",".join(asked)}, headers=self.headers())
            except ApiError as exc:
                if exc.status == 400 and len(asked) == len(columns):
                    continue
                raise
            for row in data.get("data", []):
                value = (row.get("total_value") or (row.get("values") or [{}])[0]).get("value")
                if value is not None:
                    found[columns[row["name"]]] = value
            break
        if not found.get("views"):
            return None
        if found.get("avg_watch_s", 0) > duration * 10:  # in millisecondi
            found["avg_watch_s"] = found["avg_watch_s"] / 1000
        if 0 < found.get("skip_rate_3s_pct", 0) <= 1:  # scritto come frazione
            found["skip_rate_3s_pct"] *= 100
        return found

    # --- commenti ---

    def first_comment(self, item, text):
        _, _, data = call("POST", f"{self.api}/{item['remote_id']}/comments", form={"message": text}, headers=self.headers(), commits=True)
        return data["id"]

    def comments(self, item, known=frozenset(), pages: int = 5) -> list:
        """Commenti dal più recente. Si ferma alla prima pagina già tutta letta (known: id noti)."""
        me, out, after = self.username(), [], None

        def is_mine(row):
            return (row.get("from") or {}).get("id") == self.user or me in (row.get("username"), (row.get("from") or {}).get("username"))

        for _ in range(pages):
            params = {"fields": "id,text,timestamp,like_count,hidden,username,from,replies{username,from}", "limit": 50, "after": after}
            _, _, data = call("GET", f"{self.api}/{item['remote_id']}/comments", params=params, headers=self.headers())
            page = [row for row in data.get("data", []) if not is_mine(row)]
            for row in page:
                answers = (row.get("replies") or {}).get("data", [])
                out.append({"id": row["id"], "text": row.get("text", ""), "likes": row.get("like_count", 0), "replies": len(answers), "at": fix_stamp(row["timestamp"]), "answered": any(map(is_mine, answers)), "hidden": row.get("hidden", False)})
            paging = data.get("paging") or {}
            after = (paging.get("cursors") or {}).get("after") if paging.get("next") else None
            if not after or all(row["id"] in known for row in page):
                break
        return out

    def reply(self, comment_id: str, text: str) -> str:
        _, _, data = call("POST", f"{self.api}/{comment_id}/replies", form={"message": text}, headers=self.headers(), commits=True)
        return data["id"]

    def hide(self, comment_id: str) -> None:
        """Nascosto, non cancellato: si può rimettere visibile dall'app."""
        call("POST", f"{self.api}/{comment_id}", form={"hide": "true"}, headers=self.headers())


def fix_stamp(stamp: str) -> str:
    """Meta scrive +0000, Python fino alla 3.10 vuole +00:00."""
    return stamp[:-2] + ":" + stamp[-2:] if stamp[-5] in "+-" else stamp


def caption(copy: dict) -> str:
    tags = " ".join(copy.get("hashtags", []))
    return f"{copy['caption']}\n\n{tags}".strip()
