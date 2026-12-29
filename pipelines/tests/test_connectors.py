"""I tre connettori contro piattaforme finte: percorso normale, rete che cade, rifiuti, segreti."""
from __future__ import annotations

import os
from unittest import mock

from pipelines import common as c
from pipelines.autoposter.connectors import CONNECTORS
from pipelines.autoposter.connectors.base import ApiError, call, mask
from pipelines.tests.helpers import DROP, LiveSandbox


class Base(LiveSandbox):
    platform = ""

    def setUp(self):
        super().setUp()
        self.folder = self.ready_video("QR-001", "A")
        self.meta = c.read_json(self.folder / "metadata.json")
        self.video = str(self.folder / "video.mp4")
        self.size = (self.folder / "video.mp4").stat().st_size
        self.post = self.item(platform=self.platform)
        self.steps = []

    def publish(self, when=None):
        def save(step, **data):
            self.post["in_flight"] = {**(self.post["in_flight"] or {}), "step": step, "at": c.now().isoformat(), "when": bool(when), **data}
            self.steps.append(step)

        return CONNECTORS[self.platform]().publish(self.post, self.meta, self.video, save, when)


class YouTube(Base):
    platform = "youtube"

    def test_pubblica_subito_con_etichetta_ai(self):
        result = self.publish()
        self.assertEqual(result, {"state": "published", "remote_id": "VIDEO1", "url": "https://www.youtube.com/shorts/VIDEO1"})
        body = self.api.calls("POST", "/ytup/videos")[0].json
        self.assertEqual(body["status"], {"privacyStatus": "public", "selfDeclaredMadeForKids": False, "containsSyntheticMedia": True})
        self.assertEqual(body["snippet"]["title"], self.meta["platforms"]["youtube"]["title"])
        self.assertEqual(self.api.calls("PUT", "/sessione/1")[0].body, (self.folder / "video.mp4").read_bytes())
        self.assertEqual(self.api.calls("POST", "/ytup/videos")[0].headers["Authorization"], "Bearer yt-access-0001")

    def test_programmato_resta_privato_fino_all_orario(self):
        self.assertEqual(self.publish(c.parse_dt("2027-01-03T18:30:00"))["state"], "scheduled")
        status = self.api.calls("POST", "/ytup/videos")[0].json["status"]
        self.assertEqual((status["privacyStatus"], status["publishAt"]), ("private", "2027-01-03T17:30:00Z"))

    def test_rete_caduta_a_meta_riprende_dal_byte_giusto(self):
        got = 40_000
        self.api.cut_after = got  # il server riceve 40.000 byte, poi la linea cade
        self.api.on("PUT", "/sessione/1", lambda r: (308, {}, {"Range": f"bytes=0-{got - 1}"}) if not r.body else (201, {"id": "VIDEO1"}))
        self.assertEqual(self.publish()["remote_id"], "VIDEO1")
        first, asked, rest = self.api.calls("PUT", "/sessione/1")
        self.assertEqual(asked.headers["Content-Range"], f"bytes */{self.size}")
        self.assertEqual(rest.headers["Content-Range"], f"bytes {got}-{self.size - 1}/{self.size}")
        self.assertEqual(first.body + rest.body, (self.folder / "video.mp4").read_bytes())
        self.assertEqual(len(self.api.calls("POST", "/ytup/videos")), 1)

    def test_ripresa_dopo_un_riavvio(self):
        youtube = CONNECTORS["youtube"]()
        self.post["in_flight"] = {"step": "upload", "session": f"{self.api.url}/sessione/1", "size": self.size, "when": False}
        self.assertEqual(youtube.resolve(self.post)["state"], "published")
        self.api.on("PUT", "/sessione/1", (308, {}, {"Range": "bytes=0-9"}))
        self.assertEqual(youtube.resolve(self.post)["state"], "retry")

    def test_controllo_di_un_video_programmato(self):
        youtube = CONNECTORS["youtube"]()
        self.post["remote_id"] = "VIDEO1"
        self.assertEqual(youtube.resolve(self.post)["state"], "published")
        self.api.on("GET", "/yt/videos", {"items": [{"status": {"privacyStatus": "private", "uploadStatus": "processed"}}]})
        self.assertEqual(youtube.resolve(self.post)["state"], "scheduled")
        self.at("2027-01-02T13:30:00")
        self.assertEqual(youtube.resolve(self.post)["state"], "failed")
        self.api.on("GET", "/yt/videos", {"items": []})
        self.assertIn("non è più su YouTube", youtube.resolve(self.post)["error"])

    def test_copertina_solo_a_elaborazione_finita(self):
        youtube, cover = CONNECTORS["youtube"](), str(self.folder / "cover.jpg")
        self.post["remote_id"] = "VIDEO1"
        self.api.on("GET", "/yt/videos", {"items": [{"processingDetails": {"processingStatus": "processing"}}]})
        self.assertFalse(youtube.set_cover(self.post, cover))
        self.api.on("GET", "/yt/videos", {"items": [{"processingDetails": {"processingStatus": "succeeded"}}]})
        self.assertTrue(youtube.set_cover(self.post, cover))
        self.assertEqual(self.api.calls("POST", "/ytup/thumbnails/set")[0].body, (self.folder / "cover.jpg").read_bytes())

    def test_consenso_scaduto_spiega_che_cosa_fare(self):
        self.api.on("POST", "/token", (400, {"error": "invalid_grant", "error_description": "Token has been expired or revoked."}))
        with self.assertRaisesRegex(ApiError, "rifare il consenso") as found:
            self.publish()
        self.assertFalse(found.exception.retry)

    def test_commenti_senza_i_miei_e_su_piu_pagine(self):
        def thread(n, author, total=0, answers=()):
            replies = {"comments": [{"snippet": {"authorChannelId": {"value": a}}} for a in answers]}
            top = {"id": f"c{n}", "snippet": {"authorChannelId": {"value": author}, "textOriginal": f"testo {n}", "likeCount": n, "publishedAt": "2027-01-02T10:00:00Z"}}
            return {"snippet": {"topLevelComment": top, "totalReplyCount": total}, "replies": replies}

        pages = {None: {"items": [thread(1, "CANALE"), thread(2, "x"), thread(3, "y", 1, ["CANALE"])], "nextPageToken": "p2"}, "p2": {"items": [thread(4, "z", 9, ["x"])]}}
        self.api.on("GET", "/yt/commentThreads", lambda r: pages[r.query.get("pageToken")])
        self.post["remote_id"] = "VIDEO1"
        youtube = CONNECTORS["youtube"]()
        found = youtube.comments(self.post)
        self.assertEqual([(x["id"], x["answered"]) for x in found], [("c2", False), ("c3", True), ("c4", True)])
        before = len(self.api.calls("GET", "/yt/commentThreads"))
        youtube.comments(self.post, known={"c2", "c3"})
        self.assertEqual(len(self.api.calls("GET", "/yt/commentThreads")) - before, 1, "si ferma alla prima pagina già letta")
        self.assertEqual(len(self.api.calls("GET", "/yt/channels")), 1, "l'id del canale si chiede una volta sola")

    def test_risposta_e_revisione(self):
        youtube = CONNECTORS["youtube"]()
        self.api.on("POST", "/yt/comments", {"id": "r1"})
        self.api.on("POST", "/yt/comments/setModerationStatus", (204, {}))
        self.assertEqual(youtube.reply("c2", "ciao"), "r1")
        self.assertEqual(self.api.calls("POST", "/yt/comments")[0].json, {"snippet": {"parentId": "c2", "textOriginal": "ciao"}})
        youtube.hide("c9")
        self.assertEqual(self.api.calls("POST", "/yt/comments/setModerationStatus")[0].query, {"id": "c9", "moderationStatus": "heldForReview"})


class Instagram(Base):
    platform = "instagram"

    def test_reel_completo(self):
        result = self.publish()
        self.assertEqual(result, {"state": "published", "remote_id": "MEDIA1", "url": "https://www.instagram.com/reel/x/"})
        form = self.api.calls("POST", "/ig/178400/media")[0].form
        self.assertEqual((form["media_type"], form["share_to_feed"], form["is_ai_generated"], form["thumb_offset"]), ("REELS", "true", "true", "1400"))
        self.assertTrue(form["caption"].startswith(self.meta["platforms"]["instagram"]["caption"]))
        sent = self.api.calls("POST", "/rupload/CONT1")[0]
        self.assertEqual((sent.body, sent.headers["file_size"], sent.headers["offset"]), ((self.folder / "video.mp4").read_bytes(), str(self.size), "0"))
        self.assertEqual(self.steps, ["container", "publish"])

    def test_storia(self):
        self.post.update(kind="story", story={"type": "poll"})
        self.publish()
        self.assertEqual(self.api.calls("POST", "/ig/178400/media")[0].form["media_type"], "STORIES")

    def test_il_token_non_va_a_un_altro_host(self):
        self.api.on("POST", "/ig/178400/media", {"id": "CONT1", "uri": "https://esempio.invalid/rupload"})
        with self.assertRaisesRegex(ApiError, "indirizzo di caricamento inatteso"):
            self.publish()

    def test_ripresa_senza_un_secondo_contenitore(self):
        self.api.on("POST", "/ig/178400/media_publish", [(500, {"error": {"message": "temporaneo", "code": 2}}), {"id": "MEDIA1"}])
        with self.assertRaises(ApiError) as found:
            self.publish()
        self.assertTrue(found.exception.retry and found.exception.uncertain)
        instagram = CONNECTORS["instagram"]()
        self.assertEqual(instagram.resolve(self.post)["state"], "retry")
        self.assertEqual(self.publish()["remote_id"], "MEDIA1")
        self.assertEqual(len(self.api.calls("POST", "/ig/178400/media")), 1)
        self.assertEqual(len(self.api.calls("POST", "/rupload/CONT1")), 1)

    def test_uscito_anche_se_la_risposta_si_e_persa(self):
        self.api.on("POST", "/ig/178400/media_publish", DROP)
        with self.assertRaises(ApiError):
            self.publish()
        self.api.on("GET", "/ig/CONT1", {"status_code": "PUBLISHED"})
        rows = [{"id": "VECCHIO", "timestamp": "2027-01-01T09:00:00+0000", "permalink": "vecchio"}, {"id": "NUOVO", "timestamp": "2027-01-02T11:00:05+0000", "permalink": "nuovo"}]
        self.api.on("GET", "/ig/178400/media", {"data": rows})
        self.assertEqual(CONNECTORS["instagram"]().resolve(self.post), {"state": "published", "remote_id": "NUOVO", "url": "nuovo"})

    def test_video_rifiutato_e_quota_finita(self):
        self.api.on("GET", "/ig/CONT1", {"status_code": "ERROR", "status": "formato non valido"})
        with self.assertRaises(ApiError) as found:
            self.publish()
        self.assertFalse(found.exception.retry)
        self.post["in_flight"] = None
        self.api.on("GET", "/ig/178400/content_publishing_limit", {"data": [{"quota_usage": 100, "config": {"quota_total": 100}}]})
        with self.assertRaises(ApiError) as found:
            self.publish()
        self.assertTrue(found.exception.retry)

    def test_commenti(self):
        def row(n, user, replies=(), **extra):
            return {"id": f"c{n}", "username": user, "text": f"testo {n}", "timestamp": "2027-01-02T10:00:00+0000", "like_count": n, "replies": {"data": [{"username": u} for u in replies]}, **extra}

        first = {"data": [row(1, "quantoresta"), row(2, "a"), row(3, "b", ["quantoresta"]), row(4, "c", hidden=True)], "paging": {"cursors": {"after": "k"}, "next": "https://pagina.invalid"}}
        self.api.on("GET", "/ig/MEDIA1/comments", lambda r: first if "after" not in r.query else {"data": [row(5, "d")]})
        self.post["remote_id"] = "MEDIA1"
        found = CONNECTORS["instagram"]().comments(self.post)
        self.assertEqual([(x["id"], x["answered"], x["hidden"]) for x in found], [("c2", False, False), ("c3", True, False), ("c4", False, True), ("c5", False, False)])


class TikTok(Base):
    platform = "tiktok"

    def test_bozza_nell_app(self):
        self.assertEqual(self.publish()["state"], "inbox")
        sent = self.api.calls("PUT", "/ttup")[0]
        self.assertEqual(sent.headers["Content-Range"], f"bytes 0-{self.size - 1}/{self.size}")
        self.assertEqual(self.api.calls("POST", "/tt/post/publish/inbox/video/init/")[0].json["source_info"]["total_chunk_count"], 1)

    def test_diretta_solo_con_un_livello_ammesso(self):
        os.environ.update(TIKTOK_MODE="direct", TIKTOK_PRIVACY_LEVEL="PUBLIC_TO_EVERYONE")
        self.api.on("POST", "/tt/post/publish/status/fetch/", self.tt({"status": "PUBLISH_COMPLETE", "publicaly_available_post_id": [7001]}))
        self.assertEqual(self.publish(), {"state": "published", "remote_id": "7001", "url": "https://www.tiktok.com/@quantoresta/video/7001"})
        info = self.api.calls("POST", "/tt/post/publish/video/init/")[0].json["post_info"]
        self.assertEqual((info["is_aigc"], info["disable_duet"], info["privacy_level"]), (True, True, "PUBLIC_TO_EVERYONE"))
        os.environ["TIKTOK_PRIVACY_LEVEL"] = "FOLLOWER_OF_CREATOR"
        with self.assertRaisesRegex(ApiError, "non è fra le opzioni"):
            self.publish()

    def test_refresh_token_sostituito_e_conservato(self):
        self.api.on("POST", "/tt/oauth/token/", {"access_token": "tt-access-0002", "refresh_token": "tt-refresh-0002", "expires_in": 86400})
        self.publish()
        store = c.P.state / "tokens.json"
        self.assertEqual(c.read_json(store)["current"], "tt-refresh-0002")
        self.assertEqual(store.stat().st_mode & 0o777, 0o600)
        self.publish()
        self.assertEqual(self.api.calls("POST", "/tt/oauth/token/")[-1].form["refresh_token"], "tt-refresh-0002")
        os.environ["TIKTOK_REFRESH_TOKEN"] = "tt-refresh-nuovo-consenso"
        self.publish()
        self.assertEqual(self.api.calls("POST", "/tt/oauth/token/")[-1].form["refresh_token"], "tt-refresh-nuovo-consenso")

    def test_limite_di_richieste_e_video_in_lavorazione(self):
        self.api.on("POST", "/tt/post/publish/inbox/video/init/", {"data": {}, "error": {"code": "rate_limit_exceeded", "message": "troppo"}})
        with self.assertRaises(ApiError) as found:
            self.publish()
        self.assertTrue(found.exception.retry)
        self.tiktok_ok()
        self.api.on("POST", "/tt/post/publish/status/fetch/", self.tt({"status": "PROCESSING_UPLOAD"}))
        with self.assertRaises(ApiError) as found:
            self.publish()
        self.assertTrue(found.exception.uncertain)
        self.assertIsNone(CONNECTORS["tiktok"]().resolve(self.post), "in lavorazione: rimandarlo creerebbe un doppione")


class Http(LiveSandbox):
    def test_i_segreti_non_escono_negli_errori(self):
        self.api.on("GET", "/x", (400, {"error": {"message": "token meta-token-0001 non valido, access_token=abc123"}}))
        with self.assertRaises(ApiError) as found:
            call("GET", f"{self.api.url}/x")
        self.assertNotIn("meta-token-0001", str(found.exception))
        self.assertNotIn("abc123", str(found.exception))
        with mock.patch.dict(os.environ, {"YOUTUBE_CLIENT_SECRET": "a+b/c=segreto"}):
            self.assertNotIn("segreto", mask("client_secret=a%2Bb%2Fc%3Dsegreto e a+b/c=segreto"))

    def test_nessun_reindirizzamento(self):
        self.api.on("GET", "/x", (302, {}, {"Location": f"{self.api.url}/altrove"}))
        with self.assertRaises(ApiError):
            call("GET", f"{self.api.url}/x", headers={"Authorization": "Bearer yt-access-0001"})
        self.assertFalse(self.api.calls("GET", "/altrove"))
