"""Matrice delle nicchie: totali, tenuta della scelta, euro ogni 100.000 e ogni milione di views.

    python3 growth/market_intel/score_niches.py            mostra i risultati
    python3 growth/market_intel/score_niches.py --scrivi   aggiorna le tabelle di niche_matrix.md

I voti stanno in niche_scores.json. Per vedere se la scelta regge, li rifà 10.000 volte cambiando a caso ogni voto (di uno o due punti) e
ogni peso (fino alla metà).
"""
from __future__ import annotations

import argparse
import random
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from pipelines import common as c

PICKS, RUNS = 3, 10_000
GATES = {"ok": "passa", "rischio": "a rischio", "fuori": "**esclusa**"}


def load() -> dict:
    return c.read_json(c.P.intel / "niche_scores.json")


def total(scores: dict, weights: dict) -> float:
    """Da 0 a 100: media pesata dei voti da 1 a 10."""
    return 10 * sum(scores[k] * w for k, w in weights.items()) / sum(weights.values())


def ranking(book: dict) -> list:
    """Nicchie dal totale più alto, con il totale."""
    weights = {x["id"]: x["weight"] for x in book["criteria"]}
    return sorted(((n, total(n["scores"], weights)) for n in book["niches"]), key=lambda x: -x[1])


def chosen(book: dict) -> list:
    """Le prime tre fra quelle che le regole delle piattaforme lasciano passare."""
    return [n["id"] for n, _ in ranking(book) if n["gate"] == "ok"][:PICKS]


def stability(book: dict, error: int, runs: int = RUNS) -> dict:
    """{nicchia: quota dei casi in cui resta fra le prime tre} se ogni voto può essere sbagliato di `error` punti e ogni peso della metà."""
    rng, hits = random.Random(7), Counter()
    allowed = [n for n in book["niches"] if n["gate"] != "fuori"]
    for _ in range(runs):
        weights = {x["id"]: x["weight"] * rng.uniform(0.5, 1.5) for x in book["criteria"]}
        marks = {n["id"]: total({k: min(10, max(1, v + rng.randint(-error, error))) for k, v in n["scores"].items()}, weights) for n in allowed}
        hits.update(sorted(marks, key=marks.get, reverse=True)[:PICKS])
    return {n["id"]: hits[n["id"]] / runs for n in allowed}


def euros(book: dict, ident: str) -> tuple:
    """Forbice di euro ogni 100.000 views."""
    row = book["earnings"]["rows"][ident]
    if "eur" in row:
        return tuple(row["eur"])
    return tuple(100_000 * ctr * cvr * cpa for ctr, cvr, cpa in zip(row["ctr"], row["cvr"], book["earnings"]["cpa_eur"]))


def euro(value: float) -> str:
    """Due cifre significative: di più sarebbe precisione finta."""
    return c.num_it(float(f"{value:.2g}"))


def tables(book: dict) -> dict:
    picks, one, two = chosen(book), stability(book, 1), stability(book, 2)
    matrix, reasons, money = [], [], []
    for niche, value in ranking(book):
        name = f"**{niche['name']}**" if niche["id"] in picks else niche["name"]
        matrix.append([name, *(niche["scores"][x["id"]] for x in book["criteria"]), f"**{value:.0f}**", GATES[niche["gate"]]])
        low, high = euros(book, niche["id"])
        money.append([name, f"{euro(low)}-{euro(high)} €" if high else "0 €", f"{euro(low * 10)}-{euro(high * 10)} €" if high else "0 €", book["earnings"]["rows"][niche["id"]]["with"]])
        lines = [f"- {x['name']} {niche['scores'][x['id']]}: {niche['why'][x['id']][1]}" + (" *(dato)*" if niche["why"][x["id"]][0] == "dato" else "") for x in book["criteria"]]
        reasons.append(f"<details><summary>{niche['name']}, {value:.0f} punti</summary>\n\n" + "\n".join(lines) + f"\n- Regole: {niche['gate_note']}\n\n</details>")
    return {
        "matrice": c.md_table(["Nicchia", *(f"{x['name']} ({x['weight']}%)" for x in book["criteria"]), "Totale", "Regole"], matrix),
        "soldi": c.md_table(["Nicchia", "Ogni 100.000 views", "Ogni milione", "Con che cosa"], money),
        "tenuta": c.md_table(["Nicchia", "voti sbagliati di un punto", "di due punti"], [[n["name"], c.pct_it(one[n["id"]]), c.pct_it(two[n["id"]])] for n, _ in ranking(book) if two.get(n["id"], 0) >= 0.005]),
        "motivi": "\n".join(reasons),
    }


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Matrice delle nicchie.")
    ap.add_argument("--scrivi", action="store_true", help="aggiorna growth/market_intel/niche_matrix.md")
    book, args = load(), ap.parse_args(argv)
    found = tables(book)
    if args.scrivi:
        path = c.P.intel / "niche_matrix.md"
        text = path.read_text(encoding="utf-8")
        for name, body in found.items():
            text = c.replace_block(text, name, body)
        c.write_text(path, text)
        print(f"Aggiornato {c.rel(path)}")
    else:
        print("\n\n".join(found[k] for k in ("matrice", "soldi", "tenuta")))
    print(f"\nScelte: {', '.join(chosen(book))}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
