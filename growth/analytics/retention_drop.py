"""Il secondo esatto in cui la retention crolla, e quale battuta del copione era in onda.

    python3 growth/analytics/retention_drop.py [POST_ID] [--mock]

I primi 3 secondi si giudicano a parte (è l'hook): da lì in poi si cerca il tratto in cui si
perde pubblico molto più in fretta del solito, non quello in cui la curva è semplicemente bassa.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from growth.analytics import import_metrics
from pipelines import common as c

HOOK_ZONE = 3.0
MIN_LOST = 0.03  # sotto 3 punti persi non è un crollo
MIN_SPEED = 2.0  # almeno il doppio della perdita normale


def value_at(points: list, second: float) -> float:
    """Interpolazione lineare sulla curva."""
    if second <= points[0][0]:
        return points[0][1]
    for (a, va), (b, vb) in zip(points, points[1:]):
        if second <= b:
            return va + (vb - va) * (second - a) / (b - a) if b > a else vb
    return points[-1][1]


def collapse(points: list, duration: float) -> dict | None:
    """{second, until, lost, speed, precision_s} del crollo peggiore, None se la discesa è regolare."""
    points = [(s, v) for s, v in points if s <= duration + 0.01]
    gaps = [b[0] - a[0] for a, b in zip(points, points[1:]) if b[0] > a[0]]
    if len(points) < 6 or not gaps:
        return None
    step = max(1.0, c.median(gaps))
    windows, t = [], HOOK_ZONE
    while t + step <= duration - 0.5:
        start, end = value_at(points, t), value_at(points, t + step)
        windows.append((t, start - end, (start - end) / max(start, 0.01) / step))
        t += step / 2
    if len(windows) < 4:
        return None
    usual = max(c.median(w[2] for w in windows), 0.002)
    second, lost, speed = max(windows, key=lambda w: w[1] - usual * step * value_at(points, w[0]))
    if lost < MIN_LOST or speed / usual < MIN_SPEED:
        return None
    return {"second": round(second, 1), "until": round(second + step, 1), "lost": round(lost, 3), "speed": round(speed / usual, 1), "precision_s": round(step, 1)}


def beat_for(row: dict, script: dict | None, second: float) -> dict | None:
    """Battuta in onda a quel secondo. Con il video prodotto dalla pipeline i tempi sono quelli veri."""
    from pipelines.video_factory import qa

    meta = qa.load_metadata(c.P.media / f"{row['content_id']}_{row['hook']}")
    if meta and abs(meta["file"]["duration_s"] - row["duration_s"]) < 0.6:
        return next((b for b in meta["beats"] if second < b["end"]), meta["beats"][-1])
    return c.beat_at(script, row["hook"], second, row["duration_s"]) if script else None


def payoff_loss(row: dict, script: dict | None) -> float | None:
    """Pubblico perso al secondo durante il payoff, in quota di chi c'era."""
    if not row["retention_curve"] or not script:
        return None
    beats = c.timeline(script, row["hook"])
    scale = row["duration_s"] / beats[-1]["end"]
    payoff = next(b for b in beats if b["role"] == "payoff")
    a, b = payoff["start"] * scale, payoff["end"] * scale
    start, end = value_at(row["retention_curve"], a), value_at(row["retention_curve"], b)
    return max(start - end, 0) / max(start, 0.01) / (b - a)


def describe(row: dict, script: dict | None) -> str:
    if not row["retention_curve"]:
        return "curva di retention non importata"
    points = row["retention_curve"]
    hook = f"dopo 3 secondi resta il {c.pct_it(value_at(points, HOOK_ZONE))}"
    found = collapse(points, row["duration_s"])
    if not found:
        return f"{hook}, poi discesa regolare"
    beat = beat_for(row, script, found["second"] + 0.05)
    said = f" su «{beat['voice']}» ({beat['role']})" if beat else ""
    span = f"fra {c.num_it(found['second'], 1)} e {c.num_it(found['until'], 1)} s"
    return f"{hook}, crollo {span}: −{c.num_it(found['lost'] * 100)} punti, {c.num_it(found['speed'], 1)} volte la perdita normale{said}"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Trova il secondo in cui crolla la retention.")
    ap.add_argument("post_id", nargs="?")
    ap.add_argument("--mock", action="store_true", help="usa i dati finti MOCK_ONLY")
    args = ap.parse_args(argv)
    rows = [r for r in import_metrics.load("MOCK_ONLY" if args.mock else "REAL") if args.post_id in (None, r["post_id"])]
    if not rows:
        print("Nessun post trovato")
        return 1
    scripts = c.load_scripts()
    for r in rows:
        print(f"{r['post_id']}: {describe(r, scripts.get(r['content_id']))}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
