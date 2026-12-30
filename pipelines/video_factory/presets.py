"""Preset di montaggio riutilizzabili: growth/library/presets.json è l'unica fonte."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

PATH = Path(__file__).resolve().parents[2] / "growth" / "library" / "presets.json"
PRESETS = json.loads(PATH.read_text(encoding="utf-8"))
VIDEO, AUDIO, VOICE, RHYTHM, CAPTIONS, ZONES = (PRESETS[name] for name in ("video", "audio", "voice", "rhythm", "captions", "safe_zones"))
W, H = VIDEO["width"], VIDEO["height"]
DIGEST = hashlib.sha256(json.dumps([PRESETS[name] for name in ("video", "audio", "voice", "rhythm", "captions", "palette")] + [ZONES["platforms"]], sort_keys=True).encode()).hexdigest()[:12]


def color(name: str) -> tuple:
    raw = PRESETS["palette"][name].lstrip("#")
    return tuple(int(raw[i : i + 2], 16) for i in (0, 2, 4))


def safe_area(platform: str = "tutte") -> tuple:
    """Rettangolo libero dai comandi dell'app: (sinistra, alto, destra, basso). «tutte» va bene su ogni piattaforma."""
    zones = list(ZONES["platforms"].values()) if platform == "tutte" else [ZONES["stories"] if platform == "storie" else ZONES["platforms"][platform]]
    top, bottom, left, right = (max(zone[side] for zone in zones) for side in ("top", "bottom", "left", "right"))
    return left, top, W - right, H - bottom
