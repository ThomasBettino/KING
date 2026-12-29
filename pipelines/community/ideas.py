"""Dai commenti ai prossimi video: raggruppa le richieste, le conta, scrive growth/market_intel/comment_ideas.json
e, quando i numeri bastano, genera lo script e lo mette in calendario.
"""
from __future__ import annotations

import re
from collections import Counter
from datetime import timedelta

from pipelines import build_calendar, validate
from pipelines import common as c
from pipelines.community import followups
from pipelines.community.classify import DEBATE, QUESTION, clean

LEAD_DAYS = 3  # anticipo minimo fra script generato e uscita: il tempo di rileggerlo
MAX_OPEN_TOPICS = 20  # argomenti nati dai commenti e non ancora scritti: oltre, il backlog diventa rumore
STOP = set(
    "a ad al alla allo ai alle anche ancora avere ci che chi come con cosa da dal dalla dei del della delle di dire e ed era essere fa fare fate gli ha hai hanno ho i il in io la le lei lo loro lui ma me meno mi mio molto ne nel "
    "nella no noi non o ogni per perche piu poi puo quale quando quanti quanto quello questa questo qui se sei senza si sia siamo solo sono sta su sul sulla te ti tra tu tua tuo tutti tutto un una uno va vi voi video "
    "euro anni mese mesi volta sempre mai cosi quindi allora invece dopo prima fatto detto grazie ciao vero".split()
)


def anonymise(text: str) -> str:
    """Toglie ciò che porta a una persona: menzioni, link, mail, telefoni."""
    text = re.sub(r"\S+@\S+|@[\w.]+|https?://\S+|www\.\S+|\+?\d[\d .-]{7,}\d", "", text)
    return re.sub(r"\s+", " ", text).strip()[:140]


def stems(text: str) -> set:
    words = re.findall(r"[a-z]{3,}", clean(text))
    return {w[:6].rstrip("aeiou") or w for w in words if w not in STOP}


def heat(voice: dict) -> int:
    return voice.get("likes", 0) + voice.get("replies", 0)


def said_in(script: dict) -> set:
    """Le parole che il video dice già: due commenti che le ripetono non sono un tema nuovo."""
    parts = [*script["hooks"].values(), *script["body"], script["payoff"], script["cta"]]
    return stems(" ".join([script["title"], script["topic"], *(p["voice"] for p in parts)]))


def clusters(voices: list, scripts: dict) -> list:
    """Raggruppa i commenti che tirano fuori la stessa parola, assente dal video. [(parola, commenti)]"""
    own = {sid: said_in(scripts[sid]) for sid in {v["script"] for v in voices}}
    left, groups = [(v, stems(v["text"]) - own[v["script"]]) for v in voices], []
    while left:
        counts = Counter(s for _, mine in left for s in mine)
        word, times = max(counts.items(), key=lambda kv: (kv[1], kv[0]), default=("", 0))
        if times < 2:
            break
        groups.append((word, [v for v, mine in left if word in mine]))
        left = [(v, mine) for v, mine in left if word not in mine]
    return groups + [("-".join(sorted(mine)[:3]), [v]) for v, mine in left if mine]


def summary(kind: str, ident: str, title: str, voices: list, fmt: str, **extra) -> dict:
    texts = list(dict.fromkeys(v["text"] for v in sorted(voices, key=heat, reverse=True)))
    likes, replies = sum(v.get("likes", 0) for v in voices), sum(v.get("replies", 0) for v in voices)
    return {
        "id": ident, "kind": kind, "title": title, "format": fmt, "comments": len(voices), "likes": likes, "replies": replies,
        "score": round(len(voices) + likes / 5 + replies, 1), "from": sorted({v["script"] for v in voices}), "examples": texts[:3], **extra,
    }  # fmt: skip


def collect(voices: list, scripts: dict, dataset: str) -> dict:
    """Le idee in ordine di forza. `voices`: commenti già classificati e resi anonimi."""
    rule, ideas = c.load_thresholds()["community"], []
    by_city = {}
    for voice in voices:
        if voice.get("city"):
            by_city.setdefault(voice["city"], []).append(voice)
    costs = c.read_json(c.P.intel / "cities.json")["cities"]
    done = {s["title"] for s in scripts.values()}
    for city, group in by_city.items():
        title, missing = f"1.500 € al mese a {city}, da solo", rule["city_min_comments"] - len(group)
        ready = "script già scritto" if title in done else f"mancano {missing} richieste" if missing > 0 else "pronto da generare" if city in costs else f"servono stanza media e abbonamento ai mezzi di {city} in market_intel/cities.json"
        ideas.append(summary("citta", "citta-" + re.sub(r"\W+", "-", clean(city)), title, group, "QR", city=city, next=ready))
    for sid in sorted({v["script"] for v in voices if v.get("side")}):
        base = scripts[sid]
        group = [v for v in voices if v["script"] == sid and v["label"] == DEBATE and v.get("about")]
        votes = {k: sum(v.get("side", "") == s for v in group) for k, s in (("a", "a"), ("b", "b"), ("altro", ""))}
        clear, small = votes["a"] + votes["b"], min(votes["a"], votes["b"])
        if clear + votes["altro"] < rule["count_min_comments"]:
            ready = f"mancano {rule['count_min_comments'] - clear - votes['altro']} commenti schierati"
        elif small < rule["count_min_minority"] * clear:
            ready = "risultato scontato: non c'è una lite da contare"
        else:
            ready = "script già scritto" if any(s.get("variant_of") == sid and s["format"] == "SM" for s in scripts.values()) else "pronto da generare"
        names = base["replies"]["sides"]
        ideas.append(summary("conteggio", f"conteggio-{sid.lower()}", f"Vi ho contati: {names['a']} o {names['b']}?", group, "SM", votes=votes, base=sid, next=ready))
    # i casi già previsti dallo script tornano fra le idee solo se hanno acceso una discussione
    rest = [v for v in voices if v["label"] in (QUESTION, DEBATE) and not v.get("city") and (heat(v) >= rule["idea_min_heat"] or not (v.get("side") or v.get("answered_by_rule")))]
    for word, found in clusters(rest, scripts):
        hot = sum(heat(v) for v in found)
        if len(found) < rule["idea_min_comments"] and hot < rule["idea_min_heat"]:
            continue
        top = max(found, key=lambda v: (heat(v), len(v["text"])))
        asked = sum(v["label"] == QUESTION for v in found) * 2 >= len(found)
        fmt = Counter(v["script"][:2] for v in found).most_common(1)[0][0]
        kind = ("domanda" if asked else "critica") + (" ricorrente" if len(found) >= rule["idea_min_comments"] else " accesa")
        ideas.append(summary(kind, f"tema-{word}", f"«{top['text'][:90]}»", found, fmt, next="argomento da scrivere: serve la risposta con una fonte"))
    ideas.sort(key=lambda i: -i["score"])
    return {"schema_version": "2026.1", "dataset": dataset, "updated_at": c.now().isoformat(), "comments_read": len(voices), "rules": {k: v for k, v in rule.items() if k != "note"}, "ideas": ideas[:40]}


def save(doc: dict) -> None:
    """Riscrive il file solo se le idee sono cambiate: un giro senza novità non tocca il repository."""
    old = c.read_json(c.P.comment_ideas) if c.P.comment_ideas.exists() else {}
    if {**old, "updated_at": ""} != {**doc, "updated_at": ""}:
        c.write_json(c.P.comment_ideas, doc)


# --- dall'idea allo script -------------------------------------------------------------

def next_id(fmt: str, scripts: dict, backlog: dict, reserved: str = "") -> str:
    if reserved and reserved not in scripts:
        return reserved
    return f"{fmt}-{max(int(i[3:6]) for i in [*scripts, *backlog] if i.startswith(fmt)) + 1:03d}"


def draft(idea: dict, scripts: dict, backlog: dict, post_urls: dict) -> dict | None:
    """Lo script completo, per le due famiglie che si calcolano da sole."""
    if idea["next"] != "pronto da generare":
        return None
    if idea["kind"] == "citta":
        book = c.read_json(c.P.intel / "cities.json")
        # QR-013 è lo slot già in calendario per «la città scelta dai commenti»
        return followups.city_script(next_id("QR", scripts, backlog, "QR-013"), idea["city"], book["cities"][idea["city"]], scripts[book["base_script"]])
    return followups.count_script(next_id("SM", scripts, backlog), scripts[idea["base"]], idea["votes"], post_urls.get(idea["base"], ""), c.now().date().isoformat())


def grow(doc: dict, post_urls: dict, say=print) -> list:
    """Scrive gli script pronti, li mette in calendario e aggiunge gli argomenti nuovi al backlog. Solo su commenti veri."""
    if doc["dataset"] != "REAL":
        raise ValueError("idee MOCK_ONLY: non generano script veri")
    scripts, backlog, made = c.load_scripts(), c.load_backlog(), []
    for idea in doc["ideas"]:
        script = draft(idea, scripts, backlog, post_urls)
        if not script:
            continue
        report = validate.check_script(script)
        if not report.ok:
            idea["next"] = f"script generato ma non valido: {report.errors[0]}"
            say(f"  {idea['title']}: {idea['next']}")
            continue
        c.write_json(c.P.scripts / f"{script['id']}.json", script)
        scripts[script["id"]] = script
        day = build_calendar.bring_forward(script["id"], (c.now().date() + timedelta(days=LEAD_DAYS)).isoformat())
        idea.update(script_id=script["id"], next=f"script {script['id']} scritto, " + (f"in calendario il {day}" if day else "in attesa di uno slot"))
        made.append(script["id"])
        say(f"  {idea['title']}: {idea['next']}")
    add_topics(doc, scripts, backlog, say)
    return made


def add_topics(doc: dict, scripts: dict, backlog: dict, say) -> None:
    """Le altre idee, dalla più forte, diventano argomenti: servono dati con una fonte, quindi non si scrivono da sole."""
    known = {key: t["id"] for t in backlog.values() if t.get("from_comment") for key in (t["idea_id"], t["hook_seed"])}
    room = MAX_OPEN_TOPICS - len({i for i in known.values() if i not in scripts})
    new = []
    for idea in [i for i in doc["ideas"] if i["id"].startswith("tema-")]:
        seen = known.get(idea["id"]) or known.get(idea["title"])
        if seen or room <= 0:
            idea["next"] = f"già in backlog come {seen}" if seen else "in attesa: ci sono già troppi argomenti da scrivere"
            continue
        room -= 1
        base = scripts[idea["from"][0]]
        ident = next_id(idea["format"], scripts, backlog)
        topic = {
            "id": ident, "format": idea["format"], "niche": base["niche"], "title": f"Risposta a un commento: {idea['title'].strip('«»')[:60]}",
            "angle": f"{idea['comments']} commenti e {idea['replies']} risposte sotto {', '.join(idea['from'])}. Aprire con il commento letto a voce, senza nome.",
            "hook_seed": idea["title"], "comment_question": "La stessa domanda, girata a chi guarda.", "send_to": base["share_trigger"]["send_to"],
            "data_needed": "La risposta, con una fonte verificabile", "poll": base["poll"], "from_comment": True, "idea_id": idea["id"],
        }  # fmt: skip
        backlog[ident] = topic
        new.append(topic)
        idea["next"] = f"argomento {ident} aggiunto al backlog"
        say(f"  {idea['title']}: {idea['next']}")
    if new:
        book = c.read_json(c.P.backlog)
        book["topics"] += new
        c.write_json(c.P.backlog, book)
