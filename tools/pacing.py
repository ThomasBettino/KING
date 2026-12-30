"""Ritmo di un video: silenzi, momenti fermi, tagli, partenza. Vale per i video della fabbrica e per quelli girati a mano.

    python3 -m tools.pacing growth/media_ready/QR-001_A/video.mp4
    python3 -m tools.pacing clip.mp4 --taglia pulito.mp4     toglie i silenzi lunghi e salva una copia

«Secondo morto» = nessuno parla e l'immagine quasi non si muove: lì la gente scorre via.
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

import numpy as np

from pipelines import common as c
from pipelines.video_factory import qa
from pipelines.video_factory.presets import AUDIO, RHYTHM

STEP = 0.1  # il movimento si misura dieci volte al secondo
SMALL = (54, 96)
CUT, STILL = 26.0, 0.35  # differenza media fra due campioni (0-255): sopra è un taglio, sotto è fermo
QUIET_DB, QUIET_S = -38, 0.35
START_S = 1.5


def silences(path, total: float) -> list:
    """Tratti senza voce né suoni: [(inizio, fine)]."""
    run = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(path), "-vn", "-af", f"silencedetect=n={QUIET_DB}dB:d={QUIET_S}", "-f", "null", "-"], capture_output=True, text=True)
    starts = [max(float(x), 0.0) for x in re.findall(r"silence_start: (-?[\d.]+)", run.stderr)]
    ends = [float(x) for x in re.findall(r"silence_end: ([\d.]+)", run.stderr)]
    return [(round(a, 2), round(b, 2)) for a, b in zip(starts, ends + [total] * (len(starts) - len(ends)))]


def motion(path) -> np.ndarray:
    """Quanto cambia l'immagine fra un campione e il successivo."""
    w, h = SMALL
    run = subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-an", "-vf", f"fps={1 / STEP:g},scale={w}:{h},format=gray", "-f", "rawvideo", "-"], capture_output=True, check=True)
    frames = np.frombuffer(run.stdout, dtype=np.uint8).reshape(-1, h, w).astype(np.float32)
    return np.abs(np.diff(frames, axis=0)).mean(axis=(1, 2))


def stretches(flags, step: float = STEP) -> list:
    """Tratti consecutivi in cui la condizione è vera: [(inizio, fine)]."""
    out, start = [], None
    for i, on in enumerate([*flags, False]):
        if on and start is None:
            start = i
        elif not on and start is not None:
            out.append((round(start * step, 2), round(i * step, 2)))
            start = None
    return out


def meet(first: list, second: list, shortest: float) -> list:
    """Parti comuni a due elenchi di tratti, almeno lunghe `shortest`."""
    out = []
    for a, b in first:
        for d, e in second:
            low, high = max(a, d), min(b, e)
            if high - low >= shortest:
                out.append((round(low, 2), round(high, 2)))
    return out


def speech(path) -> tuple:
    """(sillabe al secondo in media, nella battuta più veloce), pause comprese, se accanto al video ci sono i metadati della fabbrica."""
    meta = qa.load_metadata(Path(path).parent)
    said = [(sum(c.syllables(w["text"]) for w in b["words"]), b["words"][-1]["end"] - b["words"][0]["start"]) for b in (meta or {}).get("beats", []) if b.get("words")]
    if not said:
        return None, None
    return round(sum(n for n, _ in said) / sum(length for _, length in said), 1), round(max(n / length for n, length in said), 1)


def analyse(path) -> dict:
    info = qa.probe(path)
    total, moves = info["duration_s"], motion(path)
    quiet = silences(path, total) if info["audio_codec"] else [(0.0, total)]
    still = stretches(moves < STILL)
    marks = [0.0] + [round((i + 1) * STEP, 1) for i in np.flatnonzero(moves > CUT)] + [total]
    shots = [round(b - a, 1) for a, b in zip(marks, marks[1:]) if b - a >= 0.3]
    dead = meet(quiet, still, 0.3)
    first = moves[: int(START_S / STEP)]
    rate, fastest = speech(path)
    result = {
        "file": str(path), "duration_s": total, "silences": quiet, "longest_silence_s": round(max((b - a for a, b in quiet), default=0.0), 2),
        "still": [(a, b) for a, b in still if b - a >= 1.0], "longest_still_s": round(max((b - a for a, b in still), default=0.0), 2), "dead": dead, "dead_s": round(sum(b - a for a, b in dead), 2),
        "hard_cuts": len(marks) - 2, "longest_shot_s": max(shots, default=total), "start_quiet": bool(quiet and quiet[0][0] < 0.05 and quiet[0][1] > 0.3), "start_motion": round(float(first.mean()), 2) if len(first) else 0.0,
        "syllables_per_s": rate, "fastest_line": fastest,
    }  # fmt: skip
    result["problems"] = problems(result)
    result["score"] = max(0, 100 - sum(cost for cost, _ in result["problems"]))
    result["problems"] = [text for _, text in result["problems"]]
    return result


def problems(r: dict) -> list:
    """(punti tolti, cosa non va e come si sistema)."""
    out = []
    if r["start_quiet"]:
        out.append((25, f"parte in silenzio per {r['silences'][0][1]:.1f} s: la prima parola o un suono devono esserci dal primo fotogramma"))
    if r["start_motion"] < 0.4:
        out.append((20, f"nei primi {START_S:g} s non si muove quasi niente: serve un movimento o un taglio"))
    if r["longest_silence_s"] > RHYTHM["max_silence_s"]:
        a, b = max(r["silences"], key=lambda s: s[1] - s[0])
        out.append((20, f"silenzio di {b - a:.1f} s da {a:.1f}: massimo {RHYTHM['max_silence_s']:g}"))
    if r["longest_still_s"] > RHYTHM["max_freeze_s"]:
        out.append((20, f"immagine ferma per {r['longest_still_s']:.1f} s: massimo {RHYTHM['max_freeze_s']:g}"))
    if r["dead_s"] > 0.03 * r["duration_s"]:
        out.append((15, f"{r['dead_s']:.1f} s morti (fermo e muto): " + ", ".join(f"{a:.1f}-{b:.1f}" for a, b in r["dead"][:5])))
    low, high = AUDIO["syllables_per_s"]  # senza pause: qui ci sono, quindi il minimo scende
    if r["syllables_per_s"] and r["syllables_per_s"] < 0.7 * low:
        out.append((10, f"parlato lento: {c.num_it(r['syllables_per_s'], 1)} sillabe al secondo in media, almeno {c.num_it(0.7 * low, 1)}"))
    if r["fastest_line"] and r["fastest_line"] > high + 0.2:
        out.append((10, f"parlato troppo veloce: una battuta arriva a {c.num_it(r['fastest_line'], 1)} sillabe al secondo, massimo {c.num_it(high, 1)}"))
    return out


def trim(path, out, keep: float = AUDIO["keep_pause_s"]) -> float:
    """Copia senza i silenzi lunghi: di ogni pausa resta solo un respiro. Restituisce i secondi tolti."""
    total = qa.probe(path)["duration_s"]
    parts, clock = [], 0.0
    for a, b in silences(path, total):
        if b - a > 2 * keep:
            parts.append((clock, a + keep / 2))
            clock = b - keep / 2
    parts.append((clock, total))
    parts = [(a, b) for a, b in parts if b - a > 0.04]
    chosen = "+".join(f"between(t,{a:.3f},{b:.3f})" for a, b in parts)
    graph = f"[0:v]select='{chosen}',setpts=N/FRAME_RATE/TB[v];[0:a]aselect='{chosen}',asetpts=N/SR/TB[a]"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(path), "-filter_complex", graph, "-map", "[v]", "-map", "[a]", "-c:v", "libx264", "-crf", "20", "-c:a", "aac", "-movflags", "+faststart", str(out)], check=True)
    return round(total - sum(b - a for a, b in parts), 2)


def describe(r: dict) -> str:
    rate = f", {r['syllables_per_s']} sillabe/s in media e {r['fastest_line']} nella battuta più veloce" if r["syllables_per_s"] else ""
    head = f"{Path(r['file']).parent.name}/{Path(r['file']).name}: ritmo {r['score']}/100, {r['duration_s']} s, silenzio più lungo {r['longest_silence_s']} s, fermo più lungo {r['longest_still_s']} s{rate}"
    return "\n".join([head, *(f"  - {p}" for p in r["problems"])])


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="python3 -m tools.pacing", description="Silenzi, momenti fermi e partenza di un video.")
    ap.add_argument("files", nargs="+")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--taglia", metavar="FILE", help="salva una copia senza i silenzi lunghi (un video alla volta)")
    args = ap.parse_args(argv)
    missing = [f for f in args.files if not Path(f).exists()]
    if missing or (args.taglia and len(args.files) > 1):
        print(f"file non trovati: {', '.join(missing)}" if missing else "--taglia lavora su un video alla volta")
        return 1
    if args.taglia:
        print(f"tolti {trim(args.files[0], args.taglia)} s di silenzio: {args.taglia}")
        return 0
    rows = [analyse(f) for f in args.files]
    print(json.dumps(rows, ensure_ascii=False, indent=2) if args.json else "\n".join(describe(r) for r in rows))
    return 0


if __name__ == "__main__":
    sys.exit(main())
