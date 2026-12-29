"""Le prove che vengono dopo, perché il kill switch abbia sempre qualcosa da giudicare.

A un format che sta finendo le prove in programma ne nasce una nuova, dal difetto che gli è costato di più nelle ultime due settimane:
una modifica sola, un numero che la può smentire, il confronto con la prova prima. Le mosse possibili sono quelle del playbook in
diagnostic_rules_extra.json, campo «week».

La nicchia di riserva entra da sola in tre casi: tutti i format sono chiusi; ne resta uno solo, e senza un confronto il suo indice vale
sempre 1; dopo tre verdetti nessuno ha vinto e le views sono sotto il passo. Il format resta, cambia l'argomento: una variabile per volta.
Gli argomenti sono già in growth/scripts/backlog.json.
"""
from __future__ import annotations

from collections import Counter
from datetime import timedelta

from pipelines import build_calendar
from pipelines import common as c
from pipelines.topics import live_formats

NOTICE_DAYS = 10  # quanto prima nasce la prova: come l'anticipo del calendario, così il brief sa sempre che cosa far provare
LOOK_BACK_DAYS = 14
ENOUGH_VERDICTS = 3  # prima di dire che nessuno vince


def signal(registry: dict, fmt: str) -> float:
    """Mediana degli ultimi due indici del format nella sua nicchia di adesso, 1 se non ci sono dati."""
    found = [t["result"]["index"] for t in own_tests(registry, fmt) if t["result"] and t["result"]["index"] is not None]
    return c.median(found[-2:]) or 1.0


def own_tests(registry: dict, fmt: str) -> list:
    """Le prove di un format nella nicchia in cui lavora adesso, in ordine di data."""
    return sorted((t for t in registry["tests"] if t["format"] == fmt and t["niche"] == registry["formats"][fmt]["niche"]), key=lambda t: t["from"])


def alive(registry: dict) -> list:
    """I format che possono avere slot, dal segnale migliore."""
    return sorted(live_formats(registry), key=lambda f: signal(registry, f), reverse=True)


# --- la prossima prova -------------------------------------------------------------------

def costliest(registry: dict, fmt: str, found: dict, today) -> str:
    """La mossa per il difetto che è costato di più. Mai una delle ultime due; se non c'è un difetto, quella provata meno."""
    book = {name: play for name, play in found["setup"]["playbook"].items() if "week" in play}
    used = [t["action"] for t in registry["tests"] if t["format"] == fmt and t.get("action")]
    since, cost = (today - timedelta(days=LOOK_BACK_DAYS)).isoformat(), Counter()
    for post in found["posts"]:
        row = post["row"]
        if post["action"] in book and row["content_id"][:2] == fmt and row["published_at"][:10] >= since:
            cost[post["action"]] += max(1 - (row["index"] or 1), 0.05)
    order = [*(name for name, _ in cost.most_common()), *sorted(book, key=lambda name: (used.count(name), list(book).index(name)))]
    return next(name for name in order if name not in used[-2:])


def move(week: dict, fmt: str) -> dict:
    """La prova della settimana per quel format: una misura diversa per format si scrive {"QR": 4.2, ...}, e nel testo {max_seconds}."""
    out = {k: week[k] for k in ("variable", "hypothesis", "change", "new_openings") if k in week}
    if "rule" in week:
        out["rule"] = {k: v[fmt] if isinstance(v, dict) else v for k, v in week["rule"].items()}
        out["change"] = out["change"].format(**{k: c.num_it(v, 1) for k, v in out["rule"].items() if isinstance(v, float)})
    return out


def plan_tests(registry: dict, found: dict, today) -> list:
    """Aggiunge al registro le prove che mancano ai format vivi e toglie quelle non cominciate dei format chiusi. Ritorna che cosa ha aggiunto."""
    order, days, out = alive(registry), build_calendar.TEST_VIDEOS // build_calendar.pace(), []
    registry["tests"] = [t for t in registry["tests"] if t["format"] in order or t["status"] != "PLANNED" or t["from"] <= today.isoformat()]
    for fmt in order:
        mine, niche = own_tests(registry, fmt), registry["formats"][fmt]["niche"]
        last = max((c.parse_day(t["to"]) for t in mine), default=today)
        if last >= today + timedelta(days=NOTICE_DAYS):
            continue
        start = max(last, today + timedelta(days=build_calendar.LEAD_DAYS)) + timedelta(days=1)
        end = start + timedelta(days=days - 1)
        number = max((int(t["id"].rsplit("-", 1)[1]) for t in registry["tests"] if t["format"] == fmt), default=0) + 1
        test = {"id": f"T-{fmt}-{number}", "format": fmt, "niche": niche, "from": start.isoformat(), "to": end.isoformat(), "readout": (end + timedelta(days=3)).isoformat()}
        if mine:
            action, held = costliest(registry, fmt, found, today), [t for t in mine if t["status"] in ("WIN", "ITERATE")]
            play = found["setup"]["playbook"][action]
            versus = "account" if play["metric"] == "index" else (held or mine)[-1]["id"]  # l'ultima andata almeno come la media: battere un fallimento è troppo facile
            test.update(move(play["week"], fmt), action=action)
            test["check"] = {"metric": play["metric"], "versus": versus, "direction": play["direction"], "ratio": 1.0 if versus == "account" else play["ratio"]}
        else:
            test.update(variable="argomento", hypothesis=f"Con «{c.NICHES[niche]}» lo stesso format rende più della media dell'account.", change="Nessuna: argomento nuovo, format uguale. È la base di confronto delle prossime prove.")
            test["check"] = {"metric": "index", "versus": "account", "direction": "su", "ratio": 1.0}
        registry["tests"].append({**test, "status": "PLANNED", "result": None})
        out.append(f"{test['id']}, {c.date_it(start, prep='dal')} {c.date_it(end, prep='al')}: {test['change']}")
    return out


# --- la riserva ----------------------------------------------------------------------------

def nobody_wins(registry: dict) -> bool:
    """Tre verdetti per ogni format vivo e nemmeno un WIN."""
    live = [registry["formats"][f] for f in alive(registry)]
    return bool(live) and all(x["tests_done"] >= ENOUGH_VERDICTS and not x["wins"] for x in live)


def open_reserve(registry: dict, backlog: dict, late: bool, today) -> list:
    """Fa entrare la prossima nicchia di riserva che ha argomenti pronti, se serve. `late`: le views sono sotto il passo. Ritorna che cosa è cambiato."""
    live = alive(registry)
    if len(live) > 1 and not (late and nobody_wins(registry)):
        return []
    niche = next((n for n in registry["reserve_niches"] if any(t["niche"] == n for t in backlog.values())), None)
    if not niche:
        return []
    ready = [f for f in registry["formats"] if any(t["niche"] == niche and t["format"] == f for t in backlog.values())]
    if len(live) > 1:
        chosen, why = [f for f in live if f in ready][-1:], "nessun format ha vinto in tre verdetti e le views sono sotto il passo"  # l'ultimo in classifica
    else:
        chosen = sorted((f for f in ready if f not in live), key=lambda f: signal(registry, f), reverse=True)[: 2 - len(live)]
        why = f"restava solo «{c.FORMATS[live[0]]}», e senza un confronto l'indice vale sempre 1" if live else "tutti i format erano chiusi"
    if not chosen:
        return []
    old = set()
    for fmt in chosen:
        entry = registry["formats"][fmt]
        old.add(entry["niche"])
        registry["tests"] = [t for t in registry["tests"] if not (t["format"] == fmt and t["status"] == "PLANNED" and t["from"] > today.isoformat())]
        entry.update(niche=niche, status="ACTIVE", fail_streak=0, tests_done=0, wins=0)
    for name in old - {x["niche"] for x in registry["formats"].values()}:
        registry["niches"][name]["status"] = "DEPRECATED"
    registry["reserve_niches"].remove(niche)
    registry["niches"][niche] = {"name": c.NICHES[niche], "status": "ACTIVE", "fail_streak": 0, "tests_done": 0, "wins": 0}
    return [f"Entra la riserva «{c.NICHES[niche]}» con {' e '.join(f'«{c.FORMATS[f]}»' for f in chosen)}: {why}"]
