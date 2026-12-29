"""Registro di clic, contatti, vendite e incassi. Le reti di affiliazione e le newsletter non sanno da quale video arriva un contatto:
qui si segna il totale del giorno per fonte.

    python3 growth/analytics/business.py                                          totali degli ultimi 30 giorni
    python3 growth/analytics/business.py calcolatore --clic 120 --contatti 9      aggiunge a oggi
    python3 growth/analytics/business.py affiliazioni --vendite 2 --euro 52 --giorno 2027-01-12

Il file growth/analytics/data/business.csv resta fuori da git; il modello è in templates/business_template.csv.
"""
from __future__ import annotations

import argparse
import csv
import sys
from datetime import timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from pipelines import common as c

COUNTS = ("clicks", "leads", "sales", "revenue_eur")
COLUMNS = ("date", "source", *COUNTS)


def path() -> Path:
    return c.P.metrics_real.parent / "business.csv"


def history() -> list:
    """Righe in ordine di data. Una casella vuota vale zero."""
    if not path().exists():
        return []
    with open(path(), encoding="utf-8-sig", newline="") as fh:
        rows = [{"date": r["date"], "source": r["source"], **{k: float((r.get(k) or "0").replace(",", ".")) for k in COUNTS}} for r in csv.DictReader(fh) if r.get("date")]
    return sorted(rows, key=lambda r: (r["date"], r["source"]))


def record(source: str, day: str | None = None, **counts) -> None:
    """Somma alla riga dello stesso giorno e della stessa fonte."""
    day, rows = day or c.now().date().isoformat(), history()
    row = next((r for r in rows if (r["date"], r["source"]) == (day, source)), None)
    if row is None:
        row = {"date": day, "source": source, **dict.fromkeys(COUNTS, 0.0)}
        rows.append(row)
    for name, value in counts.items():
        row[name] += value
    path().parent.mkdir(parents=True, exist_ok=True)
    with open(path(), "w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, COLUMNS)
        writer.writeheader()
        writer.writerows({**r, **{k: f"{r[k]:g}" for k in COUNTS}} for r in sorted(rows, key=lambda r: (r["date"], r["source"])))


def totals(days: int | None = None, first: str = "", last: str = "9999") -> dict | None:
    """Somme di sempre, degli ultimi `days` giorni, o fra due date comprese. None se il registro non c'è ancora."""
    rows = history()
    if not rows:
        return None
    if days:
        first = (c.now().date() - timedelta(days=days - 1)).isoformat()
    return {k: round(sum(r[k] for r in rows if first <= r["date"] <= last), 2) for k in COUNTS}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Clic, contatti, vendite, incassi.")
    ap.add_argument("fonte", nargs="?", help="per esempio calcolatore, affiliazioni, foglio, sponsor")
    ap.add_argument("--giorno", help="AAAA-MM-GG, senza vale oggi")
    for name, key in (("clic", "clicks"), ("contatti", "leads"), ("vendite", "sales"), ("euro", "revenue_eur")):
        ap.add_argument(f"--{name}", dest=key, type=float, default=0)
    args = ap.parse_args(argv)
    if args.fonte:
        record(args.fonte, args.giorno and c.parse_day(args.giorno).isoformat(), **{k: getattr(args, k) for k in COUNTS})
    now = totals(30)
    print(f"Ultimi 30 giorni: {c.num_it(now['clicks'])} clic, {c.num_it(now['leads'])} contatti, {c.num_it(now['sales'])} vendite, {c.num_it(now['revenue_eur'], 2)} €" if now else "Registro vuoto: aggiungi la prima riga, per esempio «business.py calcolatore --clic 120 --contatti 9»")
    return 0


if __name__ == "__main__":
    sys.exit(main())
