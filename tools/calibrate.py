"""Quanto dura una frase con la voce in uso: misura i coefficienti di «estimate» in growth/library/presets.json.

    python3 -m tools.calibrate             li confronta con quelli di adesso
    python3 -m tools.calibrate --scrivi    li salva; poi python3 -m pipelines.validate dice quali script vanno accorciati

Si rifà quando cambia la voce o il ritmo. Le frasi sono prese dagli script e restano in cache: servono poi per i video,
quindi anche con una voce a pagamento non si spreca niente.
"""
from __future__ import annotations

import argparse
import re
import sys

import numpy as np

from pipelines import common as c
from pipelines.video_factory import factory, voice

KEYS = ("syllable_s", "stop_s", "comma_s")


def lines(count: int) -> list:
    """Frasi prese a intervalli regolari da tutti gli script, lette come nel video: con le frasi vicine."""
    seen = sorted({line for s in c.load_scripts().values() for h in c.HOOKS for beat in factory.lines(s, c.timeline(s, h)) for line in beat})
    return seen[:: max(len(seen) // count, 1)][:count]


def measure(count: int, wanted: str = "auto") -> dict:
    engine = next(iter(voice.candidates(wanted)), None)
    if engine is None:
        raise voice.VoiceError(voice.advice() or "nessuna voce disponibile")
    said = [(line[0], voice.synth(engine, *line).seconds) for line in lines(count)]
    table = np.array([[c.syllables(text), *c.pauses(text)] for text, _ in said], dtype=float)
    seconds = np.array([length for _, length in said])
    found = np.linalg.lstsq(table, seconds, rcond=None)[0]
    now = np.array([c.ESTIMATE[key] for key in KEYS])
    return {
        "engine": engine.name, "lines": len(said), "coefficients": {key: round(max(float(value), 0.0), 3) for key, value in zip(KEYS, found)},
        "error": float(np.abs(table @ found - seconds).mean()), "error_now": float(np.abs(table @ now - seconds).mean()), "shift_now": float((seconds - table @ now).mean()),
    }  # fmt: skip


def save(coefficients: dict) -> None:
    path = c.P.growth / "library" / "presets.json"
    text = path.read_text(encoding="utf-8")
    for key, value in coefficients.items():
        text = re.sub(rf'("{key}": )[\d.]+', rf"\g<1>{value}", text)
    c.write_text(path, text)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="python3 -m tools.calibrate", description="Misura quanto durano le frasi con la voce in uso.")
    ap.add_argument("--frasi", type=int, default=80)
    ap.add_argument("--voce", default="auto", choices=["auto", *voice.ENGINES])
    ap.add_argument("--scrivi", action="store_true")
    args = ap.parse_args(argv)
    c.load_env()
    try:
        found = measure(args.frasi, args.voce)
    except voice.VoiceError as exc:
        print(f"misura non riuscita: {exc}")
        return 1
    print(f"Voce {found['engine']}, {found['lines']} frasi")
    print(c.md_table(["", "adesso", "misurato"], [[key, c.num_it(c.ESTIMATE[key], 3), c.num_it(value, 3)] for key, value in found["coefficients"].items()]))
    late = found["shift_now"]
    print(f"Errore medio per frase: {c.num_it(found['error_now'], 2)} s con i coefficienti di adesso, {c.num_it(found['error'], 2)} s con quelli misurati")
    if abs(late) >= 0.1:
        print(f"Le frasi vere durano in media {c.num_it(abs(late), 2)} s in {'più' if late > 0 else 'meno'} del previsto: conviene salvare con --scrivi")
    if args.scrivi:
        save(found["coefficients"])
        print("Salvati in growth/library/presets.json. Ora: python3 -m pipelines.validate")
    return 0


if __name__ == "__main__":
    sys.exit(main())
