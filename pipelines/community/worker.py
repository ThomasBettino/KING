"""Giro della community: legge i commenti nuovi, nasconde lo spam evidente, risponde, raccoglie idee.

    python3 -m pipelines.community giro --mock      prova completa sui commenti finti
    python3 -m pipelines.community giro             commenti veri, scrive solo con DRY_RUN=false
    python3 -m pipelines.community da-leggere       commenti che aspettano una persona (--fatto svuota l'elenco)
    python3 -m pipelines.community risposte         risposte proposte (COMMUNITY_REPLIES=revisione)
    python3 -m pipelines.community approva tutte    oppure: approva 1 3

Legge YouTube e Instagram. TikTok non apre i commenti alle app normali: lì si risponde a mano.
"""
from __future__ import annotations

import argparse
import hashlib
import os
import random
import re
import time
from collections import Counter
from dataclasses import dataclass, field
from datetime import timedelta
from pathlib import Path

from pipelines import common as c
from pipelines import validate
from pipelines.autoposter import credentials, post_queue
from pipelines.autoposter.connectors import CONNECTORS
from pipelines.autoposter.connectors.base import ApiError, mask
from pipelines.community import ideas, llm
from pipelines.community.classify import DEBATE, INFO, PRAISE, QUESTION, SPAM, Verdict, classify, clean
from pipelines.community.reply import Memory, Reply, choose, remember

PLATFORMS = ("youtube", "instagram")
CADENCE = ((3, 5), (24, 60), (168, 360))  # entro N ore dall'uscita, una lettura ogni M minuti
REPLY_WITHIN_H = 72  # oltre, una risposta sembra un ripescaggio
RUN_LIMIT, POST_LIMIT = 12, 25  # risposte per giro e per post
DAY_LIMIT = {"youtube": {"reply": 80, "hide": 40}, "instagram": {"reply": 150, "hide": 100}}  # su YouTube ognuna costa 50 unità su 10.000
PAUSE = (3.0, 9.0)  # secondi fra due invii
KEEP_VOICES, KEEP_DAYS = 3000, 60
PRIORITY = {QUESTION: 0, INFO: 0, DEBATE: 1, PRAISE: 2, SPAM: 3}


@dataclass
class Decision:
    comment: dict
    verdict: Verdict
    action: str  # rispondi, nascondi, segnala, umano, salta, dopo
    reply: Reply = field(default_factory=Reply)
    why: str = ""


def is_live() -> bool:
    return not c.env_flag("DRY_RUN", True)


def mode() -> str:
    value = os.environ.get("COMMUNITY_REPLIES", "").strip().lower() or "auto"
    if value not in ("auto", "revisione", "off"):
        raise ValueError(f"COMMUNITY_REPLIES={value}: usare auto, revisione oppure off")
    return value


# --- memoria su disco: id cifrati, testi senza nomi, fuori da git --------------------------

def state_path() -> Path:
    return c.P.state / "community.json"


def load_state() -> dict:
    empty = {"schema_version": "2026.1", "posts": {}, "voices": {}, "pending": [], "human": [], "speed": [], "day": {}}
    return {**empty, **c.read_json(state_path())} if state_path().exists() else empty


def save_state(state: dict) -> None:
    limit = (c.now() - timedelta(days=KEEP_DAYS)).isoformat()
    state["voices"] = dict(sorted(((k, v) for k, v in state["voices"].items() if v["at"] >= limit), key=lambda kv: kv[1]["at"])[-KEEP_VOICES:])
    state["posts"] = {k: v for k, v in state["posts"].items() if v["last_read"] >= limit}
    state["human"], state["speed"] = state["human"][-200:], state["speed"][-500:]
    c.write_json(state_path(), state)


def clock(state: dict, written: str) -> None:
    """Minuti passati fra il commento e la nostra risposta: l'indicatore del CommunityAgent."""
    state["speed"].append({"at": c.now().isoformat(), "minutes": round((c.now() - c.parse_dt(written)).total_seconds() / 60)})


def tag(platform: str, comment_id: str) -> str:
    return hashlib.sha256(f"{platform}:{comment_id}".encode()).hexdigest()[:16]


class Known:
    """Insieme degli id già visti, senza conservarli in chiaro."""

    def __init__(self, platform: str, seen: dict):
        self.platform, self.seen = platform, seen

    def __contains__(self, comment_id: str) -> bool:
        return tag(self.platform, comment_id) in self.seen


def today(state: dict, platform: str) -> dict:
    day = c.now().date().isoformat()
    if state["day"].get("date") != day:
        state["day"] = {"date": day}
    return state["day"].setdefault(platform, {"reply": 0, "hide": 0})


# --- decisioni ----------------------------------------------------------------------------

def disputes_data(text: str) -> bool:
    return bool(re.search(r"\b(dat[io]|numer[io]|cont[oi]|calcol\w+|fonte|cifr[ae])\b.{0,30}\b(sbagliat|fals|vecch|inventat|errat|non torna)|\b(sbagliat|fals|inventat|errat)\w*.{0,30}\b(dat[io]|numer[io]|cont[oi]|calcol\w+|cifr[ae])\b", clean(text)))


def decide(comments: list, script: dict, post: dict, cities: dict, room: int) -> list:
    """Che cosa fare di ogni commento nuovo. `room`: risposte ancora possibili in questo giro."""
    copies = Counter(clean(x["text"]) for x in comments)
    memory = Memory(dict(post["used"]), dict(post["birthdays"]))  # copia: una frase conta come usata solo quando parte davvero
    judged = [(x, classify(x["text"], copies[clean(x["text"])])) for x in comments]
    in_order = script["replies"].get("birthdays")  # il doppione è il secondo arrivato: conta l'ordine
    judged.sort(key=lambda pair: (PRIORITY[pair[1].label], 0 if in_order else -ideas.heat(pair[0]), pair[0]["at"]))
    out, left = [], min(room, POST_LIMIT - post["replies"])
    for comment, verdict in judged:
        late = c.now() - c.parse_dt(comment["at"]) > timedelta(hours=REPLY_WITHIN_H)
        if comment["hidden"]:
            out.append(Decision(comment, verdict, "salta", why="già nascosto"))
        elif verdict.evident_spam:
            out.append(Decision(comment, verdict, "nascondi", why=", ".join(verdict.signals)))
        elif verdict.label == SPAM:
            out.append(Decision(comment, verdict, "segnala", why=", ".join(verdict.signals)))
        elif verdict.human:
            out.append(Decision(comment, verdict, "umano", why=verdict.human))
        else:
            reply = choose(verdict, comment["text"], script, memory, cities)
            if comment["answered"] or late:
                out.append(Decision(comment, verdict, "salta", reply, "già risposto" if comment["answered"] else "troppo vecchio"))
            elif reply.text and left <= 0:
                out.append(Decision(comment, verdict, "dopo" if post["replies"] < POST_LIMIT else "salta", reply, "limite di risposte raggiunto"))
            elif reply.text:
                left -= 1
                remember(memory, reply)
                out.append(Decision(comment, verdict, "rispondi", reply))
            else:
                remember(memory, reply)
                out.append(Decision(comment, verdict, "umano" if verdict.label == QUESTION else "salta", reply, reply.why_not))
    return out


def improve(decisions: list, script: dict, say) -> None:
    """Con una chiave Claude in .env riscrive le risposte e prova le domande rimaste senza. Stessi controlli delle regole."""
    fixed = ("fonte", "doppione", "voce o risposta automatica")
    todo = [d for d in decisions if (d.action == "rispondi" and d.reply.about not in fixed) or (d.action == "umano" and d.why == "domanda senza risposta pronta")]
    if not todo or not llm.enabled():
        return
    known = validate.known_numbers(script)
    for d, text in zip(todo, llm.write_replies(script, [(d.comment["text"], d.reply.text) for d in todo], say)):
        if text and not validate.reply_problem(text, known | set(c.numbers_in(d.comment["text"])) | set(c.numbers_in(d.reply.text))):
            d.action, d.reply.text, d.reply.key = "rispondi", text, d.reply.key or text


# --- un post --------------------------------------------------------------------------------

def record(state: dict, platform: str, script_id: str, comment: dict, decision: Decision | None) -> None:
    """Conserva il commento reso anonimo: alimenta idee e conteggi. Like e risposte si aggiornano a ogni lettura."""
    key = tag(platform, comment["id"])
    if key in state["voices"]:
        state["voices"][key].update(likes=comment["likes"], replies=comment["replies"])
    elif decision and decision.verdict.label != SPAM and not decision.verdict.human:
        reply = decision.reply
        state["voices"][key] = {
            "text": ideas.anonymise(comment["text"]), "label": decision.verdict.label, "likes": comment["likes"], "replies": comment["replies"], "script": script_id,
            "side": reply.side, "city": reply.city, "about": reply.about, "answered_by_rule": bool(reply.about and reply.about not in ("domanda aperta", "contestazione", "complimento")), "at": comment["at"],
        }  # fmt: skip


def handle(post_id: str, platform: str, script: dict, comments: list, state: dict, connector, cities: dict, say, *, live: bool, texts: bool, room: int, sleep=time.sleep, url: str = "") -> Counter:
    """Applica le decisioni a un post. Senza connector o con live=False non invia niente."""
    empty = {"last_read": "", "seen": {}, "used": {}, "birthdays": {}, "replies": 0}
    post = state["posts"].setdefault(post_id, empty)
    post["last_read"] = c.now().isoformat()
    fresh = [x for x in comments if tag(platform, x["id"]) not in post["seen"]]
    decisions, how, done = decide(fresh, script, post, cities, room), mode(), Counter()
    if how == "off":
        for d in [d for d in decisions if d.action in ("rispondi", "dopo")]:
            d.action, d.why = "salta", "risposte spente"
    else:
        improve(decisions, script, say)
    for comment in comments:
        record(state, platform, script["id"], comment, None)
    for d in decisions:
        used = today(state, platform)
        try:
            if d.action == "nascondi":
                if used["hide"] >= DAY_LIMIT[platform]["hide"]:
                    d.action = "dopo"
                elif live:
                    connector.hide(d.comment["id"])
                used["hide"] += d.action == "nascondi"
            elif d.action == "rispondi" and how == "revisione":
                state["pending"].append({"platform": platform, "post": post_id, "comment_id": d.comment["id"], "comment": ideas.anonymise(d.comment["text"]), "reply": d.reply.text, "written": d.comment["at"], "at": c.now().isoformat()})
                d.action = "proposta"
            elif d.action == "rispondi":
                if used["reply"] >= DAY_LIMIT[platform]["reply"]:
                    d.action = "dopo"
                elif live:
                    connector.reply(d.comment["id"], d.reply.text)
                    clock(state, d.comment["at"])
                    sleep(random.uniform(*PAUSE))
                used["reply"] += d.action == "rispondi"
                post["replies"] += d.action == "rispondi"
        except ApiError as exc:
            say(f"    {platform}: {mask(exc)}")
            if not exc.uncertain:  # esito incerto = forse è uscita: non si riprova, per non rispondere due volte
                if exc.retry or exc.status in (401, 403):  # rete, permessi o quota finita: il resto aspetta il prossimo giro
                    post["last_read"] = "" if exc.retry else post["last_read"]
                    done["errore"] += 1
                    break
                d.action = "errore"
        done[d.action] += 1
        done[d.verdict.label] += 1
        if d.action != "dopo":
            post["seen"][tag(platform, d.comment["id"])] = d.action
            remember(Memory(post["used"], post["birthdays"]), d.reply if d.action in ("rispondi", "proposta") else Reply(birthday=d.reply.birthday))
        record(state, platform, script["id"], d.comment, d)
        doubt = disputes_data(d.comment["text"])
        if d.action in ("umano", "segnala") or doubt:
            done["leggere"] += 1
            state["human"].append({"platform": platform, "post": post_id, "url": url, "text": ideas.anonymise(d.comment["text"]), "why": "contesta un dato: ricontrollare la fonte" if doubt else d.why, "at": c.now().isoformat()})
        if texts:
            answer = f"→ {d.reply.text}" if d.action in ("rispondi", "proposta") else f"({d.action}{': ' + d.why if d.why else ''})"
            say(f"    [{d.verdict.label}] {ideas.anonymise(d.comment['text'])}\n        {answer}")
    return done


def load_cities(scripts: dict) -> dict:
    """Costi per città, più quelle che hanno già un video."""
    book = c.read_json(c.P.intel / "cities.json")
    topics = " ".join(s["topic"] for s in scripts.values() if s["replies"].get("cities"))
    return {**book, "done": [city for city in book["recognised"] if re.search(rf"\b{re.escape(city)}\b", topics, re.I)]}


def due_posts(state: dict, queue: dict) -> list:
    """Post usciti negli ultimi 7 giorni che è ora di rileggere: spesso nelle prime ore, poi sempre meno."""
    out = []
    for item in queue["items"].values():
        if item["status"] != "published" or item["kind"] != "feed" or item["platform"] not in PLATFORMS or not item["remote_id"]:
            continue
        age = c.now() - c.parse_dt(item["published_at"])
        every = next((minutes for hours, minutes in CADENCE if age <= timedelta(hours=hours)), None)
        last = state["posts"].get(item["id"], {}).get("last_read")
        if every and (not last or c.now() - c.parse_dt(last) >= timedelta(minutes=every)):
            out.append(item)
    return sorted(out, key=lambda i: i["published_at"], reverse=True)


# --- giro -------------------------------------------------------------------------------------

def report(name: str, done: Counter) -> str:
    labels = ", ".join(f"{done[k]} {k}" for k in PRIORITY if done[k])
    acts = ", ".join(f"{done[k]} {text}" for k, text in (("rispondi", "risposte"), ("proposta", "risposte da approvare"), ("nascondi", "spam nascosti"), ("leggere", "da leggere"), ("dopo", "al prossimo giro"), ("errore", "errori")) if done[k])
    return f"  {name}: {labels or 'nessun commento nuovo'}" + (f" → {acts}" if acts else "")


def run(texts: bool = False, say=print, sleep=time.sleep) -> dict:
    """Commenti veri. In DRY_RUN legge e mostra, ma non scrive né online né su disco."""
    live, state = is_live(), load_state()
    queue, scripts = post_queue.load(), c.load_scripts()
    connectors, room, fresh, cities = {}, RUN_LIMIT, 0, load_cities(scripts)
    for platform in PLATFORMS:
        connector = CONNECTORS[platform]()
        if platform in credentials.active_platforms() and not connector.missing():
            connectors[platform] = connector
    for item in due_posts(state, queue):
        connector, script = connectors.get(item["platform"]), scripts.get(item["content_id"])
        if not connector or not script:
            continue
        name = f"{item['content_id']} {c.PLATFORM_NAMES[item['platform']]}"
        try:
            seen = state["posts"].get(item["id"], {}).get("seen", {})
            comments = connector.comments(item, Known(item["platform"], seen))
        except ApiError as exc:
            say(f"  {name}: commenti non letti, {mask(exc)}")
            continue
        done = handle(item["id"], item["platform"], script, comments, state, connector, cities, say, live=live, texts=texts, room=room, sleep=sleep, url=item["url"] or "")
        room -= done["rispondi"]
        fresh += sum(done[k] for k in PRIORITY)
        say(report(name, done))
        if live:
            save_state(state)
    if live and fresh:
        doc = ideas.collect(list(state["voices"].values()), scripts, "REAL")
        urls = {i["content_id"]: i["url"] for i in queue["items"].values() if i["url"]}
        ideas.grow(doc, urls, say)
        c.write_json(c.P.comment_ideas, doc)
    if not connectors:
        say("  nessuna chiave YouTube o Instagram: prova con «python3 -m pipelines.community giro --mock»")
    elif not live:
        say("  DRY_RUN: nessuna risposta inviata, niente salvato")
    return state


def run_mock(say=print, texts: bool = True) -> dict:
    """Stesso giro sui commenti finti: mostra testi e idee, non tocca né le piattaforme né gli script."""
    data = c.read_json(Path(__file__).with_name("mock_comments.json"))
    state, scripts = {"posts": {}, "voices": {}, "pending": [], "human": [], "speed": [], "day": {}}, c.load_scripts()
    cities = load_cities(scripts)
    for post in data["posts"]:
        comments = [{"id": str(n), "text": t, "likes": likes, "replies": replies, "at": (c.now() - timedelta(minutes=9 * n)).isoformat(), "answered": False, "hidden": False} for n, (t, likes, replies) in enumerate(post["comments"])]
        say(f"  {post['content_id']} {c.PLATFORM_NAMES[post['platform']]}")
        done = handle(post["id"], post["platform"], scripts[post["content_id"]], comments, state, None, cities, say, live=False, texts=texts, room=POST_LIMIT)
        say(report("totale", done) + "\n")
    doc = ideas.collect(list(state["voices"].values()), scripts, "MOCK_ONLY")
    for idea in doc["ideas"]:
        say(f"  idea {idea['score']:>5}  {idea['kind']}: {idea['title']} ({idea['comments']} {'commento' if idea['comments'] == 1 else 'commenti'}; {idea['next']})")
        script = ideas.draft(idea, scripts, c.load_backlog(), {})
        if script:
            say(f"             script di prova {script['id']}: {'valido' if validate.check_script(script).ok else 'non valido'}, non scritto perché i commenti sono finti")
    current = c.read_json(c.P.comment_ideas) if c.P.comment_ideas.exists() else {}
    if current.get("dataset") != "REAL":
        c.write_json(c.P.comment_ideas, doc)
    return {"state": state, "ideas": doc}


# --- comandi -------------------------------------------------------------------------------------

def approve(which: list, say=print, sleep=time.sleep) -> int:
    """Invia le risposte proposte. I numeri sono quelli di «risposte»."""
    state = load_state()
    chosen = list(range(1, len(state["pending"]) + 1)) if which == ["tutte"] else [int(x) for x in which]
    if not is_live():
        say("DRY_RUN=true: non invio niente. Le risposte restano in attesa.")
        return 1
    kept, sent = [], 0
    connectors = {p: CONNECTORS[p]() for p in PLATFORMS}
    for n, row in enumerate(state["pending"], 1):
        if n not in chosen or connectors[row["platform"]].missing():
            kept.append(row)
            continue
        try:
            connectors[row["platform"]].reply(row["comment_id"], row["reply"])
            clock(state, row.get("written", row["at"]))
            today(state, row["platform"])["reply"] += 1
            sent += 1
            sleep(random.uniform(*PAUSE))
        except ApiError as exc:
            say(f"  {n}: {mask(exc)}")
            if not exc.uncertain:
                kept.append(row)
    state["pending"] = kept
    save_state(state)
    say(f"{sent} risposte inviate, {len(kept)} ancora in attesa")
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="python3 -m pipelines.community", description="Commenti: classifica, risponde, modera, raccoglie idee.")
    sub = ap.add_subparsers(dest="cmd", required=True)
    one = sub.add_parser("giro", help="legge i commenti nuovi")
    one.add_argument("--mock", action="store_true", help="commenti finti, non serve nessuna chiave")
    one.add_argument("--testi", action="store_true", help="mostra i testi (non usarlo dove i log sono pubblici)")
    sub.add_parser("da-leggere", help="commenti che aspettano una persona").add_argument("--fatto", action="store_true", help="svuota l'elenco dopo averlo letto")
    sub.add_parser("risposte", help="risposte proposte in modalità revisione")
    sub.add_parser("approva", help="invia le risposte proposte").add_argument("numeri", nargs="+")
    args = ap.parse_args(argv)
    c.load_env()
    try:
        if args.cmd == "giro" and args.mock:
            print("MOCK_ONLY: commenti inventati, niente viene inviato\n")
            run_mock()
        elif args.cmd == "giro":
            with post_queue.Lock():
                run(args.testi)
        elif args.cmd == "da-leggere":
            with post_queue.Lock():
                state = load_state()
                print("\n".join(f"{r['at'][:16]}  {r['why']}\n    «{r['text']}»  {r['url']}" for r in state["human"]) or "niente da leggere")
                if args.fatto:
                    state["human"] = []
                    save_state(state)
        elif args.cmd == "risposte":
            print("\n".join(f"{n}. «{r['comment']}»\n   → {r['reply']}" for n, r in enumerate(load_state()["pending"], 1)) or "nessuna risposta in attesa")
        elif args.cmd == "approva":
            with post_queue.Lock():
                return approve(args.numeri)
    except (ApiError, post_queue.Locked, ValueError) as exc:
        print(mask(exc))
        return 1
    return 0
