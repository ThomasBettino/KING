"""Zone coperte dai comandi di TikTok, Reels e Shorts: misura ogni testo dei video e trova ciò che finisce sotto.

    python3 -m tools.safezone                     tutti gli script, tutti gli hook
    python3 -m tools.safezone SM-001 --foglio     anche un'immagine con le zone coperte disegnate sopra
    python3 -m tools.safezone --video file.mp4    un video qualunque: foglio con le zone e dettagli sotto i comandi

Le misure delle zone sono in growth/library/presets.json.
"""
from __future__ import annotations

import argparse
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

from pipelines import common as c
from pipelines.video_factory import qa, scenes
from pipelines.video_factory.presets import H, W, safe_area

TOLERANCE = 12  # pixel: i contorni dei testi possono sporgere di poco


class Ruler(ImageDraw.ImageDraw):
    """Penna che disegna come sempre e annota il rettangolo di ogni testo."""

    def __init__(self, img, seen: list):
        super().__init__(img)
        self.seen = seen

    def text(self, xy, text, *args, **kwargs):
        self.seen.append((tuple(round(v) for v in self.textbbox(xy, text, font=kwargs["font"], anchor=kwargs.get("anchor"))), text))
        super().text(xy, text, *args, **kwargs)


class Measured(scenes.Scene):
    """La scena di produzione con la penna che misura. Lo zoom è escluso: sposta tutto insieme al massimo del 7%."""

    seen: list = []

    def pen(self, img):
        return Ruler(img, self.seen)

    def _finish(self, img, t):
        return img

    def boxes(self, t: float) -> list:
        self.seen = []
        self.frame(t)
        return self.seen


def rehearse(script: dict, hook: str) -> list:
    """Beat con i tempi stimati dalle sillabe: bastano per misurare i testi, senza generare la voce."""
    from pipelines.video_factory import captions

    beats = c.timeline(script, hook)
    for b in beats:
        words, clock = b["voice"].split(), b["start"]
        step = (b["end"] - b["start"]) / max(len(words), 1)
        timed = [type("Word", (), {"text": w, "start": clock + i * step, "end": clock + (i + 0.9) * step})() for i, w in enumerate(words)]
        b["words"] = [{"text": w.text, "start": w.start, "end": w.end} for w in timed]
        b["chunks"] = captions.chunk_words(timed, b["end"])
    return beats


def covered(box: tuple, platform: str = "tutte") -> list:
    """Lati da cui il testo esce dalla zona libera: [(lato, pixel)]."""
    left, top, right, bottom = safe_area(platform)
    out = (("sinistra", left - box[0]), ("alto", top - box[1]), ("destra", box[2] - right), ("basso", box[3] - bottom))
    return [(side, over) for side, over in out if over > TOLERANCE]


def overlaps(seen: list) -> list:
    """Coppie di testi diversi che si toccano nello stesso fotogramma."""
    out = []
    for i, (a, first) in enumerate(seen):
        for b, second in seen[i + 1 :]:
            wide, tall = min(a[2], b[2]) - max(a[0], b[0]), min(a[3], b[3]) - max(a[1], b[1])
            if wide > 6 and tall > 6 and first != second:
                out.append((first, second))
    return out


def moments(beat: dict) -> list:
    """Istanti in cui il beat mostra tutto: a scena entrata e poco prima della fine."""
    end = beat["end"] - (0.6 if beat["role"] == "cta" else 0.05)
    return [max(beat["start"], end - 0.5), end]


def check_script(script: dict, hook: str = "A") -> list:
    """Problemi trovati: testi sotto i comandi di almeno un'app o testi sovrapposti."""
    beats, problems = rehearse(script, hook), []
    scene = Measured(script, hook, beats)
    for beat in beats:
        for t in moments(beat):
            seen = scene.boxes(t)
            for box, text in seen:
                for side, over in covered(box):
                    problems.append(f"{beat['role']}: «{text}» esce di {over} px a {side}")
            problems += [f"{beat['role']}: «{a}» si sovrappone a «{b}»" for a, b in overlaps(seen)]
    return list(dict.fromkeys(problems))


def shade(img: Image.Image, platform: str) -> Image.Image:
    """Colora in rosso ciò che l'app copre."""
    left, top, right, bottom = safe_area(platform)
    veil = Image.new("RGBA", img.size, (220, 60, 61, 110))
    ImageDraw.Draw(veil).rectangle((left, top, right, bottom), fill=(0, 0, 0, 0))
    out = Image.alpha_composite(img.convert("RGBA"), veil).convert("RGB")
    draw = ImageDraw.Draw(out)
    draw.rectangle((left, top, right, bottom), outline=(255, 255, 255), width=3)
    draw.text((30, 40), c.PLATFORM_NAMES[platform], font=scenes.font("bold", 54), fill=(255, 255, 255))
    return out


def sheet(frames: list, path) -> Path:
    """Foglio di controllo: ogni fotogramma con le zone di ogni app."""
    scale = 3
    page = Image.new("RGB", (W // scale * len(frames), H // scale * len(c.PLATFORMS)))
    for row, platform in enumerate(c.PLATFORMS):
        for col, frame in enumerate(frames):
            page.paste(shade(frame, platform).resize((W // scale, H // scale), Image.LANCZOS), (col * (W // scale), row * (H // scale)))
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    page.save(path, quality=88)
    return Path(path)


def script_sheet(script: dict, hook: str = "A", path=None) -> Path:
    beats = rehearse(script, hook)
    scene = scenes.Scene(script, hook, beats)
    frames = [scene.frame(moments(b)[1]) for b in beats]
    return sheet(frames, path or c.P.reports / f"zone_{script['id']}_{hook}.jpg")


def frames_of(path, count: int = 5) -> list:
    total = qa.probe(path)["duration_s"]
    out = []
    with tempfile.TemporaryDirectory() as tmp:
        for i in range(count):
            shot = f"{tmp}/{i}.png"
            fit = f"scale={W}:{H}:force_original_aspect_ratio=decrease,pad={W}:{H}:-1:-1"
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{total * (i + 0.5) / count:.2f}", "-i", str(path), "-frames:v", "1", "-vf", fit, shot], check=True)
            out.append(Image.open(shot).convert("RGB").copy())
    return out


def busy(frame: Image.Image) -> np.ndarray:
    """Dove ci sono bordi netti come quelli di un testo: 1 per ogni riquadro 40x40 molto dettagliato."""
    gray = np.asarray(frame.convert("L"), dtype=np.float32)
    edges = np.abs(np.diff(gray, axis=1))[: H // 40 * 40, : W // 40 * 40 - 1]
    edges = np.pad(edges, ((0, 0), (0, W // 40 * 40 - edges.shape[1])))
    strong = (edges > 90).reshape(H // 40, 40, W // 40, 40).mean(axis=(1, 3))
    return strong > 0.03


def check_video(path, count: int = 5) -> dict:
    """Quota di riquadri dettagliati sotto i comandi di ogni app. È un indizio, da guardare sul foglio: anche una texture conta."""
    frames = frames_of(path, count)
    rows, cols = np.mgrid[0 : H // 40, 0 : W // 40] * 40 + 20
    share = {}
    for platform in c.PLATFORMS:
        left, top, right, bottom = safe_area(platform)
        outside = (cols < left) | (cols > right) | (rows < top) | (rows > bottom)
        total = sum(int(busy(f).sum()) for f in frames)
        share[platform] = round(sum(int((busy(f) & outside).sum()) for f in frames) / total, 2) if total else 0.0
    return {"frames": frames, "covered": share}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="python3 -m tools.safezone", description="Zone coperte dai comandi delle app.")
    ap.add_argument("ids", nargs="*", help="id degli script; senza, li controlla tutti")
    ap.add_argument("--foglio", action="store_true", help="salva un'immagine con le zone coperte")
    ap.add_argument("--video", help="controlla un file video qualunque")
    args = ap.parse_args(argv)
    if args.video:
        found = check_video(args.video)
        for platform, share in found["covered"].items():
            print(f"{c.PLATFORM_NAMES[platform]}: {share:.0%} dei dettagli netti sta sotto i comandi dell'app")
        print(f"foglio: {c.rel(sheet(found['frames'], c.P.reports / f'zone_{Path(args.video).stem}.jpg'))}")
        return 0
    scripts, bad = c.load_scripts(), 0
    for sid in args.ids or scripts:
        if sid not in scripts:
            print(f"{sid}: script non trovato")
            bad += 1
            continue
        found = {hook: check_script(scripts[sid], hook) for hook in c.HOOKS}
        problems = [f"hook {hook}, {p}" for hook, rows in found.items() for p in rows]
        print(f"{sid}: " + ("tutto dentro la zona libera" if not problems else "; ".join(problems)))
        bad += bool(problems)
        if args.foglio:
            print(f"  foglio: {c.rel(script_sheet(scripts[sid]))}")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
