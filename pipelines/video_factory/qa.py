"""Controlli sul file finito: quello che le piattaforme rifiutano o penalizzano."""
from __future__ import annotations

import hashlib
import json
import re
import subprocess
from pathlib import Path

from pipelines.validate import DURATION_RANGE
from pipelines.video_factory.presets import AUDIO, RHYTHM, H, W

MAX_FREEZE_S, MAX_SILENCE_S = RHYTHM["max_freeze_s"], RHYTHM["max_silence_s"]


def sha256(path) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as fh:
        for block in iter(lambda: fh.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def probe(path) -> dict:
    run = subprocess.run(["ffprobe", "-v", "error", "-print_format", "json", "-show_streams", "-show_format", str(path)], capture_output=True, text=True, check=True)
    data = json.loads(run.stdout)
    video = next(s for s in data["streams"] if s["codec_type"] == "video")
    audio = next((s for s in data["streams"] if s["codec_type"] == "audio"), None)
    num, den = video["avg_frame_rate"].split("/")
    return {
        "width": video["width"],
        "height": video["height"],
        "fps": round(int(num) / int(den), 2),
        "video_codec": video["codec_name"],
        "pixel_format": video["pix_fmt"],
        "audio_codec": audio["codec_name"] if audio else None,
        "duration_s": round(float(data["format"]["duration"]), 2),
        "size_bytes": int(data["format"]["size"]),
    }


def _longest(path, option: str, filt: str, name: str, total: float) -> float:
    """Il tratto più lungo trovato da freezedetect o silencedetect, in secondi."""
    run = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(path), option, filt, "-f", "null", "-"], capture_output=True, text=True)
    found = [float(x) for x in re.findall(rf"{name}_duration: ([\d.]+)", run.stderr)]
    starts = re.findall(rf"{name}_start: (-?[\d.]+)", run.stderr)
    if len(starts) > len(found):  # dura fino alla fine del file: ffmpeg non ne stampa la durata
        found.append(total - float(starts[-1]))
    return max(found, default=0.0)


def check(path, fmt: str, loudness: dict | None = None) -> dict:
    info, errors, warnings = probe(path), [], []
    if (info["width"], info["height"]) != (W, H):
        errors.append(f"risoluzione {info['width']}x{info['height']}, serve {W}x{H}")
    if info["video_codec"] != "h264" or info["pixel_format"] != "yuv420p":
        errors.append(f"video {info['video_codec']}/{info['pixel_format']}, serve h264/yuv420p")
    if info["audio_codec"] != "aac":
        errors.append(f"audio {info['audio_codec']}, serve aac")
    if not 29.9 <= info["fps"] <= 60.1:
        errors.append(f"{info['fps']} fps, servono 30-60")
    low, high = DURATION_RANGE[fmt]
    if not low - 3 <= info["duration_s"] <= high + 4:
        warnings.append(f"durata {info['duration_s']} s fuori dalla fascia del format ({low}-{high})")
    freeze = _longest(path, "-vf", "freezedetect=n=0.0006:d=1", "freeze", info["duration_s"])
    if freeze > MAX_FREEZE_S:
        errors.append(f"immagine ferma per {freeze:.1f} s, massimo {MAX_FREEZE_S}")
    silence = _longest(path, "-af", "silencedetect=n=-45dB:d=0.4", "silence", info["duration_s"])
    if silence > MAX_SILENCE_S:
        errors.append(f"silenzio di {silence:.1f} s, massimo {MAX_SILENCE_S}")
    if loudness:
        if abs(loudness["lufs"] - AUDIO["lufs"]) > 1.5:
            errors.append(f"loudness {loudness['lufs']} LUFS, serve {AUDIO['lufs']:g} ± 1,5")
        if loudness["true_peak_db"] > -0.5:
            warnings.append(f"true peak {loudness['true_peak_db']} dBFS, rischio distorsione")
    return {**info, "longest_freeze_s": round(freeze, 2), "longest_silence_s": round(silence, 2), "sha256": sha256(path), "ok": not errors, "errors": errors, "warnings": warnings}


def load_metadata(folder) -> dict | None:
    path = Path(folder) / "metadata.json"
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else None
