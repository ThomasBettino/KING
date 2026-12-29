"""Workflow di GitHub: chiavi allineate, spento finché non lo accendi, la coda si salva anche se intanto qualcuno ha lavorato."""
from __future__ import annotations

import itertools
import os
import re
import shutil
import subprocess
import tempfile
import textwrap
import unittest
from pathlib import Path

from pipelines import common as c
from pipelines.autoposter import credentials

TEXT = (c.REPO_ROOT / ".github" / "workflows" / "growth-autoposter.yml").read_text(encoding="utf-8")
LEFT_OUT = {"COMMUNITY_REPLIES", "KOKORO_DIR", "WHISPER_MODEL"}  # commenti e tempi con Whisper restano al computer, la voce sta nella cartella predefinita


def shell(name: str) -> str:
    """I comandi di un passo, così come li esegue GitHub."""
    body = TEXT.split(f"- name: {name}\n", 1)[1].split("run: |\n", 1)[1]
    return textwrap.dedent("\n".join(itertools.takewhile(lambda line: not line.strip() or line.startswith(" " * 10), body.splitlines())))


class Settings(unittest.TestCase):
    def test_spento_e_in_prova_finche_non_lo_decidi(self):
        self.assertIn("if: vars.AUTOPOSTER_ENABLED == 'true' && ", TEXT)
        self.assertIn("DRY_RUN: ${{ vars.DRY_RUN || 'true' }}", TEXT)
        self.assertNotIn("pull_request", TEXT, "chi apre una pull request non deve arrivare alle chiavi")
        self.assertIn("tick --senza-commenti", shell("Produce e pubblica"))

    def test_chiavi_allineate(self):
        found = dict(re.findall(r"^ {10}([A-Z_]+): \$\{\{ (secrets|vars)\.\1\b", TEXT, re.M))
        groups = {g.id: g for g in credentials.GROUPS}
        self.assertEqual(set(found), {k.name for ident in ("modalita", "youtube", "instagram", "voce", "stock") for k in groups[ident].keys} - LEFT_OUT)
        exposed = {name for name, source in found.items() if source == "vars" and re.search(r"TOKEN|SECRET|KEY", name)}
        self.assertEqual(exposed, set())

    def test_orari_coperti(self):
        """Dopo ogni orario di Instagram c'è un giro entro mezz'ora. YouTube riceve i video in anticipo, con l'orario già scritto."""
        minutes, first, last = re.search(r"cron: '([\d,]+) (\d+)-(\d+) \* \* \*'\n +timezone: Europe/Rome", TEXT).groups()
        runs = [hour * 60 + int(m) for hour in range(int(first), int(last) + 1) for m in minutes.split(",")]
        for path in c.calendar_files():
            for day in c.read_json(path)["days"]:
                times = [x["time"] for x in day.get("stories", [])] + [s["posts"]["instagram"]["time"] for s in day["slots"] if "instagram" in s.get("posts", {})]
                for clock in times:
                    at = int(clock[:2]) * 60 + int(clock[3:])
                    self.assertTrue(any(0 <= run - at <= 31 for run in runs), f"{day['date']} {clock}")


@unittest.skipUnless(shutil.which("git") and shutil.which("bash"), "servono git e bash")
class SaveQueue(unittest.TestCase):
    """Se la coda non si salva, al giro dopo gli stessi post uscirebbero una seconda volta."""

    def setUp(self):
        folder = tempfile.TemporaryDirectory(prefix="growth-git-")
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.env = {"PATH": f"{self.root / 'bin'}{os.pathsep}{os.environ['PATH']}", "HOME": str(self.root), "GIT_CONFIG_NOSYSTEM": "1", "PAUSA": "0", "GITHUB_REPOSITORY": "prova/prova", "GH_TOKEN": "x"}
        (self.root / "bin").mkdir()
        fake = self.root / "bin" / "gh"
        fake.write_text(f'#!/bin/sh\necho "$@" >> {self.root}/gh.txt\n')
        fake.chmod(0o755)
        self.git(self.root, "init", "-q", "--bare", "-b", "master", "origin.git")
        self.git(self.root, "clone", "-q", f"file://{self.root}/origin.git", "persona")
        self.write("persona", "pipelines/state/queue.json", '{\n  "a": "ready",\n  "b": "ready"\n}\n')
        self.write("persona", "growth/calendar/2027-01.json", "{}")
        self.write("persona", "growth/media_ready/test_001.mp4", "video")
        self.commit("persona", "inizio")
        self.git(self.root, "clone", "-q", "--depth", "1", f"file://{self.root}/origin.git", "bot")

    def git(self, where, *args) -> str:
        return subprocess.run(["git", "-c", "user.name=Prova", "-c", "user.email=prova@example.com", *args], cwd=where, env=self.env, check=True, capture_output=True, text=True).stdout

    def write(self, who: str, path: str, text: str) -> None:
        target = self.root / who / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text)

    def commit(self, who: str, message: str) -> None:
        self.git(self.root / who, "add", "-A")
        self.git(self.root / who, "commit", "-q", "-m", message)
        self.git(self.root / who, "push", "-q", "origin", "HEAD:master")

    def save(self) -> int:
        return subprocess.run(["bash", "-e", "-c", shell("Salva la coda")], cwd=self.root / "bot", env=self.env, capture_output=True, text=True).returncode

    def online(self, path: str) -> str:
        return self.git(self.root / "origin.git", "show", f"master:{path}")

    def commits(self) -> int:
        return int(self.git(self.root / "origin.git", "rev-list", "--count", "master"))

    def test_niente_di_nuovo_nessun_commit(self):
        self.assertEqual((self.save(), self.commits()), (0, 1))

    def test_intanto_qualcuno_ha_aggiunto_uno_script(self):
        self.write("persona", "growth/scripts/QR-006.json", "{}")
        self.commit("persona", "nuovo script")
        self.write("bot", "pipelines/state/queue.json", '{\n  "a": "published",\n  "b": "ready"\n}\n')
        self.assertEqual((self.save(), self.commits()), (0, 3))
        self.assertIn('"a": "published"', self.online("pipelines/state/queue.json"))
        self.assertEqual(self.online("growth/scripts/QR-006.json"), "{}")

    def test_il_piano_ricominciato_si_salva_con_la_coda(self):
        self.write("bot", "pipelines/state/queue.json", '{\n  "a": "scheduled",\n  "b": "ready"\n}\n')
        self.write("bot", "growth/calendar/2027-01.json", '{"days": 20}')
        self.write("bot", "growth/calendar/2027-02.json", '{"days": 11}')
        (self.root / "bot" / "growth/media_ready/test_001.mp4").unlink()  # la pulizia dei video vecchi non deve arrivare nel repository
        self.assertEqual((self.save(), self.commits()), (0, 2))
        self.assertEqual((self.online("growth/calendar/2027-01.json"), self.online("growth/calendar/2027-02.json")), ('{"days": 20}', '{"days": 11}'))
        self.assertEqual(self.online("growth/media_ready/test_001.mp4"), "video")

    def test_stessa_riga_cambiata_vince_chi_ha_pubblicato(self):
        self.write("persona", "pipelines/state/queue.json", '{\n  "a": "draft",\n  "b": "ready"\n}\n')
        self.commit("persona", "coda toccata a mano")
        self.write("bot", "pipelines/state/queue.json", '{\n  "a": "published",\n  "b": "ready"\n}\n')
        self.assertEqual(self.save(), 0)
        self.assertIn('"a": "published"', self.online("pipelines/state/queue.json"))

    def test_se_non_si_salva_il_giro_si_spegne(self):
        hook = self.root / "origin.git" / "hooks" / "pre-receive"
        hook.parent.mkdir(exist_ok=True)
        hook.write_text("#!/bin/sh\nexit 1\n")
        hook.chmod(0o755)
        self.write("bot", "pipelines/state/queue.json", '{\n  "a": "published",\n  "b": "ready"\n}\n')
        self.assertEqual((self.save(), self.commits()), (1, 1))
        self.assertIn("repos/prova/prova/actions/workflows/growth-autoposter.yml/disable", (self.root / "gh.txt").read_text())
