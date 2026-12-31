"""Fabbrica video: tempi, sottotitoli, zone sicure, clip di sfondo e un render vero in miniatura."""
from __future__ import annotations

import base64
import contextlib
import copy
import hashlib
import io
import json
import os
import subprocess
import unittest
from types import SimpleNamespace
from unittest import mock

import numpy as np

from pipelines import common as c
from pipelines import validate
from pipelines.autoposter import credentials, stories
from pipelines.community import followups
from pipelines.tests.helpers import FakeApi, Sandbox
from pipelines.video_factory import captions, factory, qa, scenes, sound, stock, voice
from pipelines.video_factory.presets import safe_area
from tools import calibrate, safezone


class Tone(voice.Engine):
    """Voce finta e ripetibile: una nota per parola, con i tempi esatti."""

    name = "prova"
    licence = "suono generato dal test"
    voices = {"n": "n", "f": "f", "m": "m"}
    pace = (voice.SLOWEST + voice.FASTEST) / 2  # già al passo giusto: niente ffmpeg a ogni frase

    def speak(self, text, role):
        parts, events, clock = [], [], 0.0
        for word in text.split():
            length = c.syllables(word) / self.pace
            t = np.arange(int(length * voice.RATE)) / voice.RATE
            parts.append(np.sin(2 * np.pi * {"n": 180, "f": 240, "m": 120}[role] * t) * 0.5 * (0.6 + 0.4 * np.sin(2 * np.pi * self.pace * t)))
            events.append((word, clock, clock + length))
            clock += len(t) / voice.RATE
        return np.concatenate(parts).astype(np.float32), events


class ToneSandbox(Sandbox):
    def setUp(self):
        super().setUp()
        for patch in (mock.patch.dict(voice.ENGINES, {"prova": Tone}, clear=True), mock.patch.dict(voice.VOICE, {"engine": "prova"})):
            patch.start()
            self.addCleanup(patch.stop)

    def beats(self, script, hook="A"):
        beats, said, _ = factory.speak(script, hook, "auto")
        factory.retime(beats, said)
        return beats


class Voice(ToneSandbox):
    def test_silenzi_tagliati_e_parole_spostate(self):
        rate = voice.RATE
        tone = np.sin(2 * np.pi * 200 * np.arange(rate) / rate).astype(np.float32) * 0.5
        quiet = np.zeros(rate, dtype=np.float32)
        raw = voice.Speech(np.concatenate([quiet, tone, quiet, tone, quiet]), [voice.Word("uno", 1.0, 2.0), voice.Word("due", 3.0, 4.0)], "motore")
        cut = voice.trim_silence(raw)
        self.assertAlmostEqual(cut.seconds, 2.0 + voice.KEEP_PAUSE + 0.09, delta=0.03)
        self.assertAlmostEqual(cut.words[1].start - cut.words[0].end, voice.KEEP_PAUSE, delta=0.03)
        with self.assertRaises(voice.VoiceError):
            voice.trim_silence(voice.Speech(quiet))

    def test_numeri_letti_e_numeri_scritti(self):
        events = [("ne", 0.0, 0.2), ("restano", 0.2, 0.7), ("ottomila", 0.7, 1.3), ("sessantacinque", 1.3, 2.0), ("euro", 2.0, 2.3)]
        words = voice.map_events("Ne restano 8.065 euro.", events)
        self.assertEqual([w.text for w in words], ["Ne", "restano", "8.065", "euro."])
        self.assertAlmostEqual(words[2].start, 0.7, delta=0.05)
        self.assertAlmostEqual(words[2].end, 2.0, delta=0.05)
        self.assertEqual(voice.map_events("Una frase del tutto diversa e molto più lunga di quella che il motore ha letto davvero", events), [], "se non combacia non si inventa")

    def test_senza_tempi_dal_motore(self):
        samples = np.concatenate([np.zeros(4800), np.sin(np.arange(voice.RATE * 2) / 40) * 0.4]).astype(np.float32)
        words = voice.estimate_words("Restano solo 238 euro", samples)
        self.assertEqual(len(words), 4)
        self.assertTrue(all(a.end <= b.start + 0.02 for a, b in zip(words, words[1:])))
        self.assertGreater(words[2].end - words[2].start, words[1].end - words[1].start, "un numero lungo da leggere occupa più tempo")

    def test_dai_fonemi_alle_parole(self):
        said = "ne rˈɛstano dʊetʃentotrentˈɔtːo, ˈɛʊro."
        phonemes = [SimpleNamespace(phoneme=p, start=i / 10, end=(i + 1) / 10) for i, p in enumerate(said)]
        events = voice.word_events("Ne restano duecentotrentotto, euro.", phonemes)
        self.assertEqual([(w, a) for w, a, _ in events], [("Ne", 0.0), ("restano", 0.3), ("duecentotrentotto,", 1.2), ("euro.", said.index("ˈɛʊro") / 10)])
        self.assertEqual([w.text for w in voice.map_events("Ne restano 238, euro.", events)], ["Ne", "restano", "238,", "euro."])
        self.assertEqual(voice.word_events("Parole in più rispetto ai suoni", phonemes), [], "se i conti non tornano i tempi si stimano")

    def test_scarica_la_voce_e_scarta_i_file_alterati(self):
        api = FakeApi()
        self.addCleanup(api.close)
        good = {"kokoro-v1.0.onnx": b"modello", "voices-v1.0.bin": b"voci"}
        for name, data in good.items():
            api.on("GET", f"/{name}", (200, data))
        engine = voice.Kokoro()
        with mock.patch.multiple(engine, create=True, source=f"{api.url}/", files={n: hashlib.sha256(d).hexdigest() for n, d in good.items()}):
            engine.download(lambda text: None)
            engine.download(lambda text: None)
            self.assertEqual(len(api.seen), 2, "ciò che c'è già non si riscarica")
            engine.model.write_bytes(b"rotto")
            api.on("GET", "/kokoro-v1.0.onnx", (200, b"alterato"))
            with self.assertRaises(voice.VoiceError):
                engine.download(lambda text: None)
        self.assertEqual(sorted(p.name for p in engine.folder.iterdir()), sorted(good), "nessun file parziale in giro")

    def test_nessuna_frase_troppo_veloce_o_troppo_lenta(self):
        """Il passo lo decide il preset, non l'umore della voce: le parole a schermo seguono."""
        text = "Però l'ultima volta la tagliata l'avevi presa tu."
        for pace, wanted in ((9.0, voice.FASTEST), (6.4, 6.4), (5.0, voice.SLOWEST), (3.0, 3.0 * voice.MAX_TEMPO)):
            with mock.patch.object(Tone, "pace", pace), mock.patch.object(voice, "cache_dir", lambda pace=pace: c.P.root / f"voce_{pace}"):
                speech = voice.synth(Tone(), text, "n")
            self.assertAlmostEqual(c.syllables(text) / (speech.words[-1].end - speech.words[0].start), wanted, delta=0.15)
            self.assertAlmostEqual(speech.seconds, speech.words[-1].end, delta=0.12)

    def test_le_voci_salvate_bastano_a_rifare_il_video(self):
        """Su un altro computer, senza chiave: stesse parole, stessi tempi, e nessuna frase chiesta di nuovo."""
        script, saved = c.load_scripts()["CR-001"], c.P.root / "voci.json"
        before = self.beats(script, "A")
        self.assertEqual(factory.save_voices([("CR-001", "A"), ("CR-001", "B")], saved), (len(before), 1), "l'apertura B non è mai stata letta")
        with mock.patch.object(voice, "cache_dir", lambda: c.P.root / "altrove"), mock.patch.object(Tone, "speak", side_effect=voice.VoiceError("frase chiesta di nuovo")):
            for again, said in ((False, len(before)), (True, 0)):
                with contextlib.redirect_stdout(io.StringIO()) as out:
                    self.assertEqual(factory.main(["--riprendi-voci", str(saved)]), 0)
                self.assertEqual(out.getvalue(), f"Voci riprese: {said}\n", f"già riprese: {again}")
            after = self.beats(script, "A")
        for a, b in zip(before, after, strict=True):
            self.assertEqual([w["text"] for w in a["words"]], [w["text"] for w in b["words"]])
            self.assertAlmostEqual(a["end"], b["end"], delta=0.15)
        c.write_json(saved, {"lines": {"../fuori": {"audio": "", "events": []}}})
        with self.assertRaises(voice.VoiceError):
            voice.unpack(saved)

    def test_durate_rimisurate_quando_cambia_la_voce(self):
        """Una voce che nemmeno accelerata tiene il passo: lo strumento lo dice e salva solo i tre coefficienti."""
        with mock.patch.object(Tone, "pace", 3.0), contextlib.redirect_stdout(io.StringIO()) as out:
            self.assertEqual(calibrate.main(["--frasi", "12", "--scrivi"]), 0)
        self.assertRegex(out.getvalue(), "s in più del previsto")
        old, new = (json.loads((root / "growth" / "library" / "presets.json").read_text(encoding="utf-8")) for root in (c.REPO_ROOT, c.P.root))
        self.assertAlmostEqual(new["estimate"]["syllable_s"], 1 / (3 * voice.MAX_TEMPO), delta=0.01)
        self.assertEqual({**old, "estimate": 0}, {**new, "estimate": 0})

    def eleven(self, *answers):
        """ElevenLabs finto: un decimo di secondo a carattere, nella forma dell'API vera."""
        def read(request):
            text = request.json["text"]
            samples = np.sin(np.arange(int(len(text) * 0.1 * voice.RATE)) / 40).astype(np.float32) * 0.4
            marks = [round(i * 0.1, 2) for i in range(len(text) + 1)]
            align = {"characters": list(text), "character_start_times_seconds": marks[:-1], "character_end_times_seconds": marks[1:]}
            return {"audio_base64": base64.b64encode(voice._wav_bytes(samples)).decode(), "alignment": align, "normalized_alignment": align}

        api = FakeApi()
        self.addCleanup(api.close)
        api.on("POST", "/v1/text-to-speech/voce-n/with-timestamps", [*answers, read])
        chosen = {"engine": "elevenlabs", "model": "modello", "n": {"name": "Adriatico", "id": "voce-n"}, "f": {"name": "Lei", "id": "voce-f"}, "m": {"name": "Lui", "id": "voce-m"}}
        for patch in (
            mock.patch.dict(voice.ENGINES, {"elevenlabs": voice.ElevenLabs, "prova": Tone}), mock.patch.dict(voice.VOICE, chosen, clear=True), mock.patch.dict(os.environ, ELEVENLABS_API_KEY="chiave-di-prova"),
            mock.patch.multiple(voice.ElevenLabs, host=api.url, pauses=(0, 0)),
        ):  # fmt: skip
            patch.start()
            self.addCleanup(patch.stop)
        return api

    def test_voce_scelta_letta_da_elevenlabs(self):
        api, script = self.eleven(), c.load_scripts()["QR-001"]
        beats, said, info = factory.speak(script, "A", "auto")
        self.assertEqual((info["engine"], info["draft"], len(api.seen)), ("elevenlabs", False, len(beats)))
        sent = [r.json for r in api.seen]
        self.assertEqual(api.seen[0].headers["xi-api-key"], "chiave-di-prova")
        self.assertIn("diecimila euro", sent[0]["text"], "le cifre arrivano già in lettere")
        self.assertEqual((sent[0]["next_text"], "previous_text" in sent[0], "previous_text" in sent[1]), (sent[1]["text"], False, False))
        self.assertNotIn("voice_settings", sent[0], "senza scelte nostre valgono le impostazioni di chi ha creato la voce")
        self.assertEqual(sent[3]["previous_text"], sent[2]["text"])
        self.assertEqual([w.text for w in said[1].words], beats[1]["voice"].split(), "i tempi delle parole li dà la voce")
        factory.speak(script, "A", "auto")
        factory.speak(script, "B", "auto")
        self.assertEqual(len(api.seen), len(beats) + 1, "si paga a carattere: con un'altra apertura si legge solo quella")
        with mock.patch.dict(voice.VOICE["n"], {"settings": {"speed": 1.1}}):
            factory.speak(script, "A", "auto")
        self.assertEqual((len(api.seen), api.seen[-1].json["voice_settings"]), (2 * len(beats) + 1, {"speed": 1.1}), "impostazioni nuove: si rilegge tutto")

    def test_elevenlabs_senza_i_tempi_delle_parole(self):
        api = self.eleven()
        audio = base64.b64encode(voice._wav_bytes(np.sin(np.arange(2 * voice.RATE) / 40).astype(np.float32) * 0.4)).decode()
        api.on("POST", "/v1/text-to-speech/voce-n/with-timestamps", {"audio_base64": audio, "alignment": None, "normalized_alignment": None})
        speech = voice.synth(voice.ElevenLabs(), "Tempi stimati dalle sillabe.", "n")
        self.assertEqual((speech.timing, [w.text for w in speech.words]), ("stimati", ["Tempi", "stimati", "dalle", "sillabe."]))

    def test_elevenlabs_dice_che_cosa_fare(self):
        def refused(status: int, code: str, message="in inglese"):
            return status, {"detail": {"type": "un_tipo", "code": "un_codice", "status": code, "message": message}}

        busy = refused(429, "too_many_concurrent_requests", "Your current subscription is associated with a maximum of 2 concurrent requests.")
        for answers, said, calls in (
            ([refused(401, "missing_permissions")], "accendi Text to Speech", 1),
            ([refused(401, "quota_exceeded")], "crediti finiti", 1),
            ([refused(402, "paid_plan_required")], "piano a pagamento", 1),
            ([busy, busy, busy], "è occupato", 3),
            ([(422, {"detail": [{"loc": ["body", "seed"], "msg": "campo sbagliato"}]})], "errore 422: .*campo sbagliato", 1),
        ):
            api = self.eleven(*answers)
            with mock.patch("builtins.print"), self.assertRaisesRegex(voice.VoiceError, said):
                factory.speak(c.load_scripts()["QR-001"], "A", "auto")
            self.assertEqual(len(api.seen), calls)
        api = self.eleven(busy, busy)
        self.assertTrue(voice.synth(voice.ElevenLabs(), "Due tentativi a vuoto, poi risponde.", "n").words)
        self.assertEqual(len(api.seen), 3)
        api.on("GET", "/v1/user/subscription", [{"tier": "starter", "character_count": 1600, "character_limit": 30000}, refused(401, "missing_permissions")])
        self.assertIn("[ok] Voce: Adriatico di ElevenLabs. funziona, piano starter, crediti rimasti 28.400 su 30.000", credentials.doctor(online=True)[0])
        self.assertIn("[ok] Voce: Adriatico di ElevenLabs. funziona. Per vedere qui i crediti", credentials.doctor(online=True)[0], "leggere basta: i crediti sono un di più")
        self.eleven(refused(401, "missing_permissions"))
        self.assertIn("[NO] Voce: Adriatico di ElevenLabs. chiave presente ma alla chiave manca un permesso", credentials.doctor(online=True)[0])

    def test_un_personaggio_anziano(self):
        """Stessa voce più bassa e allo stesso passo, faccia diversa. Chi racconta e l'altro personaggio restano com'erano."""
        script = copy.deepcopy(c.load_scripts()["CR-001"])
        side, other = sorted(script["cast"], key=lambda x: script["cast"][x]["voice"] != "m")

        def tone(speech) -> float:
            return float(np.abs(np.fft.rfft(speech.samples)).argmax()) * voice.RATE / len(speech.samples)

        beats, young, _ = factory.speak(script, "B", "auto")
        script["cast"][side]["age"] = "anziano"
        _, old, _ = factory.speak(script, "B", "auto")
        roles = [b["role"] for b in beats]
        his, hers = roles.index(f"side_{side}"), roles.index(f"side_{other}")
        self.assertAlmostEqual(tone(young[his]), 120, delta=6)
        self.assertAlmostEqual(tone(old[his]) / tone(young[his]), voice.AGED_PITCH, delta=0.03)
        self.assertAlmostEqual(old[his].seconds, young[his].seconds, delta=0.06)
        self.assertEqual(old[his].words, young[his].words)
        self.assertTrue(np.array_equal(old[hers].samples, young[hers].samples) and np.array_equal(old[1].samples, young[1].samples))
        for sex in ("f", "m"):
            faces = [np.asarray(scenes.sprite((240, 240), lambda d, k, sex=sex, aged=aged: scenes.Scene._paint_face(d, k, sex, 0, False, "flat", aged))) for aged in (False, True)]
            self.assertGreater(np.abs(faces[0].astype(int) - faces[1]).mean(), 5, sex)

    def test_mancano_le_voci_dei_personaggi(self):
        self.eleven()
        self.assertIsNone(voice.advice())
        del voice.VOICE["f"], voice.VOICE["m"]
        self.assertIn("una voce di donna e una voce di uomo", voice.advice())
        self.assertIn("[!!] Voce: Adriatico di ElevenLabs", credentials.doctor()[0], "gli altri format escono: è un avviso, non un blocco")
        with mock.patch("builtins.print"), self.assertRaisesRegex(voice.VoiceError, "manca la voce «f»"):
            factory.speak(c.load_scripts()["CR-001"], "A", "auto")

    def test_motore_che_si_blocca(self):
        class Broken(Tone):
            name = "rotto"

            def speak(self, text, role):
                raise OSError("servizio irraggiungibile")

        def speak(chosen: str, **engines):
            with mock.patch.dict(voice.ENGINES, engines, clear=True), mock.patch.dict(voice.VOICE, {"engine": chosen}), mock.patch("builtins.print"):
                return factory.speak(c.load_scripts()["QR-001"], "A", "auto")[2]

        info = speak("assente", rotto=Broken, prova=Tone)
        self.assertEqual((info["engine"], info["draft"]), ("prova", True), "manca la voce scelta: si vede il video con una di riserva, ma non esce")
        self.assertIn("servizio irraggiungibile", info["skipped"][0])
        self.assertFalse(speak("prova", rotto=Broken, prova=Tone)["draft"])
        with self.assertRaisesRegex(voice.VoiceError, "servizio irraggiungibile"):
            speak("rotto", rotto=Broken, prova=Tone)  # la voce scelta c'è ma si è fermata: si riprova, non si rimedia con un'altra

    def test_voce_registrata_vince(self):
        script = c.load_scripts()["QR-001"]
        texts = [b["voice"] for b in c.timeline(script, "A")]
        c.P.voice.mkdir(parents=True)
        engine = Tone()
        voice.write_wav(c.P.voice / "QR-001_hookA.wav", engine.speak(c.spoken(texts[0]), "n")[0])
        gap = np.zeros(voice.RATE // 4)
        voice.write_wav(c.P.voice / "QR-001_corpo.wav", np.concatenate([x for t in texts[1:] for x in (engine.speak(c.spoken(t), "n")[0], gap)]))
        beats, said, info = factory.speak(script, "A", "auto")
        self.assertEqual((info["engine"], info["synthetic"], len(said)), ("voce registrata", False, len(beats)))
        expected = [c.syllables(t) / 6.6 for t in texts]
        for speech, length in zip(said, expected):
            self.assertAlmostEqual(speech.seconds, length, delta=0.6)


class Captions(ToneSandbox):
    def test_parola_per_parola_in_tutti_gli_script(self):
        for sid, script in c.load_scripts().items():
            beats = self.beats(script)
            for beat in beats:
                self.assertEqual(" ".join(w["text"] for w in beat["words"]), " ".join(beat["voice"].split()), sid)
                for chunk in beat["chunks"]:
                    self.assertLessEqual(len(chunk["words"]), captions.MAX_WORDS)
                    self.assertTrue(len(chunk["text"]) <= captions.MAX_CHARS or len(chunk["words"]) == 1, chunk["text"])
                    self.assertLessEqual(chunk["end"], beat["end"] + 0.001)
                for a, b in zip(beat["chunks"], beat["chunks"][1:]):
                    self.assertEqual(a["end"], b["start"], "niente sfarfallio")
            for a, b in zip(beats, beats[1:]):
                self.assertEqual(a["end"], b["start"])

    def chunks(self, text: str) -> str:
        words = [SimpleNamespace(text=w, start=i * 0.3, end=i * 0.3 + 0.25) for i, w in enumerate(text.split())]
        return " | ".join(chunk["text"] for chunk in captions.chunk_words(words, len(words) * 0.3))

    def test_si_va_a_capo_dove_si_legge(self):
        """Pause rispettate, numeri con quello che contano, frazioni intere, nessuna particella appesa."""
        for text, wanted in {
            "Meno 48, meno 16. E lo chiamano tasso zero.": "MENO 48 | MENO 16 | E LO CHIAMANO | TASSO ZERO",
            "La metà sono gli assegni. Ma uno su tre ne prende più di uno.": "LA METÀ SONO | GLI ASSEGNI | MA UNO SU TRE | NE PRENDE | PIÙ DI UNO",
            "Tre matrimoni in due fanno 1.428 euro.": "TRE MATRIMONI | IN DUE FANNO | 1.428 EURO",
            "Se hai la partita IVA, non guadagni quello che fatturi.": "SE HAI | LA PARTITA IVA | NON GUADAGNI | QUELLO CHE FATTURI",
            "«Da oggi paghi 300 euro.» «Ma sono tuo figlio!»": "DA OGGI PAGHI | 300 EURO | MA SONO | TUO FIGLIO!",
            "Precipitevolissimevolmente": "PRECIPITEVOLISSIMEVOLMENTE",
        }.items():
            self.assertEqual(self.chunks(text), wanted)
        self.assertEqual(captions.chunk_words([], 1.0), [])

    def test_le_parole_non_si_attaccano(self):
        """La parola in corso cresce, ma se è lunga non arriva a toccare le vicine: mai «C'ÈSOPRATTUTTO»."""
        for sid in ("SM-018", "QR-014", "CR-001"):
            script = c.load_scripts()[sid]
            beats = safezone.rehearse(script, "A")
            scene = safezone.Measured(script, "A", beats)
            for chunk in (ch for b in beats for ch in b["chunks"] if len(ch["words"]) > 1):
                for word in chunk["words"]:
                    row = [box for box, _ in scene.boxes((word["start"] + word["until"]) / 2) if box[1] < scenes.CAPTION_Y < box[3]]
                    self.assertEqual(len(row), len(chunk["words"]), chunk["text"])
                    self.assertGreater(min(b[0] - a[2] for a, b in zip(row, row[1:])), 11, chunk["text"])

    def test_poche_particelle_appese_in_tutti_gli_script(self):
        ends = [chunk["words"][-1]["text"].lower() for script in c.load_scripts().values() for beat in self.beats(script) for chunk in beat["chunks"]]
        hanging = [word for word in ends if word in captions.LEANING]
        self.assertLess(len(hanging) / len(ends), 0.02, hanging)

    def test_mai_piu_di_4_secondi_uguali(self):
        for sid, script in c.load_scripts().items():
            for hook in c.HOOKS:
                beats = self.beats(script, hook)
                marks = scenes.cuts(beats) + [beats[-1]["end"]]
                self.assertLessEqual(max(b - a for a, b in zip(marks, marks[1:])), 4.0, (sid, hook))

    def test_srt(self):
        text = captions.srt(self.beats(c.load_scripts()["QR-001"]))
        blocks = text.strip().split("\n\n")
        self.assertEqual(len(blocks), len(c.timeline(c.load_scripts()["QR-001"], "A")))
        self.assertRegex(blocks[0], r"^1\n00:00:00,\d{3} --> 00:00:0\d,\d{3}\n")
        self.assertEqual(captions._stamp(3661.5), "01:01:01,500")


class EveryText:
    """Tutti i testi di tutti gli hook di un format: fuori dai comandi delle tre app, mai uno sull'altro, primo fotogramma già leggibile."""

    fmt = ""

    def test_zona_sicura_e_primo_fotogramma(self):
        for sid, script in c.load_scripts().items():
            for hook in c.HOOKS if script["format"] == self.fmt else ():
                self.assertEqual(safezone.check_script(script, hook), [], (sid, hook))
                seen = safezone.Measured(script, hook, safezone.rehearse(script, hook)).boxes(0.0)
                first = script["hooks"][hook]["screen"][0]
                self.assertGreater(max((box[3] - box[1] for box, text in seen if text == first), default=0), 55, (sid, hook, first))


class SafeZoneQR(EveryText, ToneSandbox):
    fmt = "QR"


class SafeZoneSM(EveryText, ToneSandbox):
    fmt = "SM"


class SafeZoneCR(EveryText, ToneSandbox):
    fmt = "CR"


class SafeZone(ToneSandbox):
    def test_il_controllo_vede_i_difetti(self):
        script = c.load_scripts()["QR-001"]
        with mock.patch.object(safezone, "safe_area", lambda platform="tutte": (60, 288, 700, 1360)):
            self.assertIn("a destra", " ".join(safezone.check_script(script)))
        with mock.patch.object(scenes, "CAPTION_Y", scenes.STAGE[0] + 112):
            self.assertIn("si sovrappone", " ".join(safezone.check_script(script)))

    def test_la_zona_libera_e_dentro_quella_di_ogni_app(self):
        left, top, right, bottom = safe_area()
        self.assertEqual((left, top, right, bottom), scenes.SAFE)
        for platform in c.PLATFORMS:
            x0, y0, x1, y1 = safe_area(platform)
            self.assertTrue(left >= x0 and top >= y0 and right <= x1 and bottom <= y1, platform)

    def test_due_righe_restano_due_righe(self):
        """Sotto il contatore ogni riga scritta nello script resta sulla sua: mai «NOZZE DI / OGGI NON SONO»."""
        for sid, script in c.load_scripts().items():
            beats = safezone.rehearse(script, "A")
            for beat, part in zip(beats[1:], script["body"]):
                if script["format"] != "CR" and len(part.get("screen", [])) == 2:
                    seen = [text for _, text in safezone.Measured(script, "A", beats).boxes(beat["end"] - 0.05)]
                    self.assertEqual([text for text in seen if text in part["screen"]], part["screen"], sid)

    def test_le_scritte_vanno_a_capo_dove_si_legge(self):
        face = scenes.font("big", 80)
        for rows in (("VUOLE", "LO SCONTO"), ("IL MUTUO", "O L'AFFITTO?"), ("3 FESTE L'ANNO,", "5 ANNI: 750 € IN MENO"), ("PER LA LEGGE,", "DI NORMA, È DI SARA"), ("LUI L'HA CHIESTO.", "TU NO")):
            text, room = " ".join(rows), max(face.getlength(row) for row in rows) + 4
            self.assertGreater(face.getlength(text), room)
            self.assertEqual(scenes.balance(text, face, int(room)), list(rows))
        self.assertEqual(scenes.balance("DALLA MADRE", face, 200), ["DALLA", "MADRE"], "se non c'è un punto migliore resta com'è")

    def test_i_titoli_entrano_dentro_lo_schermo(self):
        """Entrano più grandi e si assestano: nemmeno al primo istante una lettera esce dal bordo."""
        for sid, script in c.load_scripts().items():
            if script["format"] != "CR":
                beats = safezone.rehearse(script, "B")
                scene = safezone.Measured(script, "B", beats)
                for t in np.arange(0.42, 0.6, 1 / scenes.FPS):
                    self.assertTrue(all(box[0] >= 10 for box, _ in scene.boxes(t)), sid)

    def test_i_sondaggi_delle_storie_si_leggono(self):
        """Domande intere su tre righe: accenti, virgole e riquadri delle risposte non si toccano."""
        left, top, right, bottom = safe_area("storie")
        for sid, script in c.load_scripts().items():
            seen = []
            with mock.patch.object(stories.ImageDraw, "Draw", lambda img, *_, seen=seen: safezone.Ruler(img, seen)):
                stories.Card({"type": "poll", **script["poll"]}).frame(3.0)
            self.assertEqual(safezone.overlaps(seen), [], sid)
            self.assertTrue(all(box[0] >= left and box[1] >= top and box[2] <= right and box[3] <= bottom for box, _ in seen), sid)
            question = [box for box, _ in seen[1 : [text for _, text in seen].index("A")]]  # fra la pillola e la prima risposta
            self.assertTrue(370 < question[0][1] and question[-1][3] < 780, sid)

    def test_il_contatore_arriva_al_payoff(self):
        for sid, script in c.load_scripts().items():
            if script["format"] == "QR":
                beats = self.beats(script)
                scene = scenes.Scene(script, "A", beats)
                payoff = next(b for b in beats if b["role"] == "payoff")
                self.assertEqual(round(scene._value(payoff["start"] + 0.01)), script["data"]["end"], sid)
                self.assertEqual(scene._value(0), script["data"]["start"])


class Openings(ToneSandbox):
    """Le tre aperture con un'immagine tutta loro: ciò che si vede segue le parole."""

    def scene(self, sid: str, pattern: str, spoken: str, screen: list, **over):
        script = copy.deepcopy(c.load_scripts()[sid])
        script["hooks"]["A"] = {"pattern": pattern, "voice": spoken, "screen": screen, **over}
        beats = self.beats(script)
        return scenes.Scene(script, "A", beats), beats

    def test_conto_in_corso(self):
        drops = [b["amount"] for b in c.load_scripts()["QR-001"]["body"] if b["role"] == "drop"]
        scene, beats = self.scene("QR-001", "CONTO_IN_CORSO", f"Meno {-drops[0]}. Meno {-drops[1]}. Già spesi.", ["GIÀ SPESI"])
        full, words = scene.script["data"]["start"], beats[0]["words"]
        self.assertEqual([round(scene._value(t)) for t in (0.0, words[2]["start"], beats[0]["end"] - 0.01)], [full, full + drops[0], full + drops[0] + drops[1]])
        self.assertEqual(scene._value(beats[1]["start"] + 0.5), full, "il conto vero riparte da capo")
        names = [name for second, name in sound.cues(beats, "QR") if second < beats[1]["start"] + 0.01]
        self.assertEqual((names.count("slide"), names.count("rewind")), (2, 1))

    def test_botta_e_risposta(self):
        said = []
        with mock.patch.object(voice, "synth", side_effect=lambda engine, text, role, *near, real=voice.synth: said.append((text, role)) or real(engine, text, role, *near)):
            scene, beats = self.scene("CR-001", "CONFLITTO_DIRETTO", "«Hai mangiato due pizze.» «E allora?»", ["«DUE PIZZE»", "«E ALLORA?»"])
        cast = scene.script["cast"]
        self.assertEqual(said[:2], [("«Hai mangiato due pizze.»", cast["a"]["voice"]), ("«E allora?»", cast["b"]["voice"])])
        answer = scenes.reply_at(beats[0])
        self.assertEqual(answer, beats[0]["words"][4]["start"])
        measured = safezone.Measured(scene.script, "A", beats)
        shown = [{text for _, text in measured.boxes(t)} for t in (answer - 0.1, answer + 0.3)]
        self.assertEqual(["«E ALLORA?»" in texts for texts in shown], [False, True], "la risposta si legge quando si sente")

    def test_la_domanda_finale_tocca_a_chi_guarda(self):
        """Durante la domanda l'etichetta della serie diventa «Tocca a te»; negli ultimi istanti torna com'era, per il loop."""
        for sid in ("QR-001", "SM-001", "CR-001"):
            script = c.load_scripts()[sid]
            beats = self.beats(script)
            scene, ask = scenes.Scene(script, "A", beats), beats[-1]
            tag = (scenes.LEFT + 12, scenes.HEADER_Y - 24, scenes.LEFT + 150, scenes.HEADER_Y + 18)
            before, during, last = (np.asarray(scene.frame(t).crop(tag)) for t in (0.5, ask["start"] + 0.5, scene.total - 0.1))
            self.assertTrue(np.array_equal(before, last), sid)
            self.assertFalse(np.array_equal(before, during), sid)

    def test_frase_fatta_barrata(self):
        scene, _ = self.scene("SM-001", "SMENTITA", "«Uno su due ce la fa.» Non è così.", ["«UNO SU DUE»", "NON È COSÌ"])
        red = [int((np.abs(np.asarray(scene.frame(t).crop((0, scenes.STAGE[0], 1080, scene.DOTS_TOP - 14)), dtype=int) - scenes.LOSS).sum(axis=2) < 30).sum()) for t in (0.3, 1.2)]
        self.assertLess(red[0], 50)
        self.assertGreater(red[1], 5000)

    def test_puntini_dal_primo_fotogramma(self):
        first = c.load_scripts()["SM-001"]["body"][0]["remain"]
        still, beats = self.scene("SM-001", "NUMERO_SHOCK", "Mille persone. Guardane una.", ["1.000 PERSONE"])
        self.assertEqual(still._lit(beats[0]["end"] - 0.01), 1000)
        target = min(first, 1000) - 100
        script = still.script
        script["hooks"]["A"]["remain"] = script["body"][0]["remain"] = target
        beats = self.beats(script)
        moving = scenes.Scene(script, "A", beats)
        self.assertEqual((moving._lit(0.0), round(moving._lit(beats[0]["end"] - 0.01))), (1000, target))
        self.assertLess(moving._lit(0.3), 1000)
        self.assertIn((0.0, "crackle"), sound.cues(beats, "SM"))


    def test_il_caso_si_racconta_prima_del_numero(self):
        """Il video che conta i commenti: prima il dilemma in grande, il 1.000 solo quando si parla dei puntini."""
        script = followups.count_script("SM-024", c.load_scripts()["CR-001"], {"a": 118, "b": 160, "altro": 34}, "https://x.invalid", "2027-01-12")
        view = safezone.Measured(script, "A", safezone.rehearse(script, "A"))
        texts = lambda beat: [text for _, text in view.boxes(beat["end"] - 0.05)]  # noqa: E731
        case, sides, dots = view.beats[1:4]
        self.assertTrue({"PRENDONO CASA INSIEME", "AFFITTO: 1.000 € AL MESE"} <= set(texts(case)), texts(case))
        self.assertIn("«METÀ E METÀ»", texts(sides))
        for beat, counted in ((case, False), (sides, False), (dots, True)):
            self.assertEqual("0" in texts(beat), counted, "il contatore si disegna una cifra per volta")
        for hook in c.HOOKS:
            self.assertEqual(safezone.check_script(script, hook), [])


class Stock(ToneSandbox):
    def setUp(self):
        super().setUp()
        self.api = FakeApi()
        self.addCleanup(self.api.close)
        for name, path in (("PEXELS", "/pexels"), ("PIXABAY", "/pixabay")):
            patch = mock.patch.object(stock, name, self.api.url + path)
            patch.start()
            self.addCleanup(patch.stop)
        self.api.on("GET", "/clip/\\w+", {"clip": "finta"})

    def files(self, *sizes):
        return [{"width": w, "height": h, "link": f"{self.api.url}/clip/{w}x{h}"} for w, h in sizes]

    def test_senza_chiavi_nessuna_richiesta(self):
        self.assertIsNone(stock.find_clip("milan tram"))
        self.assertEqual(self.api.seen, [])

    def test_pexels_sceglie_la_clip_verticale_giusta_e_la_scarica_una_volta(self):
        os.environ["PEXELS_API_KEY"] = "pexels-key-0001"
        videos = [
            {"id": 1, "duration": 2, "url": "u1", "user": {"name": "a"}, "video_files": self.files((1080, 1920))},
            {"id": 2, "duration": 9, "url": "u2", "user": {"name": "b"}, "video_files": self.files((3840, 2160), (720, 1100))},
            {"id": 3, "duration": 9, "url": "https://www.pexels.com/video/3/", "user": {"name": "Ada"}, "video_files": self.files((720, 1280), (1080, 1920), (2160, 3840))},
        ]
        self.api.on("GET", "/pexels/videos/search", {"videos": videos})
        clip = stock.find_clip("milan tram")
        self.assertEqual((clip["id"], clip["url"].rsplit("/", 1)[1], clip["author"]), (3, "1080x1920", "Ada"))
        request = self.api.calls("GET", "/pexels/videos/search")[0]
        self.assertEqual((request.headers["Authorization"], request.query["orientation"], request.query["query"]), ("pexels-key-0001", "portrait", "milan tram"))
        stock.find_clip("milan tram")
        self.assertEqual(len(self.api.calls("GET", "/clip/1080x1920")), 1)

    def test_se_pexels_non_va_si_prova_pixabay(self):
        os.environ.update(PEXELS_API_KEY="pexels-key-0001", PIXABAY_API_KEY="pixabay-key-01")
        self.api.on("GET", "/pexels/videos/search", (429, {"error": "troppe richieste"}))
        self.api.on("GET", "/pixabay/videos/", {"hits": [{"id": 5, "duration": 8, "pageURL": "https://pixabay.com/videos/id-5/", "user": "Bo", "videos": {"large": {"url": ""}, "medium": {"url": f"{self.api.url}/clip/medio"}}}]})
        with mock.patch("builtins.print"):
            self.assertEqual(stock.find_clip("gym")["provider"], "Pixabay")

    def test_ogni_script_ha_parole_di_ricerca_e_la_fonte_va_nei_testi(self):
        for sid, script in c.load_scripts().items():
            self.assertRegex(script["stock_query"], r"^[a-z ]{8,50}$", sid)
            credited = factory.with_credit(script["platforms"], {"author": "Ada", "provider": "Pexels", "page": "https://www.pexels.com/video/3/"})
            rep = validate.Report()
            for platform in validate.script_platforms(script):
                validate.check_copy({"platforms": credited}, platform, rep)
            self.assertEqual(rep.errors, [], sid)
            if "youtube" in credited:
                self.assertIn("Clip: Ada / Pexels https://www.pexels.com/video/3/", credited["youtube"]["description"])
                self.assertNotIn("Pexels", script["platforms"]["youtube"]["description"])

    def test_clip_corta_ripetuta_e_scurita(self):
        clip = self.root / "clip.mp4"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "color=white:s=360x640:r=30:d=0.4", "-c:v", "libx264", "-preset", "ultrafast", str(clip)], check=True)
        found = stock.Broll.extract(str(clip), str(self.root / "frames"), 1.0, 30)
        self.assertEqual(found.count, 30)
        frame = np.asarray(found.frame(29))
        self.assertEqual(frame.shape, (1920, 1080, 3))
        self.assertLess(frame.mean(), 115, "il bianco diventa abbastanza scuro da leggerci sopra")
        self.assertIsNone(found.frame(30))


class ShortScript(ToneSandbox):
    """Un copione corto, per non montare 25 secondi a ogni prova."""

    def short_script(self) -> dict:
        script = copy.deepcopy(c.load_scripts()["QR-001"])
        drops = [b for b in script["body"] if b["role"] == "drop"][:2]
        script["body"] = [script["body"][0], *drops]
        script["data"]["end"] = script["data"]["start"] + sum(b["amount"] for b in drops)
        return script


class RealRender(ShortScript):
    def test_da_script_a_file_pubblicabile(self):
        script = self.short_script()
        with mock.patch.object(validate, "check_script", return_value=validate.Report()):
            meta = factory.build(script, "A", use_stock=False)
        folder = factory.folder("QR-001", "A")
        self.assertEqual({p.name for p in folder.iterdir()}, {"video.mp4", "cover.jpg", "captions.srt", "metadata.json"})
        info = meta["file"]
        self.assertEqual((info["width"], info["height"], info["fps"], info["video_codec"], info["pixel_format"], info["audio_codec"]), (1080, 1920, 30.0, "h264", "yuv420p", "aac"))
        self.assertEqual((meta["publishable"], meta["blockers"], info["errors"]), (True, [], []))
        self.assertAlmostEqual(meta["loudness"]["lufs"], -14, delta=1.0)
        self.assertLess(meta["loudness"]["true_peak_db"], -0.5)
        self.assertAlmostEqual(info["duration_s"], meta["beats"][-1]["end"], delta=0.1)
        self.assertTrue(meta["ai_generated"])
        self.assertEqual(qa.sha256(folder / "video.mp4"), info["sha256"])
        self.assertTrue(factory.is_current(script, "A"))
        changed = copy.deepcopy(script)
        changed["payoff"]["voice"] += " Davvero."
        self.assertFalse(factory.is_current(changed, "A"), "script cambiato: il video va rifatto")


class Render(ShortScript):
    def test_voce_di_prova_non_pubblicabile(self):
        with mock.patch.object(Tone, "draft", True), mock.patch.object(validate, "check_script", return_value=validate.Report()), mock.patch.object(factory, "encode", self.fake_encode):
            meta = factory.build(self.short_script(), "A", use_stock=False)
        self.assertFalse(meta["publishable"])
        self.assertIn("voce di riserva (prova)", " ".join(meta["blockers"]))
        self.assertIsNone(meta["test"], "la prima settimana è il confronto: niente da applicare")

    def test_la_prova_della_settimana_si_ricontrolla_sul_video(self):
        script = copy.deepcopy(c.load_scripts()["QR-010"])
        script["body"][1]["voice"] = "Contributi Inps, che ti piaccia o no: 407."
        for sid, change, said in (("QR-010", script, "prova T-QR-2 NON applicata: drop: dura"), ("QR-006", None, "prova T-QR-2 applicata")):
            with mock.patch.object(factory, "encode", self.fake_encode):
                meta = factory.build(change or c.load_scripts()[sid], "B", use_stock=False)
            self.assertIn(said, factory.describe(meta))

    def test_una_voce_lenta_fa_scattare_l_avviso_sull_apertura(self):
        with mock.patch.object(Tone, "pace", 4.0), mock.patch.multiple(voice, SLOWEST=4.0, FASTEST=4.5), mock.patch.object(factory, "encode", self.fake_encode):
            slow = factory.build(c.load_scripts()["QR-006"], "B", use_stock=False)
        self.assertTrue(slow["publishable"], "è un avviso, non un blocco")
        self.assertRegex(factory.describe(slow), r"Attenzione: apertura di \d,\d s, massimo 4,0")

    @staticmethod
    def fake_encode(make, args, total, fps, audio, out):
        """Un file vero ma senza le nostre immagini: un secondo di monoscopio ripetuto, con la voce del video."""
        second = out.with_name("secondo.mp4")
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "testsrc2=s=1080x1920:r=30:d=1", "-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p", str(second)], check=True)
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-stream_loop", "-1", "-i", str(second), "-i", str(audio), "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-t", f"{total:.2f}", str(out)], check=True)

    def test_script_non_valido_non_si_produce(self):
        script = copy.deepcopy(c.load_scripts()["QR-001"])
        script["body"][1]["amount"] = -1
        with self.assertRaisesRegex(ValueError, "non valido"):
            factory.build(script, "A")
        self.assertFalse(factory.folder("QR-001", "A").exists())


class Quality(Sandbox):
    def clip(self, video: str, audio: str = "sine=f=300:d=6", *extra) -> dict:
        path = self.root / "prova.mp4"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", video, "-f", "lavfi", "-i", audio, "-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p", "-c:a", "aac", "-shortest", *extra, str(path)], check=True)
        return qa.check(path, "QR")

    def test_difetti_trovati(self):
        cases = (
            ("testsrc2=s=720x1280:r=30:d=6", "sine=f=300:d=6", "risoluzione 720x1280"),
            ("color=gray:s=1080x1920:r=30:d=6", "sine=f=300:d=6", "immagine ferma"),
            ("testsrc2=s=1080x1920:r=30:d=6", "anullsrc=d=6", "silenzio di"),
            ("testsrc2=s=1080x1920:r=15:d=6", "sine=f=300:d=6", "servono 30-60"),
        )
        for video, audio, expected in cases:
            self.assertIn(expected, " | ".join(self.clip(video, audio)["errors"]))


class Sounds(unittest.TestCase):
    def test_un_suono_per_ogni_taglio(self):
        script = c.load_scripts()["QR-001"]
        beats = c.timeline(script, "A")
        cuts = scenes.cuts(beats)
        found = [round(second, 2) for second, _ in sound.cues(beats, "QR", cuts)]
        for cut in cuts:
            self.assertTrue(any(abs(cut - second) <= 0.2 for second in found), cut)
        for name in {name for _, name in sound.cues(beats, "QR", cuts)}:
            self.assertLessEqual(np.max(np.abs(sound.effect(name))), 0.61)

