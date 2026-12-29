"""Diagnosi: le regole dell'utente, la causa giusta per ogni difetto, dati finti e veri mai mescolati."""
from __future__ import annotations

import contextlib
import hashlib
import io
import json

from growth.analytics import import_metrics
from pipelines import common as c
from pipelines import diagnose, mock_metrics, rules
from pipelines.tests.helpers import Sandbox

BASE = {"skip_rate_3s": 0.40, "completion_rate": 0.40, "shares_per_reach": 0.006, "likes_per_reach": 0.04, "comments_per_reach": 0.002, "non_follower_reach_share": 0.9, "audience": 2000, "retention": 0.5, "payoff_loss_per_s": 0.02}


class Rules(Sandbox):
    def fired(self, **change) -> set:
        """Regole di base che scattano cambiando una metrica rispetto alla mediana."""
        return {r["id"] for r in rules.load(base_only=True)["rules"] if rules.evaluate(r["condition"], {**BASE, **change}, BASE)}

    def test_il_file_dell_utente_non_cambia(self):
        raw = c.P.rules.read_bytes()
        self.assertEqual(hashlib.sha256(json.dumps(json.loads(raw), sort_keys=True).encode()).hexdigest()[:16], "3e9f6f4f7e77e191")
        data = json.loads(raw)
        self.assertEqual([r["id"] for r in data["diagnostic_rules"]], ["HOOK_KILL", "LOW_FORWARDABILITY", "WEAK_DEPTH", "COLD_START_STALL"])
        self.assertEqual((data["kill_switch"]["consecutive_failures_to_deprecate"], data["kill_switch"]["target_metric"]), (3, "weighted_retention_and_shares_per_reach"))

    def test_soglie_esatte(self):
        self.assertEqual(self.fired(), set())
        self.assertEqual(self.fired(skip_rate_3s=0.40 * 1.25), set(), "la soglia esatta non basta")
        self.assertEqual(self.fired(skip_rate_3s=0.501), {"HOOK_KILL"})
        self.assertEqual(self.fired(completion_rate=0.319), {"WEAK_DEPTH"})
        self.assertEqual(self.fired(completion_rate=0.321), set())
        self.assertEqual(self.fired(shares_per_reach=0.0041), {"LOW_FORWARDABILITY"})
        self.assertEqual(self.fired(shares_per_reach=0.0041, likes_per_reach=0.039), set(), "piace meno della mediana: non è un problema di inoltro")
        self.assertEqual(self.fired(non_follower_reach_share=0.49), {"COLD_START_STALL"})

    def test_dati_mancanti_non_sono_un_no(self):
        rule = rules.load(base_only=True)["rules"][0]
        self.assertIsNone(rules.evaluate(rule["condition"], {**BASE, "skip_rate_3s": None}, BASE))
        self.assertIsNone(rules.evaluate(rule["condition"], BASE, {**BASE, "skip_rate_3s": None}))

    def test_niente_codice_nelle_condizioni(self):
        for text in ("__import__('os').system('id') > 1", "retention.__class__ > 1", "[x for x in (1,)] > 0", "skip_rate_3s > 1 if 1 else 0", "reteniton < 0.5", "skip_rate_3s >"):
            with self.assertRaises(rules.RuleError, msg=text):
                rules.evaluate(text, BASE, BASE)

    def test_ogni_azione_ha_un_esperimento(self):
        setup = rules.load()
        for rule in setup["rules"]:
            play = setup["playbook"][rule["action"]]
            self.assertTrue(play["do"] and play["metric"] and play["direction"] in ("su", "giù"), rule["id"])
            self.assertIn(rule["stage"], setup["stages"])


class Diagnosis(Sandbox):
    def test_ritrova_i_difetti_piantati(self):
        """168 post finti con 10 semi diversi: quasi tutti i difetti, pochi falsi allarmi."""
        calendar, scripts = c.read_json(c.P.calendar / "2027-01.json"), c.load_scripts()
        found = missed = swapped = false = clean = 0
        for seed in range(1, 11):
            rows, truth = mock_metrics.generate(calendar, scripts, "2027-01-07", seed)
            c.write_text(c.P.metrics_mock, mock_metrics.to_csv(rows))
            for p in diagnose.diagnose("MOCK_ONLY")["posts"]:
                cause = truth[p["row"]["post_id"]]["cause"]
                if cause:
                    found, missed, swapped = found + (p["stage"] == cause), missed + (p["stage"] is None), swapped + (p["stage"] not in (None, cause))
                else:
                    clean, false = clean + 1, false + (p["stage"] is not None)
        self.assertGreaterEqual(found / (found + missed + swapped), 0.93, (found, missed, swapped))
        self.assertLessEqual(false / clean, 0.05)

    def test_secondo_del_crollo(self):
        truth = c.read_json(c.P.metrics_mock.parent / "planted_MOCK_ONLY.json")["posts"]
        checked = 0
        for p in diagnose.diagnose("MOCK_ONLY")["posts"]:
            planted = truth[p["row"]["post_id"]]
            if planted["second"] and p["drop"]:
                checked += 1
                self.assertAlmostEqual(p["drop"]["second"], planted["second"], delta=2.1, msg=p["row"]["post_id"])
        self.assertGreaterEqual(checked, 4)

    def test_ipotesi_falsificabili(self):
        result = diagnose.diagnose("MOCK_ONLY")
        chosen = diagnose.proposals(result)
        self.assertEqual(len(chosen), 5)
        for p in chosen:
            text = diagnose.hypothesis(p, result)
            self.assertRegex(text, r"Vera se in 3 post su .+ (sale|scende) da .+ entro il \d\d/\d\d, falsa altrimenti")

    def test_pochi_eventi_non_fanno_un_segnale(self):
        self.assertGreater(diagnose.by_chance(3, 5), diagnose.CHANCE)
        self.assertLess(diagnose.by_chance(3, 20), 0.001)
        self.assertAlmostEqual(diagnose.by_chance(400, 400), 0.51, delta=0.02)

    def test_troppo_presto(self):
        rows = [{"dataset": "REAL", "post_id": f"p{n}", "platform": "youtube", "content_id": "QR-001", "hook": "A", "published_at": f"2027-01-0{n}T12:00:00", "captured_at": f"2027-01-0{n}T{hour}:00:00", "duration_s": 24, "views": views, "avg_watch_s": 12, "shares": 3} for n, hour, views in ((1, 22, 900), (2, 22, 40))]
        import_metrics.add_real([import_metrics.normalise(r) for r in rows])
        result = diagnose.diagnose("REAL")
        self.assertEqual(result["posts"], [])
        self.assertIn("ore, servono 48", result["waiting"][0]["reason"])

    def test_contenuto_non_idoneo_viene_prima_di_tutto(self):
        result = diagnose.diagnose("MOCK_ONLY")
        flagged = next(p for p in result["posts"] if p["row"]["eligibility_flags"])
        self.assertEqual((flagged["stage"], flagged["action"]), ("idoneita", "audit_account_status_and_originality"))

    def test_aperture_a_confronto_per_tipo(self):
        """A, B e C cambiano tipo da uno script all'altro: si confronta il tipo di apertura, non la lettera."""
        scripts = {"QR-001": {"hooks": {"A": {"pattern": "SMENTITA"}, "B": {"pattern": "NUMERO_SHOCK"}}}, "QR-002": {"hooks": {"A": {"pattern": "NUMERO_SHOCK"}, "B": {"pattern": "SMENTITA"}}}}
        medians = {"tiktok": {"skip_rate_3s": 0.4}}

        def posts(sid, hook, skip, n):
            return [{"stage": "", "row": {"content_id": sid, "hook": hook, "platform": "tiktok", "skip_rate_3s": skip}}] * n

        mixed = posts("QR-001", "A", 0.3, 4) + posts("QR-002", "B", 0.3, 4) + posts("QR-001", "B", 0.4, 4) + posts("QR-002", "A", 0.4, 4)
        found = diagnose._openings(mixed, medians, scripts)
        self.assertEqual([(x["pattern"], round(x["ratio"], 2), x["posts"]) for x in found], [("SMENTITA", 0.75, 8), ("NUMERO_SHOCK", 1.0, 8)])
        self.assertEqual(diagnose.leader(found), "SMENTITA")
        self.assertEqual(diagnose.leader(diagnose._openings(mixed[:-1], medians, scripts)), "", "con sette post non si sceglie")

    def run_quietly(self, *args):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = diagnose.main(list(args))
        return code, out.getvalue()

    def test_comandi(self):
        code, text = self.run_quietly()
        self.assertEqual(code, 1)
        self.assertIn("Nessun dato vero", text)
        registry = c.P.registry.read_bytes()
        code, text = self.run_quietly("--mock")
        self.assertEqual(code, 0)
        self.assertIn("MOCK_ONLY", text)
        self.assertEqual(registry, c.P.registry.read_bytes(), "i dati finti non toccano il registro")
        code, text = self.run_quietly("--mock", "--solo-base")
        self.assertNotIn("NO_CONFLICT", text)

    def test_dati_veri_scrivono_report_e_prossimi_test(self):
        rows = [{**r, "dataset": "REAL"} for r in mock_metrics.generate(c.read_json(c.P.calendar / "2027-01.json"), c.load_scripts(), "2027-01-07")[0]]
        import_metrics.add_real([import_metrics.normalise(r) for r in rows])
        code, text = self.run_quietly()
        self.assertEqual(code, 0)
        self.assertNotIn("MOCK_ONLY", text)
        proposed = c.read_json(c.P.registry)["proposed"]
        self.assertEqual({p["status"] for p in proposed}, {"PROPOSED"})
        self.run_quietly()
        self.assertEqual(len(c.read_json(c.P.registry)["proposed"]), len(proposed), "la seconda diagnosi non ripete le stesse proposte")
        self.assertTrue(list(c.P.reports.glob("diagnosi_*.md")))
