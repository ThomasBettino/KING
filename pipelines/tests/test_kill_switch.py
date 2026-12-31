"""Kill switch: tre fallimenti di fila chiudono un format e spostano i suoi slot. I dubbi non contano come fallimenti."""
from __future__ import annotations

import contextlib
import io

from growth.analytics import compare_median
from pipelines import build_calendar
from pipelines import common as c
from pipelines import kill_switch, rules
from pipelines.autoposter import post_queue
from pipelines.tests.helpers import FedSandbox


class KillSwitch(FedSandbox):
    now = "2027-01-22T22:00:00"

    def setUp(self):
        super().setUp()
        self.limits = c.load_thresholds()

    def life(self, *statuses) -> dict:
        tests = [{"from": f"2027-01-{n:02d}", "status": s} for n, s in enumerate(statuses, 1)]
        return kill_switch.life(tests, self.limits, rules.load()["deprecate_after"])

    def test_regola_dei_tre_fallimenti(self):
        self.assertEqual(self.life("KILL", "KILL")["status"], "ACTIVE")
        self.assertEqual(self.life("KILL", "KILL", "KILL")["status"], "DEPRECATED")
        self.assertEqual(self.life("KILL", "KILL", "ITERATE", "KILL")["status"], "ACTIVE", "un test non fallito azzera la serie")
        self.assertEqual(self.life("KILL", "INSUFFICIENT", "KILL", "INSUFFICIENT", "KILL")["status"], "DEPRECATED", "i dati insufficienti non azzerano e non contano")
        self.assertEqual(self.life("KILL", "INSUFFICIENT", "INSUFFICIENT", "KILL")["fail_streak"], 2)
        self.assertEqual(self.life("KILL", "KILL", "KILL", "WIN")["status"], "DEPRECATED", "chiuso resta chiuso")

    def test_scale_e_format_fermi(self):
        self.assertEqual(self.life("WIN", "ITERATE", "WIN")["status"], "SCALE")
        self.assertEqual(self.life("WIN", "WIN", "ITERATE", "ITERATE", "ITERATE")["status"], "SCALE", "con più slot la mediana diventa la sua: tornare a 1 non è un passo indietro")
        self.assertEqual(self.life("WIN", "WIN", "KILL")["status"], "ACTIVE", "una prova persa toglie lo slot in più")
        self.assertEqual(self.life("WIN", "WIN", "KILL", "WIN")["status"], "SCALE")
        self.assertEqual(self.life(*["ITERATE"] * 7)["status"], "ACTIVE", "nella media non è un fallimento")

    def test_un_format_debole_viene_chiuso_e_i_suoi_slot_passano_al_migliore(self):
        self.feed("2027-01-19", SM=0.45)
        before = c.read_json(c.P.calendar / "2027-01.json")
        text = self.run_switch()
        registry = c.read_json(c.P.registry)
        self.assertEqual(registry["formats"]["SM"]["status"], "DEPRECATED", text)
        self.assertEqual({registry["formats"][f]["status"] for f in ("QR", "CR")} - {"ACTIVE", "SCALE"}, set())
        after = c.read_json(c.P.calendar / "2027-01.json")
        self.assertEqual(before["days"][:22], after["days"][:22], "i giorni passati e oggi non si toccano")
        left = [s for d in after["days"][22:] for s in d["slots"] if s.get("format") == "SM"]
        self.assertEqual(left, [])
        moved = [s for d in after["days"][22:] for s in d["slots"] if s.get("reallocated_from")]
        self.assertGreater(len(moved), 3)
        self.assertEqual({s["reallocated_from"]["format"] for s in moved}, {"SM"})
        self.assertEqual(build_calendar.check(after, c.load_scripts(), c.load_backlog()), [])
        self.assertTrue(any("DEPRECATED" in e["event"] for e in registry["log"]))
        self.assertGreaterEqual(len(list(c.P.reports.glob("postmortem_*.md"))), 3)
        self.assertEqual(self.run_switch().count("esce, entra"), 0, "la seconda passata non sposta altro")

    def test_confronto_a_parita_di_apertura_e_di_modifica(self):
        """Un'apertura nuova che va forte non deve far sembrare riuscita la modifica in prova, e un video che non la applica non conta."""
        self.write_scripts()
        old, new = ("NUMERO_SHOCK", "ACCUSA_DIRETTA", "SFIDA_CHIUSA"), ("SMENTITA", "NUMERO_SHOCK", "SFIDA_CHIUSA")
        for sid, patterns in (("SM-001", old), ("SM-023", new)):
            script = {**self.scripts[sid], "hooks": {k: {**self.scripts[sid]["hooks"][k], "pattern": p} for k, p in zip(c.HOOKS, patterns)}}
            c.write_json(c.P.scripts / f"{sid}.json", script)
        skipped = {"SMENTITA": 0.2, "NUMERO_SHOCK": 0.5, "SFIDA_CHIUSA": 0.5, "ACCUSA_DIRETTA": 0.5}
        rows = [
            {"post_id": c.post_id(day, platform, sid, k), "content_id": sid, "hook": k, "platform": platform, "published_at": day, "eligibility_flags": [], "skip_rate_3s": skipped[p]}
            for sid, patterns, day in (("SM-001", old, "2027-01-02"), ("SM-023", new, "2027-01-08")) for k, p in zip(c.HOOKS, patterns) for platform in c.PLATFORMS
        ]  # fmt: skip
        tests = {t["id"]: t for t in c.read_json(c.P.registry)["tests"]}
        said = kill_switch.hypothesis_result(tests["T-SM-2"], tests, rows, None)
        self.assertEqual(said, "smentita: 1,00 volte il riferimento, serviva al massimo 0,85, a parità di apertura e di modifica (6 post fuori dal confronto)")
        still = c.load_scripts()["SM-023"]
        del still["hooks"]["B"]["remain"]  # con questa apertura i puntini partono fermi: la prova T-SM-2 non è applicata
        c.write_json(c.P.scripts / "SM-023.json", still)
        self.assertIn("(12 post fuori dal confronto)", kill_switch.hypothesis_result(tests["T-SM-2"], tests, rows, None))

    def test_un_anteprima_resta_nella_sua_prova(self):
        """Conta il giorno del piano, non quello in cui è uscito: il primo video può andare online la sera prima."""
        test = next(t for t in c.read_json(c.P.registry)["tests"] if t["format"] == "CR")
        row = {"content_id": "CR-001", "post_id": c.post_id(test["from"], "tiktok", "CR-001", "A"), "published_at": "2026-12-31T22:38:00+01:00", "eligibility_flags": []}
        self.assertLess(row["published_at"][:10], test["from"])
        self.assertTrue(kill_switch.belongs(row, test))
        self.assertFalse(kill_switch.belongs({**row, "post_id": c.post_id(test["readout"], "tiktok", "CR-001", "A")}, test))

    def test_basta_tiktok_se_le_altre_non_danno_numeri(self):
        """Un profilo personale di Instagram non dà numeri e YouTube può essere in pausa: si giudica con quello che c'è."""
        self.feed("2027-01-19", SM=0.45)
        store = c.read_json(c.P.metrics_real)
        store["posts"] = [r for r in store["posts"] if r["platform"] == "tiktok"]
        c.write_json(c.P.metrics_real, store)
        self.run_switch()
        registry = c.read_json(c.P.registry)
        decided = [t for t in registry["tests"] if t["status"] in kill_switch.DECIDED]
        self.assertGreater(len(decided), 5)
        self.assertEqual({p for t in decided for p in t["result"]["platforms"]}, {"tiktok"})
        self.assertIn("KILL", {t["status"] for t in decided if t["format"] == "SM"})
        self.assertNotIn("KILL", {t["status"] for t in decided if t["format"] != "SM"})
        rows = compare_median.prepare("REAL")[0]
        alone = kill_switch.verdict({**decided[0], "from": "2027-01-18", "to": "2027-01-18"}, rows, self.limits)
        self.assertEqual((alone["status"], alone["reason"].endswith("su almeno una piattaforma")), ("INSUFFICIENT", True), "un giorno solo non basta")
        self.assertEqual((kill_switch.giving(rows, self.limits), kill_switch.giving([], self.limits)), (1, 1))

    def test_prova_non_scrive(self):
        self.feed("2027-01-19", SM=0.45)
        files = c.P.registry, c.P.calendar / "2027-01.json", c.P.backlog
        before = [f.read_bytes() for f in files]
        self.assertIn("DEPRECATED", self.run_switch(write=False))
        self.assertEqual(before, [f.read_bytes() for f in files])

    def test_slot_gia_consegnati_restano(self):
        self.feed("2027-01-19", SM=0.45)
        calendar = c.read_json(c.P.calendar / "2027-01.json")
        day, slot = next((d, s) for d in calendar["days"][22:] for s in d["slots"] if s.get("format") == "SM")
        ident = c.post_id(day["date"], "youtube", slot["content_id"], "A")
        queue = post_queue.load()
        queue["items"][ident] = {**post_queue.new_item(ident, "youtube", slot["content_id"], "A", f"{day['date']}T17:30:00+01:00"), "status": "scheduled"}
        post_queue.save(queue)
        self.run_switch()
        after = next(d for d in c.read_json(c.P.calendar / "2027-01.json")["days"] if d["date"] == day["date"])
        self.assertIn(slot["content_id"], [s.get("content_id") for s in after["slots"]])

    def test_pochi_dati_nessun_verdetto(self):
        self.feed("2027-01-19", SM=0.45)
        store = c.read_json(c.P.metrics_real)
        for row in store["posts"]:
            row["views"] = row["reach"] = 60
        c.write_json(c.P.metrics_real, store)
        self.run_switch()
        registry = c.read_json(c.P.registry)
        self.assertEqual({t["status"] for t in registry["tests"]} & set(kill_switch.DECIDED), set())
        self.assertEqual({f["status"] for f in registry["formats"].values()}, {"ACTIVE"})

    def test_account_tutto_debole(self):
        """Se va male tutto, la mediana non lo vede: ci pensa il limite assoluto."""
        self.feed("2027-01-19", QR=0.35, SM=0.35, CR=0.35)
        self.run_switch()
        registry = c.read_json(c.P.registry)
        decided = [t for t in registry["tests"] if t["status"] in kill_switch.DECIDED]
        self.assertTrue(decided)
        self.assertEqual({t["status"] for t in decided}, {"KILL"})
        self.assertIn("limite assoluto", decided[0]["result"]["reason"])

    def test_senza_dati_o_con_dati_finti_non_cambia_niente(self):
        files = c.P.registry, c.P.calendar / "2027-01.json", c.P.backlog
        before = [f.read_bytes() for f in files]
        self.assertIn("Nessun dato vero", self.run_switch())
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(kill_switch.main(["--mock"]), 0)
        self.assertEqual(before, [f.read_bytes() for f in files])

    def test_quanto_spesso_sbaglia(self):
        rows = {r["quality"]: r for r in kill_switch.simulate(self.limits, 3, runs=600)}
        self.assertLess(rows[1.0]["killed"], 0.03, "un format nella media quasi mai chiuso per errore")
        self.assertGreater(rows[0.6]["killed"], 0.75)
        self.assertEqual(rows[0.6]["scaled"], 0)
        self.assertGreater(rows[1.5]["scaled"], 0.7)
