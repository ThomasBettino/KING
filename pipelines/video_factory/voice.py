"""Voce narrante: motori, taglio dei silenzi, tempi parola per parola.

Ogni beat è un file audio a sé: la durata del montaggio la decide la voce, quindi
immagini e parole non possono andare fuori sincrono.
"""
from __future__ import annotations

import base64
import hashlib
import json
import os
import re
import shutil
import subprocess
import tempfile
import time
import urllib.error
import urllib.request
import wave
from dataclasses import dataclass, field, replace
from pathlib import Path

import numpy as np

from pipelines import common as c
from pipelines.video_factory.presets import AUDIO, RHYTHM, VOICE
from pipelines.video_factory.qa import sha256

RATE = 48000
MAX_PAUSE, KEEP_PAUSE = AUDIO["max_pause_s"], AUDIO["keep_pause_s"]  # le pause interne più lunghe della prima si accorciano alla seconda
SLOWEST, FASTEST = AUDIO["syllables_per_s"]  # sillabe al secondo, pause escluse: ogni frase fuori da qui si accelera o si rallenta
MIN_TEMPO, MAX_TEMPO = AUDIO["tempo"]  # mai più di così: oltre si sente
REPLY_GAP = RHYTHM["reply_gap_s"]  # fra due battute di voci diverse
AGED_PITCH = 0.9  # quanto si abbassa il tono di un personaggio anziano


@dataclass
class Word:
    text: str
    start: float
    end: float


@dataclass
class Speech:
    samples: np.ndarray
    words: list = field(default_factory=list)
    timing: str = "stimati"  # motore | whisper | stimati
    cut: float = 0.0  # secondi di silenzio tolti

    @property
    def seconds(self) -> float:
        return len(self.samples) / RATE


class VoiceError(RuntimeError):
    pass


# --- audio di base ------------------------------------------------------------

def ffmpeg_pcm(source, filters: str | None = None) -> np.ndarray:
    """Decodifica qualunque audio (file o byte) in mono float32 a 48 kHz."""
    cmd = ["ffmpeg", "-v", "error", "-i", "pipe:0" if isinstance(source, bytes) else str(source)]
    if filters:
        cmd += ["-af", filters]
    cmd += ["-ac", "1", "-ar", str(RATE), "-f", "f32le", "pipe:1"]
    run = subprocess.run(cmd, input=source if isinstance(source, bytes) else None, capture_output=True)
    if run.returncode or not run.stdout:
        raise VoiceError(f"ffmpeg non legge l'audio: {run.stderr.decode(errors='replace')[:200]}")
    return np.frombuffer(run.stdout, dtype="<f4").copy()


def write_wav(path, samples: np.ndarray) -> None:
    data = (np.clip(samples, -1, 1) * 32767).astype("<i2")
    with wave.open(str(path), "wb") as fh:
        fh.setnchannels(1 if data.ndim == 1 else data.shape[1])
        fh.setsampwidth(2)
        fh.setframerate(RATE)
        fh.writeframes(data.tobytes())


def _wav_bytes(samples: np.ndarray) -> bytes:
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "a.wav"
        write_wav(path, samples)
        return path.read_bytes()


def stretch(samples: np.ndarray, tempo: float = 1.0, pitch: float = 1.0) -> np.ndarray:
    """Cambia velocità senza cambiare tono (tempo) e tono senza cambiare durata (pitch)."""
    filters = []
    if abs(pitch - 1) > 0.01:
        filters += [f"asetrate={int(RATE * pitch)}", f"aresample={RATE}"]
        tempo /= pitch
    if abs(tempo - 1) > 0.01:
        filters.append(f"atempo={tempo:.4f}")
    return ffmpeg_pcm(_wav_bytes(samples), ",".join(filters)) if filters else samples


# --- parole -------------------------------------------------------------------

def tokens(text: str) -> list:
    """(come si scrive, come si legge) per ogni parola: '8.065' / 'ottomilasessantacinque'."""
    return [(tok, c.spoken(tok)) for tok in text.split()]


def _norm(text: str) -> str:
    return re.sub(r"[^a-z0-9]", "", text.lower().translate(str.maketrans("àèéìòóù", "aeeioou")))


def map_events(text: str, events: list) -> list:
    """Riporta i tempi del motore (parole lette) sulle parole scritte."""
    chars, spans = 0, []
    for shown, read in tokens(text):
        size = len(_norm(read))
        if size:
            spans.append((shown, chars, chars + size))
            chars += size
        elif spans:  # punteggiatura isolata
            spans[-1] = (spans[-1][0] + " " + shown, spans[-1][1], spans[-1][2])
    timeline, pos = [], 0
    for heard, start, end in events:
        size = len(_norm(heard))
        if size:
            timeline.append((pos, pos + size, start, end))
            pos += size
    if not timeline or abs(pos - chars) > max(3, chars * 0.1):
        return []

    def at(char: float) -> float:
        for a, b, start, end in timeline:
            if char <= b:
                return start + (end - start) * max(0.0, char - a) / (b - a)
        return timeline[-1][3]

    scale = pos / chars
    return [Word(shown, at(a * scale + 0.01), at(b * scale)) for shown, a, b in spans]


def _voiced_mask(samples: np.ndarray, hop: int) -> np.ndarray:
    usable = len(samples) // hop * hop
    if not usable:
        return np.zeros(0, dtype=bool)
    rms = np.sqrt(np.mean(samples[:usable].reshape(-1, hop) ** 2, axis=1))
    return rms > max(rms.max() * 0.02, 1e-4)


def estimate_words(text: str, samples: np.ndarray) -> list:
    """Senza tempi dal motore: sillabe distribuite solo sui tratti con voce."""
    hop = RATE // 100
    mask = _voiced_mask(samples, hop)
    voiced = np.flatnonzero(mask)
    items = tokens(text)
    if not len(voiced) or not items:
        return []
    weights = np.array([c.syllables(read) + (0.6 if re.search(r"[.,:;?!]$", shown) else 0.0) for shown, read in items], dtype=float)
    edges = np.concatenate([[0.0], np.cumsum(weights) / weights.sum()])
    words = []
    for i, (shown, _) in enumerate(items):
        a = voiced[min(int(edges[i] * len(voiced)), len(voiced) - 1)]
        b = voiced[min(max(int(edges[i + 1] * len(voiced)) - 1, 0), len(voiced) - 1)]
        words.append(Word(shown, a / 100, (b + 1) / 100))
    return words


_WHISPER = {}


def whisper_words(text: str, samples: np.ndarray) -> list:
    """Allinea con faster-whisper se è installato e WHISPER_MODEL è impostato."""
    name = os.environ.get("WHISPER_MODEL")
    if not name:
        return []
    if name not in _WHISPER:
        try:
            from faster_whisper import WhisperModel

            _WHISPER[name] = WhisperModel(name, device="cpu", compute_type="int8")
        except Exception as exc:  # pacchetto assente o modello non scaricabile
            print(f"  faster-whisper non disponibile ({type(exc).__name__}): tempi stimati dalle sillabe")
            _WHISPER[name] = None
    model = _WHISPER[name]
    if model is None:
        return []
    audio = ffmpeg_pcm(_wav_bytes(samples), "aresample=16000")[:: RATE // 16000]
    segments, _ = model.transcribe(audio.astype(np.float32), language="it", word_timestamps=True, initial_prompt=text)
    events = [(w.word, w.start, w.end) for seg in segments for w in seg.words]
    # Whisper può scrivere 'ottomila' in cifre: si confronta tutto in lettere
    return map_events(text, [(c.spoken(word), a, b) for word, a, b in events])


def trim_silence(speech: Speech) -> Speech:
    """Toglie silenzio in testa e in coda e accorcia le pause lunghe, spostando le parole."""
    hop = RATE // 100
    mask = _voiced_mask(speech.samples, hop)
    voiced = np.flatnonzero(mask)
    if not len(voiced):
        raise VoiceError("il motore ha prodotto solo silenzio")
    first, last = max(voiced[0] - 3, 0), min(voiced[-1] + 6, len(mask) - 1)
    keep = np.zeros(len(mask), dtype=bool)
    keep[first : last + 1] = True
    gap_start = None
    for i in range(first, last + 1):
        if not mask[i]:
            gap_start = i if gap_start is None else gap_start
        elif gap_start is not None:
            if (i - gap_start) / 100 > MAX_PAUSE:
                spare = int(KEEP_PAUSE * 100) // 2
                keep[gap_start + spare : i - spare] = False
            gap_start = None
    kept = np.cumsum(keep) / 100

    def move(second: float) -> float:
        return float(kept[min(int(second * 100), len(kept) - 1)])

    samples = speech.samples[: len(mask) * hop].reshape(-1, hop)[keep].reshape(-1)
    fade = min(240, len(samples) // 4)
    samples = samples.copy()
    samples[:fade] *= np.linspace(0, 1, fade)
    samples[-fade:] *= np.linspace(1, 0, fade)
    words = [Word(w.text, move(w.start), max(move(w.end), move(w.start) + 0.05)) for w in speech.words]
    return Speech(samples, words, speech.timing, speech.seconds - len(samples) / RATE)


# --- motori -------------------------------------------------------------------

def _post(url: str, headers: dict, payload: dict | None = None) -> bytes:
    """Senza payload è una lettura."""
    req = urllib.request.Request(url, None if payload is None else json.dumps(payload).encode(), {"Content-Type": "application/json", **headers})
    with urllib.request.urlopen(req, timeout=60) as resp:
        return resp.read()


class Engine:
    """role: 'n' narratore, 'f' voce femminile, 'm' voce maschile."""

    name = ""
    draft = False  # True: solo per prove, la coda non pubblica
    commercial = True  # False: nessun permesso scritto per l'uso commerciale
    licence = ""
    voices: dict = {}
    around = False  # True: speak riceve anche la frase prima e quella dopo, e l'intonazione non riparte da capo

    def available(self) -> str | None:
        """None se si può usare, altrimenti il motivo."""
        return None

    def settings(self, role: str) -> str:
        """Tutto ciò che cambia il suono, oltre al testo: se cambia, la frase va riletta."""
        return str(self.voices.get(role))

    def speak(self, text: str, role: str) -> tuple:
        """Restituisce (campioni a 48 kHz, eventi [(parola, inizio, fine)])."""
        raise NotImplementedError


class ElevenLabs(Engine):
    """Le voci e il modello si scelgono in growth/library/presets.json. Si paga a carattere: una frase già letta non si ripaga."""

    name = "elevenlabs"
    licence = "Uso commerciale solo con piano a pagamento ElevenLabs"
    around = True
    host = "https://api.elevenlabs.io"
    hints = (  # dal codice d'errore a che cosa fare
        ("permissions", "alla chiave manca un permesso: su ElevenLabs, API Keys, menu «…» accanto alla chiave, Edit, accendi Text to Speech"),
        ("api_key", "la chiave ELEVENLABS_API_KEY non è valida"),
        ("quota", "crediti finiti: si rinnovano ogni mese, oppure serve un piano più grande"),
        ("voice_not_found", "la voce non c'è più: scegline un'altra in growth/library/presets.json"),
        ("paid_plan|payment|subscription|unusual_activity", "le voci della libreria chiedono un piano a pagamento"),
        ("concurrent|busy|rate_limit", "ElevenLabs è occupato: riprova fra qualche minuto"),
    )
    pauses = (2, 5, 15)  # secondi fra un tentativo e l'altro, se il servizio è occupato

    def __init__(self):
        self.voices = {role: VOICE[role]["id"] for role in "nfm" if role in VOICE}

    def available(self):
        return None if os.environ.get("ELEVENLABS_API_KEY") else "manca ELEVENLABS_API_KEY"

    def settings(self, role):
        return json.dumps([self.voices.get(role), VOICE["model"], VOICE.get(role, {}).get("settings")], sort_keys=True)

    def ask(self, path: str, payload: dict | None = None) -> dict:
        for pause in (*self.pauses, None):
            try:
                return json.loads(_post(self.host + path, {"xi-api-key": os.environ["ELEVENLABS_API_KEY"]}, payload))
            except urllib.error.HTTPError as exc:
                if pause is None or exc.code not in (409, 429, 500, 502, 503, 504):
                    raise VoiceError(self.refusal(exc)) from exc
                time.sleep(pause)
        raise AssertionError("l'ultimo giro finisce sempre con una risposta o un errore")

    def refusal(self, exc: urllib.error.HTTPError) -> str:
        """Che cosa fare. Si guardano i codici e non la frase: «subscription», per esempio, c'è anche dove il piano non c'entra."""
        body = exc.read().decode(errors="replace")
        try:
            detail = json.loads(body)["detail"]
            codes = " ".join(str(detail.get(name)) for name in ("status", "code", "type"))
        except (ValueError, KeyError, TypeError, AttributeError):
            codes = ""
        return next((text for code, text in self.hints if re.search(code, codes)), f"errore {exc.code}: {body[:160]}")

    def check(self) -> str:
        """Una prova vera: legge una parola, che costa un paio di crediti, e dice quanti ne restano se la chiave li può vedere."""
        self.speak("Prova.", "n")
        try:
            plan = self.ask("/v1/user/subscription")
        except VoiceError:
            return "funziona. Per vedere qui i crediti rimasti, accendi alla chiave il permesso User"
        return f"funziona, piano {plan['tier']}, crediti rimasti {c.num_it(plan['character_limit'] - plan['character_count'])} su {c.num_it(plan['character_limit'])}"

    def speak(self, text, role, before="", after=""):
        if role not in self.voices:
            raise VoiceError(f"manca la voce «{role}» in growth/library/presets.json")
        payload = {"text": text, "model_id": VOICE["model"], "seed": 1}
        payload.update({k: v for k, v in (("voice_settings", VOICE[role].get("settings")), ("previous_text", before), ("next_text", after)) if v})
        data = self.ask(f"/v1/text-to-speech/{self.voices[role]}/with-timestamps?output_format=mp3_44100_128", payload)
        align, events, word, begin = data.get("alignment") or data.get("normalized_alignment") or {}, [], "", 0.0
        for ch, start, end in zip(*(align.get(name, ()) for name in ("characters", "character_start_times_seconds", "character_end_times_seconds"))):
            if ch.isspace():
                if word:
                    events.append((word, begin, end))
                word = ""
            else:
                begin = begin if word else start
                word += ch
                last = end
        if word:
            events.append((word, begin, last))
        return ffmpeg_pcm(base64.b64decode(data["audio_base64"])), events


class OpenAI(Engine):
    name = "openai"
    licence = "Uso commerciale ammesso dai termini API OpenAI; va dichiarato che la voce è sintetica"
    voices = {"n": "ash", "f": "coral", "m": "onyx"}

    def available(self):
        return None if os.environ.get("OPENAI_API_KEY") else "manca OPENAI_API_KEY"

    def speak(self, text, role):
        payload = {
            "model": os.environ.get("OPENAI_TTS_MODEL", "gpt-4o-mini-tts"),
            "voice": self.voices[role],
            "input": text,
            "instructions": "Italiano parlato, ritmo veloce e deciso da video breve, senza enfasi pubblicitaria.",
            "response_format": "wav",
        }
        return ffmpeg_pcm(_post("https://api.openai.com/v1/audio/speech", {"Authorization": f"Bearer {os.environ['OPENAI_API_KEY']}"}, payload)), []


class Edge(Engine):
    name = "edge"
    commercial = False
    licence = "Libreria non ufficiale sul servizio di Microsoft Edge: nessun permesso scritto per l'uso commerciale"
    voices = {"n": "it-IT-GiuseppeMultilingualNeural", "f": "it-IT-IsabellaNeural", "m": "it-IT-DiegoNeural"}

    def __init__(self):
        self.voices = {k: os.environ.get(f"EDGE_VOICE_{k.upper()}", v) for k, v in self.voices.items()}

    def available(self):
        try:
            import edge_tts  # noqa: F401
        except ImportError:
            return "pacchetto edge-tts non installato"
        return None

    def settings(self, role):
        return f"{self.voices.get(role)}|{os.environ.get('EDGE_RATE', '')}"

    def speak(self, text, role):
        import edge_tts

        audio, events = b"", []
        talk = edge_tts.Communicate(text, self.voices[role], rate=os.environ.get("EDGE_RATE", "+10%"), boundary="WordBoundary", proxy=os.environ.get("HTTPS_PROXY"))
        for chunk in talk.stream_sync():
            if chunk["type"] == "audio":
                audio += chunk["data"]
            elif chunk["type"] == "WordBoundary":
                start = chunk["offset"] / 1e7
                events.append((chunk["text"], start, start + chunk["duration"] / 1e7))
        return ffmpeg_pcm(audio), events


class Kokoro(Engine):
    """Locale e gratuito: python3 -m pipelines.video_factory --scarica-voce."""

    name = "kokoro"
    licence = "Kokoro-82M, pesi Apache 2.0: uso commerciale ammesso"
    voices = {"n": "im_nicola", "f": "if_sara", "m": "im_nicola"}
    pitch = {"m": 0.88}  # una sola voce maschile italiana: più grave quando non è il narratore
    source = "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.1/"
    files = {  # impronte dei file provati: questa versione dà anche la durata dei fonemi
        "kokoro-v1.0.onnx": "beb0d1848dee9a49da392cc3df26958d46cfa35d321edf434f52949153f0df3a",
        "voices-v1.0.bin": "bca610b8308e8d99f32e6fe4197e7ec01679264efed0cac9140fe9c29f1fbf7d",
    }
    _model = None

    def __init__(self):
        self.folder = Path(os.environ.get("KOKORO_DIR") or Path.home() / ".cache" / "kokoro")
        self.model, self.styles = (self.folder / name for name in self.files)

    @staticmethod
    def no_package():
        try:
            import kokoro_onnx  # noqa: F401
        except ImportError:
            return "manca il pacchetto kokoro-onnx: pip install -r pipelines/requirements.txt, con Python 3.10 o più recente"
        return None

    def available(self):
        return self.no_package() or (None if self.model.exists() and self.styles.exists() else f"modello assente in {self.folder}")

    def download(self, say=print) -> None:
        """Una volta sola, 350 MB. Un file incompleto o diverso da quello provato non viene tenuto."""
        self.folder.mkdir(parents=True, exist_ok=True)
        for name, expected in self.files.items():
            target, part = self.folder / name, self.folder / f"{name}.part"
            if target.exists() and sha256(target) == expected:
                say(f"  {name}: già presente")
                continue
            with urllib.request.urlopen(self.source + name, timeout=60) as resp, open(part, "wb") as fh:
                shutil.copyfileobj(resp, fh, 1 << 20)
            if sha256(part) != expected:
                part.unlink()
                raise VoiceError(f"{name}: impronta diversa da quella attesa, file scartato")
            os.replace(part, target)
            say(f"  {name}: scaricato in {self.folder}")

    def speak(self, text, role):
        import kokoro_onnx

        if Kokoro._model is None:
            Kokoro._model = kokoro_onnx.Kokoro(str(self.model), str(self.styles))
        samples, rate, phonemes = Kokoro._model.create_timed(text, voice=self.voices[role], speed=1.05, lang="it")
        return stretch(ffmpeg_pcm(_wav_at(samples, rate)), pitch=self.pitch.get(role, 1.0)), word_events(text, phonemes)


def word_events(text: str, phonemes: list) -> list:
    """Dai tempi dei fonemi a quelli delle parole: uno spazio separa due parole.
    Se i conti non tornano (parole fuse dal fonetizzatore) restituisce [], e i tempi si stimano."""
    groups, open_group = [], False
    for p in phonemes:
        if not p.phoneme.isalpha():  # spazi e punteggiatura
            open_group = open_group and not p.phoneme.isspace()
            continue
        if open_group:
            groups[-1][1] = p.end
        else:
            groups.append([p.start, p.end])
            open_group = True
    words = [w for w in text.split() if _norm(w)]
    return [(w, a, b) for w, (a, b) in zip(words, groups)] if len(words) == len(groups) else []



class Pico(Engine):
    """Voce di sistema (apt install libttspico-utils): serve solo a provare la pipeline."""

    name = "pico"
    draft = True
    licence = "SVOX Pico, Apache 2.0"
    voices = {"n": "it-IT", "f": "it-IT", "m": "it-IT"}
    pitch = {"n": 0.92, "f": 1.06, "m": 0.80}

    def available(self):
        return None if shutil.which("pico2wave") else "pico2wave non installato"

    def speak(self, text, role):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "p.wav"
            run = subprocess.run(["pico2wave", "-l", "it-IT", "-w", str(path), text], capture_output=True)
            if run.returncode or not path.exists():
                raise VoiceError(f"pico2wave: {run.stderr.decode(errors='replace')[:200]}")
            return stretch(ffmpeg_pcm(path), pitch=self.pitch[role]), []


def _wav_at(samples, rate: int) -> bytes:
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "a.wav"
        data = (np.clip(np.asarray(samples), -1, 1) * 32767).astype("<i2")
        with wave.open(str(path), "wb") as fh:
            fh.setnchannels(1)
            fh.setsampwidth(2)
            fh.setframerate(rate)
            fh.writeframes(data.tobytes())
        return path.read_bytes()


# Quella scelta è in presets.json; le altre, in quest'ordine, fanno da riserva.
ENGINES = {"elevenlabs": ElevenLabs, "openai": OpenAI, "kokoro": Kokoro, "edge": Edge, "pico": Pico}


def cache_dir() -> Path:
    return c.P.media / ".cache"


def candidates(wanted: str = "auto") -> list:
    """La voce scelta. Se non si può usare, quelle di riserva in ordine di preferenza."""
    if wanted != "auto":
        if wanted not in ENGINES:
            raise VoiceError(f"motore {wanted} sconosciuto: {', '.join(ENGINES)}")
        engine = ENGINES[wanted]()
        reason = engine.available()
        if reason:
            raise VoiceError(f"motore {wanted}: {reason}")
        return [engine]
    usable = [e for e in (cls() for cls in ENGINES.values()) if e.available() is None]
    return [e for e in usable if not reserve(e)] or usable


def label() -> str:
    """La voce scelta, con il suo nome."""
    name = VOICE.get("n", {}).get("name")
    return f"{name} di ElevenLabs" if VOICE["engine"] == "elevenlabs" else VOICE["engine"]


def reserve(engine: Engine) -> bool:
    """Una voce diversa da quella scelta serve a vedere il video, non a pubblicarlo."""
    return engine.draft or engine.name != VOICE["engine"]


def publishable() -> bool:
    """La voce scelta si può usare?"""
    return any(not reserve(engine) for engine in candidates())


def advice() -> str | None:
    """Che cosa fare quando la voce scelta non si può usare, o non basta per tutti i video."""
    chosen = ENGINES.get(VOICE["engine"])
    if publishable():
        lost = [f"una voce di {who}" for role, who in (("f", "donna"), ("m", "uomo")) if role not in chosen().voices]
        return f"Per i due personaggi di «Chi ha ragione?» manca {' e '.join(lost)}: si scelgono in growth/library/presets.json. Gli altri video escono" if lost else None
    reason = (chosen().available() or "serve solo per le prove") if chosen else "non esiste"
    steps = {
        "elevenlabs": "La chiave si crea su elevenlabs.io e va in .env. Per usare invece la voce gratuita: engine «kokoro» in growth/library/presets.json",
        "kokoro": "Si scarica una volta sola: python3 -m pipelines.video_factory --scarica-voce",
    }
    start = "I video si fanno con una voce di riserva e non escono" if candidates() else "Non c'è nemmeno una voce di riserva"
    return ". ".join(x for x in (f"La voce scelta è {label()}: {reason}", start, steps.get(VOICE["engine"])) if x)


def _reading(engine: Engine, text: str, role: str, before: str = "", after: str = "") -> tuple:
    """(file della cache, frase da leggere, frasi vicine)."""
    read = c.spoken(text)
    near = [c.spoken(before), c.spoken(after)] if engine.around else []
    key = hashlib.sha256("|".join(["4", engine.name, engine.settings(role), role, read, *near]).encode()).hexdigest()[:20]
    return cache_dir() / f"{key}.npz", read, near


def _recall(path: Path) -> tuple:
    with np.load(path, allow_pickle=False) as data:
        return data["samples"], json.loads(str(data["events"]))


def _keep(path: Path, samples: np.ndarray, events: list) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    np.savez(path, samples=samples.astype(np.float32), events=json.dumps(events))


def pack(lines: list, path) -> tuple:
    """Le frasi già lette in un file solo, leggero: con unpack si rifanno gli stessi video altrove, senza pagare di nuovo la voce.

    lines: [(motore, frase, voce, frase prima, frase dopo)]. Restituisce (frasi salvate, frasi mai lette).
    """
    wanted, found = {_reading(*line)[0] for line in lines}, {}
    for source in sorted(p for p in wanted if p.exists()):
        samples, events = _recall(source)
        cmd = ["ffmpeg", "-v", "error", "-f", "f32le", "-ar", str(RATE), "-ac", "1", "-i", "pipe:0", "-c:a", "libopus", "-b:a", "48k", "-f", "ogg", "pipe:1"]
        run = subprocess.run(cmd, input=samples.astype("<f4").tobytes(), capture_output=True)
        if run.returncode:
            raise VoiceError(f"ffmpeg non salva la voce: {run.stderr.decode(errors='replace')[:200]}")
        found[source.stem] = {"audio": base64.b64encode(run.stdout).decode(), "events": events}
    if found:
        c.write_text(path, json.dumps({"schema_version": "2026.1", "voice": label(), "lines": found}, ensure_ascii=False, separators=(",", ":")) + "\n")
    return len(found), len(wanted) - len(found)


def unpack(path) -> int:
    """Rimette nella cache le frasi salvate da pack, tranne quelle che ci sono già. Restituisce quante ne ha aggiunte."""
    fresh = 0
    for key, line in c.read_json(path)["lines"].items():
        if not re.fullmatch(r"[0-9a-f]{20}", key):  # diventa il nome di un file
            raise VoiceError(f"{path}: «{key[:40]}» non è una frase salvata")
        target = cache_dir() / f"{key}.npz"
        if not target.exists():
            _keep(target, ffmpeg_pcm(base64.b64decode(line["audio"])), line["events"])
            fresh += 1
    return fresh


def synth(engine: Engine, text: str, role: str, before: str = "", after: str = "") -> Speech:
    """Una frase: dalla cache o dal motore, poi velocità, silenzi e parole. before e after: le frasi vicine, della stessa voce."""
    path, read, near = _reading(engine, text, role, before, after)
    if path.exists():
        samples, events = _recall(path)
    else:
        samples, events = engine.speak(read, role, *near)
        _keep(path, samples, events)
    words, timing = map_events(text, events), "motore"
    voiced = max(_voiced_mask(samples, RATE // 100).sum() / 100, 0.1)
    pace = c.syllables(text) / voiced
    tempo = float(np.clip(np.clip(pace, SLOWEST, FASTEST) / pace, MIN_TEMPO, MAX_TEMPO))
    if abs(tempo - 1) > 0.01:
        samples = stretch(samples, tempo)
        words = [Word(w.text, w.start / tempo, w.end / tempo) for w in words]
    if not words:
        words, timing = whisper_words(text, samples), "whisper"
    speech = trim_silence(Speech(samples, words, timing))
    if not speech.words:
        speech.words, speech.timing = estimate_words(text, speech.samples), "stimati"
    return speech


def aged(speech: Speech) -> Speech:
    """La stessa frase con il tono più basso e lo stesso passo: la voce di un personaggio anziano."""
    return replace(speech, samples=stretch(speech.samples, pitch=AGED_PITCH))


def join(parts: list) -> Speech:
    """Più battute di fila, con un respiro in mezzo, come un'unica frase."""
    if len(parts) == 1:
        return parts[0]
    pause, samples, words = np.zeros(int(REPLY_GAP * RATE), dtype=np.float32), [], []
    for part in parts:
        shift = sum(len(x) for x in samples) / RATE
        words += [Word(w.text, w.start + shift, w.end + shift) for w in part.words]
        samples += [part.samples, pause]
    return Speech(np.concatenate(samples[:-1]), words, parts[-1].timing, sum(p.cut for p in parts))


# --- voce registrata da una persona ---------------------------------------------

def recordings(script_id: str, hook: str) -> tuple:
    """(hook, corpo) se ci sono entrambi i file registrati, altrimenti ()."""

    def find(stem):
        return next((p for p in c.P.voice.glob(f"{script_id}_{stem}.*") if p.suffix.lower() in (".wav", ".mp3", ".m4a", ".aac", ".ogg")), None)

    found = (find(f"hook{hook}"), find("corpo"))
    return found if all(found) else ()


def recorded(script_id: str, hook: str, texts: list) -> list | None:
    """growth/scripts/vo/{id}_hook{A} e {id}_corpo (wav, mp3, m4a): vince su ogni motore.

    texts: testi dei beat, il primo è l'hook. Il corpo viene diviso in base alle sillabe,
    con il taglio spostato sulla pausa più vicina.
    """
    files = recordings(script_id, hook)
    if not files:
        return None
    head, body = files
    samples = trim_silence(Speech(ffmpeg_pcm(body))).samples
    mask = _voiced_mask(samples, RATE // 100)
    weights = np.array([c.syllables(t) for t in texts[1:]], dtype=float)
    edges = [0]
    for share in np.cumsum(weights)[:-1] / weights.sum():
        guess = int(share * len(mask))
        window = range(max(guess - 60, edges[-1] + 10), min(guess + 60, len(mask)))
        silent = [i for i in window if not mask[i]]
        edges.append(min(silent, key=lambda i: abs(i - guess)) if silent else guess)
    edges.append(len(mask))
    hop = RATE // 100
    parts = [ffmpeg_pcm(head)] + [samples[a * hop : b * hop] for a, b in zip(edges, edges[1:])]
    out = []
    for text, part in zip(texts, parts):
        speech = trim_silence(Speech(part))
        speech.words = whisper_words(text, speech.samples)
        speech.timing = "whisper" if speech.words else "stimati"
        speech.words = speech.words or estimate_words(text, speech.samples)
        out.append(speech)
    return out
