"""Quanto dista un milione di follower: simulazione con i numeri pubblici, poi con i nostri appena ci sono.

    python3 -m tools.projection             tabella con probabilità e leve
    python3 -m tools.projection --scrivi    aggiorna anche i blocchi automatici di growth/roadmap_1m.md

Ogni simulazione è un account possibile: una sua qualità, una sua conversione da views a follower, e per ogni post
un numero di views con pochissimi video che fanno quasi tutto. Le ipotesi sono in ASSUMPTIONS, le fonti in
growth/market_intel/benchmarks.json. Non è una previsione: serve a vedere quali leve contano.
"""
from __future__ import annotations

import argparse
import sys
from datetime import timedelta

import numpy as np

from growth.analytics import business, compare_median, followers, import_metrics
from pipelines import common as c

MONTHS, RUNS, SEED = 36, 2000, 20270101
POSTS = 60  # al mese per piattaforma: due al giorno
OWN_POSTS, OWN_FOLLOWS = 30, 50  # da qui in su valgono i nostri numeri

ASSUMPTIONS = {
    "views_mediane_all_inizio": {"tiktok": 700, "instagram": 1000, "youtube": 700},
    "dispersione_fra_video": {"tiktok": 2.6, "instagram": 2.0, "youtube": 1.8},
    "dispersione_fra_account": 1.0,
    "views_massime_per_video": 5_000_000,
    "spinta_dei_follower": (0.15, 0.46),
    "follower_ogni_1000_views": (0.9, 0.45),
    "perche": [
        "Le views iniziali stanno sotto la mediana pubblica (1.000-3.000), che è di account già avviati e in inglese.",
        "La dispersione del dataset pubblico comprende anche le differenze fra account e fra seguiti: qui resta solo quella fra video dello stesso account.",
        "Tetto di 5 milioni di views a video: il pubblico italiano è piccolo.",
        "Più follower portano più views con un esponente fra 0,15 e 0,46: 0,46 è quello che si legge nelle fasce pubbliche, ma chi ha tanti follower li ha anche perché faceva già views.",
    ],
}

LEVERS = [
    ("Video che rendono il doppio della mediana", {"quality": 2.0}),
    ("Video che rendono quattro volte la mediana", {"quality": 4.0}),
    ("Tre video al giorno invece di due", {"posts": 1.5}),
    ("Il doppio dei follower a parità di views (serie, invito a seguire, profilo)", {"conversion": 2.0}),
    ("Un secondo canale in un'altra lingua dal mese 13, stessa resa", {"second_channel_from": 12}),
    ("Tre leve insieme: resa doppia, tre video al giorno, il doppio dei follower a parità di views", {"quality": 2.0, "posts": 1.5, "conversion": 2.0}),
]


def observed() -> dict:
    """Quello che dicono i nostri dati: mediana e dispersione delle views, follower ogni 1.000 views."""
    rows = [r for r in import_metrics.load("REAL") if r["views"]]
    out = {"median": {}, "sigma": {}, "conversion": None, "posts": len(rows)}
    for platform in c.PLATFORMS:
        views = [r["views"] for r in rows if r["platform"] == platform]
        if len(views) >= OWN_POSTS:
            out["median"][platform] = c.median(views)
            out["sigma"][platform] = float(np.clip(np.log(views).std(), 0.8, 3.0))
    counted = [r for r in rows if r["follows"] is not None]
    gained, seen = sum(r["follows"] for r in counted), sum(r["views"] for r in counted)
    if gained >= OWN_FOLLOWS:
        out["conversion"] = 1000 * gained / seen
    return out


def simulate(start: dict, own: dict | None = None, changes: tuple = ({},), months: int = MONTHS, runs: int = RUNS) -> list:
    """Follower totali di ogni scenario: una matrice simulazioni x mesi per ogni leva. I video estratti a sorte sono gli stessi per tutti, così le differenze sono delle leve."""
    rng, own = np.random.default_rng(SEED), own or {"median": {}, "sigma": {}, "conversion": None}
    a = ASSUMPTIONS
    luck = np.exp(rng.normal(0, a["dispersione_fra_account"], runs))
    push = rng.uniform(*a["spinta_dei_follower"], runs)
    median, sigma = a["follower_ogni_1000_views"]
    rate = np.exp(rng.normal(np.log(own["conversion"] or median), 0.15 if own["conversion"] else sigma, runs))
    second = {change["second_channel_from"] for change in changes if "second_channel_from" in change}
    totals = [np.zeros((runs, months)) for _ in changes]
    for opens, platform in ((o, p) for o in (0, *sorted(second)) for p in c.PLATFORMS):
        draws = np.random.default_rng([SEED, c.PLATFORMS.index(platform), opens])
        known, wide = own["median"].get(platform), own["sigma"].get(platform, a["dispersione_fra_video"][platform])
        at_first = np.full(runs, float(start.get(platform, 0) if opens == 0 else 0))
        base = known / (1 + at_first / 300) ** push if known else a["views_mediane_all_inizio"][platform] * luck
        have = {i: at_first for i, change in enumerate(changes) if opens in (0, change.get("second_channel_from"))}
        for month in range(months):
            videos = np.exp(draws.normal(0, wide, (runs, POSTS * 3))) if month >= opens else None
            for i in have:
                if videos is not None:
                    level = base * changes[i].get("quality", 1.0) * (1 + have[i] / 300) ** push
                    views = level[:, None] * videos[:, : int(POSTS * changes[i].get("posts", 1.0))]
                    have[i] = have[i] + np.minimum(views, a["views_massime_per_video"]).sum(axis=1) * (rate * changes[i].get("conversion", 1.0) / 1000)
                totals[i][:, month] += have[i]
    return totals


def spread(total: np.ndarray) -> list:
    """Per ogni mese: il caso sfortunato, quello di mezzo, quello fortunato."""
    return [{"month": i + 1, "p10": int(a), "p50": int(b), "p90": int(d)} for i, (a, b, d) in enumerate(np.percentile(total, (10, 50, 90), axis=0).T)]


def reach(total: np.ndarray, goal: float) -> dict:
    """Probabilità di arrivare al traguardo entro 12, 24, 36 mesi e mese in cui ci arriva metà delle simulazioni."""
    share = (total >= goal).mean(axis=0)
    half = int(np.argmax(share >= 0.5)) + 1 if (share >= 0.5).any() else None
    return {"goal": int(goal), "by": {str(m): round(float(share[m - 1]), 3) for m in (12, 24, 36)}, "half_by_month": half}


def progress() -> dict:
    """Misure che aprono i cancelli delle fasi, solo da dati veri. None = non ancora misurabile."""
    now, registry, thresholds = followers.latest(), c.read_json(c.P.registry), c.load_thresholds()
    out = dict.fromkeys(("median_views", "retention_vs_target", "shares_vs_target", "follows_per_1000_views", "revenue_30d", "revenue_per_1000_views"))
    out["followers"] = sum(now.values()) if now else None
    out["formats_in_scale"] = sum(f["status"] == "SCALE" for f in registry["formats"].values())
    rows = import_metrics.load("REAL")
    out["posts"] = len(rows)
    if not rows:
        return out
    moment = compare_median.as_of(rows)
    medians = compare_median.medians(rows, thresholds, moment)
    window = moment - timedelta(days=thresholds["sample"]["median_window_days"])
    recent = [r for r in rows if c.parse_dt(r["published_at"]) >= window]
    views = [c.median(r["views"] for r in recent if r["platform"] == p) for p in c.PLATFORMS]
    out["median_views"] = max((v for v in views if v is not None), default=None)
    for name, metric in (("retention_vs_target", "retention"), ("shares_vs_target", "shares_per_reach")):
        found = [medians[p][metric] / thresholds["platforms"][p][metric]["target"] for p in c.PLATFORMS if medians[p][metric]]
        out[name] = round(max(found), 2) if found else None
    counted = [r for r in rows if r["follows"] is not None and r["views"]]
    if counted:
        out["follows_per_1000_views"] = round(1000 * sum(r["follows"] for r in counted) / sum(r["views"] for r in counted), 2)
    month = [r for r in rows if c.parse_dt(r["published_at"]) >= moment - timedelta(days=30)]
    earned, by_post = business.totals(30), [r["revenue_eur"] for r in month if r["revenue_eur"] is not None]
    if earned or by_post:  # il registro degli incassi vince sulle cifre attribuite ai singoli post
        out["revenue_30d"] = earned["revenue_eur"] if earned else round(sum(by_post), 2)
        out["revenue_per_1000_views"] = round(1000 * out["revenue_30d"] / max(sum(r["views"] for r in month), 1), 2)
    return out


def phases(measured: dict | None = None) -> dict:
    """Fase in corso e stato di ogni cancello."""
    book, measured = c.read_json(c.P.growth / "phases.json"), measured or progress()
    current = None
    for phase in book["phases"]:
        for gate in phase["gates"]:
            value = measured.get(gate["metric"])
            gate["value"], gate["open"] = value, value is not None and value >= gate["min"]
        phase["open"] = all(g["open"] for g in phase["gates"])
        alarm = phase["alarm"]
        alarm["on"] = measured["posts"] >= alarm["after_posts"] and (measured.get(alarm["metric"]) or 0) < alarm["below"]
        if current is None and not phase["open"]:
            current = phase["id"]
    return {"goal": book["goal"], "current": current or book["phases"][-1]["id"], "phases": book["phases"], "measured": measured}


def report(runs: int = RUNS) -> dict:
    """Tutto quello che serve a roadmap e dashboard. months_best: l'ultimo scenario di LEVERS, quello con tutte le leve."""
    start, own = followers.latest(), observed()
    base, *others = simulate(start, own, ({}, *(change for _, change in LEVERS)), runs=runs)
    goal = c.read_json(c.P.growth / "phases.json")["goal"]
    levers = [{"name": name, "p50_24": int(np.median(total[:, 23])), **reach(total, goal)} for (name, _), total in zip(LEVERS, others)]
    median, _ = ASSUMPTIONS["follower_ogni_1000_views"]
    per_view = (own["conversion"] or median) / 1000
    missing = max(goal - sum(start.values()), 0)
    needed = {str(m): int(missing / per_view / (m * POSTS * len(c.PLATFORMS))) for m in (12, 24, 36)}
    return {
        "own_data": bool(own["median"] or own["conversion"]), "start": start, "months": spread(base), "months_best": spread(others[-1]), "base": {"p50_24": int(np.median(base[:, 23])), **reach(base, goal)},
        "milestones": [reach(base, x) for x in (10_000, 100_000, goal)], "levers": levers, "views_needed": int(missing / per_view), "views_per_post_needed": needed,
    }  # fmt: skip


PRIVATE = {"median_views", "follows_per_1000_views", "revenue_30d", "revenue_per_1000_views"}  # la roadmap finisce su GitHub, che è pubblico


def tables(found: dict, state: dict) -> dict:
    """Blocchi markdown per la roadmap."""

    def chance(row):
        return [c.num_it(row["p50_24"]), *(c.pct_it(row["by"][m], 1 if row["by"][m] < 0.1 else 0) for m in ("12", "24", "36"))]

    rows = [["Così com'è: 2 video al giorno, resa media", *chance(found["base"])], *([lever["name"], *chance(lever)] for lever in found["levers"])]
    levers = c.md_table(["Scenario", "Follower a 24 mesi (caso di mezzo)", "1M entro 12 mesi", "entro 24", "entro 36"], rows)
    origin = "nostri dati e numeri pubblici" if found["own_data"] else "solo numeri pubblici: nessun dato nostro ancora"
    need = found["views_per_post_needed"]
    text = f"Base: {origin}. Per arrivare a 1.000.000 servono circa {c.num_it(found['views_needed'] / 1e6)} milioni di views, cioè una media di {c.num_it(need['24'])} views a post se si vuole farcela in 24 mesi, {c.num_it(need['36'])} in 36."

    def shown(gate):
        value = gate["value"]
        if value is None:
            return "da misurare"
        return "nella dashboard" if gate["metric"] in PRIVATE else c.num_it(value, 0 if value >= 100 or value == int(value) else 2)

    gates = c.md_table(["Fase", "Cancello", "Serve", "Oggi", ""], [[f"{p['id']}. {p['name']}", g["label"], c.num_it(g["min"], 0 if g["min"] >= 100 or g["metric"] == "formats_in_scale" else 1), shown(g), "aperto" if g["open"] else "chiuso"] for p in state["phases"] for g in p["gates"]])
    return {"proiezione": f"{text}\n\n{levers}", "cancelli": gates}


def write(found: dict, state: dict) -> None:
    path = c.P.growth / "roadmap_1m.md"
    text = path.read_text(encoding="utf-8")
    for name, body in tables(found, state).items():
        text = c.replace_block(text, name, body)
    c.write_text(path, text)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="python3 -m tools.projection", description="Proiezione verso 1.000.000 di follower.")
    ap.add_argument("--scrivi", action="store_true", help="aggiorna growth/roadmap_1m.md")
    args = ap.parse_args(argv)
    found, state = report(), phases()
    print("\n\n".join(tables(found, state).values()))
    for row in found["milestones"][:2]:
        when = f"entro il mese {row['half_by_month']}" if row["half_by_month"] else "in meno della metà dei casi entro 36 mesi"
        print(f"{c.num_it(row['goal'])} follower: {when}")
    if args.scrivi:
        write(found, state)
    return 0


if __name__ == "__main__":
    sys.exit(main())
