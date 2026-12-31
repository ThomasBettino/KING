"""Sottotitoli parola per parola: gruppi corti, tempi presi dalla voce."""
from __future__ import annotations

import re

from pipelines.video_factory.presets import CAPTIONS

MAX_WORDS, MAX_CHARS = CAPTIONS["max_words"], CAPTIONS["max_chars"]
PAUSE = re.compile(r"[.,!?:;]»?$")
# Parole che si appoggiano a quella dopo: in fondo a un blocco restano appese («PAGA SÌ O», «MEDIA DEL»).
LEANING = frozenset("""
    a ad al allo alla ai agli alle da dal dallo dalla dai dagli dalle di del dello della dei degli delle in nel nello nella nei
    negli nelle su sul sullo sulla sui sugli sulle con per tra fra dopo fino sotto sopra senza e ed o od ma se che chi non
    il lo la i gli le li un mi ti ci si vi ne ce ve quel quei quella quelle questo questa questi queste ogni
""".split())
AUXILIARY = frozenset("ho hai ha abbiamo hanno è l'ho l'hai l'ha l'hanno gliel'ha c'è".split())
# Numeri e possessivi: si appoggiano solo a un nome («300 EURO», «TUO FIGLIO»), non in «LA TUA È GIÀ FINITA».
COUNTING = re.compile(r"\d|^(uno|una|due|tre|quattro|cinque|sei|sette|otto|nove|dieci|cento|mille|mi[oae]|miei|tu[oae]|tuoi|su[oae]|suoi)$")
COMPOUNDS = frozenset([("partita", "iva"), ("busta", "paga"), ("tasso", "zero"), ("tasso", "fisso"), ("codice", "civile"), ("settimana", "bianca"), ("black", "friday")])


def split_cost(last: str, after: str) -> float:
    """Quanto disturba cambiare blocco, o andare a capo, fra due parole."""
    if PAUSE.search(last) or last.endswith("€"):
        return 0.0
    last, after = clean(last).lower(), clean(after).lower()
    counting = COUNTING.search(last) and (after == "su" or after not in LEANING | AUXILIARY)  # «UNO SU TRE» resta intero
    minus = last == "meno" and re.search(r"\d", after)
    pronouns = last in ("me", "te") and re.match(r"(l[oaie]|ne)$|l'", after)
    if last in LEANING or counting or minus or pronouns or (last, after) in COMPOUNDS:
        return 1.5
    return 1.0 if last in AUXILIARY else 0.0


def _cost(group: list, following) -> float:
    """Quanto si legge male un blocco: ognuno costa, di più se è lungo, se isola una parola o se finisce nel punto sbagliato."""
    texts = [clean(w.text) for w in group]
    size = sum(len(text) + 1 for text in texts) - 1
    if len(group) > 1 and size > MAX_CHARS:
        return float("inf")
    after = split_cost(group[-1].text, following.text) if following is not None else 0.0
    return 1 + 0.25 * (size / MAX_CHARS) ** 2 + (0.5 if len(group) == 1 else 0) + after


def split_phrase(phrase: list) -> list:
    """Divide una frase senza pause nei blocchi che si leggono meglio: fra tutte le divisioni, quella che costa meno."""
    best = [(0.0, [])]
    for i in range(1, len(phrase) + 1):
        after = phrase[i] if i < len(phrase) else None
        options = [(best[j][0] + _cost(phrase[j:i], after), best[j][1] + [phrase[j:i]]) for j in range(max(0, i - MAX_WORDS), i)]
        best.append(min(options, key=lambda option: option[0]))
    return best[-1][1]


def chunk_words(words: list, end: float) -> list:
    """Raggruppa le parole (con .text .start .end) in blocchi da leggere in un colpo.

    Un blocco non scavalca mai una pausa della voce, sta in MAX_WORDS parole e MAX_CHARS caratteri e resta a schermo
    fino al successivo: niente sfarfallio nelle pause brevi.
    """
    groups, phrase = [], []
    for word in words:
        phrase.append(word)
        if PAUSE.search(word.text) or word is words[-1]:
            groups += split_phrase(phrase)
            phrase = []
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
