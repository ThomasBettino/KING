"""MonetizationAgent: apre un'offerta solo quando i numeri la reggono, e conta quanto rende una view."""
from __future__ import annotations

from datetime import timedelta

from agents.base import Agent, Context, Kpi, Result
from growth.analytics import business, followers, import_metrics
from pipelines import common as c
from tools import projection

LABELS = {
    "views_30d": "views in 30 giorni", "leads_total": "contatti raccolti", "followers": "follower", "median_views": "views mediane", "formats_in_scale": "format in SCALE",
    "youtube_followers": "iscritti YouTube", "youtube_views_90d": "views YouTube in 90 giorni", **{f"wins_{f}": f"test vinti da «{name}»" for f, name in c.FORMATS.items()},
}  # fmt: skip


def measures() -> dict:
    """Le misure che aprono le offerte. None = nessun dato vero."""
    out, rows = projection.progress(), import_metrics.load("REAL")
    now, money = c.now(), business.totals()

    def views(days: int, platform: str = "") -> float | None:
        seen = [r["views"] for r in rows if platform in ("", r["platform"]) and now - c.parse_dt(r["published_at"]) <= timedelta(days=days)]
        return sum(seen) if seen else None

    out.update(views_30d=views(30), youtube_views_90d=views(90, "youtube"), youtube_followers=followers.latest().get("youtube"), leads_total=money and money["leads"])
    out.update({f"wins_{ident}": entry["wins"] for ident, entry in c.read_json(c.P.registry)["formats"].items()})
    return out


def gates(offer: dict, found: dict) -> list:
    """[{label, min, value, open}] per ogni condizione dell'offerta."""
    return [{"label": LABELS[g["metric"]], "min": g["min"], "value": found.get(g["metric"]), "open": (found.get(g["metric"]) or 0) >= g["min"]} for g in offer["unlock"]]


def offers(found: dict) -> list:
    """Tutte le offerte con lo stato dei loro cancelli."""
    out = []
    for offer in c.read_json(c.P.growth / "monetization" / "offers.json")["offers"]:
        state = gates(offer, found)
        out.append({**{k: offer[k] for k in ("id", "name", "type", "what", "earns", "steps")}, "gates": state, "open": all(g["open"] for g in state)})
    return out


def run(ctx: Context) -> Result:
    found, month, goal = measures(), business.totals(30), c.load_thresholds()["business"]
    book = offers(found)
    opened, closed = [o for o in book if o["open"]], [o for o in book if not o["open"]]
    done = [f"offerte aperte, {len(opened)} su {len(book)}: {', '.join(o['name'] for o in opened)}"]
    if closed:
        missing = [f"{c.num_it(g['min'])} {g['label']} (oggi {'da misurare' if g['value'] is None else c.num_it(g['value'])})" for g in closed[0]["gates"] if not g["open"]]
        done.append(f"la prossima è {closed[0]['name']}, servono {' e '.join(missing)}")
    winners = [name for ident, name in c.FORMATS.items() if found.get(f"wins_{ident}")]
    if winners:
        done.append(f"hanno trazione: {', '.join(winners)}")
    human = [f"{o['name']}: {o['steps'][0]}" for o in opened if ctx.real or not o["gates"]][:2]
    seen = found["views_30d"]
    kpis = [
        Kpi("ricavi ogni 1.000 views", found["revenue_per_1000_views"], round(1000 * goal["revenue_eur"] / goal["views_total"], 2), "€"),
        Kpi("clic ogni 1.000 views", round(1000 * month["clicks"] / seen, 2) if month and seen else None, round(1000 * goal["link_clicks"] / goal["views_total"], 2)),
        Kpi("contatti in 30 giorni", month and month["leads"], goal["leads"]),
        Kpi("incassi in 30 giorni", month and month["revenue_eur"], goal["revenue_eur"], "€"),
    ]
    return Result(kpis, done, human)


AGENT = Agent(
    "monetization", "MonetizationAgent", "Trasforma l'attenzione in contatti e incassi, un'offerta alla volta.",
    ("monetization/offers.json", "analytics/data/business.csv"), ("offerte da aprire",), run,
)  # fmt: skip
