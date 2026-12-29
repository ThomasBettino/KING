"""Verdetto sui test (WIN / ITERATE / KILL), ciclo di vita dei format, slot riassegnati.

    python3 -m pipelines.kill_switch            dati veri: scrive verdetti e sposta gli slot futuri
    python3 -m pipelines.kill_switch --prova    dati veri, mostra soltanto
    python3 -m pipelines.kill_switch --mock     dati finti, mostra soltanto
    python3 -m pipelines.kill_switch --simula   quante volte sbaglierebbe, con numeri da account piccolo

Test fallito = weighted_retention_and_shares_per_reach sotto la soglia di growth/thresholds.json.
Tre fallimenti di fila su un format o una nicchia: DEPRECATED, gli slot vanno al format migliore.
"""
from __future__ import annotations

import argparse
import math
import random
import sys
from datetime import timedelta
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from growth.analytics import compare_median
from pipelines import build_calendar
from pipelines import common as c
from pipelines import diagnose, rules, validate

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


def verdict(test: dict, rows: list, thresholds: dict) -> dict:
    """{status, index, platforms, reason}. INSUFFICIENT non conta come fallimento e non azzera la serie."""
    sample = thresholds["sample"]
    moment = min(compare_median.as_of(rows), c.parse_dt(f"{test['readout']}T23:59:59"))
    median, platforms, low = compare_median.medians(rows, thresholds, moment), {}, []
    for platform in c.PLATFORMS:
        found = [
            r for r in rows
            if r["platform"] == platform and r["content_id"][:2] == test["format"] and test["from"] <= r["published_at"][:10] <= test["to"]
            and not r["eligibility_flags"] and r["retention"] is not None and r["shares"] is not None
            and c.parse_dt(r["captured_at"]) - c.parse_dt(r["published_at"]) >= timedelta(hours=sample["verdict_after_hours"])
        ]  # fmt: skip
        ready = median[platform]["retention"] and median[platform]["shares_per_reach"]
        if ready and len(found) >= sample["min_posts_test"] and sum(r["audience"] for r in found) >= sample["min_reach_test"]:
            platforms[platform] = pooled(found, median[platform], thresholds)
            if platforms[platform]["retention"] < thresholds["platforms"][platform]["retention"]["limit"]:
                low.append(platform)
    if len(platforms) < sample["min_platforms_test"]:
        return {"status": "INSUFFICIENT", "index": None, "platforms": platforms, "reason": f"servono {sample['min_posts_test']} post e {c.num_it(sample['min_reach_test'])} persone raggiunte su almeno {sample['min_platforms_test']} piattaforme"}
    index, limits = round(c.median(p["index"] for p in platforms.values()), 2), thresholds["verdict"]
    if len(low) >= limits["absolute_guard"]["platforms_under_limit"]:
        return {"status": "KILL", "index": index, "platforms": platforms, "reason": f"retention sotto il limite assoluto su {', '.join(c.PLATFORM_NAMES[p] for p in low)}"}
    status = "KILL" if index < limits["fail_below"] else "WIN" if index >= limits["win_from"] else "ITERATE"
    return {"status": status, "index": index, "platforms": platforms, "reason": f"indice {c.num_it(index, 2)}: KILL sotto {c.num_it(limits['fail_below'], 2)}, WIN da {c.num_it(limits['win_from'], 2)}"}


def comparable(test: dict, base: dict, rows: list) -> tuple:
    """(post del test, post del riferimento, lasciati fuori): solo quelli con un tipo di apertura presente in tutti e due,
    e nel test solo i video che applicano davvero la modifica.

    Le aperture cambiano da un lotto all'altro: senza questo filtro il confronto misurerebbe loro, non la modifica in prova."""
    scripts = c.load_scripts()

    def applied(row: dict, t: dict) -> bool:
        script = scripts.get(row["content_id"])
        return not (script and "rule" in t and validate.test_problems(script, row["hook"], t["rule"]))

    def opening(row: dict) -> str:
        return scripts.get(row["content_id"], {}).get("hooks", {}).get(row["hook"], {}).get("pattern", "")

    groups = [[r for r in rows if r["content_id"][:2] == t["format"] and t["from"] <= r["published_at"][:10] <= t["to"] and not r["eligibility_flags"]] for t in (test, base)]
    valid = [[r for r in group if applied(r, t)] for group, t in zip(groups, (test, base))]
    shared = {opening(r) for r in valid[0]} & {opening(r) for r in valid[1]}
    kept = [[r for r in group if opening(r) in shared] for group in valid]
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
    held = ratio <= check["ratio"] if check["direction"] == "giù" else ratio >= check["ratio"]
    fair = f", a parità di apertura e di modifica ({left_out} post fuori dal confronto)" if left_out else ""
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
    """Stato di un format o di una nicchia, ricalcolato da zero sui verdetti in ordine di data."""
    streak = wins = 0
    history, status, why = [], "ACTIVE", ""
    rule = thresholds["lifecycle"]
    for test in sorted((t for t in tests if t["status"] in DECIDED), key=lambda t: t["from"]):
        history.append(test["status"])
        streak = streak + 1 if test["status"] == "KILL" else 0
        wins += test["status"] == "WIN"
        if streak >= deprecate_after:
            status, why = "DEPRECATED", f"{streak} test falliti di fila"
            break
        if len(history) >= rule["zombie_tests_without_win"] and not wins:
            status, why = "DEPRECATED", f"{len(history)} test senza un WIN"
            break
    if status == "ACTIVE" and history[-rule["scale_window"] :].count("WIN") >= rule["scale_wins"]:
        status, why = "SCALE", f"{rule['scale_wins']} WIN negli ultimi {rule['scale_window']} test"
    return {"status": status, "fail_streak": streak, "tests_done": len(history), "wins": wins, "why": why}


def update_life(registry: dict, thresholds: dict, deprecate_after: int) -> list:
    changes = []
    for group, key in (("formats", "format"), ("niches", "niche")):
        for name, entry in registry[group].items():
            new = life([t for t in registry["tests"] if t[key] == name], thresholds, deprecate_after)
            if new["status"] != entry["status"]:
                changes.append(f"{entry['name']}: {entry['status']} → {new['status']} ({new['why'] or 'serie interrotta'})")
            entry.update({k: new[k] for k in ("status", "fail_streak", "tests_done", "wins")})
    return changes


def ranking(registry: dict) -> list:
    """Format ancora vivi, dal segnale migliore: mediana degli ultimi due indici, 1 se non ci sono dati."""

    def signal(fmt):
        found = [t["result"]["index"] for t in sorted(registry["tests"], key=lambda t: t["from"]) if t["format"] == fmt and t["status"] in DECIDED]
        return c.median(found[-2:]) or 1.0

    alive = [f for f, x in registry["formats"].items() if x["status"] != "DEPRECATED" and registry["niches"][x["niche"]]["status"] != "DEPRECATED"]
    return sorted(alive, key=signal, reverse=True)


# --- slot ------------------------------------------------------------------------------

def started_slots() -> set:
    """(giorno, contenuto) già consegnati a una piattaforma: non si spostano."""
    if not c.P.queue.exists():
        return set()
    return {(i["publish_at"][:10], i["content_id"].rstrip("T")) for i in c.read_json(c.P.queue)["items"].values() if i["status"] in ("scheduled", "published") or i["in_flight"]}


class Topics:
    """Argomenti liberi di un format: script e riserve mai usati, poi seguiti dei contenuti migliori."""

    def __init__(self, calendars: dict, rows: list):
        self.scripts, self.backlog = c.load_scripts(), c.load_backlog()
        used = {s.get("content_id") for cal in calendars.values() for d in cal["days"] for s in d["slots"]}
        self.free = {f: [i for i in [*self.scripts, *self.backlog] if i.startswith(f) and not i.endswith("T") and i not in used] for f in c.FORMATS}
        self.best = {f: [r["content_id"].rstrip("T") for r in sorted((r for r in rows if r["index"] is not None and r["content_id"].startswith(f)), key=lambda r: -r["index"])] for f in c.FORMATS}
        self.new = []

    def take(self, fmt: str) -> str:
        if self.free[fmt]:
            return self.free[fmt].pop(0)
        winners = list(dict.fromkeys(self.best[fmt])) or [i for i in self.scripts if i.startswith(fmt) and not i.endswith("T")]
        source = winners[len(self.new) % min(3, len(winners))]
        base = self.scripts.get(source) or self.backlog[source]
        number = max(int(i[3:6]) for i in [*self.scripts, *self.backlog] if i.startswith(fmt)) + 1
        topic = {
            "id": f"{fmt}-{number:03d}", "format": fmt, "niche": base["niche"], "title": f"Seguito: {base['title']}",
            "angle": f"Stesso meccanismo di {source}, fra i più forti del format: cambia la cifra, la città o la persona, scelta fra le idee dei commenti.",
            "hook_seed": "Da scrivere sul commento più votato sotto il video di partenza.", "comment_question": "La domanda che ha funzionato sotto il video di partenza.",
            "send_to": base.get("send_to") or base["share_trigger"]["send_to"], "data_needed": "Una cifra nuova con la sua fonte", "poll": base["poll"], "sequel_of": source,
        }  # fmt: skip
        self.backlog[topic["id"]] = topic
        self.new.append(topic)
        return topic["id"]


def reallocate(registry: dict, calendars: dict, rows: list, thresholds: dict, started: set | None = None) -> tuple:
    """Slot futuri dei format DEPRECATED al migliore; slot in più per chi è in SCALE. (messaggi, argomenti nuovi)"""
    order, plan, started = ranking(registry), build_calendar.load_plan(), started or set()
    if not order:
        return [f"Tutti i format sono DEPRECATED: aprire la prima nicchia di riserva, {registry['reserve_niches'][0]}"], []
    topics, notes = Topics(calendars, rows), []
    today = max(c.now().date(), compare_median.as_of(rows).date()) if rows else c.now().date()
    orders = {f: max((s["order"] for cal in calendars.values() for d in cal["days"] for s in d["slots"] if s.get("format") == f), default=-1) + 1 for f in c.FORMATS}
    scaling = [f for f in order if registry["formats"][f]["status"] == "SCALE"]

    def fill(day, old, fmt, **extra):
        content = topics.take(fmt)
        new = build_calendar.make_slot(old["slot"], content, orders[fmt], day["date"], plan, registry, topics.scripts, topics.backlog)
        orders[fmt] += 1
        day["slots"][day["slots"].index(old)] = {**new, **extra}
        day["stories"] = build_calendar.make_stories(c.parse_day(day["date"]), [s for s in day["slots"] if s.get("content_id")], plan, topics.scripts, topics.backlog)
        return content

    for calendar in calendars.values():
        for day in calendar["days"]:
            date = c.parse_day(day["date"])
            if date <= today:
                continue
            for slot in list(day["slots"]):
                if slot["status"] == "CONDITIONAL":
                    if scaling and day["date"] >= thresholds["output"]["scale_from"] and date <= today + timedelta(days=SCALE_DAYS):
                        content = fill(day, slot, scaling[0], scale=True)
                        notes.append(f"{day['date']}: terzo slot a {c.FORMATS[scaling[0]]} ({content})")
                elif slot["format"] not in order and (day["date"], slot["content_id"]) not in started:
                    fmt = order[0]
                    if fmt == next((s["format"] for s in day["slots"] if s is not slot and s.get("format") in order), None) and len(order) > 1 and registry["formats"][fmt]["status"] != "SCALE":
                        fmt = order[1]  # stesso format due volte al giorno solo se è in SCALE
                    content = fill(day, slot, fmt, reallocated_from={"format": slot["format"], "content_id": slot["content_id"]})
                    notes.append(f"{day['date']}: {slot['content_id']} esce, entra {content}")
    return notes, topics.new


# --- report e comandi ----------------------------------------------------------------------

def table(tests: list) -> str:
    return c.md_table(
        ("Test", "Verdetto", "Indice", "Ipotesi", "Motivo"),
        [(t["id"], t["status"], "n.d." if t["result"]["index"] is None else c.num_it(t["result"]["index"], 2), t["result"]["hypothesis"], t["result"]["reason"]) for t in tests],
    )


def post_mortem(test: dict, found: dict, setup: dict) -> str:
    """Perché un test è fallito: cause contate sui suoi post, prossima mossa."""
    posts = [p for p in found["posts"] if p["row"]["content_id"][:2] == test["format"] and test["from"] <= p["row"]["published_at"][:10] <= test["to"]]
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
    registry, setup = c.read_json(c.P.registry), rules.load()
    done = judge_all(registry, rows, thresholds)
    changes = update_life(registry, thresholds, setup["deprecate_after"])
    say(table(done) if done else "Nessun test nuovo arrivato alla lettura (servono 72 ore dopo l'ultimo post).")
    for text in changes:
        say(f"  {text}")
    calendars = {p: c.read_json(p) for p in c.calendar_files()}
    notes, new = reallocate(registry, calendars, rows, thresholds, started_slots() if dataset == "REAL" else set())
    for text in notes:
        say(f"  {text}")
    if dataset == "MOCK_ONLY":
        text = f"# Verdetti di prova\n\n> **MOCK_ONLY.** Dati finti: il registro e il calendario veri non cambiano.\n\n{table(done)}\n\n" + ("\n".join(f"- {x}" for x in changes + notes) or "Nessun format cambia stato.") + "\n"
        c.write_text(c.P.mock_reports / "verdetti_MOCK_ONLY.md", text)
    elif write:
        found = diagnose.diagnose(dataset)
        for test in done:
            if test["status"] == "KILL":
                c.write_text(c.P.reports / f"postmortem_{test['id']}.md", post_mortem(test, found, setup))
        registry["log"] += [{"at": c.now().date().isoformat(), "event": x} for x in changes + notes]
        c.write_json(c.P.registry, registry)
        if notes:
            if new:
                backlog = c.read_json(c.P.backlog)
                backlog["topics"] += new
                c.write_json(c.P.backlog, backlog)
            for path, calendar in calendars.items():
                c.write_json(path, calendar)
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
