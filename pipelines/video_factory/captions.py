"""Sottotitoli parola per parola: gruppi corti, tempi presi dalla voce."""
from __future__ import annotations

import re

from pipelines.video_factory.presets import CAPTIONS

MAX_WORDS, MAX_CHARS = CAPTIONS["max_words"], CAPTIONS["max_chars"]


def chunk_words(words: list, end: float) -> list:
    """Raggruppa le parole (con .text .start .end) in blocchi da leggere in un colpo.

    Un blocco si chiude a fine frase, a MAX_WORDS parole o a MAX_CHARS caratteri, e resta a schermo
    fino al successivo: niente sfarfallio nelle pause brevi.
    """
    groups, current = [], []
    for word in words:
        size = sum(len(w.text) + 1 for w in current) + len(word.text)
        if current and (len(current) >= MAX_WORDS or size > MAX_CHARS or re.search(r"[.!?:;]»?$", current[-1].text)):
            groups.append(current)
            current = []
        current.append(word)
    if current:
        groups.append(current)
    chunks = []
    for i, group in enumerate(groups):
        until = groups[i + 1][0].start if i + 1 < len(groups) else min(group[-1].end + 0.25, end)
        items = []
        for j, word in enumerate(group):
            items.append({"text": clean(word.text), "start": word.start, "until": group[j + 1].start if j + 1 < len(group) else until})
        chunks.append({"text": " ".join(x["text"] for x in items), "start": group[0].start, "end": until, "words": items})
    return chunks


def clean(text: str) -> str:
    """A schermo restano le parole: via punti e virgole finali, maiuscolo."""
    return re.sub(r"[.,;:]+$", "", text.strip("«»\"")).strip("«»\"").upper() or text


def _stamp(second: float) -> str:
    ms = max(int(round(second * 1000)), 0)
    return f"{ms // 3600000:02d}:{ms // 60000 % 60:02d}:{ms // 1000 % 60:02d},{ms % 1000:03d}"


def srt(beats: list) -> str:
    """File .srt per i sottotitoli nativi di YouTube (accessibilità e ricerca)."""
    rows = []
    for i, beat in enumerate(beats, 1):
        words = beat["words"]
        start, end = (words[0]["start"], words[-1]["end"]) if words else (beat["start"], beat["end"])
        rows.append(f"{i}\n{_stamp(start)} --> {_stamp(max(end, start + 0.4))}\n{beat['voice']}\n")
    return "\n".join(rows)
