"""«Dove abbiamo sbagliato?»: causa probabile per ogni video sotto la mediana e prossimi test.

    python3 -m pipelines.diagnose              dati veri; se mancano lo dice e si ferma
    python3 -m pipelines.diagnose --mock       prova sui dati finti MOCK_ONLY
    python3 -m pipelines.diagnose --solo-base  solo le regole di diagnostic_rules.json
"""
from __future__ import annotations

import argparse
import math
import sys
from datetime import timedelta
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from growth.analytics import compare_median, retention_drop
from pipelines import common as c
from pipelines import rules

LABEL = {
    "skip_rate_3s": "scorrono via nei primi 3 s",
    "retention": "quota guardata",
    "completion_rate": "arrivano alla fine",
    "comments_per_reach": "commenti",
    "shares_per_reach": "condivisioni",
    "likes_per_reach": "like",
    "non_follower_reach_share": "pubblico non follower",
    "payoff_loss_per_s": "persi al secondo nel payoff",
    "reach": "reach",
    "audience": "persone raggiunte",
    "index": "indice",
}
COUNTS = {"comments_per_reach": "comments", "shares_per_reach": "shares", "likes_per_reach": "likes"}
CHANCE = 0.10  # sopra il 10% la differenza può essere caso: segnale debole
MISMATCH_BELOW, MISMATCH_OTHERS = 0.78, 0.92
COLD_BELOW, COLD_POSTS = 0.85, 6
OPENING_POSTS, SAME = 8, 0.10  # con meno post, o con un distacco più piccolo, la differenza fra aperture è rumore


def show(metric: str, value) -> str:
    if value is None:
        return "n.d."
    if metric in ("reach", "audience"):
        return c.num_it(value)
    if metric == "index":
        return c.num_it(value, 2)
    return c.pct_it(value, 2 if metric.endswith("per_reach") else 1)


def not_ready(row: dict, median: dict, sample: dict) -> str | None:
    """Perché un post non si può ancora giudicare."""
    hours = (c.parse_dt(row["captured_at"]) - c.parse_dt(row["published_at"])).total_seconds() / 3600
    if hours < sample["diagnosis_after_hours"]:
        return f"rilevato dopo {hours:.0f} ore, servono {sample['diagnosis_after_hours']}"
    if row["audience"] < sample["min_reach_post"]:
        return f"visto da {row['audience']:.0f} persone, ne servono {sample['min_reach_post']}"
    if median["retention"] is None:
        return f"meno di {sample['min_posts_for_median']} post negli ultimi {sample['median_window_days']} giorni"
    return None


def by_chance(seen: float, expected: float) -> float:
    """Probabilità di vederne così pochi per puro caso, quando se ne aspettano `expected` (Poisson)."""
    if expected > 300:
        return 0.5 * (1 + math.erf((seen + 0.5 - expected) / math.sqrt(2 * expected)))
    term = total = math.exp(-expected)
    for k in range(1, int(seen) + 1):
        term *= expected / k
        total += term
    return min(total, 1.0)


def solid(rule: dict, rows: list, medians: dict) -> bool:
    """Tre commenti invece di cinque non sono un segnale. Vale per le metriche che contano eventi rari;
    con più post dello stesso contenuto si sommano gli eventi."""
    metric = rules.subject(rule["condition"])
    if metric not in COUNTS:
        return True
    expected = sum(medians[r["platform"]][metric] * r["audience"] for r in rows)
    return by_chance(sum(r[COUNTS[metric]] for r in rows), expected) <= CHANCE


def judge(row: dict, median: dict, setup: dict, limits: dict) -> dict:
    """Regole scattate e regole senza dati. La causa la sceglie settle()."""
    out = {"fired": [], "weak": [], "unknown": [], "stage": None, "action": None}
    bad = [f for f in row["eligibility_flags"] if f in setup["flags"]]
    if bad:
        out.update(stage="idoneita", action="audit_account_status_and_originality", evidence=f"segnalato: {', '.join(bad)}")
        return out
    for rule in setup["rules"]:
        result = rules.evaluate(rule["condition"], row, median, limits)
        if result is None:
            out["unknown"].append(rule["id"])
        elif result:
            out["fired"].append(rule)
    return out


def settle(posts: list, setup: dict, medians: dict) -> None:
    """Causa probabile: il primo passaggio che cede, tolti i segnali che possono essere caso."""
    for p in posts:
        if p["stage"] or not p["fired"]:
            continue
        row, strong = p["row"], []
        for rule in p["fired"]:
            same = [q["row"] for q in posts if q["row"]["content_id"][:6] == row["content_id"][:6] and rule in q["fired"]]
            (strong if solid(rule, [row], medians) or (len(same) > 1 and solid(rule, same, medians)) else p["weak"]).append(rule)
        stages = {r["stage"] for r in strong}
        if "payoff" in stages and p["beat"] and p["beat"]["role"] == "payoff":
            strong = [r for r in strong if r["stage"] != "ritmo"]  # il corpo tiene: cede il finale
        if strong:
            first = min(strong, key=lambda r: setup["stages"].index(r["stage"]))
            metric = rules.subject(first["condition"])
            p.update(stage=first["stage"], action=first["action"], evidence=f"{LABEL[metric]}: {show(metric, row[metric])} contro {show(metric, medians[row['platform']].get(metric))} di mediana")


def diagnose(dataset: str, base_only: bool = False) -> dict:
    rows, medians, thresholds = compare_median.prepare(dataset)
    setup, scripts, sample = rules.load(base_only), c.load_scripts(), thresholds["sample"]
    posts, waiting = [], []
    for r in rows:
        reason = not_ready(r, medians[r["platform"]], sample) if not r["eligibility_flags"] else None
        if reason:
            waiting.append({"post_id": r["post_id"], "reason": reason})
            continue
        found = judge(r, medians[r["platform"]], setup, thresholds["platforms"][r["platform"]])
        drop = retention_drop.collapse(r["retention_curve"], r["duration_s"]) if r["retention_curve"] else None
        beat = retention_drop.beat_for(r, scripts.get(r["content_id"]), drop["second"] + 0.05) if drop else None
        posts.append({"row": r, **found, "drop": drop, "beat": beat})
    settle(posts, setup, medians)
    if not base_only:
        _mismatch(posts)
    return {"dataset": dataset, "as_of": compare_median.as_of(rows) if rows else None, "posts": posts, "waiting": waiting, "medians": medians, "setup": setup, "cold": _cold(posts) if not base_only else [], "openings": _openings(posts, medians, scripts)}


def _mismatch(posts: list) -> None:
    """Stesso contenuto, bene altrove e in discesa continua qui: il problema è la piattaforma, non una battuta."""
    for p in posts:
        row = p["row"]
        others = [q["row"]["index"] for q in posts if q is not p and q["row"]["content_id"][:6] == row["content_id"][:6] and q["row"]["index"] is not None]
        if p["stage"] in (None, "ritmo", "condivisione", "payoff") and not p["drop"] and row["index"] is not None and row["index"] < MISMATCH_BELOW and len(others) >= 2 and min(others) >= MISMATCH_OTHERS:
            p.update(stage="piattaforma", action="adapt_to_platform", evidence=f"indice {c.num_it(row['index'], 2)} qui, almeno {c.num_it(min(others), 2)} sulle altre due")


def _cold(posts: list) -> list:
    """Nicchie sotto la media con qualunque hook."""
    out = []
    for niche in c.NICHES:
        values = [p["row"]["index"] for p in posts if p["row"]["niche"] == niche and p["row"]["index"] is not None and p["stage"] != "idoneita"]
        if len(values) >= COLD_POSTS and c.median(values) < COLD_BELOW:
            out.append({"niche": niche, "index": c.median(values), "posts": len(values)})
    return out


def _openings(posts: list, medians: dict, scripts: dict) -> list:
    """Per tipo di apertura, dalla migliore: quanto scorrono via rispetto alla mediana della piattaforma (sotto 1 è meglio)."""
    groups = {}
    for p in posts:
        row, usual = p["row"], medians[p["row"]["platform"]]["skip_rate_3s"]
        pattern = scripts.get(row["content_id"], {}).get("hooks", {}).get(row["hook"], {}).get("pattern")
        if pattern and usual and row["skip_rate_3s"] is not None and p["stage"] != "idoneita":
            groups.setdefault(pattern, []).append(row["skip_rate_3s"] / usual)
    return sorted(({"pattern": k, "ratio": c.median(v), "posts": len(v)} for k, v in groups.items()), key=lambda x: x["ratio"])


def leader(openings: list) -> str:
    """L'apertura in testa, "" se il distacco o i post non bastano per dirlo."""
    enough = [x for x in openings if x["posts"] >= OPENING_POSTS]
    return enough[0]["pattern"] if len(enough) > 1 and enough[1]["ratio"] - enough[0]["ratio"] >= SAME else ""


def hypothesis(post: dict, result: dict) -> str:
    """Ipotesi che i numeri possono smentire: cosa cambia, di quanto, su quanti post, entro quando."""
    play, row = result["setup"]["playbook"][post["action"]], post["row"]
    metric = play["metric"]
    now_value = row["index"] if metric == "index" else row[metric]
    median = 1.0 if metric == "index" else result["medians"][row["platform"]].get(metric)
    if now_value is None or median is None:
        return play["do"]
    # il traguardo è rientrare vicino alla mediana, o migliorare di `ratio` se ci siamo già
    if play["direction"] == "giù":
        goal = f"scende da {show(metric, now_value)} a {show(metric, min(now_value * play['ratio'], median * 1.10))} o meno"
    else:
        best = max(now_value * play["ratio"], median * 0.90)
        goal = f"sale da {show(metric, now_value)} ad almeno {show(metric, min(best, 0.95) if metric in ('completion_rate', 'retention') else best)}"
    until = result["as_of"] + timedelta(days=10)
    return f"{play['do']} Vera se in 3 post su {c.PLATFORM_NAMES[row['platform']]} «{LABEL[metric]}» {goal} (mediana {show(metric, median)}) entro il {until:%d/%m}, falsa altrimenti."


def report(result: dict) -> str:
    posts, setup = result["posts"], result["setup"]
    ranked = sorted((p for p in posts if p["row"]["index"] is not None), key=lambda p: p["row"]["index"])
    below = [p for p in ranked if p["row"]["index"] < 1 or p["stage"]]
    below += [p for p in posts if p["row"]["index"] is None and p["stage"]]
    out = [f"# Diagnosi al {result['as_of']:%d/%m/%Y}", ""]
    if result["dataset"] == "MOCK_ONLY":
        out += ["> **MOCK_ONLY.** Numeri finti generati da `pipelines/mock_metrics.py` per provare il motore. Non dicono niente sul pubblico vero.", ""]
    causes = {}
    for p in below:
        if p["stage"]:
            causes.setdefault(p["stage"], []).append(p)
    out.append(f"{len(posts)} post giudicati, {sum(p['row']['index'] is not None and p['row']['index'] < 1 for p in posts)} sotto la mediana dell'account, {sum(len(v) for v in causes.values())} con una causa probabile. Indice = 0,6 × retention + 0,4 × condivisioni, rispetto alla mediana a 14 giorni.")
    out += ["", "## Dove abbiamo sbagliato", ""]
    rows = []
    for p in below:
        drop = "discesa regolare" if p["row"]["retention_curve"] else "curva non importata"
        if p["drop"]:
            drop = f"{c.num_it(p['drop']['second'], 1)}-{c.num_it(p['drop']['until'], 1)} s, −{c.num_it(p['drop']['lost'] * 100)} punti" + (f", su «{p['beat']['voice'][:48]}»" if p["beat"] else "")
        rows.append((p["row"]["post_id"], show("index", p["row"]["index"]), setup["labels"].get(p["stage"], "nessuna regola scattata"), p.get("evidence", ""), drop))
    out += [c.md_table(("Post", "Indice", "Causa probabile", "Prova", "Crollo"), rows) if rows else "Nessun post sotto la mediana.", ""]
    for cold in result["cold"]:
        out += [f"**Nicchia fredda: {c.NICHES[cold['niche']]}.** Indice mediano {c.num_it(cold['index'], 2)} su {cold['posts']} post, con hook diversi: {setup['playbook']['change_topic_cluster']['do']}", ""]
    out += ["## Prossimi test", ""]
    for i, p in enumerate(proposals(result), 1):
        out.append(f"{i}. **{p['row']['content_id']}**, {setup['labels'][p['stage']]} ({p['same']} post): {hypothesis(p, result)}")
    if not causes:
        out.append("Nessun difetto ricorrente: continuare con i test già in registro.")
    out += ["", "## Che cosa ha funzionato", ""]
    for p in ranked[::-1][:3]:
        r = p["row"]
        out.append(f"- {r['post_id']}: indice {show('index', r['index'])}, quota guardata {show('retention', r['retention'])}, condivisioni {show('shares_per_reach', r['shares_per_reach'])}")
    if result["openings"]:
        best = leader(result["openings"])
        out += ["", "## Aperture a confronto", "", c.md_table(("Apertura", "Scorrono via rispetto alla mediana", "Post"), [(x["pattern"], f"{c.num_it(x['ratio'], 2)} volte", x["posts"]) for x in result["openings"]])]
        out += ["", f"In testa: {best}." if best else "Differenze troppo piccole o campione troppo corto per scegliere: si continua a ruotare."]
    weak = [f"{p['row']['post_id']} ({', '.join(r['id'] for r in p['weak'])})" for p in posts if p["weak"]]
    if weak:
        out += ["", f"Regole scattate su numeri troppo piccoli per farci un test (la differenza capita per caso più di una volta su dieci): {'; '.join(weak)}."]
    unknown = sorted({u for p in posts for u in p["unknown"]})
    if unknown:
        out += ["", f"Regole non valutabili su qualche post per dati mancanti: {', '.join(unknown)}."]
    if result["waiting"]:
        out += ["", "## Troppo presto per giudicare", ""] + [f"- {w['post_id']}: {w['reason']}" for w in result["waiting"]]
    return "\n".join(out) + "\n"


def proposals(result: dict, limit: int = 5) -> list:
    """Un test per difetto e contenuto, dal più pesante: post colpiti × indice perso."""
    groups = {}
    for p in result["posts"]:
        if p["stage"]:
            groups.setdefault((p["stage"], p["row"]["content_id"][:6]), []).append(p)
    out = []
    for found in groups.values():
        worst = min(found, key=lambda p: p["row"]["index"] if p["row"]["index"] is not None else 1)
        lost = sum(max(1 - (p["row"]["index"] or 1), 0.05) for p in found)
        out.append((lost, {**worst, "same": len(found)}))
    return [p for _, p in sorted(out, key=lambda x: -x[0])[:limit]]


def register(result: dict) -> int:
    """Scrive le proposte nel registro dei test. Solo dati veri."""
    registry, added = c.read_json(c.P.registry), 0
    known = {(p["content_id"], p["action"]) for p in registry["proposed"]}
    for p in proposals(result):
        key = (p["row"]["content_id"], p["action"])
        if key not in known:
            registry["proposed"].append({"at": result["as_of"].date().isoformat(), "content_id": key[0], "format": key[0][:2], "platform": p["row"]["platform"], "cause": p["stage"], "action": key[1], "hypothesis": hypothesis(p, result), "status": "PROPOSED"})
            added += 1
    if added:
        c.write_json(c.P.registry, registry)
    return added


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Diagnosi dei video sotto la mediana.")
    ap.add_argument("--mock", action="store_true", help="usa i dati finti MOCK_ONLY")
    ap.add_argument("--solo-base", action="store_true", help="solo le regole di diagnostic_rules.json")
    ap.add_argument("--zitto", action="store_true", help="scrive il file senza stampare il report")
    args = ap.parse_args(argv)
    dataset = "MOCK_ONLY" if args.mock else "REAL"
    result = diagnose(dataset, args.solo_base)
    if not result["posts"] and not result["waiting"]:
        print("Nessun dato vero importato. Prova con --mock, poi: python3 growth/analytics/import_metrics.py export.csv")
        return 1
    text = report(result)
    if args.mock:
        path = c.P.mock_reports / "diagnosi_MOCK_ONLY.md"
    else:
        path = c.P.reports / f"diagnosi_{result['as_of']:%Y-%m-%d}.md"
    if not args.solo_base:
        c.write_text(path, text)
    if not args.zitto:
        print(text)
    if not args.mock and not args.solo_base:
        print(f"{register(result)} test nuovi nel registro")
    print(f"Report: {c.rel(path)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
