"""Storico dei follower: YouTube e Instagram dalle API, TikTok a mano (il permesso per leggerli va approvato a parte).

    python3 growth/analytics/followers.py                  registra oggi YouTube e Instagram
    python3 growth/analytics/followers.py tiktok 1240      registra un numero letto nell'app

Il file growth/analytics/data/followers.csv resta fuori da git.
"""
from __future__ import annotations

import csv
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from pipelines import common as c
from pipelines.autoposter import credentials
from pipelines.autoposter.connectors import CONNECTORS
from pipelines.autoposter.connectors.base import ApiError, mask

COLUMNS = ("date", "platform", "followers")


def path() -> Path:
    return c.P.metrics_real.parent / "followers.csv"


def history() -> list:
    """[{date, platform, followers}] in ordine di data."""
    if not path().exists():
        return []
    with open(path(), encoding="utf-8", newline="") as fh:
        rows = [{**row, "followers": int(row["followers"])} for row in csv.DictReader(fh)]
    return sorted(rows, key=lambda r: (r["date"], r["platform"]))


def latest() -> dict:
    """Ultimo numero noto per piattaforma."""
    return {row["platform"]: row["followers"] for row in history()}


def record(platform: str, followers: int, day: str | None = None) -> None:
    """Un solo numero per piattaforma al giorno: l'ultimo vince."""
    day = day or c.now().date().isoformat()
    rows = [r for r in history() if (r["date"], r["platform"]) != (day, platform)] + [{"date": day, "platform": platform, "followers": int(followers)}]
    path().parent.mkdir(parents=True, exist_ok=True)
    with open(path(), "w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, COLUMNS)
        writer.writeheader()
        writer.writerows(sorted(rows, key=lambda r: (r["date"], r["platform"])))


def fetch(say=print) -> dict:
    """Legge i follower dalle piattaforme con le chiavi e li registra."""
    found = {}
    for platform in credentials.active_platforms():
        connector = CONNECTORS[platform]()
        if connector.missing():
            continue
        try:
            number = connector.followers()
        except (ApiError, KeyError) as exc:
            say(f"  {c.PLATFORM_NAMES[platform]}: follower non letti, {mask(exc)}")
            continue
        if number is not None:
            record(platform, number)
            found[platform] = number
    return found


def main(argv=None) -> int:
    args = sys.argv[1:] if argv is None else argv
    c.load_env()
    if len(args) == 2 and args[0] in c.PLATFORMS and args[1].isdigit():
        record(args[0], int(args[1]))
    elif args:
        print("uso: python3 growth/analytics/followers.py [tiktok|instagram|youtube NUMERO]")
        return 2
    else:
        fetch()
    now = latest()
    print(", ".join(f"{c.PLATFORM_NAMES[p]} {c.num_it(n)}" for p, n in now.items()) + f": totale {c.num_it(sum(now.values()))}" if now else "Nessun numero ancora: servono le chiavi oppure «followers.py tiktok NUMERO»")
    return 0


if __name__ == "__main__":
    sys.exit(main())
