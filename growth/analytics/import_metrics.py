"""Importa le metriche (CSV o JSON) nel formato unico del progetto.

    python3 growth/analytics/import_metrics.py export.csv      aggiunge i dati veri
    python3 growth/analytics/import_metrics.py --controlla f   controlla soltanto

I dati veri finiscono in growth/analytics/data/, fuori da git: il repository è pubblico.
Le righe MOCK_ONLY non entrano mai fra i dati veri.
"""
from __future__ import annotations

import argparse
import csv
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from pipelines import common as c

COUNTS = ("views", "reach", "likes", "comments", "shares", "saves", "follows", "link_clicks")
RATES = ("skip_rate_3s", "completion_rate", "non_follower_reach_share")
REQUIRED = ("dataset", "post_id", "platform", "content_id", "hook", "published_at", "captured_at", "duration_s", "views")
COLUMNS = [
    "dataset", "post_id", "platform", "content_id", "hook", "published_at", "captured_at", "duration_s", "views", "reach", "likes", "comments", "shares",
    "saves", "follows", "avg_watch_s", "skip_rate_3s_pct", "completion_rate_pct", "non_follower_reach_share_pct", "retention_curve", "eligibility_flags",
    "link_clicks", "revenue_eur", "notes",
]  # fmt: skip


class MetricsError(ValueError):
    """Riga non importabile: il messaggio dice quale e perché."""


def number(text):
    """Accetta 1.234 / 1234 / 12,5 / 12.5 / 45%. Vuoto diventa None."""
    if text is None or isinstance(text, (int, float)):
        return text
    raw = str(text).strip().replace("%", "").replace(" ", "").replace("\u00a0", "")
    if raw in ("", "-", "n.d.", "nd", "null"):
        return None
    if "," in raw and "." in raw:
        thousands = "." if raw.rfind(",") > raw.rfind(".") else ","
        raw = raw.replace(thousands, "").replace(",", ".")
    elif "," in raw:
        raw = raw.replace(",", ".")
    elif re.fullmatch(r"\d{1,3}(\.\d{3})+", raw):
        raw = raw.replace(".", "")
    return float(raw)


def curve(text) -> list:
    """«0:100;1:82;3:64» (secondo:percentuale) -> [(0, 1.0), (1, 0.82), (3, 0.64)]."""
    if not text:
        return []
    if isinstance(text, list):
        return [(float(s), float(v)) for s, v in text]
    points = []
    for part in str(text).split(";"):
        if part.strip():
            second, value = part.split(":")
            points.append((number(second), number(value) / 100))
    return sorted(points)


def normalise(raw: dict, line: int = 0) -> dict:
    """Una riga grezza -> formato interno con tassi 0-1 e rapporti sulla reach."""
    where = f"riga {line}: " if line else ""
    missing = [k for k in REQUIRED if raw.get(k) in (None, "")]
    if missing:
        raise MetricsError(f"{where}mancano {', '.join(missing)}")
    row = {k: str(raw[k]).strip() for k in ("dataset", "post_id", "platform", "content_id", "hook", "published_at", "captured_at")}
    if row["dataset"] not in ("REAL", "MOCK_ONLY"):
        raise MetricsError(f"{where}dataset deve essere REAL o MOCK_ONLY, non {row['dataset']!r}")
    if row["platform"] not in c.PLATFORMS:
        raise MetricsError(f"{where}piattaforma {row['platform']!r} sconosciuta ({', '.join(c.PLATFORMS)})")
    if row["hook"] not in c.HOOKS:
        raise MetricsError(f"{where}hook {row['hook']!r}: ammessi A, B, C")
    try:
        for key in ("published_at", "captured_at"):
            row[key] = c.parse_dt(row[key]).isoformat()
        for key in (*COUNTS, "duration_s", "avg_watch_s", "revenue_eur"):
            row[key] = number(raw.get(key))
        for key in RATES:
            value = number(raw.get(f"{key}_pct"))
            row[key] = raw.get(key) if value is None else value / 100
        row["retention_curve"] = curve(raw.get("retention_curve"))
    except (ValueError, TypeError) as exc:
        raise MetricsError(f"{where}valore non leggibile: {exc}") from exc
    flags = raw.get("eligibility_flags") or []
    row["eligibility_flags"] = flags if isinstance(flags, list) else [f.strip() for f in re.split(r"[|;,]", flags) if f.strip()]
    row["notes"] = raw.get("notes") or ""
    if not row["duration_s"] or row["duration_s"] <= 0:
        raise MetricsError(f"{where}durata non valida")
    if c.parse_dt(row["captured_at"]) < c.parse_dt(row["published_at"]):
        raise MetricsError(f"{where}captured_at precede published_at")
    for key in COUNTS:
        if row[key] is not None and row[key] < 0:
            raise MetricsError(f"{where}{key} negativo")
    for key in RATES:
        if row[key] is not None and not 0 <= row[key] <= 1:
            raise MetricsError(f"{where}{key} fuori da 0-100%")
    return row


def derive(rows: list) -> list:
    """Aggiunge retention e rapporti. Se a una piattaforma manca la reach in qualche riga,
    tutta la piattaforma usa le views: mescolare i denominatori falserebbe la mediana."""
    by_views = {p for p in c.PLATFORMS if any(r["platform"] == p and not r["reach"] for r in rows)}
    for r in rows:
        base = r["views"] if r["platform"] in by_views else r["reach"]
        r["denominator"] = "views" if r["platform"] in by_views else "reach"
        r["audience"] = base or 0
        r["retention"] = r["avg_watch_s"] / r["duration_s"] if r["avg_watch_s"] is not None else None
        for key in ("likes", "comments", "shares", "saves"):
            r[f"{key}_per_reach"] = r[key] / base if base and r[key] is not None else None
    return rows


def read(path) -> list:
    path = Path(path)
    if path.suffix.lower() == ".json":
        raw = json.loads(path.read_text(encoding="utf-8"))
        raw = raw["posts"] if isinstance(raw, dict) else raw
    else:
        text = path.read_text(encoding="utf-8-sig")
        delimiter = ";" if text.split("\n", 1)[0].count(";") > text.split("\n", 1)[0].count(",") else ","
        raw = [x for x in csv.DictReader(text.splitlines(), delimiter=delimiter) if any(x.values())]
        unknown = set(raw[0]) - set(COLUMNS) if raw else set()
        if unknown:
            raise MetricsError(f"colonne sconosciute: {', '.join(sorted(map(str, unknown)))}. Modello: growth/analytics/templates/metrics_template.csv")
    return [normalise(x, i) for i, x in enumerate(raw, 2)]


def load(dataset: str) -> list:
    """Tutte le righe di un solo dataset, mai mescolati."""
    if dataset == "MOCK_ONLY":
        rows = read(c.P.metrics_mock)
    else:
        rows = [normalise(x) for x in c.read_json(c.P.metrics_real)["posts"]] if c.P.metrics_real.exists() else []
    if any(r["dataset"] != dataset for r in rows):
        raise MetricsError(f"il file contiene righe diverse da {dataset}")
    return derive(rows)


def add_real(rows: list) -> tuple:
    """Unisce ai dati veri: per ogni post vale la rilevazione più recente, ma un campo vuoto non cancella quello che c'era.
    Così i numeri presi dall'API e quelli copiati a mano si completano."""
    if any(r["dataset"] != "REAL" for r in rows):
        raise MetricsError("righe MOCK_ONLY: non possono entrare fra i dati veri")
    store = c.read_json(c.P.metrics_real) if c.P.metrics_real.exists() else {"schema_version": "2026.1", "posts": []}
    known = {x["post_id"]: x for x in store["posts"]}
    new = updated = 0
    for row in rows:
        old = known.get(row["post_id"])
        if old and old["captured_at"] >= row["captured_at"]:
            continue
        new, updated = new + (old is None), updated + (old is not None)
        known[row["post_id"]] = {**(old or {}), **{k: v for k, v in row.items() if v not in (None, "", []) or k not in (old or {})}}
    store["posts"] = sorted(known.values(), key=lambda x: (x["published_at"], x["post_id"]))
    c.write_json(c.P.metrics_real, store)
    return new, updated


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Importa metriche vere da CSV o JSON.")
    ap.add_argument("file")
    ap.add_argument("--controlla", action="store_true", help="controlla il file senza importarlo")
    args = ap.parse_args(argv)
    try:
        rows = read(args.file)
        if args.controlla:
            print(f"{len(rows)} righe valide")
            return 0
        new, updated = add_real(rows)
    except (MetricsError, OSError, ValueError) as exc:
        print(f"Import fermato: {exc}")
        return 1
    print(f"{new} post nuovi, {updated} aggiornati in {c.rel(c.P.metrics_real)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
