"""Grafica dei tre format, disegnata fotogramma per fotogramma con Pillow.

Tutto ciò che si legge sta in SAFE, il rettangolo che nessuna delle tre app copre con i suoi comandi
(growth/library/presets.json). Dall'alto: avanzamento, la domanda del video, STAGE per titoli e grafica, sottotitoli, fonte.

Chi guarda deve sapere in ogni momento di che cosa si parla, che cosa fare e come: la domanda resta in alto dalla seconda
frase in poi, la parte «todo» è una scheda con i passi numerati, la domanda finale mostra un commento d'esempio.
"""
from __future__ import annotations

import math
import random
import re
from functools import lru_cache
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from pipelines import common as c
from pipelines.video_factory.presets import RHYTHM, VIDEO, H, W, color, safe_area

FPS = VIDEO["fps"]
BROLL_ROLES = ("hook", "setup", "conflict")  # la clip sta sotto all'inizio, poi parla il grafico
LONG_BEAT = RHYTHM["long_beat_s"]  # oltre, si aggiunge un taglio a metà: mai più di 4 s senza cambio
STRIKE_AT = 0.55  # secondi prima di barrare la frase fatta: il tempo di leggerla
LOOP_S = 0.55  # gli ultimi istanti: tutto torna com'era al primo fotogramma
SAFE = LEFT, TOP, RIGHT, BOTTOM = safe_area()
CX = (LEFT + RIGHT) // 2
WIDTH = RIGHT - LEFT
PROGRESS_Y, HEADER_Y = TOP + 10, TOP + 54
HEAD = (TOP + 28, TOP + 144)  # la domanda del video, una o due righe
STAGE = (TOP + 88, BOTTOM - 168)  # apertura e domanda finale: sopra c'è solo un'etichetta
BODY = (HEAD[1] + 18, STAGE[1])  # tutto il resto, sotto la domanda del video
CAPTION_Y, SOURCE_Y = BOTTOM - 98, BOTTOM - 18

SURFACE, INK, INK2, OFF = color("surface"), color("ink"), color("muted"), color("off")
ACCENT = color("accent")  # ciò che resta acceso, parola in corso, avanzamento
LOSS = color("loss")  # solo per ciò che si perde, sempre con il segno meno
SIDE = {"a": color("side_a"), "b": color("side_b")}  # coppie verificate per i daltonici
NOTE = SIDE["a"]  # banconota che resta; quella persa è LOSS
BLACK, GREY, WAITING = (11, 11, 11), (112, 116, 126), (172, 175, 184)  # sui fondi chiari: testo, didascalie, passi non ancora detti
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
    """A capo per parole. Un importo resta intero: mai «15» su una riga e «€» su quella dopo."""
    lines, line = [], ""
    for word in re.findall(r"[-−+]?[\d.,]+ €\S*|\S+", text):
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


def stack(lines, name: str, max_w: int, size: int, smallest: int, max_h: int):
    """Righe scritte una per una: ciascuna resta sulla sua riga, tutte dello stesso corpo. Una riga sola può andare a capo."""
    if len(lines) < 2:
        return fit(" ".join(lines), name, max_w, size, smallest, 2, max_h)
    return min(fit(line, name, max_w, size, smallest, 1, max_h // len(lines))[0] for line in lines), tuple(lines)


def euro(value: float, unit: str) -> str:
    return f"{c.num_it(value)}%" if unit == "%" else f"{c.num_it(value)} €"


def counter(draw, text: str, x: float, cy: int, size: int, fill, side: str = "m") -> None:
    """Numero grande con celle fisse per le cifre: scorre senza tremare. x è il centro, o il bordo destro con side="r"."""
    ft = font("big", size)
    cell = ft.getlength("0")
    widths = [cell if ch.isdigit() else ft.getlength(ch) for ch in text]
    x -= sum(widths) / (1 if side == "r" else 2)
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


def race(hook: dict, steps: list, start: float) -> list:
    """Apertura CONTO_IN_CORSO: [(secondo, prima, dopo)] per ogni calo nominato nell'hook, dalla parola che lo annuncia."""
    out, amounts, value = [], [-s["amount"] for s in steps], start
    if hook.get("pattern") != "CONTO_IN_CORSO":
        return out
    for i, word in enumerate(hook["words"]):
        hit = next((n for n in c.numbers_in(word["text"]) if n in amounts), None)
        if hit:
            amounts.remove(hit)
            out.append((hook["words"][max(i - 1, 0)]["start"], value, value - hit))
            value -= hit
    return out


def reply_at(beat: dict) -> float | None:
    """Apertura CONFLITTO_DIRETTO: il secondo in cui attacca la seconda battuta."""
    words = beat["words"] if beat.get("pattern") == "CONFLITTO_DIRETTO" else []
    return next((b["start"] for a, b in zip(words, words[1:]) if a["text"].endswith("»") and b["text"].startswith("«")), None)


def plain(text: str) -> set:
    """Le parole che contano, ridotte all'inizio: «prezzi» e «prezzo» sono la stessa."""
    text = text.lower().translate(str.maketrans("àèéìòóù", "aeeioou"))
    return {w[:5] for w in re.findall(r"[a-z]{4,}|\d[\d.,]*", text)}


def steps_at(beat: dict) -> list:
    """Quando la voce arriva a ogni riga: all'inizio del pezzo di frase che la nomina, fra una pausa e l'altra.
    Se non la nomina, le righe che restano si dividono il tempo che resta."""
    words, steps = beat["words"], beat["screen"]
    pieces, fresh = [], True
    for word in words:
        if fresh:
            pieces.append([word["start"], ""])
        pieces[-1][1] += " " + word["text"]
        fresh = bool(re.search(r"[.,:;?!]»?$", word["text"]))
    out, at = [], 0
    for n, step in enumerate(steps):
        shared = [len(plain(step) & plain(text)) for _, text in pieces[at:]]  # il pezzo che ha più parole in comune con il passo
        if pieces and not n:
            out.append(pieces[0][0])
            at = 1 if len(pieces) >= len(steps) else 0
        elif any(shared):
            at += shared.index(max(shared)) + 1
            out.append(max(pieces[at - 1][0], out[-1] + 0.3))
        else:
            last = out[-1] if out else beat["start"]
            out.append(last + (beat["end"] - last) / (len(steps) - n + 1))
    return out


def page(beat: dict, t: float) -> tuple:
    """Le righe da mostrare adesso e da quando: due alla volta, al passo della voce."""
    lines = beat.get("screen", [])
    if len(lines) < 3:
        return lines, beat["start"]
    starts = [beat["start"], *steps_at(beat)[2::2]]
    n = max(i for i, at in enumerate(starts) if at <= max(t, beat["start"]))
    return lines[2 * n : 2 * n + 2], starts[n]


@lru_cache(maxsize=1)
def avatar() -> Image.Image:
    """Il volto di chi commenta nell'esempio."""
    return sprite((240, 240), lambda d, k: Scene._paint_face(d, k, "f", 0, False, "flat"), 2).resize((72, 72), Image.LANCZOS)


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
        self._leftovers = getattr(self, f"_leftovers_{self.format.lower()}")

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

    def pen(self, img: Image.Image) -> ImageDraw.ImageDraw:
        return ImageDraw.Draw(img)

    def _header(self, draw, role: str = "hook", since: float = 1.0) -> None:
        """Sull'apertura il nome della serie: il tema è già scritto in grande. Poi la domanda del video, che resta lì fino alla risposta
        e al «fai così». Alla fine un fumetto: adesso parla chi guarda."""
        if role in ("hook", "cta"):
            name, ft = "TOCCA A TE" if role == "cta" else c.FORMATS[self.format].upper(), font("bold", 32)
            w = ft.getlength(name) + 36
            if role == "cta":
                draw.polygon([(LEFT + 26, HEADER_Y + 20), (LEFT + 66, HEADER_Y + 20), (LEFT + 28, HEADER_Y + 40)], fill=ACCENT)
            draw.rounded_rectangle((LEFT, HEADER_Y - 25, LEFT + w, HEADER_Y + 25), 12, fill=ACCENT)
            draw.text((LEFT + w / 2, HEADER_Y), name, font=ft, fill=BLACK, anchor="mm")
            return
        y0, y1 = HEAD
        size, rows = fit(self.script["topic"], "bold", WIDTH - 34, 52, 30, 2, y1 - y0)
        x = LEFT - int(60 * (1 - ease(since / 0.25)))
        draw.rounded_rectangle((x, y0 + 4, x + 10, y1 - 4), 5, fill=ACCENT)
        for i, row in enumerate(rows):
            draw.text((x + 32, (y0 + y1) / 2 + (i - (len(rows) - 1) / 2) * size * 1.14), row, font=font("bold", size), fill=INK, anchor="lm")

    def _progress(self, draw, t: float) -> None:
        x0, x1, y = LEFT, RIGHT, PROGRESS_Y
        draw.rounded_rectangle((x0, y - 4, x1, y + 4), 4, fill=OFF)
        draw.rounded_rectangle((x0, y - 4, x0 + max(8, (x1 - x0) * clamp(t / self.total)), y + 4), 4, fill=ACCENT)
        for b in self.beats[1:]:
            x = x0 + (x1 - x0) * b["start"] / self.total
            draw.rectangle((x - 2, y - 4, x + 2, y + 4), fill=SURFACE)

    def _source(self, draw) -> None:
        size, lines = fit(self.script["source_line"], "semi", WIDTH, 28, 20)
        draw.text((LEFT, SOURCE_Y), lines[0], font=font("semi", size), fill=INK if self.format == "CR" else INK2, anchor="lm")

    def _captions(self, draw, t: float) -> None:
        """Poche parole alla volta, quella pronunciata in giallo."""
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

    def _title(self, draw, lines, t: float, start: float, box, big: int = 190, instant: bool = False, wait: float = 0.32, struck: float = 0.0) -> None:
        """Righe grandi che entrano una dopo l'altra, a distanza di wait. La prima è già ferma al fotogramma 0.
        struck: quanta parte della prima riga è già barrata, da 0 a 1."""
        x0, y0, x1, y1 = box
        slot = (y1 - y0) / len(lines)
        for i, line in enumerate(lines):
            delay = 0 if (i == 0 and instant) else 0.10 + i * wait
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
                if struck and i == 0:
                    half = font("big", size).getlength(row) / 2 + 12
                    left, thick = (x0 + x1) / 2 - half, max(12, size // 9)
                    draw.line((left, y + size * 0.07, left + 2 * half * struck, y + size * (0.07 - 0.10 * struck)), fill=LOSS, width=thick)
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
        img, b, ending = self._base(t), self.beat(t), t >= self.total - LOOP_S
        draw = self.pen(img)
        if b["role"] == "todo":
            if self.format == "CR":
                for side, span in (("a", (0, H // 2)), ("b", (H // 2, H))):
                    draw.rectangle((0, span[0], W, span[1]), fill=self._field(b, side, None))
            self._todo(draw, b, t)
        elif b["role"] == "cta" and not ending and self.format != "CR":  # nei dilemmi le due persone restano ai lati della domanda
            self._ask(img, draw, b, t, (LEFT, STAGE[0], RIGHT, STAGE[1]))
        else:
            getattr(self, f"_draw_{self.format.lower()}")(img, draw, t)
        self._leftovers(img, t)
        img = self._finish(img, t)
        if b["role"] in ("payoff", "twist"):  # lampo sul momento forte
            flash = 0.30 * (1 - (t - b["start"]) / 0.12)
            if flash > 0:
                img = Image.blend(img, Image.new("RGB", (W, H), (255, 255, 255)), flash)
        draw = self.pen(img)
        self._header(draw, "hook" if ending and b["role"] == "cta" else b["role"], t - self.beats[min(1, len(self.beats) - 1)]["start"])
        self._source(draw)
        self._captions(draw, t)
        self._progress(draw, t)
        return img

    # -- le due schede uguali per tutti i format: che cosa fare, che cosa scrivere --

    PAPER_H = 218  # il documento disegnato nella scheda «fai così»

    def _todo(self, draw, b: dict, t: float) -> None:
        """«Fai così»: due o tre passi numerati, in vista da subito: quello di cui parla la voce si accende.
        look è il foglio da aprire, con la riga da cercare: si evidenzia al passo look["at"], di solito il secondo."""
        rise = int(140 * (1 - ease((t - b["start"]) / 0.28)))
        x0, x1, y0, y1 = LEFT - 20, RIGHT + 20, BODY[0] + 8 + rise, BODY[1] + rise
        draw.rounded_rectangle((x0, y0, x1, y1), 36, fill=INK)
        ft = font("big", 62)
        w = ft.getlength("FAI COSÌ") + 52
        draw.rounded_rectangle((x0 + 28, y0 + 26, x0 + 28 + w, y0 + 118), 18, fill=ACCENT)
        draw.text((x0 + 28 + w / 2, y0 + 72), "FAI COSÌ", font=ft, fill=BLACK, anchor="mm")
        look, times = b.get("look"), steps_at(b)
        top, bottom = y0 + 136, y1 - 24 - (self.PAPER_H + 12 if look else 0)
        slot, room = (bottom - top) / len(times), x1 - x0 - 28 - 84 - 32
        size = min(fit(step, "bold", room, 62, 34, 3, int(slot * 0.92))[0] for step in b["screen"])
        for i, (step, at) in enumerate(zip(b["screen"], times)):
            on = t >= at
            cx, cy, r = x0 + 28 + 36, top + slot * (i + 0.5), 36 * (pop((t - at) / 0.22) if on else 0.92)
            draw.ellipse((cx - r, cy - r, cx + r, cy + r), fill=ACCENT if on else WAITING)
            draw.text((cx, cy), str(i + 1), font=font("big", max(int(46 * r / 36), 1)), fill=BLACK if on else INK, anchor="mm")
            rows = balance(step, font("bold", size), room)
            for j, row in enumerate(rows):
                draw.text((x0 + 28 + 92, cy + (j - (len(rows) - 1) / 2) * size * 1.12), row, font=font("bold", size), fill=BLACK if on else WAITING, anchor="lm")
        if look:
            self._paper(draw, look, (x0 + 28, y1 - 24 - self.PAPER_H, x1 - 28, y1 - 24), t - times[min(look.get("at", 2), len(times)) - 1])

    def _paper(self, draw, look: dict, box: tuple, since: float) -> None:
        """Un foglio come quello vero, con la riga da cercare passata con l'evidenziatore."""
        x0, y0, x1, y1 = box
        draw.rounded_rectangle((x0, y0, x1, y1), 16, fill=(255, 255, 255), outline=(196, 199, 206), width=3)
        draw.text((x0 + 26, y0 + 34), look["title"], font=font("bold", fit(look["title"], "bold", x1 - x0 - 52, 30, 20)[0]), fill=GREY, anchor="lm")
        for y, share in ((y0 + 70, 0.72), (y1 - 26, 0.55)):
            draw.rounded_rectangle((x0 + 26, y - 6, x0 + 26 + (x1 - x0 - 52) * share, y + 6), 6, fill=(222, 224, 229))
        mid, half = (y0 + 88 + y1 - 44) / 2, (y1 - 44 - y0 - 88) / 2
        mark = ease((since - 0.1) / 0.4)
        if mark > 0:
            draw.rounded_rectangle((x0 + 14, mid - half, x0 + 14 + (x1 - x0 - 28) * mark, mid + half), 12, fill=mix(ACCENT, INK, 0.45))
        value = font("big", 56)
        w = value.getlength(look["value"])
        draw.text((x1 - 34, mid), look["value"], font=value, fill=BLACK if mark > 0.9 else WAITING, anchor="rm")
        size, rows = fit(look["row"], "bold", int(x1 - x0 - w - 100), 46, 28, 2, int(half * 2))
        for j, row in enumerate(rows):
            draw.text((x0 + 34, mid + (j - (len(rows) - 1) / 2) * size * 1.1), row, font=font("bold", size), fill=BLACK if mark > 0 else GREY, anchor="lm")

    def _ask(self, img, draw, b: dict, t: float, box: tuple) -> None:
        """La domanda finale: che cosa scrivere, con un commento d'esempio che si scrive da solo e la freccia verso i comandi dell'app.
        Se si chiede che cosa manca dal conto, il conto resta in vista."""
        x0, y0, x1, y1 = box
        bill = self.steps if self.format == "QR" and self.script["comment_trigger"]["pattern"] == "COSA_MANCA" else []
        step, note = min(72, 320 // max(len(bill), 1)), max(min(280, int((y1 - y0) * 0.42)), 216)
        middle = y1 - note - 20 - step * len(bill)
        self._title(draw, b["screen"], t, b["start"], (x0, y0, x1, middle - 8), 150)
        for i, s in enumerate(bill):
            self._row(draw, s["label"], s["amount"], middle + step // 2 + i * step, step - 10, min(42, step // 2 + 6), ease((t - b["start"] - i * 0.05) / 0.2))
        self._comment(img, draw, b.get("example", ""), t - b["start"] - 0.35, (x0, y1 - note, x1, y1))

    def _comment(self, img, draw, text: str, since: float, box: tuple) -> None:
        k = pop(since / 0.25)
        if not text or k <= 0:
            return
        x0, y0, x1, y1 = box
        grow = int((1 - k) * 30)
        draw.rounded_rectangle((x0 + grow, y0 + grow, x1 - grow, y1 - grow), 34, fill=INK)
        if k < 0.9:
            return
        face, pad = avatar(), 24 if y1 - y0 > 240 else 12
        img.paste(face, (x0 + 26, y0 + pad), face)
        draw.text((x0 + 26 + 84, y0 + pad + 38), "UN COMMENTO D'ESEMPIO", font=font("bold", 30), fill=GREY, anchor="lm")
        size, rows = fit(text, "bold", x1 - x0 - 170, 58, 36, 2, y1 - y0 - pad - 90)
        left, count = max(int((since - 0.2) * 36), 0), len(rows)
        middle = (y0 + pad + 78 + y1 - 14) / 2
        for i, row in enumerate(rows):
            shown, left = row[:left], max(left - len(row), 0)
            if shown:
                draw.text((x0 + 34, middle + (i - (count - 1) / 2) * size * 1.16), shown, font=font("bold", size), fill=BLACK, anchor="lm")
        push = 8 * math.sin(since * 6)  # la freccia indica dove stanno i comandi in tutte e tre le app
        cx, cy = x1 - 66 + push, middle
        draw.ellipse((cx - 44, cy - 44, cx + 44, cy + 44), fill=ACCENT)
        draw.line((cx - 20, cy, cx + 14, cy), fill=BLACK, width=11)
        draw.polygon([(cx + 6, cy - 22), (cx + 28, cy), (cx + 6, cy + 22)], fill=BLACK)

    # -- QUANTO RESTA: una griglia di banconote che cadono, il contatore che scende --

    GRID_H, NOTE_LINE = 466, 54  # altezza della griglia; spazio per il dato in più, quando c'è
    NOTES_ROW, PILE_H = 8, 430  # il mucchio delle banconote perse, in fondo allo schermo: quante per strato, altezza massima

    def _init_qr(self):
        data = self.script["data"]
        value = data["start"]
        self.cells = 100 if data["unit"] == "€" else int(data["start"])
        extra = self.NOTE_LINE if any(b["role"] == "drop" and b.get("screen") for b in self.beats) else 0
        self.grid_top, self.grid_end = STAGE[1] - self.GRID_H, STAGE[1] - extra
        self.col, self.row = WIDTH / 10, (self.grid_end - self.grid_top) / 10
        w, h = self.note_size = int(self.col) - 8, int(self.row) - 6
        self.steps = []
        for b in self.beats:
            b["from"], b["to"] = value, value + b.get("amount", 0)
            if b["role"] == "drop":
                self.steps.append(b)
            value = b["to"]
        self.race = race(self.beats[0], self.steps, data["start"])
        deep = min(50, self.PILE_H * self.NOTES_ROW / self.cells)

        def rain(steps: list, piled: bool) -> list:
            """Una caduta per banconota persa: (istante, cella, arrivo x, arrivo y, durata, rotazione). Fanno mucchio o escono dallo schermo."""
            rng, out = random.Random(self.script["id"]), []
            for start, before, after in steps:
                gone = [i for i in range(self.cells) if self._left(i, before) > 0 and self._left(i, after) == 0][::-1]
                for k, i in enumerate(gone or [max(int(self._units(after)), 0)]):
                    layer, place = divmod(len(out), self.NOTES_ROW)
                    x = (place * 5 % self.NOTES_ROW + 0.5) * W / self.NOTES_ROW + rng.uniform(-30, 30)
                    y = H - 56 - layer * deep + rng.uniform(-10, 10) if piled else H + 160
                    drop = y - self._spot(i)[1] - h / 2
                    out.append((start + 0.12 + 0.55 * k / max(len(gone), 1), i, x, y, (420 + math.sqrt(420**2 + 6800 * drop)) / 3400, rng.uniform(-420, 420)))
            return out

        self.falls = rain([(s["start"], s["from"], s["to"]) for s in self.steps], True)
        self.early = rain([(at - 0.12, before, after) for at, before, after in self.race], False)

        def note(fill, line, zoom: float = 1.0) -> Image.Image:
            def paint(d, k):
                k *= zoom
                d.rounded_rectangle((2 * k, 2 * k, (w - 2) * k, (h - 2) * k), 7 * k, fill=fill)
                d.rounded_rectangle((6 * k, 6 * k, (w - 6) * k, (h - 6) * k), 4 * k, outline=line, width=int(2 * k))
                r = h * 0.26
                d.ellipse(((w / 2 - r) * k, (h / 2 - r) * k, (w / 2 + r) * k, (h / 2 + r) * k), fill=line)
                d.text((w / 2 * k, h / 2 * k), data["unit"], font=font("bold", int(h * 0.4 * k)), fill=fill, anchor="mm")

            return sprite((int(w * zoom), int(h * zoom)), paint)

        def hollow(d, k):
            d.rounded_rectangle((3 * k, 3 * k, (w - 3) * k, (h - 3) * k), 7 * k, fill=(24, 26, 32), outline=OFF, width=2 * k)

        turned = lambda image: [image.rotate(a, Image.BICUBIC, expand=True) for a in range(0, 360, 15)]
        self.note = note(NOTE, mix(NOTE, INK, 0.55))
        self.hole = sprite((w, h), hollow)
        self.spin = [turned(note(LOSS, mix(LOSS, INK, 0.45), zoom)) for zoom in (1.0, 1.2, 1.4, 1.6)]  # cadendo si avvicina
        self.fallen = turned(note(mix(LOSS, SURFACE, 0.35), mix(LOSS, INK, 0.15), 1.6))

    def _units(self, value: float) -> float:
        return value / self.script["data"]["start"] * self.cells

    def _left(self, cell: int, value: float) -> float:
        """Quanta parte della banconota resta (0-1): anche i cali piccoli si vedono giusti."""
        return round(clamp(self._units(value) - cell), 3)

    def _spot(self, cell: int) -> tuple:
        rows = math.ceil(self.cells / 10)
        top = self.grid_top + (10 - rows) * self.row / 2
        return int(LEFT + 4 + cell % 10 * self.col), int(top + 3 + (rows - 1 - cell // 10) * self.row)

    def _value(self, t: float) -> float:
        b = self.beat(t)
        if self.race and b["index"] == 0:
            return self.script["data"]["start"] + sum((after - before) * ease((t - at) / 0.55) for at, before, after in self.race)
        if self.race and b["index"] == 1:  # il conto si riavvolge e riparte da capo
            return b["to"] + (self.race[-1][2] - b["to"]) * (1 - ease((t - b["start"]) / 0.4))
        if b["role"] != "drop":
            return b["to"]
        return b["from"] + (b["to"] - b["from"]) * ease((t - b["start"] - 0.12) / 0.70)

    def _grid(self, img, t: float, b: dict) -> None:
        back = (t - (self.total - LOOP_S)) / 0.40  # loop: le banconote tornano al loro posto
        racing = self.race and b["index"] == 0
        before, after = (self.script["data"]["start"], self.race[-1][2]) if racing else (b["from"], b["to"])
        if self.race and b["index"] == 1:
            after = self._value(t)
        released = {fall[1]: fall[0] for fall in (self.early if racing else self.falls)}
        w, h = self.note_size
        for i in range(self.cells):
            x, y = self._spot(i)
            left = self._left(i, after)
            if released.get(i, -1) > t and (racing or b["role"] == "drop"):
                left = self._left(i, before)
            if back > 0 and i < self.cells * (0.2 + back * 1.1):
                left = 1.0
            if left < 1:
                img.paste(self.hole, (x, y), self.hole)
            if left > 0:
                lift = 0
                if b["role"] in ("hook", "setup"):  # onda: qualcosa si muove dal primo fotogramma
                    lift = int(9 * max(0.0, math.sin(t * 8 + 0.9 - (i % 10) * 0.45 - (i // 10) * 0.3)))
                piece = self.note if left == 1 else self.note.crop((0, 0, max(6, int(w * left)), h))
                img.paste(piece, (x, y - lift), piece)

    def _falling(self, img, t: float) -> None:
        back = clamp((t - (self.total - LOOP_S)) / 0.40)  # loop: il mucchio si svuota mentre la griglia si riempie
        falls = self.early if t < self.beats[0]["end"] else self.falls
        for n, (at, cell, end_x, end_y, length, spin) in enumerate(falls):
            age = t - at
            if age < 0 or n >= len(falls) * (1 - back):
                continue
            if age >= length:
                piece, x, y, seen = self.fallen[int(spin * length // 15) % 24], end_x, end_y, 1.0
            else:
                x, y = self._spot(cell)
                x, y = x + self.note_size[0] / 2, y + self.note_size[1] / 2
                x, y = x + (end_x - x) * age / length, y - 420 * age + 1700 * age * age
                piece = self.spin[int(3.99 * age / length)][int(spin * age // 15) % 24]
                seen = 1 - 0.8 * clamp(1 - max(CAPTION_Y - 40 - y, y - SOURCE_Y, 0) / 90)  # quasi trasparente dietro sottotitoli e fonte
            mask = piece.getchannel("A") if seen == 1 else piece.getchannel("A").point(lambda a, k=seen: int(a * k))
            img.paste(piece, (int(x - piece.width / 2), int(y - piece.height / 2)), mask)

    def _draw_qr(self, img, draw, t):
        data, b = self.script["data"], self.beat(t)
        lines = b.get("screen", [])
        self._grid(img, t, b)
        if b["role"] in ("hook", "cta"):  # negli ultimi istanti si rivede il primo fotogramma: il video ricomincia senza stacco
            lines, start = (lines, b["start"]) if b["role"] == "hook" else (self.beats[0]["screen"], t)
            if self.race:
                counter(draw, euro(round(self._value(t) if b["role"] == "hook" else data["start"]), data["unit"]), CX, STAGE[0] + 84, 178, INK)
                self._title(draw, lines, t, start, (LEFT, STAGE[0] + 182, RIGHT, self.grid_top - 12), 96, instant=True)
            else:
                self._title(draw, lines, t, start, (LEFT, STAGE[0], RIGHT, self.grid_top - 14), 230, instant=True)
        elif b["role"] == "payoff":
            self._title(draw, lines, t, b["start"], (LEFT, BODY[0], RIGHT, self.grid_top - 14), 200)
        else:
            shake = 8 * math.sin(t * 70) * (1 - clamp((t - b["start"] - 0.12) / 0.5)) if b["role"] == "drop" else 0
            middle, line_y = BODY[0] + 74, self.grid_top - 62
            size, _ = fit(euro(data["start"], data["unit"]), "big", int(WIDTH * 0.62), 158, 90)
            counter(draw, euro(round(self._value(t)), data["unit"]), RIGHT + shake, middle, size, INK, "r")
            room = int(WIDTH - font("big", size).getlength(euro(data["start"], data["unit"])) - 40)
            fs, rows = fit(data["label"], "bold", room, 56, 30, 2, 130)  # che cosa conta il numero qui accanto
            for i, row in enumerate(rows):
                draw.text((LEFT, middle + (i - (len(rows) - 1) / 2) * fs * 1.14), row, font=font("bold", fs), fill=INK, anchor="lm")
            if b["role"] == "drop":
                self._row(draw, b.get("label", ""), b["amount"], line_y, 92, 50, ease((t - b["start"]) / 0.18))
            else:
                shown, since = page(b, t)
                size, rows = stack(shown, "bold", WIDTH, 60, 36, 104)
                for i, row in enumerate(rows):
                    y = line_y + (i - (len(rows) - 1) / 2) * size * 1.16
                    draw.text((CX, y), row, font=font("bold", int(size * (1.2 - 0.2 * ease((t - since) / 0.14)))), fill=ACCENT if b["role"] == "note" or since > b["start"] else INK, anchor="mm")
            if b["role"] == "drop" and lines:  # dato in più sotto la griglia
                draw.text((CX, self.grid_end + self.NOTE_LINE // 2 + 4), lines[0], font=font("bold", 40), fill=INK, anchor="mm")

    def _row(self, draw, label, amount, cy, height, size, k=1.0):
        """Una voce dello scontrino: nome a sinistra, importo tolto a destra."""
        x, half = LEFT - int((1 - k) * 420), height // 2
        draw.rounded_rectangle((x, cy - half, x + WIDTH, cy + half), 18, fill=SURFACE)
        text = f"−{euro(-amount, self.script['data']['unit'])}"
        face = font("big", int(size * 1.3))
        w = face.getlength(text) + 44
        draw.rounded_rectangle((x + WIDTH - w - 10, cy - half + 10, x + WIDTH - 10, cy + half - 10), 12, fill=LOSS)
        draw.text((x + WIDTH - 10 - w / 2, cy), text, font=face, fill=INK, anchor="mm")
        fs, rows = fit(label, "bold", int(WIDTH - w - 60), size, 26)
        draw.text((x + 26, cy), rows[0], font=font("bold", fs), fill=INK, anchor="lm")

    def _leftovers_qr(self, img, t: float) -> None:
        """Ciò che è caduto resta in fondo allo schermo anche quando ci sono le schede."""
        self._falling(img, t)

    # -- SU 1.000: mille puntini che si spengono --

    COLS, ROWS, PITCH = 40, 25, 20
    SMALL, DOT, BIG = 6.4, 7.5, 8.8  # raggi: spento, acceso, in evidenza
    DOTS_TOP = BODY[1] - ROWS * PITCH
    DOTS_ROW, FALL_S = 60, 0.7  # puntini per strato in fondo allo schermo, secondi di caduta

    def _init_sm(self):
        self.order = list(range(1000))
        random.Random(self.script["id"]).shuffle(self.order)
        self.rank = {dot: i for i, dot in enumerate(self.order)}
        value = self.script["data"]["start"]
        for b in self.beats:
            b["from"], b["to"] = value, b.get("remain", value)
            value = b["to"]
        self.fall = []  # (istante, puntino) in ordine: chi si spegne cade in fondo e forma uno strato
        for b in self.beats:
            begin, span = self._change(b)
            for rank in range(b["from"] - 1, b["to"] - 1, -1):
                done = (b["from"] - rank) / (b["from"] - b["to"])
                self.fall.append((begin + span * (1 - (1 - done) ** (1 / 3)), self.order[rank]))
        shuffled = random.Random(self.script["id"])
        self.pile = []
        while len(self.pile) < len(self.fall):
            layer = len(self.pile) // self.DOTS_ROW
            places = list(range(self.DOTS_ROW))
            shuffled.shuffle(places)
            self.pile += [((x + 0.5) * W / self.DOTS_ROW, H - 12 - layer * 18) for x in places]
        self.sprites = {}
        for name, fill in (("on", ACCENT), ("off", OFF), ("dying", LOSS), ("fallen", mix(LOSS, SURFACE, 0.45))):
            for r in (self.SMALL, self.DOT, self.BIG):
                big = Image.new("L", (176, 176), 0)
                ImageDraw.Draw(big).ellipse((88 - r * 8, 88 - r * 8, 88 + r * 8, 88 + r * 8), fill=255)
                self.sprites[name, r] = (Image.new("RGB", (22, 22), fill), big.resize((22, 22), Image.LANCZOS))

    @staticmethod
    def _change(b: dict) -> tuple:
        """Quando cominciano a cambiare i puntini di un beat e in quanto tempo. Nell'hook subito: è il primo movimento che si vede."""
        return b["start"] + (0.2 if b["index"] else 0.0), min(1.3, (b["end"] - b["start"]) * 0.6)

    def _lit(self, t: float) -> float:
        b = self.beat(t)
        start, end = self.script["data"]["start"], self.script["data"]["end"]
        rewind = (t - (self.total - 0.50)) / 0.42
        if rewind > 0:
            return end + (start - end) * ease(rewind)
        if b["from"] == b["to"]:
            return b["to"]
        begin, span = self._change(b)
        return b["from"] + (b["to"] - b["from"]) * ease((t - begin) / span)

    def _leftovers_sm(self, img, t: float) -> None:
        self._pile(img, t, CX - self.COLS * self.PITCH / 2, self._lit(t))

    def _pile(self, img, t: float, x0: float, lit: float) -> None:
        gone = self.script["data"]["start"] - lit  # nel riavvolgimento finale lo strato si svuota
        for n, (at, dot) in enumerate(self.fall):
            age = (t - at) / self.FALL_S
            if age < 0 or n >= gone:
                break
            (x, y), name = self.pile[n], "fallen"
            if age < 1:
                row, col = divmod(dot, self.COLS)
                a, b = x0 + (col + 0.5) * self.PITCH, self.DOTS_TOP + (row + 0.5) * self.PITCH
                x, y, name = a + (x - a) * age, b + (y - b) * age * age, "dying"
                if CAPTION_Y - 62 < y < SOURCE_Y + 18:
                    continue  # non passa sopra le parole
            sprite, mask = self.sprites[name, self.DOT]
            img.paste(sprite, (int(x - 11), int(y - 11)), mask)

    def _draw_sm(self, img, draw, t):
        b, lit = self.beat(t), self._lit(t)
        before = self._lit(max(t - 0.14, 0))
        final = b["role"] == "payoff"
        x0 = CX - self.COLS * self.PITCH / 2
        for dot in range(1000):
            row, col = divmod(dot, self.COLS)
            rank = self.rank[dot]
            if rank < lit:
                state, r = "on", self.DOT
                if b["role"] == "hook" and math.sin(t * 7 - (row + col) * 0.32) > 0.55:
                    r = self.BIG
                elif final and lit < 520 and math.sin(t * 8 + dot) > 0.2:
                    r = self.BIG
            elif rank < before:
                state, r = "dying", self.BIG
            else:
                state, r = "off", self.SMALL
            sprite, mask = self.sprites[state, r]
            img.paste(sprite, (int(x0 + (col + 0.5) * self.PITCH - 11), int(self.DOTS_TOP + (row + 0.5) * self.PITCH - 11)), mask)

        lines = b.get("screen", [])
        if b["role"] in ("hook", "cta"):  # negli ultimi istanti si rivede il primo fotogramma
            struck = ease((t - STRIKE_AT) / 0.3) if b.get("pattern") == "SMENTITA" else 0.0
            lines, start = (lines, b["start"]) if b["role"] == "hook" else (self.beats[0]["screen"], t)
            self._title(draw, lines, t, start, (LEFT, STAGE[0], RIGHT, self.DOTS_TOP - 14), 190, instant=True, struck=struck)
            return
        if final:
            self._title(draw, lines, t, b["start"], (LEFT, BODY[0], RIGHT, self.DOTS_TOP - 14), 170)
            return
        counter(draw, c.num_it(round(lit)), CX, BODY[0] + 66, 150, INK)
        shown, since = ([b["label"]], b["start"]) if b.get("label") else page(b, t)
        color = INK if b.get("label") else ACCENT
        fs, rows = stack(shown, "bold", WIDTH, 52, 32, 96)
        y = self.DOTS_TOP - (58 if len(rows) == 1 else 52) - (len(rows) - 1) * fs * 0.6
        for row in rows:
            draw.text((CX, y), row, font=font("bold", int(fs * (1.2 - 0.2 * ease((t - since) / 0.14)))), fill=color, anchor="mm")
            y += fs * 1.2

    # -- CHI HA RAGIONE?: due persone, una fascia che si allarga nei momenti forti --

    def _init_cr(self):
        self.faces = {}

    def _leftovers_cr(self, img, t: float) -> None:
        """Qui non cade niente."""

    @staticmethod
    def _wide(b: dict) -> bool:
        return b["role"] in ("numbers", "twist", "payoff", "todo", "cta")

    def _places(self, b: dict) -> dict:
        """Le due persone e la fascia in mezzo, che si allarga quando contano le cifre o la domanda."""
        (top, bottom), gap = {"hook": STAGE, "cta": (STAGE[0] + 14, STAGE[1])}.get(b["role"], BODY), 22
        tall = (132 if b["role"] == "cta" else 122) if self._wide(b) else (276 if b["role"] == "hook" else 252)
        return {"a": (top, top + tall), "band": (top + tall + gap, bottom - tall - gap), "b": (bottom - tall, bottom)}

    def _draw_cr(self, img, draw, t):
        b, k = self.beat(t), 1.0
        prev = self.beats[max(b["index"] - 1, 0)]
        if b["index"]:
            k = ease((t - b["start"]) / 0.24)
        if b["role"] == "cta" and t >= self.total - LOOP_S:  # negli ultimi istanti si rivede il primo fotogramma
            prev, b, k = b, self.beats[0], ease((t - self.total + LOOP_S) / 0.24)
        old, new = self._places(prev), self._places(b)
        box = {name: tuple(int(p + (q - p) * k) for p, q in zip(old[name], new[name])) for name in new}
        speaking, answer = {"side_a": "a", "side_b": "b"}.get(b["role"]), reply_at(b)
        voice = speaking or (answer and ("a" if t < answer else "b"))
        if not self._filmed(b):  # senza clip dietro, ogni persona ha metà schermo
            middle = (box["band"][0] + box["band"][1]) // 2
            for side, span in (("a", (0, middle)), ("b", (middle, H))):
                draw.rectangle((0, span[0], W, span[1]), fill=self._field(b, side, speaking))
        for side in "ab":
            self._card(img, draw, t, b, side, box[side], voice)
        y0, y1 = box["band"]
        fill, ink = {"twist": (ACCENT, (11, 11, 11)), "payoff": (INK, (11, 11, 11))}.get(b["role"], (SURFACE, INK))
        draw.rounded_rectangle((LEFT - 20, y0, RIGHT + 20, y1), 24, fill=fill)
        if speaking:
            self._title(draw, [self.script["stake"]], t, b["start"] - 1, (LEFT, y0 + 10, RIGHT, y1 - 10), 128, instant=True)
        elif b["role"] == "cta":
            self._ask(img, draw, b, t, (LEFT + 8, y0 + 18, RIGHT - 8, y1 - 26))
        elif self._wide(b):
            self._band_lines(draw, b["screen"], t, b["start"], (y0 + 30, y1 - 30), ink)
        else:
            wait = {"wait": answer - b["start"] - 0.10} if answer else {}
            start = t if b is not self.beat(t) else b["start"]  # rivedendo l'apertura si parte dalla sola prima riga
            self._title(draw, b["screen"], t, start, (LEFT, y0 + 10, RIGHT, y1 - 10), 128, instant=b["role"] == "hook", **wait)

    def _filmed(self, b: dict) -> bool:
        return self.broll is not None and b["role"] in BROLL_ROLES

    @staticmethod
    def _field(b: dict, side: str, speaking) -> tuple:
        """Colore pieno per chi parla o quando si parla di entrambi, spento per chi ascolta."""
        return SIDE[side] if speaking == side or b["role"] in ("hook", "conflict", "cta") else mix(SURFACE, SIDE[side], 0.42)

    def _band_lines(self, draw, lines, t, start, span, ink):
        y0, y1 = span
        slot = (y1 - y0) / len(lines)
        for i, line in enumerate(lines):
            k = clamp((t - start - 0.08 - i * 0.55) / 0.16)
            if k <= 0:
                continue
            size, rows = fit(line, "big", WIDTH - 40, 190, 44, 3, int(slot * 0.94))
            size = int(size * (1.2 - 0.2 * ease(k)))
            color = ACCENT if ink == INK and i == len(lines) - 1 else ink
            for j, row in enumerate(rows):
                draw.text((CX, y0 + slot * (i + 0.5) + (j - (len(rows) - 1) / 2) * size * 1.12), row, font=font("big", size), fill=color, anchor="mm")
            if i and len(lines) > 2:
                draw.line((LEFT + 100, y0 + slot * i, RIGHT - 100, y0 + slot * i), fill=mix(ink, SURFACE if ink == INK else INK, 0.8), width=3)

    def _card(self, img, draw, t, b, side, span, speaking):
        person = self.script["cast"][side]
        (y0, y1), x0, x1 = span, LEFT, RIGHT
        if b["role"] == "hook":  # le carte arrivano dai lati, ma al fotogramma 0 si leggono già
            slide = int(60 * (1 - ease(t / 0.25))) * (-1 if side == "a" else 1)
            x0, x1 = x0 + slide, x1 + slide
        if speaking == side:
            y0 -= int(6 * abs(math.sin(t * 11)))
        if self._filmed(b):
            draw.rounded_rectangle((x0, y0, x1, y1), 30, fill=self._field(b, side, speaking))
        talking = speaking == side and any(w["start"] <= t < w["end"] for w in b["words"])
        tall = y1 - y0 > 210
        self._face(img, t, side, x1 - (122 if tall else 84), (y0 + y1) // 2, 204 if tall else 112, talking, b)
        room = x1 - x0 - (290 if tall else 200)
        size, rows = fit(person["name"], "big", room, 78, 44)
        said = [x for x in self.beats if x["role"] == f"side_{side}" and x["start"] <= t]
        if not tall:
            draw.text((x0 + 32, y0 + 43), rows[0], font=font("big", min(size, 56)), fill=INK, anchor="lm")
            size, rows = fit(person["tag"], "bold", room, 38, 24)
            draw.text((x0 + 32, y0 + 97), rows[0], font=font("bold", size), fill=INK, anchor="lm")
            return
        draw.text((x0 + 32, y0 + 56), rows[0], font=font("big", size), fill=INK, anchor="lm")
        text = said[-1]["screen"][0] if said else person["tag"]
        size, rows = fit(text, "bold", room, 62 if said else 68, 34, 3, y1 - y0 - 112)
        y = (y0 + 96 + y1 - 10) / 2 - (len(rows) - 1) * size * 0.58
        for row in rows:
            draw.text((x0 + 32, y), row, font=font("bold", size), fill=INK, anchor="lm")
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
    scene._leftovers(img, 1.5)
    scene._header(draw)
    return img
