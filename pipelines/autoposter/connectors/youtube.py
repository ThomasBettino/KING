"""YouTube Data API v3: caricamento ripristinabile, programmazione nativa, copertina, commenti.

https://developers.google.com/youtube/v3/docs/videos/insert
"""
from __future__ import annotations

import os
import time
from datetime import timedelta

from pipelines import common as c
from pipelines.autoposter.connectors.base import ApiError, Connector, call, remember_secret

CATEGORY = {"soldi_lavoro": "27", "statistica_sociale": "27", "dilemmi_soldi": "22", "ai_tool": "28"}  # 27 Istruzione, 22 Persone e blog, 28 Scienza e tecnologia


class YouTube(Connector):
    platform = "youtube"
    required = ("YOUTUBE_CLIENT_ID", "YOUTUBE_CLIENT_SECRET", "YOUTUBE_REFRESH_TOKEN")
    native_schedule = True  # caricato prima e privato, esce all'ora esatta anche a computer spento
    api = "https://www.googleapis.com/youtube/v3"
    upload = "https://www.googleapis.com/upload/youtube/v3"
    token_url = "https://oauth2.googleapis.com/token"
    analytics = "https://youtubeanalytics.googleapis.com/v2"
    has_insights = True
    _token = ("", 0.0)
    _channel = ""

    def headers(self) -> dict:
        value, expires = self._token
        if time.time() > expires - 60:
            form = {"client_id": os.environ["YOUTUBE_CLIENT_ID"], "client_secret": os.environ["YOUTUBE_CLIENT_SECRET"], "refresh_token": os.environ["YOUTUBE_REFRESH_TOKEN"], "grant_type": "refresh_token"}
            try:
                _, _, data = call("POST", self.token_url, form=form)
            except ApiError as exc:
                if "invalid_grant" in str(exc) or exc.code == "invalid_grant":
                    raise ApiError("YOUTUBE_REFRESH_TOKEN scaduto o revocato: rifare il consenso (con l'app OAuth in modalità test dura 7 giorni, va messa in produzione)", exc.status) from None
                raise
            value = remember_secret(data["access_token"])
            self._token = (value, time.time() + data.get("expires_in", 3600))
        return {"Authorization": f"Bearer {value}"}

    def plan(self, item, meta):
        copy = meta["platforms"]["youtube"]
        status = {"privacyStatus": "public", "selfDeclaredMadeForKids": False, "containsSyntheticMedia": bool(meta["ai_generated"])}
        return {
            "snippet": {"title": copy["title"], "description": copy["description"], "tags": copy.get("tags", []), "categoryId": CATEGORY.get(meta["niche"], "22"), "defaultLanguage": "it", "defaultAudioLanguage": "it"},
            "status": status,
        }

    def publish(self, item, meta, video, save, when=None):
        body = self.plan(item, meta)
        if when:
            body["status"].update(privacyStatus="private", publishAt=c.utc_iso(when))
        size = os.path.getsize(video)
        headers = {**self.headers(), "X-Upload-Content-Type": "video/mp4", "X-Upload-Content-Length": str(size)}
        _, answer, _ = call("POST", f"{self.upload}/videos", params={"uploadType": "resumable", "part": "snippet,status"}, headers=headers, body=body)
        session = answer.get("Location")
        if not session:
            raise ApiError("YouTube non ha aperto la sessione di caricamento", retry=True)
        save("upload", session=session, size=size)
        found = self._send(session, video, size)
        return self._result(found["id"], "scheduled" if when else "published")

    def _send(self, session: str, video: str, size: int) -> dict:
        """Invia il file; se la rete cade chiede dove riprendere."""
        start = 0
        for attempt in range(4):
            with open(video, "rb") as fh:
                fh.seek(start)
                data = fh.read()
            headers = {"Content-Type": "video/mp4", "Content-Range": f"bytes {start}-{size - 1}/{size}"}
            try:
                status, answer, parsed = call("PUT", session, headers=headers, data=data, timeout=300, commits=True, accept=(308,))
            except ApiError as exc:
                if not exc.retry or attempt == 3:
                    raise
                time.sleep(min(2**attempt, 8))
                status, answer, parsed = self._ask(session, size)
            if status in (200, 201):
                return parsed
            start = int((answer.get("Range") or "bytes=0--1").rsplit("-", 1)[1] or -1) + 1
        raise ApiError("caricamento su YouTube interrotto più volte", retry=True, uncertain=True)

    def _ask(self, session: str, size: int):
        return call("PUT", session, headers={"Content-Range": f"bytes */{size}"}, data=b"", accept=(308,))

    def _result(self, vid: str, state: str) -> dict:
        return {"state": state, "remote_id": vid, "url": f"https://www.youtube.com/shorts/{vid}"}

    def resolve(self, item):
        flight = item.get("in_flight") or {}
        if item.get("remote_id"):  # programmato: è uscito?
            _, _, data = call("GET", f"{self.api}/videos", params={"part": "status", "id": item["remote_id"]}, headers=self.headers())
            if not data.get("items"):
                return {"state": "failed", "error": "il video non è più su YouTube"}
            status = data["items"][0]["status"]
            if status.get("uploadStatus") in ("failed", "rejected"):
                return {"state": "failed", "error": f"YouTube lo ha rifiutato: {status.get('rejectionReason') or status.get('failureReason')}"}
            if status["privacyStatus"] == "public":
                return self._result(item["remote_id"], "published")
            if c.now() - c.parse_dt(item["publish_at"]) > timedelta(hours=1):
                return {"state": "failed", "error": "un'ora dopo l'orario è ancora privato: controlla le restrizioni in YouTube Studio"}
            return self._result(item["remote_id"], "scheduled")
        if flight.get("session"):
            status, _, parsed = self._ask(flight["session"], flight["size"])
            if status in (200, 201):
                return self._result(parsed["id"], "scheduled" if flight.get("when") else "published")
            return {"state": "retry"}  # incompleto: nessun video creato
        return None

    def set_cover(self, item: dict, cover: str) -> bool:
        """Copertina: si può impostare solo a elaborazione finita."""
        _, _, data = call("GET", f"{self.api}/videos", params={"part": "processingDetails", "id": item["remote_id"]}, headers=self.headers())
        items = data.get("items") or [{}]
        if items[0].get("processingDetails", {}).get("processingStatus") != "succeeded":
            return False
        with open(cover, "rb") as fh:
            call("POST", f"{self.upload}/thumbnails/set", params={"videoId": item["remote_id"], "uploadType": "media"}, headers={**self.headers(), "Content-Type": "image/jpeg"}, data=fh.read(), timeout=120)
        return True

    def whoami(self):
        _, _, data = call("GET", f"{self.api}/channels", params={"part": "id,snippet", "mine": "true"}, headers=self.headers())
        if not data.get("items"):
            raise ApiError("l'account Google non ha un canale YouTube")
        return data["items"][0]["snippet"]["title"]

    def channel_id(self) -> str:
        if not self._channel:
            _, _, data = call("GET", f"{self.api}/channels", params={"part": "id", "mine": "true"}, headers=self.headers())
            self._channel = data["items"][0]["id"]
        return self._channel

    def followers(self):
        """Iscritti, arrotondati da YouTube a tre cifre significative."""
        _, _, data = call("GET", f"{self.api}/channels", params={"part": "statistics", "mine": "true"}, headers=self.headers())
        found = data["items"][0]["statistics"]
        return None if found.get("hiddenSubscriberCount") else int(found["subscriberCount"])

    # --- metriche: https://developers.google.com/youtube/analytics/channel_reports ---

    def _report(self, item: dict, metrics: str, dimensions: str | None = None) -> list:
        start = (c.parse_dt(item["published_at"]) - timedelta(days=1)).date()  # i giorni di Analytics sono quelli della California
        params = {"ids": "channel==MINE", "startDate": start.isoformat(), "endDate": c.now().date().isoformat(), "metrics": metrics, "dimensions": dimensions, "filters": f"video=={item['remote_id']}"}
        _, _, data = call("GET", f"{self.analytics}/reports", params=params, headers=self.headers())
        return data.get("rows") or []

    def insights(self, item, duration):
        names = ("views", "likes", "comments", "shares", "follows", "avg_watch_s")
        rows = self._report(item, "views,likes,comments,shares,subscribersGained,averageViewDuration")
        if not rows or not rows[0][0]:
            return None  # Analytics arriva con due o tre giorni di ritardo
        out = dict(zip(names, rows[0]))
        curve = [(share * duration, watched) for share, watched in sorted(self._report(item, "audienceWatchRatio", "elapsedVideoTimeRatio"))]
        if curve:
            third = min(curve, key=lambda p: abs(p[0] - 3))[1]  # YouTube non dà lo skip: è chi non c'è più al terzo secondo
            out.update(retention_curve=curve, skip_rate_3s_pct=min(max(100 * (1 - third), 0), 100), completion_rate_pct=min(100 * curve[-1][1], 100))
        who = dict(self._report(item, "views", "subscribedStatus"))
        if sum(who.values()):
            out["non_follower_reach_share_pct"] = 100 * who.get("UNSUBSCRIBED", 0) / sum(who.values())
        return out

    # --- commenti ---

    def first_comment(self, item, text):
        body = {"snippet": {"videoId": item["remote_id"], "topLevelComment": {"snippet": {"textOriginal": text}}}}
        _, _, data = call("POST", f"{self.api}/commentThreads", params={"part": "snippet"}, headers=self.headers(), body=body, commits=True)
        return data["id"]

    def comments(self, item, known=frozenset(), pages: int = 5) -> list:
        """Commenti dal più recente. Si ferma alla prima pagina già tutta letta (known: id noti)."""
        mine, out, token = self.channel_id(), [], None
        for _ in range(pages):
            params = {"part": "snippet,replies", "videoId": item["remote_id"], "order": "time", "maxResults": 100, "textFormat": "plainText", "pageToken": token}
            _, _, data = call("GET", f"{self.api}/commentThreads", params=params, headers=self.headers())
            page = [self._comment(thread, mine) for thread in data.get("items", [])]
            out += [row for row in page if row]
            token = data.get("nextPageToken")
            if not token or all(row["id"] in known for row in page if row):
                break
        return out

    @staticmethod
    def _comment(thread: dict, mine: str) -> dict | None:
        top = thread["snippet"]["topLevelComment"]
        snippet, total = top["snippet"], thread["snippet"].get("totalReplyCount", 0)
        if (snippet.get("authorChannelId") or {}).get("value") == mine:
            return None
        answers = [(r["snippet"].get("authorChannelId") or {}).get("value") for r in thread.get("replies", {}).get("comments", [])]
        return {
            "id": top["id"], "text": snippet.get("textOriginal") or snippet.get("textDisplay", ""), "likes": snippet.get("likeCount", 0), "replies": total, "at": snippet["publishedAt"],
            "answered": mine in answers or total > len(answers),  # l'API mostra solo alcune risposte: nel dubbio non si risponde due volte
            "hidden": False,
        }  # fmt: skip

    def reply(self, comment_id: str, text: str) -> str:
        body = {"snippet": {"parentId": comment_id, "textOriginal": text}}
        _, _, data = call("POST", f"{self.api}/comments", params={"part": "snippet"}, headers=self.headers(), body=body, commits=True)
        return data["id"]

    def hide(self, comment_id: str) -> None:
        """Lo manda in revisione: sparisce dal pubblico ma resta recuperabile in YouTube Studio."""
        call("POST", f"{self.api}/comments/setModerationStatus", params={"id": comment_id, "moderationStatus": "heldForReview"}, headers=self.headers(), data=b"")
