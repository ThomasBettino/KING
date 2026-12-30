"""Copertine ad alto contrasto: tre modelli per ogni video, in verticale e 16:9. Uno di quelli leggibili da piccoli diventa cover.jpg.

    python3 -m tools.thumbnails QR-001 --hook A          copertine in growth/media_ready/QR-001_A/copertine/
    python3 -m tools.thumbnails QR-001 SM-001 --foglio    foglio unico per confrontarle a occhio

Il punteggio misura la leggibilità alla grandezza vera della griglia, non prevede i clic. Per questo i modelli che superano
la soglia ruotano fra i video: il CTR reale, dagli export di YouTube Studio (tools/exports.py), dice poi quale tenere.
Le copertine non svelano mai il finale.
"""
from __future__ import annotations

import argparse
import random
import sys
from functools import lru_cache
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

from pipelines import common as c
from pipelines.video_factory import factory, scenes
from pipelines.video_factory.presets import ZONES, H, W
from pipelines.video_factory.scenes import ACCENT, INK, LOSS, SIDE, SURFACE, euro, fit, font, mix, sprite
from tools.safezone import Ruler

SIZES = {"verticale": (W, H), "orizzontale": (1280, 720)}
SHOWN = {"verticale": 130, "orizzontale": 168}  # larghezza in pixel nella griglia del profilo e nella ricerca su telefono
BLACK = (11, 11, 11)
MAX_WORDS = 7
READABLE = 85  # sotto questo punteggio il modello non si usa per quel video


def area(kind: str) -> tuple:
    """Zona utile: in verticale la griglia del profilo ritaglia a 3:4 e le app scrivono le visualizzazioni in basso."""
    w, h = SIZES[kind]
    if kind == "orizzontale":
        return 50, 40, w - 50, h - 40
    return 70, ZONES["grid_crop"]["top"] + 60, w - 70, h - ZONES["grid_crop"]["bottom"] - 90


def lines_of(script: dict, hook: str) -> list:
    return list(script["hooks"][hook]["screen"])[:2]


def stake(script: dict) -> str:
    """La cifra in gioco, sempre quella di partenza: il risultato resta da scoprire."""
    data = script["data"]
    if script["format"] == "QR":
        return euro(data["start"], data["unit"])
    if script["format"] == "SM":
        return "1.000"
    return script["stake"].rsplit(": ", 1)[-1]


def write(draw, text: str, box: tuple, color, stroke=None, rows: int = 2, size: int = 520) -> None:
    """Testo più grande possibile al centro del riquadro."""
    x0, y0, x1, y1 = box
    size, lines = fit(text, "big", x1 - x0, size, 40, rows, y1 - y0)
    step = size * 1.1
    for i, line in enumerate(lines):
        y = (y0 + y1) / 2 + (i - (len(lines) - 1) / 2) * step
        extra = {"stroke_width": max(4, size // 28), "stroke_fill": stroke} if stroke else {}
        draw.text(((x0 + x1) / 2, y), line, font=font("big", size), fill=color, anchor="mm", **extra)


def face(img, side: str, voice: str, mood: str, cx: float, cy: float, size: int) -> None:
    k = size * 2 // 240 + 1
    big = Image.new("RGBA", (240 * k, 240 * k), (0, 0, 0, 0))
    scenes.Scene._paint_face(ImageDraw.Draw(big), k, voice, 0, False, mood)
    picture = big.resize((size, size), Image.LANCZOS)
    img.paste(picture, (int(cx - size / 2), int(cy - size / 2)), picture)


def props(img, script: dict, box: tuple) -> None:
    """Disegno di contorno: banconote che cadono, puntini che si spengono o i due volti."""
    x0, y0, x1, y1 = box
    rng = random.Random(script["id"])
    if script["format"] == "CR":
        size = int(min((x1 - x0) / 2.1, y1 - y0))
        for side, k in (("a", 0.27), ("b", 0.73)):
            face(img, side, script["cast"][side].get("voice", "f"), "angry", x0 + (x1 - x0) * k, (y0 + y1) / 2, size)
        return
    if script["format"] == "SM":
        pitch = 34
        cols, rows = int((x1 - x0) // pitch), int((y1 - y0) // pitch)
        dot = {on: sprite((26, 26), lambda d, k, fill=color: d.ellipse((0, 0, 26 * k, 26 * k), fill=fill)) for on, color in ((True, ACCENT), (False, mix(LOSS, SURFACE, 0.35)))}
        for i in range(cols * rows):
            piece = dot[rng.random() > 0.25 + 0.7 * (i // cols) / max(rows - 1, 1)]
            img.paste(piece, (int(x0 + (i % cols + 0.5) * pitch - 13), int(y0 + (i // cols + 0.5) * pitch - 13)), piece)
        return
    for n in range(26):
        w = rng.randint(130, 210)
        fill = LOSS if n % 3 else SIDE["a"]

        def note(d, k, w=w, fill=fill):
            d.rounded_rectangle((2 * k, 2 * k, (w - 2) * k, (w * 0.55 - 2) * k), 10 * k, fill=fill)
            d.rounded_rectangle((9 * k, 9 * k, (w - 9) * k, (w * 0.55 - 9) * k), 6 * k, outline=mix(fill, INK, 0.45), width=3 * k)
            d.text((w / 2 * k, w * 0.275 * k), script["data"]["unit"], font=font("bold", int(w * 0.3 * k)), fill=mix(fill, INK, 0.6), anchor="mm")

        piece = sprite((w, int(w * 0.55)), note).rotate(rng.uniform(-38, 38), Image.BICUBIC, expand=True)
        img.paste(piece, (int(rng.uniform(x0 - 40, x1 - w + 40)), int(rng.uniform(y0, max(y1 - piece.height, y0 + 1)))), piece)


@lru_cache(maxsize=8)
def _glow(tint: int, kind: str) -> Image.Image:
    w, h = SIZES[kind]
    return Image.fromarray(np.clip(scenes.background(tint, (h, w)).astype(np.int16) + 14, 0, 255).astype(np.uint8))


def backdrop(script: dict, kind: str) -> Image.Image:
    return _glow(sum(map(ord, script["id"])) % len(scenes.GLOWS), kind).copy()


def split(box: tuple, at: float, wide: bool) -> tuple:
    """Divide il riquadro: testo e disegno, uno sopra l'altro o affiancati."""
    x0, y0, x1, y1 = box
    if wide:
        return (x0, y0, x0 + (x1 - x0) * at, y1), (x0 + (x1 - x0) * at + 20, y0, x1, y1)
    return (x0, y0, x1, y0 + (y1 - y0) * at), (x0, y0 + (y1 - y0) * at + 20, x1, y1)


# --- modelli ----------------------------------------------------------------

def cifra(img, draw, script, hook, kind):
    """La cifra in gioco enorme, l'altra riga dell'hook sotto, il disegno del format."""
    text, art = split(area(kind), 0.60, kind == "orizzontale")
    props(img, script, art)
    lines = lines_of(script, hook)
    other = next((line for line in lines[::-1] if stake(script) not in line), lines[-1])
    top, bottom = split(text, 0.58, False)
    write(draw, stake(script), top, INK, BLACK, 1)
    write(draw, other, bottom, ACCENT, BLACK, 2, 240)


def domanda(img, draw, script, hook, kind):
    """Fondo giallo pieno e domanda in nero: spicca in una griglia di copertine scure."""
    draw.rectangle((0, 0, *img.size), fill=ACCENT)
    text, art = split(area(kind), 0.66, kind == "orizzontale")
    size = int(min(art[2] - art[0], art[3] - art[1]))
    voice = script["cast"]["b"].get("voice", "m") if script["format"] == "CR" else "f"
    face(img, "a", voice, "wow", (art[0] + art[2]) / 2, (art[1] + art[3]) / 2, size)
    write(draw, " ".join(lines_of(script, hook)), text, BLACK, None, 4, 300)


def scontro(img, draw, script, hook, kind):
    """Schermo diviso: due persone, oppure prima e dopo con il dopo nascosto."""
    w, h = img.size
    wide = kind == "orizzontale"
    halves = ((0, 0, w // 2, h), (w // 2, 0, w, h)) if wide else ((0, 0, w, h // 2), (0, h // 2, w, h))
    x0, y0, x1, y1 = area(kind)
    inner = ((x0, y0, w // 2 - 40, y1), (w // 2 + 40, y0, x1, y1)) if wide else ((x0, y0, x1, h // 2 - 40), (x0, h // 2 + 40, x1, y1))
    for half, box, side in zip(halves, inner, "ab"):
        draw.rectangle(half, fill=SIDE[side])
        text, art = split(box, 0.45, not wide)
        if script["format"] == "CR":
            person = script["cast"][side]
            size = int(min(art[2] - art[0], art[3] - art[1]))
            face(img, side, person.get("voice", "f"), "angry", (art[0] + art[2]) / 2, (art[1] + art[3]) / 2, size)
            write(draw, person["name"], text, INK, BLACK, 2, 260)
        else:
            write(draw, stake(script) if side == "a" else "?", box, INK, BLACK, 1, 560)
    if script["format"] == "CR":
        cx, cy = w // 2, h // 2
        draw.ellipse((cx - 92, cy - 92, cx + 92, cy + 92), fill=BLACK)
        draw.text((cx, cy), "VS", font=font("big", 110), fill=ACCENT, anchor="mm")


TEMPLATES = {"cifra": cifra, "domanda": domanda, "scontro": scontro}


# --- misura -------------------------------------------------------------------

def luminance(rgb) -> float:
    parts = [x / 255 / 12.92 if x / 255 <= 0.03928 else ((x / 255 + 0.055) / 1.055) ** 2.4 for x in rgb]
    return 0.2126 * parts[0] + 0.7152 * parts[1] + 0.0722 * parts[2]


def contrast(a, b) -> float:
    high, low = sorted((luminance(a), luminance(b)), reverse=True)
    return (high + 0.05) / (low + 0.05)


def measure(img: Image.Image, seen: list, kind: str) -> dict:
    """Quanto si legge alla grandezza vera: altezza delle lettere, contrasto, parole, spazio occupato."""
    shrink = SHOWN[kind] / img.width
    pixels = np.asarray(img.convert("RGB"))
    x0, y0, x1, y1 = area(kind)
    heights, ratios, used = [], [], 0
    for box, _ in seen:
        a, b, d, e = (max(int(v), 0) for v in box)
        patch = pixels[b:e:2, a:d:2].reshape(-1, 3)
        light = patch @ np.array([0.2126, 0.7152, 0.0722])
        ratios.append(contrast(np.median(patch[light >= np.percentile(light, 88)], axis=0), np.median(patch[light <= np.percentile(light, 12)], axis=0)))
        heights.append((e - b) * shrink)
        used += (e - b) * (d - a)
    words = sum(len(text.split()) for _, text in seen)
    share = used / ((x1 - x0) * (y1 - y0))
    parts = {
        "altezza_lettere": min(min(heights) / 12, 1.0),
        "contrasto": min(min(ratios) / 7, 1.0),
        "poche_parole": 1.0 if words <= MAX_WORDS else max(0.0, 1 - (words - MAX_WORDS) * 0.2),
        "spazio_usato": min(share / 0.28, 1.0),
    }
    score = 100 * (0.35 * parts["altezza_lettere"] + 0.25 * parts["contrasto"] + 0.2 * parts["poche_parole"] + 0.2 * parts["spazio_usato"])
    return {"score": round(score), "letter_px": round(min(heights), 1), "contrast": round(min(ratios), 1), "words": words}


def draw_one(script: dict, hook: str, template: str, kind: str) -> tuple:
    img, seen = backdrop(script, kind), []
    TEMPLATES[template](img, Ruler(img, seen), script, hook, kind)
    return img, measure(img, seen, kind)


def pick(rows: list, script: dict, hook: str) -> str:
    """Fra i modelli leggibili si ruota: ogni hook dello stesso contenuto prova una copertina diversa."""
    ranked = sorted(rows, key=lambda r: (-r["score"], r["template"]))
    good = [name for name in TEMPLATES if any(r["template"] == name and r["score"] >= READABLE for r in ranked)]
    return good[(int(script["id"][3:6]) + c.HOOKS.index(hook)) % len(good)] if good else ranked[0]["template"]


def build(script: dict, hook: str, out_dir=None) -> dict:
    """Disegna i modelli, sceglie quello di turno e lo mette come cover.jpg se il video esiste già."""
    target = Path(out_dir or factory.folder(script["id"], hook) / "copertine")
    target.mkdir(parents=True, exist_ok=True)
    rows = []
    for template in TEMPLATES:
        for kind in SIZES:
            img, found = draw_one(script, hook, template, kind)
            img.save(target / f"{template}_{kind}.jpg", quality=92, subsampling=0)
            rows.append({"template": template, "size": kind, **found})
    chosen = {kind: pick([r for r in rows if r["size"] == kind], script, hook) for kind in SIZES}
    result = {"video_id": factory.video_id(script["id"], hook), "chosen": chosen, "covers": rows, "note": "Punteggio di leggibilità, non di clic."}
    c.write_json(target / "copertine.json", result)
    cover = target.parent / "cover.jpg"
    if out_dir is None and cover.exists():
        cover.write_bytes((target / f"{chosen['verticale']}_verticale.jpg").read_bytes())
    return result


def compare(scripts: list, hook: str, path) -> Path:
    """Foglio unico: una riga per script, tre modelli verticali e tre orizzontali."""
    page = Image.new("RGB", (3 * 270 + 3 * 427, 480 * len(scripts)), SURFACE)
    for row, script in enumerate(scripts):
        for col, template in enumerate(TEMPLATES):
            page.paste(draw_one(script, hook, template, "verticale")[0].resize((270, 480), Image.LANCZOS), (col * 270, row * 480))
            page.paste(draw_one(script, hook, template, "orizzontale")[0].resize((427, 240), Image.LANCZOS), (810 + col * 427, row * 480 + 120))
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    page.save(path, quality=90)
    return Path(path)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="python3 -m tools.thumbnails", description="Copertine leggibili anche in piccolo.")
    ap.add_argument("ids", nargs="+")
    ap.add_argument("--hook", default="A", choices=c.HOOKS)
    ap.add_argument("--foglio", action="store_true", help="salva solo il foglio di confronto")
    args = ap.parse_args(argv)
    scripts = c.load_scripts()
    unknown = [sid for sid in args.ids if sid not in scripts]
    if unknown:
        print(f"script non trovati: {', '.join(unknown)}")
        return 1
    if args.foglio:
        print(f"foglio: {c.rel(compare([scripts[sid] for sid in args.ids], args.hook, c.P.reports / 'copertine.jpg'))}")
        return 0
    for sid in args.ids:
        done = build(scripts[sid], args.hook)
        scores = ", ".join(f"{r['template']} {r['score']}" for r in done["covers"] if r["size"] == "verticale")
        print(f"{done['video_id']}: scelta «{done['chosen']['verticale']}» ({scores})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
