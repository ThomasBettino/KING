"""Pagine leggibili: seguono i dati, e la scelta delle nicchie viene dai voti e dalle regole."""
from __future__ import annotations

import copy
import re

from growth.market_intel import score_niches
from pipelines import common as c
from pipelines import pages
from pipelines.tests.helpers import Sandbox


def guides() -> list:
    """Le pagine scritte da noi: non quelle dei pacchetti in .venv."""
    return sorted(p for top in ("README.md", "agents", "apps", "growth", "pipelines", "tools") for p in ([c.REPO_ROOT / top] if top.endswith(".md") else (c.REPO_ROOT / top).rglob("*.md")) if "media_ready" not in p.parts)


class Generated(Sandbox):
    def test_nessuna_pagina_resta_indietro(self):
        old = [c.rel(path) for path, text in pages.pages().items() if not path.exists() or path.read_text(encoding="utf-8") != text]
        self.assertEqual(old, [], "da rifare con: python3 -m pipelines.pages")
        self.assertEqual(pages.write(), [])

    def test_script_cambiato_pagina_riscritta(self):
        path = c.P.scripts / "QR-001.json"
        script = c.read_json(path)
        script["cta"]["voice"] = "Quale prezzo ti fa arrabbiare di più?"
        c.write_json(path, script)
        self.assertEqual([p.name for p in pages.write()], ["LOTTO-01.md"])
        self.assertIn("Quale prezzo ti fa arrabbiare di più?", (c.P.scripts / "LOTTO-01.md").read_text(encoding="utf-8"))

    def test_ogni_settimana_ha_il_suo_lotto(self):
        script, before = c.read_json(c.P.scripts / "QR-001.json"), pages.lots()
        day, slot = next((d, s) for d in c.read_json(c.P.calendar / "2027-01.json")["days"] for s in d["slots"] if s["status"] == "TO_WRITE" and s["format"] == "QR")
        new, week = slot["content_id"], (c.parse_day(day["date"]).day - 1) // 7 + 1
        for sid in (new, "QR-099"):
            c.write_json(c.P.scripts / f"{sid}.json", {**script, "id": sid, "title": "Prova"})
        lots = {number: [sid for sid, _ in rows] for number, rows in pages.lots().items()}
        self.assertEqual((lots[0], len(lots[1]), len(lots[2])), (["QR-099"], 15, 14))
        self.assertEqual(sorted(lots[week]), sorted([sid for sid, _ in before.get(week, [])] + [new]))
        self.assertEqual({p.name for p in pages.write()}, {f"LOTTO-{week:02d}.md", "LOTTO-senza-data.md"})

    def test_pagina_tolta_a_mano_non_ferma_il_giro(self):
        c.P.goals.unlink()
        path = c.P.intel / "viral_formats.md"
        path.write_text(path.read_text(encoding="utf-8").replace("AUTO:inneschi", "tolto"), encoding="utf-8")
        self.assertEqual(pages.write(), [])

    def test_i_fatti_da_ricontrollare_si_vedono(self):
        for week, rows in pages.lots().items():
            text = (c.P.scripts / f"LOTTO-{week:02d}.md").read_text(encoding="utf-8")
            flagged = sum(bool(f.get("recheck")) for _, s in rows for f in s["facts"])
            self.assertEqual(text.count("**da ricontrollare**"), flagged)
            self.assertIn(f"prima di pubblicare: {flagged},", text)

    def test_collegamenti_interni_esistono(self):
        def titles(path):
            return {pages.slug(line.lstrip("# ").strip()) for line in path.read_text(encoding="utf-8").splitlines() if line.startswith("#")}

        for path in guides():
            for target in re.findall(r"\]\(([^)\s]+)\)", path.read_text(encoding="utf-8")):
                if target.startswith(("http", "mailto:")):
                    continue
                name, _, anchor = target.partition("#")
                goal = path.parent / name if name else path
                self.assertTrue(goal.exists(), f"{c.REPO_ROOT.name}/{path.relative_to(c.REPO_ROOT)}: {target}")
                if anchor:
                    self.assertIn(anchor, titles(goal), f"{path.relative_to(c.REPO_ROOT)}: {target}")

    def test_i_comandi_delle_guide_esistono(self):
        """Ogni «python3 -m modulo» e «python3 percorso.py» scritto nelle pagine corrisponde a un file."""
        for path in guides():
            text = path.read_text(encoding="utf-8")
            for module in set(re.findall(r"python3? -m ([\w.]+)", text)) - {"venv"}:
                file = c.REPO_ROOT.joinpath(*module.split("."))
                self.assertTrue(file.with_suffix(".py").exists() or (file / "__main__.py").exists(), f"{path.name}: {module}")
            for script in re.findall(r"python3 ([\w/]+\.py)", text):
                self.assertTrue((c.REPO_ROOT / script).exists(), f"{path.name}: {script}")


class Niches(Sandbox):
    def setUp(self):
        super().setUp()
        self.book = score_niches.load()

    def test_voti_completi_e_motivati(self):
        names = {x["id"] for x in self.book["criteria"]}
        self.assertEqual(sum(x["weight"] for x in self.book["criteria"]), 100)
        self.assertGreaterEqual(len(self.book["niches"]), 5)
        for niche in self.book["niches"]:
            self.assertEqual((set(niche["scores"]), set(niche["why"])), (names, names), niche["id"])
            self.assertTrue(all(1 <= v <= 10 for v in niche["scores"].values()), niche["id"])
            self.assertTrue(all(kind in ("dato", "giudizio") and len(text) > 15 for kind, text in niche["why"].values()), niche["id"])
            self.assertIn(niche["id"], self.book["earnings"]["rows"])

    def test_le_scelte_sono_quelle_che_mandiamo_in_onda(self):
        picks = score_niches.chosen(self.book)
        self.assertEqual(set(picks), {s["niche"] for s in c.load_scripts().values()})
        self.assertEqual({n["format"] for n in self.book["niches"] if n["id"] in picks}, set(c.FORMATS))

    def test_una_nicchia_vietata_non_passa_neanche_con_tutti_dieci(self):
        book = copy.deepcopy(self.book)
        banned = next(n for n in book["niches"] if n["gate"] == "fuori")
        banned["scores"] = dict.fromkeys(banned["scores"], 10)
        self.assertEqual(score_niches.ranking(book)[0][0]["id"], banned["id"])
        self.assertNotIn(banned["id"], score_niches.chosen(book))
        self.assertNotIn(banned["id"], score_niches.stability(book, 1, runs=50))

    def test_la_scelta_regge_a_voti_sbagliati(self):
        solid = score_niches.stability(self.book, 1, runs=2000)
        self.assertEqual(solid, score_niches.stability(self.book, 1, runs=2000))
        self.assertAlmostEqual(sum(solid.values()), score_niches.PICKS)
        self.assertTrue(all(solid[x] > 0.9 for x in score_niches.chosen(self.book)), solid)

    def test_euro_per_views(self):
        low, high = score_niches.euros(self.book, "soldi_lavoro")
        self.assertAlmostEqual(low, 100_000 * 0.0008 * 0.03 * 26)
        self.assertAlmostEqual(high, 100_000 * 0.0015 * 0.05 * 36)
