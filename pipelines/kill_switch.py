"""Verdetto sui test (WIN / ITERATE / KILL), ciclo di vita dei format, slot riassegnati.

    python3 -m pipelines.kill_switch            dati veri: scrive verdetti e sposta gli slot futuri
    python3 -m pipelines.kill_switch --prova    dati veri, mostra soltanto
    python3 -m pipelines.kill_switch --mock     dati finti, mostra soltanto
    python3 -m pipelines.kill_switch --simula   quante volte sbaglierebbe, con numeri da account piccolo

Test fallito = weighted_retention_and_shares_per_reach sotto la soglia di growth/thresholds.json.
Tre fallimenti di fila su un format o una nicchia: DEPRECATED, gli slot vanno al format migliore.
Le prove che vengono dopo, e la nicchia di riserva, stanno in pipelines/next_tests.py.
"""
from __future__ import annotations

import argparse
import math
import random
import sys
from collections import Counter
from datetime import timedelta
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from growth.analytics import compare_median, okr
from pipelines import build_calendar
from pipelines import common as c
from pipelines import diagnose, next_tests, rules, validate
from pipelines.topics import Topics, in_play

DECIDED = ("WIN", "ITERATE", "KILL")
SCALE_DAYS = 7  # lo slot in più si riempie una settimana alla volta


# --- verdetto --------------------------------------------------------------------

def pooled(rows: list, median: dict, thresholds: dict) -> dict:
    """Più post della stessa piattaforma giudicati insieme: retention mediana, condivisioni sommate."""
    rule = thresholds["target_metric"]["weighted_retention_and_shares_per_reach"]
    k, cap = rule["prior_events"], rule["ratio_cap"]
    audience = sum(r["audience"] for r in rows)
    retention = c.median(r["retention"] for r in rows)
    keep = retention / median["retention"]
    shares = (sum(r["shares"] for r in rows) + k) / (median["shares_per_reach"] * audience + k)
    index = rule["weights"]["retention"] * min(keep, cap) + rule["weights"]["shares_per_reach"] * min(shares, cap)
    return {"posts": len(rows), "audience": int(audience), "retention": retention, "retention_ratio": round(keep, 2), "shares_ratio": round(shares, 2), "index": round(index, 2)}


def belongs(row: dict, test: dict) -> bool:
    """Il post fa parte della prova: stesso format, giorni giusti, e la nicchia che si sta provando. I video nati dai commenti valgono sempre.
    Il giorno è quello del piano, scritto nell'id: un video uscito la sera prima come anteprima resta nella sua prova."""
    same = row.get("guest") or row.get("niche", test["niche"]) == test["niche"]
    return bool(same) and row["content_id"][:2] == test["format"] and test["from"] <= row["post_id"][:10] <= test["to"] and not row["eligibility_flags"]


def giving(rows: list, thresholds: dict) -> int:
    """Quante piattaforme danno numeri. Un profilo personale di Instagram non ne dà: non può bloccare il giudizio delle altre."""
    seen = Counter(r["platform"] for r in rows if r["retention"] is not None and r["shares"] is not None)
    return max(1, sum(n >= thresholds["sample"]["min_posts_for_median"] for n in seen.values()))


def verdict(test: dict, rows: list, thresholds: dict) -> dict:
    """{status, index, platforms, reason}. INSUFFICIENT non conta come fallimento e non azzera la serie."""
    sample = thresholds["sample"]
    moment = min(compare_median.as_of(rows), c.parse_dt(f"{test['readout']}T23:59:59"))
    median, platforms, low = compare_median.medians(rows, thresholds, moment), {}, []
    for platform in c.PLATFORMS:
        found = [
            r for r in rows
            if r["platform"] == platform and belongs(r, test) and r["retention"] is not None and r["shares"] is not None
            and c.parse_dt(r["captured_at"]) - c.parse_dt(r["published_at"]) >= timedelta(hours=sample["verdict_after_hours"])
        ]  # fmt: skip
        ready = median[platform]["retention"] and median[platform]["shares_per_reach"]
        if ready and len(found) >= sample["min_posts_test"] and sum(r["audience"] for r in found) >= sample["min_reach_test"]:
            platforms[platform] = pooled(found, median[platform], thresholds)
            if platforms[platform]["retention"] < thresholds["platforms"][platform]["retention"]["limit"]:
                low.append(platform)
    live = giving(rows, thresholds)
    need = min(sample["min_platforms_test"], live)
    if len(platforms) < need:
        where = "su almeno una piattaforma" if need == 1 else f"su almeno {need} piattaforme"
        return {"status": "INSUFFICIENT", "index": None, "platforms": platforms, "reason": f"servono {sample['min_posts_test']} post e {c.num_it(sample['min_reach_test'])} persone raggiunte {where}"}
    index, limits = round(c.median(p["index"] for p in platforms.values()), 2), thresholds["verdict"]
    if len(low) >= min(limits["absolute_guard"]["platforms_under_limit"], live):
        return {"status": "KILL", "index": index, "platforms": platforms, "reason": f"retention sotto il limite assoluto su {', '.join(c.PLATFORM_NAMES[p] for p in low)}"}
    status = "KILL" if index < limits["fail_below"] else "WIN" if index >= limits["win_from"] else "ITERATE"
    return {"status": status, "index": index, "platforms": platforms, "reason": f"indice {c.num_it(index, 2)}: KILL sotto {c.num_it(limits['fail_below'], 2)}, WIN da {c.num_it(limits['win_from'], 2)}"}


def comparable(test: dict, base: dict, rows: list) -> tuple:
    """(post del test, post del riferimento, lasciati fuori): solo quelli con un tipo di apertura presente in tutti e due,
    e nel test solo i video che applicano davvero la modifica.

    Le aperture cambiano da un lotto all'altro: senza questo filtro il confronto misurerebbe loro, non la modifica in prova.
    Se in prova c'è proprio l'apertura («new_openings») contano invece tutte."""
    scripts = c.load_scripts()

    def applied(row: dict, t: dict) -> bool:
        script = scripts.get(row["content_id"])
        return not (script and "rule" in t and validate.test_problems(script, row["hook"], t["rule"]))

    def opening(row: dict) -> str:
        return scripts.get(row["content_id"], {}).get("hooks", {}).get(row["hook"], {}).get("pattern", "")

    groups = [[r for r in rows if belongs(r, t)] for t in (test, base)]
    valid = [[r for r in group if applied(r, t)] for group, t in zip(groups, (test, base))]
    shared = {opening(r) for r in valid[0]} & {opening(r) for r in valid[1]}
    kept = valid if test.get("new_openings") else [[r for r in group if opening(r) in shared] for group in valid]
    return *kept, sum(map(len, groups)) - sum(map(len, kept))


def hypothesis_result(test: dict, tests: dict, rows: list, index: float | None) -> str:
    """L'ipotesi specifica del test (es. «hook più corti, meno scroll»), confrontata con il test di riferimento."""
    check, left_out = test["check"], 0
    if check["versus"] == "account":
        ratio = index
    else:
        *pair, left_out = comparable(test, tests[check["versus"]], rows)
        ratios = []
        for platform in c.PLATFORMS:
            now, before = (c.median(r[check["metric"]] for r in group if r["platform"] == platform) for group in pair)
            if now is not None and before:
                ratios.append(now / before)
        ratio = c.median(ratios)
    if ratio is None:
        return "non valutabile"
    ratio = round(ratio, 2)  # si confronta il numero che si legge
    held = ratio <= check["ratio"] if check["direction"] == "giù" else ratio >= check["ratio"]
    same = "modifica" if test.get("new_openings") else "apertura e di modifica"
    fair = f", a parità di {same} ({left_out} post fuori dal confronto)" if left_out else ""
    return f"{'confermata' if held else 'smentita'}: {c.num_it(ratio, 2)} volte il riferimento, serviva {'al massimo' if check['direction'] == 'giù' else 'almeno'} {c.num_it(check['ratio'], 2)}{fair}"


def judge_all(registry: dict, rows: list, thresholds: dict) -> list:
    """Verdetti sui test arrivati alla lettura e non ancora decisi. Aggiorna il registro in memoria."""
    moment, done = compare_median.as_of(rows), []
    tests = {t["id"]: t for t in registry["tests"]}
    for test in registry["tests"]:
        if test["status"] in DECIDED or c.parse_dt(f"{test['to']}T12:00:00") + timedelta(hours=thresholds["sample"]["verdict_after_hours"]) > moment:
            continue
        result = verdict(test, rows, thresholds)
        test["status"] = result["status"]
        test["result"] = {
            "at": moment.date().isoformat(), "index": result["index"], "reason": result["reason"], "hypothesis": hypothesis_result(test, tests, rows, result["index"]),
            "platforms": {p: {k: v[k] for k in ("posts", "retention_ratio", "shares_ratio", "index")} for p, v in result["platforms"].items()},
        }  # fmt: skip
        done.append(test)
    return done


# --- ciclo di vita ------------------------------------------------------------------

def life(tests: list, thresholds: dict, deprecate_after: int) -> dict:
    """Stato di un format o di una nicchia, ricalcolato da zero sui verdetti in ordine di data. Chiudono solo i fallimenti di fila.

    Chi arriva in SCALE ci resta finché non perde una prova: con più slot la mediana dell'account diventa la sua, e il suo indice torna
    per forza intorno a 1 anche se rende come prima."""
    streak = wins = 0
    history, status, why, scale = [], "ACTIVE", "", False
    rule = thresholds["lifecycle"]
    for test in sorted((t for t in tests if t["status"] in DECIDED), key=lambda t: t["from"]):
        history.append(test["status"])
        streak = streak + 1 if test["status"] == "KILL" else 0
        wins += test["status"] == "WIN"
        scale = test["status"] != "KILL" and (scale or history[-rule["scale_window"] :].count("WIN") >= rule["scale_wins"])
        if streak >= deprecate_after:
            status, why = "DEPRECATED", f"{streak} test falliti di fila"
            break
    if status == "ACTIVE" and scale:
        status, why = "SCALE", f"{rule['scale_wins']} WIN in {rule['scale_window']} test"
    return {"status": status, "fail_streak": streak, "tests_done": len(history), "wins": wins, "why": why}


def update_life(registry: dict, thresholds: dict, deprecate_after: int) -> list:
    """Aggiorna lo stato di format e nicchie. Chi è chiuso resta chiuso: lo riapre solo una nicchia nuova.

    Un format che non vince mai chiude dopo cinque test, ma solo se un altro ha già vinto e può prendersi i suoi slot: l'indice è
    relativo alla media dell'account, quindi tre format buoni uguali fra loro stanno tutti intorno a 1 e nessuno vince."""
    changes, limit = [], thresholds["lifecycle"]["zombie_tests_without_win"]
    for group, own in (("formats", lambda name: next_tests.own_tests(registry, name)), ("niches", lambda name: [t for t in registry["tests"] if t["niche"] == name])):
        open_now = {name: life(own(name), thresholds, deprecate_after) for name, entry in registry[group].items() if entry["status"] != "DEPRECATED"}
        winners = [registry[group][name]["name"] for name, new in open_now.items() if new["wins"] and new["status"] != "DEPRECATED"]
        for name, new in open_now.items():
            entry = registry[group][name]
            if new["status"] == "ACTIVE" and new["tests_done"] >= limit and not new["wins"] and winners:
                new.update(status="DEPRECATED", why=f"{new['tests_done']} test senza un WIN, mentre {winners[0]} ha già vinto")
            if new["status"] != entry["status"]:
                changes.append(f"{entry['name']}: {entry['status']} → {new['status']} ({new['why'] or 'ha perso una prova'})")
            entry.update({k: new[k] for k in ("status", "fail_streak", "tests_done", "wins")})
    return changes


# --- slot ------------------------------------------------------------------------------

def started_slots() -> set:
    """(giorno, contenuto) già consegnati a una piattaforma: non si spostano."""
    return {(i["publish_at"][:10], i["content_id"].rstrip("T")) for i in c.queue_items() if i["status"] in ("scheduled", "published") or i["in_flight"]}


def reallocate(registry: dict, calendars: dict, rows: list, thresholds: dict, started: set | None = None) -> tuple:
    """Slot futuri dei format chiusi al migliore, quelli di una nicchia sostituita agli argomenti nuovi, uno in più al giorno per chi è in SCALE.

    Fino a dopodomani entra uno script già pronto, se serve preso da un giorno più avanti; se non c'è, un video fatto del format chiuso vale più di uno slot vuoto.
    Ritorna (messaggi, argomenti usati). Se gli argomenti finiscono il calendario si ferma lì: lo riallunga l'Architetto."""
    order, plan, started = next_tests.alive(registry), build_calendar.load_plan(), started or set()
    topics, notes = Topics(calendars.values(), rows, registry), []
    if not order:
        return notes, topics
    today = max(c.now().date(), compare_median.as_of(rows).date()) if rows else c.now().date()
    soon = today + timedelta(days=build_calendar.LEAD_DAYS)
    orders = {f: max((s["order"] for cal in calendars.values() for d in cal["days"] for s in d["slots"] if s.get("format") == f), default=-1) + 1 for f in c.FORMATS}
    scaling = [f for f in order if registry["formats"][f]["status"] == "SCALE"]

    def write(day, old, content, turn, **extra):
        new = build_calendar.make_slot(old["slot"], content, turn, day["date"], plan, registry, topics.scripts, topics.backlog)
        build_calendar.put(day, old, {**new, **extra}, plan, topics.scripts, topics.backlog)

    def fill(day, old, content, **extra):
        write(day, old, content, orders[content[:2]], **extra)
        orders[content[:2]] += 1

    def stale(day, slot) -> bool:
        """Non è ancora partito, e il suo format è chiuso o prova ormai un'altra nicchia."""
        return (day["date"], slot["content_id"]) not in started and (slot["format"] not in order or not in_play(topics.info(slot["content_id"]), registry))

    def borrow(fmt) -> str:
        """Uno script pronto preso dal primo giorno utile più avanti, che al suo posto riceve un argomento da scrivere."""
        for day in (d for calendar in calendars.values() for d in calendar["days"] if c.parse_day(d["date"]) > soon):
            for slot in day["slots"]:
                if slot["status"] == "SCRIPTED" and slot["format"] == fmt and (day["date"], slot["content_id"]) not in started and not stale(day, slot):
                    content = topics.take(fmt)
                    if content:
                        write(day, slot, content, slot["order"])
                    return slot["content_id"] if content else ""
        return ""

    for calendar in calendars.values():
        for day in calendar["days"]:
            date = c.parse_day(day["date"])
            if date <= today:
                continue
            for slot in list(day["slots"]):
                if slot["status"] == "CONDITIONAL":
                    if scaling and day["date"] >= thresholds["output"]["scale_from"] and date <= today + timedelta(days=SCALE_DAYS):
                        content = topics.ready(scaling[0]) if date <= soon else topics.take(scaling[0])
                        if content:
                            fill(day, slot, content, scale=True)
                            notes.append(f"{day['date']}: terzo slot a {c.FORMATS[scaling[0]]} ({content})")
                elif stale(day, slot):
                    fmt = slot["format"] if slot["format"] in order else order[0]
                    if fmt != slot["format"] and fmt == next((s["format"] for s in day["slots"] if s is not slot and s.get("format") in order), None) and len(order) > 1 and registry["formats"][fmt]["status"] != "SCALE":
                        fmt = order[1]  # stesso format due volte al giorno solo se è in SCALE
                    content = "" if date > soon else topics.ready(fmt) or borrow(fmt)
                    if not content and (date > soon or slot["status"] == "TO_WRITE"):
                        content = topics.take(fmt)
                    if content:
                        fill(day, slot, content, reallocated_from={"format": slot["format"], "content_id": slot["content_id"]})
                        notes.append(f"{day['date']}: {slot['content_id']} esce, entra {content}")
                    elif date > soon:
                        for other in calendars.values():
                            other["days"] = [d for d in other["days"] if d["date"] < day["date"]]
                        return [*notes, f"Calendario fermo {c.date_it(date - timedelta(days=1), prep='al')}: finiscono gli argomenti pronti"], topics
    return notes, topics


# --- report e comandi ----------------------------------------------------------------------

def table(tests: list) -> str:
    return c.md_table(
        ("Test", "Verdetto", "Indice", "Ipotesi", "Motivo"),
        [(t["id"], t["status"], "n.d." if t["result"]["index"] is None else c.num_it(t["result"]["index"], 2), t["result"]["hypothesis"], t["result"]["reason"]) for t in tests],
    )


def post_mortem(test: dict, found: dict, setup: dict) -> str:
    """Perché un test è fallito: cause contate sui suoi post, prossima mossa."""
    posts = [p for p in found["posts"] if p["row"]["content_id"][:2] == test["format"] and test["from"] <= p["row"]["post_id"][:10] <= test["to"]]
    causes = {}
    for p in posts:
        if p["stage"]:
            causes.setdefault((p["stage"], p["action"]), []).append(p)
    out = [f"# Post-mortem {test['id']}", "", f"**Ipotesi:** {test['hypothesis']} {test['result']['hypothesis'].capitalize()}.", f"**Verdetto:** {test['status']}, {test['result']['reason']}.", "", "## Cause trovate", ""]
    for (stage, action), group in sorted(causes.items(), key=lambda kv: -len(kv[1])):
        out.append(f"- **{setup['labels'][stage]}**, {len(group)} post su {len(posts)}: {', '.join(p['row']['post_id'] for p in group)}. {setup['playbook'][action]['do']}")
    if not causes:
        out.append("Nessuna regola scattata: il format rende meno in modo uniforme. Il prossimo test deve cambiare il meccanismo, non un dettaglio.")
    out += ["", "## Prossima ipotesi", ""]
    if causes:
        worst = min(max(causes.values(), key=len), key=lambda p: p["row"]["index"] if p["row"]["index"] is not None else 1)
        out.append(diagnose.hypothesis(worst, found))
    else:
        out.append("Aprire il format con il payoff già sullo schermo e raccontare come ci si arriva.")
    return "\n".join(out) + "\n"


def run(dataset: str, write: bool, say=print) -> int:
    rows, _, thresholds = compare_median.prepare(dataset)
    if not rows:
        say("Nessun dato vero importato: nessun verdetto. Calendario invariato.")
        return 0
    registry, setup, found = c.read_json(c.P.registry), rules.load(), diagnose.diagnose(dataset)
    today, real = max(c.now().date(), compare_median.as_of(rows).date()), dataset == "REAL"
    done = judge_all(registry, rows, thresholds)
    changes = update_life(registry, thresholds, setup["deprecate_after"])
    changes += next_tests.open_reserve(registry, c.load_backlog(), real and okr.behind("views"), today)
    changes += [f"Prova nuova: {x}" for x in next_tests.plan_tests(registry, found, today)]
    say(table(done) if done else "Nessun test nuovo arrivato alla lettura (servono 72 ore dopo l'ultimo post).")
    for text in changes:
        say(f"  {text}")
    calendars = {p: c.read_json(p) for p in c.calendar_files()}
    notes, topics = reallocate(registry, calendars, rows, thresholds, started_slots() if real else set())
    for text in notes:
        say(f"  {text}")
    if dataset == "MOCK_ONLY":
        text = f"# Verdetti di prova\n\n> **MOCK_ONLY.** Dati finti: il registro e il calendario veri non cambiano.\n\n{table(done)}\n\n" + ("\n".join(f"- {x}" for x in changes + notes) or "Nessun format cambia stato.") + "\n"
        c.write_text(c.P.mock_reports / "verdetti_MOCK_ONLY.md", text)
    elif write:
        for test in done:
            if test["status"] == "KILL":
                c.write_text(c.P.reports / f"postmortem_{test['id']}.md", post_mortem(test, found, setup))
        registry["log"] += [{"at": c.now().date().isoformat(), "event": x} for x in changes + notes]
        c.write_json(c.P.registry, registry)
        if changes or notes:
            topics.save()
            build_calendar.retest(calendars.values(), registry, today.isoformat())
            build_calendar.save([d for calendar in calendars.values() for d in calendar["days"]], build_calendar.load_plan())
    return 0


def simulate(thresholds: dict, deprecate_after: int, runs: int = 3000, seed: int = 11) -> list:
    """Format con qualità vera nota (1 = come la media): quanti ne chiudiamo, quanti ne raddoppiamo in 5 test.

    Rumore da account piccolo, ipotesi nostre: 800 persone per post di mediana, retention ±18%,
    condivisioni che variano di 2 volte da un video all'altro, 4 video per test."""
    rng, out = random.Random(seed), []
    median = {"retention": 0.5, "shares_per_reach": 0.005}
    for quality in (0.6, 0.75, 1.0, 1.3, 1.5):
        dead = scaled = 0
        for _ in range(runs):
            tests = []
            for n in range(5):
                platforms = []
                topics = [(rng.gauss(0, 0.12), rng.gauss(0, 0.5)) for _ in range(4)]
                for _ in c.PLATFORMS:
                    rows = []
                    for keep, share in topics:
                        audience = 800 * math.exp(rng.gauss(0, 0.8))
                        rate = median["shares_per_reach"] * quality * math.exp(share + rng.gauss(0, 0.5) - 0.25)
                        mean = rate * audience
                        rows.append({"audience": audience, "retention": median["retention"] * quality**0.5 * math.exp(keep + rng.gauss(0, 0.13)), "shares": max(0, round(rng.gauss(mean, math.sqrt(mean))))})
                    platforms.append(pooled(rows, median, thresholds)["index"])
                index = c.median(platforms)
                limits = thresholds["verdict"]
                tests.append({"from": str(n), "status": "KILL" if index < limits["fail_below"] else "WIN" if index >= limits["win_from"] else "ITERATE"})
            state = life(tests, thresholds, deprecate_after)
            streaks = "".join(t["status"][0] for t in tests)
            dead += "K" * deprecate_after in streaks
            scaled += state["status"] == "SCALE"
        out.append({"quality": quality, "killed": dead / runs, "scaled": scaled / runs})
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Verdetti, kill switch e riassegnazione degli slot.")
    ap.add_argument("--mock", action="store_true", help="dati finti MOCK_ONLY, non scrive registro e calendario")
    ap.add_argument("--prova", action="store_true", help="dati veri, mostra senza scrivere")
    ap.add_argument("--simula", action="store_true", help="stima gli errori del kill switch")
    args = ap.parse_args(argv)
    if args.simula:
        rows = simulate(c.load_thresholds(), rules.load()["deprecate_after"])
        print(c.md_table(("Condivisioni vere rispetto alla media", "Chiuso dopo 3 KILL di fila", "In SCALE al quinto test"), [(f"{c.num_it(r['quality'], 2)}×", c.pct_it(r["killed"], 1), c.pct_it(r["scaled"], 1)) for r in rows]))
        return 0
    return run("MOCK_ONLY" if args.mock else "REAL", not args.prova)


if __name__ == "__main__":
    sys.exit(main())
