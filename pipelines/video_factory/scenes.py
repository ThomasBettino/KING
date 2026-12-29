"""Grafica dei tre format, disegnata fotogramma per fotogramma con Pillow.

Zone (1080x1920): i testi importanti stanno fra x 60-960 e y 160-1500, fuori dai comandi
di TikTok, Instagram e YouTube. Sottotitoli a y 1310-1480, fonte a y 1512.
"""
from __future__ import annotations

import math
import random
from functools import lru_cache
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from pipelines import common as c

W, H, FPS = 1080, 1920, 30
BROLL_ROLES = ("hook", "setup", "conflict")  # la clip sta sotto all'inizio, poi parla il grafico
LONG_BEAT = 3.6  # oltre, si aggiunge un taglio a metà: mai più di 4 s senza cambio
SAFE = (60, 160, 960, 1500)
CX = (SAFE[0] + SAFE[2]) // 2
WIDTH = SAFE[2] - SAFE[0]
CAPTION_Y = 1395

SURFACE = (14, 15, 18)
INK = (245, 245, 245)
INK2 = (176, 179, 188)
OFF = (46, 49, 58)
ACCENT = (251, 179, 21)  # ciò che resta acceso, parola in corso, avanzamento
LOSS = (220, 60, 61)  # solo per ciò che si perde, sempre con il segno meno
SIDE = {"a": (51, 140, 237), "b": (231, 102, 36)}  # coppie verificate per i daltonici
NOTE = SIDE["a"]  # banconota che resta; quella persa è LOSS
GLOWS = (((26, 40, 74), (40, 26, 20)), ((52, 24, 62), (14, 38, 52)), ((12, 50, 56), (48, 26, 40)), ((56, 32, 18), (22, 30, 66)))

FONT_DIR = Path(__file__).resolve().parents[1] / "assets" / "fonts"
FONTS = {"big": "Anton-Regular.ttf", "bold": "Inter-ExtraBold.ttf", "semi": "Inter-SemiBold.ttf"}


# --- strumenti ------------------------------------------------------------------

@lru_cache(maxsize=512)
def font(name: str, size: int) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(str(FONT_DIR / FONTS[name]), size)


def clamp(x: float, low: float = 0.0, high: float = 1.0) -> float:
    return low if x < low else high if x > high else x


def ease(x: float) -> float:
    return 1 - (1 - clamp(x)) ** 3


def pop(x: float) -> float:
    """Entrata con piccolo rimbalzo: da 0 a 1 passando per 1,08."""
    x = clamp(x)
    return 1 + 2.2 * (x - 1) ** 3 + 1.2 * (x - 1) ** 2


def mix(a, b, k: float):
    return tuple(int(round(x + (y - x) * k)) for x, y in zip(a, b))


def wrap(text: str, ft, max_w: int) -> list:
    lines, line = [], ""
    for word in text.split():
        trial = f"{line} {word}".strip()
        if line and ft.getlength(trial) > max_w:
            lines.append(line)
            line = word
        else:
            line = trial
    return lines + [line] if line else lines


def balance(text: str, ft, max_w: int) -> list:
    """Come wrap, ma con righe di lunghezza simile: niente parole isolate."""
    lines = wrap(text, ft, max_w)
    if len(lines) < 2:
        return lines
    low, high = 1, max_w
    while high - low > 8:
        mid = (low + high) // 2
        trial = wrap(text, ft, mid)
        if len(trial) <= len(lines) and max(ft.getlength(x) for x in trial) <= max_w:
            high = mid
        else:
            low = mid
    return wrap(text, ft, high)


@lru_cache(maxsize=512)
def fit(text: str, name: str, max_w: int, size: int, smallest: int = 34, max_lines: int = 1, max_h: int = 10_000):
    """Corpo più grande che fa stare il testo nello spazio dato."""
    while size > smallest:
        ft = font(name, size)
        lines = wrap(text, ft, max_w)
        if len(lines) <= max_lines and max(ft.getlength(x) for x in lines) <= max_w and len(lines) * size * 1.14 <= max_h:
            return size, tuple(balance(text, ft, max_w))
        size -= 4
    return smallest, tuple(balance(text, font(name, smallest), max_w))


def euro(value: float, unit: str) -> str:
    return f"{c.num_it(value)}%" if unit == "%" else f"{c.num_it(value)} €"


def counter(draw, text: str, cx: int, cy: int, size: int, fill) -> None:
    """Numero grande con celle fisse per le cifre: scorre senza tremare."""
    ft = font("big", size)
    cell = ft.getlength("0")
    widths = [cell if ch.isdigit() else ft.getlength(ch) for ch in text]
    x = cx - sum(widths) / 2
    for ch, w in zip(text, widths):
        draw.text((x + w / 2, cy), ch, font=ft, fill=fill, anchor="mm")
        x += w


def sprite(size, paint, scale: int = 4):
    """Disegna in grande e rimpicciolisce: bordi puliti. Restituisce un'immagine RGBA."""
    w, h = size
    big = Image.new("RGBA", (w * scale, h * scale), (0, 0, 0, 0))
    paint(ImageDraw.Draw(big), scale)
    return big.resize((w, h), Image.LANCZOS)


def background(tint: int = 0, shape=(H + 240, W + 240)) -> np.ndarray:
    """Sfondo più grande dello schermo, che scorre piano dietro la scena."""
    h, w = shape
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    base = np.array(SURFACE, dtype=np.float32)
    out = np.empty((h, w, 3), dtype=np.float32)
    glow1 = np.exp(-(((x - w * 0.2) / 620) ** 2 + ((y - h * 0.22) / 720) ** 2))
    glow2 = np.exp(-(((x - w * 0.88) / 560) ** 2 + ((y - h * 0.74) / 760) ** 2))
    stripes = (((x + y * 0.6) % 120) < 2).astype(np.float32) * 5
    for i, (a, b) in enumerate(zip(*GLOWS[tint % len(GLOWS)])):
        out[..., i] = base[i] + glow1 * a + glow2 * b + stripes
    return np.clip(out, 0, 255).astype(np.uint8)


def cuts(beats: list) -> list:
    """Istanti in cui l'inquadratura cambia: ogni beat, più la metà di quelli lunghi."""
    out = []
    for b in beats:
        out.append(b["start"])
        span = b["end"] - b["start"]
        parts = int(span // LONG_BEAT) + 1
        out += [round(b["start"] + span * k / parts, 3) for k in range(1, parts)]
    return out


# --- renderer --------------------------------------------------------------------

class Scene:
    """Disegna un istante del video. beats: lista con role, start, end, words..."""

    def __init__(self, script: dict, hook: str, beats: list, broll=None, fps: int = FPS):
        self.script, self.hook, self.beats, self.broll, self.fps = script, hook, beats, broll, fps
        self.cuts = cuts(beats)
        self.total = beats[-1]["end"]
        self.bg = background(sum(map(ord, script["id"])))
        self.format = script["format"]
        self.chunks = [ch for b in beats for ch in b.get("chunks", [])]
        getattr(self, f"_init_{self.format.lower()}")()

    # -- cornice comune --

    def _base(self, t: float) -> Image.Image:
        beat = self.beat(t)
        if self.broll is not None and beat["role"] in BROLL_ROLES:
            frame = self.broll.frame(int(t * self.fps + 0.5))
            if frame is not None:
                return frame
        dx, dy = int(120 + 100 * math.sin(t * 0.35)), int(120 + 100 * math.cos(t * 0.27))
        return Image.fromarray(self.bg[dy : dy + H, dx : dx + W])

    def beat(self, t: float) -> dict:
        for b in self.beats:
            if t < b["end"]:
                return b
        return self.beats[-1]

    def _header(self, draw) -> None:
        name = c.FORMATS[self.format].upper()
        ft = font("bold", 32)
        w = ft.getlength(name) + 36
        draw.rounded_rectangle((SAFE[0], 172, SAFE[0] + w, 226), 12, fill=ACCENT)
        draw.text((SAFE[0] + w / 2, 200), name, font=ft, fill=(11, 11, 11), anchor="mm")
        size, lines = fit(self.script["topic"], "bold", int(WIDTH - w - 24), 40, 24)
        draw.text((SAFE[0] + w + 24, 200), lines[0], font=font("bold", size), fill=INK, anchor="lm")

    def _progress(self, draw, t: float) -> None:
        x0, x1, y = SAFE[0], W - 60, 146
        draw.rounded_rectangle((x0, y - 4, x1, y + 4), 4, fill=OFF)
        draw.rounded_rectangle((x0, y - 4, x0 + max(8, (x1 - x0) * clamp(t / self.total)), y + 4), 4, fill=ACCENT)
        for b in self.beats[1:]:
            x = x0 + (x1 - x0) * b["start"] / self.total
            draw.rectangle((x - 2, y - 4, x + 2, y + 4), fill=SURFACE)

    def _source(self, draw) -> None:
        size, lines = fit(self.script["source_line"], "semi", WIDTH, 28, 22)
        draw.text((SAFE[0], 1512), lines[0], font=font("semi", size), fill=INK2, anchor="lm")

    def _captions(self, draw, t: float) -> None:
        """Due o tre parole alla volta, quella pronunciata in giallo."""
        chunk = next((ch for ch in self.chunks if ch["start"] <= t < ch["end"]), None)
        if not chunk:
            return
        size, _ = fit(chunk["text"], "bold", WIDTH - 60, 82, 46)
        ft = font("bold", size)
        space = size * 0.36
        widths = [ft.getlength(w["text"]) for w in chunk["words"]]
        x = CX - (sum(widths) + space * (len(widths) - 1)) / 2
        for word, w in zip(chunk["words"], widths):
            active = word["start"] <= t < word["until"]
            grow = 1 + 0.07 * pop((t - word["start"]) / 0.12) if active else 1
            face = font("bold", int(size * grow))
            draw.text((x + w / 2, CAPTION_Y), word["text"], font=face, fill=ACCENT if active else INK, anchor="mm", stroke_width=8, stroke_fill=(0, 0, 0))
            x += w + space

    def _title(self, draw, lines, t: float, start: float, box, big: int = 190, instant: bool = False) -> None:
        """Righe grandi che entrano una dopo l'altra. La prima è già ferma al fotogramma 0."""
        x0, y0, x1, y1 = box
        slot = (y1 - y0) / len(lines)
        for i, line in enumerate(lines):
            delay = 0 if (i == 0 and instant) else 0.10 + i * 0.32
            k = 1.0 if (i == 0 and instant) else clamp((t - start - delay) / 0.16)
            if k <= 0:
                continue
            size, rows = fit(line, "big", x1 - x0, big, 44, 2, int(slot * 0.98))
            size = int(size * (1.25 - 0.25 * ease(k)))
            color = ACCENT if i == len(lines) - 1 and len(lines) > 1 else INK
            step = size * 1.1
            y = y0 + slot * (i + 0.5) - step * (len(rows) - 1) / 2
            for row in rows:
                draw.text(((x0 + x1) / 2, y), row, font=font("big", size), fill=color, anchor="mm", stroke_width=5, stroke_fill=(0, 0, 0))
                y += step

    def _finish(self, img: Image.Image, t: float) -> Image.Image:
        """Ken Burns: avvicinamento lento fra due tagli e colpo di zoom a ogni taglio."""
        n = max(i for i, cut in enumerate(self.cuts) if cut <= t + 1e-6)
        end = self.cuts[n + 1] if n + 1 < len(self.cuts) else self.total
        since, span = t - self.cuts[n], max(end - self.cuts[n], 0.1)
        drift = 0.024 * since / span
        if n % 2:
            drift = 0.024 - drift
        punch = 0.045 * (1 - ease(since / 0.22)) if n else 0.03 * (1 - ease(since / 0.35))
        zoom = 1 + drift + punch
        w, h = W / zoom, H / zoom
        x, y = (W - w) / 2, (H - h) * 0.42
        return img.resize((W, H), Image.BILINEAR, box=(x, y, x + w, y + h))

    def frame(self, t: float) -> Image.Image:
        img = self._base(t)
        draw = ImageDraw.Draw(img)
        getattr(self, f"_draw_{self.format.lower()}")(img, draw, t)
        img = self._finish(img, t)
        b = self.beat(t)
        if b["role"] in ("payoff", "twist"):  # lampo sul momento forte
            flash = 0.30 * (1 - (t - b["start"]) / 0.12)
            if flash > 0:
                img = Image.blend(img, Image.new("RGB", (W, H), (255, 255, 255)), flash)
        draw = ImageDraw.Draw(img)
        self._header(draw)
        self._source(draw)
        self._captions(draw, t)
        self._progress(draw, t)
        return img

    # -- QUANTO RESTA: una griglia di banconote che cadono, il contatore che scende --

    COL, ROW, GRID_X, GRID_Y = 90, 59, 60, 700

    def _init_qr(self):
        data = self.script["data"]
        value = data["start"]
        self.cells = 100 if data["unit"] == "€" else int(data["start"])
        self.steps = []
        for b in self.beats:
            b["from"], b["to"] = value, value + b.get("amount", 0)
            if b["role"] == "drop":
                self.steps.append(b)
            value = b["to"]
        rng = random.Random(self.script["id"])
        self.falls = []  # (istante, cella, velocità x, rotazione)
        for s in self.steps:
            gone = [i for i in range(self.cells) if self._left(i, s["from"]) > 0 and self._left(i, s["to"]) == 0][::-1]
            for k, i in enumerate(gone or [max(int(self._units(s["to"])), 0)]):
                self.falls.append((s["start"] + 0.12 + 0.55 * k / max(len(gone), 1), i, rng.uniform(-260, 260), rng.uniform(-420, 420)))

        def paint(fill, line):
            def draw(d, k):
                d.rounded_rectangle((2 * k, 2 * k, 80 * k, 50 * k), 8 * k, fill=fill)
                d.rounded_rectangle((7 * k, 7 * k, 75 * k, 45 * k), 5 * k, outline=line, width=2 * k)
                d.ellipse((28 * k, 13 * k, 54 * k, 39 * k), fill=line)
                d.text((41 * k, 26 * k), data["unit"], font=font("bold", 20 * k), fill=fill, anchor="mm")

            return draw

        def hollow(d, k):
            d.rounded_rectangle((3 * k, 3 * k, 79 * k, 49 * k), 8 * k, fill=(24, 26, 32), outline=OFF, width=2 * k)

        self.note = sprite((82, 52), paint(NOTE, mix(NOTE, INK, 0.55)))
        self.lost = sprite((82, 52), paint(LOSS, mix(LOSS, INK, 0.45)))
        self.hole = sprite((82, 52), hollow)
        self.spin = [self.lost.rotate(a, Image.BICUBIC, expand=True) for a in range(0, 360, 15)]

    def _units(self, value: float) -> float:
        return value / self.script["data"]["start"] * self.cells

    def _left(self, cell: int, value: float) -> float:
        """Quanta parte della banconota resta (0-1): anche i cali piccoli si vedono giusti."""
        return round(clamp(self._units(value) - cell), 3)

    def _spot(self, cell: int) -> tuple:
        rows = math.ceil(self.cells / 10)
        top = self.GRID_Y + (10 - rows) * self.ROW // 2
        return self.GRID_X + 4 + cell % 10 * self.COL, top + (rows - 1 - cell // 10) * self.ROW

    def _value(self, t: float) -> float:
        b = self.beat(t)
        if b["role"] != "drop":
            return b["to"]
        return b["from"] + (b["to"] - b["from"]) * ease((t - b["start"] - 0.12) / 0.70)

    def _grid(self, img, t: float, b: dict) -> None:
        back = (t - (self.total - 0.55)) / 0.40  # loop: le banconote tornano al loro posto
        released = {cell: at for at, cell, _, _ in self.falls}
        for i in range(self.cells):
            x, y = self._spot(i)
            left = self._left(i, b["to"])
            if released.get(i, -1) > t and b["role"] == "drop":
                left = self._left(i, b["from"])
            if back > 0 and i < self.cells * (0.2 + back * 1.1):
                left = 1.0
            if left < 1:
                img.paste(self.hole, (x, y), self.hole)
            if left > 0:
                lift = 0
                if b["role"] in ("hook", "setup"):  # onda: qualcosa si muove dal primo fotogramma
                    lift = int(9 * max(0.0, math.sin(t * 8 + 0.9 - (i % 10) * 0.45 - (i // 10) * 0.3)))
                piece = self.note if left == 1 else self.note.crop((0, 0, max(6, int(82 * left)), 52))
                img.paste(piece, (x, y - lift), piece)

    def _falling(self, img, t: float) -> None:
        for at, cell, vx, spin in self.falls:
            age = t - at
            if not 0 <= age < 1.1:
                continue
            x, y = self._spot(cell)
            x, y = x + 41 + vx * age, y + 26 - 420 * age + 1700 * age * age
            seen = clamp((CAPTION_Y - 90 - y) / 110)  # svanisce prima di arrivare ai sottotitoli
            if seen:
                piece = self.spin[int(spin * age // 15) % 24]
                img.paste(piece, (int(x - piece.width / 2), int(y - piece.height / 2)), piece.getchannel("A").point(lambda a, k=seen: int(a * k)))

    def _draw_qr(self, img, draw, t):
        data, b = self.script["data"], self.beat(t)
        lines = b.get("screen", [])
        if b["role"] == "cta" and t < self.total - 0.55:
            self._title(draw, lines, t, b["start"], (60, 262, 960, 640), 150)
            self._receipt(draw, t)
            return
        self._grid(img, t, b)
        if b["role"] in ("hook", "payoff", "cta"):
            self._title(draw, lines, t, b["start"] if b["role"] != "cta" else 0, (60, 262, 960, 672), 230, instant=b["role"] == "hook")
        else:
            shake = 8 * math.sin(t * 70) * (1 - clamp((t - b["start"] - 0.12) / 0.5)) if b["role"] == "drop" else 0
            size, _ = fit(euro(data["start"], data["unit"]), "big", 860, 290, 120)
            counter(draw, euro(round(self._value(t)), data["unit"]), int(CX + shake), 412, size, INK)
            if b["role"] == "drop":
                self._row(draw, b.get("label", ""), b["amount"], 626, 96, 52, ease((t - b["start"]) / 0.18))
            else:
                size, rows = fit(" · ".join(lines), "bold", WIDTH, 62, 38, 2, 104)
                for i, row in enumerate(rows):
                    y = 626 + (i - (len(rows) - 1) / 2) * size * 1.16
                    draw.text((CX, y), row, font=font("bold", int(size * (1.2 - 0.2 * ease((t - b["start"]) / 0.14)))), fill=ACCENT if b["role"] == "note" else INK, anchor="mm")
            if b["role"] == "drop" and lines:  # dato in più sotto la griglia
                draw.text((CX, 1308), lines[0], font=font("bold", 40), fill=INK, anchor="mm")
        self._falling(img, t)

    def _row(self, draw, label, amount, cy, height, size, k=1.0):
        """Una voce dello scontrino: nome a sinistra, importo tolto a destra."""
        x, half = SAFE[0] - int((1 - k) * 420), height // 2
        draw.rounded_rectangle((x, cy - half, x + WIDTH, cy + half), 18, fill=SURFACE)
        text = f"−{euro(-amount, self.script['data']['unit'])}"
        face = font("big", int(size * 1.3))
        w = face.getlength(text) + 44
        draw.rounded_rectangle((x + WIDTH - w - 10, cy - half + 10, x + WIDTH - 10, cy + half - 10), 12, fill=LOSS)
        draw.text((x + WIDTH - 10 - w / 2, cy), text, font=face, fill=INK, anchor="mm")
        fs, rows = fit(label, "bold", int(WIDTH - w - 60), size, 26)
        draw.text((x + 26, cy), rows[0], font=font("bold", fs), fill=INK, anchor="lm")

    def _receipt(self, draw, t: float) -> None:
        """Domanda finale: tutto lo scontrino in vista, così si commenta la voce giusta."""
        step = min(112, 560 // len(self.steps))
        for i, s in enumerate(self.steps):
            self._row(draw, s["label"], s["amount"], 740 + i * step, step - 16, min(46, step // 2), ease((t - self.beats[-1]["start"] - i * 0.05) / 0.2))

    # -- SU 1.000: mille puntini che si spengono --

    COLS, ROWS, PITCH, TOP = 40, 25, 22.5, 668

    def _init_sm(self):
        self.order = list(range(1000))
        random.Random(self.script["id"]).shuffle(self.order)
        self.rank = {dot: i for i, dot in enumerate(self.order)}
        value = self.script["data"]["start"]
        for b in self.beats:
            b["from"], b["to"] = value, b.get("remain", value)
            value = b["to"]
        self.sprites = {}
        for name, color in (("on", ACCENT), ("off", OFF), ("dying", LOSS)):
            for r in (7.2, 8.4, 9.8):
                big = Image.new("L", (176, 176), 0)
                ImageDraw.Draw(big).ellipse((88 - r * 8, 88 - r * 8, 88 + r * 8, 88 + r * 8), fill=255)
                self.sprites[name, r] = (Image.new("RGB", (22, 22), color), big.resize((22, 22), Image.LANCZOS))

    def _lit(self, t: float) -> float:
        b = self.beat(t)
        start, end = self.script["data"]["start"], self.script["data"]["end"]
        rewind = (t - (self.total - 0.50)) / 0.42
        if rewind > 0:
            return end + (start - end) * ease(rewind)
        if b["from"] == b["to"]:
            return b["to"]
        span = min(1.3, (b["end"] - b["start"]) * 0.6)
        return b["from"] + (b["to"] - b["from"]) * ease((t - b["start"] - 0.2) / span)

    def _draw_sm(self, img, draw, t):
        b, lit = self.beat(t), self._lit(t)
        before = self._lit(max(t - 0.14, 0)) if b["role"] != "hook" else lit
        final = b["role"] in ("payoff", "cta")
        x0 = CX - self.COLS * self.PITCH / 2
        for dot in range(1000):
            row, col = divmod(dot, self.COLS)
            rank = self.rank[dot]
            if rank < lit:
                state, r = "on", 8.4
                if b["role"] == "hook" and math.sin(t * 7 - (row + col) * 0.32) > 0.55:
                    r = 9.8
                elif final and lit < 520 and math.sin(t * 8 + dot) > 0.2:
                    r = 9.8
            elif rank < before:
                state, r = "dying", 9.8
            else:
                state, r = "off", 7.2
            sprite, mask = self.sprites[state, r]
            img.paste(sprite, (int(x0 + col * self.PITCH + self.PITCH / 2 - 11), int(self.TOP + row * self.PITCH)), mask)

        lines = b.get("screen", [])
        if b["role"] == "hook" or final:
            self._title(draw, lines, t, b["start"], (60, 250, 960, 645), 190, instant=b["role"] == "hook")
            return
        size = 230
        counter(draw, c.num_it(round(lit)), CX, 388, size, INK)
        text, color = (b["label"], INK) if b.get("label") else (" ".join(lines), ACCENT)
        fs, rows = fit(text, "bold", WIDTH, 58, 38, 2)
        y = 576 - (len(rows) - 1) * fs * 0.6
        for row in rows:
            draw.text((CX, y), row, font=font("bold", int(fs * (1.2 - 0.2 * ease((t - b["start"]) / 0.14)))), fill=color, anchor="mm")
            y += fs * 1.2

    # -- CHI HA RAGIONE?: due persone, una fascia che si allarga nei momenti forti --

    TALK = {"a": (262, 610), "band": (636, 906), "b": (932, 1280)}
    WIDE = {"a": (262, 412), "band": (438, 1104), "b": (1130, 1280)}

    def _init_cr(self):
        self.faces = {}

    def _wide(self, b: dict) -> bool:
        return b["role"] in ("numbers", "twist", "payoff")

    def _draw_cr(self, img, draw, t):
        b = self.beat(t)
        prev = self.beats[max(b["index"] - 1, 0)]
        k = ease((t - b["start"]) / 0.24) if b["index"] else 1
        old, new = self.WIDE if self._wide(prev) else self.TALK, self.WIDE if self._wide(b) else self.TALK
        box = {name: tuple(int(p + (q - p) * k) for p, q in zip(old[name], new[name])) for name in new}
        speaking = {"side_a": "a", "side_b": "b"}.get(b["role"])
        for side in "ab":
            self._card(img, draw, t, b, side, box[side], speaking)
        y0, y1 = box["band"]
        fill, ink = {"twist": (ACCENT, (11, 11, 11)), "payoff": (INK, (11, 11, 11))}.get(b["role"], (SURFACE, INK))
        draw.rounded_rectangle((40, y0, 980, y1), 24, fill=fill)
        if speaking:
            self._title(draw, [self.script["topic"]], t, b["start"] - 1, (60, y0 + 10, 960, y1 - 10), 128, instant=True)
        elif self._wide(b):
            self._band_lines(draw, b["screen"], t, b["start"], (y0 + 30, y1 - 30), ink)
        else:
            self._title(draw, b["screen"], t, b["start"], (60, y0 + 10, 960, y1 - 10), 128, instant=b["role"] == "hook")

    def _band_lines(self, draw, lines, t, start, span, ink):
        y0, y1 = span
        slot = (y1 - y0) / len(lines)
        for i, line in enumerate(lines):
            k = clamp((t - start - 0.08 - i * 0.55) / 0.16)
            if k <= 0:
                continue
            size, rows = fit(line, "big", 860, 190, 44, 3, int(slot * 0.94))
            size = int(size * (1.2 - 0.2 * ease(k)))
            color = ACCENT if ink == INK and i == len(lines) - 1 else ink
            for j, row in enumerate(rows):
                draw.text((CX, y0 + slot * (i + 0.5) + (j - (len(rows) - 1) / 2) * size * 1.12), row, font=font("big", size), fill=color, anchor="mm")
            if i and len(lines) > 2:
                draw.line((160, y0 + slot * i, 860, y0 + slot * i), fill=mix(ink, SURFACE if ink == INK else INK, 0.8), width=3)

    def _card(self, img, draw, t, b, side, span, speaking):
        person = self.script["cast"][side]
        (y0, y1), x0, x1 = span, 60, 960
        if b["role"] == "hook":  # le carte arrivano dai lati, ma al fotogramma 0 si leggono già
            slide = int(60 * (1 - ease(t / 0.25))) * (-1 if side == "a" else 1)
            x0, x1 = x0 + slide, x1 + slide
        awake = b["role"] in ("hook", "conflict", "cta") or speaking == side
        if speaking == side:
            y0 -= int(6 * abs(math.sin(t * 11)))
        draw.rounded_rectangle((x0, y0, x1, y1), 30, fill=SIDE[side] if awake else mix(SURFACE, SIDE[side], 0.42))
        talking = speaking == side and any(w["start"] <= t < w["end"] for w in b["words"])
        tall = y1 - y0 > 260
        self._face(img, t, side, x1 - (142 if tall else 96), (y0 + y1) // 2, 232 if tall else 128, talking, b)
        room = x1 - x0 - (330 if tall else 236)
        size, rows = fit(person["name"], "big", room, 84, 44)
        said = [x for x in self.beats if x["role"] == f"side_{side}" and x["start"] <= t]
        if not tall:
            draw.text((x0 + 36, y0 + 48), rows[0], font=font("big", min(size, 62)), fill=INK, anchor="lm")
            size, rows = fit(person["tag"], "bold", room, 40, 24)
            draw.text((x0 + 36, y0 + 108), rows[0], font=font("bold", size), fill=INK, anchor="lm")
            return
        draw.text((x0 + 36, y0 + 68), rows[0], font=font("big", size), fill=INK, anchor="lm")
        text = said[-1]["screen"][0] if said else person["tag"]
        size, rows = fit(text, "bold", room, 66 if said else 72, 36, 3, y1 - y0 - 140)
        y = (y0 + 118 + y1 - 14) / 2 - (len(rows) - 1) * size * 0.58
        for row in rows:
            draw.text((x0 + 36, y), row, font=font("bold", size), fill=INK, anchor="lm")
            y += size * 1.16

    def _face(self, img, t, side, cx, cy, size, talking, b):
        """Faccia che parla sulle parole, sbatte gli occhi e cambia espressione."""
        mouth = 0 if not talking else 1 + int(2.99 * abs(math.sin(t * 19)))
        blink = (t + (1.9 if side == "b" else 1.0)) % 2.7 < 0.11
        mood = "angry" if talking or b["role"] in ("hook", "conflict") else "wow" if b["role"] in ("twist", "payoff") else "flat"
        tilt = round(3 * math.sin(t * 7)) if talking else 0
        key = (side, mouth, blink, mood, size, tilt)
        if key not in self.faces:
            face = sprite((240, 240), lambda d, k: self._paint_face(d, k, self.script["cast"][side].get("voice", "f"), mouth, blink, mood), 2)
            self.faces[key] = face.rotate(tilt, Image.BICUBIC).resize((size, size), Image.LANCZOS)
        face = self.faces[key]
        img.paste(face, (int(cx - size / 2), int(cy - size / 2)), face)

    @staticmethod
    def _paint_face(d, k, voice, mouth, blink, mood):
        skin, hair, dark = (255, 214, 120), (43, 33, 30), (30, 24, 22)
        e = lambda x0, y0, x1, y1, fill: d.ellipse((x0 * k, y0 * k, x1 * k, y1 * k), fill=fill)
        if voice == "f":
            e(14, 8, 226, 214, hair)
            d.rounded_rectangle((14 * k, 100 * k, 226 * k, 236 * k), 30 * k, fill=hair)
        else:
            e(24, 6, 216, 150, hair)
        e(32, 34, 208, 222, skin)
        if voice == "f":
            d.pieslice((32 * k, 26 * k, 208 * k, 130 * k), 180, 335, fill=hair)
        else:
            d.pieslice((30 * k, 22 * k, 210 * k, 118 * k), 180, 360, fill=hair)
        for x, sign in ((84, 1), (156, -1)):  # occhi e sopracciglia
            if blink:
                d.line(((x - 14) * k, 122 * k, (x + 14) * k, 122 * k), fill=dark, width=6 * k)
            else:
                e(x - 17, 104, x + 17, 142, (255, 255, 255))
                e(x - 8, 114, x + 10, 136, dark)
            drop = {"angry": 9, "wow": -6, "flat": 0}[mood]
            lift = 8 if mood == "wow" else 0
            d.line(((x - 22 * sign) * k, (92 - lift - drop) * k, (x + 20 * sign) * k, (92 - lift + drop) * k), fill=dark, width=9 * k)
        if mouth:
            h = 8 + mouth * 8
            e(92, 176 - h, 148, 176 + h, (120, 28, 34))
            e(104, 176 + h // 3, 136, 176 + h - 2, (226, 92, 92))
        elif mood == "wow":
            e(108, 164, 132, 192, (120, 28, 34))
        elif mood == "angry":
            d.arc((92 * k, 170 * k, 148 * k, 206 * k), 200, 340, fill=dark, width=7 * k)
        else:
            d.line((96 * k, 178 * k, 144 * k, 174 * k), fill=dark, width=7 * k)


def cover(script: dict, hook: str) -> Image.Image:
    """Copertina: hook leggibile anche nel ritaglio 3:4 della griglia di Instagram (y 240-1680)."""
    beats = [dict(script["hooks"][hook], role="hook", index=0, start=0.0, end=3.0, words=[], chunks=[])]
    if script["format"] == "QR":
        beats[0]["amount"] = 0
    scene = Scene(script, hook, beats)
    img = scene._base(1.0)
    draw = ImageDraw.Draw(img)
    getattr(scene, f"_draw_{scene.format.lower()}")(img, draw, 1.5)
    scene._header(draw)
    return img
