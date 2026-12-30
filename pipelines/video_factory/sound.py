"""Effetti sonori sintetizzati (nessuna licenza da pagare), mix con la voce, loudness."""
from __future__ import annotations

import json
import re
import subprocess
from functools import lru_cache

import numpy as np

from pipelines.video_factory.presets import AUDIO
from pipelines.video_factory.scenes import race, steps_at
from pipelines.video_factory.voice import RATE, VoiceError, write_wav

TARGET_LUFS, TRUE_PEAK, BPM = AUDIO["lufs"], AUDIO["true_peak_db"], AUDIO["bpm"]


def _t(seconds: float) -> np.ndarray:
    return np.arange(int(seconds * RATE)) / RATE


def _noise(n: int, seed: int) -> np.ndarray:
    return np.random.default_rng(seed).uniform(-1, 1, n)


def _band(signal: np.ndarray, low: float, high: float) -> np.ndarray:
    spectrum = np.fft.rfft(signal)
    freq = np.fft.rfftfreq(len(signal), 1 / RATE)
    spectrum[(freq < low) | (freq > high)] = 0
    return np.fft.irfft(spectrum, len(signal))


def _unit(signal: np.ndarray, peak: float) -> np.ndarray:
    top = np.max(np.abs(signal))
    return signal * (peak / top) if top else signal


@lru_cache(maxsize=None)
def effect(name: str) -> np.ndarray:
    if name == "hit":  # colpo d'apertura
        t = _t(0.55)
        body = np.sin(2 * np.pi * (52 * t + 26 * (1 - np.exp(-t * 18)))) * np.exp(-t * 8)
        click = _band(_noise(len(t), 1), 900, 6000) * np.exp(-t * 70)
        return _unit(body + click * 0.5, 0.55)
    if name == "boom":  # payoff
        t = _t(0.9)
        body = np.sin(2 * np.pi * (44 * t + 34 * (1 - np.exp(-t * 14)))) * np.exp(-t * 5)
        shine = sum(np.sin(2 * np.pi * f * t) for f in (880, 1320, 1760)) * np.exp(-t * 6) * 0.10
        return _unit(body + shine, 0.60)
    if name == "whoosh":
        t = _t(0.30)
        k = t / t[-1]
        raw = _noise(len(t), 2)
        sweep = _band(raw, 250, 1400) * (1 - k) + _band(raw, 1400, 7000) * k
        return _unit(sweep * np.sin(np.pi * k) ** 2, 0.20)
    if name == "slide":  # il contatore scende
        t = _t(0.62)
        freq = 660 * np.exp(-t * 1.9) + 90
        tone = np.sign(np.sin(2 * np.pi * np.cumsum(freq) / RATE)) * 0.4
        gate = (np.sin(2 * np.pi * 26 * t) > -0.2) * np.exp(-t * 1.6)
        return _unit(_band(tone * gate, 120, 3200), 0.13)
    if name == "thud":
        t = _t(0.28)
        return _unit(np.sin(2 * np.pi * (78 * t + 14 * (1 - np.exp(-t * 30)))) * np.exp(-t * 16), 0.40)
    if name in ("crackle", "sparkle"):  # puntini che si spengono / si accendono
        t = _t(1.25)
        out, rng = np.zeros(len(t)), np.random.default_rng(3)
        base = 900 if name == "crackle" else 2200
        for start in np.sort(rng.beta(1.3, 2.6, 90)) * (len(t) - 1500):
            grain = _t(0.02)
            out[int(start) : int(start) + len(grain)] += np.sin(2 * np.pi * base * rng.uniform(0.6, 1.7) * grain) * np.exp(-grain * 260) * rng.uniform(0.3, 1)
        return _unit(out, 0.16)
    if name == "riser":
        t = _t(0.55)
        k = t / t[-1]
        return _unit((_band(_noise(len(t), 4), 500, 9000) * k**2 + np.sin(2 * np.pi * (180 * t + 420 * t**2)) * k**2 * 0.5), 0.20)
    if name in ("blip_a", "blip_b"):
        t = _t(0.11)
        return _unit(np.sin(2 * np.pi * (440 if name == "blip_a" else 587) * t) * np.exp(-t * 26), 0.18)
    if name == "pop":
        t = _t(0.10)
        return _unit(np.sin(2 * np.pi * (520 * t + 900 * t**2)) * np.exp(-t * 32), 0.30)
    if name == "tick":  # si accende un passo
        t = _t(0.09)
        return _unit(np.sin(2 * np.pi * 990 * t) * np.exp(-t * 45), 0.12)
    if name == "rewind":
        t = _t(0.42)
        freq = 180 + 1300 * (t / t[-1]) ** 2
        return _unit(np.sin(2 * np.pi * np.cumsum(freq) / RATE) * np.sin(np.pi * t / t[-1]), 0.16)
    raise KeyError(name)


def cues(beats: list, fmt: str, cuts=()) -> list:
    """(secondo, effetto) dal montaggio: ogni taglio ha un suono."""
    starts = {b["start"] for b in beats}
    out = [(0.0, "hit")] + [(cut - 0.12, "whoosh") for cut in cuts if cut not in starts]
    early = race(beats[0], [b for b in beats if b["role"] == "drop"], 0)
    for at, _, _ in early:
        out += [(at + 0.06, "slide"), (at + 0.64, "thud")]
    if early:
        out.append((beats[1]["start"], "rewind"))
    levels = [b["remain"] for b in beats if "remain" in b]
    dots = "sparkle" if levels and levels[-1] > levels[0] else "crackle"  # i puntini vanno sempre nello stesso verso
    if "remain" in beats[0]:
        out.append((0.0, dots))
    for b in beats[1:]:
        start, role = b["start"], b["role"]
        if role == "twist":
            out += [(start - 0.55, "riser"), (start, "hit")]
        elif role == "payoff":
            out += [(start - 0.12, "whoosh"), (start, "boom")]
        elif role == "todo":
            out += [(start - 0.30, "whoosh"), *((at - 0.10, "tick") for at in steps_at(b)[1:])]  # nelle pause: qui conta ogni parola
        elif role == "cta":
            out += [(start, "pop"), (start + 0.35, "blip_a")]  # la domanda, poi il commento d'esempio
        elif role in ("side_a", "side_b"):
            out.append((start - 0.02, "blip_a" if role == "side_a" else "blip_b"))
        else:
            out.append((start - 0.12, "whoosh"))
        if role == "drop":
            out += [(start + 0.18, "slide"), (start + 0.76, "thud")]
        elif role == "stage":
            out.append((start + 0.2, dots))
    if fmt in ("QR", "SM"):
        out.append((beats[-1]["end"] - 0.45, "rewind"))
    return sorted(out)


def _bed(total: float) -> np.ndarray:
    """Tappeto ritmico molto basso: tiene il passo senza coprire la voce."""
    out = np.zeros(int(total * RATE))
    t = _t(0.16)
    kick = np.sin(2 * np.pi * (48 * t + 10 * (1 - np.exp(-t * 40)))) * np.exp(-t * 22)
    h = _t(0.04)
    hat = _band(_noise(len(h), 5), 6000, 14000) * np.exp(-h * 110)
    step, pos, i = 60 / BPM / 2, 0.0, 0
    while pos < total - 0.2:
        grain, gain = (kick, 0.085) if i % 2 == 0 else (hat, 0.018)
        a = int(pos * RATE)
        out[a : a + len(grain)] += _unit(grain, gain)
        pos += step
        i += 1
    pad = _t(total)
    chord = sum(np.sin(2 * np.pi * f * pad + p) for f, p in ((110, 0), (164.8, 1), (220, 2)))
    return out + chord / 3 * 0.012 * np.clip(pad / 0.4, 0, 1) * np.clip((total - pad) / 0.3, 0, 1)


def mix(speech: list, beats: list, fmt: str, total: float, cuts=()) -> np.ndarray:
    """speech: [(secondo, campioni)]. Restituisce stereo a 48 kHz."""
    size = int(total * RATE)
    voice = np.zeros(size)
    for start, samples in speech:
        loud = samples[np.abs(samples) > 0.01]
        rms = np.sqrt(np.mean(loud**2)) if len(loud) else 1.0
        level = np.clip(samples * (0.13 / rms), -0.95, 0.95)
        a = int(start * RATE)
        piece = level[: size - a]
        voice[a : a + len(piece)] += piece
    left, right = voice.copy(), voice.copy()
    for i, (start, name) in enumerate(cues(beats, fmt, cuts)):
        sound = effect(name)
        a = max(int(start * RATE), 0)
        piece = sound[: size - a]
        pan = 0.0 if name in ("hit", "boom", "thud") else (0.25 if i % 2 else -0.25)
        left[a : a + len(piece)] += piece * (1 - pan)
        right[a : a + len(piece)] += piece * (1 + pan)
    bed = _bed(total)[:size]
    return np.stack([left + bed, right + bed], axis=1)


def measure(path) -> dict:
    """Loudness integrata e true peak (EBU R128)."""
    run = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(path), "-af", "ebur128=peak=true", "-f", "null", "-"], capture_output=True, text=True)
    text = run.stderr[run.stderr.rfind("Summary:") :]
    lufs, peak = re.search(r"I:\s+(-?[\d.]+) LUFS", text), re.search(r"Peak:\s+(-?[\d.]+|-inf) dBFS", text)
    if not (lufs and peak):
        raise VoiceError("misura della loudness non riuscita")
    return {"lufs": float(lufs.group(1)), "true_peak_db": float(peak.group(1))}


def master(samples: np.ndarray, path) -> dict:
    """Normalizza a -14 LUFS in due passate, il valore di riferimento delle piattaforme."""
    raw = f"{path}.raw.wav"
    write_wav(raw, samples / max(np.max(np.abs(samples)), 1.0))
    goal = f"loudnorm=I={TARGET_LUFS}:TP={TRUE_PEAK}:LRA=11"
    first = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", raw, "-af", goal + ":print_format=json", "-f", "null", "-"], capture_output=True, text=True)
    stats = json.loads(first.stderr[first.stderr.rfind("{") : first.stderr.rfind("}") + 1])
    second = goal + "".join(f":measured_{k}={stats[v]}" for k, v in (("I", "input_i"), ("TP", "input_tp"), ("LRA", "input_lra"), ("thresh", "input_thresh"))) + f":offset={stats['target_offset']}:linear=true"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", raw, "-af", second, "-ar", str(RATE), str(path)], check=True)
    subprocess.run(["rm", "-f", raw], check=True)
    return measure(path)
