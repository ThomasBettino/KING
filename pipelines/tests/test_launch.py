"""Il giorno 1: si sposta tutto insieme finché non è uscito niente, e da solo se la pubblicazione si accende tardi."""
from __future__ import annotations

import contextlib
import hashlib
import io
from datetime import date, timedelta
from unittest import mock

from agents import architect, distributor
from agents.base import Context
from pipelines import build_calendar, launch, mock_metrics, pages, validate
from pipelines import common as c
from pipelines.autoposter import credentials, post_queue, scheduler
from pipelines.tests.helpers import LiveSandbox

FIRST, LATER = date(2027, 1, 1), date(2027, 1, 12)


def quiet(*args):
    pass


def files() -> dict:
    return {c.rel(p): hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(c.P.growth.rglob("*")) if p.is_file()}


def plan() -> list:
    """Che cosa esce, con quale apertura e per quale prova, senza le date."""
    return [[(s["content_id"], s["order"], s["test_id"], s["posts"]) for s in d["slots"] if s.get("content_id")] for d in c.calendar_days()]


class Launch(LiveSandbox):
    now = "2026-12-29T12:00:00"

    def setUp(self):
        super().setUp()
        mock_metrics.write()  # la copia dei test parte dai file del progetto, che possono avere numeri finti di un giro fa
        pages.write()

    def test_avanti_e_indietro_torna_tutto_uguale(self):
        before, contents, lots = files(), plan(), {n: [sid for sid, _ in rows] for n, rows in pages.lots().items()}
        launch.move(LATER)
        self.assertEqual(plan(), contents, "stessi video, stessa rotazione delle aperture, stessa prova")
        dates = [d["date"] for d in c.calendar_days()]
        self.assertEqual(dates, [x.isoformat() for x in c.day_range(LATER, len(contents))])
        self.assertEqual([p.stem for p in c.calendar_files()], ["2027-01", "2027-02"])
        for path in c.calendar_files():
            self.assertEqual(build_calendar.check(c.read_json(path), c.load_scripts(), c.load_backlog()), [], path.stem)
        limits, tests = c.load_thresholds(), build_calendar.load_registry()["tests"]
        self.assertEqual((limits["window"], limits["output"]["scale_from"]), ({"start": "2027-01-12", "end": "2027-02-10"}, "2027-01-29"))
        self.assertEqual({(t["from"], t["to"], t["readout"]) for t in tests if t["id"].endswith("-1")}, {("2027-01-12", "2027-01-18", "2027-01-21")})
        self.assertEqual({n: [sid for sid, _ in rows] for n, rows in pages.lots().items()}, lots)
        self.assertEqual(pages.write(), [], "le pagine sono già quelle nuove")
        self.assertIn("Dal 12 gennaio al 10 febbraio 2027.", c.P.goals.read_text(encoding="utf-8"))
        self.assertTrue(all(not validate.off_test(s, c.tests_by_content().get(sid)) for sid, s in c.load_scripts().items()))
        launch.move(date(2027, 3, 3))
        self.assertEqual([p.stem for p in c.calendar_files()], ["2027-03", "2027-04"], "i mesi rimasti vuoti spariscono")
        self.at("2027-03-26T04:00:00")
        halfway = files()
        self.assertEqual(architect.lengthen()[0][0], "2027-04-03", "il mese cominciato a metà continua dal giorno dopo")
        self.assertEqual(architect.check_calendars(quiet), 0)
        c.write_json(c.P.calendar / "2027-04.json", {**(april := c.read_json(c.P.calendar / "2027-04.json")), "days": april["days"][:2]})
        self.assertEqual(files(), halfway, "i giorni di prima non cambiano")
        launch.move(FIRST)
        self.assertEqual(files(), before)

    def test_un_lavoro_interrotto_si_completa_rifacendolo(self):
        with mock.patch.object(build_calendar, "save", side_effect=KeyboardInterrupt), self.assertRaises(KeyboardInterrupt):
            launch.move(LATER)
        self.assertEqual((c.day_one(), c.load_thresholds()["window"]["start"]), ("2027-01-01", "2027-01-12"))
        launch.move(LATER)
        halfway = files()
        launch.move(FIRST)
        launch.move(LATER)
        self.assertEqual(files(), halfway)

    def test_dopo_la_prima_uscita_non_si_sposta(self):
        before, out = files(), io.StringIO()
        for status, over in (("published", {}), ("scheduled", {}), ("ready", {"in_flight": {"at": "2027-01-01T12:45:00"}})):
            self.item(status, when="2027-01-01T12:45:00", **over)
            with contextlib.redirect_stdout(out):
                self.assertEqual(launch.main(["2027-01-12"]), 1, status)
        self.assertIn("non si sposta più", out.getvalue())
        self.assertEqual(files(), before)
        self.at("2027-01-20T09:00:00")
        self.assertEqual(launch.notice(), "")

    def test_i_tentativi_falliti_non_contano_quelli_incerti_si(self):
        for n in range(1, 3):  # due giorni di chiavi sbagliate
            self.item("failed", sid="SM-001", when=f"2027-01-0{n}T12:45:00", last_error="chiave rifiutata")
        self.at("2027-01-02T20:00:00")
        launch.move(launch.next_day())
        items = post_queue.load()["items"]
        self.assertEqual((c.day_one(), {i["status"] for i in items.values()}), ("2027-01-03", {"draft"}))
        self.item("failed", sid="SM-001", when="2027-01-03T12:45:00", in_flight={"step": "invio", "at": "2027-01-03T12:45:00+01:00"})
        self.at("2027-01-05T09:00:00")
        self.assertTrue(launch.started(), "può essere uscito: prima lo controlla una persona")

    def test_acceso_tardi_il_piano_ricomincia_dal_primo_giorno_utile(self):
        for sid in ("SM-001", "QR-001"):
            for hook in c.HOOKS:
                self.ready_video(sid, hook)
        said = []
        self.assertTrue(scheduler.is_live())
        self.at("2027-01-12T10:00:00")
        scheduler.tick(render=False, say=said.append)
        self.assertEqual((c.day_one(), said[0].strip()), ("2027-01-13", "il giorno 1 era passato senza uscite: il piano ricomincia il 13 gennaio"))
        self.assertEqual(self.queued("2027-01-13_tiktok_SM-001_A")["status"], "ready")
        self.at("2027-01-13T12:45:00")
        scheduler.tick(render=False, say=quiet)
        self.assertEqual(self.queued("2027-01-13_tiktok_SM-001_A")["status"], "scheduled")
        self.at("2027-01-20T12:45:00")
        scheduler.tick(render=False, say=quiet)
        self.assertEqual(c.day_one(), "2027-01-13", "dopo la prima uscita resta fermo")

    def test_quando_ricomincia(self):
        for moment, late, day in (
            ("2027-01-01T15:45:00", False, 2),  # entro tre ore il primo post può ancora uscire in ritardo
            ("2027-01-01T15:46:00", True, 2),
            ("2027-01-12T05:10:00", True, 12),  # all'alba c'è tutto il tempo di montare
            ("2027-01-12T06:46:00", True, 13),
        ):
            self.at(moment)
            self.assertEqual((launch.overdue(), launch.next_day()), (late, date(2027, 1, day)), moment)

    def test_in_prova_non_tocca_niente_e_avvisa(self):
        with mock.patch.dict("os.environ", {"DRY_RUN": "true"}):
            self.assertEqual((launch.notice(), distributor.steps(post_queue.load())), ("", ["Le chiavi ci sono: per pubblicare davvero metti DRY_RUN=false in .env"]))
            self.assertIn("[ok] Il giorno 1 è il 1° gennaio 2027", credentials.doctor()[0])
            self.at("2027-01-07T10:00:00")
            before = files()
            scheduler.tick(render=False, say=quiet)
            self.assertEqual(files(), before)
            self.assertIn("python3 -m pipelines.launch 2027-01-08", launch.notice())
            self.assertEqual(distributor.steps(post_queue.load()), [launch.notice(), "Le chiavi ci sono: per pubblicare davvero metti DRY_RUN=false in .env"], "le scadenze del piano vecchio non servono")
            self.at("2027-01-14T10:00:00")
            self.assertEqual(architect.run(Context(say=quiet)).human, [], "gli script ci sono: è il piano che va spostato")
            self.at("2027-01-07T10:00:00")
            self.assertIn(f"[!!] {launch.notice()}", credentials.doctor()[0])
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                scheduler.main(["foglio"])
            self.assertTrue(out.getvalue().startswith("Il giorno 1 del piano era il 1° gennaio"))

    def test_avvisa_se_un_tema_passa_di_stagione(self):
        stale = " ".join(launch.move(LATER))
        self.assertIn("SM-023 (Prima pensione", stale)
        self.assertNotIn("QR-003", stale, "il 16 gennaio ci sono ancora i saldi")
        self.assertIn("QR-003 (Saldi", " ".join(launch.move(date(2027, 3, 3))))

    def test_comando(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            self.assertEqual((launch.main([]), launch.main(["domani"]), c.day_one()), (0, 0, "2026-12-30"))
        self.assertIn("Giorno 1: mercoledì 30 dicembre 2026\nObiettivo a 30 giorni: fino al 28 gennaio 2027\nCalendario: fino al 29 gennaio 2027, 28 video", out.getvalue())
        with contextlib.redirect_stderr(io.StringIO()) as err, self.assertRaises(SystemExit):
            launch.main(["12 gennaio"])
        self.assertIn("serve AAAA-MM-GG, oppure oggi o domani", err.getvalue())

    def test_date_scritte_bene(self):
        self.assertEqual([c.date_it(date(2027, 1, n), prep=p) for n, p in ((1, ""), (1, "dal"), (8, "il"), (8, "al"), (11, "dal"), (18, "il"))], ["1° gennaio", "dal 1° gennaio", "l'8 gennaio", "all'8 gennaio", "dall'11 gennaio", "il 18 gennaio"])
        self.assertEqual((c.day_arg("oggi"), c.day_arg("domani"), c.day_arg("2027-02-03")), ("2026-12-29", "2026-12-30", "2027-02-03"))
        self.assertEqual(launch.opening(FIRST) - c.parse_dt("2027-01-01T00:00:00"), timedelta(hours=12, minutes=45))
