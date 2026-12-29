"""CriticAgent: importa i numeri, emette i verdetti, chiude i format che non reggono, scrive che cosa si è imparato.

Senza dati veri prova il motore su quelli finti: in quel caso registro, calendario, libreria e lezioni non cambiano."""
from __future__ import annotations

import contextlib
import io
from collections import Counter
from datetime import timedelta

from agents.base import Agent, Context, Kpi, Result
from growth.analytics import compare_median, fetch_metrics, followers, import_metrics
from pipelines import diagnose, kill_switch, next_tests
from pipelines import common as c

PATTERN_POSTS, LINE_POSTS = 15, 3  # sotto, un vantaggio può essere fortuna
STRONG, WEAK = 1.15, 0.85
RETRY = 1.25  # frase andata forte una volta sola: si riprova su un altro argomento


# --- libreria degli hook ----------------------------------------------------------------

def strength(row: dict, medians: dict) -> float | None:
    """Quanto l'apertura ferma lo scroll rispetto alla mediana della piattaforma: sopra 1 è meglio."""
    usual = medians[row["platform"]].get("skip_rate_3s")
    if row["skip_rate_3s"] and usual:
        return min(usual / row["skip_rate_3s"], 2.0)
    return row.get("index")


def grade(values: list, enough: int) -> dict:
    """{"posts", "strength", "status"} di un gruppo di post."""
    middle = round(c.median(values), 2) if values else None
    if not values:
        status = "NON_TESTATO"
    elif len(values) >= enough:
        status = "VINCENTE" if middle >= STRONG else "BOCCIATO" if middle <= WEAK else "NELLA_MEDIA"
    else:
        status = "DA_RIPROVARE" if enough == LINE_POSTS and middle >= RETRY else "IN_PROVA"
    return {"posts": len(values), "strength": middle, "status": status}


def hook_book(rows: list, medians: dict, scripts: dict) -> dict:
    """Ogni pattern e ogni frase d'apertura già scritta, con quello che ha reso."""
    by_line, by_pattern = {}, {}
    for row in rows:
        value, script = strength(row, medians), scripts.get(row["content_id"])
        if value is not None and script and not row["eligibility_flags"]:
            by_line.setdefault((row["content_id"], row["hook"]), []).append(value)
            by_pattern.setdefault(script["hooks"][row["hook"]]["pattern"], []).append(value)
    catalog = [p["id"] for p in c.read_json(c.P.intel / "hook_patterns.json")["patterns"]]
    lines = [{"script": sid, "hook": key, "pattern": h["pattern"], "voice": h["voice"], **grade(by_line.get((sid, key), []), LINE_POSTS)} for sid, s in scripts.items() for key, h in s["hooks"].items()]
    return {
        "schema_version": "2026.1",
        "note": f"Lo riscrive il Critico a ogni ciclo, solo con dati veri. strength: quanto l'apertura ferma lo scroll rispetto alla mediana della piattaforma, sopra 1 è meglio. Un pattern vince o perde dopo {PATTERN_POSTS} post, una frase dopo {LINE_POSTS}. L'Architetto sceglie da qui gli hook dei prossimi script.",
        "patterns": {ident: grade(by_pattern.get(ident, []), PATTERN_POSTS) for ident in catalog},
        "lines": sorted(lines, key=lambda x: (-(x["strength"] or 0), x["script"], x["hook"])),
    }  # fmt: skip


# --- lezioni -----------------------------------------------------------------------------

def verdicts(registry: dict, book: dict, found: dict | None) -> list:
    """Frasi per learnings.md. Solo indici relativi: il repository è pubblico."""
    out = []
    decided = sorted((t for t in registry["tests"] if t["status"] in kill_switch.DECIDED), key=lambda t: t["readout"], reverse=True)
    for test in decided[:6]:
        why = "" if test["result"]["reason"].startswith("indice") else f", {test['result']['reason']}"  # KILL con un indice buono: ha deciso il limite assoluto
        out.append(f"{test['id']}, {test['status']} ({c.num_it(test['result']['index'], 2)}{why}): {test['change']} Ipotesi {test['result']['hypothesis']}.")
    for ident, p in book["patterns"].items():
        if p["status"] in ("VINCENTE", "BOCCIATO"):
            out.append(f"Apertura {ident}: ferma lo scroll {c.num_it(p['strength'], 2)} volte la media su {p['posts']} post. {'Usarla di più.' if p['status'] == 'VINCENTE' else 'Lasciarla da parte.'}")
    if found:
        causes = Counter(p["stage"] for p in found["posts"] if p["stage"])
        for stage, n in causes.most_common(2):
            if n >= 3:
                action = next(p["action"] for p in found["posts"] if p["stage"] == stage)
                out.append(f"Difetto ricorrente, {found['setup']['labels'][stage].lower()}: {n} post su {len(found['posts'])}. {found['setup']['playbook'][action]['do']}")
    for entry in registry["formats"].values():
        if entry["status"] != "ACTIVE":
            out.append(f"Format {entry['name']}: {entry['status']}.")
    return out


def remember(lines: list) -> bool:
    """Aggiorna il blocco automatico di learnings.md. False se non c'era niente di nuovo."""
    path = c.P.growth / "learnings.md"
    text = path.read_text(encoding="utf-8")
    new = c.replace_block(text, "verdetti", "\n".join(f"- {x}" for x in lines) or "Nessun verdetto ancora.")
    if new != text:
        c.write_text(path, new)
    return new != text


# --- indicatori ----------------------------------------------------------------------------

def alarm(medians: dict, thresholds: dict) -> str:
    """Oltre il limite su tutte le piattaforme misurate: il difetto è in quello che i video hanno in comune, non in un format."""
    for metric, name, beyond in (("skip_rate_3s", "Lo scorrimento nei primi 3 secondi è sopra", lambda x, limit: x > limit), ("retention", "La quota guardata è sotto", lambda x, limit: x < limit)):
        seen = [beyond(medians[p][metric], thresholds["platforms"][p][metric]["limit"]) for p in c.PLATFORMS if medians.get(p, {}).get(metric) is not None]
        if len(seen) >= 2 and all(seen):
            return f"{name} l'allarme su tutte le piattaforme misurate: non è un format, è quello che i video hanno in comune. Prima mossa, la voce: registra le frasi dei prossimi tre video in {c.rel(c.P.scripts / 'vo')}/ (pipelines/README.md, «La voce»). Poi primo fotogramma e copertine"
    return ""


def trend(rows: list, thresholds: dict) -> float | None:
    """Retention e condivisioni degli ultimi sette giorni contro i sette prima."""
    if not rows:
        return None
    moment, ratios, weights = compare_median.as_of(rows), [], thresholds["target_metric"]["weighted_retention_and_shares_per_reach"]["weights"]
    for platform in c.PLATFORMS:
        weeks = [[r for r in rows if r["platform"] == platform and compare_median.usable(r, thresholds["sample"]) and timedelta(days=d) <= moment - c.parse_dt(r["published_at"]) < timedelta(days=d + 7)] for d in (0, 7)]
        keep = [c.median(r["retention"] for r in week) for week in weeks]
        share = [sum(r["shares"] or 0 for r in week) / max(sum(r["audience"] for r in week), 1) for week in weeks]
        if min(len(w) for w in weeks) >= thresholds["sample"]["min_posts_for_median"] and all(keep) and share[1]:
            ratios.append(weights["retention"] * keep[0] / keep[1] + weights["shares_per_reach"] * min(share[0] / share[1], 2.0))
    return round(c.median(ratios), 2) if ratios else None


def run(ctx: Context) -> Result:
    say, human, done = ctx.say, [], []
    try:
        measured = fetch_metrics.fetch(say)
        if measured["manual"]:
            human.append(f"{len(measured['manual'])} post da completare in {c.rel(fetch_metrics.todo_path())}, poi rilancia il ciclo")
    except import_metrics.MetricsError as exc:
        human.append(f"{c.rel(fetch_metrics.todo_path())} non si importa: {exc}")
    counted = followers.fetch(say)
    if counted:
        done.append(f"follower registrati: {', '.join(f'{c.PLATFORM_NAMES[p]} {c.num_it(n)}' for p, n in counted.items())}")

    real = ctx.real
    dataset, registry_before = "REAL" if real else "MOCK_ONLY", c.read_json(c.P.registry)
    table: list = []
    kill_switch.run(dataset, True, table.append)
    c.write_text(c.P.reports / "verdetti.txt" if real else c.P.mock_reports / "verdetti.txt", "\n".join(table) + "\n")
    with contextlib.redirect_stdout(io.StringIO()) as printed:
        diagnose.main(["--zitto"] if real else ["--mock", "--zitto"])
    found, registry, scripts = diagnose.diagnose(dataset), c.read_json(c.P.registry), c.load_scripts()
    rows, medians, thresholds = compare_median.prepare(dataset)
    weak = [p for p in found["posts"] if p["row"]["index"] is not None and p["row"]["index"] < thresholds["verdict"]["fail_below"]]
    where = printed.getvalue().strip().split("\n")[-1].replace("Report: ", "")
    done.append(("" if real else "prova sui dati finti: ") + f"{len(found['posts'])} post giudicati, {len(weak)} deboli, {sum(bool(p['stage']) for p in weak)} con una causa. Report in {where}")
    if real:
        before = {t["id"]: t["status"] for t in registry_before["tests"]}
        fresh = [t for t in registry["tests"] if t["status"] != before.get(t["id"], "PLANNED")]  # le prove nate in questo giro non hanno un prima
        done += [f"{t['id']}: {t['status']}, {t['result']['reason']}" for t in fresh]
        done += [x["event"] for x in registry["log"][len(registry_before["log"]) :]]
    book = hook_book(rows if real else [], medians, scripts)
    c.write_json(c.P.growth / "library" / "hooks.json", book)
    if real and remember(verdicts(registry, book, found)):
        done.append("lezioni aggiornate in growth/learnings.md")
    if not real:
        done.append("i verdetti veri partono 72 ore dopo l'ultimo post di ogni test")
    today = c.now().date().isoformat()
    due = [t for t in registry["tests"] if t["readout"] <= today]
    live = next_tests.alive(registry)
    if real and len(live) < 2:
        alone = f"Resta un solo format, «{c.FORMATS[live[0]]}», e senza un confronto i verdetti valgono poco" if live else "Tutti i format sono chiusi"
        human.append(f"{alone}. Le riserve con argomenti pronti sono finite: serve una nicchia nuova in {c.rel(c.P.intel / 'niche_scores.json')}, nel registro dei test e in {c.rel(c.P.backlog)}")
    if real and alarm(medians, thresholds):
        human.append(alarm(medians, thresholds))
    kpis = [
        Kpi("test letti alla scadenza", sum(t["status"] != "PLANNED" for t in due) / len(due) if due else None, 1.0, "%"),
        Kpi("post deboli con una causa trovata", sum(bool(p["stage"]) for p in weak) / len(weak) if weak else None, 0.9, "%"),
        Kpi("ultimi sette giorni contro i sette prima", trend(rows, thresholds) if real else None, 1.05, "volte"),
        Kpi("format in SCALE", sum(f["status"] == "SCALE" for f in registry["formats"].values()), 1),
    ]
    return Result(kpis, done, human, {"dataset": dataset}, mock=not real)


AGENT = Agent(
    "critic", "CriticAgent", "Trova dove abbiamo sbagliato, chiude i format morti dopo tre flop, scrive le lezioni.",
    ("analytics/data/", "experiments/registry.json", "thresholds.json"), ("experiments/", "calendar/", "library/hooks.json", "learnings.md"), run,
)  # fmt: skip
