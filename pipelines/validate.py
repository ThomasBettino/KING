"""Validazione prima della pubblicazione: script, numeri, testi per piattaforma, idoneità.

    python3 -m pipelines.validate              tutti gli script
    python3 -m pipelines.validate SM-001 CR-001
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from pipelines import common as c

DURATION_RANGE = {"QR": (18, 36), "SM": (18, 36), "CR": (18, 38)}
MAX_HOOK_S = 4.0  # poco più di dieci parole al passo della voce; a schermo le righe ci sono tutte entro 1,4 s
SPARE_S = 0.15  # quanto la voce vera può scostarsi dal previsto prima che valga la pena dirlo
MAX_SIDES = 12  # sillabe: di più, e «Metà e metà o in proporzione? Avete deciso.» non sta in un hook
MAX_STILL_S = 4.0  # oltre, il beat deve avere almeno due testi che entrano in tempi diversi
PAYOFF_RANGE = (0.50, 0.92)
TOPIC_MAX, STAKE_MAX, LABEL_MAX, WANTS_MAX, EXAMPLE_MAX = 58, 28, 22, 34, 44  # caratteri: oltre, a schermo diventano piccoli
POLL_MAX, CHOICE_MAX = 60, 22
MAX_FIGURES = {"beat": 2, "video": 8}  # cifre diverse da ricordare, anni esclusi: di più, e si perde il filo
VAGUE = ("cosa", "cose", "euro", "puntini", "puntino", "quanto", "soldi")  # detti in ogni video: non dicono di che cosa parla questo
GENERIC = {"cosa", "cose", "euro", "punti", "quant", "soldi", "quale", "quell", "quest", "secon", "megli", "oggi", "ogni", "sono", "come", "dove", "perch", "ragio", "tutti", "tutto", "altri", "altra", "anche", "della", "delle", "dello", "degli", "nella", "nelle", "dopo", "prima", "ancor", "paghi", "paga", "fare", "vuole"}  # inizi di parole che stanno bene con qualunque tema

SLOW_OPENERS = re.compile(
    r"^\W*(ciao|salve|buongiorno|ehi|ragazzi|oggi (parliamo|vediamo|ti)|in questo video|benvenut|eccoci|allora|sapevi che|lo sapevi)", re.I
)
ENGAGEMENT_BAIT = re.compile(
    r"\b(tagga\w*|metti (un )?(like|mi piace|cuore)|lascia (un )?(like|mi piace|cuore)|doppio tap|"
    r"commenta (con|s[iì]\b|«|\"|qui)|scriv(i|ete|imi|imelo|ilo) (un |una |solo |con )?(s[iì]\b|no\b|«|\"|[ab]\b|\d|cuore|emoji|parola)|"  # chiedere una parola precisa; «scrivilo nei commenti» dopo una domanda vera va bene
    r"condividi\w*|manda(lo|la|telo)? a |"
    r"segui(mi|ci)\b|salva (il|questo) (video|post))",
    re.I,
)
GAMBLING = re.compile(r"\b(lotteri\w*|gratta e vinci|scommess\w*|casin[oò]|slot machine|jackpot|superenalotto|bookmaker)\b", re.I)
ADVICE = re.compile(
    r"\b(ti conviene investire|investi (in|ora|subito)|compra (azioni|etf|bitcoin|cripto)|rendiment\w+ (garantit|sicur)\w+|guadagn\w+ (facile|garantit\w+|sicur\w+))",
    re.I,
)
QUOTED = re.compile(r"«[^»]+»")
DAY_BOUND = re.compile(  # il calendario può spostarsi: vero il 5 gennaio, falso il 16
    r"\b(dopo)?domani\b|\bieri\b|\bsta(sera|notte|mattina)\b|\bda oggi\b|\bquest[ao] (settimana|mese)\b|\b(settimana|mese) prossim[ao]\b|"
    r"\b(il mese|l'anno|la settimana) (è|sta) (appena|per)\b|\boggi (parte|partono|inizia\w*|cominci\w*|scad\w*|esc\w+|fini\w+|entra\w*)\b",
    re.I,
)
HOMEWORK = re.compile(r"(?<!\bla )(?<!\buna )\b(calcola(te)?|moltiplica(te)?|somma(te)?|fa(i|te) (così|la somma|i conti|il conto))\b", re.I)  # chi guarda commenta, non fa i compiti
SECOND_PERSON = re.compile(r"\b(tu|te|ti|tuo|tua|tuoi|tue|hai|sei|paghi|devi|puoi|vuoi|pensi|scopri|trovi|restituisci|dividi|prendi|dividete|voi)\b", re.I)

LIMITS = {
    "tiktok": {"caption": 2200, "caption_visible": 150, "hashtags": 5},
    "instagram": {"caption": 2200, "first_line": 125, "hashtags": 5},
    "youtube": {"title": 100, "title_mobile": 70, "description": 5000, "tags_total": 500},
}


@dataclass
class Report:
    errors: list = field(default_factory=list)
    warnings: list = field(default_factory=list)
    pending_facts: list = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return not self.errors

    def error(self, text):
        self.errors.append(text)

    def warn(self, text):
        self.warnings.append(text)


def _lines(part) -> list:
    screen = part.get("screen", [])
    return [screen] if isinstance(screen, str) else list(screen)


def _catalog(name: str) -> set:
    return {p["id"] for p in c.read_json(c.P.intel / name)["patterns"]}


def script_platforms(script: dict) -> list:
    """Piattaforme su cui lo script può uscire."""
    allowed = script.get("only_platforms") or list(c.PLATFORMS)
    return [p for p in allowed if p not in (script.get("blocked_platforms") or [])]


# --- struttura e ritmo ------------------------------------------------------

def _check_hooks(script, rep):
    hooks = script["hooks"]
    if sorted(hooks) != ["A", "B", "C"]:
        rep.error("servono esattamente gli hook A, B e C")
        return
    patterns = _catalog("hook_patterns.json")
    voices = {h["voice"].strip().lower() for h in hooks.values()}
    if len(voices) < 3:
        rep.error("due hook hanno la stessa frase")
    if len({h["pattern"] for h in hooks.values()}) < 3:
        rep.error("due hook usano lo stesso pattern: il test A/B non direbbe quale leva funziona")
    for key, hook in hooks.items():
        words = len(hook["voice"].split())
        if hook["pattern"] not in patterns:
            rep.error(f"hook {key}: pattern {hook['pattern']} non è nel catalogo")
        if words > 12:
            rep.error(f"hook {key}: {words} parole, massimo 12")
        length = c.beat_seconds("hook", hook["voice"])
        if length > MAX_HOOK_S:
            rep.error(f"hook {key}: {c.num_it(length, 1)} s, massimo {c.num_it(MAX_HOOK_S, 1)}: accorciare la frase")
        if SLOW_OPENERS.search(hook["voice"]):
            rep.error(f"hook {key}: apertura lenta («{hook['voice'][:30]}»)")
        if not (c.numbers_in(hook["voice"]) or "?" in hook["voice"] or SECOND_PERSON.search(hook["voice"]) or QUOTED.search(hook["voice"])):
            rep.error(f"hook {key}: manca un numero, una domanda, la seconda persona o una battuta fra «»")
        if not _lines(hook):
            rep.error(f"hook {key}: nessun testo a schermo, senza audio non si capisce")


ONLY_IN = {"SMENTITA": "SM", "CONTO_IN_CORSO": "QR", "CONFLITTO_DIRETTO": "CR"}  # aperture con un'immagine tutta loro (scenes.py)


def _check_pictures(script, rep):
    """Nelle aperture con un'immagine tutta loro il testo deve contenere ciò che si vede."""
    drops = [-b["amount"] for b in script["body"] if b["role"] == "drop" and b.get("amount", 0) < 0]
    for key, hook in script["hooks"].items():
        only = ONLY_IN.get(hook["pattern"], script["format"])
        if only != script["format"]:
            rep.error(f"hook {key}: {hook['pattern']} esiste solo nel format {only}")
        elif hook["pattern"] == "SMENTITA" and not (QUOTED.fullmatch(_lines(hook)[0]) and len(_lines(hook)) == 2):
            rep.error(f"hook {key}: la prima riga a schermo è la frase fatta fra «», la seconda la smentita")
        elif hook["pattern"] == "CONTO_IN_CORSO":
            said = [n for n in c.numbers_in(hook["voice"]) if n in drops]
            if not said or len(said) == len(drops):
                rep.error(f"hook {key}: servono uno o più cali veri del conto, mai tutti: si vedrebbe il finale")
        elif hook["pattern"] == "CONFLITTO_DIRETTO" and not (len(QUOTED.findall(hook["voice"])) == 2 and not QUOTED.sub("", hook["voice"]).strip()):
            rep.error(f"hook {key}: servono due battute fra «», prima quella di {script['cast']['a']['name']}, e nessun narratore")


def _check_pacing(script, rep):
    low, high = DURATION_RANGE[script["format"]]
    for key in c.HOOKS:
        tl = c.timeline(script, key)
        total = tl[-1]["end"]
        if not low <= total <= high:
            rep.error(f"durata con hook {key}: {total:.1f} s, fuori da {low}-{high}")
        payoff = next(p for p in tl if p["role"] == "payoff")
        where = payoff["start"] / total
        if not PAYOFF_RANGE[0] <= where <= PAYOFF_RANGE[1]:
            rep.error(f"payoff al {where:.0%} con hook {key}: deve stare fra {PAYOFF_RANGE[0]:.0%} e {PAYOFF_RANGE[1]:.0%}")
    for part in c.timeline(script, "A") + [dict(script["hooks"][h], role="hook") for h in "BC"]:
        length = c.beat_seconds(part["role"], part["voice"])
        if length > MAX_STILL_S and len(_lines(part)) < 2:
            rep.error(f"{part['role']}: {c.num_it(length, 1)} s senza cambi a schermo, massimo {MAX_STILL_S:g}")
        for line in _lines(part):
            if len(line) > 48:
                rep.warn(f"{part['role']}: riga a schermo lunga ({len(line)} caratteri): «{line}»")


def _heard(word: str, *voices) -> bool:
    """Una parola di voices comincia con word, senza badare a maiuscole e accenti."""
    plain = lambda text: text.lower().translate(str.maketrans("àèéìòóù", "aeeioou"))
    return bool(re.search(rf"\b{re.escape(plain(word))}", plain(" ".join(voices))))


def _stems(text: str) -> set:
    """Le parole che contano, ridotte all'inizio: «prezzo» e «prezzi» sono la stessa."""
    text = text.lower().translate(str.maketrans("àèéìòóù", "aeeioou"))
    return {w[:5] for w in re.findall(r"[a-z]{4,}", text)} - GENERIC


def _check_clear(script, rep):
    """Chi vede il video una volta sola, con qualunque apertura, sente di che cosa si parla e perché la cifra cambia.

    Le due parole le dichiara chi scrive, in clear: qui si controlla che la voce le dica in tempo. I sottotitoli seguono la voce."""
    clear, body = script["clear"], script["body"]
    needed = ("about",) if script["format"] == "CR" else ("about", "why")
    for key in needed:
        if len(clear.get(key, "")) < 3 or clear[key].lower() in VAGUE:
            rep.error(f"clear.{key}: serve una parola precisa, non «{clear.get(key, '')}»")
            return
    for key, hook in script["hooks"].items():
        if not _heard(clear["about"], hook["voice"], body[0]["voice"]):
            rep.error(f"hook {key}: nelle prime due frasi non si sente «{clear['about']}», chi arriva adesso non sa di che cosa si parla")
    if "why" in needed:
        first = next((n for n, b in enumerate(body) if b["role"] in ("drop", "stage")), len(body) - 1)
        if not _heard(clear["why"], *(b["voice"] for b in body[: first + 1])):
            rep.error(f"la cifra cambia e nessuno dice perché: «{clear['why']}» va detto entro il primo calo")


def _check_explained(script, rep):
    """In ogni momento si sa di che cosa si parla: topic è la domanda del video, sempre a schermo.

    Troppe cifre fanno perdere il filo, e a chi guarda non si danno compiti: niente «calcola», niente «fai la somma»."""
    topic = script["topic"]
    if not topic.endswith("?") or len(topic) > TOPIC_MAX:
        rep.error(f"topic: serve la domanda del video, con il punto interrogativo e al massimo {TOPIC_MAX} caratteri: «{topic}»")
    name, longest = ("stake", STAKE_MAX) if script["format"] == "CR" else ("data.label", LABEL_MAX)
    text = script.get("stake", "") if name == "stake" else script["data"].get("label", "")
    if script["format"] != "SM" and not 1 <= len(text) <= longest:
        rep.error(f"{name}: serve, al massimo {longest} caratteri: " + ("che cosa c'è in ballo, resta fra le due persone" if name == "stake" else "che cosa conta il numero grande"))
    for side, person in script.get("cast", {}).items():
        if not 1 <= len(person.get("wants", "")) <= WANTS_MAX:
            rep.error(f"cast.{side}.wants: serve che cosa vuole {person['name']}, al massimo {WANTS_MAX} caratteri: nel finale chi guarda sceglie fra le due posizioni")
        if person.get("age", "anziano") != "anziano":
            rep.error(f"cast.{side}.age: si scrive «anziano» oppure si toglie, «{person['age']}» non cambia né faccia né voce")
    said = {}
    for part in [*script["hooks"].values(), *c.parts(script)]:
        for text in [part["voice"], *_lines(part)]:
            if HOMEWORK.search(text):
                rep.error(f"compito a chi guarda, «{HOMEWORK.search(text).group(0)}»: si racconta il caso e si chiede un parere, il conto lo facciamo noi")
        figures = {n for n in c.numbers_in(NOT_FIGURES.sub("", part["voice"])) if n > 12 and not 1900 <= n <= 2100}
        if len(figures) > MAX_FIGURES["beat"]:
            rep.error(f"{len(figures)} cifre in una frase, massimo {MAX_FIGURES['beat']}: «{part['voice'][:60]}»")
        said.update(dict.fromkeys(figures))
    if len(said) > MAX_FIGURES["video"]:
        rep.error(f"{len(said)} cifre diverse dette a voce, massimo {MAX_FIGURES['video']}: chi ascolta perde il filo")


def _check_ending(script, rep):
    if not script["payoff"].get("voice"):
        rep.error("manca il payoff")
    cta = script["cta"]
    question, _, after = cta["voice"].rpartition("?")
    if not question:
        rep.error("la CTA non fa una domanda")
    elif len(question.split()) < 5 or not _stems(question) & _stems(" ".join([script["topic"], *(p["voice"] for p in [*script["hooks"].values(), *c.parts(script)[:-1]])])):
        rep.error(f"la domanda finale non si capisce da sola: «{question}?» deve nominare ciò di cui parla il video, con il confronto o le due posizioni")
    if not _heard("commenti", after):
        rep.error("la CTA non dice dove rispondere: «Scrivilo nei commenti.»")
    if script["format"] == "CR":
        if not _heard("chi ha ragione", question):
            rep.error("la CTA dei dilemmi chiede «Chi ha ragione, …?», con i nomi dei due")
        elif not all(_stems(person["name"]) & _stems(question) for person in script["cast"].values()):
            rep.error("la CTA non nomina tutti e due: a schermo si accende chi viene nominato")
    elif not 8 <= len(cta.get("example", "")) <= EXAMPLE_MAX:
        rep.error(f"cta.example: serve un commento d'esempio, da 8 a {EXAMPLE_MAX} caratteri: si vede a schermo e fa capire che cosa scrivere")
    poll = script["poll"]
    if not poll["question"].endswith("?") or len(poll["question"].split()) < 5 or len(poll["question"]) > POLL_MAX:
        rep.error(f"poll.question: chi guarda la storia non ha visto il video, serve una domanda intera fino a {POLL_MAX} caratteri: «{poll['question']}»")
    if poll["a"] == poll["b"] or not all(1 <= len(poll[side]) <= CHOICE_MAX for side in ("a", "b")):
        rep.error(f"poll: servono due risposte diverse, al massimo {CHOICE_MAX} caratteri l'una")
    if not script.get("loop"):
        rep.warn("nessuna nota di loop: l'ultimo fotogramma deve riportare al primo")
    trigger = script.get("comment_trigger", {})
    if trigger.get("pattern") not in _catalog("comment_triggers.json"):
        rep.error(f"trigger di commento {trigger.get('pattern')} non è nel catalogo")
    if not trigger.get("pinned"):
        rep.error("manca il commento da fissare")
    share = script.get("share_trigger", {})
    if not (share.get("send_to") and share.get("why")):
        rep.error("manca il motivo di condivisione: shares_per_reach è la metrica del kill switch")


def structure_problems(script: dict) -> list:
    """Parti di troppo, mancanti o fuori tempo rispetto all'ossatura del format in growth/library/structures.json."""
    shape = c.read_json(c.P.growth / "library" / "structures.json")["formats"][script["format"]]["beats"]
    parts = [("hook", h) for h in script["hooks"].values()] + [(b["role"], b) for b in c.parts(script)]
    out = [f"{role}: parte che il format non prevede" for role, _ in parts if role not in {b["role"] for b in shape}]
    started = all("remain" in h for h in script["hooks"].values())  # il primo passaggio è già nell'apertura
    for beat in shape:
        mine, (low, high) = [p for role, p in parts if role == beat["role"]], beat["times"]
        low -= started and beat["role"] == "stage"
        if beat["role"] != "hook" and not low <= len(mine) <= high:
            out.append(f"{beat['role']}: {len(mine)} volte, ne servono da {low} a {high}")
        for part in mine:
            length = round(c.beat_seconds(beat["role"], part["voice"]), 1)
            if not beat["seconds"][0] <= length <= beat["seconds"][1]:
                out.append(f"{beat['role']}: {c.num_it(length, 1)} s, il format ne prevede da {c.num_it(beat['seconds'][0], 1)} a {c.num_it(beat['seconds'][1], 1)} («{part['voice'][:40]}»)")
    return out


def test_problems(script: dict, hook: str, rule: dict, beats: list | None = None) -> list:
    """Perché un video non applica la modifica in prova: rule è il campo del registro che la descrive.

    Senza beats valgono i tempi previsti dal testo, con beats quelli del video montato, con un po' di tolleranza."""
    spare, out = SPARE_S if beats else 0.0, []
    beats, name = beats or c.timeline(script, hook), rule.get("part")
    mine, total = [b for b in beats if b["role"] == name], beats[-1]["end"]
    low, high = rule.get("times", (0, len(mine)))
    if not low <= len(mine) <= high:
        out.append(f"{name}: {len(mine)} volte, ne servono da {low} a {high}")
    longest = max((b["end"] - b["start"] for b in mine), default=0)
    if longest > rule.get("max_seconds", longest) + spare:
        out.append(f"{name}: dura {c.num_it(longest, 1)} s, massimo {c.num_it(rule['max_seconds'], 1)}")
    if "starts" in rule and mine and not rule["starts"][0] - 2 * spare <= mine[0]["start"] <= rule["starts"][1] + 2 * spare:
        out.append(f"{name}: comincia al secondo {c.num_it(mine[0]['start'], 1)}, serve fra {rule['starts'][0]} e {rule['starts'][1]}")
    if "video_seconds" in rule and not rule["video_seconds"][0] - 2 * spare <= total <= rule["video_seconds"][1] + 2 * spare:
        out.append(f"dura {c.num_it(total, 1)} s, serve fra {rule['video_seconds'][0]} e {rule['video_seconds'][1]}")
    amounts = [abs(b["amount"]) for b in script["body"] if b["role"] == "drop"] if rule.get("largest_first") else []
    if amounts != sorted(amounts, reverse=True):
        out.append("i cali non vanno dal più grande al più piccolo")
    if rule.get("moving_hook") and "remain" not in script["hooks"][hook]:
        out.append(f"hook {hook}: i puntini non si spengono già nell'apertura")
    if rule.get("comment_trigger", script["comment_trigger"]["pattern"]) != script["comment_trigger"]["pattern"]:
        out.append(f"la domanda è di tipo {script['comment_trigger']['pattern']}, serve {rule['comment_trigger']}")
    if rule.get("quoted_payoff") and not QUOTED.search(script["payoff"]["voice"]):
        out.append("nel payoff manca la frase da dire, fra «»")
    return out


def off_test(script: dict, test: dict | None) -> list:
    """Avvisi per uno script che non applica la prova della settimana in cui esce."""
    found = [text for hook in c.HOOKS for text in test_problems(script, hook, test["rule"])] if test and "rule" in test else []
    return [f"prova {test['id']} non applicata: {text}" for text in dict.fromkeys(found)]


# --- numeri -----------------------------------------------------------------

def _check_math(script, rep) -> set:
    """Ricalcola ogni numero e restituisce quelli che lo script può usare."""
    data = script["data"]
    known = {float(n) for n in data.get("premises", [])}
    for check in data.get("checks", []):
        try:
            value = c.safe_eval(check["expr"])
        except (ValueError, ZeroDivisionError, SyntaxError) as exc:
            rep.error(f"calcolo «{check['label']}»: {exc}")
            continue
        if abs(value - check["equals"]) > check.get("tol", 0.5):
            rep.error(f"calcolo «{check['label']}»: {check['expr']} fa {value:.2f}, nello script c'è {check['equals']}")
        known.add(float(check["equals"]))

    if script["format"] == "QR":
        value = data["start"]
        known.add(float(value))
        drops = [b for b in script["body"] if b["role"] == "drop"]
        if len(drops) < 2:
            rep.error("servono almeno 2 cali del contatore")
        for beat in drops:
            if beat.get("amount", 0) >= 0:
                rep.error(f"calo «{beat.get('label')}» senza importo negativo")
                continue
            value += beat["amount"]
            known.update((float(value), float(-beat["amount"])))
        if value != data["end"]:
            rep.error(f"il contatore arriva a {value}, lo script dichiara {data['end']}")
    elif script["format"] == "SM":
        value, up = data["start"], data["direction"] == "up"
        known.add(float(value))
        first = next((b["remain"] for b in script["body"] if b.get("remain") is not None), value)
        for key, hook in script["hooks"].items():  # con remain i puntini cambiano già durante l'hook
            if not min(value, first) <= hook.get("remain", value) <= max(value, first):
                rep.error(f"hook {key}: puntini a {hook['remain']}, devono stare fra {value} e {first}")
        for beat in script["body"]:
            remain = beat.get("remain")
            if remain is None or not 0 <= remain <= 1000:
                rep.error(f"beat «{beat['voice'][:30]}»: puntini accesi mancanti o fuori scala")
                continue
            if (remain < value) if up else (remain > value):
                rep.error(f"i puntini cambiano verso: da {value} a {remain}")
            value = remain
            known.add(float(remain))
        if value != data["end"]:
            rep.error(f"i puntini finiscono a {value}, lo script dichiara {data['end']}")
    return known


NOT_FIGURES = re.compile(  # riferimenti di legge e testate con un numero nel nome: «art. 930», «Il Sole 24 Ore»
    r"\b(art\.?|articolo|d\.\s?lgs\.?|dpr|legge|l\.)\s*(n\.\s*)?\d[\w./-]*|\b(sole 24 ore|rai ?news ?24|tg ?24|tgcom ?24)\b", re.I
)


def _check_numbers(script, known, rep):
    """Ogni cifra detta, scritta a schermo o nelle didascalie deve avere un'origine."""
    texts = []
    for hook in script["hooks"].values():
        texts += [hook["voice"], *_lines(hook)]
    for part in c.parts(script):
        texts += [part["voice"], part.get("label", ""), part.get("example", ""), *_lines(part)]
    texts += [script["topic"], script.get("stake", ""), *(person.get("wants", "") for person in script.get("cast", {}).values()), *script["poll"].values()]
    for fact in script["facts"]:
        known.update(c.numbers_in(fact["claim"]))
    trigger = script["comment_trigger"]
    texts += [trigger["pinned"], trigger.get("pinned_instagram", "")]
    for copy in script["platforms"].values():
        texts += [copy.get("caption", ""), copy.get("title", "")]
    for text in texts:
        for number in c.numbers_in(NOT_FIGURES.sub("", text)):
            if number <= 12 or 1900 <= number <= 2100:
                continue
            if not any(abs(number - k) < 0.01 for k in known):
                rep.error(f"numero senza origine: {c.num_it(number, 0 if number.is_integer() else 2)} in «{text[:60]}»")


REPLY_MAX = 200  # caratteri: una risposta che si legge senza aprirla
LINK = re.compile(r"https?://|www\.|\b[\w-]+\.(com|it|net|org|me)\b|[@#]\w", re.I)


def reply_problem(text: str, known: set) -> str:
    """Perché una risposta a un commento non può uscire. Vuoto se va bene."""
    if not 8 <= len(text) <= REPLY_MAX:
        return f"{len(text)} caratteri, massimo {REPLY_MAX}"
    if LINK.search(text):
        return "contiene un link, una menzione o un hashtag"
    if ENGAGEMENT_BAIT.search(text) or ADVICE.search(text):
        return "chiede interazioni o promette guadagni"
    for number in c.numbers_in(NOT_FIGURES.sub("", text)):
        if number > 12 and number not in (100, 1000) and not 1900 <= number <= 2100 and not any(abs(number - k) < 0.01 for k in known):
            return f"numero senza origine: {c.num_it(number, 0 if number.is_integer() else 2)}"
    return ""


def known_numbers(script: dict) -> set:
    """Tutte le cifre che lo script può usare: premesse, calcoli, contatori, fonti."""
    known = _check_math(script, Report())
    for fact in script["facts"]:
        known.update(c.numbers_in(fact["claim"]))
    return known


def _check_replies(script, known, rep):
    """Le risposte pronte ai commenti seguono le stesse regole del video."""
    bank = script.get("replies")
    if not bank:
        rep.warn("nessuna risposta pronta ai commenti")
        return
    for rule in bank["when"]:
        try:
            re.compile(rule["match"].replace("{N}", r"(?P<n>\d+)"))
            if "calc" in rule:
                for bound in (rule["min"], rule["max"]):
                    c.safe_eval(re.sub(r"\bN\b", str(bound), rule["calc"]))
        except (re.error, KeyError, ValueError, ZeroDivisionError, SyntaxError) as exc:
            rep.error(f"risposta «{rule.get('about')}»: regola non valida ({exc})")
        if "{r}" in " ".join(rule["say"]) and "calc" not in rule:
            rep.error(f"risposta «{rule['about']}»: usa {{r}} senza il calcolo")
    for text in [bank["source"], *bank["open"], *(say for rule in bank["when"] for say in rule["say"])]:
        problem = reply_problem(text, known)
        if problem:
            rep.error(f"risposta «{text[:50]}»: {problem}")
    if any("?" not in text for text in bank["open"]):
        rep.error("le risposte aperte devono finire con una domanda")
    if script["format"] == "CR":
        names = [bank.get("sides", {}).get(side, "") for side in "ab"]
        if not all(1 <= len(name.split()) <= 4 for name in names) or sum(map(c.syllables, names)) > MAX_SIDES:
            rep.error(f"sides «{names[0]}» e «{names[1]}»: da una a quattro parole, al massimo {MAX_SIDES} sillabe in due: finiscono nell'hook del video che conta i commenti")


def _check_spoiler(script, rep):
    """La cifra finale non può comparire nell'hook, nelle didascalie o nel sondaggio, che esce prima del Reel."""
    end = script["data"].get("end")
    if not end or end <= 12:
        return
    early = [(f"hook {k}", " ".join([h["voice"], *_lines(h)])) for k, h in script["hooks"].items()]
    early += [(f"didascalia {p}", x.get("caption", "") + " " + x.get("title", "")) for p, x in script["platforms"].items()]
    early.append(("sondaggio della storia", " ".join(script["poll"].values())))
    for where, text in early:
        if float(end) in c.numbers_in(text):
            rep.error(f"{where}: svela il numero del payoff ({c.num_it(end)})")


# --- fonti e regole -----------------------------------------------------------

def _check_facts(script, rep):
    for fact in script["facts"]:
        missing = [k for k in ("claim", "source", "url", "as_of", "confidence") if not fact.get(k)]
        if missing:
            rep.error(f"fatto incompleto, manca {', '.join(missing)}: {fact.get('claim', '?')[:50]}")
        elif fact["confidence"] == "bassa":
            rep.error(f"fatto a bassa affidabilità, non pubblicabile: {fact['claim'][:60]}")
        if fact.get("recheck"):
            rep.pending_facts.append(fact)
    if not script["facts"] and not script.get("scenario"):
        rep.error("nessuna fonte: serve almeno un fatto con link, oppure scenario dichiarato")
    if script.get("scenario") and not any("inventat" in x.lower() for x in [script.get("source_line", "")]):
        rep.error("storia inventata: va scritto a schermo")


def _check_policy(script, rep):
    parts = [*script["hooks"].values(), *c.parts(script)]
    speech = [p["voice"] for p in parts] + [line for p in parts for line in _lines(p)] + [script["topic"], script["cta"].get("example", "")]
    trigger = script["comment_trigger"]
    speech += [trigger["pinned"], trigger.get("pinned_instagram", "")]
    story = list(script["poll"].values())  # solo su Instagram: non conta per i divieti di TikTok
    captions = [x.get("caption", "") + " " + x.get("description", "") + " " + x.get("title", "") for x in script["platforms"].values()]
    for text in speech + story + captions:
        bait = ENGAGEMENT_BAIT.search(text)
        if bait:
            rep.error(f"richiesta esplicita di interazione («{bait.group(0)}»): Meta la penalizza")
        if ADVICE.search(text):
            rep.error(f"consiglio d'investimento o promessa di guadagno: «{text[:60]}»")
        day = DAY_BOUND.search(QUOTED.sub("", text))  # fra «» parla un personaggio
        if day:
            rep.warn(f"«{day.group(0)}» vale solo nel giorno previsto, e il calendario può spostarsi: «{text[:60]}»")
    if "tiktok" in script_platforms(script) and any(GAMBLING.search(t) for t in speech + captions):
        rep.error("gioco o lotterie: TikTok li esclude dal Per te, serve blocked_platforms: [\"tiktok\"]")


def check_copy(script: dict, platform: str, rep: Report) -> None:
    copy = script["platforms"].get(platform)
    if not copy:
        rep.error(f"{platform}: mancano i testi")
        return
    if platform == "youtube":
        limits = LIMITS["youtube"]
        title, desc, tags = copy.get("title", ""), copy.get("description", ""), copy.get("tags", [])
        if not title or len(title) > limits["title"]:
            rep.error(f"youtube: titolo di {len(title)} caratteri, ne servono da 1 a {limits['title']}")
        elif len(title) > limits["title_mobile"]:
            rep.warn(f"youtube: titolo di {len(title)} caratteri, da telefono si taglia a {limits['title_mobile']}")
        if len(desc.encode()) > limits["description"]:
            rep.error("youtube: descrizione oltre 5.000 byte")
        if "<" in title + desc or ">" in title + desc:
            rep.error("youtube: < e > non sono ammessi")
        if sum(len(t) + 2 for t in tags) > limits["tags_total"]:
            rep.error("youtube: tag oltre 500 caratteri")
        if len(tags) < 3:
            rep.warn("youtube: meno di 3 tag")
        return
    caption, tags, limits = copy.get("caption", ""), copy.get("hashtags", []), LIMITS[platform]
    if not caption:
        rep.error(f"{platform}: didascalia vuota")
    if len(caption) + sum(len(t) + 1 for t in tags) > limits["caption"]:
        rep.error(f"{platform}: didascalia oltre {limits['caption']} caratteri")
    if len(tags) > limits["hashtags"]:
        rep.error(f"{platform}: {len(tags)} hashtag, massimo {limits['hashtags']}")
    if any(not re.fullmatch(r"#[\w]+", t) for t in tags):
        rep.error(f"{platform}: hashtag non valido fra {tags}")
    if platform == "tiktok" and len(caption) > limits["caption_visible"]:
        rep.warn(f"tiktok: didascalia di {len(caption)} caratteri, oltre {limits['caption_visible']} si taglia")
    if platform == "instagram" and len(caption.split("\n")[0]) > limits["first_line"]:
        rep.warn(f"instagram: prima riga oltre {limits['first_line']} caratteri")


def _check_platforms(script, rep):
    allowed = script_platforms(script)
    for platform in allowed:
        check_copy(script, platform, rep)
    extra = set(script["platforms"]) - set(allowed)
    if extra:
        rep.error(f"testi per piattaforme escluse: {', '.join(sorted(extra))}")
    texts = [x.get("caption") or x.get("description") for x in script["platforms"].values()]
    if len(set(texts)) < len(texts):
        rep.error("stesso testo su due piattaforme: vanno adattati")


REQUIRED = ("id", "format", "niche", "title", "topic", "clear", "hooks", "body", "payoff", "cta", "data", "facts", "comment_trigger", "share_trigger", "poll", "platforms", "source_line")


def check_script(script: dict) -> Report:
    rep = Report()
    missing = [k for k in REQUIRED if k not in script]
    if missing:
        rep.error(f"campi mancanti: {', '.join(missing)}")
        return rep
    if not c.SCRIPT_ID.match(script["id"]) or not script["id"].startswith(script["format"]):
        rep.error(f"id {script['id']} non coerente con il formato {script['format']}")
    if script["format"] == "CR" and not script.get("cast"):
        rep.error("nel formato Chi ha ragione? servono le due parti in cast")
    if script["niche"] not in c.NICHES:
        rep.error(f"nicchia {script['niche']} fuori dal cluster dell'account (topic_mismatch)")
    _check_hooks(script, rep)
    if rep.errors:
        return rep
    _check_pictures(script, rep)
    _check_pacing(script, rep)
    _check_clear(script, rep)
    _check_explained(script, rep)
    _check_ending(script, rep)
    known = _check_math(script, rep)
    _check_facts(script, rep)
    _check_numbers(script, known, rep)
    _check_replies(script, known, rep)
    _check_spoiler(script, rep)
    _check_policy(script, rep)
    _check_platforms(script, rep)
    for text in structure_problems(script):
        rep.warn(text)
    return rep


# --- fatti da ricontrollare: conferma umana una volta per script ---------------

def fact_state_path() -> Path:
    return c.P.state / "fact_checks.json"


def confirmed_facts() -> dict:
    path = fact_state_path()
    return c.read_json(path) if path.exists() else {}


def facts_pending(script: dict) -> list:
    """Fatti con recheck non ancora confermati (o cambiati dopo la conferma)."""
    done = set(confirmed_facts().get(script["id"], {}).get("claims", []))
    return [f for f in script["facts"] if f.get("recheck") and f["claim"] not in done]


def confirm_facts(script: dict) -> int:
    state = confirmed_facts()
    claims = [f["claim"] for f in script["facts"] if f.get("recheck")]
    state[script["id"]] = {"at": c.now().isoformat(), "claims": claims}
    c.write_json(fact_state_path(), state)
    return len(claims)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Valida gli script prima della produzione.")
    ap.add_argument("ids", nargs="*")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)
    scripts = c.load_scripts()
    unknown = [i for i in args.ids if i not in scripts]
    if unknown:
        print(f"Script non trovati: {', '.join(unknown)}")
        return 2
    failed, output, tests = 0, {}, c.tests_by_content()
    for sid, script in scripts.items():
        if args.ids and sid not in args.ids:
            continue
        rep = check_script(script)
        if rep.ok:
            rep.warnings += off_test(script, tests.get(sid))
        failed += not rep.ok
        output[sid] = {"ok": rep.ok, "errors": rep.errors, "warnings": rep.warnings, "facts_to_confirm": [f["claim"] for f in facts_pending(script)]}
        if not args.json:
            pending = len(output[sid]["facts_to_confirm"])
            print(f"{'OK ' if rep.ok else 'NO '} {sid:8} {c.duration(script):4.1f} s  {script['title']}" + (f"  [{pending} fatti da confermare]" if pending else ""))
            for text in rep.errors:
                print(f"      errore: {text}")
            for text in rep.warnings:
                print(f"      avviso: {text}")
    if args.json:
        print(json.dumps(output, ensure_ascii=False, indent=2))
    else:
        print(f"\n{len(output) - failed} validi su {len(output)}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
