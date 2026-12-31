"""Orchestratore: legge il calendario, produce i video, pubblica all'orario dello slot, riprova, scrive il log.

    python3 -m pipelines.autoposter tick                      un giro: post in orario e commenti (da cron ogni 5 minuti)
    python3 -m pipelines.autoposter loop                      resta acceso e gira da solo
    python3 -m pipelines.autoposter tick --giorno domani      prova generale di una giornata, non invia niente
    python3 -m pipelines.autoposter stato | doctor | foglio | fatti | approva | programmato | pubblicato | riprova | accesso
"""
from __future__ import annotations

import argparse
import contextlib
import json
import sys
import time
from datetime import timedelta

from pipelines import common as c
from pipelines import launch, validate
from pipelines.autoposter import credentials, oauth, post_queue, stories
from pipelines.autoposter.connectors import CONNECTORS
from pipelines.autoposter.connectors.base import ApiError, mask
from pipelines.autoposter.connectors.instagram import caption
from pipelines.autoposter.connectors.youtube import CATEGORY
from pipelines.autoposter.post_queue import GRACE_HOURS
from pipelines.community import worker
from pipelines.video_factory import factory, qa
from pipelines.video_factory.voice import VoiceError

RETRY_MINUTES = (2, 10, 30)  # quattro tentativi in tutto
RENDER_HOURS = 36  # anticipo con cui si producono i video
UPLOAD_HOURS = 24  # anticipo con cui YouTube riceve il video già programmato
UNCERTAIN_MINUTES = 60


def is_live() -> bool:
    return not c.env_flag("DRY_RUN", True)


# --- produzione -----------------------------------------------------------------

def produce(queue: dict, scripts: dict, until, say=print, start=None) -> int:
    """Genera ciò che serve ai post fino a `until`. Prima i Reel, poi le storie che li citano."""
    todo, made = [], 0
    for item in queue["items"].values():
        when = c.parse_dt(item["publish_at"])
        in_time = (start or c.now() - timedelta(hours=GRACE_HOURS)) <= when <= until
        if item["status"] == "draft" and in_time and (post_queue.is_card(item) or item["content_id"] in scripts):
            todo.append(item)
    if todo and factory.missing_tool():
        say(f"  {factory.missing_tool()}")
        post_queue.log("produzione fallita", error=factory.missing_tool())
        return 0
    done = set()
    for item in sorted(todo, key=lambda x: (x["kind"] == "story", x["publish_at"])):
        script, key = scripts.get(item["content_id"]), (item["kind"], item["content_id"], item["hook"], item["id"] if item["kind"] == "story" else "")
        if key in done:
            continue
        done.add(key)
        try:
            if item["kind"] == "feed":
                if factory.is_current(script, item["hook"]) or not validate.check_script(script).ok:
                    continue
                say("  " + factory.describe(factory.build(script, item["hook"])))
            else:
                if "storia da produrre" not in post_queue.reasons(item, scripts, queue):
                    continue
                if item["story"]["type"] == "teaser" and not factory.is_current(script, item["hook"]):
                    continue
                meta = stories.build(item)
                say(f"  {item['id']}: storia di {meta['file']['duration_s']} s")
            made += 1
        except (VoiceError, ValueError, RuntimeError, OSError) as exc:
            say(f"  {item['id']}: produzione non riuscita: {exc}")
            post_queue.log("produzione fallita", item, error=mask(exc)[:300])
    return made


def files(item: dict) -> tuple:
    """(video, metadati) di un post."""
    folder = stories.asset(item).parent if item["kind"] == "story" else factory.folder(item["content_id"], item["hook"])
    return str(folder / "video.mp4"), qa.load_metadata(folder)


# --- pubblicazione ----------------------------------------------------------------

def settle(item: dict, result: dict, queue: dict) -> None:
    """Registra l'esito restituito dalla piattaforma."""
    if result["state"] == "failed":
        item.update(in_flight=None, last_error=mask(result["error"]))
        post_queue.move(item, "failed", item["last_error"])
    else:
        item.update(remote_id=result["remote_id"], url=result.get("url"), last_error=None, next_try=None)
        if result["state"] == "published":
            item.update(in_flight=None, published_at=c.now().isoformat())
            if item["kind"] == "feed":
                item["todo"] = ["primo_commento"] + (["copertina"] if item["platform"] == "youtube" else [])
            post_queue.move(item, "published", result.get("url") or "")
        else:
            note = "programmato su YouTube" if result["state"] == "scheduled" else "nelle bozze dell'app TikTok: aprila e tocca Pubblica"
            if result["state"] == "scheduled":
                item["in_flight"] = None
            post_queue.move(item, "scheduled", note)
    post_queue.save(queue)


def send(item: dict, connector, queue: dict, when=None) -> None:
    """Un tentativo di pubblicazione, con traccia su disco prima di ogni passo."""
    video, meta = files(item)

    def save_step(step, **data):
        item["in_flight"] = {**(item["in_flight"] or {}), "step": step, "at": c.now().isoformat(), "when": bool(when), **data}
        post_queue.save(queue)

    item["attempts"] += 1
    post_queue.save(queue)
    try:
        settle(item, connector.publish(item, meta, video, save_step, when), queue)
    except (ApiError, KeyError, OSError) as exc:
        failure(item, exc, queue)


def failure(item: dict, exc: Exception, queue: dict) -> None:
    item["last_error"] = mask(exc)[:400]
    retry, uncertain = getattr(exc, "retry", False), getattr(exc, "uncertain", False)
    post_queue.log("errore", item, error=item["last_error"], attempt=item["attempts"], retry=retry, uncertain=uncertain)
    if (retry or uncertain) and item["attempts"] <= len(RETRY_MINUTES):
        item["next_try"] = (c.now() + timedelta(minutes=RETRY_MINUTES[item["attempts"] - 1])).isoformat()
    else:
        item["in_flight"] = None if not uncertain else item["in_flight"]
        post_queue.move(item, "failed", item["last_error"])
    post_queue.save(queue)


def recover(item: dict, connector, queue: dict) -> bool:
    """Tentativo interrotto a metà: prima si chiede alla piattaforma se il post è uscito.
    True se si può riprovare, False se la questione è chiusa o ancora incerta."""
    try:
        found = connector.resolve(item)
    except ApiError as exc:
        failure(item, exc, queue)
        return False
    if found is None:
        if c.now() - c.parse_dt(item["in_flight"]["at"]) > timedelta(minutes=UNCERTAIN_MINUTES):
            item["last_error"] = "esito incerto: guarda sulla piattaforma se è uscito, poi usa «pubblicato» oppure «riprova»"
            post_queue.move(item, "failed", item["last_error"])
            post_queue.save(queue)
        return False
    if found["state"] == "retry":
        return True
    settle(item, found, queue)
    return False


def pinned(item: dict, script: dict) -> str:
    """Il primo commento, da fissare in alto."""
    trigger = script["comment_trigger"]
    return trigger.get("pinned_instagram", trigger["pinned"]) if item["platform"] == "instagram" else trigger["pinned"]


def after(item: dict, connector, script: dict, queue: dict) -> None:
    """Dopo l'uscita: primo commento dal copione e copertina. Se non riesce, il post resta valido."""
    for job in list(item.get("todo", [])):
        try:
            if job == "primo_commento":
                connector.first_comment(item, pinned(item, script))
            elif not connector.set_cover(item, str(factory.folder(item["content_id"], item["hook"]) / "cover.jpg")):
                raise ApiError("video ancora in elaborazione", retry=True)
            item["todo"].remove(job)
            post_queue.log(job, item)
        except (ApiError, OSError) as exc:
            item["todo_tries"] = item.get("todo_tries", 0) + 1
            if item["todo_tries"] >= 12 or not getattr(exc, "retry", False):
                item["todo"].remove(job)
                post_queue.log(f"{job} non riuscito", item, error=mask(exc)[:300])
        post_queue.save(queue)


def work(item: dict, connectors: dict, scripts: dict, queue: dict, say) -> None:
    """Porta avanti un post di un passo, se è il momento."""
    connector, now, when = connectors.get(item["platform"]), c.now(), c.parse_dt(item["publish_at"])
    before = item["status"]
    if not connector or item["status"] == "failed" or (item["next_try"] and now < c.parse_dt(item["next_try"])):
        return  # un post perso si dice una volta sola, quando si perde
    if item["status"] == "draft" and now - when > timedelta(hours=GRACE_HOURS):
        item["last_error"] = "slot perso: " + "; ".join(item["reasons"])
        post_queue.move(item, "failed", item["last_error"])
        post_queue.save(queue)
    if item["status"] == "published":
        if item.get("todo") and item["content_id"] in scripts:
            after(item, connector, scripts[item["content_id"]], queue)
        return
    if item["status"] == "scheduled":
        if item.get("via"):
            return  # lo pubblica un altro strumento: si segna con «pubblicato»
        if item["platform"] == "tiktok" and now - when > timedelta(hours=48):
            return  # bozza mai pubblicata: resta segnalata in «stato»
        if item["platform"] == "tiktok" or now >= when:
            try:
                found = connector.resolve(item)
            except ApiError as exc:
                post_queue.log("controllo rimandato", item, error=mask(exc)[:300])
                return
            if found and found["state"] in ("published", "failed"):
                settle(item, found, queue)
    elif item["status"] == "ready":
        if item["in_flight"] and not recover(item, connector, queue):
            return
        late, early = now - when, when - now
        if late > timedelta(hours=GRACE_HOURS):
            item["in_flight"] = None
            why = f"in ritardo di {late.total_seconds() / 3600:.0f} ore" if post_queue.reel_is_out(item, queue) else "il Reel a cui rimanda non è uscito"
            post_queue.move(item, "failed", f"slot perso: {why}")
            post_queue.save(queue)
        elif late >= timedelta(0) and post_queue.reel_is_out(item, queue):
            send(item, connector, queue)
        elif connector.native_schedule and item["kind"] == "feed" and timedelta(minutes=20) < early <= timedelta(hours=UPLOAD_HOURS):
            send(item, connector, queue, when)
    if item["status"] != before or item["last_error"]:
        say(f"  {item['id']}: {item['status']}" + (f" {item['url']}" if item["url"] else "") + (f" ({item['last_error']})" if item["last_error"] else ""))


def describe_plan(item: dict, say) -> None:
    """Che cosa partirebbe: usato dal dry-run."""
    connector, (video, meta) = CONNECTORS[item["platform"]](), files(item)
    plan = connector.plan(item, meta)
    say(f"  {item['publish_at'][11:16]}  {c.PLATFORM_NAMES[item['platform']]}{' storia' if item['kind'] == 'story' else ''}: {item['content_id']} hook {item['hook']}, {meta['file']['duration_s']} s, {c.rel(video)}")
    say("         " + mask(json.dumps(plan, ensure_ascii=False))[:420])


def tick(day: str | None = None, render: bool = True, say=print) -> dict:
    """Un giro completo. Con day si simula quella giornata senza inviare niente."""
    live = is_live() and not day
    if live and launch.overdue():
        first = launch.next_day()
        launch.move(first)
        say(f"  il giorno 1 era passato senza uscite: il piano ricomincia {c.date_it(first, prep='il')}")
    with post_queue.Lock():
        queue, scripts = post_queue.load(), c.load_scripts()
        post_queue.sync(queue, day)
        post_queue.refresh(queue, scripts)
        post_queue.save(queue)
        if render:
            start = c.parse_dt(f"{day}T00:00:00") if day else None
            until = start + timedelta(days=1) if day else c.now() + timedelta(hours=RENDER_HOURS)
            if produce(queue, scripts, until, say, start):
                post_queue.refresh(queue, scripts)
                post_queue.save(queue)
        items = [i for i in queue["items"].values() if not day or i["publish_at"][:10] == day]
        if live:
            connectors = {}
            for platform in credentials.active_platforms():
                connector = CONNECTORS[platform]()
                if connector.missing():
                    say(f"  {c.PLATFORM_NAMES[platform]}: mancano {', '.join(connector.missing())}")
                else:
                    connectors[platform] = connector
            for item in items:
                work(item, connectors, scripts, queue, say)
        else:
            due = [i for i in items if i["status"] == "ready" and (day or timedelta(0) <= c.now() - c.parse_dt(i["publish_at"]) <= timedelta(hours=GRACE_HOURS))]
            say(f"  DRY_RUN: {len(due)} post partirebbero {'il ' + day if day else 'adesso'}, nessuna richiesta inviata")
            for item in due:
                describe_plan(item, say)
            for item in [i for i in items if day and i["status"] == "draft"]:
                say(f"  {item['publish_at'][11:16]}  {item['id']}: fermo, {'; '.join(item['reasons'])}")
        post_queue.save(queue)
    return queue


def round_trip(say=print, render: bool = True, comments: bool = True) -> None:
    """Il giro di cron: pubblicazione, poi commenti dei post già usciti."""
    queue = tick(render=render, say=say)
    if comments and any(item["status"] == "published" for item in queue["items"].values()):
        with post_queue.Lock():
            worker.run(say=say)


# --- comandi ---------------------------------------------------------------------

def show_state(queue: dict) -> str:
    rows = []
    for i in queue["items"].values():
        note = i["last_error"] or "; ".join(i["reasons"]) or i["url"] or (i["history"][-1].get("note", "") if i["history"] else "")
        rows.append((i["publish_at"][:16].replace("T", " "), i["platform"], i["content_id"] + " " + i["hook"], i["status"], note[:90]))
    counts = {s: sum(i["status"] == s for i in queue["items"].values()) for s in post_queue.MOVES}
    head = ", ".join(f"{n} {s}" for s, n in counts.items() if n) or "coda vuota: esegui un tick"
    return head + "\n\n" + "\n".join(f"{a:17}{b:11}{d:12}{e:10}{f}" for a, b, d, e, f in rows)


def sheet(day: str, queue: dict, scripts: dict) -> str:
    """Foglio per pubblicare a mano: serve finché una piattaforma non ha le chiavi."""
    date = c.parse_day(day)
    out = [f"# {c.WEEKDAYS[date.weekday()].capitalize()} {c.date_it(date, True)}\n"]
    unwritten = [i["content_id"] for i in queue["items"].values() if i["publish_at"][:10] == day and not post_queue.is_card(i) and i["content_id"] not in scripts]
    for item in queue["items"].values():
        script = scripts.get(item["content_id"])
        if item["publish_at"][:10] != day or not (script or post_queue.is_card(item)):
            continue
        name = c.PLATFORM_NAMES[item["platform"]] + (" storia" if item["kind"] == "story" else "")
        title = item["story"]["question"] if post_queue.is_card(item) else f"{script['title']} (hook {item['hook']})"
        out.append(f"## {item['publish_at'][11:16]} {name}: {title}\n\nStato: {item['status']}" + (f", {'; '.join(item['reasons'])}" if item["reasons"] else ""))
        out.append(f"File: {c.rel(files(item)[0])}")
        if item["kind"] == "story":
            story = item["story"]
            if story["type"] == "poll":
                out.append(f"Adesivo sondaggio, se la pubblichi a mano: «{story['question']}» {story['a']} / {story['b']}")
        else:
            copy = (files(item)[1] or script)["platforms"][item["platform"]]  # nei metadati c'è anche la fonte della clip
            if item["platform"] == "youtube":
                out.append(f"Titolo:\n{copy['title']}\n\nDescrizione:\n{copy['description']}")
            else:
                out.append(f"Didascalia:\n{caption(copy)}")
            out.append(f"Primo commento, da fissare:\n{pinned(item, script)}")
            out.append(f"Dopo la pubblicazione: python3 -m pipelines.autoposter pubblicato {item['id']}")
        out.append("")
    if unwritten:
        out.append(f"Ancora da scrivere: {', '.join(dict.fromkeys(unwritten))}. Che cosa serve è in growth/scripts/BRIEF.md\n")
    elif len(out) == 1:
        out.append("Niente in calendario.\n")
    return "\n".join(out)


def posts(day: str, queue: dict, scripts: dict) -> list:
    """I video di un giorno con tutto quello che serve a programmarli altrove, per esempio su Buffer. Le storie no: gli adesivi si mettono a mano."""
    out = []
    for item in queue["items"].values():
        script = scripts.get(item["content_id"])
        if item["publish_at"][:10] != day or item["kind"] == "story" or not script:
            continue
        video, meta = files(item)
        copy = (meta or script)["platforms"][item["platform"]]
        text = {"title": copy["title"], "text": copy["description"], "tags": copy.get("tags", []), "category": CATEGORY.get(script["niche"], "22")} if item["platform"] == "youtube" else {"text": caption(copy)}
        out.append({**{k: item[k] for k in ("id", "platform", "publish_at", "status", "reasons")}, "video": c.rel(video), **text, "first_comment": pinned(item, script), **{k: (meta or {}).get(k) for k in ("cover_ms", "ai_generated")}})
    return out


def day_sheet(day: str, as_json: bool = False) -> str:
    """Il foglio di un giorno qualsiasi, anche se nessun giro lo ha ancora messo in coda."""
    queue, scripts = post_queue.load(), c.load_scripts()
    with contextlib.suppress(post_queue.Locked), post_queue.Lock():  # mentre un altro giro lavora si legge la coda com'è
        queue = post_queue.load()
        post_queue.sync(queue, day)
        post_queue.refresh(queue, scripts)
        post_queue.save(queue)
    if as_json:
        return json.dumps(posts(day, queue, scripts), ensure_ascii=False, indent=1)
    return "\n\n".join(filter(None, [launch.notice(), sheet(day, queue, scripts)]))


def cmd_facts(args) -> int:
    """Mostra le fonti da riaprire; con --ok le conferma una volta per tutte."""
    scripts = c.load_scripts()
    wanted = args.ids or [s for s in scripts if validate.facts_pending(scripts[s])]
    for sid in wanted:
        if sid not in scripts:
            print(f"{sid}: script non trovato")
            return 1
        for fact in validate.facts_pending(scripts[sid]):
            print(f"{sid}  {fact['claim']}\n        {fact['url']}\n        {fact.get('note', '')}")
        if args.ok:
            print(f"{sid}: {validate.confirm_facts(scripts[sid])} fatti confermati")
    if wanted and not args.ok:
        print("\nAperte le fonti: python3 -m pipelines.autoposter fatti ID --ok")
    return 0


def moment_arg(text: str):
    """Un'ora già passata, scritta sulla riga di comando: AAAA-MM-GGTHH:MM."""
    try:
        moment = c.parse_dt(text if ":" in text else "")
    except ValueError:
        raise argparse.ArgumentTypeError(f"«{text}» non è un'ora: serve AAAA-MM-GGTHH:MM") from None
    if moment > c.now():
        raise argparse.ArgumentTypeError(f"«{text}» deve ancora arrivare")
    return moment


def clock(moment) -> str:
    return f"{c.date_it(moment.date(), prep='il')} alle {moment:%H:%M}"


def edit(ident: str, change) -> int:
    """Cambia un post a mano e dice che cosa succede adesso."""
    with post_queue.Lock():
        queue = post_queue.load()
        if ident not in queue["items"]:
            post_queue.sync(queue, ident[:10])  # un giorno che nessun giro ha messo in coda, o che è già uscito dalla finestra
        if ident not in queue["items"]:
            print(f"{ident} non è in calendario. Gli ID di un giorno li dà «python3 -m pipelines.autoposter foglio AAAA-MM-GG»")
            return 1
        print(change(queue["items"][ident]))
        post_queue.save(queue)
    return 0


def mark_scheduled(item: dict, where: str) -> str:
    """Caricato altrove con il suo orario: il piano è cominciato, e da qui non parte un doppione."""
    if item["status"] == "published":
        raise ValueError(f"{item['id']} è già uscito")
    missing = post_queue.reasons(item, c.load_scripts(), post_queue.load())
    if missing:
        raise ValueError(f"{item['id']}: prima di caricarlo altrove, {'; '.join(missing)}")
    if item["status"] != "scheduled":
        post_queue.move(item, "ready")
        post_queue.move(item, "scheduled", f"programmato su {where}")
    item.update(via=where, reasons=[], in_flight=None, last_error=None)
    return f"{item['id']}: programmato su {where}, esce {clock(c.parse_dt(item['publish_at']))}. Quando è uscito: python3 -m pipelines.autoposter pubblicato {item['id']}"


def mark_published(item: dict, url: str | None = None, when=None) -> str:
    """Uscito a mano o da un altro strumento. L'ora conta: le metriche si leggono due giorni dopo e il verdetto guarda le prime 72 ore.
    Il link serve solo a leggere i numeri con le chiavi: porta al profilo, e la coda è seguita da git."""
    when = when or min(c.now(), c.parse_dt(item["publish_at"]))
    item.update(url=url, published_at=when.isoformat(), in_flight=None, last_error=None, reasons=[])
    item["remote_id"] = CONNECTORS[item["platform"]]().find(url) if url else None
    post_queue.move(item, "published", "a mano")
    return f"{item['id']}: segnato come uscito {clock(when)}. Se l'ora è un'altra, ripeti il comando con --quando AAAA-MM-GGTHH:MM"


def retry(item: dict) -> str:
    """Rimette in fila un post fallito. Se il suo orario è passato esce subito, qualunque cosa dica il calendario."""
    if item["status"] != "failed":
        raise ValueError(f"{item['id']} è {item['status']}: si rimette in fila solo un post fallito")
    item.update(attempts=0, next_try=None, in_flight=None, last_error=None, remote_id=None)
    when = c.parse_dt(item["publish_at"])
    if when <= c.now():
        item.update(publish_at=c.now().isoformat(), by_hand=True)
    post_queue.move(item, "ready", "riprova")
    missing = post_queue.reasons(item, c.load_scripts(), post_queue.load())
    return f"{item['id']}: di nuovo in fila, esce {'al prossimo giro' if item.get('by_hand') else clock(when)}" + (f". Prima però: {'; '.join(missing)}" if missing else "")


def approve(day: str) -> int:
    with post_queue.Lock():
        queue, scripts = post_queue.load(), c.load_scripts()
        post_queue.sync(queue)
        chosen = [i for i in queue["items"].values() if i["publish_at"][:10] == day]
        if not chosen:
            print(f"Nessun post in coda per {c.date_it(c.parse_day(day), prep='il')}: si approva fino a {post_queue.HORIZON_DAYS} giorni avanti")
            return 1
        for item in chosen:
            item["approved"] = c.now().isoformat()
        post_queue.refresh(queue, scripts)
        post_queue.save(queue)
    print(f"{len(chosen)} post del {day} approvati, {sum(i['status'] == 'ready' for i in chosen)} pronti a uscire")
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="python3 -m pipelines.autoposter", description="Produce, programma e pubblica.")
    sub = ap.add_subparsers(dest="cmd", required=True)
    one = sub.add_parser("tick", help="un giro: produce, pubblica ciò che è in orario")
    one.add_argument("--giorno", type=c.day_arg, help="prova generale di una giornata (AAAA-MM-GG, oggi o domani), non invia niente")
    one.add_argument("--senza-video", action="store_true", help="non produce i video mancanti")
    one.add_argument("--senza-commenti", action="store_true", help="pubblica soltanto (così gira su GitHub Actions)")
    loop = sub.add_parser("loop", help="resta acceso")
    loop.add_argument("--ogni", type=int, default=5, help="minuti fra un giro e l'altro")
    sub.add_parser("stato", help="elenco della coda")
    doc = sub.add_parser("doctor", help="chiavi presenti e mancanti")
    doc.add_argument("--online", action="store_true", help="prova le chiavi con una lettura")
    doc.add_argument("--scrivi-esempio", action="store_true", help="rigenera .env.example")
    foglio = sub.add_parser("foglio", help="testi e file per pubblicare a mano")
    foglio.add_argument("giorno", nargs="?", type=c.day_arg)
    foglio.add_argument("--json", action="store_true", help="i soli video, nella forma che serve a caricarli su Buffer")
    facts = sub.add_parser("fatti", help="fonti da ricontrollare prima della prima uscita")
    facts.add_argument("ids", nargs="*")
    facts.add_argument("--ok", action="store_true")
    sub.add_parser("approva", help="approva i post di un giorno").add_argument("giorno", type=c.day_arg)
    away = sub.add_parser("programmato", help="segna i post già caricati altrove con il loro orario")
    away.add_argument("ids", nargs="+")
    away.add_argument("--dove", default="Buffer")
    pub = sub.add_parser("pubblicato", help="segna un post uscito a mano")
    pub.add_argument("id")
    pub.add_argument("url", nargs="?", help="il link, solo se poi si leggono i numeri con le chiavi: il file della coda è seguito da git")
    pub.add_argument("--quando", type=moment_arg, help="ora vera di uscita, AAAA-MM-GGTHH:MM (se manca vale quella dello slot)")
    sub.add_parser("riprova", help="rimette in fila un post fallito: se il suo orario è passato esce al prossimo giro").add_argument("id")
    sub.add_parser("accesso", help="consenso ufficiale e salvataggio del token").add_argument("piattaforma", choices=sorted(oauth.LOGIN))
    args = ap.parse_args(argv)
    c.load_env()
    try:
        if args.cmd == "tick":
            print(f"{c.now():%Y-%m-%d %H:%M} {'LIVE' if is_live() and not args.giorno else 'DRY_RUN'}")
            if args.giorno:
                tick(args.giorno, not args.senza_video)
            else:
                round_trip(render=not args.senza_video, comments=not args.senza_commenti)
        elif args.cmd == "loop":
            while True:
                print(f"{c.now():%Y-%m-%d %H:%M} {'LIVE' if is_live() else 'DRY_RUN'}", flush=True)
                try:
                    round_trip()
                except (post_queue.Locked, ApiError) as exc:
                    print(f"  {mask(exc)}")
                time.sleep(args.ogni * 60)
        elif args.cmd == "stato":
            print(show_state(post_queue.load()))
        elif args.cmd == "doctor":
            if args.scrivi_esempio:
                c.write_text(c.P.root / ".env.example", credentials.env_example())
                print("scritto .env.example")
                return 0
            text, ready = credentials.doctor(args.online)
            print(text)
            return 0 if ready else 1
        elif args.cmd == "foglio":
            print(day_sheet(args.giorno or c.now().date().isoformat(), args.json))
        elif args.cmd == "fatti":
            return cmd_facts(args)
        elif args.cmd == "approva":
            return approve(args.giorno)
        elif args.cmd == "programmato":
            return max(edit(ident, lambda item: mark_scheduled(item, args.dove)) for ident in args.ids)
        elif args.cmd == "pubblicato":
            return edit(args.id, lambda item: mark_published(item, args.url, args.quando))
        elif args.cmd == "riprova":
            return edit(args.id, retry)
        elif args.cmd == "accesso":
            print(oauth.LOGIN[args.piattaforma]())
    except (ApiError, post_queue.Locked, ValueError) as exc:
        print(mask(exc))
        return 1
    except KeyboardInterrupt:
        return 0
    return 0


if __name__ == "__main__":
    sys.exit(main())
