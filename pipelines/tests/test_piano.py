"""Il piano vero, com'è adesso in growth/: calendario, prove della settimana, pagine e coda dicono la stessa cosa. Il resto dei test
lavora su un piano fermo, quello in piano/."""
from __future__ import annotations

import json
import re
import subprocess

from pipelines import build_calendar, pages, validate
from pipelines import common as c
from pipelines.tests.helpers import Project


class Plan(Project):
    def test_calendario_valido_e_allineato_agli_script(self):
        scripts, backlog = c.load_scripts(), c.load_backlog()
        for path in c.calendar_files():
            calendar = c.read_json(path)
            self.assertEqual(build_calendar.check(calendar, scripts, backlog), [], path.name)
            self.assertEqual(build_calendar.align(calendar, scripts), 0, f"{path.name}: rilanciare python3 -m agents --senza-video")

    def test_ogni_script_applica_la_prova_della_sua_settimana(self):
        tests, scripts = c.tests_by_content(), c.load_scripts()
        self.assertGreaterEqual(len([sid for sid in scripts if "rule" in tests.get(sid, {})]), 12)
        for sid, script in scripts.items():
            self.assertEqual(validate.off_test(script, tests.get(sid)), [], sid)

    def test_nessuna_pagina_resta_indietro(self):
        old = [c.rel(path) for path, text in pages.pages().items() if not path.exists() or path.read_text(encoding="utf-8") != text]
        self.assertEqual(old, [], "da rifare con: python3 -m pipelines.pages")
        self.assertEqual(pages.write(), [])

    def test_prove_e_obiettivo_partono_con_il_calendario(self):
        limits, tests = c.load_thresholds(), build_calendar.load_registry()["tests"]
        self.assertEqual({limits["window"]["start"], min(t["from"] for t in tests), min(build_calendar.load_plan()["fixed"])}, {c.day_one()})

    def test_niente_che_porti_al_profilo(self):
        """Il repository è pubblico: nei file seguiti da git la coda non ha link, id dei post o nomi di chi pubblica."""
        listed = subprocess.run(["git", "ls-files", "pipelines/state"], cwd=c.REPO_ROOT, capture_output=True, text=True, check=False).stdout.split()
        self.assertLessEqual({name.rsplit("/", 1)[-1] for name in listed}, {"queue.json", "fact_checks.json"})
        path = c.REPO_ROOT / "pipelines" / "state" / "queue.json"
        for item in json.loads(path.read_text(encoding="utf-8"))["items"].values() if path.exists() else ():
            self.assertEqual((item["url"], item["remote_id"]), (None, None), item["id"])
            self.assertFalse(re.search(r"https?://|@", json.dumps(item)), item["id"])
