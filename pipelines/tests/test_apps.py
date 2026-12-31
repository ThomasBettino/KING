"""Dashboard e calcolatore: una pagina per file, dati al sicuro, niente richieste verso l'esterno."""
from __future__ import annotations

import html
import json
import os
import re
import shutil
import subprocess
import unittest
from unittest import mock

from apps import calculator, dashboard, preview
from growth.analytics import business
from pipelines import common as c
from pipelines import launch
from pipelines.tests.helpers import Sandbox
from pipelines.video_factory import qa

BROWSER = r"""
const { chromium } = require('playwright');
(async () => {
  const browser = await chromium.launch(), out = {};
  for (const [name, file] of Object.entries(JSON.parse(process.argv[1]))) {
    const page = await browser.newPage({ viewport: { width: 360, height: 800 } }), errors = [];
    page.on('pageerror', e => errors.push(e.message));
    page.on('request', r => { if (!/^(file|data|blob):/.test(r.url())) errors.push('richiesta esterna ' + r.url()); });
    await page.goto('file://' + file); await page.waitForTimeout(700);
    out[name] = { errors, wide: await page.evaluate(() => document.documentElement.scrollWidth > innerWidth && getComputedStyle(document.body).overflowX !== 'clip'), title: await page.evaluate(() => document.querySelector('h1').textContent) };
    if (name === 'calcolatore') {
      const rest = () => page.evaluate(() => [document.getElementById('says').textContent, document.getElementById('rest').textContent.replace(/\u00a0/g, ' ')]);
      out.milano = await rest();
      await page.fill('#pay', '1000'); await page.waitForTimeout(700); out.sotto = await rest();
      await page.fill('#pay', '1.850,50'); await page.selectOption('#city', "Un'altra città"); await page.fill('#casa', '520'); await page.waitForTimeout(700); out.altra = await rest();
    }
  }
  console.log(JSON.stringify(out)); await browser.close();
})();
"""


def data_of(page: str) -> dict:
    return json.loads(re.search(r'<script type="application/json" id="data">(.*?)</script>', page, re.S).group(1))


def browser_ready() -> bool:
    return bool(shutil.which("node")) and subprocess.run(["node", "-e", "require('playwright')"], capture_output=True).returncode == 0


class Pages(Sandbox):
    now = "2027-01-01T09:00:00"

    def test_dashboard_senza_dati_veri(self):
        path = dashboard.build()
        self.assertEqual(path, self.root / "apps" / "dashboard.html")
        data = data_of(path.read_text(encoding="utf-8"))
        self.assertEqual((data["real"], data["live"], data["phase"], len(data["agents"])), (False, False, 1, 7))
        self.assertEqual(sum(len(m["days"]) for m in data["months"]), 31)
        self.assertEqual([len(data["road"][k]) for k in ("months", "months_best")], [36, 36])

    def test_i_numeri_veri_restano_fuori_da_git(self):
        business.record("calcolatore", clicks=5)
        path = dashboard.build()
        self.assertEqual(path.name, "dashboard_reale.html")
        hidden = subprocess.run(["git", "check-ignore", "apps/dashboard_reale.html", "growth/analytics/data/business.csv", ".env", "pipelines/state/agents.json"], cwd=c.REPO_ROOT, capture_output=True, text=True)
        self.assertEqual(len(hidden.stdout.split()), 4, hidden.stdout)

    def test_un_testo_non_puo_diventare_codice(self):
        path = c.P.scripts / "QR-001.json"
        script = c.read_json(path)
        script["title"] = "</script><img src=x onerror=alert(1)>"
        c.write_json(path, script)
        page = dashboard.build().read_text(encoding="utf-8")
        self.assertNotIn("<img src=x", page)
        self.assertIn(script["title"], [p["title"] for p in data_of(page)["curves"]["posts"]])

    def test_medie_del_calcolatore_uguali_ai_video(self):
        data = calculator.page_data()
        drops = {b["label"]: -b["amount"] for b in c.load_scripts()["QR-004"]["body"] if b.get("amount", 0) < 0}
        said = {word: amount for word in ("STANZA", "MEZZI", "SUPERMERCATO", "CENE") for label, amount in drops.items() if word in label}
        milan = data["cities"]["Milano"]
        self.assertEqual((milan["casa"], milan["mezzi"], data["common"]["spesa"], data["common"]["fuori"]), tuple(said.values()))
        self.assertEqual(set(data["cities"]) - {"Milano"}, set(c.read_json(c.P.intel / "cities.json")["cities"]))

    def test_modulo_e_link_solo_se_completi(self):
        path = c.P.growth / "monetization" / "site.json"
        site = c.read_json(path)
        self.assertIsNone(calculator.page_data()["form"])
        site["lead_form"].update(action="https://posta.example/modulo", privacy_url="http://quantoresta.example/privacy")
        site["links"] = [{"item": "bollette", "label": "a", "url": "javascript:alert(1)"}, {"item": "scommesse", "label": "b", "url": "https://x.example"}, {"item": "telefono", "label": "c", "url": "https://x.example"}]
        c.write_json(path, site)
        data = calculator.page_data()
        self.assertIsNone(data["form"], "senza informativa https il modulo non compare")
        self.assertEqual([link["item"] for link in data["links"]], ["telefono"])
        site["lead_form"]["privacy_url"] = "https://quantoresta.example/privacy"
        c.write_json(path, site)
        self.assertEqual(calculator.page_data()["form"]["action"], "https://posta.example/modulo")

    def test_anteprima_con_quello_che_esce(self):
        """Una storia per riquadro, con orari, testi e primo commento della coda; quelle non pronte restano fuori e vengono dette."""
        for hook in "ABC":
            folder = self.ready_video("SM-001", hook)
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "color=orange:s=360x640:r=10:d=0.4", "-c:v", "libx264", "-preset", "ultrafast", str(folder / "video.mp4")], check=True)
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(folder / "video.mp4"), "-frames:v", "1", str(folder / "cover.jpg")], check=True)
            meta = c.read_json(folder / "metadata.json")
            c.write_json(folder / "metadata.json", {**meta, "file": {**meta["file"], "sha256": qa.sha256(folder / "video.mp4"), "size_bytes": (folder / "video.mp4").stat().st_size}})
        old = self.root / "apps" / "anteprima" / "QR-099_A.mp4"
        old.parent.mkdir(parents=True)
        old.write_bytes(b"settimana scorsa")
        out, shown, waiting = preview.build("2027-01-01", "2027-01-02", "https://guida.example")
        self.assertEqual(([s["id"] for s in shown], [s["id"] for s in waiting]), (["SM-001"], ["QR-001", "CR-001", "SM-004"]))
        self.assertEqual({f.name for f in out.iterdir()}, {"index.html", "segno.png", "SM-001_A.mp4", "SM-001_A.jpg"})
        page, script = (out / "index.html").read_text(encoding="utf-8"), c.load_scripts()["SM-001"]
        for text in ("I video dal 1° al 2 gennaio", "1 storia, 3 post", "<b>12:45</b> TikTok", "<b>13:15</b> Instagram", script["platforms"]["youtube"]["title"], script["comment_trigger"]["pinned"], 'href="https://guida.example"'):
            self.assertIn(html.unescape(text), html.unescape(page))
        self.assertEqual(re.findall(r"__[A-Z]+__|<script src", page), [])
        self.assertEqual(preview.build("2027-01-01", "2027-01-01", "javascript:alert(1)")[0], out)
        self.assertNotIn("javascript:", (out / "index.html").read_text(encoding="utf-8"))
        with mock.patch.object(launch, "started", return_value=True), mock.patch.object(c, "on_air", return_value=("tiktok", "instagram")):
            preview.build("2027-01-01", "2027-01-01", "https://guida.example")
        page = html.unescape((out / "index.html").read_text(encoding="utf-8"))
        self.assertIn("1 storia, 2 post. Su TikTok e Instagram ogni storia comincia in modo diverso", page)
        self.assertIn("<strong>Sì:</strong> scrivimi «vai» nella chat.", page, "i social sono già aperti: niente guida")

    def test_nessuna_risorsa_esterna(self):
        for name in ("dashboard", "calcolatore", "anteprima"):
            template = (c.REPO_ROOT / "apps" / f"{name}.template.html").read_text(encoding="utf-8")
            self.assertEqual(re.findall(r'(?:src|href)="(?:https?:)?//[^"]*"|url\((?!data:)[^)]*\)|\bfetch\((?!v\.src\))|XMLHttpRequest|innerHTML|document\.cookie|localStorage', template), [], name)

    @unittest.skipUnless(browser_ready(), "serve node con playwright")
    def test_si_aprono_in_un_browser(self):
        pages = {"dashboard": str(dashboard.build()), "calcolatore": str(calculator.build())}
        done = subprocess.run(["node", "-e", BROWSER, json.dumps(pages)], capture_output=True, text=True, env=dict(os.environ), timeout=90)
        self.assertEqual(done.returncode, 0, done.stderr)
        seen = json.loads(done.stdout)
        for name in pages:
            self.assertEqual((seen[name]["errors"], seen[name]["wide"]), ([], False), name)
        self.assertIn("Un milione in 24 mesi", seen["dashboard"]["title"])
        self.assertEqual((seen["milano"], seen["sotto"], seen["altra"]), (["A Milano ti restano", "238 €"], ["Sei sotto di", "262 €"], ["Ti restano", "812 €"]))
