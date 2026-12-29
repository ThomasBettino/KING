"""Storie Instagram del giorno come video 9:16: teaser del Reel, sondaggio, domanda.

L'API non accetta gli adesivi interattivi (sondaggio, box domande): il sondaggio si vota
rispondendo alla storia, le idee si chiedono sotto l'ultimo Reel, dove il modulo community
le legge da solo.
"""
from __future__ import annotations

import math
import os
import subprocess
import tempfile
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

from pipelines import common as c
from pipelines.video_factory import factory, qa, scenes, sound, voice
from pipelines.video_factory.presets import safe_area
from pipelines.video_factory.scenes import ACCENT, H, INK, SIDE, SURFACE, W, ease, fit, font, pop

SECONDS = 7.0
TEASER_MAX, END_CARD = 11.0, 2.2


def asset(item: dict) -> Path:
    return c.P.media / "storie" / item["id"] / "video.mp4"


class Card:
    """Storia disegnata: sondaggio (due scelte) o domanda (casella che si scrive da sola)."""

    def __init__(self, story: dict):
        self.story, self.fps = story, scenes.FPS
        self.bg = scenes.background(sum(map(ord, story["question"])))

    def frame(self, t: float) -> Image.Image:
        dx, dy = int(120 + 90 * math.sin(t * 0.5)), int(120 + 90 * math.cos(t * 0.4))
        img = Image.fromarray(self.bg[dy : dy + H, dx : dx + W])
        draw = ImageDraw.Draw(img)
        poll = self.story["type"] == "poll"
        self._pill(draw, "SONDAGGIO" if poll else "TOCCA A TE", 330)
        size, rows = fit(self.story["question"].upper(), "big", 920, 150, 60, 3, 330)
        for i, row in enumerate(rows):
            k = 1.0 if i == 0 else ease((t - 0.1 - i * 0.2) / 0.16)
            if k > 0:
                draw.text((W // 2, 560 + (i - (len(rows) - 1) / 2) * size * 1.12), row, font=font("big", int(size * (1.15 - 0.15 * k))), fill=INK, anchor="mm", stroke_width=5, stroke_fill=(0, 0, 0))
        (self._poll if poll else self._box)(draw, t)
        call = "RISPONDI ALLA STORIA: A O B?" if poll else "SCRIVILA SOTTO L'ULTIMO REEL"
        size, rows = fit(call, "bold", 900, 56, 36)
        bob = 8 * math.sin(t * 5)
        draw.text((W // 2, 1430 + bob), rows[0], font=font("bold", size), fill=ACCENT, anchor="mm")
        return img

    @staticmethod
    def _pill(draw, text, y):
        ft = font("bold", 40)
        w = ft.getlength(text) + 60
        draw.rounded_rectangle((W / 2 - w / 2, y - 38, W / 2 + w / 2, y + 38), 20, fill=ACCENT)
        draw.text((W / 2, y), text, font=ft, fill=(11, 11, 11), anchor="mm")

    def _poll(self, draw, t):
        for i, (letter, side) in enumerate((("A", "a"), ("B", "b"))):
            k = pop((t - 0.5 - i * 0.25) / 0.25)
            if k <= 0:
                continue
            grow = 10 * max(0.0, math.sin(t * 3 + i * math.pi)) if t > 1.4 else 0
            y0, y1 = 790 + i * 290 - grow, 1040 + i * 290 + grow
            half = 450 * k + grow
            draw.rounded_rectangle((W / 2 - half, y0, W / 2 + half, y1), 36, fill=SIDE[side])
            if k < 0.9:
                continue
            draw.text((W / 2 - 370, (y0 + y1) / 2), letter, font=font("big", 170), fill=INK, anchor="mm")
            size, rows = fit(self.story[side], "bold", 620, 84, 40, 2, 210)
            for j, row in enumerate(rows):
                draw.text((W / 2 - 250, (y0 + y1) / 2 + (j - (len(rows) - 1) / 2) * size * 1.16), row, font=font("bold", size), fill=INK, anchor="lm")

    def _box(self, draw, t):
        k = pop((t - 0.4) / 0.25)
        if k <= 0:
            return
        draw.rounded_rectangle((W / 2 - 450 * k, 840, W / 2 + 450 * k, 1180), 36, fill=INK)
        if k < 0.9:
            return
        examples = self.story["examples"]
        n = min(int((t - 0.8) // 1.9), len(examples) - 1) if t > 0.8 else 0
        text = examples[n][: max(0, int((t - 0.8 - n * 1.9) * 20))]
        cursor = "|" if int(t * 3) % 2 else " "
        size, rows = fit(examples[n], "bold", 780, 76, 44, 2, 220)
        rows = scenes.wrap(text, font("bold", size), 780) or [""]
        for j, row in enumerate(rows):
            draw.text((W / 2 - 390, 1010 + (j - (len(rows) - 1) / 2) * size * 1.2), row + (cursor if j == len(rows) - 1 else ""), font=font("bold", size), fill=SURFACE, anchor="lm")


def _card_audio(total: float, path) -> dict:
    """Base ritmica e due effetti: le storie si guardano spesso senza voce."""
    size = int(total * voice.RATE)
    track = sound._bed(total)[:size] * 3
    for start, name in ((0.0, "hit"), (0.45, "whoosh"), (0.7, "pop"), (0.95, "pop"), (total - 1.2, "blip_b")):
        a, piece = int(start * voice.RATE), sound.effect(name)
        piece = piece[: size - a]
        track[a : a + len(piece)] += piece
    return sound.master(np.stack([track, track], axis=1), path)


def _overlay(lines: list, dark: bool) -> Image.Image:
    img = Image.new("RGBA", (W, H), (*SURFACE, 205) if dark else (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    if not dark:
        Card._pill(draw, lines[0], safe_area("storie")[3] - 90)
        return img
    y = 700
    for i, line in enumerate(lines):
        size, rows = fit(line, "big", 900, 190, 60, 2, 420)
        for row in rows:
            draw.text((W / 2, y), row, font=font("big", size), fill=ACCENT if i == len(lines) - 1 else INK, anchor="mm")
            y += int(size * 1.2)
        y += 40
    return img


def _teaser(item: dict, out: Path) -> None:
    """Primi secondi del Reel, tagliati prima del payoff, con cartello finale."""
    source = factory.folder(item["content_id"], item["hook"])
    meta = qa.load_metadata(source)
    payoff = next(b["start"] for b in meta["beats"] if b["role"] == "payoff")
    cut = max(b["end"] for b in meta["beats"] if b["end"] <= min(TEASER_MAX, payoff))
    with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
        _overlay(["NUOVO REEL"], False).save(f"{tmp}/a.png")
        _overlay(["COME VA A FINIRE?", "IL REEL È NEL PROFILO"], True).save(f"{tmp}/b.png")
        graph = (
            f"[0:v]trim=0:{cut:.3f},setpts=PTS-STARTPTS,tpad=stop_mode=clone:stop_duration={END_CARD}[v];"
            f"[v][1:v]overlay=enable='lt(t,{cut:.3f})'[w];[w][2:v]overlay=enable='gte(t,{cut:.3f})',format=yuv420p[vo];"
            f"[0:a]atrim=0:{cut:.3f},afade=t=out:st={cut - 0.25:.3f}:d=0.25,apad=pad_dur={END_CARD}[ao]"
        )
        cmd = ["ffmpeg", "-v", "error", "-y", "-i", str(source / "video.mp4"), "-i", f"{tmp}/a.png", "-i", f"{tmp}/b.png", "-filter_complex", graph, "-map", "[vo]", "-map", "[ao]"]
        cmd += ["-t", f"{cut + END_CARD:.3f}", "-c:v", "libx264", "-preset", "medium", "-crf", "21", "-c:a", "aac", "-b:a", "160k", "-ar", "48000", "-movflags", "+faststart", f"{tmp}/video.mp4"]
        subprocess.run(cmd, check=True)
        os.replace(f"{tmp}/video.mp4", out)


def build(item: dict) -> dict:
    """Produce il video della storia e i suoi metadati."""
    out, story = asset(item), item["story"]
    out.parent.mkdir(parents=True, exist_ok=True)
    reel = None
    if story["type"] == "teaser":
        _teaser(item, out)
        source = qa.load_metadata(factory.folder(item["content_id"], item["hook"]))
        blockers, ai, reel = source["blockers"], source["ai_generated"], source["file"]["sha256"]
    else:
        with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
            _card_audio(SECONDS, f"{tmp}/a.wav")
            factory.encode(Card, (story,), SECONDS, scenes.FPS, f"{tmp}/a.wav", f"{tmp}/video.mp4")
            os.replace(f"{tmp}/video.mp4", out)
        blockers, ai = [], False
    info = qa.probe(out)
    meta = {"video_id": item["id"], "story": story, "reel_sha256": reel, "ai_generated": ai, "blockers": blockers, "file": {**info, "sha256": qa.sha256(out)}, "created_at": c.now().isoformat()}
    c.write_json(out.parent / "metadata.json", meta)
    return meta
