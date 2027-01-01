"""Strumenti: export nativi, ritmo, copertine, follower e proiezione."""
from __future__ import annotations

import contextlib
import csv
import io
import json
import subprocess
from datetime import timedelta
from unittest import mock

import numpy as np

from growth.analytics import followers, import_metrics
from pipelines import common as c
from pipelines.tests.helpers import LiveSandbox, Sandbox
from pipelines.video_factory import scenes
from tools import exports, pacing, projection, thumbnails


class Exports(Sandbox):
    now = "2027-01-05T12:00:00"

    def setUp(self):
        super().setUp()
        self.item(platform="youtube", status="published", remote_id="AbCdEfGh_12", url="https://www.youtube.com/shorts/AbCdEfGh_12", when="2027-01-01T17:30:00", published_at="2027-01-01T17:30:00+01:00")
        self.item(platform="instagram", status="published", remote_id="17900", url="https://www.instagram.com/reel/DAbc/", when="2027-01-01T20:00:00", published_at="2027-01-01T20:00:00+01:00")
        self.item(platform="tiktok", status="published", hook="A", remote_id=None, url="https://www.tiktok.com/@x/video/7350", when="2027-01-01T19:15:00", published_at="2027-01-01T19:15:00+01:00")

    def file(self, name: str, text: str, encoding: str = "utf-8"):
        path = self.root / name
        path.write_bytes(text.encode(encoding))
        return path

    def test_youtube_studio(self):
        path = self.file("Table data.csv", "\n".join([
            "Content,Video title,Video publish time,Duration,Views,Thumbnail impressions,Thumbnail click-through rate (%),Stayed to watch (%),Average percentage viewed (%),Subscribers",
            "Total,,,,\"13,000\",,,,,",
            "AbCdEfGh_12,Quanto resta,\"Jan 1, 2027\",26,\"12,345\",\"8,000\",4.2,71.5,88.1,9",
            "ZZZZZZZZZZZ,Un altro video,\"Jan 2, 2027\",30,700,100,1.0,50,40,0",
        ]))  # fmt: skip
        found = exports.parse(path)
        self.assertEqual((found["platform"], len(found["rows"]), found["unmatched"]), ("youtube", 1, ["Un altro video"]), "la riga Total non è un video")
        row = import_metrics.normalise(found["rows"][0])
        self.assertEqual((row["views"], row["follows"], row["duration_s"]), (12345, 9, 26))
        self.assertAlmostEqual(row["skip_rate_3s"], 0.285)
        self.assertAlmostEqual(row["avg_watch_s"], 26 * 0.881)
        self.assertIn("CTR copertina 4,20%", row["notes"])

    def test_meta_spagnolo_in_utf16_con_righe_di_titolo(self):
        text = "\n".join([
            "Contenido\tEnero", "", "Identificador de la publicación\tDescripción\tDuración (segundos)\tHora de publicación\tEnlace permanente\tVisualizaciones\tAlcance\tMe gusta\tVeces que se ha compartido\tComentarios\tVeces guardado",
            "999\tTesto\t26\t01/01/2027 20:04\thttps://www.instagram.com/reel/DAbc/\t4.321\t3.900\t120\t31\t18\t44",
        ])  # fmt: skip
        found = exports.parse(self.file("reel.csv", text, "utf-16"))
        self.assertEqual((found["platform"], found["rows"][0]["post_id"]), ("instagram", "2027-01-01_instagram_QR-001_A"))
        self.assertEqual([found["rows"][0][k] for k in ("views", "reach", "shares", "saves")], [4321, 3900, 31, 44])

    def test_tiktok_senza_id_si_abbina_per_orario(self):
        text = "Video title;Post time;Total views;Total likes;Total comments;Total shares;Video link\nqualcosa;2027-01-01 19:20;1.500;90;7;12;https://vm.tiktok.com/corto\n"
        found = exports.parse(self.file("tiktok.csv", text))
        self.assertEqual((found["platform"], found["rows"][0]["post_id"], found["rows"][0]["views"]), ("tiktok", "2027-01-01_tiktok_QR-001_A", 1500))

    def test_importa_e_completa_i_dati_presi_dalle_api(self):
        path = self.file("a.csv", "Video ID,Video title,Total views,Total shares\n7350,x,900,5\n")
        with mock.patch("builtins.print"):
            self.assertEqual(exports.main([str(path)]), 0)
            self.assertFalse(c.P.metrics_real.exists(), "senza --importa non scrive niente")
            self.assertEqual(exports.main([str(path), "--importa"]), 0)
        self.assertEqual(import_metrics.load("REAL")[0]["views"], 900)

    def test_elenco_di_buffer_senza_il_tipo_di_uscita(self):
        """list_posts non dice quali post sono promemoria: di quelli Buffer non ha il link. E dall'app un video si può mandare giorni prima."""
        self.item("scheduled", "instagram", hook="B", when="2027-01-02T13:15:00", via="Buffer")
        self.item("ready", "tiktok", sid="SM-003", when="2027-01-08T12:45:00")
        reminder, early = "2027-01-02_instagram_QR-001_B", "2027-01-08_tiktok_SM-003_A"
        copy = c.load_scripts()["SM-003"]["platforms"]["tiktok"]
        path = self.file("buffer.json", json.dumps([
            {"channelService": "instagram", "sentAt": "2027-01-02T12:15:20Z", "allowedActions": ["duplicatePost"], "text": "Un testo ritoccato dopo", "metrics": None, "metricsUpdatedAt": None},
            {"channelService": "tiktok", "sentAt": "2027-01-04T12:34:40Z", "allowedActions": ["viewPost", "duplicatePost"], "text": f"{copy['caption']}\n\n{' '.join(copy['hashtags'])}", "metrics": None, "metricsUpdatedAt": None},
        ]))  # fmt: skip
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            self.assertEqual(exports.main([str(path), "--importa"]), 0)
        self.assertEqual((self.queued(reminder)["status"], self.queued(early)["status"], self.queued(early)["published_at"]), ("scheduled", "published", "2027-01-04T13:34:40+01:00"))
        self.assertIn(f"pubblicato {reminder}", out.getvalue())
        self.assertIn(f"  usciti: {early}", out.getvalue().splitlines())

    def test_promemoria_segnato_come_fatto_nell_app(self):
        """Chi pubblica tocca «pubblicato» nell'app di Buffer: il post è uscito, all'ora del tocco. Il promemoria e basta no."""
        self.item("scheduled", "instagram", hook="B", when="2027-01-02T13:15:00", via="Buffer")
        post = {"channelService": "instagram", "schedulingType": "notification", "sentAt": "2027-01-02T12:15:20Z", "updatedAt": "2027-01-02T15:57:49Z", "allowedActions": ["duplicatePost"], "metrics": None, "metricsUpdatedAt": None}
        for status, expected in (("notified", ("scheduled", None)), ("markedAsPublished", ("published", "2027-01-02T16:57:49+01:00"))):
            path = self.file("buffer.json", json.dumps([{**post, "notificationStatus": status}]))
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(exports.main([str(path), "--importa"]), 0)
            item = self.queued("2027-01-02_instagram_QR-001_B")
            self.assertEqual((item["status"], item["published_at"]), expected)

    def test_zero_visualizzazioni_dopo_due_giorni(self):
        """Prima delle 48 ore lo zero di Buffer è un numero non ancora arrivato; dopo, è un profilo da controllare."""
        self.item("scheduled", "tiktok", hook="B", when="2027-01-02T12:45:00", via="Buffer")
        zero = [{"type": "views", "value": 0}]
        for read, warned in (("2027-01-03T20:00:00Z", False), ("2027-01-04T12:00:00Z", True)):
            path = self.file("buffer.json", json.dumps([{"channelService": "tiktok", "sentAt": "2027-01-02T11:46:10Z", "metrics": zero, "metricsUpdatedAt": read}]))
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                exports.main([str(path), "--importa"])
            self.assertEqual("ancora zero visualizzazioni dopo due giorni: 2027-01-02_tiktok_QR-001_B" in out.getvalue(), warned, read)
        self.assertFalse(c.P.metrics_real.exists(), "uno zero non entra fra le metriche: falserebbe la mediana")

    def test_elenco_di_buffer(self):
        """TikTok esce da solo e porta i numeri. Di Instagram su un profilo personale Buffer sa solo che è partita la notifica."""
        for platform, hook, when in (("tiktok", "B", "2027-01-02T12:45:00"), ("instagram", "B", "2027-01-02T13:15:00"), ("tiktok", "C", "2027-01-03T12:45:00")):
            self.item("scheduled", platform, hook=hook, when=when, via="Buffer")
        first, reminder, fresh = "2027-01-02_tiktok_QR-001_B", "2027-01-02_instagram_QR-001_B", "2027-01-03_tiktok_QR-001_C"

        def post(platform: str, sent, read=None, kind="automatic", **numbers) -> dict:
            metrics = [{"type": name, "value": value} for name, value in numbers.items()] or None
            return {"channelService": platform, "sentAt": sent, "schedulingType": kind, "metrics": metrics, "metricsUpdatedAt": read}

        path = self.file("buffer.json", json.dumps({"posts": [
            post("tiktok", "2027-01-02T11:46:10Z", "2027-01-04T06:00:00Z", views=900, reach=820, reactions=40, comments=7, shares=12, averageTimeWatched=14.2, engagementRate=6.5),
            post("instagram", "2027-01-02T12:15:20Z", kind="notification"),
            post("tiktok", "2027-01-03T11:45:30Z", "2027-01-03T10:00:00Z", views=0, reach=0, reactions=0),
            post("tiktok", "2027-01-04T18:00:00Z", "2027-01-05T06:00:00Z", views=50),
            post("tiktok", None),
        ]}))  # fmt: skip
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            self.assertEqual(exports.main([str(path)]), 0)
            self.assertEqual((self.queued(first)["status"], c.P.metrics_real.exists()), ("scheduled", False), "senza --importa non scrive niente")
            self.assertEqual(exports.main([str(path), "--importa"]), 0)
            self.assertEqual(exports.main([str(path), "--importa"]), 0)
        said = out.getvalue().splitlines()
        self.assertIn("Buffer: 2 post segnati come usciti, numeri di 1 post, 1 che la coda non conosce", said)
        self.assertIn("Buffer: 0 post segnati come usciti, numeri di 1 post, 1 che la coda non conosce", said, "la seconda volta non cambia niente")
        self.assertTrue(any(line.endswith(f"pubblicato {reminder}") for line in said), "se è online lo sa solo chi l'ha pubblicato")
        self.assertEqual([self.queued(x)["status"] for x in (first, reminder, fresh)], ["published", "scheduled", "published"])
        self.assertEqual((self.queued(first)["published_at"], self.queued(first)["url"]), ("2027-01-02T12:46:10+01:00", None))
        rows = import_metrics.load("REAL")
        self.assertEqual([r["post_id"] for r in rows], [first], "zero visualizzazioni lette prima dell'uscita non sono un risultato")
        self.assertEqual([rows[0][k] for k in ("views", "reach", "likes", "comments", "shares", "avg_watch_s", "captured_at")], [900, 820, 40, 7, 12, 14.2, "2027-01-04T07:00:00+01:00"])

    def test_file_sconosciuto(self):
        with self.assertRaisesRegex(exports.ExportError, "export_columns.json"):
            exports.parse(self.file("x.csv", "nome,cognome\na,b\n"))
        with self.assertRaises(exports.ExportError):
            exports.parse(self.file("vuoto.csv", ""))

    def test_json_e_numeri(self):
        path = self.file("a.json", json.dumps({"data": [{"Video ID": "7350", "Video title": "x", "Total views": 900, "Duration": "0:00:26"}]}))
        self.assertEqual(exports.parse(path)["rows"][0]["duration_s"], 26)
        self.assertEqual([exports.count(x) for x in ("12,345", "1.234.567", "87", "", None)], [12345, 1234567, 87, None, None])
        self.assertEqual([exports.seconds(x) for x in ("1:05", "21.4", "21 s", "")], [65, 21.4, 21, None])


class Pacing(Sandbox):
    def clip(self, video: str, audio: str) -> str:
        path = str(self.root / "clip.mp4")
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", video, "-f", "lavfi", "-i", audio, "-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p", "-c:a", "aac", "-shortest", path], check=True)
        return path

    def test_video_vivo(self):
        found = pacing.analyse(self.clip("testsrc2=s=540x960:r=30:d=5", "sine=f=300:d=5"))
        self.assertEqual((found["score"], found["problems"], found["dead"]), (100, [], []))

    def test_parlato_troppo_veloce_o_troppo_lento(self):
        """Conta la battuta più fitta, non la media: basta quella per non farsi capire."""
        path = self.clip("testsrc2=s=540x960:r=30:d=5", "sine=f=300:d=5")
        slow, fast = pacing.AUDIO["syllables_per_s"]
        for paces, said in (((6.0, fast), None), ((5.0, 9.7), "una battuta arriva a 9,7 sillabe al secondo"), ((slow / 2, slow / 2), "parlato lento")):
            text, clock, beats = "Poi si calma e in tre anni sono pochi euro.", 0.0, []
            for pace in paces:
                words = []
                for word in text.split():
                    words.append({"text": word, "start": clock, "end": clock + pacing.c.syllables(word) / pace})
                    clock = words[-1]["end"]
                beats.append({"words": words})
            (self.root / "metadata.json").write_text(json.dumps({"beats": beats}), encoding="utf-8")
            found = pacing.analyse(path)
            self.assertEqual(len(found["problems"]), 1 if said else 0, found["problems"])
            self.assertIn(said or "", " ".join(found["problems"]))

    def test_silenzio_e_immagine_ferma(self):
        """Muto da 2 a 5 e fermo da 3 in poi: morti sono i secondi da 3 a 5."""
        path = self.clip("testsrc2=s=540x960:r=30:d=3,tpad=stop_mode=clone:stop_duration=5", "sine=f=300:d=8,volume='if(between(t,2,5),0,1)':eval=frame")
        found = pacing.analyse(path)
        self.assertEqual(len(found["dead"]), 1)
        self.assertAlmostEqual(found["dead"][0][0], 3.0, delta=0.25)
        self.assertAlmostEqual(found["dead"][0][1], 5.0, delta=0.25)
        text = " ".join(found["problems"])
        self.assertIn("silenzio di 3", text)
        self.assertIn("immagine ferma", text)
        self.assertLess(found["score"], 60)
        out = self.root / "pulito.mp4"
        self.assertAlmostEqual(pacing.trim(path, out), 3 - pacing.AUDIO["keep_pause_s"], delta=0.2)
        self.assertEqual(pacing.silences(out, 5), [])

    def test_partenza_muta(self):
        found = pacing.analyse(self.clip("color=gray:s=540x960:r=30:d=4", "sine=f=300:d=4,volume='if(lt(t,1),0,1)':eval=frame"))
        self.assertIn("parte in silenzio per 1", found["problems"][0])
        self.assertIn("nei primi 1.5 s non si muove", found["problems"][1])


class Thumbnails(Sandbox):
    def test_ogni_video_ha_una_copertina_leggibile_dentro_il_ritaglio(self):
        for sid, script in c.load_scripts().items():
            for hook in c.HOOKS:
                scores = []
                for template in thumbnails.TEMPLATES:
                    seen, img = [], thumbnails.backdrop(script, "verticale")
                    thumbnails.TEMPLATES[template](img, thumbnails.Ruler(img, seen), script, hook, "verticale")
                    scores.append(thumbnails.measure(img, seen, "verticale")["score"])
                    x0, y0, x1, y1 = thumbnails.area("verticale")
                    for box, text in seen:
                        self.assertTrue(box[0] >= x0 - 12 and box[2] <= x1 + 12 and box[1] >= y0 - 30 and box[3] <= y1 + 30, (sid, template, text, box))
                self.assertGreaterEqual(max(scores), thumbnails.READABLE, (sid, hook))

    def test_non_svela_il_finale_e_cambia_con_l_hook(self):
        script = c.load_scripts()["QR-001"]
        end = c.num_it(script["data"]["end"])
        for template in thumbnails.TEMPLATES:
            seen, img = [], thumbnails.backdrop(script, "verticale")
            thumbnails.TEMPLATES[template](img, thumbnails.Ruler(img, seen), script, "A", "verticale")
            self.assertNotIn(end, " ".join(text for _, text in seen))
        chosen = {thumbnails.build(script, hook, self.root / hook)["chosen"]["verticale"] for hook in c.HOOKS}
        self.assertEqual(len(chosen), 3, "tre hook, tre copertine diverse da confrontare")
        self.assertEqual(len(list((self.root / "A").glob("*.jpg"))), 6)

    def test_diventa_la_copertina_del_video(self):
        folder = self.ready_video("QR-001", "A")
        before = (folder / "cover.jpg").read_bytes()
        done = thumbnails.build(c.load_scripts()["QR-001"], "A")
        after = (folder / "cover.jpg").read_bytes()
        self.assertNotEqual(before, after)
        self.assertEqual(after, (folder / "copertine" / f"{done['chosen']['verticale']}_verticale.jpg").read_bytes())

    def test_punteggio_basso_se_il_testo_e_piccolo(self):
        script = c.load_scripts()["QR-001"]
        img = thumbnails.backdrop(script, "verticale")
        seen = []
        thumbnails.Ruler(img, seen).text((540, 900), "testo minuscolo su fondo scuro", font=scenes.font("bold", 40), fill=(90, 90, 96), anchor="mm")
        self.assertLess(thumbnails.measure(img, seen, "verticale")["score"], 60)


class Followers(LiveSandbox):
    def test_numeri_dalle_api_e_a_mano(self):
        self.api.on("GET", "/yt/channels", {"items": [{"id": "C", "statistics": {"subscriberCount": "1230", "hiddenSubscriberCount": False}}]})
        self.api.on("GET", "/ig/178400", {"followers_count": 870})
        self.assertEqual(followers.fetch(), {"youtube": 1230, "instagram": 870}, "TikTok non li dà: niente numero inventato")
        followers.record("tiktok", 400)
        followers.record("tiktok", 410)
        self.assertEqual(followers.latest(), {"instagram": 870, "tiktok": 410, "youtube": 1230})
        self.assertEqual(len(followers.history()), 3, "un numero al giorno per piattaforma")
        with open(followers.path(), encoding="utf-8", newline="") as fh:
            self.assertEqual(next(csv.reader(fh)), list(followers.COLUMNS))

    def test_errore_dell_api_non_ferma_le_altre(self):
        self.api.on("GET", "/yt/channels", (403, {"error": {"message": "quota"}}))
        self.api.on("GET", "/ig/178400", {"followers_count": 870})
        said = []
        self.assertEqual(followers.fetch(said.append), {"instagram": 870})
        self.assertIn("YouTube", said[0])


class Projection(Sandbox):
    now = "2027-02-10T12:00:00"

    def small(self, *changes):
        return projection.simulate({}, None, changes or ({},), months=24, runs=300)

    def real(self, posts: int, views, follows: int | None = 1, revenue=None) -> None:
        rows = []
        for n in range(posts):
            day = c.now() - timedelta(days=4 + n % 10)
            seen = views(n)
            rows.append(import_metrics.normalise({
                "dataset": "REAL", "post_id": f"p{n}", "platform": "tiktok", "content_id": "QR-001", "hook": "A", "published_at": day.isoformat(), "captured_at": c.now().isoformat(), "duration_s": 25, "views": seen, "reach": seen,
                "likes": 10, "comments": 3, "shares": seen // 100, "avg_watch_s": 17, "follows": follows, "revenue_eur": revenue,
            }))  # fmt: skip
        import_metrics.add_real(rows)

    def test_ripetibile_e_ogni_leva_aiuta(self):
        base, *others = self.small({}, *(change for _, change in projection.LEVERS))
        np.testing.assert_array_equal(base, self.small()[0], "uno scenario da solo o con gli altri dà gli stessi numeri")
        np.testing.assert_array_equal(others[4], self.small(projection.LEVERS[4][1])[0], "anche quello con il secondo canale")
        self.assertTrue((np.diff(base, axis=1) >= 0).all())
        for (name, _), total in zip(projection.LEVERS, others):
            self.assertGreater(np.median(total[:, -1]), np.median(base[:, -1]), name)
        rows = projection.spread(base)
        self.assertTrue(all(r["p10"] < r["p50"] < r["p90"] for r in rows))
        full = projection.simulate({}, None, runs=300)[0]
        easy, hard = projection.reach(full, 10_000), projection.reach(full, 1_000_000)
        self.assertGreater(easy["by"]["24"], hard["by"]["24"])

    def test_con_i_nostri_dati_cambia(self):
        self.assertFalse(projection.report(runs=100)["own_data"])
        self.real(40, lambda n: 20_000 + 100 * n, follows=30)
        followers.record("tiktok", 1200)
        own = projection.observed()
        self.assertAlmostEqual(own["median"]["tiktok"], 21_950, delta=60)
        self.assertAlmostEqual(own["conversion"], 1000 * 30 / 21_950, delta=0.05)
        found = projection.report(runs=300)
        self.assertTrue(found["own_data"])
        self.assertGreater(found["months"][0]["p50"], 1200)
        fresh = projection.spread(projection.simulate({"tiktok": 1200}, None, runs=300)[0])
        self.assertGreater(found["months"][11]["p50"], fresh[11]["p50"], "views vere più alte dell'ipotesi: la proiezione sale")

    def test_cancelli_chiusi_senza_dati_e_aperti_dai_dati(self):
        state = projection.phases()
        self.assertEqual((state["current"], state["phases"][0]["gates"][0]["open"], state["measured"]["followers"]), (1, False, None))
        self.real(40, lambda n: 20_000, follows=30, revenue=2)
        followers.record("tiktok", 12_000)
        registry = c.read_json(c.P.registry)
        registry["formats"]["QR"]["status"] = "SCALE"
        c.write_json(c.P.registry, registry)
        state = projection.phases()
        self.assertTrue(state["phases"][0]["open"], state["phases"][0]["gates"])
        self.assertEqual(state["current"], 2)
        self.assertEqual(state["measured"]["revenue_per_1000_views"], 0.1)
        page = projection.tables(projection.report(runs=100), state)["cancelli"]
        self.assertIn("| 12.000 | aperto |", page)
        private = [g for p in state["phases"] for g in p["gates"] if g["metric"] in ("median_views", "follows_per_1000_views", "revenue_30d", "revenue_per_1000_views")]
        self.assertTrue(all(g["value"] for g in private))
        self.assertEqual(page.count("| nella dashboard |"), len(private), "views e incassi nostri non finiscono nella roadmap, che è pubblica")

    def test_allarme_se_dopo_540_post_i_follower_sono_pochi(self):
        measured = {**projection.progress(), "posts": 540, "followers": 900}
        self.assertTrue(projection.phases(measured)["phases"][0]["alarm"]["on"])
        self.assertFalse(projection.phases({**measured, "followers": 5000})["phases"][0]["alarm"]["on"])
        self.assertFalse(projection.phases({**measured, "posts": 100})["phases"][0]["alarm"]["on"])

    def test_mai_dati_finti(self):
        self.assertEqual(projection.observed()["posts"], 0)
        self.assertTrue(c.P.metrics_mock.exists(), "i dati finti ci sono, ma la proiezione non li usa")
