"""Metriche dei post usciti: YouTube e Instagram dalle API ufficiali, il resto in un CSV da compilare.

    python3 growth/analytics/fetch_metrics.py

Legge i post usciti da 2 a 8 giorni fa. Quello che un'API non dà (TikTok, o una piattaforma senza chiavi)
finisce in growth/analytics/data/da_compilare.csv, già con le righe giuste: si copiano i numeri
dall'app e si rilancia lo stesso comando, che li importa.
"""
from __future__ import annotations

import csv
import sys
from datetime import timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from growth.analytics import import_metrics
from pipelines import common as c
from pipelines.autoposter import post_queue
from pipelines.autoposter.connectors import CONNECTORS
from pipelines.autoposter.connectors.base import ApiError, mask
from pipelines.video_factory import factory, qa

FROM_DAYS, TO_DAYS = 2, 8
WAIT_DAYS = 5  # YouTube Analytics arriva in ritardo: prima di chiedere i numeri a mano si aspetta fin qui
FILL = ("views", "likes", "comments", "shares", "avg_watch_s", "skip_rate_3s_pct", "completion_rate_pct")  # quello che serve a diagnosi e kill switch


def todo_path() -> Path:
    return c.P.metrics_real.parent / "da_compilare.csv"


def length(item: dict, script: dict) -> float:
    meta = qa.load_metadata(factory.folder(item["content_id"], item["hook"]))
    return meta["file"]["duration_s"] if meta else c.duration(script, item["hook"])


def base_row(item: dict, script: dict) -> dict:
    return {"dataset": "REAL", "post_id": item["id"], "platform": item["platform"], "content_id": item["content_id"], "hook": item["hook"], "published_at": item["published_at"], "captured_at": c.now().isoformat(), "duration_s": length(item, script)}


def import_filled(say) -> int:
    """Le righe compilate del CSV entrano fra i dati veri."""
    path = todo_path()
    if not path.exists():
        return 0
    text = path.read_text(encoding="utf-8-sig")
    delimiter = ";" if text.split("\n", 1)[0].count(";") > text.split("\n", 1)[0].count(",") else ","
    rows = [{**row, "captured_at": row.get("captured_at") or c.now().isoformat()} for row in csv.DictReader(text.splitlines(), delimiter=delimiter) if row.get("views")]
    if rows:
        import_metrics.add_real([import_metrics.normalise(row, n) for n, row in enumerate(rows, 2)])
        say(f"  {len(rows)} post importati da {c.rel(path)}")
    return len(rows)


def write_todo(rows: list) -> None:
    path = todo_path()
    if not rows:
        path.unlink(missing_ok=True)
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, import_metrics.COLUMNS, restval="")
        writer.writeheader()
        writer.writerows([{**row, "captured_at": ""} for row in rows])


def fetch(say=print) -> dict:
    """{"fetched": n, "imported": n, "manual": [post da compilare a mano]}"""
    imported = import_filled(say)
    known = {x["post_id"]: x for x in c.read_json(c.P.metrics_real)["posts"]} if c.P.metrics_real.exists() else {}
    scripts, connectors, fetched, manual = c.load_scripts(), {}, [], []
    for item in post_queue.load()["items"].values():
        if item["status"] != "published" or item["kind"] != "feed" or item["content_id"] not in scripts:
            continue
        age = c.now() - c.parse_dt(item["published_at"])
        if not timedelta(days=FROM_DAYS) <= age <= timedelta(days=TO_DAYS):
            continue
        row = base_row(item, scripts[item["content_id"]])
        connector = connectors.setdefault(item["platform"], CONNECTORS[item["platform"]]())
        numbers, by_api = None, connector.has_insights and item["remote_id"] and not connector.missing()
        if by_api:
            try:
                numbers = connector.insights(item, row["duration_s"])
            except (ApiError, KeyError) as exc:
                say(f"  {item['id']}: metriche non lette, {mask(exc)}")
        if numbers:
            fetched.append(import_metrics.normalise({**row, **numbers}))
        elif item["id"] not in known and (not by_api or age > timedelta(days=WAIT_DAYS)):
            manual.append(row)
    if fetched:
        import_metrics.add_real(fetched)
        say(f"  {len(fetched)} post aggiornati dalle API")
    write_todo(manual)
    if manual:
        say(f"  {len(manual)} post da completare a mano in {c.rel(todo_path())}: {', '.join(FILL)} (skip = 100 meno chi resta al terzo secondo)")
    return {"fetched": len(fetched), "imported": imported, "manual": [row["post_id"] for row in manual]}


def main() -> int:
    c.load_env()
    try:
        done = fetch()
    except import_metrics.MetricsError as exc:
        print(f"Import fermato, {c.rel(todo_path())}: {exc}")
        return 1
    if not any(done.values()):
        print("Nessun post uscito da 2 a 8 giorni fa: niente da misurare.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
