"""Ogni post rispetto alla mediana dell'account negli ultimi 14 giorni, piattaforma per piattaforma.

    python3 growth/analytics/compare_median.py [--mock]
"""
from __future__ import annotations

import argparse
import sys
from datetime import timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from growth.analytics import import_metrics, retention_drop
from pipelines import common as c
from pipelines.rules import METRICS


HOME = {"QR": "soldi_lavoro", "SM": "statistica_sociale", "CR": "dilemmi_soldi"}  # per i post di cui non resta né lo script né l'argomento


def as_of(rows: list):
    """Istante di riferimento: l'ultima rilevazione, così un export vecchio resta leggibile."""
    return max(c.parse_dt(r["captured_at"]) for r in rows)


def usable(row: dict, limits: dict) -> bool:
    """Post che possono fare media: abbastanza visti e senza bandiere di idoneità."""
    return row["audience"] >= limits["min_reach_post"] and not row["eligibility_flags"]


def medians(rows: list, thresholds: dict, moment=None) -> dict:
    """{piattaforma: {metrica: mediana, "posts": n}} sui post degli ultimi 14 giorni."""
    sample = thresholds["sample"]
    moment = moment or as_of(rows)
    start, out = moment - timedelta(days=sample["median_window_days"]), {}
    for platform in c.PLATFORMS:
        recent = [r for r in rows if r["platform"] == platform and start <= c.parse_dt(r["published_at"]) <= moment and usable(r, sample)]
        enough = len(recent) >= sample["min_posts_for_median"]
        out[platform] = {m: c.median(r.get(m) for r in recent) if enough else None for m in METRICS}
        out[platform]["posts"] = len(recent)
    return out


def index(row: dict, median: dict, thresholds: dict) -> float | None:
    """weighted_retention_and_shares_per_reach: 1 = nella media dell'account."""
    rule = thresholds["target_metric"]["weighted_retention_and_shares_per_reach"]
    if not (row["retention"] and median.get("retention") and median.get("shares_per_reach")) or row["shares"] is None:
        return None
    k, cap = rule["prior_events"], rule["ratio_cap"]
    shares = (row["shares"] + k) / (median["shares_per_reach"] * row["audience"] + k)
    keep = row["retention"] / median["retention"]
    return rule["weights"]["retention"] * min(keep, cap) + rule["weights"]["shares_per_reach"] * min(shares, cap)


def prepare(dataset: str) -> tuple:
    """(righe complete di indice e perdita sul payoff, mediane, soglie)."""
    rows, thresholds = import_metrics.load(dataset), c.load_thresholds()
    if not rows:
        return [], {}, thresholds
    scripts, backlog = c.load_scripts(), c.load_backlog()
    for r in rows:
        r["payoff_loss_per_s"] = retention_drop.payoff_loss(r, scripts.get(r["content_id"]))
        info = scripts.get(r["content_id"]) or backlog.get(r["content_id"]) or {}
        r["niche"], r["guest"] = info.get("niche", HOME[r["content_id"][:2]]), bool(info.get("born_from") or info.get("from_comment"))
    med = medians(rows, thresholds)
    for r in rows:
        r["index"] = index(r, med[r["platform"]], thresholds)
    return rows, med, thresholds


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Confronto con la mediana a 14 giorni.")
    ap.add_argument("--mock", action="store_true", help="usa i dati finti MOCK_ONLY")
    args = ap.parse_args(argv)
    dataset = "MOCK_ONLY" if args.mock else "REAL"
    rows, med, _ = prepare(dataset)
    if not rows:
        print("Nessun dato vero importato: python3 growth/analytics/import_metrics.py export.csv")
        return 1
    print(f"Dati {dataset}, rilevati fino al {as_of(rows):%Y-%m-%d %H:%M}\n")
    for platform in c.PLATFORMS:
        m = med[platform]
        print(f"{c.PLATFORM_NAMES[platform]}: {m['posts']} post nella finestra. Mediane: skip {c.pct_it(m['skip_rate_3s'], 1)}, retention {c.pct_it(m['retention'], 1)}, completamento {c.pct_it(m['completion_rate'], 1)}, condivisioni {c.pct_it(m['shares_per_reach'], 2)}")
    table = [(r["post_id"], *(("n.d.",) if r["index"] is None else (f"{r['index']:.2f}",)), c.pct_it(r["skip_rate_3s"], 1), c.pct_it(r["retention"], 1), c.pct_it(r["shares_per_reach"], 2)) for r in sorted(rows, key=lambda r: (r["index"] is None, r["index"] or 0))]
    print("\n" + c.md_table(("Post", "Indice", "Skip 3s", "Retention", "Condivisioni"), table))
    return 0


if __name__ == "__main__":
    sys.exit(main())
