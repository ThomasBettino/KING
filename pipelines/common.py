"""Funzioni condivise della pipeline. Solo libreria standard, Python 3.9+."""
from __future__ import annotations

import argparse
import ast
import json
import math
import operator
import os
import re
import sys
import tempfile
from datetime import date, datetime, timedelta, timezone
from importlib.util import find_spec
from pathlib import Path

try:
    from zoneinfo import ZoneInfo

    TZ = ZoneInfo("Europe/Rome")
except Exception as exc:  # Windows senza database dei fusi orari
    raise SystemExit("Manca il fuso orario Europe/Rome: pip install tzdata") from exc

for _stream in (sys.stdout, sys.stderr):
    if hasattr(_stream, "reconfigure"):  # su Windows un registro su file non è in UTF-8, e il primo «→» fermerebbe tutto
        _stream.reconfigure(encoding="utf-8")

REPO_ROOT = Path(__file__).resolve().parents[1]
_PRESETS = json.loads((REPO_ROOT / "growth" / "library" / "presets.json").read_text(encoding="utf-8"))
ESTIMATE, RHYTHM = _PRESETS["estimate"], _PRESETS["rhythm"]

PLATFORMS = ("tiktok", "instagram", "youtube")
PLATFORM_NAMES = {"tiktok": "TikTok", "instagram": "Instagram Reels", "youtube": "YouTube Shorts"}
HOOKS = ("A", "B", "C")
FORMATS = {"QR": "Quanto resta", "SM": "Su 1.000", "CR": "Chi ha ragione?"}
NICHES = {
    "soldi_lavoro": "Soldi e lavoro in Italia",
    "statistica_sociale": "Statistica sociale",
    "dilemmi_soldi": "Dilemmi di soldi",
    "ai_tool": "IA e lavoro",  # riserva: vedi pipelines/next_tests.py
}
MONTHS = "gennaio febbraio marzo aprile maggio giugno luglio agosto settembre ottobre novembre dicembre".split()
WEEKDAYS = ("lunedì", "martedì", "mercoledì", "giovedì", "venerdì", "sabato", "domenica")


class Paths:
    """Tutti i percorsi del progetto. I test puntano a una copia con set_root()."""

    def __init__(self, root: Path):
        root = Path(root)
        self.root = root
        self.growth = root / "growth"
        self.pipelines = root / "pipelines"
        self.thresholds = self.growth / "thresholds.json"
        self.goals = self.growth / "goals.md"
        self.intel = self.growth / "market_intel"
        self.scripts = self.growth / "scripts"
        self.backlog = self.scripts / "backlog.json"
        self.voice = self.scripts / "vo"
        self.calendar = self.growth / "calendar"
        self.registry = self.growth / "experiments" / "registry.json"
        self.reports = self.growth / "experiments" / "reports"
        self.mock_reports = self.growth / "experiments" / "mock"
        self.analytics = self.growth / "analytics"
        self.metrics_real = self.analytics / "data" / "metrics.json"
        self.metrics_mock = self.analytics / "mock" / "metrics_MOCK_ONLY.csv"
        self.media = self.growth / "media_ready"
        self.comment_ideas = self.intel / "comment_ideas.json"
        self.rules = self.pipelines / "diagnostic_rules.json"
        self.rules_extra = self.pipelines / "diagnostic_rules_extra.json"
        self.state = self.pipelines / "state"
        self.queue = self.state / "queue.json"
        self.env = root / ".env"


P = Paths(Path(os.environ.get("GROWTH_ROOT", REPO_ROOT)))


def set_root(root) -> None:
    global P
    P = Paths(Path(root))


def need_libraries() -> None:
    """Al posto di una pagina di errori, il comando da lanciare."""
    missing = [name for name, module in (("Pillow", "PIL"), ("numpy", "numpy")) if find_spec(module) is None]
    if missing:
        raise SystemExit(f"Mancano le librerie per i video ({', '.join(missing)}): pip install -r pipelines/requirements.txt")


# --- file ---------------------------------------------------------------

def read_json(path):
    path = Path(path)
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise ValueError(f"{path}: JSON non valido, riga {exc.lineno}: {exc.msg}") from exc


def write_text(path, text: str) -> None:
    """Scrive in modo atomico: un crash a metà non lascia file troncati."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=path.parent, prefix=f".{path.name}.")
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(text)
        os.chmod(tmp, 0o644)
        os.replace(tmp, path)
    except BaseException:
        if os.path.exists(tmp):
            os.unlink(tmp)
        raise


def write_json(path, obj) -> None:
    write_text(path, json.dumps(obj, ensure_ascii=False, indent=2) + "\n")


def rel(path) -> str:
    try:
        return Path(path).resolve().relative_to(P.root.resolve()).as_posix()
    except ValueError:
        return str(path)


def load_env() -> None:
    """Legge .env nella radice (mai nel repo). Le variabili già impostate vincono."""
    if not P.env.exists():
        return
    for line in P.env.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        value = value.strip()
        value = value[1:-1] if value[:1] in "'\"" and value[-1:] == value[:1] and len(value) > 1 else value.split(" #")[0].strip()
        if value:
            os.environ.setdefault(key.strip(), value)


YES, NO = ("true", "1", "si", "sì", "yes", "on"), ("false", "0", "no", "off")


def env_flag(name: str, default: bool) -> bool:
    """Un interruttore del .env. Scritto male ferma tutto: un refuso in DRY_RUN non deve accendere la pubblicazione."""
    value = os.environ.get(name, "").strip().lower()
    if value and value not in YES + NO:
        raise SystemExit(f"{name}={value}: usare true oppure false")
    return value in YES if value else default


# --- caricamento contenuti ----------------------------------------------

SCRIPT_ID = re.compile(r"^(QR|SM|CR)-\d{3}T?$")


def load_scripts() -> dict:
    scripts = {}
    for path in sorted(P.scripts.glob("*.json")):
        if SCRIPT_ID.match(path.stem):
            scripts[path.stem] = read_json(path)
    return scripts


def load_backlog() -> dict:
    return {t["id"]: t for t in read_json(P.backlog)["topics"]} if P.backlog.exists() else {}


def content_info(ident: str, scripts: dict, backlog: dict) -> dict:
    """Che cosa si sa di un contenuto: lo script, più quello che resta scritto solo nel catalogo, per esempio che è nato da un commento."""
    return {**backlog.get(ident, {}), **scripts.get(ident, {})}


def load_thresholds() -> dict:
    return read_json(P.thresholds)


def queue_items() -> list:
    """I post in coda, letti dal file: non serve niente di quello che serve a fare i video."""
    return list(read_json(P.queue)["items"].values()) if P.queue.exists() else []


def calendar_files() -> list:
    return sorted(P.calendar.glob("[0-9][0-9][0-9][0-9]-[0-9][0-9].json"))


def calendar_days() -> list:
    """Tutte le giornate in calendario, in ordine."""
    return [day for path in calendar_files() for day in read_json(path)["days"]]


def day_one() -> str:
    """Il giorno 1 del piano: il primo in calendario, oppure l'inizio dell'obiettivo se un calendario non c'è ancora."""
    return next((day["date"] for path in calendar_files() for day in read_json(path)["days"]), None) or load_thresholds()["window"]["start"]


def on_air() -> tuple:
    """Le piattaforme su cui si esce adesso. Quelle in pausa stanno in calendar/plan.json, con il motivo: il calendario le tiene, la coda no."""
    plan = P.calendar / "plan.json"
    paused = read_json(plan).get("paused", {}) if plan.exists() else {}
    return tuple(p for p in PLATFORMS if p not in paused)


def iter_posts(calendar: dict):
    """Ogni post previsto dal calendario sulle piattaforme attive: (giorno, slot, piattaforma, post)."""
    live = on_air()
    for day in calendar["days"]:
        for slot in day["slots"]:
            if slot["status"] in ("CONDITIONAL", "TO_PLAN"):
                continue
            for platform, post in slot["posts"].items():
                if platform in live:
                    yield day, slot, platform, post


def tests_by_content() -> dict:
    """{contenuto: prova in corso nella settimana in cui il calendario lo fa uscire}."""
    tests = {t["id"]: t for t in read_json(P.registry)["tests"]}
    return {slot["content_id"]: tests[slot["test_id"]] for day in calendar_days() for slot in day["slots"] if slot.get("test_id") in tests}


def post_id(day: str, platform: str, content_id: str, hook: str) -> str:
    return f"{day}_{platform}_{content_id}_{hook}"


def pauses(voice: str) -> tuple:
    """(pause lunghe, pause brevi) dentro una frase: la punteggiatura finale non conta."""
    return tuple(len(re.findall(rf"[{marks}](?=[»\s]*\s\S)", voice)) for marks in (".?!", ",;:"))


def beat_seconds(role: str, voice: str) -> float:
    """Durata prevista di una parte: sillabe e pause della frase, più il respiro e il tempo di lettura che aggiunge il montaggio.
    I coefficienti li misura tools/calibrate.py sulla voce in uso; nel video la durata vera la dà l'audio."""
    stops, commas = pauses(voice)
    speech = syllables(voice) * ESTIMATE["syllable_s"] + stops * ESTIMATE["stop_s"] + commas * ESTIMATE["comma_s"]
    return round(max(speech + RHYTHM["gap_s"] + RHYTHM["hold_s"].get(role, 0.0), RHYTHM["min_beat_s"].get(role, 1.0)), 2)


AFTER_BODY = ("payoff", "cta")  # la risposta, poi la domanda a chi guarda


def parts(script: dict) -> list:
    """Tutto quello che si sente dopo l'apertura, in ordine: ogni parte con il suo role."""
    return [dict(b) for b in script["body"]] + [dict(script[role], role=role) for role in AFTER_BODY if role in script]


def timeline(script: dict, hook: str) -> list:
    """Hook scelto e tutte le altre parti, con i secondi previsti di inizio e fine."""
    out, t = [dict(script["hooks"][hook], role="hook"), *parts(script)], 0.0
    for i, part in enumerate(out):
        part["index"] = i
        part["start"] = round(t, 3)
        t += beat_seconds(part["role"], part["voice"])
        part["end"] = round(t, 3)
    return out


def duration(script: dict, hook: str = "A") -> float:
    return timeline(script, hook)[-1]["end"]


def beat_at(script: dict, hook: str, second: float, total: float | None = None) -> dict:
    """Beat in onda al secondo dato. Se il video finale dura diversamente
    dallo script (voce registrata più lenta), il secondo viene riscalato."""
    tl = timeline(script, hook)
    if total and total > 0:
        second = second * tl[-1]["end"] / total
    for part in tl:
        if second < part["end"]:
            return part
    return tl[-1]


# --- date ----------------------------------------------------------------

def now() -> datetime:
    """Ora italiana. GROWTH_NOW la fissa (test e simulazioni)."""
    fixed = os.environ.get("GROWTH_NOW")
    if fixed:
        return parse_dt(fixed)
    return datetime.now(TZ).replace(microsecond=0)


def parse_dt(text: str) -> datetime:
    dt = datetime.fromisoformat(text.strip().replace("Z", "+00:00"))
    return dt.replace(tzinfo=TZ) if dt.tzinfo is None else dt.astimezone(TZ)


def parse_day(text: str) -> date:
    return date.fromisoformat(text)


def day_arg(text: str) -> str:
    """Un giorno scritto sulla riga di comando: AAAA-MM-GG, «oggi» o «domani»."""
    ahead = {"oggi": 0, "domani": 1}.get(text)
    try:
        return (parse_day(text) if ahead is None else now().date() + timedelta(days=ahead)).isoformat()
    except ValueError:
        raise argparse.ArgumentTypeError(f"«{text}» non è un giorno: serve AAAA-MM-GG, oppure oggi o domani") from None


def day_range(start: date, days: int):
    return [start + timedelta(days=i) for i in range(days)]


def utc_iso(dt: datetime) -> str:
    return dt.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


# --- numeri e italiano ----------------------------------------------------

def num_it(value: float, decimals: int = 0) -> str:
    text = f"{value:,.{decimals}f}"
    return text.replace(",", "\0").replace(".", ",").replace("\0", ".")


def date_it(day: date, year: bool = False, prep: str = "") -> str:
    """«1° gennaio», con l'anno se serve. Con prep «il», «al» o «dal» mette la forma giusta: «l'8 gennaio», «all'11 gennaio»."""
    text = f"{day.day}{'°' * (day.day == 1)} {MONTHS[day.month - 1]}" + (f" {day.year}" if year else "")
    return f"{prep.replace('il', 'l').replace('al', 'all')}'{text}" if prep and day.day in (8, 11) else f"{prep} {text}".strip()


def pct_it(fraction: float | None, decimals: int = 0) -> str:
    return "n.d." if fraction is None else f"{num_it(fraction * 100, decimals)}%"


NUMBER = re.compile(r"(?<![\w.,])(\d{1,3}(?:\.\d{3})+|\d+)(?:,(\d+))?")


def numbers_in(text: str) -> list:
    """Numeri scritti all'italiana: '8.065' -> 8065, '3,67' -> 3.67."""
    out = []
    for m in NUMBER.finditer(text):
        whole = m.group(1).replace(".", "")
        out.append(float(f"{whole}.{m.group(2)}") if m.group(2) else float(whole))
    return out


_UNITS = (
    "zero uno due tre quattro cinque sei sette otto nove dieci undici dodici tredici "
    "quattordici quindici sedici diciassette diciotto diciannove"
).split()
_TENS = {2: "venti", 3: "trenta", 4: "quaranta", 5: "cinquanta", 6: "sessanta", 7: "settanta", 8: "ottanta", 9: "novanta"}


def words_it(n: int) -> str:
    """Numero in lettere: serve a stimare quanto dura pronunciarlo."""
    if n < 0:
        return "meno " + words_it(-n)
    if n < 20:
        return _UNITS[n]
    if n < 100:
        tens, unit = divmod(n, 10)
        stem = _TENS[tens][:-1] if unit in (1, 8) else _TENS[tens]
        return stem + (_UNITS[unit] if unit else "")
    if n < 1000:
        hundreds, rest = divmod(n, 100)
        return ("" if hundreds == 1 else _UNITS[hundreds]) + "cento" + (words_it(rest) if rest else "")
    if n < 1_000_000:
        thousands, rest = divmod(n, 1000)
        return ("mille" if thousands == 1 else words_it(thousands) + "mila") + (words_it(rest) if rest else "")
    millions, rest = divmod(n, 1_000_000)
    head = "un milione" if millions == 1 else words_it(millions) + " milioni"
    return head + (" " + words_it(rest) if rest else "")


def spoken(text: str) -> str:
    """Testo come viene letto: numeri in lettere, % e € per esteso."""

    def expand(m):
        out = words_it(int(m.group(1).replace(".", "")))
        return out + (" virgola " + words_it(int(m.group(2))) if m.group(2) else "")

    text = re.sub(r"\bIVA\b", "Iva", text)  # tutta maiuscola la voce la compita: «i vu a»
    return NUMBER.sub(expand, text).replace("%", " per cento").replace("€", " euro")


_ACCENTS = str.maketrans("àèéìòóù", "aeeioou")


def syllables(text: str) -> int:
    """Sillabe stimate: un nucleo per ogni gruppo vocalico, dittonghi con i/u uniti."""
    total = 0
    for word in re.findall(r"[a-zàèéìòóù]+", spoken(text).lower()):
        word = word.replace("qu", "q").translate(_ACCENTS)
        count, prev = 0, ""
        for ch in word:
            if ch in "aeiou":
                if not (prev and prev in "aeiou" and (ch in "iu" or prev in "iu")):
                    count += 1
            prev = ch
        total += max(count, 1)
    return total


# --- calcoli verificabili dentro gli script ---------------------------------

def rata(capital: float, rate: float, years: float) -> float:
    """Rata mensile di un mutuo a tasso fisso (ammortamento alla francese)."""
    r, n = rate / 12, years * 12
    return capital * r / (1 - (1 + r) ** -n)


def residuo(capital: float, rate: float, years: float, months: float) -> float:
    """Debito che resta dopo un certo numero di rate."""
    r = rate / 12
    grown = (1 + r) ** months
    return capital * grown - rata(capital, rate, years) * (grown - 1) / r


def taeg(capital: float, fees: float, payment: float, months: float) -> float:
    """Costo annuo di un prestito, spese comprese: il tasso che pareggia quanto si incassa e quanto si restituisce."""
    low, high = 0.0, 1.0
    for _ in range(80):
        r = (low + high) / 2
        paid = sum(payment / (1 + r) ** n for n in range(1, int(months) + 1))
        low, high = (r, high) if paid > capital - fees else (low, r)
    return (1 + low) ** 12 - 1


def compleanno(n: float) -> float:
    """Probabilità che in n persone almeno due abbiano lo stesso compleanno."""
    p = 1.0
    for i in range(int(n)):
        p *= (365 - i) / 365
    return 1 - p


_BINARY = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.Pow: operator.pow,
}
_CALLS = {"round": round, "min": min, "max": max, "rata": rata, "residuo": residuo, "taeg": taeg, "compleanno": compleanno}


def safe_eval(expr: str) -> float:
    """Valuta un'espressione aritmetica scritta nei JSON, senza eval()."""

    def walk(node):
        if isinstance(node, ast.Expression):
            return walk(node.body)
        if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
            return node.value
        if isinstance(node, ast.BinOp) and type(node.op) in _BINARY:
            return _BINARY[type(node.op)](walk(node.left), walk(node.right))
        if isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.USub):
            return -walk(node.operand)
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id in _CALLS and not node.keywords:
            return _CALLS[node.func.id](*(walk(a) for a in node.args))
        raise ValueError(f"espressione non ammessa: {expr!r}")

    return walk(ast.parse(expr, mode="eval"))


# --- statistica minima ------------------------------------------------------

def median(values) -> float | None:
    data = sorted(v for v in values if v is not None and not math.isnan(v))
    if not data:
        return None
    mid = len(data) // 2
    return data[mid] if len(data) % 2 else (data[mid - 1] + data[mid]) / 2


# --- tabelle markdown -------------------------------------------------------

def md_table(headers, rows) -> str:
    def cell(value) -> str:
        return str(value).replace("|", "\\|").replace("\n", " ")

    lines = ["| " + " | ".join(headers) + " |", "|" + "---|" * len(headers)]
    lines += ["| " + " | ".join(cell(v) for v in row) + " |" for row in rows]
    return "\n".join(lines)


def replace_block(text: str, name: str, body: str) -> str:
    """Sostituisce il testo fra <!-- AUTO:name --> e <!-- /AUTO:name -->."""
    start, end = f"<!-- AUTO:{name} -->", f"<!-- /AUTO:{name} -->"
    if start not in text or end not in text:
        raise ValueError(f"marcatori AUTO:{name} non trovati")
    head, rest = text.split(start, 1)
    _, tail = rest.split(end, 1)
    return f"{head}{start}\n{body.strip()}\n{end}{tail}"
