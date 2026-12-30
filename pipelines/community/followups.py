"""Script che nascono da soli dai commenti. Due famiglie, entrambe senza dati inventati:

città     il conto di QR-004 rifatto nella città più chiesta, con i costi di market_intel/cities.json
conteggio «vi ho contati»: i commenti schierati sotto un dilemma diventano i 1.000 puntini
"""
from __future__ import annotations

import copy
import json
import re

from pipelines import common as c


def beat(role: str, voice: str, **extra) -> dict:
    return {"role": role, "voice": voice, **extra}


def hook(pattern: str, voice: str, *screen) -> dict:
    return {"pattern": pattern, "voice": voice, "screen": list(screen)}


def month_name(stamp: str) -> str:
    """«2026-08» diventa «agosto 2026»."""
    year, _, month = stamp.partition("-")
    return f"{c.MONTHS[int(month[:2]) - 1]} {year}" if month else year


def swap(value, table: dict):
    """Sostituisce parole e numeri interi in tutti i testi di una struttura."""
    text = json.dumps(value, ensure_ascii=False)
    pattern = r"(?<![\w.,])(" + "|".join(re.escape(k) for k in table) + r")(?![\w])"
    return json.loads(re.sub(pattern, lambda m: str(table[m.group(1)]), text))


# --- città ------------------------------------------------------------------------

def city_title(city: str) -> str:
    """Il titolo del video su una città: da qui si capisce anche se c'è già."""
    return f"1.500 € al mese a {city}: quanto resta"


def month_costs(base: dict) -> tuple:
    """Le quattro spese di QR-004, nell'ordine in cui le dice il video: stanza, mezzi, supermercato, cene fuori."""
    room, ride, food, out = (-b["amount"] for b in base["body"] if b["role"] == "drop")
    return room, ride, food, out


def city_script(sid: str, city: str, data: dict, base: dict) -> dict:
    """Stesso stipendio e stessa spesa di QR-004, cambiano la stanza e i mezzi: il payoff è il confronto con Milano."""
    rent, ride, food, out = month_costs(base)
    room, fare = round(data["room"]), round(data["pass"])
    start, milan = base["data"]["start"], base["data"]["end"]
    end = start - room - fare - food - out
    big, money = city.upper(), c.num_it(start)
    here = {"Milano": city, "MILANO": big, "milano": city.lower(), str(rent): room, str(ride): fare}

    s = copy.deepcopy(base)
    s.update(id=sid, title=city_title(city), topic=swap(base["topic"], here), clear={"about": city, "why": base["clear"]["why"]}, born_from="commenti", variant_of=base["id"], body=swap(base["body"], {f"{rent} euro": room, **here}))
    s.pop("stock_query", None)
    s["hooks"] = {
        "A": hook("NUMERO_SHOCK", f"{money} euro al mese a {city}. Quanto resta?", f"{money} € AL MESE A {big}", "QUANTO RESTA?"),
        "B": hook("COMMENTO_IN_FACCIA", f"«E a {city}?» Stessi {money} euro al mese.", f"«E A {big}?»", f"STESSI {money} € AL MESE"),
        "C": hook("SFIDA_CHIUSA", f"Con {money} euro: meglio Milano o {city}?", f"CON {money} € AL MESE", f"MILANO O {big}?"),
    }
    question = f"Con {money} euro al mese: meglio Milano o {city}?"
    s["payoff"] = {"voice": f"Restano {end} euro. A Milano ne restano {milan}.", "screen": [f"A {big} RESTANO {end} €", f"A MILANO {milan} €, BOLLETTE ESCLUSE"]}
    s["cta"] = {"voice": f"{question} Scrivilo nei commenti.", "screen": [f"CON {money} € AL MESE", f"MEGLIO MILANO O {big}?"], "example": f"{city}. A Milano si lavora e basta"}
    s["data"] = {
        **base["data"], "end": end,
        "checks": [
            {"label": "resto", "expr": f"{start}-{room}-{fare}-{food}-{out}", "equals": end, "tol": 0.5},
            {**next(k for k in base["data"]["checks"] if k["equals"] == milan), "label": "lo stesso conto a Milano"},
        ],
        "premises": [start, room, fare, food, out],
    }  # fmt: skip
    s["facts"] = [
        {"claim": f"Stanza singola a {city}: {room} € al mese in media", "source": data["room_source"], "url": data["room_url"], "as_of": data["room_as_of"], "confidence": "media", "recheck": True, "note": data.get("room_note", "Aprire la pagina e controllare la cifra.")},
        {"claim": f"Abbonamento mensile ai mezzi di {city} ({data['pass_name']}): {c.num_it(data['pass'], 0 if float(data['pass']).is_integer() else 2)} €", "source": data["pass_name"], "url": data["pass_url"], "as_of": data["pass_as_of"], "confidence": "media", "recheck": True, "note": data["pass_note"]},
        next(f for f in base["facts"] if "Istat" in f["source"]),
    ]
    s["comment_trigger"] = {"pattern": "SCHIERAMENTO", "question": question, "pinned": f"Qui c'è la stanza media di {city}. Tu quanto paghi, e in che zona?"}
    s["share_trigger"] = {"send_to": f"chi si è trasferito a {city} o ci sta pensando", "why": "mette in fila le cifre che di solito si scoprono dopo il trasloco"}
    s["source_line"] = f"Fonti: Immobiliare.it Insights 2026, Istat 2025, {data['pass_name']}"
    tag = re.sub(r"\W", "", city.lower())
    s["platforms"] = {
        "tiktok": {"caption": f"Vivere a {city} con {money} euro al mese: affitto di una stanza, mezzi, spesa. L'avete chiesta nei commenti.", "hashtags": [f"#{tag}", "#affitto", "#costodellavita", "#stipendio"]},
        "instagram": {"caption": f"Avete chiesto {city}: stesso stipendio, stesso conto.\n\nDati: Immobiliare.it Insights ({month_name(data['room_as_of'])}), Istat 2025, tariffa {data['pass_name']}.\nSpesa e cene sono la media italiana di chi vive da solo fra 18 e 34 anni.", "hashtags": [f"#{tag}", "#affitto", "#costodellavita", "#fuorisede"]},
        "youtube": {"title": f"Vivere a {city} con {money} € al mese: quanto resta?", "description": f"Stanza singola, mezzi, spesa e qualche cena: un mese a {city} con {money} euro netti, confrontato con Milano. Fonti: Immobiliare.it Insights, Istat, {data['pass_name']}.", "tags": [f"vivere a {city.lower()}", f"affitto {city.lower()}", "costo della vita", f"stipendio {start} euro", "stanza singola"]},
    }  # fmt: skip
    s["poll"] = {"question": f"Con {money} € al mese: meglio Milano, o {city}?", "a": "MILANO", "b": big}
    total, old = start - end, start - milan
    s["replies"] = swap(base["replies"], {**here, str(milan): end, str(old): total})
    s["replies"]["source"] = f"Stanza: centro studi Immobiliare, {month_name(data['room_as_of'])}. Spesa e cene: Istat 2025, media italiana di chi vive da solo fra 18 e 34 anni. Quale voce per te è sbagliata?"
    for rule in s["replies"]["when"]:
        if rule.get("calc", "").startswith("N-"):
            rule["min"] = total + 38
        elif rule.get("calc", "").endswith("-N"):
            rule["max"] = total - 1
    return s


# --- conteggio ------------------------------------------------------------------------

def count_title(names: dict) -> str:
    return f"Vi ho contati: {names['a']} o {names['b']}?"


def count_script(sid: str, base: dict, votes: dict, url: str, day: str) -> dict:
    """votes: {"a": n, "b": n, "altro": n} commenti con una posizione chiara sotto il dilemma `base`.

    Chi lo guarda può non aver mai visto quel dilemma: prima si racconta il caso, con le parole del video da cui nasce."""
    names, total = base["replies"]["sides"], sum(votes.values())
    winner, loser = ("a", "b") if votes["a"] >= votes["b"] else ("b", "a")
    lost, other = round(1000 * votes[loser] / total), round(1000 * votes["altro"] / total)
    left, end = 1000 - other, 1000 - other - lost
    first, second = names["a"], names["b"]
    case = next(b for b in base["body"] if b["role"] == "conflict")
    stages = [beat("stage", f"Spengo chi dice altro: {other}.", label="SENZA CHI DICE ALTRO", remain=left)] if other else []
    close = " Per poco." if votes[winner] - votes[loser] < 0.1 * total else ""
    question = f"{first.capitalize()}, o {second}: tu da che parte stai?"
    script = {
        "id": sid, "format": "SM", "niche": base["niche"], "title": count_title(names), "status": "pronto", "language": "it",
        "topic": base["topic"], "clear": {"about": base["clear"]["about"], "why": "spengo"}, "scenario": True, "born_from": "commenti", "variant_of": base["id"],
        "hooks": {
            "A": hook("NUMERO_SHOCK", f"{total} commenti. Chi ha vinto?", f"{total} COMMENTI", "CHI HA VINTO?"),
            "B": hook("ACCUSA_DIRETTA", "Qualcuno di voi ha torto. Vi ho contati tutti.", "QUALCUNO DI VOI HA TORTO", "VI HO CONTATI"),
            "C": hook("SFIDA_CHIUSA", f"{first.capitalize()} o {second}? Avete deciso.", first.upper(), f"O {second.upper()}?"),
        },
        "body": [
            beat("setup", case["voice"], screen=list(case["screen"]), remain=1000, big=True),
            beat("note", f"Due risposte: «{first}» o «{second}».", screen=[f"«{first.upper()}»", f"O «{second.upper()}»?"], remain=1000, big=True),
            beat("note", "Se foste in mille: un puntino a testa.", screen=["SE FOSTE IN 1.000:", "UN PUNTINO A TESTA"], remain=1000),
            *stages,
            beat("stage", f"Spengo «{names[loser]}»: {lost}.", label=f"SENZA «{names[loser].upper()}»", remain=end),
        ],
        "payoff": {"voice": f"E vince «{names[winner]}»: {end} di voi su 1.000.{close}", "screen": [f"VINCE «{names[winner].upper()}»", f"{end} SU 1.000"]},
        "cta": {"voice": f"{question} Scrivilo nei commenti.", "screen": [f"{first.upper()} O {second.upper()}?", "TU DA CHE PARTE STAI?"], "example": f"{names[loser].capitalize()}. Anche se ho perso"},
        "loop": "I mille puntini si riaccendono tutti insieme e la domanda torna aperta.",
        "data": {
            "start": 1000, "end": end, "direction": "down",
            "checks": [
                {"label": f"su 1.000: {names[loser]}", "expr": f"{votes[loser]}/{total}*1000", "equals": lost, "tol": 0.51},
                {"label": "su 1.000: chi dice altro", "expr": f"{votes['altro']}/{total}*1000", "equals": other, "tol": 0.51},
                {"label": f"su 1.000: {names[winner]}", "expr": f"{votes[winner]}/{total}*1000", "equals": end, "tol": 1.01},
            ],
            "premises": sorted({1000, total, *(n for text in (base["topic"], base["poll"]["question"], case["voice"], *case["screen"]) for n in c.numbers_in(text))}),
        },
        "facts": [{
            "claim": f"{total} commenti con una posizione chiara: {votes['a']} «{first}», {votes['b']} «{second}», {votes['altro']} con un'altra regola", "source": "Commenti ai nostri video, contati con regole automatiche", "url": url, "as_of": day,
            "confidence": "media", "recheck": True, "note": "Rileggere 20 commenti a caso: se più di 2 sono contati dalla parte sbagliata, non pubblicare.",
        }],
        "comment_trigger": {"pattern": "SCHIERAMENTO", "question": question, "pinned": "Se leggendo gli altri hai cambiato idea: qual è stata la frase che ti ha convinto?"},
        "share_trigger": {"send_to": "chi era sicuro di avere ragione", "why": "riapre la discussione con un conteggio al posto di un'opinione"},
        "source_line": f"Storia inventata. {total} commenti veri ai nostri video, non un sondaggio",
        "platforms": {
            "tiktok": {"caption": f"{first.capitalize()} o {second}: abbiamo contato i vostri commenti.", "hashtags": ["#dilemma", "#soldi", "#statistica", "#commenti"]},
            "instagram": {"caption": f"Avete scritto in {total}. Li abbiamo contati.\n\nConta solo chi ha preso posizione sotto il video: non è un sondaggio, siete voi. La storia è inventata.", "hashtags": ["#dilemma", "#soldi", "#statistica", "#chiharagione"]},
            "youtube": {"title": f"{first.capitalize()} o {second}? Vi ho contati", "description": f"{total} commenti sotto lo stesso dilemma, portati su 1.000 puntini. La storia è inventata. Non è un sondaggio rappresentativo: sono le persone che hanno commentato.", "tags": ["dilemma", "soldi", "commenti", "statistica", "chi ha ragione"]},
        },
        "risk_flags": ["Non presentarlo come un sondaggio: è il conteggio di chi ha commentato."],
        "poll": base["poll"],
        "replies": {
            "source": f"Sono {total} commenti ai nostri video, contati con regole automatiche e riletti a campione. Non è un sondaggio. Tu che cosa avevi scritto?",
            "when": [],
            "open": ["Hai cambiato idea leggendo gli altri?", "Qual è stato il commento che ti ha fatto arrabbiare di più?", "Quale lite contiamo la prossima volta?"],
        },
    }  # fmt: skip
    for platform in base.get("blocked_platforms", ()):  # il caso si racconta da capo: vale lo stesso divieto
        script.setdefault("blocked_platforms", []).append(platform)
        script["platforms"].pop(platform)
    return script
