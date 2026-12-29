"""ScoutAgent: che cosa esplode fuori di qui. Scrive growth/market_intel/radar.md.

Fonti, tutte ufficiali o pubbliche:
- YouTube Data API: Shorts italiani più visti sui nostri temi, canali da seguire, canzoni in salita;
- senza chiave, i feed RSS pubblici dei canali indicati con il loro id (UC…);
- Business Discovery di Instagram per gli account in watchlist.json;
- growth/analytics/data/trend.csv, compilato a mano da TikTok, che non ha un'API per le tendenze;
- i commenti ai nostri video e il calendario degli eventi.

Regole delle piattaforme: ogni fonte si legge da sola, senza mescolarne i numeri; i dati degli altri restano in
pipelines/state, fuori da git, e scadono entro 30 giorni. In radar.md vanno solo le nostre conclusioni.
"""
from __future__ import annotations

import csv
import os
import re
import urllib.request
import xml.etree.ElementTree as ET
from datetime import timedelta
from urllib.error import URLError

from agents.base import Agent, Context, Kpi, Result
from pipelines import common as c
from pipelines.autoposter.connectors import CONNECTORS
from pipelines.autoposter.connectors.base import ApiError, call, mask
from pipelines.autoposter.connectors.instagram import fix_stamp
from pipelines.community.ideas import STOP, stems

FRESH_HOURS = 20  # le API si interrogano una volta al giorno
KEEP_DAYS = 30  # limite di YouTube per conservare i dati
SHORT_S = 180
EXPLODED = 3.0  # views almeno tre volte gli iscritti, o tre volte la mediana di quel canale
MIN_VIEWS = 10_000
AHEAD_DAYS = 45
FEED = "https://www.youtube.com/feeds/videos.xml"
CHANNEL_ID = re.compile(r"^UC[\w-]{22}$")

FOREIGN = set("a al ci come con da dei del di dire e era fa i il in la le lei lo ma me mi mio ne no non o per quando qui se sei si su sul te ti tu un una va video".split())  # comuni anche in altre lingue
# Pattern riconosciuto dal solo titolo: è un indizio, il primo secondo del video non si vede dall'API.
TITLE_PATTERNS = [
    ("COMMENTO_IN_FACCIA", re.compile(r"^\W*[«\"“]|rispondo|mi avete chiesto|commento", re.I)),
    ("CONFLITTO_DIRETTO", re.compile(r"chi ha ragione|litig|discut|\bvs\b|\bcontro\b", re.I)),
    ("SMENTITA", re.compile(r"\bfals[oa]\b|non è vero|bugi[ae]|\bmit[oi]\b|in realtà|nessuno (ti|ve) lo dice|la verità", re.I)),
    ("CONTO_IN_CORSO", re.compile(r"\d.*\b(al giorno|al mese|all'anno|in un (mese|anno)|ogni (giorno|mese|anno))\b", re.I)),
    ("SFIDA_CHIUSA", re.compile(r"\w+ o \w+.*\?|^\W*(quant[oiae]|quale|chi|cosa|preferi\w+)\b.*\?", re.I)),
    ("ACCUSA_DIRETTA", re.compile(r"\b(stai|sbagli|perdi|butti|paghi|spendi|smetti|devi|tu[oai])\b", re.I)),
    ("NUMERO_SHOCK", re.compile(r"\d{3,}|\d[.\d]* ?(€|euro|%|milion|mila)", re.I)),
]


def pattern_of(title: str) -> str:
    return next((name for name, rule in TITLE_PATTERNS if rule.search(title)), "")


def words(text: str) -> set:
    return set(re.findall(r"[a-z]+", text.lower().translate(str.maketrans("àèéìòù", "aeeiou"))))


def vocabulary() -> set:
    """Parole italiane: quelle comuni e quelle dei nostri testi, senza le forme che esistono anche in altre lingue."""
    ours = [f"{t['title']} {t['angle']} {t['hook_seed']}" for t in c.load_backlog().values()] + [b["voice"] for s in c.load_scripts().values() for b in c.timeline(s, "A")]
    return (STOP | words(" ".join(ours))) - FOREIGN


def italian(title: str, language: str, known: set) -> bool:
    """La lingua dichiarata; se manca, almeno due parole italiane, o una nei titoli cortissimi."""
    if language:
        return language.lower().startswith("it")
    mine = words(title)
    return len(mine & known) >= min(2, max(len(mine) - 1, 1))


def seconds(iso: str) -> int:
    """«PT1M5S» -> 65."""
    found = re.fullmatch(r"P(?:(\d+)D)?T?(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?", iso or "")
    days, hours, minutes, secs = (int(x or 0) for x in found.groups()) if found else (0, 0, 0, 0)
    return days * 86400 + hours * 3600 + minutes * 60 + secs


# --- YouTube ----------------------------------------------------------------------

class YouTubeRadar:
    """Letture pubbliche con la chiave del radar, o con l'accesso già dato per pubblicare."""

    def __init__(self):
        connector = CONNECTORS["youtube"]()
        key = os.environ.get("YOUTUBE_API_KEY", "").strip()
        self.api, self.known = connector.api, vocabulary()
        self.headers = {"X-Goog-Api-Key": key} if key else {} if connector.missing() else connector.headers()

    @property
    def on(self) -> bool:
        return bool(self.headers)

    def get(self, resource: str, **params) -> list:
        return call("GET", f"{self.api}/{resource}", params=params, headers=self.headers)[2].get("items", [])

    def videos(self, ids: list) -> list:
        """Shorts italiani fra gli id dati, con views, durata e canale."""
        out = []
        for i in range(0, len(ids), 50):
            for v in self.get("videos", part="snippet,statistics,contentDetails", id=",".join(ids[i : i + 50]), maxResults=50):
                info, stats = v["snippet"], v["statistics"]
                long = seconds(v["contentDetails"].get("duration", ""))
                if 0 < long <= SHORT_S and "viewCount" in stats and italian(info["title"], info.get("defaultAudioLanguage") or info.get("defaultLanguage") or "", self.known):
                    out.append({"source": "youtube", "id": v["id"], "title": info["title"], "channel": info["channelId"], "published": info["publishedAt"], "seconds": long, "views": int(stats["viewCount"]), "comments": int(stats.get("commentCount", 0))})
        return out

    def search(self, query: str, since: str) -> list:
        found = self.get("search", part="snippet", type="video", q=query, regionCode="IT", relevanceLanguage="it", videoDuration="short", order="viewCount", publishedAfter=since, maxResults=50)
        return [x["id"]["videoId"] for x in found]

    def subscribers(self, channels: list) -> dict:
        out = {}
        for i in range(0, len(channels), 50):
            for x in self.get("channels", part="statistics", id=",".join(channels[i : i + 50]), maxResults=50):
                if not x["statistics"].get("hiddenSubscriberCount"):
                    out[x["id"]] = int(x["statistics"].get("subscriberCount", 0))
        return out

    def find_channel(self, name: str) -> str:
        """Id di un canale da @handle o da nome. Un nome che somiglia soltanto non basta: meglio niente che il canale sbagliato."""
        if name.startswith("@"):
            found = self.get("channels", part="id", forHandle=name)
            return found[0]["id"] if found else ""
        wanted = stems(name)
        for x in self.get("search", part="snippet", type="channel", q=name, regionCode="IT", maxResults=5):
            if wanted and wanted <= stems(x["snippet"]["title"]):
                return x["id"]["channelId"]
        return ""

    def uploads(self, channel: str) -> list:
        found = self.get("channels", part="contentDetails", id=channel)
        if not found:
            return []
        playlist = found[0]["contentDetails"]["relatedPlaylists"]["uploads"]
        return self.videos([x["contentDetails"]["videoId"] for x in self.get("playlistItems", part="contentDetails", playlistId=playlist, maxResults=50)])

    def songs(self, region: str, category: str, days: int) -> list:
        """Canzoni recenti fra i video più visti in Italia, dalla più veloce."""
        out = []
        for v in self.get("videos", part="snippet,statistics", chart="mostPopular", regionCode=region, videoCategoryId=category, maxResults=50):
            age = max((c.now() - c.parse_dt(v["snippet"]["publishedAt"])).total_seconds() / 86400, 1)
            if age <= days:
                out.append({"title": v["snippet"]["title"], "by": v["snippet"]["channelTitle"], "views_per_day": round(int(v["statistics"].get("viewCount", 0)) / age), "days": round(age)})
        return sorted(out, key=lambda s: -s["views_per_day"])[:10]


def from_searches(radar: YouTubeRadar, watch: dict) -> list:
    """Video esplosi rispetto agli iscritti di chi li ha pubblicati: se vince un canale piccolo, vince l'idea."""
    since = c.utc_iso(c.now() - timedelta(days=watch["days"]))
    niche_of = {}
    for niche, queries in watch["queries"].items():
        for query in queries:
            for ident in radar.search(query, since):
                niche_of.setdefault(ident, niche)
    videos = radar.videos(list(niche_of))
    base = radar.subscribers(sorted({v["channel"] for v in videos}))
    return [{**v, "niche": niche_of[v["id"]], "lift": round(v["views"] / max(base[v["channel"]], 1000), 2)} for v in videos if v["channel"] in base]


def against_median(videos: list, niche: str = "") -> list:
    """Video di uno stesso canale, rispetto alla mediana di quel canale."""
    middle = c.median(v["views"] for v in videos)
    return [{**v, "niche": niche, "lift": round(v["views"] / middle, 2)} for v in videos] if middle and len(videos) >= 5 else []


def feed(channel: str) -> list:
    """Ultimi 15 video dal feed RSS pubblico: titolo, data e views, senza chiave."""
    with urllib.request.urlopen(f"{FEED}?channel_id={channel}", timeout=30) as answer:
        tree = ET.fromstring(answer.read(2_000_000))
    ns = {"a": "http://www.w3.org/2005/Atom", "m": "http://search.yahoo.com/mrss/", "y": "http://www.youtube.com/xml/schemas/2015"}
    out = []
    for entry in tree.findall("a:entry", ns):
        views = entry.find("m:group/m:community/m:statistics", ns)
        if views is not None:
            out.append({"source": "youtube", "id": entry.findtext("y:videoId", "", ns), "title": entry.findtext("a:title", "", ns), "channel": channel, "published": entry.findtext("a:published", "", ns), "views": int(views.get("views", 0))})
    return out


# --- Instagram e CSV ------------------------------------------------------------------

def discover(username: str) -> list:
    """Ultimi 25 contenuti di un account professionale pubblico, con Business Discovery."""
    connector = CONNECTORS["instagram"]()
    fields = "caption,like_count,comments_count,view_count,timestamp,media_product_type"
    ask = f"business_discovery.username({username}){{followers_count,media.limit(25){{{fields}}}}}"
    _, _, data = call("GET", f"{connector.api}/{connector.user}", params={"fields": ask}, headers=connector.headers())
    out = []
    for m in data["business_discovery"].get("media", {}).get("data", []):
        if m.get("media_product_type") == "REELS":
            views = m.get("view_count") or m.get("like_count", 0) + m.get("comments_count", 0)
            out.append({"source": "instagram", "id": m["id"], "title": (m.get("caption") or "").split("\n")[0][:120], "channel": username, "published": fix_stamp(m["timestamp"]), "views": views})
    return out


def trend_path():
    return c.P.metrics_real.parent / "trend.csv"


def by_hand() -> list:
    """TikTok a mano: piattaforma, titolo, views, follower di chi pubblica, data."""
    if not trend_path().exists():
        return []
    out = []
    with open(trend_path(), encoding="utf-8-sig", newline="") as fh:
        for n, row in enumerate(csv.DictReader(fh)):
            try:
                views, base = (int(re.sub(r"\D", "", row[k] or "") or 0) for k in ("views", "followers"))
                when = c.parse_dt(row["date"])
            except (KeyError, ValueError):
                continue
            if c.now() - when <= timedelta(days=KEEP_DAYS):
                out.append({"source": row.get("platform") or "tiktok", "id": f"csv-{n}", "title": row.get("title", ""), "channel": "", "published": when.isoformat(), "views": views, "niche": "", "lift": round(views / max(base, 1000), 2)})
    return out


# --- raccolta, una volta al giorno -----------------------------------------------------------

def cache_path():
    return c.P.state / "scout_cache.json"


def collect(watch: dict, say) -> dict:
    """{"videos", "songs", "sources": {nome: nota}}. Un errore su una fonte non ferma le altre."""
    old = c.read_json(cache_path()) if cache_path().exists() else {}
    if old and c.now() - c.parse_dt(old["at"]) < timedelta(hours=FRESH_HOURS):
        return old
    channels = {k: v for k, v in old.get("channels", {}).items() if c.now() - c.parse_dt(v["at"]) < timedelta(days=KEEP_DAYS)}
    out = {"at": c.now().isoformat(), "videos": [], "songs": [], "channels": channels, "sources": {}, "unknown": []}

    def attempt(name: str, job) -> list:
        try:
            found = job()
        except (ApiError, URLError, OSError, ET.ParseError, KeyError, ValueError) as exc:
            out["sources"][name] = f"errore: {mask(exc)[:160]}"
            say(f"  {name}: {out['sources'][name]}")
            return []
        out["sources"].setdefault(name, "attiva")
        return found

    def channel_id(radar, name: str) -> str:
        if not CHANNEL_ID.match(name) and name not in channels:
            channels[name] = {"id": radar.find_channel(name), "at": c.now().isoformat()}
        ident = name if CHANNEL_ID.match(name) else channels[name]["id"]
        if not ident:
            out["unknown"].append(name)
        return ident

    radar = None
    try:
        radar = YouTubeRadar()
    except ApiError as exc:
        out["sources"]["ricerche YouTube"] = f"errore: {mask(exc)[:160]}"
    if radar and radar.on:
        out["videos"] += attempt("ricerche YouTube", lambda: from_searches(radar, watch))
        for name in watch["youtube_channels"]:
            out["videos"] += attempt("canali YouTube", lambda name=name: against_median(radar.uploads(ident)) if (ident := channel_id(radar, name)) else [])
        out["songs"] = attempt("musica in salita", lambda: radar.songs(**watch["music"]))
    else:
        for name in filter(CHANNEL_ID.match, watch["youtube_channels"]):
            out["videos"] += attempt("canali YouTube", lambda name=name: against_median(feed(name)))
    if watch["instagram_accounts"] and not CONNECTORS["instagram"]().missing():
        for name in watch["instagram_accounts"]:
            out["videos"] += attempt("account Instagram", lambda name=name: against_median(discover(name)))
    if out["sources"]:
        c.write_json(cache_path(), out)
    return out


# --- lettura dei segnali --------------------------------------------------------------------------

def exploded(videos: list) -> list:
    return sorted((v for v in videos if v["lift"] >= EXPLODED and (v["views"] >= MIN_VIEWS or v["source"] == "instagram")), key=lambda v: -v["lift"])


def read_patterns(videos: list) -> list:
    """Quanto rende ogni apertura di titolo rispetto a tutti i video della stessa fonte."""
    everyone, groups = c.median(v["lift"] for v in videos), {}
    for v in videos:
        groups.setdefault(pattern_of(v["title"]), []).append(v["lift"])
    return sorted(({"id": k, "videos": len(x), "ratio": round(c.median(x) / everyone, 2)} for k, x in groups.items() if k and len(x) >= 5 and everyone), key=lambda p: -p["ratio"])


def read_topics(hot: list, backlog: dict) -> dict:
    """Quanti video esplosi parlano di un nostro argomento: almeno due parole in comune con il titolo."""
    titles, out = [stems(v["title"]) for v in hot], {}
    for ident, topic in backlog.items():
        mine = stems(f"{topic['title']} {topic['hook_seed']}")
        found = sum(len(mine & words) >= 2 for words in titles)
        if found:
            out[ident] = found
    return out


def read_gaps(hot: list, backlog: dict, scripts: dict, limit: int = 8) -> list:
    """Parole che esplodono da almeno due canali diversi e che nei nostri argomenti non ci sono."""
    ours = set().union(*(stems(f"{t['title']} {t.get('angle', '')} {t.get('hook_seed', '')} {t.get('topic', '')}") for t in [*backlog.values(), *scripts.values()]))
    words = {}
    for v in hot:
        for word in {w for w in re.findall(r"[a-zà-ù]{4,}", v["title"].lower()) if w not in STOP}:
            for stem in stems(word) - ours:
                words.setdefault(stem, {}).setdefault(word, []).append(v)
    out = []
    for forms in words.values():
        videos = {v["id"]: v for found in forms.values() for v in found}
        if len({v["channel"] for v in videos.values()}) >= 2:
            out.append({"word": max(forms, key=lambda w: len(forms[w])), "videos": len(videos)})
    return sorted(out, key=lambda g: (-g["videos"], g["word"]))[:limit]


def read(videos: list, backlog: dict, scripts: dict) -> dict:
    """Segnali di una sola fonte."""
    hot = exploded(videos)
    lengths = [v["seconds"] for v in hot if v.get("seconds")]
    return {"videos": len(videos), "exploded": len(hot), "median_seconds": round(c.median(lengths)) if lengths else None, "patterns": read_patterns(videos), "topics": read_topics(hot, backlog), "gaps": read_gaps(hot, backlog, scripts)}


def next_events(days: int = AHEAD_DAYS) -> list:
    """Eventi con la finestra ancora aperta da oggi a `days` giorni."""
    today, out = c.now().date(), []
    for e in c.read_json(c.P.intel / "events.json")["events"]:
        date = c.parse_day(e["date"])
        first, last = (date + timedelta(days=n) for n in e["window"])
        if last >= today and first <= today + timedelta(days=days):
            out.append({**e, "first": first.isoformat(), "last": last.isoformat()})
    return sorted(out, key=lambda e: e["date"])


def radar_path():
    return c.P.state / "radar.json"


def markdown(radar: dict) -> str:
    lines = [f"# Radar del {c.parse_dt(radar['updated_at']):%d/%m/%Y}", "", "Lo riscrive lo Scout. Qui ci sono solo le nostre conclusioni: titoli, nomi e numeri degli altri restano fuori dal repository.", "", "## Fonti", ""]
    lines += [f"- {s['name']}: {s['note']}" for s in radar["sources"]]
    lines += ["", "## Che cosa anticipare", ""]
    for name, found in radar["by_source"].items():
        if not found["exploded"]:
            continue
        lines.append(f"**{c.PLATFORM_NAMES.get(name, name)}**")
        if found["topics"]:
            lines.append(f"- argomenti nostri già premiati altrove: {', '.join(sorted(found['topics'], key=lambda k: -found['topics'][k])[:10])}")
        if found["patterns"]:
            lines.append(f"- aperture di titolo, dalla più forte: {', '.join(p['id'] for p in found['patterns'])}")
        if found["gaps"]:
            lines.append(f"- parole che funzionano agli altri e che a noi mancano: {', '.join(g['word'] for g in found['gaps'])}")
        lines.append("")
    if not any(found["exploded"] for found in radar["by_source"].values()):
        lines += ["Nessun segnale da fuori: serve almeno YOUTUBE_API_KEY, gratuita.", ""]
    lines += [f"## Eventi dei prossimi {AHEAD_DAYS} giorni", ""]
    lines.append(c.md_table(("Quando", "Che cosa succede", "Argomenti", "Da ricontrollare"), [(f"{c.parse_day(e['date']):%d/%m}", e["title"], ", ".join(e["topics"]), "" if e["sure"] else e["check"]) for e in radar["events"]]))
    return "\n".join(lines) + "\n"


def run(ctx: Context) -> Result:
    watch, scripts, backlog = c.read_json(c.P.intel / "watchlist.json"), c.load_scripts(), c.load_backlog()
    raw = collect(watch, ctx.say)
    manual, events = by_hand(), next_events()
    ideas = c.read_json(c.P.comment_ideas) if c.P.comment_ideas.exists() else {}
    notes = {"ricerche YouTube": "spenta, manca YOUTUBE_API_KEY", "canali YouTube": "spenta, manca YOUTUBE_API_KEY oppure l'id UC… dei canali", "musica in salita": "spenta, manca YOUTUBE_API_KEY", "account Instagram": "spenta, servono le chiavi Meta e i nomi in watchlist.json", **raw["sources"]}
    notes["TikTok a mano"] = "attiva" if manual else f"spenta, si compila {c.rel(trend_path())}"
    notes["commenti ai nostri video"] = "attiva" if ideas.get("dataset") == "REAL" else "spenta, nessun commento vero ancora"
    notes["eventi"] = "attiva"
    on = [name for name, note in notes.items() if note == "attiva"]
    by_source = {name: read([v for v in raw["videos"] + manual if v["source"] == name], backlog, scripts) for name in c.PLATFORMS}
    topics = {ident: max(found["topics"].get(ident, 0) for found in by_source.values()) for ident in backlog}
    radar = {
        "schema_version": "2026.1", "updated_at": c.now().isoformat(), "sources": [{"name": k, "on": k in on, "note": v} for k, v in notes.items()],
        "by_source": by_source, "topics": {k: v for k, v in topics.items() if v}, "songs": raw["songs"], "events": events,
    }  # fmt: skip
    c.write_json(radar_path(), radar)
    c.write_text(c.P.intel / "radar.md", markdown(radar))
    videos, hot = (sum(found[k] for found in by_source.values()) for k in ("videos", "exploded"))
    done = [f"fonti attive, {len(on)} su {len(notes)}" + (f": {hot} video esplosi su {videos} letti" if videos else ""), f"{len(events)} eventi con la finestra aperta nei prossimi {AHEAD_DAYS} giorni"]
    if raw["songs"]:
        done.append("canzoni in salita, da aggiungere piano dall'app e mai nel file: " + "; ".join(f"{s['title']} ({s['by']})" for s in raw["songs"][:3]))
    human = []
    if notes["ricerche YouTube"].startswith("spenta"):
        human.append("Radar sui concorrenti: crea una YOUTUBE_API_KEY gratuita, i passi sono in .env.example")
    if raw["unknown"]:
        human.append(f"Canali non trovati per nome, metti l'handle con la @ in watchlist.json: {', '.join(raw['unknown'])}")
    soon = (c.now().date() + timedelta(days=21)).isoformat()
    human += [f"Da ricontrollare, «{e['title']}»: {e['check']} Fatto: «\"sure\": true» in {c.rel(c.P.intel / 'events.json')}" for e in events if not e["sure"] and e["first"] <= soon]
    known = set(scripts) | set(backlog)
    kpis = [
        Kpi("fonti attive", len(on), 4),
        Kpi(f"video esplosi trovati in {watch['days']} giorni", hot if videos else None, 20),
        Kpi("argomenti in archivio con un segnale da fuori", len(radar["topics"]) / max(len(backlog), 1) if videos else None, 0.25, "%"),
        Kpi("eventi vicini con un argomento pronto", sum(any(t in known for t in e["topics"]) for e in events) / max(len(events), 1), 1.0, "%"),
    ]
    return Result(kpis, done, human, {"radar": radar})


AGENT = Agent(
    "scout", "ScoutAgent", "Trova che cosa esplode fuori: temi, aperture, canzoni, date in cui se ne parla.",
    ("market_intel/watchlist.json", "market_intel/events.json", "market_intel/comment_ideas.json", "analytics/data/trend.csv"), ("market_intel/radar.md",), run,
)  # fmt: skip
