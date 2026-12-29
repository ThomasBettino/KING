"""Metriche: import, scaricamento dalle API (finte), mediane, secondo esatto del crollo."""
from __future__ import annotations

import contextlib
import csv
import io

from growth.analytics import business, compare_median, fetch_metrics, followers, import_metrics, okr, retention_drop
from pipelines import common as c
from pipelines.autoposter import post_queue, scheduler
from pipelines.autoposter.connectors import CONNECTORS
from pipelines.tests.helpers import LiveSandbox, Sandbox


def quiet(*args, **kwargs):
    pass


ROW = {"dataset": "REAL", "post_id": "p1", "platform": "tiktok", "content_id": "QR-001", "hook": "A", "published_at": "2027-01-01T19:15:00", "captured_at": "2027-01-04T19:15:00", "duration_s": "24,2", "views": "1.234"}


class Import(Sandbox):
    def test_numeri_scritti_in_tutti_i_modi(self):
        for text, value in (("1.234", 1234), ("1234", 1234), ("12,5", 12.5), ("12.5", 12.5), ("45%", 45), ("1.234,5", 1234.5), ("1,234.5", 1234.5), ("", None), ("n.d.", None), ("1 234", 1234)):
            self.assertEqual(import_metrics.number(text), value, text)

    def test_riga_completa(self):
        row = import_metrics.normalise({**ROW, "skip_rate_3s_pct": "41,5", "completion_rate_pct": "33%", "retention_curve": "0:100;3:58,5;24:33", "eligibility_flags": "has_watermark;is_repost"})
        self.assertEqual((row["views"], row["duration_s"], row["skip_rate_3s"], row["completion_rate"]), (1234, 24.2, 0.415, 0.33))
        self.assertEqual(row["retention_curve"], [(0, 1), (3, 0.585), (24, 0.33)])
        self.assertEqual(row["eligibility_flags"], ["has_watermark", "is_repost"])

    def test_righe_sbagliate_spiegano_perche(self):
        for change, expected in (({"views": ""}, "mancano views"), ({"dataset": "FINTO"}, "dataset"), ({"platform": "facebook"}, "piattaforma"), ({"hook": "D"}, "hook"), ({"captured_at": "2026-12-01T10:00:00"}, "precede"), ({"completion_rate_pct": "140"}, "fuori da 0-100"), ({"likes": "-3"}, "negativo"), ({"duration_s": "0"}, "durata"), ({"views": "tante"}, "non leggibile")):
            with self.assertRaisesRegex(import_metrics.MetricsError, expected):
                import_metrics.normalise({**ROW, **change}, 7)

    def test_i_dati_finti_non_entrano_fra_i_veri(self):
        fake = import_metrics.normalise({**ROW, "dataset": "MOCK_ONLY"})
        with self.assertRaises(import_metrics.MetricsError):
            import_metrics.add_real([fake])
        self.assertFalse(c.P.metrics_real.exists())
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(import_metrics.main([str(c.P.metrics_mock)]), 1)
        self.assertEqual(import_metrics.load("REAL"), [])

    def test_vale_la_rilevazione_piu_recente_senza_perdere_colonne(self):
        import_metrics.add_real([import_metrics.normalise({**ROW, "completion_rate_pct": "33", "views": "100"})])
        import_metrics.add_real([import_metrics.normalise({**ROW, "captured_at": "2027-01-06T19:15:00", "views": "300", "shares": "4"})])
        import_metrics.add_real([import_metrics.normalise({**ROW, "captured_at": "2027-01-03T19:15:00", "views": "50"})])
        row = import_metrics.load("REAL")[0]
        self.assertEqual((row["views"], row["shares"], row["completion_rate"]), (300, 4, 0.33))

    def test_denominatore_unico_per_piattaforma(self):
        rows = [import_metrics.normalise({**ROW, "post_id": f"p{n}", "reach": reach, "shares": 10}) for n, reach in enumerate(("1000", ""))]
        self.assertEqual({r["denominator"] for r in import_metrics.derive(rows)}, {"views"})

    def test_modello_csv_allineato(self):
        header = (c.P.analytics / "templates" / "metrics_template.csv").read_text(encoding="utf-8").strip()
        self.assertEqual(header.split(","), import_metrics.COLUMNS)

    def test_lo_schema_descrive_le_stesse_colonne(self):
        book = c.read_json(c.P.analytics / "metrics_schema.json")
        self.assertEqual([x["name"] for x in book["columns"]], import_metrics.COLUMNS)
        self.assertEqual({x["name"] for x in book["columns"] if x["required"]}, set(import_metrics.REQUIRED))
        self.assertEqual(book["minimum"], list(fetch_metrics.FILL))
        row = import_metrics.derive([import_metrics.normalise(book["example"])])[0]
        self.assertEqual((row["views"], row["duration_s"], row["skip_rate_3s"], len(row["retention_curve"])), (4200, 26.2, 0.38, 7))
        for name, columns in (("followers.csv", followers.COLUMNS), ("business.csv", business.COLUMNS)):
            self.assertEqual(book["other_files"][name]["columns"], list(columns))


class Fetch(LiveSandbox):
    now = "2027-01-06T19:00:00"

    def setUp(self):
        super().setUp()
        self.item(status="published", platform="youtube", when="2027-01-02T17:30:00", remote_id="VIDEO1", published_at=c.parse_dt("2027-01-02T17:30:00").isoformat())
        self.item(status="published", platform="instagram", sid="SM-001", hook="B", when="2027-01-02T13:15:00", remote_id="MEDIA1", published_at=c.parse_dt("2027-01-02T13:15:00").isoformat())
        self.item(status="published", platform="tiktok", when="2027-01-02T19:15:00", remote_id="7", published_at=c.parse_dt("2027-01-02T19:15:00").isoformat())
        self.item(status="published", platform="youtube", sid="CR-001", when="2027-01-06T12:00:00", remote_id="NUOVO", published_at=c.parse_dt("2027-01-06T12:00:00").isoformat())
        self.api.on("GET", "/yta/reports", self.analytics)
        self.insights = {"views": 2100, "reach": 1800, "likes": 70, "comments": 5, "shares": 14, "saved": 9, "ig_reels_avg_watch_time": 11200, "reels_skip_rate": 48.5}
        self.api.on("GET", "/ig/MEDIA1/insights", lambda r: {"data": [{"name": k, "values": [{"value": self.insights[k]}]} for k in r.query["metric"].split(",") if k in self.insights]})

    def analytics(self, request):
        if request.query["filters"] != "video==VIDEO1":
            return {"rows": []}
        dimension = request.query.get("dimensions")
        if dimension == "elapsedVideoTimeRatio":
            return {"rows": [[n / 100, 1.05 - 0.007 * n] for n in range(1, 101)]}
        if dimension == "subscribedStatus":
            return {"rows": [["SUBSCRIBED", 300], ["UNSUBSCRIBED", 2700]]}
        return {"rows": [[3000, 80, 6, 9, 4, 15]]}

    def test_dalle_api_al_formato_unico(self):
        said = []
        self.assertEqual((fetch_metrics.fetch(said.append)["fetched"], len(self.api.calls("GET", "/ig/MEDIA1/insights"))), (2, 1))
        rows = {r["platform"]: r for r in import_metrics.load("REAL")}
        yt, ig = rows["youtube"], rows["instagram"]
        self.assertEqual((yt["views"], yt["shares"], yt["follows"], yt["avg_watch_s"], yt["non_follower_reach_share"]), (3000, 9, 4, 15, 0.9))
        third = round(3 / yt["duration_s"] * 100)
        self.assertAlmostEqual(yt["skip_rate_3s"], 1 - (1.05 - 0.007 * third), places=2)
        self.assertAlmostEqual(yt["completion_rate"], 0.35, places=2)
        self.assertEqual(len(yt["retention_curve"]), 100)
        self.assertEqual((ig["reach"], ig["saves"], ig["avg_watch_s"], ig["skip_rate_3s"]), (1800, 9, 11.2, 0.485))
        for platform, row in rows.items():  # quello che lo schema promette dalle API arriva davvero, e niente di più
            promised = {x["name"].removesuffix("_pct") for x in c.read_json(c.P.analytics / "metrics_schema.json")["columns"] if x["from"][platform] == "API"}
            self.assertEqual({k for k in (*import_metrics.COUNTS, *import_metrics.RATES, "avg_watch_s", "retention_curve") if row[k] not in (None, [])}, promised, platform)

    def test_tiktok_a_mano_gia_compilato(self):
        fetch_metrics.fetch(quiet)
        path = fetch_metrics.todo_path()
        with open(path, encoding="utf-8", newline="") as fh:
            rows = list(csv.DictReader(fh))
        self.assertEqual([(r["platform"], r["content_id"], r["views"]) for r in rows], [("tiktok", "QR-001", "")])
        rows[0].update(views="4.200", likes="190", comments="12", shares="31", avg_watch_s="13,5", completion_rate_pct="34")
        with open(path, "w", encoding="utf-8", newline="") as fh:  # come lo salva Excel in italiano
            writer = csv.DictWriter(fh, import_metrics.COLUMNS, delimiter=";")
            writer.writeheader()
            writer.writerows(rows)
        self.assertEqual(fetch_metrics.fetch(quiet)["imported"], 1)
        row = next(r for r in import_metrics.load("REAL") if r["platform"] == "tiktok")
        self.assertEqual((row["views"], row["shares"], row["avg_watch_s"]), (4200, 31, 13.5))
        self.assertFalse(path.exists(), "niente più da compilare")

    def test_numeri_non_ancora_arrivati(self):
        self.api.on("GET", "/yta/reports", {"rows": []})
        self.assertEqual(fetch_metrics.fetch(quiet)["manual"], ["2027-01-02_tiktok_QR-001_A"], "YouTube ha solo ritardo: si aspetta")
        self.at("2027-01-08T19:00:00")
        self.assertIn("2027-01-02_youtube_QR-001_A", fetch_metrics.fetch(quiet)["manual"])

    def test_instagram_senza_skip_rate(self):
        self.api.on("GET", "/ig/MEDIA1/insights", lambda r: (400, {"error": {"code": 100, "message": "metric reels_skip_rate"}}) if "skip" in r.query["metric"] else {"data": [{"name": "views", "values": [{"value": 900}]}, {"name": "ig_reels_avg_watch_time", "total_value": {"value": 9000}}]})
        fetch_metrics.fetch(quiet)
        row = next(r for r in import_metrics.load("REAL") if r["platform"] == "instagram")
        self.assertEqual((row["views"], row["avg_watch_s"], row["skip_rate_3s"]), (900, 9, None))

    def test_un_errore_non_ferma_gli_altri_e_non_mostra_chiavi(self):
        self.api.on("GET", "/yta/reports", (403, {"error": {"message": "vietato", "errors": [{"reason": "forbidden"}]}}))
        said = []
        self.assertEqual(fetch_metrics.fetch(said.append)["fetched"], 1)
        text = "\n".join(said)
        self.assertIn("metriche non lette", text)
        for secret in ("yt-access-0001", "meta-token-0001"):
            self.assertNotIn(secret, text)

    def test_link_messo_a_mano_trova_l_id(self):
        self.api.on("GET", "/ig/178400/media", {"data": [{"id": "111", "permalink": "https://www.instagram.com/reel/AAA/"}, {"id": "222", "permalink": "https://www.instagram.com/reel/BBB/"}]})
        item = self.item(status="ready", platform="instagram", when="2027-01-06T20:00:00")
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(scheduler.main(["pubblicato", item["id"], "https://www.instagram.com/reel/BBB/?igsh=x"]), 0)
        self.assertEqual(post_queue.load()["items"][item["id"]]["remote_id"], "222")

    def test_id_dal_link(self):
        for link in ("https://www.youtube.com/shorts/abc123?feature=share", "https://youtu.be/abc123?si=x", "https://www.youtube.com/watch?v=abc123&t=2", "https://www.youtube.com/shorts/abc123/"):
            self.assertEqual(CONNECTORS["youtube"]().find(link), "abc123", link)
        self.assertEqual(CONNECTORS["tiktok"]().find("https://www.tiktok.com/@nome/video/7123?is_from_webapp=1"), "7123")


class Median(Sandbox):
    def rows(self, n=6, **over):
        base = {**ROW, "avg_watch_s": 12, "shares": 10, "views": 1000, "duration_s": 24}
        return import_metrics.derive([import_metrics.normalise({**base, "post_id": f"p{i}", "published_at": f"2027-01-{i + 1:02d}T19:15:00", "captured_at": "2027-01-15T10:00:00", **over}) for i in range(n)])

    def test_finestra_di_14_giorni_e_minimo_post(self):
        limits = c.load_thresholds()
        self.assertEqual(compare_median.medians(self.rows(6), limits)["tiktok"]["posts"], 6)
        old = self.rows(3) + self.rows(4, published_at="2026-12-20T10:00:00")
        found = compare_median.medians(old, limits)["tiktok"]
        self.assertEqual((found["posts"], found["retention"]), (3, None))

    def test_indice(self):
        limits, rows = c.load_thresholds(), self.rows(6)
        median = compare_median.medians(rows, limits)["tiktok"]
        self.assertAlmostEqual(compare_median.index(rows[0], median, limits), 1.0)
        strong = {**rows[0], "retention": 0.75, "shares": 23}
        self.assertAlmostEqual(compare_median.index(strong, median, limits), 0.6 * 1.5 + 0.4 * 2.0)
        viral = {**rows[0], "shares": 5000}
        self.assertAlmostEqual(compare_median.index(viral, median, limits), 0.6 + 0.4 * 2.0, msg="un picco solo non basta a salvare un format")

    def test_bandiere_e_post_mai_visti_fuori_dalla_mediana(self):
        limits = c.load_thresholds()
        rows = self.rows(6) + self.rows(3, eligibility_flags="is_repost") + self.rows(3, views=40)
        self.assertEqual(compare_median.medians(rows, limits)["tiktok"]["posts"], 6)


class Drop(Sandbox):
    def test_secondo_esatto(self):
        points = [(t / 2, 1 - 0.005 * t - (0.18 if t / 2 >= 15 else 0)) for t in range(0, 57)]
        found = retention_drop.collapse(points, 28.0)
        self.assertAlmostEqual(found["second"], 14.5, delta=0.6)
        self.assertGreater(found["speed"], 5)

    def test_discesa_regolare_e_curve_corte(self):
        smooth = [(t, 0.98**t) for t in range(0, 29)]
        self.assertIsNone(retention_drop.collapse(smooth, 28))
        self.assertIsNone(retention_drop.collapse(smooth[:4], 28))

    def test_battuta_in_onda(self):
        script = c.load_scripts()["QR-001"]
        beats = c.timeline(script, "A")
        row = {"content_id": "QR-001", "hook": "A", "duration_s": beats[-1]["end"] * 1.2}
        wanted = beats[3]
        middle = (wanted["start"] + wanted["end"]) / 2 * 1.2
        self.assertEqual(retention_drop.beat_for(row, script, middle)["voice"], wanted["voice"], "il video vero dura il 20% in più: i secondi si riscalano")


class Goals(Sandbox):
    """goals.md dice le stesse soglie che usano diagnosi e kill switch, e il passo si misura solo sui dati veri."""

    now = "2027-01-16T10:00:00"

    def test_tabelle_allineate_alle_soglie(self):
        text = c.P.goals.read_text(encoding="utf-8")
        for name, body in okr.tables().items():
            self.assertIn(body, text, f"tabella «{name}» vecchia: python3 growth/analytics/okr.py --scrivi")

    def test_senza_dati_niente_e_zero(self):
        found = okr.progress()
        self.assertEqual({x["state"] for x in found["counts"]}, {"da misurare"})
        self.assertEqual({cell["ok"] for q in found["quality"] for cell in q["cells"].values()}, {None})

    def test_passo_a_meta_mese(self):
        rows = [import_metrics.normalise({**ROW, "post_id": f"2027-01-0{d}_{p}_{sid}_A", "platform": p, "content_id": sid, "published_at": f"2027-01-0{d}T12:00:00", "captured_at": "2027-01-15T12:00:00", "views": views}) for d, p, sid, views in ((1, "tiktok", "CR-002T", 60_000), (1, "youtube", "CR-002", 70_000), (2, "youtube", "QR-001", 900))]
        before = import_metrics.normalise({**ROW, "post_id": "2026-12-30_tiktok_SM-001_A", "published_at": "2026-12-30T12:00:00", "captured_at": "2027-01-15T12:00:00", "views": 500_000})
        import_metrics.add_real([*rows, before])
        business.record("calcolatore", "2027-01-05", clicks=300, leads=10)
        business.record("calcolatore", "2026-12-20", leads=500)
        found = okr.progress()
        self.assertEqual(found["gone"], 0.5)
        self.assertEqual({x["name"]: (x["value"], x["state"]) for x in found["counts"]}, {
            "video diversi pubblicati": (2, "indietro"), "post pubblicati": (3, "indietro"), "views": (130_900, "in linea"), "views del post migliore": (70_000, "raggiunto"),
            "clic sul calcolatore": (300, "raggiunto"), "contatti": (10, "indietro"), "incassi": (0, "indietro"),
        })  # fmt: skip
