"""Calcolatore «Quanto ti resta?»: la pagina da mettere nel link in bio. Un solo file HTML, funziona anche senza rete.

    python3 -m apps.calculator       ricostruisce apps/calcolatore.html (lo fa già «python3 -m agents»)

Medie e fonti sono quelle dei video: il conto di Milano viene da growth/scripts/QR-004.json, le altre città da
growth/market_intel/cities.json. Modulo mail e link stanno in growth/monetization/site.json.
"""
from __future__ import annotations

import base64
import json
import sys
from pathlib import Path

from pipelines import common as c

HERE = Path(__file__).parent
FONT = c.REPO_ROOT / "pipelines" / "assets" / "fonts" / "Anton-Regular.ttf"
ITEMS = [
    ("casa", "Casa", "affitto o mutuo"),
    ("bollette", "Bollette", "luce, gas, acqua, rifiuti"),
    ("spesa", "Spesa", "supermercato"),
    ("mezzi", "Mezzi o auto", "abbonamento, benzina, assicurazione"),
    ("fuori", "Bar e ristoranti", "caffè, pranzi, uscite"),
    ("telefono", "Telefono e internet", ""),
    ("abbonamenti", "Abbonamenti", "palestra, streaming, app"),
    ("rate", "Rate e prestiti", ""),
    ("resto", "Tutto il resto", "vestiti, dentista, regali"),
]
LABELS = {"casa": "STANZA SINGOLA", "mezzi": "METRO E TRAM", "spesa": "SPESA ALIMENTARE", "fuori": "BAR E RISTORANTI"}  # voci di QR-004


def https(url: str) -> str:
    """L'indirizzo se è https, altrimenti niente: in una pagina pubblica non entra altro."""
    return url if url.startswith("https://") else ""


def averages() -> tuple:
    """(città -> {casa, mezzi, note, fonti}, medie uguali per tutte, fonti comuni)."""
    book = c.read_json(c.P.intel / "cities.json")
    script = c.read_json(c.P.scripts / f"{book['base_script']}.json")
    drops = {b["label"]: -b["amount"] for b in script["body"] if b.get("amount", 0) < 0}
    room, fare, istat = script["facts"]
    cities = {"Milano": {"casa": drops[LABELS["casa"]], "casa_del": room["as_of"], "mezzi": drops[LABELS["mezzi"]], "mezzi_del": fare["as_of"], "sources": [[room["source"], https(room["url"])], [fare["source"], https(fare["url"])]]}}
    for name, city in book["cities"].items():
        cities[name] = {"casa": round(city["room"]), "casa_del": city["room_as_of"], "mezzi": round(city["pass"]), "mezzi_del": city["pass_as_of"], "sources": [[city["room_source"], https(city["room_url"])], [f"Abbonamento {city['pass_name']}", https(city["pass_url"])]]}
    common = {key: drops[LABELS[key]] for key in ("spesa", "fuori")}
    return dict(sorted(cities.items(), key=lambda pair: -pair[1]["casa"])), common, [[f"{istat['source']}: persona sola, 18-34 anni", https(istat["url"])]]


def page_data() -> dict:
    site, (cities, common, sources) = c.read_json(c.P.growth / "monetization" / "site.json"), averages()
    form = site["lead_form"]
    ready = https(form["action"]) and https(form["privacy_url"])
    known = {key for key, _, _ in ITEMS}
    return {
        "brand": site["brand"], "address": site["address"], "cities": cities, "common": common, "sources": sources,
        "items": [{"id": key, "name": name, "hint": hint} for key, name, hint in ITEMS],
        "form": {k: form[k] for k in ("action", "privacy_url", "email_field", "city_field", "source_field")} if ready else None,
        "links": [{k: link[k] for k in ("item", "label", "url")} for link in site["links"] if https(link["url"]) and link["item"] in known],
    }


def build() -> Path:
    page = (HERE / "calcolatore.template.html").read_text(encoding="utf-8")
    page = page.replace("__FONT__", base64.b64encode(FONT.read_bytes()).decode())
    page = page.replace("__DATA__", json.dumps(page_data(), ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c"))
    path = c.REPO_ROOT / "apps" / "calcolatore.html"
    c.write_text(path, page)
    return path


def main() -> int:
    path, data = build(), page_data()
    print(f"Calcolatore: {c.rel(path)}")
    if not data["form"]:
        print("Modulo mail spento: mancano action e privacy_url in growth/monetization/site.json")
    return 0


if __name__ == "__main__":
    sys.exit(main())
