"""Il primo avvio su un computer dove manca qualcosa: una riga con il comando da lanciare, mai una pagina di errori."""
from __future__ import annotations

import contextlib
import io
import os
import subprocess
import sys
import unittest
from unittest import mock

from pipelines import common as c
from pipelines.autoposter import credentials, post_queue, scheduler
from pipelines.tests.helpers import Sandbox
from pipelines.video_factory import factory, voice

COMMANDS = (
    "agents", "apps.dashboard", "pipelines.autoposter", "pipelines.community", "pipelines.launch", "pipelines.tests", "pipelines.video_factory",
    "tools.exports", "tools.pacing", "tools.projection", "tools.safezone", "tools.thumbnails",
)  # fmt: skip


def launch(*args, **env):
    return subprocess.run([sys.executable, *args], cwd=c.REPO_ROOT, capture_output=True, env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1", **env})


class FirstRun(Sandbox):
    def test_senza_librerie(self):
        for command in COMMANDS:
            done = launch("-S", "-m", command, "--help")  # -S: Python senza i pacchetti installati
            said = (done.stdout + done.stderr).decode("utf-8")
            self.assertIn("pip install -r pipelines/requirements.txt", said, command)
            self.assertNotIn("Traceback", said, command)
            self.assertNotEqual(done.returncode, 0, command)

    def test_chi_non_monta_video_parte_senza_librerie(self):
        for command in ("pipelines.validate", "pipelines.kill_switch", "pipelines.build_calendar"):
            self.assertEqual(launch("-S", "-m", command, "--help").returncode, 0, command)

    def test_senza_ffmpeg_una_riga_sola(self):
        queue = post_queue.load()
        post_queue.sync(queue, "2027-01-02")
        said, out = [], io.StringIO()
        with mock.patch.object(factory.shutil, "which", return_value=None), contextlib.redirect_stdout(out):
            made = scheduler.produce(queue, c.load_scripts(), c.parse_dt("2027-01-03T00:00:00"), said.append, c.parse_dt("2027-01-02T00:00:00"))
            code = factory.main(["QR-001"])
            text, ready = credentials.doctor()
        self.assertEqual((made, len(said), code, ready), (0, 1, 1, False))
        for place in (said[0], out.getvalue(), text):
            self.assertIn("apt install ffmpeg", place)

    def test_senza_voce(self):
        engines, cast = {"elevenlabs": voice.ElevenLabs, "kokoro": voice.Kokoro}, {"f": {"id": "lei"}, "m": {"id": "lui"}}
        with mock.patch.dict(voice.ENGINES, engines, clear=True):
            text, ready = credentials.doctor()
            self.assertRegex(text, r"\[NO\] Voce: La voce scelta è Adriatico di ElevenLabs: manca ELEVENLABS_API_KEY\. Non c'è nemmeno")
            self.assertFalse(ready)
            with self.assertRaisesRegex(voice.VoiceError, "elevenlabs.io"):
                factory.speak(c.load_scripts()["QR-001"], "A", "auto")
            with mock.patch.dict(voice.VOICE, {"engine": "kokoro"}):
                self.assertIn("--scarica-voce", voice.advice())
        with mock.patch.dict(voice.ENGINES, engines, clear=True), mock.patch.object(voice.Kokoro, "available", return_value=None):
            self.assertIn("non escono", voice.advice(), "una voce diversa da quella scelta non basta per pubblicare")
            with mock.patch.dict(os.environ, ELEVENLABS_API_KEY="chiave"), mock.patch.dict(voice.VOICE, cast):
                self.assertIsNone(voice.advice())
            with mock.patch.dict(voice.VOICE, {"engine": "kokoro"}):
                self.assertIsNone(voice.advice())

    def test_voce_da_scaricare_senza_il_suo_pacchetto(self):
        out = io.StringIO()
        with mock.patch.dict(sys.modules, {"kokoro_onnx": None}), mock.patch.object(voice.Kokoro, "download", side_effect=AssertionError("350 MB inutili")), contextlib.redirect_stdout(out):
            self.assertEqual(factory.main(["--scarica-voce"]), 1)
        self.assertIn("pip install -r pipelines/requirements.txt", out.getvalue())

    def test_registro_su_file_in_windows(self):
        done = launch("-m", "pipelines.validate", PYTHONIOENCODING="cp1252")
        self.assertEqual(done.returncode, 0, done.stderr.decode("utf-8", "replace")[-300:])
        self.assertIn("\u2212", done.stdout.decode("utf-8"), "serve un segno che in cp1252 non esiste, altrimenti la prova non prova niente")


if __name__ == "__main__":
    unittest.main()
