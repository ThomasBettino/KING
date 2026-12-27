#!/usr/bin/env python3
"""Voce narrante (Kokoro, open source). Uso: voce.py MODELLO VOCI [--voce im_nicola] [--reel R1-...] [--campioni]
Modelli: github.com/thewh1teagle/kokoro-onnx/releases/tag/model-files-v1.0  (pip install kokoro-onnx soundfile)"""
import argparse
import json
from pathlib import Path

import soundfile as sf
from kokoro_onnx import Kokoro

QUI = Path(__file__).parent
CAMPIONE = ("Caso numero uno. Ha preso l'ultima fetta senza chiedere. L'accusa: eravamo in quattro, "
            "tutti la guardavano. La difesa: si stava raffreddando. Colpevole, o innocente?")
CAMPIONI = {"A-cancelliere": ("im_nicola", 1.05), "B-giudice": ("if_sara", 1.08), "C-solenne": ("im_nicola", 0.92)}

a = argparse.ArgumentParser()
a.add_argument("modello")
a.add_argument("voci")
a.add_argument("--voce", default="im_nicola")
a.add_argument("--velocita", type=float, default=1.05)
a.add_argument("--reel")
a.add_argument("--campioni", action="store_true")
o = a.parse_args()
k = Kokoro(o.modello, o.voci)


def di(testo, voce, velocita, dove):
    dove.parent.mkdir(parents=True, exist_ok=True)
    audio, sr = k.create(testo, voice=voce, speed=velocita, lang="it")
    sf.write(dove, audio, sr, subtype="PCM_16")


if o.campioni:
    for nome, (voce, vel) in CAMPIONI.items():
        di(CAMPIONE, voce, vel, QUI / "media/campioni" / f"{nome}.wav")
if o.reel:
    dati = json.loads((QUI / "contenuti.json").read_text(encoding="utf-8"))
    r = next(r for r in dati["reel"] if r["id"] == o.reel)
    for i, frase in enumerate(r["voce"]):
        di(frase, o.voce, o.velocita, QUI / "media/voce" / r["id"] / f"{i}.wav")
