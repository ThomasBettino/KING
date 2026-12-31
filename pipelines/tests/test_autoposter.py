"""Coda e orchestratore: una giornata intera in live contro piattaforme finte, errori, interruzioni, blocchi."""
from __future__ import annotations

import contextlib
import io
import json
import os
import threading
import urllib.request
from unittest import mock

from agents import distributor
from growth.analytics import okr
from pipelines import common as c
from pipelines import build_calendar, launch, pages, validate
from pipelines.autoposter import credentials, oauth, post_queue, scheduler
from pipelines.autoposter.connectors import CONNECTORS
from pipelines.autoposter.connectors.base import ApiError
from pipelines.tests.helpers import KEYS, LiveSandbox, Sandbox
from pipelines.video_factory import factory, voice


def quiet(*args):
    pass


class Day(LiveSandbox):
    """1 gennaio 2027 dal calendario vero: due video su tre piattaforme e tre storie."""

    now = "2026-12-31T12:00:00"

    def setUp(self):
        super().setUp()
        for sid in ("SM-001", "QR-001"):
            for hook in c.HOOKS:
                self.ready_video(sid, hook)
        for item in post_queue.expected("2027-01-01").values():
            if item["kind"] == "story" and item["publish_at"].startswith("2027-01-01"):
                self.ready_story(item)

    def tick(self, moment):
        self.at(moment)
        return {i: x["status"] for i, x in scheduler.tick(render=False, say=quiet)["items"].items() if i.startswith("2027-01-01")}

    def test_la_giornata_esce_all_orario_una_volta_sola(self):
        self.assertEqual(set(self.tick("2026-12-31T12:00:00").values()), {"ready"})
        self.assertFalse(self.api.seen, "a più di 24 ore non parte niente")
        state = self.tick("2026-12-31T18:00:00")
        self.assertEqual([i for i, s in state.items() if s == "scheduled"], ["2027-01-01_youtube_SM-001_C", "2027-01-01_youtube_QR-001_C"], "YouTube riceve i video in anticipo")
        self.tick("2027-01-01T12:45:00")
        self.assertEqual(len(self.api.calls("POST", "/tt/post/publish/inbox/video/init/")), 1)
        state = self.tick("2027-01-01T13:15:00")
        self.assertEqual((state["2027-01-01_youtube_SM-001_C"], state["2027-01-01_instagram_SM-001_B"], state["2027-01-01_storia_teaser"]), ("published", "published", "ready"))
        for clock in ("13:45", "17:30", "18:00", "19:15", "20:00", "20:05", "21:15", "21:20", "23:00"):
            state = self.tick(f"2027-01-01T{clock}:00")
        self.assertEqual({i for i, s in state.items() if s != "published"}, {"2027-01-01_tiktok_SM-001_A", "2027-01-01_tiktok_QR-001_A"}, "TikTok resta in bozza finché non la pubblichi")
        self.assertEqual(len(self.api.calls("POST", "/ytup/videos")), 2)
        self.assertEqual(len(self.api.calls("POST", "/ig/178400/media_publish")), 5, "2 Reel e 3 storie")
        self.assertEqual(len(self.api.calls("POST", "/tt/post/publish/inbox/video/init/")), 2)
        self.assertEqual((len(self.api.calls("POST", "/yt/commentThreads")), len(self.api.calls("POST", "/ig/MEDIA1/comments"))), (2, 2), "primo commento sotto i video, non sotto le storie")
        self.assertEqual(len(self.api.calls("POST", "/ytup/thumbnails/set")), 2)

        self.api.on("POST", "/tt/post/publish/status/fetch/", self.tt({"status": "PUBLISH_COMPLETE", "publicaly_available_post_id": [7001]}))
        state = self.tick("2027-01-01T23:30:00")
        self.assertEqual(set(state.values()), {"published"})
        self.assertEqual(self.queued("2027-01-01_tiktok_SM-001_A")["remote_id"], "7001")

    def test_primo_commento_dal_copione(self):
        for moment in ("2026-12-31T18:00:00", "2027-01-01T13:15:00", "2027-01-01T13:20:00"):
            self.tick(moment)
        sent = self.api.calls("POST", "/yt/commentThreads")[0].json["snippet"]["topLevelComment"]["snippet"]["textOriginal"]
        self.assertEqual(sent, c.load_scripts()["SM-001"]["comment_trigger"]["pinned"])

    def test_dry_run_non_invia_niente(self):
        os.environ["DRY_RUN"] = "true"
        shown = []
        self.at("2027-01-01T13:20:00")
        scheduler.tick(render=False, say=shown.append)
        self.assertFalse(self.api.seen)
        self.assertIn("3 post partirebbero", shown[0])
        shown.clear()
        scheduler.tick("2027-01-01", render=False, say=shown.append)
        self.assertFalse(self.api.seen)
        self.assertIn("9 post partirebbero", shown[0])
        self.assertNotIn("meta-token-0001", "\n".join(shown))

    def test_senza_env_e_dry_run(self):
        del os.environ["DRY_RUN"]
        self.assertFalse(scheduler.is_live(), "senza indicazioni non si pubblica")

    def test_un_refuso_non_accende_la_pubblicazione(self):
        for value in ("ture", "flase", "falso", "0,"):
            os.environ["DRY_RUN"] = value
            with self.assertRaisesRegex(SystemExit, "usare true oppure false"):
                self.tick("2027-01-01T13:20:00")
        os.environ.update(DRY_RUN="false", REQUIRE_APPROVAL="sii")
        with self.assertRaises(SystemExit):
            self.tick("2027-01-01T13:20:00")
        self.assertEqual(self.api.seen, [])

    def test_solo_le_piattaforme_scelte(self):
        os.environ["AUTOPOST_PLATFORMS"] = "youtube"
        self.tick("2026-12-31T18:00:00")
        self.tick("2027-01-01T13:20:00")
        self.assertEqual({r.path.split("/")[1] for r in self.api.seen}, {"token", "yt", "ytup", "sessione"})

    def test_approvazione_a_mano(self):
        os.environ["REQUIRE_APPROVAL"] = "true"
        self.assertEqual(set(self.tick("2027-01-01T10:00:00").values()), {"draft"})
        with contextlib.redirect_stdout(io.StringIO()):
            scheduler.approve("2027-01-01")
        self.assertEqual(self.tick("2027-01-01T13:15:00")["2027-01-01_instagram_SM-001_B"], "published")


class Failures(LiveSandbox):
    def setUp(self):
        super().setUp()
        self.ready_video("QR-001", "A")
        self.post = self.item(platform="instagram")
        self.connectors = {p: CONNECTORS[p]() for p in c.PLATFORMS}

    def turn(self, moment):
        self.at(moment)
        queue = post_queue.load()
        item = queue["items"][self.post["id"]]
        scheduler.work(item, self.connectors, c.load_scripts(), queue, quiet)
        return item

    def test_quattro_tentativi_poi_failed(self):
        self.api.on("POST", "/ig/178400/media", (503, {"error": {"message": "sovraccarico"}}))
        tries = [(m, self.turn(f"2027-01-02T{m}:00")["attempts"]) for m in ("12:00", "12:01", "12:02", "12:11", "12:12", "12:41")]
        self.assertEqual([n for _, n in tries], [1, 1, 2, 2, 3, 3])
        item = self.turn("2027-01-02T12:42:00")
        self.assertEqual((item["attempts"], item["status"]), (4, "failed"))
        self.assertIn("sovraccarico", item["last_error"])

    def test_rifiuto_definitivo_subito_failed(self):
        self.api.on("POST", "/ig/178400/media", (400, {"error": {"message": "didascalia non valida"}}))
        self.assertEqual(self.turn("2027-01-02T12:00:00")["status"], "failed")

    def test_errore_passeggero_poi_esce(self):
        self.api.on("POST", "/ig/178400/media_publish", [(500, {"error": {"message": "riprova"}}), {"id": "MEDIA1"}])
        self.assertEqual(self.turn("2027-01-02T12:00:00")["status"], "ready")
        self.assertEqual(self.turn("2027-01-02T12:02:00")["status"], "published")
        self.assertEqual(len(self.api.calls("POST", "/ig/178400/media")), 1)

    def test_processo_ucciso_a_meta(self):
        with mock.patch.object(CONNECTORS["instagram"], "_wait", side_effect=KeyboardInterrupt), self.assertRaises(KeyboardInterrupt):
            self.turn("2027-01-02T12:00:00")
        self.assertEqual(self.queued(self.post["id"])["in_flight"]["container"], "CONT1")
        self.assertEqual(self.turn("2027-01-02T12:05:00")["status"], "published")
        self.assertEqual(len(self.api.calls("POST", "/ig/178400/media")), 1, "riprende dal contenitore salvato")

    def test_slot_perso_dopo_tre_ore(self):
        item = self.turn("2027-01-02T15:01:00")
        self.assertEqual(item["status"], "failed")
        self.assertIn("slot perso", item["last_error"] or item["history"][-1]["note"])
        self.assertFalse(self.api.seen)
        self.assertEqual(len(self.turn("2027-01-02T15:06:00")["history"]), len(item["history"]), "si dice una volta sola, non a ogni giro")

    def test_riprova_esce_anche_giorni_dopo(self):
        """Con il giro completo: l'allineamento al calendario non deve ridargli il vecchio orario, né toglierlo dalla coda."""
        self.item("published", sid="SM-001", hook="C", when="2027-01-01T13:00:00", published_at="2027-01-01T13:00:00+01:00", remote_id="V")  # il piano è cominciato
        ident = "2027-01-01_youtube_QR-001_C"
        for moment in ("2027-01-01T18:00:00", "2027-01-01T22:00:00", "2027-01-05T10:00:00"):
            with self.subTest(moment):
                self.item("failed", sid="QR-001", hook="C", when="2027-01-01T17:30:00", last_error="slot perso")
                self.at(moment)
                self.assertIn("esce al prossimo giro. Prima però: video da produrre", self.command("riprova", ident)[1])
                self.ready_video("QR-001", "C")
                self.at(moment[:14] + "05:00")
                scheduler.tick(render=False, say=quiet)
                self.assertEqual(self.queued(ident)["status"], "published")
                (factory.folder("QR-001", "C") / "metadata.json").unlink()

    def test_riprova_prima_dell_orario_aspetta_lo_slot(self):
        self.item("failed", sid="QR-001", hook="A", platform="instagram", when="2027-01-02T18:00:00", last_error="chiave scaduta")
        self.assertIn("esce il 2 gennaio alle 18:00", self.command("riprova", "2027-01-02_instagram_QR-001_A")[1])
        code, text = self.command("riprova", "2027-01-02_instagram_QR-001_A")
        self.assertEqual((code, "solo un post fallito" in text), (1, True))

    def test_pubblicato_a_mano_giorni_dopo(self):
        """L'ora resta quella dello slot: metriche e verdetti contano da lì, non da quando ci si ricorda di segnarlo."""
        c.P.queue.unlink()
        self.at("2027-01-06T09:00:00")
        self.assertTrue(launch.overdue())
        ident, link = "2027-01-01_youtube_SM-001_C", "https://www.youtube.com/shorts/abc123?x=1"
        self.assertIn("segnato come uscito il 1° gennaio alle 13:00", self.command("pubblicato", ident, link)[1])
        self.assertEqual((self.queued(ident)["remote_id"], self.queued(ident)["published_at"]), ("abc123", "2027-01-01T13:00:00+01:00"))
        self.command("pubblicato", ident, link, "--quando", "2027-01-01T15:40")
        scheduler.tick(render=False, say=quiet)
        self.assertEqual((self.queued(ident)["status"], self.queued(ident)["published_at"]), ("published", "2027-01-01T15:40:00+01:00"))
        self.assertFalse(launch.overdue(), "il piano è cominciato: non si sposta più")
        for wrong in ("2027-01-09T10:00", "2027-01-01", "ieri"):
            with self.assertRaises(SystemExit), contextlib.redirect_stderr(io.StringIO()):
                self.command("pubblicato", ident, link, "--quando", wrong)
        self.assertEqual(self.command("pubblicato", "2027-01-01_youtube_XX-001_A", link)[0], 1)
        self.at("2027-01-06T12:00:00")
        self.assertEqual(self.command("pubblicato", "2027-01-06_youtube_SM-003_C", link)[0], 0)
        self.assertEqual(self.queued("2027-01-06_youtube_SM-003_C")["published_at"], "2027-01-06T12:00:00+01:00", "uscito prima dello slot: vale adesso")

    def test_esito_incerto_non_crea_doppioni(self):
        self.post = self.item(platform="tiktok")
        self.api.on("POST", "/tt/post/publish/status/fetch/", self.tt({"status": "PROCESSING_UPLOAD"}))
        self.turn("2027-01-02T12:00:00")
        for moment in ("12:03", "12:20", "12:50"):
            self.assertEqual(self.turn(f"2027-01-02T{moment}:00")["status"], "ready")
        self.assertEqual(self.turn("2027-01-02T13:10:00")["status"], "failed")
        self.assertEqual(len(self.api.calls("PUT", "/ttup")), 1)

    def test_teaser_solo_se_il_reel_e_uscito(self):
        story = {"type": "teaser", "time": "12:00", "content_id": "QR-001", "hook": "A"}
        self.post = self.item(platform="instagram", sid="QR-001", hook="B", kind="story", story=story)
        self.ready_story(self.post)
        self.assertEqual(self.turn("2027-01-02T12:05:00")["status"], "ready")
        self.assertFalse(self.api.seen)
        item = self.turn("2027-01-02T15:05:00")
        self.assertIn("il Reel a cui rimanda non è uscito", item["history"][-1]["note"])


class Queue(Sandbox):
    now = "2027-01-01T08:00:00"

    def test_passaggi_vietati(self):
        item = self.item(status="published")
        for status in ("draft", "ready", "scheduled", "failed"):
            with self.assertRaises(ValueError):
                post_queue.move(item, status)

    def test_motivi_per_cui_un_post_e_fermo(self):
        doubtful = c.load_scripts()["QR-002"]
        doubtful["facts"][0]["recheck"] = True
        c.write_json(c.P.scripts / "QR-002.json", doubtful)
        scripts, queue = c.load_scripts(), {"items": {}}
        item = post_queue.new_item("x", "youtube", "QR-002", "A", "2027-01-04T17:30:00+01:00")
        why = " | ".join(post_queue.reasons(item, scripts, queue))
        self.assertIn("da confermare", why)
        self.assertIn("video da produrre", why)
        folder = self.ready_video("QR-002", "A")
        self.assertEqual(post_queue.reasons(item, scripts, queue), [])
        (folder / "video.mp4").write_bytes((folder / "video.mp4").read_bytes()[:-1] + b"!")  # stesso peso, contenuto diverso
        self.assertIn("has_watermark", post_queue.reasons(item, scripts, queue)[0])
        self.ready_video("QR-002", "A")
        self.item(status="published", sid="QR-002", when="2026-12-30T17:30:00")
        self.assertIn("is_repost", post_queue.reasons(item, scripts, post_queue.load())[0])
        self.assertEqual(post_queue.reasons({**item, "content_id": "QR-998"}, scripts, queue), ["script da scrivere"])
        self.assertIn("contenuto escluso da TikTok", post_queue.reasons({**item, "content_id": "CR-002", "platform": "tiktok"}, scripts, queue)[0])

    def test_voce_di_prova_blocca(self):
        self.ready_video("QR-001", "A", blockers=["voce di prova (pico)"])
        item = post_queue.new_item("x", "youtube", "QR-001", "A", "2027-01-01T17:30:00+01:00")
        self.assertEqual(post_queue.reasons(item, c.load_scripts(), {"items": {}}), ["voce di prova (pico)"])

    def test_video_da_rifare_quando_arriva_una_voce_migliore(self):
        item = post_queue.new_item("x", "youtube", "QR-001", "A", "2027-01-01T17:30:00+01:00")
        self.ready_video("QR-001", "A", blockers=["voce di prova (pico)"], voice={"engine": "pico", "synthetic": True, "draft": True})
        with mock.patch.dict(voice.ENGINES, {"pico": voice.Pico}, clear=True):
            self.assertNotIn("video da produrre", post_queue.reasons(item, c.load_scripts(), {"items": {}}), "rifarlo adesso darebbe lo stesso video")
        with mock.patch.object(voice, "publishable", return_value=True):
            self.assertIn("video da produrre", post_queue.reasons(item, c.load_scripts(), {"items": {}}))
        self.ready_video("QR-001", "A")
        self.assertEqual(post_queue.reasons(item, c.load_scripts(), {"items": {}}), [])
        c.P.voice.mkdir()
        for name in ("QR-001_hookA.m4a", "QR-001_corpo.m4a"):
            (c.P.voice / name).write_bytes(b"registrazione")
        self.assertIn("video da produrre", post_queue.reasons(item, c.load_scripts(), {"items": {}}), "la voce registrata vince su quella sintetica")

    def test_teaser_da_rifare_se_cambia_il_reel(self):
        self.ready_video("QR-001", "A")
        item = {**post_queue.new_item("x", "instagram", "QR-001", "A", "2027-01-01T13:45:00+01:00", "story"), "story": {"type": "teaser", "time": "13:45", "content_id": "QR-001", "hook": "A"}}
        self.ready_story(item)
        self.assertEqual(post_queue.reasons(item, c.load_scripts(), {"items": {}}), [])
        meta = c.read_json(c.P.media / "QR-001_A" / "metadata.json")
        meta["file"]["sha256"] = "un altro video"
        c.write_json(c.P.media / "QR-001_A" / "metadata.json", meta)
        self.assertEqual(post_queue.reasons(item, c.load_scripts(), {"items": {}}), ["storia da produrre"])

    def test_didascalia_corretta_dopo_il_montaggio(self):
        clip = {"provider": "Pexels", "page": "https://example.org/1", "author": "Ada", "id": 1}
        folder = self.ready_video("QR-001", "A", stock=clip)
        video, script = (folder / "video.mp4").read_bytes(), c.load_scripts()["QR-001"]
        script["platforms"]["youtube"]["title"] = "Titolo corretto"
        script["platforms"]["instagram"]["caption"] = "Didascalia corretta."
        c.write_json(c.P.scripts / "QR-001.json", script)
        self.at("2027-01-01T08:00:00")
        scheduler.tick(render=False, say=quiet)
        meta = c.read_json(folder / "metadata.json")
        self.assertEqual((meta["platforms"]["youtube"]["title"], (folder / "video.mp4").read_bytes()), ("Titolo corretto", video), "stesso video, testi nuovi")
        self.assertEqual(meta["platforms"]["instagram"]["caption"], "Didascalia corretta.\n\nClip: Ada / Pexels", "la fonte della clip resta")
        self.assertEqual({i["status"] for i in post_queue.load()["items"].values() if (i["content_id"], i["hook"], i["kind"]) == ("QR-001", "A", "feed")}, {"ready"})
        self.assertFalse(factory.refresh_papers(script, "A"), "la seconda volta non c'è niente da riscrivere")

    def test_script_cambiato_video_da_rifare(self):
        self.ready_video("QR-001", "A")
        script = c.load_scripts()["QR-001"]
        script["payoff"]["voice"] += " Fine."
        c.write_json(c.P.scripts / "QR-001.json", script)
        item = post_queue.new_item("x", "youtube", "QR-001", "A", "2027-01-01T17:30:00+01:00")
        self.assertIn("video da produrre", post_queue.reasons(item, c.load_scripts(), {"items": {}}))

    def test_il_calendario_cambia_ma_cio_che_e_partito_resta(self):
        queue = {"items": {}}
        post_queue.sync(queue)
        self.assertEqual(sum(i.startswith("2027-01-03") for i in queue["items"]), 9, "6 post e 3 storie")
        gone, kept = "2027-01-03_youtube_QR-005_A", "2027-01-03_tiktok_QR-005_B"
        queue["items"][kept]["status"] = "scheduled"
        path = c.P.calendar / "2027-01.json"
        calendar = c.read_json(path)
        calendar["days"][2]["slots"][0]["posts"] = {}
        c.write_json(path, calendar)
        post_queue.sync(queue)
        self.assertNotIn(gone, queue["items"])
        self.assertIn(kept, queue["items"])

    def test_il_teaser_segue_il_calendario(self):
        """Il nome di una storia non dice di quale Reel parla: se lo slot cambia video, la storia già in coda cambia con lui."""
        queue = {"items": {}}
        post_queue.sync(queue)
        teaser = next(i for i in queue["items"].values() if i["kind"] == "story" and i["story"]["type"] == "teaser" and i["publish_at"].startswith("2027-01-03"))
        path = c.P.calendar / "2027-01.json"
        calendar = c.read_json(path)
        day, plan, scripts, backlog = calendar["days"][2], build_calendar.load_plan(), c.load_scripts(), c.load_backlog()
        old = day["slots"][0]
        build_calendar.put(day, old, build_calendar.make_slot(1, "QR-006", old["order"] + 1, day["date"], plan, build_calendar.load_registry(), scripts, backlog), plan, scripts, backlog)
        c.write_json(path, calendar)
        post_queue.sync(queue)
        after = queue["items"][teaser["id"]]
        self.assertEqual((after["content_id"], after["story"]["content_id"], after["hook"]), ("QR-006", "QR-006", after["story"]["hook"]))

    def test_un_processo_alla_volta(self):
        with post_queue.Lock():
            with self.assertRaises(post_queue.Locked), post_queue.Lock():
                pass
        with post_queue.Lock():
            os.utime(c.P.state / ".lock", (0, 0))  # processo morto ore fa
            with post_queue.Lock():
                pass

    def test_foglio_e_stato(self):
        scheduler.tick(render=False, say=quiet)
        queue, scripts = post_queue.load(), c.load_scripts()
        text = scheduler.sheet("2027-01-01", queue, scripts)
        for part in (scripts["SM-001"]["platforms"]["youtube"]["title"], scripts["QR-001"]["platforms"]["tiktok"]["caption"], "Adesivo sondaggio", "Primo commento, da fissare"):
            self.assertIn(part, text)
        self.assertIn("draft", scheduler.show_state(queue))

    def test_elenco_per_buffer_e_post_programmati_altrove(self):
        """Chi pubblica con Buffer: testi pronti da caricare, piano fermo al suo giorno, nessun doppione da qui."""
        for hook in c.HOOKS:
            self.ready_video("SM-001", hook)
        rows = {r["platform"]: r for r in json.loads(scheduler.day_sheet("2027-01-01", True)) if "SM-001" in r["id"]}
        copy = c.load_scripts()["SM-001"]["platforms"]
        self.assertEqual({p: (r["status"], r["reasons"], r["cover_ms"], r["ai_generated"]) for p, r in rows.items()}, dict.fromkeys(c.PLATFORMS, ("ready", [], 1400, True)))
        self.assertEqual((rows["youtube"]["title"], rows["youtube"]["text"]), (copy["youtube"]["title"], copy["youtube"]["description"]))
        self.assertEqual((rows["tiktok"]["publish_at"], rows["tiktok"]["video"]), ("2027-01-01T12:45:00+01:00", "growth/media_ready/SM-001_A/video.mp4"))
        self.assertTrue(rows["instagram"]["text"].endswith(copy["instagram"]["hashtags"][-1]) and rows["instagram"]["first_comment"])
        self.assertFalse([r for r in json.loads(scheduler.day_sheet("2027-01-01", True)) if "storia" in r["id"]])

        ids = [r["id"] for r in rows.values()]
        code, text = self.command("programmato", *ids)
        self.assertEqual((code, text.count("programmato su Buffer, esce il 1° gennaio")), (0, 3))
        code, text = self.command("programmato", "2027-01-02_tiktok_CR-001_A")
        self.assertEqual((code, "prima di caricarlo altrove, video da produrre" in text), (1, True), "senza video non si segna niente")
        self.at("2027-01-01T21:00:00")
        self.assertFalse(launch.overdue(), "il piano è cominciato: non si sposta più")
        queue, connector = post_queue.load(), mock.Mock()
        for ident in ids:
            scheduler.work(queue["items"][ident], dict.fromkeys(c.PLATFORMS, connector), c.load_scripts(), queue, quiet)
        self.assertFalse(connector.method_calls, "li pubblica Buffer, non questo giro")
        todo = " ".join(distributor.steps(post_queue.load()))
        self.assertIn("3 post già usciti da Buffer", todo)
        self.assertNotIn("nelle bozze dell'app", todo)
        self.assertNotIn("mancano", todo, "con Buffer non servono chiavi")
        self.assertEqual(distributor.lateness(post_queue.load()), [])
        self.assertEqual(self.command("pubblicato", ids[0])[0], 0)
        out = self.queued(ids[0])
        self.assertEqual((out["status"], out["url"], out["remote_id"]), ("published", None, None), "il link non serve: porta al profilo, e la coda è pubblica")
        self.assertEqual(self.command("programmato", ids[0])[0], 1, "quello che è uscito non si riprogramma")

    def test_piattaforma_in_pausa(self):
        """Resta nel calendario, con il motivo scritto nel piano; fuori dalla coda, dalle pagine e dal conto dei post da fare."""
        path, videos = c.P.calendar / "plan.json", c.load_thresholds()["output"]["unique_videos"]
        goal = lambda: next(x["target"] for x in okr.progress()["counts"] if x["name"] == "post pubblicati")
        self.assertEqual(goal(), videos * 3)
        c.write_json(path, {**c.read_json(path), "paused": {"youtube": "Canale non ancora collegato."}})
        live = {"tiktok", "instagram"}
        self.assertEqual((set(c.on_air()), set(credentials.active_platforms())), (live, live))
        scheduler.tick(render=False, say=quiet)
        self.assertEqual({i["platform"] for i in post_queue.load()["items"].values()}, live)
        self.assertIn("in pausa in growth/calendar/plan.json", credentials.doctor()[0])
        self.assertEqual(goal(), videos * 2)
        pages.write()
        out = [line for line in (c.P.scripts / "LOTTO-01.md").read_text(encoding="utf-8").splitlines() if "con l'hook" in line and "Esce" in line]
        self.assertTrue(out and not any("YouTube" in line for line in out))
        self.assertIn("youtube", c.calendar_days()[0]["slots"][0]["posts"], "si riprende da qui")
        with mock.patch.dict(os.environ, {"AUTOPOST_PLATFORMS": "youtube"}):
            self.assertEqual(credentials.active_platforms(), ["youtube"], "chi la chiede per nome la riaccende")

    def test_foglio_e_approvazione_senza_nessun_giro_prima(self):
        self.assertFalse(c.P.queue.exists())
        text = scheduler.day_sheet("2027-01-10")
        self.assertIn("# Domenica 10 gennaio 2027", text)
        self.assertIn("pubblicato 2027-01-10_", text)
        self.assertRegex(scheduler.day_sheet("2027-01-20"), r"Ancora da scrivere: \w\w-\d+, \w\w-\d+\. Che cosa serve")
        self.assertIn("Niente in calendario", scheduler.day_sheet("2027-06-01"))
        with post_queue.Lock():
            self.assertIn("# Domenica 10 gennaio 2027", scheduler.day_sheet("2027-01-10"), "si legge anche mentre un altro giro lavora")
        c.P.queue.unlink()
        out = io.StringIO()
        with contextlib.redirect_stdout(out), mock.patch.dict(os.environ, {"REQUIRE_APPROVAL": "true"}):
            self.assertEqual((scheduler.main(["approva", "domani"]), scheduler.main(["approva", "2027-01-20"])), (0, 1))
        self.assertIn("9 post del 2027-01-02 approvati", out.getvalue())
        self.assertIn("Nessun post in coda per il 20 gennaio: si approva fino a 7 giorni avanti", out.getvalue())
        self.assertTrue(all(i.get("approved") for i in post_queue.load()["items"].values() if i["publish_at"].startswith("2027-01-02")))


class Keys(LiveSandbox):
    def test_env_example_aggiornato_e_senza_valori(self):
        text = (c.REPO_ROOT / ".env.example").read_text(encoding="utf-8")
        self.assertEqual(text, credentials.env_example(), "rigenerare: python3 -m pipelines.autoposter doctor --scrivi-esempio")
        values = dict(line.split("=", 1) for line in text.splitlines() if line and not line.startswith("#"))
        self.assertEqual({k: v for k, v in values.items() if v}, {"DRY_RUN": "true", "AUTOPOST_PLATFORMS": "youtube,instagram,tiktok", "REQUIRE_APPROVAL": "false", "COMMUNITY_REPLIES": "auto", "TIKTOK_MODE": "inbox", "SCRIPTS_PER_DAY": "2"})
        self.assertEqual(set(values), set(KEYS))

    def test_doctor_dice_che_cosa_manca(self):
        text, _ = credentials.doctor(online=True)
        self.assertIn("funziona, account @quantoresta", text)
        self.assertIn("LIVE", text)
        for name in ("META_ACCESS_TOKEN", "TIKTOK_REFRESH_TOKEN"):
            del os.environ[name]
        text, ready = credentials.doctor()
        self.assertFalse(ready)
        self.assertIn("mancano: META_ACCESS_TOKEN", text)
        self.assertIn("mancano: TIKTOK_REFRESH_TOKEN", text)
        self.assertNotIn("yt-secret-0001", text)

    def test_file_env(self):
        c.P.env.write_text('# commento\nPEXELS_API_KEY="abc def"\nWHISPER_MODEL=/x/y # nota\nDRY_RUN=true\nPIXABAY_API_KEY=\n', encoding="utf-8")
        c.load_env()
        self.assertEqual((os.environ["PEXELS_API_KEY"], os.environ["WHISPER_MODEL"], os.environ["DRY_RUN"]), ("abc def", "/x/y", "false"), "ciò che è già impostato vince")
        self.assertNotIn("PIXABAY_API_KEY", os.environ)
        oauth.save_env("PIXABAY_API_KEY", "nuova")
        oauth.save_env("IG_USER_ID", "42")
        text = c.P.env.read_text(encoding="utf-8")
        self.assertIn("# commento\n", text)
        self.assertEqual((text.count("PIXABAY_API_KEY"), text.splitlines()[-1]), (1, "IG_USER_ID=42"))
        self.assertEqual(c.P.env.stat().st_mode & 0o777, 0o600)

    def consent(self, login, answer):
        """Fa la parte del browser: legge l'indirizzo del consenso e torna con il codice."""
        opened = []

        def browser(url):
            opened.append(url)
            state = dict(p.split("=", 1) for p in url.split("?", 1)[1].split("&"))["state"]
            threading.Thread(target=lambda: urllib.request.urlopen(f"{oauth.REDIRECT}?code=CODICE&state={state}").read()).start()

        with mock.patch("webbrowser.open", browser), mock.patch.object(oauth, "call", return_value=(200, {}, answer)) as sent, contextlib.redirect_stdout(io.StringIO()):
            return login(), sent.call_args.kwargs.get("form"), opened[0]

    def test_consenso_youtube_e_tiktok(self):
        text, form, url = self.consent(oauth.youtube, {"refresh_token": "nuovo-yt-token"})
        self.assertEqual((form["code"], form["grant_type"]), ("CODICE", "authorization_code"))
        self.assertIn("access_type=offline", url)
        self.assertNotIn("nuovo-yt-token", text)
        self.assertIn("YOUTUBE_REFRESH_TOKEN=nuovo-yt-token", c.P.env.read_text(encoding="utf-8"))
        text, form, url = self.consent(oauth.tiktok, {"refresh_token": "nuovo-tt-token"})
        self.assertIn("TIKTOK_REFRESH_TOKEN=nuovo-tt-token", c.P.env.read_text(encoding="utf-8"))
        with self.assertRaises(ApiError):
            self.consent(oauth.tiktok, {"error": "invalid_grant", "error_description": "codice scaduto"})

    def test_account_instagram_trovato_dal_token(self):
        self.api.on("GET", "/ig/me/accounts", {"data": [{"name": "Pagina", "instagram_business_account": {"id": "999", "username": "quantoresta"}}]})
        self.assertIn("@quantoresta", oauth.instagram())
        self.assertIn("IG_USER_ID=999", c.P.env.read_text(encoding="utf-8"))


class Facts(Sandbox):
    def test_conferma_una_volta_e_decade_se_il_fatto_cambia(self):
        script = c.load_scripts()["QR-002"]
        script["facts"][0]["recheck"] = True
        self.assertTrue(validate.facts_pending(script))
        validate.confirm_facts(script)
        self.assertFalse(validate.facts_pending(script))
        next(f for f in script["facts"] if f.get("recheck"))["claim"] += " (aggiornato)"
        self.assertEqual(len(validate.facts_pending(script)), 1)
