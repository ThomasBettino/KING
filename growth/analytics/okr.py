"""L'obiettivo a 30 giorni misurato sui dati veri, un risultato chiave per riga.

    python3 growth/analytics/okr.py             a che punto siamo: solo a schermo, perché il repository è pubblico
    python3 growth/analytics/okr.py --scrivi    riscrive le tabelle di growth/goals.md dopo aver cambiato growth/thresholds.json
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from growth.analytics import business, compare_median, import_metrics
from pipelines import common as c

QUALITY = (  # (misura, nome, decimali, "meno è meglio")
    ("skip_rate_3s", "scorrono via nei primi 3 secondi", 0, True), ("retention", "quota di video guardata", 0, False), ("completion_rate", "arrivano alla fine", 0, False),
    ("comments_per_reach", "commenti per persona raggiunta", 2, False), ("shares_per_reach", "condivisioni per persona raggiunta", 2, False),
)  # fmt: skip


def published(rows: list, first: str, last: str) -> list:
    """Id dei post usciti nella finestra, dalla coda e dalle metriche. CR-002T è la versione TikTok di CR-002: conta come lo stesso video."""
    found = {i["id"] for i in c.queue_items() if i["kind"] == "feed" and i["status"] == "published"} | {r["post_id"] for r in rows}
    return sorted(x for x in found if first <= x[:10] <= last)


def progress() -> dict:
    """{"counts": risultati che si sommano, "quality": mediane per piattaforma, "gone": quota di mese passata}."""
    limits = c.load_thresholds()
    first, last = limits["window"]["start"], limits["window"]["end"]
    days = (c.parse_day(last) - c.parse_day(first)).days + 1
    gone = min(max((c.now().date() - c.parse_day(first)).days, 0), days) / days  # conta i giorni finiti
    rows, money, goal = import_metrics.load("REAL"), business.totals(first=first, last=last), limits["business"]
    posts, inside = published(rows, first, last), [r for r in rows if first <= r["post_id"][:10] <= last]  # il giorno del piano: un'anteprima della sera prima conta
    values = [
        ("video diversi pubblicati", len({x.split("_")[2].rstrip("T") for x in posts}) if posts else None, limits["output"]["unique_videos"], "", True), ("post pubblicati", len(posts) or None, limits["output"]["unique_videos"] * len(c.on_air()), "", True),
        ("views", sum(r["views"] for r in inside) if inside else None, goal["views_total"], "", True), ("views del post migliore", max((r["views"] for r in inside), default=None), goal["best_video_views"], "", False),
        ("clic sul calcolatore", money and money["clicks"], goal["link_clicks"], "", True), ("contatti", money and money["leads"], goal["leads"], "", True), ("incassi", money and money["revenue_eur"], goal["revenue_eur"], " €", True),
    ]  # fmt: skip
    counts = []
    for name, value, target, unit, steady in values:
        pace = target * gone if steady else None  # il post migliore arriva quando arriva: niente passo
        state = "da misurare" if value is None else "raggiunto" if value >= target else "non ancora" if pace is None else "in linea" if value >= pace else "indietro"
        counts.append({"name": name, "value": value, "target": target, "unit": unit, "pace": pace, "state": state})
    medians = compare_median.medians(rows, limits) if rows else {}
    quality = []
    for metric, name, decimals, low in QUALITY:
        cells = {}
        for platform in c.PLATFORMS:
            value, bound = medians.get(platform, {}).get(metric), limits["platforms"][platform][metric]
            good = None if value is None else (value <= bound["target"]) if low else (value >= bound["target"])
            cells[platform] = {"value": value, "target": bound["target"], "limit": bound["limit"], "ok": good}
        quality.append({"name": name, "decimals": decimals, "low": low, "cells": cells})
    return {"first": first, "last": last, "gone": gone, "counts": counts, "quality": quality}


def behind(name: str) -> bool:
    """Quel risultato chiave è sotto il passo che serve per arrivare all'obiettivo."""
    return any(x["name"] == name and x["state"] == "indietro" for x in progress()["counts"])


def tables() -> dict:
    """Le tabelle di goals.md: solo obiettivi e limiti, mai i nostri numeri."""
    found, limits = progress(), c.load_thresholds()
    counts = [[big(x["name"]), c.num_it(x["target"]) + x["unit"], "" if x["pace"] is None else c.num_it(x["target"] / 2) + x["unit"]] for x in found["counts"]]
    sign = {True: ("al massimo", "sopra"), False: ("almeno", "sotto")}

    def cell(row: dict, platform: str) -> str:
        x, (want, fail) = row["cells"][platform], sign[row["low"]]
        return f"{want} {c.pct_it(x['target'], row['decimals'])}, allarme {fail} {c.pct_it(x['limit'], row['decimals'])}"

    verdict, sample, life = limits["verdict"], limits["sample"], limits["lifecycle"]
    start, end = c.parse_day(found["first"]), c.parse_day(found["last"])
    streak = c.read_json(c.P.rules)["kill_switch"]["consecutive_failures_to_deprecate"]
    fail, win, guard = c.num_it(verdict["fail_below"], 2), c.num_it(verdict["win_from"], 2), verdict["absolute_guard"]["platforms_under_limit"]
    outcomes = [
        ["KILL", f"indice sotto {fail}, oppure quota guardata sotto il limite su {guard} piattaforme (una, se le altre non danno numeri)", f"{streak} di fila chiudono format e nicchia (`DEPRECATED`): gli slot vanno al format con il segnale migliore"],
        ["ITERATE", f"indice fra {fail} e {win}", f"si cambia una variabile sola e si riprova; {life['zombie_tests_without_win']} test senza un WIN chiudono il format, se un altro ha già vinto"],
        ["WIN", f"indice da {win} in su", f"{life['scale_wins']} in {life['scale_window']} test portano il format in `SCALE`: prende il terzo video al giorno, finché non perde una prova"],
        ["INSUFFICIENT", f"meno di {sample['min_posts_test']} post, di {c.num_it(sample['min_reach_test'])} persone raggiunte o di {sample['min_platforms_test']} piattaforme (una, se le altre non danno numeri)", "non conta e non azzera la serie"],
    ]
    return {
        "periodo": f"{big(c.date_it(start, prep='dal'))} {c.date_it(end, True, 'al')}.",
        "obiettivi": c.md_table(["Risultato chiave", f"Entro {c.date_it(end, prep='il')}", "A metà strada"], counts),
        "soglie": c.md_table(["Mediana a 14 giorni", *c.PLATFORM_NAMES.values()], [[big(r["name"]), *(cell(r, p) for p in c.PLATFORMS)] for r in found["quality"]]),
        "esiti": c.md_table(["Esito di un test", "Quando", "Che cosa succede"], outcomes),
    }


def big(text: str) -> str:
    return text[0].upper() + text[1:]


def write() -> None:
    text = c.P.goals.read_text(encoding="utf-8")
    for name, body in tables().items():
        text = c.replace_block(text, name, body)
    c.write_text(c.P.goals, text)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Obiettivo a 30 giorni contro i dati veri.")
    ap.add_argument("--scrivi", action="store_true", help="aggiorna le tabelle di growth/goals.md")
    if ap.parse_args(argv).scrivi:
        write()
        print(f"Aggiornato {c.rel(c.P.goals)}")
        return 0
    found = progress()
    print(f"Obiettivo {found['first']} / {found['last']}, passato il {c.pct_it(found['gone'])} del tempo\n")
    print(c.md_table(["Risultato chiave", "Oggi", "Passo atteso oggi", "Obiettivo", ""], [[big(x["name"]), "da misurare" if x["value"] is None else c.num_it(x["value"]) + x["unit"], "" if x["pace"] is None else c.num_it(x["pace"]) + x["unit"], c.num_it(x["target"]) + x["unit"], x["state"]] for x in found["counts"]]))
    print()
    print(c.md_table(["Mediana a 14 giorni", *c.PLATFORM_NAMES.values()], [[big(r["name"]), *(f"{'da misurare' if x['value'] is None else c.pct_it(x['value'], r['decimals'])} (obiettivo {c.pct_it(x['target'], r['decimals'])})" for x in r["cells"].values())] for r in found["quality"]]))
    return 0


if __name__ == "__main__":
    c.load_env()
    sys.exit(main())
