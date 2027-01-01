"""Legge gli export nativi di YouTube Studio, Meta Business Suite e TikTok Studio (CSV o JSON) e li porta fra le metriche.

    python3 -m tools.exports "Table data.csv"            riconosce la piattaforma, abbina i post, mostra cosa importerebbe
    python3 -m tools.exports export.csv --importa         aggiunge i numeri a growth/analytics/data/ (fuori da git)
    python3 -m tools.exports export.csv --piattaforma tiktok
    python3 -m tools.exports buffer.json --importa        i post di Buffer: segna quelli usciti e ne prende i numeri

I nomi delle colonne cambiano con la lingua dell'account: sono in growth/analytics/export_columns.json.
Il file di Buffer è l'elenco che dà il suo connettore in Claude (list_posts con i numeri), salvato in growth/analytics/data/.
"""
from __future__ import annotations

import argparse
import csv
import json
import re
import sys
import unicodedata
from datetime import datetime, timedelta
from difflib import SequenceMatcher
from pathlib import Path

from growth.analytics import import_metrics
from pipelines import common as c
from pipelines.autoposter import post_queue, scheduler
from pipelines.video_factory import factory, qa

DATES = ("%m/%d/%Y %H:%M", "%d/%m/%Y %H:%M", "%b %d, %Y", "%d %b %Y", "%b %d %Y", "%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M", "%Y-%m-%d", "%Y/%m/%d %H:%M", "%d/%m/%Y")
SHORT_MONTHS = dict(zip("gen feb mar apr mag giu lug ago set ott nov dic".split(), "jan feb mar apr may jun jul aug sep oct nov dec".split()))
COUNTS = ("views", "reach", "likes", "comments", "shares", "saves", "follows", "impressions")
BUFFER = {"views": "views", "reach": "reach", "reactions": "likes", "comments": "comments", "shares": "shares", "saves": "saves", "averageTimeWatched": "avg_watch_s"}
NEAR = timedelta(minutes=20)  # fra l'ora scritta qui e quella vera
SETTLED = timedelta(hours=48)  # i numeri di TikTok arrivano a Buffer anche due giorni dopo: prima, uno zero non vuol dire niente


class ExportError(ValueError):
    """File non riconosciuto: il messaggio dice cosa manca."""


def plain(text: str) -> str:
    text = unicodedata.normalize("NFKD", str(text).replace("\ufeff", "")).encode("ascii", "ignore").decode()
    return re.sub(r"\s+", " ", text).strip().lower()


def aliases() -> dict:
    book = c.read_json(c.P.analytics / "export_columns.json")
    return {platform: {field: {plain(n) for names in kinds.values() for n in names} for field, kinds in fields.items()} for platform, fields in book.items() if platform != "note"}


def decode(raw: bytes) -> str:
    """Meta scarica alcuni file in UTF-16, gli altri sono UTF-8 con o senza BOM."""
    if raw[:2] in (b"\xff\xfe", b"\xfe\xff"):
        return raw.decode("utf-16")
    try:
        return raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        return raw.decode("cp1252")


def table(path) -> list:
    """Righe del file come dizionari, qualunque sia il separatore o quante righe di titolo ci sono prima."""
    text = decode(Path(path).read_bytes())
    if Path(path).suffix.lower() == ".json":
        data = json.loads(text)
        while isinstance(data, dict):
            data = next((v for v in data.values() if isinstance(v, (list, dict)) and v), [])
        return [row for row in data if isinstance(row, dict)]
    known = {name for fields in aliases().values() for names in fields.values() for name in names}
    lines = text.splitlines()
    best = max(range(min(len(lines), 12)), key=lambda i: max(sum(plain(x.strip('"')) in known for x in lines[i].split(sep)) for sep in ",;\t"), default=0)
    head = lines[best] if lines else ""
    sep = max(",;\t", key=head.count)
    return [row for row in csv.DictReader(lines[best:], delimiter=sep) if any(v for v in row.values() if isinstance(v, str))]


def recognise(headers: list, platform: str | None = None) -> tuple:
    """(piattaforma, {campo: intestazione}) con più colonne riconosciute."""
    seen, found = {plain(h): h for h in headers if h}, {}
    for name, fields in aliases().items():
        if platform in (None, name):
            found[name] = {field: seen[hit] for field, names in fields.items() for hit in names if hit in seen}
    name = max(found, key=lambda p: ("id" in found[p] or "link" in found[p], len(found[p])))
    if len(found[name]) < 3 or "views" not in found[name] or not {"id", "link"} & set(found[name]):
        raise ExportError(f"colonne non riconosciute: {', '.join(map(str, headers))}. Aggiungi i loro nomi in growth/analytics/export_columns.json")
    return name, found[name]


def seconds(text) -> float | None:
    """0:00:21, 00:21, 21.4, «21 s» -> secondi."""
    raw = str(text or "").strip().lower().rstrip("s").strip()
    if not raw:
        return None
    if ":" in raw:
        total = 0.0
        for part in raw.split(":"):
            total = total * 60 + float(part.replace(",", "."))
        return total
    return import_metrics.number(raw)


def count(text) -> float | None:
    """Conteggi interi: «12,345» e «12.345» sono dodicimila, non dodici virgola tre."""
    raw = re.sub(r"[\s\u00a0]", "", str(text if text is not None else ""))
    if re.fullmatch(r"\d{1,3}([.,]\d{3})+", raw):
        raw = re.sub(r"[.,]", "", raw)
    return import_metrics.number(raw)


def moment(text) -> datetime | None:
    raw = str(text or "").strip()
    for italian, english in SHORT_MONTHS.items():
        raw = re.sub(rf"\b{italian}\w*\.?\b", english, raw, flags=re.I)
    try:
        return c.parse_dt(raw)
    except ValueError:
        pass
    for shape in DATES:
        try:
            return datetime.strptime(raw, shape).replace(tzinfo=c.TZ)
        except ValueError:
            continue
    return None


def number_after(text: str) -> str | None:
    found = re.search(r"(?:video|reel|reels|p|shorts)/([\w-]+)", str(text or ""))
    return found.group(1) if found else None


def match(row: dict, platform: str, items: list) -> dict | None:
    """Il post della coda a cui appartiene la riga: per id, poi per link, poi per orario, poi per titolo."""
    ids = {str(row.get("id") or "").strip(), number_after(row.get("link"))} - {"", None}
    for item in items:
        if str(item.get("remote_id") or "") in ids or (item.get("url") and number_after(item["url"]) in ids):
            return item
    when = moment(row.get("published_at"))
    if when and (when.hour or when.minute):
        near = [i for i in items if i.get("published_at") and abs(c.parse_dt(i["published_at"]) - when) <= NEAR]
        if len(near) == 1:
            return near[0]
    title = plain(row.get("title") or "")
    if len(title) > 12:
        scripts = c.load_scripts()
        ranked = []
        for item in items:
            copy = scripts.get(item["content_id"], {}).get("platforms", {}).get(platform, {})
            text = plain(copy.get("title") or copy.get("caption") or "")
            ranked.append((SequenceMatcher(None, title[:120], text[: max(len(title[:120]), 1)]).ratio(), item))
        same = [item for score, item in ranked if score > 0.85]
        if len(same) == 1:
            return same[0]
    return None


def convert(row: dict, item: dict) -> dict:
    """Riga dell'export -> colonne di import_metrics."""
    script = c.load_scripts()[item["content_id"]]
    meta = qa.load_metadata(factory.folder(item["content_id"], item["hook"]))
    length = seconds(row.get("duration_s")) or (meta["file"]["duration_s"] if meta else c.duration(script, item["hook"]))
    out = {"dataset": "REAL", "post_id": item["id"], "platform": item["platform"], "content_id": item["content_id"], "hook": item["hook"], "published_at": item["published_at"], "captured_at": c.now().isoformat(), "duration_s": length}
    out.update({field: count(row[field]) for field in COUNTS if row.get(field) not in (None, "") and field != "impressions"})
    average, share = seconds(row.get("avg_watch_s")), import_metrics.number(row.get("avg_watch_pct"))
    out["avg_watch_s"] = average if average is not None else (share / 100 * length if share is not None else None)
    stayed = import_metrics.number(row.get("stayed_pct"))
    if stayed is not None:
        out["skip_rate_3s_pct"] = max(0.0, 100 - stayed)
    if row.get("completion_rate_pct") not in (None, ""):
        out["completion_rate_pct"] = import_metrics.number(row["completion_rate_pct"])
    ctr = import_metrics.number(row.get("ctr_pct"))
    if ctr is not None:
        out["notes"] = f"CTR copertina {c.num_it(ctr, 2)}% su {c.num_it(count(row.get('impressions')) or 0)} impressioni"
    return out


def parse(path, platform: str | None = None) -> dict:
    """{"platform", "columns", "rows": pronte per import_metrics, "unmatched": righe di altri post}"""
    raw = table(path)
    if not raw:
        raise ExportError("il file non contiene righe")
    name, columns = recognise(list(raw[0]), platform)
    items = [i for i in post_queue.load()["items"].values() if i["platform"] == name and i["kind"] == "feed" and i["status"] == "published"]
    rows, unmatched = [], []
    for line in raw:
        row = {field: line.get(header) for field, header in columns.items()}
        if plain(row.get("id") or row.get("link") or "") in ("", "total", "totale", "totales") or count(row.get("views")) is None:
            continue
        item = match(row, name, items)
        if item:
            rows.append(convert(row, item))
        else:
            unmatched.append(str(row.get("title") or row.get("id") or row.get("link"))[:70])
    return {"platform": name, "columns": columns, "rows": rows, "unmatched": unmatched}


# --- Buffer ------------------------------------------------------------------------

def buffer_posts(path) -> list:
    """I post usciti, se il file è un elenco di Buffer. Lista vuota: è un export di una piattaforma."""
    if Path(path).suffix.lower() != ".json":
        return []
    data = json.loads(decode(Path(path).read_bytes()))
    rows = data.get("posts", []) if isinstance(data, dict) else data
    return [r for r in rows if isinstance(r, dict) and r.get("channelService") in c.PLATFORMS and r.get("sentAt")]


def done_by_hand(post: dict) -> bool:
    """Promemoria che chi pubblica ha segnato come fatto nell'app. L'elenco non lo dice, la lettura di un post alla volta (get_post) sì."""
    return post.get("notificationStatus") == "markedAsPublished"


def only_reminded(post: dict) -> bool:
    """Buffer ha mandato soltanto il promemoria. L'elenco non lo scrive: si vede perché di quel post Buffer non ha il link da aprire."""
    return not done_by_hand(post) and (post.get("schedulingType") == "notification" or "viewPost" not in post.get("allowedActions", ["viewPost"]))


def buffer_item(post: dict, items: list, texts: dict) -> dict | None:
    """Il post della coda: stessa piattaforma e stesso testo, anche se è uscito giorni prima del previsto. Se il testo è cambiato, stessa ora:
    di chi non è ancora segnato come uscito vale quella del piano."""
    sent = c.parse_dt(post["sentAt"])
    mine = [i for i in items if i["platform"] == post["channelService"] and i["kind"] == "feed"]
    near = [i for i in mine if i["status"] in ("scheduled", "published") and abs(c.parse_dt(i["published_at"] or i["publish_at"]) - sent) <= NEAR]
    same = [i for i in mine if texts.get(i["id"]) == plain(post.get("text") or "")]
    found = [i for i in same if i in near] or same or near
    return found[0] if len(found) == 1 else None


def buffer_row(post: dict, item: dict) -> dict | None:
    """I numeri di un post, pronti per import_metrics. None finché Buffer non li ha letti almeno una volta dopo l'uscita."""
    seen = {m["type"]: m["value"] for m in post.get("metrics") or []}
    if not seen.get("views") or c.parse_dt(post["metricsUpdatedAt"]) <= c.parse_dt(item["published_at"]):
        return None
    row = convert({}, item)
    return {**row, "captured_at": post["metricsUpdatedAt"], **{field: seen[name] for name, field in BUFFER.items() if seen.get(name) is not None}}


def still_zero(post: dict, item: dict) -> bool:
    """Numeri letti due giorni dopo l'uscita, e ancora nessuna visualizzazione: non è il video, è il profilo che non viene mostrato."""
    seen = {m["type"]: m["value"] for m in post.get("metrics") or []}
    return seen.get("views") == 0 and c.parse_dt(post["metricsUpdatedAt"]) - c.parse_dt(item["published_at"]) >= SETTLED


def from_buffer(posts: list, write: bool, say=print) -> int:
    """Segna i post usciti e porta i numeri fra le metriche. Su un profilo personale di Instagram «inviato» vuol dire che è partita la
    notifica: se poi il video è online lo sa solo chi l'ha pubblicato, quindi si segna a mano, qui o nell'app di Buffer."""
    with post_queue.Lock():
        queue, scripts, rows, news, by_hand, zeros, strangers = post_queue.load(), c.load_scripts(), [], [], [], [], 0
        copies = {i["id"]: (scripts.get(i["content_id"]) or {}).get("platforms", {}).get(i["platform"], {}) for i in queue["items"].values()}
        texts = {ident: plain(scheduler.caption(copy)) for ident, copy in copies.items() if "caption" in copy}
        for post in posts:
            item = buffer_item(post, list(queue["items"].values()), texts)
            if not item:
                strangers += 1
            elif item["status"] != "published" and only_reminded(post):
                by_hand.append(item["id"])
            else:
                if item["status"] != "published":
                    scheduler.mark_published(item, when=c.parse_dt(post["updatedAt" if done_by_hand(post) else "sentAt"]))
                    news.append(item["id"])
                row = buffer_row(post, item)
                rows += [import_metrics.normalise(row)] if row else []
                zeros += [item["id"]] if still_zero(post, item) else []
        if write:
            post_queue.save(queue)
    say(f"Buffer: {len(news)} post segnati come usciti, numeri di {len(rows)} post, {strangers} che la coda non conosce")
    if news:
        say(f"  usciti: {' | '.join(news)}")
    if zeros:
        say(f"  ancora zero visualizzazioni dopo due giorni: {' | '.join(zeros)}. Da guardare nell'app: TikTok Studio, strumenti, controllo dell'account")
    if by_hand:
        say(f"  da segnare dopo averli visti online: python3 -m pipelines.autoposter pubblicato {' | '.join(by_hand)}")
    if write and rows:
        new, updated = import_metrics.add_real(rows)
        say(f"  {new} post nuovi, {updated} aggiornati in {c.rel(c.P.metrics_real)}")
    elif not write:
        say("  per scrivere aggiungi --importa")
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="python3 -m tools.exports", description="Export nativi delle piattaforme -> metriche del progetto.")
    ap.add_argument("file")
    ap.add_argument("--piattaforma", choices=c.PLATFORMS)
    ap.add_argument("--importa", action="store_true", help="aggiunge i numeri alle metriche vere")
    args = ap.parse_args(argv)
    try:
        posts = buffer_posts(args.file)
        if posts:
            return from_buffer(posts, args.importa)
        found = parse(args.file, args.piattaforma)
        rows = [import_metrics.normalise(row, n) for n, row in enumerate(found["rows"], 2)]
    except (ExportError, import_metrics.MetricsError, OSError, ValueError) as exc:
        print(f"Export non letto: {exc}")
        return 1
    print(f"{c.PLATFORM_NAMES[found['platform']]}: {len(rows)} post del progetto, {len(found['unmatched'])} righe di altri contenuti")
    print("  colonne lette: " + ", ".join(f"{field} = «{header}»" for field, header in found["columns"].items()))
    if args.importa and rows:
        new, updated = import_metrics.add_real(rows)
        print(f"  {new} post nuovi, {updated} aggiornati in {c.rel(c.P.metrics_real)}")
    elif rows:
        print("  per importarli aggiungi --importa")
    return 0


if __name__ == "__main__":
    sys.exit(main())
