"""Dati finti MOCK_ONLY per provare la diagnosi: i difetti sono piantati apposta e annotati a parte.

    python3 -m pipelines.mock_metrics      riscrive growth/analytics/mock/

Non descrivono il mercato: servono a controllare che il motore ritrovi il difetto che c'è.
"""
from __future__ import annotations

import csv
import io
import math
import random
import sys
from datetime import timedelta
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from growth.analytics.import_metrics import COLUMNS
from pipelines import common as c

# valori tipici di un account piccolo, per piattaforma: skip, perdita al secondo, quote sulla reach
TYPICAL = {
    "tiktok": {"skip": 0.42, "decay": 0.024, "likes": 0.045, "comments": 0.0022, "shares": 0.0060, "saves": 0.0050, "reach": 2600, "new": 0.88},
    "instagram": {"skip": 0.55, "decay": 0.027, "likes": 0.038, "comments": 0.0018, "shares": 0.0065, "saves": 0.0060, "reach": 1700, "new": 0.74},
    "youtube": {"skip": 0.34, "decay": 0.018, "likes": 0.024, "comments": 0.0009, "shares": 0.0026, "saves": 0.0, "reach": 3200, "new": 0.93},
}
# difetto piantato: (contenuto, piattaforma) -> causa. * = tutte le piattaforme
PLANTED = {
    ("QR-002", "*"): "hook",
    ("SM-002", "*"): "ritmo",
    ("SM-005", "tiktok"): "ritmo",
    ("CR-002", "instagram"): "payoff",
    ("QR-004", "youtube"): "payoff",
    ("SM-003", "*"): "conflitto",
    ("QR-005", "tiktok"): "condivisione",
    ("QR-005", "instagram"): "condivisione",
    ("CR-004", "instagram"): "distribuzione",
    ("SM-004", "youtube"): "distribuzione",
    ("CR-003", "youtube"): "piattaforma",
    ("QR-003", "instagram"): "idoneita",
}
STRONG = {"QR-001": 1.35, "CR-001": 1.2, "SM-001": 1.15}  # contenuti sopra la media


def cause_of(content: str, platform: str) -> str | None:
    return PLANTED.get((content, platform)) or PLANTED.get((content, "*"))


def crash_beat(script: dict) -> int:
    """Battuta su cui si pianta il crollo: la terza del corpo."""
    return min(3, len(script["body"]) - 1)


def make_post(day: str, platform: str, content: str, hook: str, script: dict, when, rng) -> tuple:
    base, cause = dict(TYPICAL[platform]), cause_of(content, platform)
    boost = STRONG.get(content, 1.0)
    skip = base["skip"] * rng.uniform(0.94, 1.06) / math.sqrt(boost)
    decay = base["decay"] * rng.uniform(0.92, 1.08) / boost
    likes, comments, shares = (base[k] * rng.uniform(0.9, 1.1) for k in ("likes", "comments", "shares"))
    shares *= boost**2
    reach = base["reach"] * rng.uniform(0.75, 1.3) * boost
    if cause == "hook":
        skip = min(base["skip"] * 1.5, 0.92)
    elif cause == "conflitto":
        comments *= 0.25
    elif cause == "condivisione":
        shares *= 0.3
        likes *= 1.15
    elif cause == "distribuzione":
        reach *= 0.16
        skip *= 0.93
    elif cause == "piattaforma":
        decay *= 3.2
        shares *= 0.35

    beats = c.timeline(script, hook)
    total, second = beats[-1]["end"], None
    speed = {i: decay for i in range(len(beats))}
    if cause == "ritmo":
        bad = crash_beat(script)
        speed[bad] = 0.30
        second = max(beats[bad]["start"], 3.0)
    if cause == "payoff":
        bad = next(i for i, b in enumerate(beats) if b["role"] == "payoff")
        speed[bad] = 0.24
        second = beats[bad]["start"]
    points, level, t = [(0.0, 1.0)], 1.0, 0.0
    while t < total - 1e-6:
        step = min(0.5, total - t)
        if t < 3:
            level = 1 - skip * (min(t + step, 3) / 3) ** 0.6
        else:
            level *= math.exp(-speed[next(i for i, b in enumerate(beats) if t < b["end"])] * step)
        t += step
        points.append((round(t, 1), level))
    watched = sum((a[1] + b[1]) / 2 * (b[0] - a[0]) for a, b in zip(points, points[1:]))
    reach = int(reach)
    views = int(reach * rng.uniform(1.08, 1.2))
    count = lambda rate: max(0, int(round(rng.gauss(rate * reach, math.sqrt(rate * reach) * 0.6))))
    row = {
        "dataset": "MOCK_ONLY", "post_id": c.post_id(day, platform, content, hook), "platform": platform, "content_id": content, "hook": hook,
        "published_at": when.isoformat(), "captured_at": (when + timedelta(hours=72)).isoformat(), "duration_s": round(total, 1), "views": views, "reach": reach,
        "likes": count(likes), "comments": count(comments), "shares": count(shares), "saves": count(base["saves"]) if base["saves"] else "", "follows": count(0.0015),
        "avg_watch_s": round(watched, 2), "skip_rate_3s_pct": round(skip * 100, 1), "completion_rate_pct": round(points[-1][1] * 100, 1),
        "non_follower_reach_share_pct": round(base["new"] * 100 * rng.uniform(0.97, 1.03), 1), "retention_curve": ";".join(f"{s:g}:{v * 100:.1f}" for s, v in points[::2]),
        "eligibility_flags": "has_watermark" if cause == "idoneita" else "", "link_clicks": "", "revenue_eur": "", "notes": "dato finto",
    }  # fmt: skip
    return row, {"cause": cause, "second": round(second, 1) if second else None}


def generate(calendar: dict, scripts: dict, until: str, seed: int = 7) -> tuple:
    rng, rows, truth = random.Random(seed), [], {}
    for day, slot, platform, post in c.iter_posts(calendar):
        content = post.get("content_id", slot["content_id"])
        if day["date"] <= until and content in scripts:
            when = c.parse_dt(f"{day['date']}T{post['time']}:00")
            row, planted = make_post(day["date"], platform, content, post["hook"], scripts[content], when, rng)
            rows.append(row)
            truth[row["post_id"]] = planted
    return rows, truth


def to_csv(rows: list) -> str:
    out = io.StringIO()
    writer = csv.DictWriter(out, COLUMNS, lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    return out.getvalue()


def write() -> int:
    """Riscrive i dati finti della prima settimana del piano. Ritorna quante righe sono."""
    days = c.calendar_days()[:7]
    rows, truth = generate({"days": days}, c.load_scripts(), days[-1]["date"])
    c.write_text(c.P.metrics_mock, to_csv(rows))
    c.write_json(c.P.metrics_mock.parent / "planted_MOCK_ONLY.json", {"note": "Difetti piantati nei dati finti: la diagnosi non legge questo file, lo usano solo i test.", "posts": truth})
    c.write_text(c.P.analytics / "templates" / "metrics_template.csv", ",".join(COLUMNS) + "\n")
    return len(rows)


def main() -> int:
    print(f"{write()} righe MOCK_ONLY in {c.rel(c.P.metrics_mock)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
