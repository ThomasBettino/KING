"""Script che nascono da soli dai commenti. Due famiglie, entrambe senza dati inventati:

città     il conto di QR-004 rifatto nella città più chiesta, con i costi di market_intel/cities.json
conteggio «vi ho contati»: i commenti schierati sotto un dilemma diventano i 1.000 puntini
"""
from __future__ import annotations

import copy
import json
import re

from pipelines import common as c


def seconds(voice: str, low: float, high: float) -> float:
    """Durata dalla lunghezza della frase, a un passo che la voce regge."""
    return round(min(max(c.syllables(voice) / 6.0, low), high), 1)


def beat(role: str, voice: str, low=1.6, high=5.0, **extra) -> dict:
    return {"role": role, "dur": seconds(voice, low, high), "voice": voice, **extra}


def hook(pattern: str, voice: str, *screen) -> dict:
    return {"pattern": pattern, "dur": seconds(voice, 2.2, 3.4), "voice": voice, "screen": list(screen)}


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

def city_script(sid: str, city: str, data: dict, base: dict) -> dict:
    """Stesso stipendio e stessa spesa di QR-004, cambiano la stanza e i mezzi: il payoff è la distanza da Milano."""
    room, fare = round(data["room"]), round(data["pass"])
    costs = {b["label"]: -b["amount"] for b in base["body"] if b["role"] == "drop"}
    food, out = costs["SPESA ALIMENTARE"], costs["BAR E RISTORANTI"]
    start, milan = base["data"]["start"], base["data"]["end"]
    end = start - room - fare - food - out
    gap, more = abs(end - milan), "più" if end >= milan else "meno"
    big, money = city.upper(), c.num_it(start)

    s = copy.deepcopy(base)
    s.update(id=sid, title=f"{money} € al mese a {city}, da solo", topic=f"{money} € AL MESE A {big}", born_from="commenti", variant_of=base["id"])
    s["hooks"] = {
        "A": hook("NUMERO_SHOCK", f"{money} euro al mese a {city}. Guarda quanto resta.", f"{money} € A {big}", "QUANTO RESTA?"),
        "B": hook("COMMENTO_IN_FACCIA", f"«E a {city}?» Stessi {money} euro, vediamo.", f"«E A {big}?»", f"STESSI {money} €"),
        "C": hook("SFIDA_CHIUSA", f"{money} euro al mese: meglio Milano o {city}?", f"CON {money} €", f"MILANO O {big}?"),
    }
    s["body"] = [
        beat("setup", f"Stipendio netto: {money}. Vivi da solo.", 2.6, screen=["STIPENDIO NETTO, VIVI DA SOLO"]),
        beat("drop", f"Una stanza, non una casa: {room}.", 2.6, label="STANZA SINGOLA", amount=-room),
        beat("drop", f"Abbonamento ai mezzi: {fare}.", 2.0, label=data["pass_label"], amount=-fare),
        beat("drop", f"Spesa al supermercato: {food}.", 2.6, label="SPESA ALIMENTARE", amount=-food),
        beat("drop", f"Qualche cena fuori: {out}.", 2.2, label="BAR E RISTORANTI", amount=-out),
    ]
    s["payoff"] = beat("payoff", f"Restano {end} euro: {gap} {more} che a Milano. E mancano le bollette.", 4.2, screen=[f"RESTANO {end} €", f"{gap} € {more.upper()} CHE A MILANO", "BOLLETTE ESCLUSE"])
    s["cta"] = beat("cta", "E dove vivi tu, quanto costa una stanza?", 2.4, screen=["DA TE QUANTO COSTA UNA STANZA?"])
    s["data"] = {
        "start": start, "end": end, "unit": "€",
        "checks": [
            {"label": "resto", "expr": f"{start}-{room}-{fare}-{food}-{out}", "equals": end, "tol": 0.5},
            {"label": "distanza da Milano", "expr": f"{max(end, milan)}-{min(end, milan)}", "equals": gap, "tol": 0.5},
        ],
        "premises": [start, room, fare, food, out],
    }  # fmt: skip
    s["facts"] = [
        {"claim": f"Stanza singola a {city}: {room} € al mese in media", "source": data["room_source"], "url": data["room_url"], "as_of": data["room_as_of"], "confidence": "media", "recheck": True, "note": data.get("room_note", "Aprire la pagina e controllare la cifra.")},
        {"claim": f"Abbonamento mensile ai mezzi di {city} ({data['pass_name']}): {c.num_it(data['pass'], 0 if float(data['pass']).is_integer() else 2)} €", "source": data["pass_name"], "url": data["pass_url"], "as_of": data["pass_as_of"], "confidence": "media", "recheck": True, "note": data["pass_note"]},
        next(f for f in base["facts"] if "Istat" in f["source"]),
    ]
    s["comment_trigger"] = {"pattern": "STIMA_PERSONALE", "question": "E dove vivi tu, quanto costa una stanza?", "pinned": f"Qui c'è la stanza media di {city}. Tu quanto paghi, e in che zona?"}
    s["share_trigger"] = {"send_to": f"chi si è trasferito a {city} o ci sta pensando", "why": "mette in fila le cifre che di solito si scoprono dopo il trasloco"}
    s["source_line"] = f"Fonti: Immobiliare.it Insights 2026, Istat 2025, {data['pass_name']}"
    tag = re.sub(r"\W", "", city.lower())
    s["platforms"] = {
        "tiktok": {"caption": f"Vivere a {city} con {money} euro al mese: stanza, mezzi, spesa. L'avete chiesta nei commenti.", "hashtags": [f"#{tag}", "#affitto", "#costodellavita", "#stipendio"]},
        "instagram": {"caption": f"Avete chiesto {city}: stesso stipendio, stesso conto.\n\nDati: Immobiliare.it Insights ({month_name(data['room_as_of'])}), Istat 2025, tariffa {data['pass_name']}.\nSpesa e cene sono la media italiana di chi vive da solo fra 18 e 34 anni.", "hashtags": [f"#{tag}", "#affitto", "#costodellavita", "#fuorisede"]},
        "youtube": {"title": f"Vivere a {city} con {money} € al mese: quanto resta?", "description": f"Stanza singola, mezzi, spesa e qualche cena: un mese a {city} con {money} euro netti, confrontato con Milano. Fonti: Immobiliare.it Insights, Istat, {data['pass_name']}.", "tags": [f"vivere a {city.lower()}", f"affitto {city.lower()}", "costo della vita", f"stipendio {start} euro", "stanza singola"]},
    }  # fmt: skip
    s["poll"] = {"question": f"{money} € a {city}?", "a": "CI VIVO", "b": "IMPOSSIBILE"}
    total = start - end
    old = start - milan
    s["replies"] = swap(base["replies"], {"Milano": city, "MILANO": big, "milano": city.lower(), str(costs["STANZA SINGOLA"]): room, str(costs["METRO E TRAM"]): fare, str(milan): end, str(old): total})
    s["replies"]["source"] = f"Stanza: centro studi Immobiliare, {month_name(data['room_as_of'])}. Spesa e cene: Istat 2025, media italiana di chi vive da solo fra 18 e 34 anni. Quale voce per te è sbagliata?"
    for rule in s["replies"]["when"]:
        if rule.get("calc", "").startswith("N-"):
            rule["min"] = total + 38
        elif rule.get("calc", "").endswith("-N"):
            rule["max"] = total - 1
    return s


# --- conteggio ------------------------------------------------------------------------

def count_script(sid: str, base: dict, votes: dict, url: str, day: str) -> dict:
    """votes: {"a": n, "b": n, "altro": n} commenti con una posizione chiara sotto il dilemma `base`."""
    names, total = base["replies"]["sides"], sum(votes.values())
    winner, loser = ("a", "b") if votes["a"] >= votes["b"] else ("b", "a")
    lost, other = round(1000 * votes[loser] / total), round(1000 * votes["altro"] / total)
    left, end = 1000 - other, 1000 - other - lost
    first, second = names["a"], names["b"]
    stages = [beat("stage", f"Via chi ha un'altra regola: restano {left}.", 2.6, label="SENZA LE ALTRE REGOLE", remain=left)] if other else []
    close = " Di poco." if votes[winner] - votes[loser] < 0.1 * total else ""
    return {
        "id": sid, "format": "SM", "niche": base["niche"], "title": f"Vi ho contati: {first} o {second}?", "status": "pronto", "language": "it",
        "topic": f"{total} COMMENTI CONTATI", "born_from": "commenti", "variant_of": base["id"],
        "hooks": {
            "A": hook("NUMERO_SHOCK", f"{total} commenti, contati uno per uno. Guarda chi vince.", f"{total} COMMENTI", "GUARDA CHI VINCE"),
            "B": hook("ACCUSA_DIRETTA", "Qualcuno di voi ha torto. Vi ho contati tutti.", "QUALCUNO DI VOI HA TORTO", "VI HO CONTATI"),
            "C": hook("SFIDA_CHIUSA", f"{first.capitalize()} o {second}? Avete deciso.", first.upper(), f"O {second.upper()}?"),
        },
        "body": [
            beat("setup", "Mille puntini: siete voi, in proporzione ai commenti.", 2.8, screen=["OGNI PUNTINO È UNO DI VOI"], remain=1000),
            beat("note", f"La domanda: {base['poll']['question'].rstrip('?').lower()}?", 2.4, screen=[base["poll"]["question"].upper()], remain=1000),
            *stages,
            beat("note", f"Ora spengo chi dice: {names[loser]}.", 2.8, screen=[f"VIA CHI DICE: {names[loser].upper()}"], remain=left),
            beat("stage", f"Se ne spengono {lost}.", 2.6, label=f"SENZA «{names[loser].upper()}»", remain=end),
        ],
        "payoff": beat("payoff", f"Ne restano {end}. La più votata: {names[winner]}.{close}", 3.6, screen=[f"NE RESTANO {end}", names[winner].upper()]),
        "cta": beat("cta", "Tu da che parte stavi? E adesso?", 2.4, screen=["TU DA CHE PARTE STAVI?"]),
        "loop": "I mille puntini si riaccendono tutti insieme e la domanda torna aperta.",
        "data": {
            "start": 1000, "end": end, "direction": "down",
            "checks": [
                {"label": f"su 1.000: {names[loser]}", "expr": f"{votes[loser]}/{total}*1000", "equals": lost, "tol": 0.51},
                {"label": "senza le altre regole", "expr": f"1000-{votes['altro']}/{total}*1000", "equals": left, "tol": 0.51},
                {"label": f"su 1.000: {names[winner]}", "expr": f"{votes[winner]}/{total}*1000", "equals": end, "tol": 1.01},
            ],
            "premises": [1000, total, *c.numbers_in(base["poll"]["question"])],
        },
        "facts": [{
            "claim": f"{total} commenti con una posizione chiara: {votes['a']} «{first}», {votes['b']} «{second}», {votes['altro']} con un'altra regola", "source": "Commenti ai nostri video, contati con regole automatiche", "url": url, "as_of": day,
            "confidence": "media", "recheck": True, "note": "Rileggere 20 commenti a caso: se più di 2 sono contati dalla parte sbagliata, non pubblicare.",
        }],
        "comment_trigger": {"pattern": "SCHIERAMENTO", "question": "Tu da che parte stavi? E adesso?", "pinned": "Se leggendo gli altri hai cambiato idea: qual è stata la frase che ti ha convinto?"},
        "share_trigger": {"send_to": "chi era sicuro di avere ragione", "why": "riapre la discussione con un conteggio al posto di un'opinione"},
        "source_line": f"Fonte: {total} commenti ai nostri video. Non è un sondaggio rappresentativo",
        "platforms": {
            "tiktok": {"caption": f"{first.capitalize()} o {second}: abbiamo contato i vostri commenti.", "hashtags": ["#dilemma", "#soldi", "#statistica", "#commenti"]},
            "instagram": {"caption": f"Avete scritto in {total}. Li abbiamo contati.\n\nConta solo chi ha preso posizione sotto il video: non è un sondaggio, siete voi.", "hashtags": ["#dilemma", "#soldi", "#statistica", "#chiharagione"]},
            "youtube": {"title": f"{first.capitalize()} o {second}? Vi ho contati", "description": f"{total} commenti sotto lo stesso dilemma, portati su 1.000 puntini. Non è un sondaggio rappresentativo: sono le persone che hanno commentato.", "tags": ["dilemma", "soldi", "commenti", "statistica", "chi ha ragione"]},
        },
        "risk_flags": ["Non presentarlo come un sondaggio: è il conteggio di chi ha commentato."],
        "poll": base["poll"],
        "replies": {
            "source": f"Sono {total} commenti ai nostri video, contati con regole automatiche e riletti a campione. Non è un sondaggio. Tu che cosa avevi scritto?",
            "when": [],
            "open": ["Hai cambiato idea leggendo gli altri?", "Qual è stato il commento che ti ha fatto arrabbiare di più?", "Quale lite contiamo la prossima volta?"],
        },
    }  # fmt: skip
