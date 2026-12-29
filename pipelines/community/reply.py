"""Sceglie la risposta a un commento. Prima i casi previsti dallo script (con i conti fatti sulla cifra
di chi scrive), poi una domanda aperta. Se una risposta seria non c'è, non risponde: la passa a te.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field

from pipelines import common as c
from pipelines import validate
from pipelines.community.classify import INFO, PRAISE, QUESTION, SPAM, Verdict, clean

NUMBER = r"(?<![\d.,])(?P<n>\d{1,3}(?:\.\d{3})+|\d+(?:[.,]\d+)?)\s?(?P<k>k\b|mila)?"
CALC_REUSE = 3  # una frase con il conto dentro cambia ogni volta: si può riusare un po'

MACHINE = re.compile(r"\b(bot|robot\w*|intelligenza artificiale|chat ?gpt|sintetic\w|voce finta|generat\w con)\b|\b(ai|ia)\b(?= ?[?!.]|$)|con l'(ai|ia)\b")
MACHINE_SAYS = [
    "Sì: la voce è sintetica e questa risposta è automatica. I conti invece si possono rifare: quale non ti torna?",
    "Voce sintetica, confermo, e qui sotto risponde un programma. I numeri li puoi rifare tu: da quale partiamo?",
]
DISMISSIVE = re.compile(r"\b(clickbait|disiscri\w+|solit[oi] video|che schifo|spam|primo|first)\b")
DISPUTED = ["Quale numero non ti torna?", "Può essere. Con i tuoi numeri quanto viene?", "Tu che cifra ci metteresti?"]
DISPUTED_WITH_NUMBER = ["La tua cifra dove l'hai vista?", "Può essere. Rifacendo il conto con la tua, quanto viene?"]
CONTINUE = ["Questa merita un video. Tu come la risolveresti?", "Un esempio concreto?", "E secondo te perché va così?", "Qui sotto in tanti ti daranno contro. Come gli rispondi?", "Ti è capitato di persona?"]
CITY = ["{c} è segnata. Una stanza lì quanto costa, che tu sappia?", "{c}, va bene. Tu ci vivi? Quale spesa pesa di più?", "Segnata anche {c}. A occhio, con lo stesso stipendio quanto resterebbe?"]
THANKS = ["Grazie.", "Fa piacere, grazie.", "Grazie davvero."]


@dataclass
class Reply:
    text: str = ""
    about: str = ""  # caso riconosciuto
    key: str = ""  # frase di partenza: serve a non ripeterla sotto lo stesso post
    side: str = ""  # nei dilemmi, da che parte sta chi commenta
    city: str = ""
    birthday: str = ""
    why_not: str = ""


@dataclass
class Memory:
    """Ciò che è già stato detto sotto un post."""

    used: dict = field(default_factory=dict)  # frase -> volte
    birthdays: dict = field(default_factory=dict)  # "23/8" -> volte

    def free(self, key: str) -> bool:
        return self.used.get(key, 0) < (CALC_REUSE if "{r}" in key else 1)


# --- lettura del commento ---------------------------------------------------------

def _values(match) -> list:
    """«1.859» può essere 1859 euro o 1,859 al litro: decide l'intervallo della regola."""
    raw, thousand = match.group("n"), 1000 if match.group("k") else 1
    out = [float(raw.replace(".", "").replace(",", ".")) * thousand]
    if re.fullmatch(r"\d+[.,]\d+", raw):
        out.append(float(raw.replace(",", ".")) * thousand)
    return out


def match_rule(rule: dict, text: str):
    """None se il caso non c'è, altrimenti i numeri da mettere nella frase."""
    found = re.search(rule["match"].replace("{N}", NUMBER), text)
    if not found:
        return None
    if "min" not in rule:
        return {}
    value = next((v for v in _values(found) if rule["min"] <= v <= rule["max"]), None)
    if value is None:
        return None
    shown = {"n": c.num_it(value, 0 if value.is_integer() else 2)}
    if "calc" in rule:
        shown["r"] = c.num_it(c.safe_eval(re.sub(r"\bN\b", repr(value), rule["calc"])))
    return shown


def find_city(text: str, cities: dict) -> str:
    """Una città italiana citata nel commento. I nomi ambigui (Prato, Latina) solo dopo «a», «fate», «per»."""
    for name in cities["recognised"]:
        word = re.escape(clean(name))
        before = r"\b(a|ad|fate|fai|per|di|su|vivo a|e a) " if name in cities["ambiguous"] else r"\b"
        if re.search(before + word + r"\b", text):
            return name
    return ""


def asked_city(text: str, script: dict, cities: dict) -> str:
    """La città chiesta. Sotto un video che parla d'altro vale solo se il commento è la richiesta:
    «Bologna!», «fate Napoli». Lì ci porta la storia «Quale città facciamo?»."""
    name = find_city(text, cities)
    if not name or name in cities.get("done", ()) or clean(name) in clean(script["topic"]):
        return ""
    direct = len(text.split()) <= 3 or re.search(r"\b(fate|fai|facci\w*|prossim\w)\b", text)
    return name if script["replies"].get("cities") or direct else ""


def find_birthday(text: str) -> str:
    found = re.search(r"\b(\d{1,2})(?:°|º)? ?(" + "|".join(c.MONTHS) + r")\b", text) or re.search(r"\b(\d{1,2})[/.-](\d{1,2})\b", text)
    if not found:
        return ""
    month = c.MONTHS.index(found.group(2)) + 1 if found.group(2) in c.MONTHS else int(found.group(2))
    day = int(found.group(1))
    return f"{day}/{month}" if 1 <= month <= 12 and 1 <= day <= 31 else ""


# --- scelta della frase --------------------------------------------------------------

def _options(verdict: Verdict, text: str, script: dict, memory: Memory, cities: dict, reply: Reply) -> list:
    """Frasi possibili in ordine di preferenza: (caso, frase, numeri)."""
    bank, out, words = script["replies"], [], len(text.split())
    if MACHINE.search(text):
        return [("voce o risposta automatica", say, {}) for say in MACHINE_SAYS]
    if verdict.label == INFO:
        return [("fonte", bank["source"], {}), ("fonte", "È scritta in basso nel video, sotto i numeri. Quale cifra vuoi ricontrollare?", {})]
    if bank.get("birthdays"):
        reply.birthday = find_birthday(text)
        if reply.birthday:
            seen = memory.birthdays.get(reply.birthday, 0)
            total = sum(memory.birthdays.values()) + 1
            day, month = map(int, reply.birthday.split("/"))
            say = "Eccolo, il doppione: {d} è già uscito qui sotto, dopo {t} compleanni. Te l'aspettavi così presto?"
            return [("doppione", say, {"d": f"{day} {c.MONTHS[month - 1]}", "t": total})] if seen else []
    for rule in bank["when"]:
        shown = match_rule(rule, text)
        if shown is not None:
            reply.side = reply.side or rule.get("side", "")
            out += [(rule["about"], say, shown) for say in rule["say"]]
    reply.city = asked_city(text, script, cities)
    if reply.city:  # altra città: i conti di questo video non valgono
        return [("città", say, {"c": reply.city}) for say in CITY]
    if out or verdict.label == QUESTION:
        return out
    if verdict.label == PRAISE:
        return [("complimento", f"{thanks} {ask}", {}) for thanks, ask in zip(THANKS, bank["open"])] if words >= 2 else []
    if DISMISSIVE.search(text) or words < 2:
        return []
    if verdict.against:
        return [("contestazione", say, {}) for say in (DISPUTED_WITH_NUMBER if c.numbers_in(text) else DISPUTED)]
    turn = len(text) % len(CONTINUE)  # non sempre la stessa per prima
    return [("domanda aperta", say, {}) for say in CONTINUE[turn:] + CONTINUE[:turn]] if words >= 4 else []


def choose(verdict: Verdict, comment: str, script: dict, memory: Memory, cities: dict) -> Reply:
    """La prima frase adatta non ancora usata sotto questo post."""
    reply = Reply()
    if verdict.label == SPAM:
        return Reply(why_not="spam")
    if verdict.human:
        return Reply(why_not=f"da leggere di persona: {verdict.human}")
    options = _options(verdict, clean(comment), script, memory, cities, reply)
    if not options:
        reply.why_not = "domanda senza risposta pronta" if verdict.label == QUESTION else "niente da aggiungere"
        return reply
    known = validate.known_numbers(script)
    for about, say, shown in options:
        key = say.replace("{c}", str(shown.get("c", "")))  # la stessa frase va bene per un'altra città
        if not memory.free(key):
            continue
        text = say
        for name, value in shown.items():
            text = text.replace("{" + name + "}", str(value))
        problem = validate.reply_problem(text, known | {n for v in shown.values() for n in c.numbers_in(str(v))})
        if not problem:
            reply.text, reply.about, reply.key = text, about, key
            return reply
        reply.why_not = problem
    reply.about = options[0][0]
    reply.why_not = reply.why_not or "frasi già usate sotto questo post"
    return reply


def remember(memory: Memory, reply: Reply) -> None:
    if reply.birthday:
        memory.birthdays[reply.birthday] = memory.birthdays.get(reply.birthday, 0) + 1
    if reply.text:
        memory.used[reply.key] = memory.used.get(reply.key, 0) + 1
