"""Che cosa si può mettere in calendario adesso: i format aperti e i loro argomenti, prima quelli mai usati, poi i seguiti dei video andati meglio."""
from __future__ import annotations

from pipelines import common as c

BEST = 3  # i seguiti si dividono fra i tre video più forti del format


def live_formats(registry: dict) -> list:
    """I format che possono avere slot: aperti, e con una nicchia aperta."""
    return [f for f, x in registry["formats"].items() if "DEPRECATED" not in (x["status"], registry["niches"][x["niche"]]["status"])]


def in_play(info: dict, registry: dict) -> bool:
    """La nicchia dell'argomento è quella che il suo format sta provando. Quelli nati dai commenti vanno sempre bene."""
    return info["niche"] == registry["formats"][info["format"]]["niche"] or bool(info.get("born_from") or info.get("from_comment"))


class Topics:
    """`calendars`: i mesi in cui un argomento può essere già impegnato. `rows`: le metriche, per sapere quali video meritano un seguito."""

    def __init__(self, calendars, rows: list, registry: dict):
        self.scripts, self.backlog, self.registry = c.load_scripts(), c.load_backlog(), registry
        used = {s.get("content_id") for calendar in calendars for d in calendar["days"] for s in d["slots"]}
        usable = [i for i in dict.fromkeys([*self.scripts, *self.backlog]) if not i.endswith("T") and in_play(self.info(i), registry)]  # con lo script l'argomento resta anche nel catalogo: una volta sola
        ranked = [r["content_id"].rstrip("T") for r in sorted((r for r in rows if r["index"] is not None), key=lambda r: -r["index"])]
        self.free = {f: [i for i in usable if i[:2] == f and i not in used] for f in c.FORMATS}
        self.sources = {f: [i for i in dict.fromkeys(ranked) if i[:2] == f and i in usable] or [i for i in usable if i[:2] == f and i in self.scripts] for f in c.FORMATS}
        self.new = []

    def info(self, ident: str) -> dict:
        return c.content_info(ident, self.scripts, self.backlog)

    def ready(self, fmt: str) -> str:
        """Uno script già scritto e non ancora in calendario, "" se non c'è."""
        found = next((i for i in self.free[fmt] if i in self.scripts), "")
        if found:
            self.free[fmt].remove(found)
        return found

    def take(self, fmt: str) -> str:
        """Il prossimo argomento del format. "" se sono finiti e non c'è ancora un video di cui fare il seguito."""
        if self.free[fmt]:
            return self.free[fmt].pop(0)
        return self.sequel(fmt) if self.sources[fmt] else ""

    def sequel(self, fmt: str) -> str:
        """Un argomento nuovo dal più forte fra i video che hanno avuto meno seguiti finora."""
        source = min(self.sources[fmt][:BEST], key=lambda i: sum(t.get("sequel_of") == i for t in self.backlog.values()))
        base, number = self.info(source), max(int(i[3:6]) for i in [*self.scripts, *self.backlog] if i[:2] == fmt) + 1
        topic = {
            "id": f"{fmt}-{number:03d}", "format": fmt, "niche": self.registry["formats"][fmt]["niche"], "title": f"Seguito: {base['title'].replace('Seguito: ', '')}",
            "angle": f"Stesso meccanismo di {source}, fra i più forti del format: cambia la cifra, la città o la persona, scelta fra le idee dei commenti.",
            "hook_seed": "Da scrivere sul commento più votato sotto il video di partenza.", "comment_question": "La domanda che ha funzionato sotto il video di partenza.",
            "send_to": base.get("send_to") or base["share_trigger"]["send_to"], "data_needed": "Una cifra nuova con la sua fonte", "poll": base["poll"], "sequel_of": source,
        }  # fmt: skip
        self.backlog[topic["id"]] = topic
        self.new.append(topic)
        return topic["id"]

    def save(self) -> None:
        """Scrive nel catalogo i seguiti appena nati."""
        if self.new:
            book = c.read_json(c.P.backlog)
            book["topics"] += self.new
            c.write_json(c.P.backlog, book)
            self.new = []
