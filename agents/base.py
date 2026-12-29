"""Pezzi comuni agli agenti: indicatore, esito, contesto di un giro."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable

from pipelines import common as c


@dataclass
class Kpi:
    """Un numero con il suo traguardo. value None = non ancora misurabile."""

    name: str
    value: float | None
    target: float
    unit: str = ""  # "%" per le quote da 0 a 1, altrimenti il testo che segue il numero
    better: str = "su"  # su: più alto è meglio; giù: il contrario

    @property
    def ok(self) -> bool | None:
        if self.value is None:
            return None
        return self.value >= self.target if self.better == "su" else self.value <= self.target

    def text(self, value) -> str:
        if value is None:
            return "da misurare"
        if self.unit == "%":
            return c.pct_it(value)
        return c.num_it(value, 0 if value == int(value) or value >= 100 else 2) + (f" {self.unit}" if self.unit else "")

    @property
    def goal(self) -> str:
        """Il traguardo a parole. Oltre il 100% e sotto lo zero non si va: lì «almeno» e «al massimo» non servono."""
        top = self.unit == "%" and self.target == 1 if self.better == "su" else self.target == 0
        return ("" if top else "almeno " if self.better == "su" else "al massimo ") + self.text(self.target)

    def row(self) -> dict:
        return {"name": self.name, "value": self.value, "target": self.target, "unit": self.unit, "better": self.better, "ok": self.ok, "shown": self.text(self.value), "goal": self.goal}


@dataclass
class Result:
    kpis: list = field(default_factory=list)
    done: list = field(default_factory=list)  # che cosa ha fatto, una frase per voce
    human: list = field(default_factory=list)  # che cosa può fare solo una persona
    data: dict = field(default_factory=dict)  # quello che serve agli agenti dopo e alla dashboard
    mock: bool = False  # indicatori calcolati sui dati finti


@dataclass
class Context:
    day: str = ""  # giorno della prova generale
    render: bool = True  # produce i video mancanti
    say: Callable = print

    @property
    def real(self) -> bool:
        return c.P.metrics_real.exists()


@dataclass(frozen=True)
class Agent:
    id: str
    name: str
    job: str  # l'unico compito
    reads: tuple
    writes: tuple
    run: Callable
