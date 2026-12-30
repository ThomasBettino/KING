"""Quello che viene dopo un verdetto: la prova successiva, la riserva, chi prende gli slot, il ritmo."""
from __future__ import annotations

import contextlib
import io
from datetime import date
from unittest import mock

from agents import architect, critic
from agents.base import Context
from growth.analytics import compare_median
from pipelines import build_calendar, kill_switch, launch, next_tests, rules
from pipelines import common as c
from pipelines.tests.helpers import FedSandbox, Sandbox
from pipelines.topics import Topics, live_formats

TODAY = date(2027, 1, 22)


def errors() -> list:
    return [f"{path.stem}: {x}" for path in c.calendar_files() for x in build_calendar.check(c.read_json(path), c.load_scripts(), c.load_backlog())]


def contents(first: str, last: str = "9999") -> list:
    return [s for d in c.calendar_days() if first <= d["date"] <= last for s in d["slots"] if s.get("content_id")]


class NextTests(FedSandbox):
    now = "2027-01-22T22:00:00"

    def registry(self, **verdicts) -> dict:
        """Il registro vero con i verdetti scelti qui: registry(QR="KKK") sono tre KILL di fila."""
        book, names = build_calendar.load_registry(), {"K": "KILL", "I": "ITERATE", "W": "WIN"}
        for fmt, letters in verdicts.items():
            for test, letter in zip([t for t in book["tests"] if t["format"] == fmt], letters):
                test.update(status=names[letter], result={"at": "2027-01-22", "index": {"K": 0.6, "I": 1.0, "W": 1.3}[letter], "reason": "", "hypothesis": "", "platforms": {}})
        self.changes = kill_switch.update_life(book, c.load_thresholds(), 3)
        return book

    def found(self, *posts) -> dict:
        """Una diagnosi con questi post: (format, mossa, indice, giorno)."""
        rows = [{"action": action, "row": {"content_id": f"{fmt}-001", "index": index, "published_at": f"{day}T12:00:00+01:00"}} for fmt, action, index, day in posts]
        return {"setup": rules.load(), "posts": rows}

    # --- la prova successiva

    def test_la_prova_nasce_da_sola_dieci_giorni_prima(self):
        self.at("2027-01-20T22:00:00")
        self.feed("2027-01-17")
        self.run_switch()
        self.assertEqual(len(build_calendar.load_registry()["tests"]), 15, "fino al 31 ce n'è già")
        self.at("2027-01-22T22:00:00")
        done = "\n".join(critic.run(Context("2027-01-22", False, lambda *a: None)).done)  # passa dal Critico: è lui che lo lancia ogni notte
        self.assertIn("Prova nuova: T-QR-6, dal 1° febbraio al 6 febbraio", done)
        self.assertNotIn("T-QR-6: PLANNED", done)
        tests = {t["id"]: t for t in build_calendar.load_registry()["tests"]}
        for fmt in c.FORMATS:
            new = tests[f"T-{fmt}-6"]
            self.assertEqual((new["from"], new["to"], new["readout"], new["status"], new["niche"]), ("2027-02-01", "2027-02-06", "2027-02-09", "PLANNED", tests[f"T-{fmt}-1"]["niche"]))
            self.assertNotIn(new["action"], [t["action"] for t in tests.values() if t["format"] == fmt and t is not new and t.get("action")][-2:], "non si ripete una delle ultime due mosse")
            self.assertTrue(new["check"]["versus"] in tests or new["check"]["versus"] == "account")
            self.assertNotIn("{", new["change"])
        self.run_switch()
        self.assertEqual(len(build_calendar.load_registry()["tests"]), 18, "la seconda passata non ne aggiunge altre")
        architect.lengthen()
        self.assertEqual({s["test_id"] for s in contents("2027-02-01", "2027-02-06")}, {f"T-{fmt}-6" for fmt in c.FORMATS})

    def test_la_mossa_viene_dal_difetto_piu_costoso(self):
        registry = {"tests": [{"format": "QR", "action": "add_conflict_trigger"}, {"format": "QR"}, {"format": "SM", "action": "rewrite_payoff"}]}
        many = [("QR", "test_hook_variants_ab", 0.9, "2027-01-15")] * 3
        self.assertEqual(next_tests.costliest(registry, "QR", self.found(*many, ("QR", "rewrite_payoff", 0.4, "2027-01-15")), TODAY), "rewrite_payoff", "un crollo pesa più di tre mezzi difetti")
        self.assertEqual(next_tests.costliest(registry, "QR", self.found(*many, ("QR", "rewrite_payoff", 0.4, "2027-01-02")), TODAY), "test_hook_variants_ab", "contano le ultime due settimane")
        self.assertEqual(next_tests.costliest(registry, "QR", self.found(*many, *[("QR", "add_conflict_trigger", 0.2, "2027-01-15")] * 5), TODAY), "test_hook_variants_ab", "quella appena provata aspetta")
        self.assertNotIn(next_tests.costliest(registry, "QR", self.found(("SM", "rewrite_payoff", 0.1, "2027-01-15"), ("QR", "audit_account_status_and_originality", 0.1, "2027-01-15")), TODAY), ("add_conflict_trigger", "audit_account_status_and_originality"), "senza difetti suoi, la mossa meno provata")

    def test_ogni_mossa_si_puo_scrivere_e_smentire(self):
        book = rules.load()["playbook"]
        weeks = {name: play for name, play in book.items() if "week" in play}
        self.assertGreaterEqual(len(weeks), 5, "con le ultime due escluse ne restano abbastanza")
        for name, play in weeks.items():
            for fmt in c.FORMATS:
                move = next_tests.move(play["week"], fmt)
                self.assertTrue(move["hypothesis"] and move["variable"] and "{" not in move["change"], (name, fmt))
                self.assertFalse([v for v in move.get("rule", {}).values() if isinstance(v, dict)], (name, fmt))
        self.assertIn("5,5 secondi", next_tests.move(book["rewrite_payoff"]["week"], "CR")["change"])

    # --- la vita di un format

    def test_cinque_senza_vincere_chiudono_solo_se_un_altro_ha_vinto(self):
        registry = self.registry(QR="IIIII", SM="IIIII", CR="IIIII")
        self.assertEqual((live_formats(registry), self.changes), (["QR", "SM", "CR"], []), "tre format uguali stanno tutti nella media")
        registry = self.registry(QR="IIIII", SM="WIIII", CR="IIII")
        self.assertEqual(live_formats(registry), ["SM", "CR"])
        self.assertIn("5 test senza un WIN, mentre Su 1.000 ha già vinto", self.changes[0])
        self.assertEqual(live_formats(self.registry(QR="KKK", SM="WIWII")), ["SM", "CR"])

    def test_si_confronta_il_numero_che_si_legge(self):
        tests = {t["id"]: t for t in build_calendar.load_registry()["tests"]}
        test = {**tests["T-QR-1"], "check": {"metric": "index", "versus": "account", "direction": "su", "ratio": 1.1}}
        self.assertEqual(kill_switch.hypothesis_result(test, tests, [], 1.0966), "confermata: 1,10 volte il riferimento, serviva almeno 1,10")
        self.assertIn("smentita: 1,09", kill_switch.hypothesis_result(test, tests, [], 1.0949))

    # --- la riserva

    def test_se_nessuno_vince_e_le_views_mancano_l_ultimo_cambia_argomento(self):
        backlog, before = c.load_backlog(), self.registry(QR="III", SM="IIK", CR="III")
        self.assertEqual(next_tests.open_reserve(before, backlog, False, TODAY), [], "se le views ci sono si va avanti così")
        self.assertEqual(next_tests.open_reserve(self.registry(QR="II", SM="IIK", CR="III"), backlog, True, TODAY), [], "due verdetti sono pochi")
        self.assertEqual(next_tests.open_reserve(self.registry(QR="IIW", SM="IIK", CR="III"), backlog, True, TODAY), [], "uno ha vinto")
        said = next_tests.open_reserve(before, backlog, True, TODAY)
        self.assertEqual(said, ["Entra la riserva «IA e lavoro» con «Su 1.000»: nessun format ha vinto in tre verdetti e le views sono sotto il passo"])
        self.assertEqual((before["formats"]["SM"]["niche"], before["formats"]["SM"]["tests_done"], before["formats"]["QR"]["niche"]), ("ai_tool", 0, "soldi_lavoro"))
        self.assertEqual((before["niches"]["statistica_sociale"]["status"], before["niches"]["ai_tool"]["status"], before["reserve_niches"]), ("DEPRECATED", "ACTIVE", ["quiz_illusioni"]))
        self.assertNotIn("T-SM-5", [t["id"] for t in before["tests"]], "le prove non cominciate della vecchia nicchia non servono più")
        next_tests.plan_tests(before, self.found(), TODAY)
        base = next(t for t in before["tests"] if t["niche"] == "ai_tool")
        self.assertEqual((base["from"], base["check"]["versus"], base["variable"]), ("2027-01-25", "account", "argomento"))

    def test_un_format_da_solo_riceve_uno_sfidante(self):
        """L'indice è relativo alla mediana dell'account: con un format solo vale sempre 1, e non può più né vincere né perdere."""
        registry = self.registry(QR="WWI", SM="KKK", CR="KKK")
        self.assertEqual(next_tests.alive(registry), ["QR"])
        said = next_tests.open_reserve(registry, c.load_backlog(), False, TODAY)
        self.assertEqual(said, ["Entra la riserva «IA e lavoro» con «Su 1.000»: restava solo «Quanto resta», e senza un confronto l'indice vale sempre 1"])
        self.assertEqual((set(next_tests.alive(registry)), registry["formats"]["QR"]["niche"]), ({"QR", "SM"}, "soldi_lavoro"), "chi sta vincendo non cambia")
        self.assertEqual(next_tests.open_reserve(registry, c.load_backlog(), False, TODAY), [], "in due il confronto c'è")

    def test_tutti_chiusi_riparte_la_riserva(self):
        self.feed("2027-01-19", QR=0.35, SM=0.35, CR=0.35)
        said = self.run_switch()
        registry = build_calendar.load_registry()
        reopened = live_formats(registry)
        self.assertIn("Entra la riserva «IA e lavoro»", said)
        self.assertEqual((len(reopened), {registry["formats"][f]["niche"] for f in reopened}), (2, {"ai_tool"}))
        later = contents("2027-01-25")
        self.assertEqual({s["niche"] for s in later}, {"ai_tool"})
        self.assertEqual({s["test_id"] for s in later}, {t["id"] for t in registry["tests"] if t["niche"] == "ai_tool"})
        self.assertEqual(errors(), [])
        self.assertEqual({r["topic"]["niche"] for r in architect.assignments() if r["day"] > "2027-01-22"}, {"ai_tool"}, "il brief chiede subito gli argomenti nuovi")
        self.run_switch()
        self.assertEqual(live_formats(build_calendar.load_registry()), reopened, "chi è ripartito non si richiude con i verdetti di prima")

    # --- chi prende gli slot

    def test_nei_giorni_vicini_entra_solo_uno_script_pronto(self):
        self.at("2027-01-07T22:00:00")
        registry = self.registry(SM="KKK")
        calendars = {p: c.read_json(p) for p in c.calendar_files()}
        notes, topics = kill_switch.reallocate(registry, calendars, [], c.load_thresholds())
        topics.save()
        build_calendar.save([d for cal in calendars.values() for d in cal["days"]], build_calendar.load_plan())
        self.assertEqual({s["status"] for s in contents("2027-01-08", "2027-01-09")}, {"SCRIPTED"})
        self.assertEqual({s["format"] for s in contents("2027-01-08")}, {"QR", "CR"})
        self.assertEqual(errors(), [], "niente due volte, niente buchi")
        self.assertTrue(any("2027-01-08" in x for x in notes))

    def test_senza_uno_script_pronto_esce_il_video_che_c_era(self):
        self.at("2027-01-13T22:00:00")  # il 14 è l'ultimo giorno scritto: dopo non c'è niente da prendere in prestito
        before = contents("2027-01-14", "2027-01-14")
        lost = before[0]["format"]
        registry = self.registry(**{lost: "KKK"})
        calendars = {p: c.read_json(p) for p in c.calendar_files()}
        kill_switch.reallocate(registry, calendars, [], c.load_thresholds())
        after = {d["date"]: [s.get("content_id") for s in d["slots"]] for cal in calendars.values() for d in cal["days"]}
        self.assertEqual(after["2027-01-14"], [s["content_id"] for s in before])
        self.assertFalse([i for day, ids in after.items() if day > "2027-01-15" for i in ids if i and i.startswith(lost)])

    def test_un_argomento_una_volta_sola(self):
        """Chi ha già lo script resta anche nel catalogo: contato due volte, lo stesso video usciva in due giorni."""
        topics = Topics([], [], build_calendar.load_registry())
        for fmt, free in topics.free.items():
            self.assertEqual(len(free), len(set(free)), fmt)
            self.assertFalse([i for i in free if topics.info(i)["niche"] == "ai_tool"], "la riserva aspetta il suo turno")


class FromComments(FedSandbox):
    """Un argomento chiesto nei commenti porta la nicchia del video commentato: resta valido anche dopo che lo script è scritto."""

    now = "2027-01-22T22:00:00"

    def test_uno_script_nato_da_un_commento_resta_in_calendario(self):
        self.feed("2027-01-19")
        book, path = c.read_json(c.P.backlog), c.P.calendar / "2027-01.json"
        calendar = c.read_json(path)
        slot = next(s for d in calendar["days"] if d["date"] == "2027-01-28" for s in d["slots"] if s.get("content_id"))
        topic = next(t for t in book["topics"] if t["id"] == slot["content_id"])
        topic.update(from_comment=True, idea_id="tema-prova", niche=next(n for n in ("soldi_lavoro", "dilemmi_soldi") if n != topic["niche"]))
        c.write_json(c.P.backlog, book)
        c.write_json(c.P.scripts / f"{topic['id']}.json", {**self.scripts[topic["id"]], "niche": topic["niche"]})  # scritto a mano: nello script il commento non c'è
        self.run_switch()
        self.assertIn(topic["id"], {s["content_id"] for s in contents("2027-01-28", "2027-01-28")})

    def test_e_conta_nella_prova_del_suo_format(self):
        self.feed("2027-01-19")
        book = c.read_json(c.P.backlog)
        next(t for t in book["topics"] if t["id"] == "CR-008").update(from_comment=True, niche="soldi_lavoro")
        c.write_json(c.P.backlog, book)
        c.write_json(c.P.scripts / "CR-008.json", {**self.scripts["CR-008"], "niche": "soldi_lavoro"})
        rows = [r for r in compare_median.prepare("REAL")[0] if r["content_id"] == "CR-008"]
        self.assertTrue(rows and all(r["guest"] for r in rows))
        self.assertTrue(all(kill_switch.belongs(r, {"format": "CR", "niche": "dilemmi_soldi", "from": "2027-01-14", "to": "2027-01-19"}) for r in rows))


class Pace(Sandbox):
    now = "2027-01-03T10:00:00"

    def command(self, *args) -> str:
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            self.assertEqual(build_calendar.main(list(args)), 0, out.getvalue())
        return out.getvalue()

    def test_un_video_al_giorno_e_ritorno(self):
        written = [s["content_id"] for s in contents("2027-01-05") if s["status"] == "SCRIPTED"]
        past = contents("2027-01-01", "2027-01-04")
        self.assertIn("1 video al giorno dal 5 gennaio. Una prova adesso dura 12 giorni.", self.command("--ritmo", "1"))
        per_day = {d["date"]: len([s for s in d["slots"] if s.get("content_id")]) for d in c.calendar_days()}
        self.assertEqual({n for day, n in per_day.items() if day >= "2027-01-05"}, {1})
        self.assertEqual((contents("2027-01-01", "2027-01-04"), errors()), (past, []))
        self.assertEqual(sorted(s["content_id"] for s in contents("2027-01-05") if s["status"] == "SCRIPTED"), sorted(written), "nessuno script già pronto va perso")
        waiting = [t for t in build_calendar.load_registry()["tests"] if t["from"] > "2027-01-07"]
        self.assertEqual({(c.parse_day(t["to"]) - c.parse_day(t["from"])).days + 1 for t in waiting}, {12})
        self.assertEqual(len(architect.assignments()), min(7, len([s for s in contents("2027-01-03") if s["status"] == "TO_WRITE"])))

        self.assertIn("2 video al giorno dal 5 gennaio. Una prova adesso dura 6 giorni.", self.command("--ritmo", "2"))
        self.assertEqual(errors(), [])
        self.assertEqual(sorted(s["content_id"] for s in contents("2027-01-05") if s["status"] == "SCRIPTED"), sorted(written))
        self.assertEqual(self.command("--ritmo", "2").count("Una prova adesso"), 0, "già a due: non cambia niente")

    def test_il_ritmo_resta_se_il_piano_si_sposta(self):
        self.at("2026-12-29T10:00:00")
        self.assertIn("dal 1° gennaio", self.command("--ritmo", "1"))
        with mock.patch.object(launch.mock_metrics, "write"), mock.patch.object(launch.pages, "write"):
            launch.move(date(2027, 1, 12))
        self.assertEqual((build_calendar.pace(), c.day_one(), errors()), (1, "2027-01-12", []))
