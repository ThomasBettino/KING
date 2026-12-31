"""Pagine leggibili fatte dai dati: gli script di ogni settimana, i cataloghi, gli obiettivi, la matrice delle nicchie.

    python3 -m pipelines.pages      le riscrive tutte (lo fa già «python3 -m agents»)

I JSON comandano, le pagine seguono: un test si accorge se una resta indietro.
"""
from __future__ import annotations

import sys
from collections import defaultdict

from growth.analytics import okr
from growth.market_intel import score_niches
from pipelines import common as c

ROLES = {
    "setup": "premessa", "drop": "calo", "stage": "passaggio", "note": "nota", "conflict": "la lite", "side_a": "parla uno", "side_b": "parla l'altro", "numbers": "il conto", "twist": "colpo di scena", "payoff": "finale", "cta": "domanda",
}  # fmt: skip


def seconds(beat: dict) -> str:
    return f"{c.num_it(beat['start'], 1)}-{c.num_it(beat['end'], 1)}"


def dates() -> dict:
    """{id dello script: (giorno, slot)} dalla prima uscita in calendario; la versione solo TikTok segue quella principale."""
    out = {}
    for day in c.calendar_days():
        for slot in day["slots"]:
            for post in slot.get("posts", {}).values():
                out.setdefault(post.get("content_id", slot["content_id"]), (day["date"], slot))
            if slot.get("content_id"):
                out.setdefault(slot["content_id"], (day["date"], slot))
    return out


def lots() -> dict:
    """{numero della settimana: [script]} contando dal giorno 1. 0 = senza un giorno in calendario."""
    first, when, out = c.parse_day(c.day_one()), dates(), defaultdict(list)
    for sid, script in c.load_scripts().items():
        day = when.get(sid) or when.get(sid.rstrip("T"))
        out[(c.parse_day(day[0]) - first).days // 7 + 1 if day else 0].append((day[0] if day else "", sid, script))
    return {week: [(sid, script) for _, sid, script in sorted(rows, key=lambda r: r[:2])] for week, rows in sorted(out.items())}


def exit_line(sid: str, when: dict) -> str:
    """Quando esce e con quale hook su ogni piattaforma."""
    day, slot = when.get(sid) or when.get(sid.rstrip("T")) or ("", {})
    if not day:
        return "Senza un giorno in calendario."
    posts = [f"{c.PLATFORM_NAMES[p].split()[0]} {x['time']} con l'hook {x['hook']}" for p, x in slot["posts"].items() if p in c.on_air() and x.get("content_id", slot["content_id"]) == sid]
    date = c.parse_day(day)
    return f"Esce {c.WEEKDAYS[date.weekday()]} {c.date_it(date)}: {', '.join(posts)}. Test {slot['test_id']}."


def fact_line(fact: dict) -> str:
    """Un dato con la sua fonte. Gli indirizzi senza http sono file del repository, visti dalla cartella degli script."""
    url = fact.get("url", "")
    source = f"[{fact['source']}]({url if url.startswith('http') else '../../' + url})" if url else fact["source"]
    return f"{fact['claim']} ({source}, {fact['as_of']})" + (" **da ricontrollare**" if fact.get("recheck") else "")


def script_page(sid: str, script: dict, when: dict) -> str:
    out = [f"## {sid}. {script['title']}", "", f"«{c.FORMATS[script['format']]}», {c.num_it(c.duration(script), 1)} secondi. {exit_line(sid, when)}", ""]
    out += [c.md_table(["Hook", "Voce", "A schermo", "Schema"], [[k, h["voice"], " / ".join(h["screen"]), f"`{h['pattern']}`"] for k, h in script["hooks"].items()]), ""]
    out += [c.md_table(["Secondi", "Parte", "Voce", "A schermo"], [[seconds(b), ROLES.get(b["role"], b["role"]), b["voice"], " / ".join(b.get("screen", []))] for b in c.timeline(script, "A")[1:]]), ""]
    trigger, share = script["comment_trigger"], script["share_trigger"]
    if "cast" in script:
        out.append("- **Le due posizioni.** " + ". ".join(f"{person['name'].capitalize()}: «{person['wants'].lower()}»" for person in script["cast"].values()) + ".")
    else:
        out.append(f"- **Commento d'esempio, a schermo.** «{script['cta']['example']}»")
    out += [f"- **Loop.** {script['loop']}", f"- **Commenti.** {trigger['question']} (`{trigger['pattern']}`). Primo commento: {trigger['pinned']}", f"- **A chi si manda.** {share['send_to'][0].upper()}{share['send_to'][1:]}: {share['why']}."]
    for platform, copy in script["platforms"].items():
        text = f"{copy['title']} — {copy['description']}" if platform == "youtube" else f"{copy['caption']} {' '.join(copy['hashtags'])}"
        out.append(f"- **{c.PLATFORM_NAMES[platform]}.** {' '.join(text.split())}")
    out += ["- **Numeri e fonti.**", *(f"  - {fact_line(f)}" for f in script["facts"])]
    out += [f"- **Attenzione.** {x}" for x in script.get("risk_flags", [])]
    return "\n".join(out) + "\n"


def lot_page(week: int, scripts: list, when: dict) -> str:
    pending = sum(bool(f.get("recheck")) for _, s in scripts for f in s["facts"])
    title = f"# Lotto {week:02d}, {len(scripts)} script" if week else f"# Script senza una data, {len(scripts)}"
    intro = "Lo scrive `python3 -m pipelines.pages` dai file JSON di questa cartella: le correzioni si fanno là. I secondi sono quelli con l'hook A; nel video li fissa la voce, frase per frase."
    if pending:
        intro += f" Fatti da riaprire prima di pubblicare: {pending}, si confermano con `python3 -m pipelines.autoposter fatti ID --ok`."
    index = c.md_table(["Script", "Titolo", "Format", "Durata"], [[f"[{sid}](#{sid.lower()}-{slug(s['title'])})", s["title"], c.FORMATS[s["format"]], f"{c.num_it(c.duration(s), 1)} s"] for sid, s in scripts])
    return "\n".join([title, "", intro, "", index, "", *(script_page(sid, s, when) for sid, s in scripts)])


def slug(text: str) -> str:
    """Ancora di un titolo come la calcola GitHub."""
    return "".join(ch if ch.isalnum() or ch in "-_" else "-" if ch == " " else "" for ch in text.lower())


def catalogues() -> dict:
    """Blocchi di viral_formats.md: ossature, aperture, inneschi dei commenti."""
    shapes = c.read_json(c.P.growth / "library" / "structures.json")["formats"]
    hooks, triggers = c.read_json(c.P.intel / "hook_patterns.json")["patterns"], c.read_json(c.P.intel / "comment_triggers.json")["patterns"]
    beats = []
    for ident, shape in shapes.items():
        rows = [["hook" if b["role"] == "hook" else ROLES[b["role"]], f"{c.num_it(b['seconds'][0], 1)}-{c.num_it(b['seconds'][1], 1)} s", {(1, 1): "una volta", (0, 1): "facoltativa"}.get(tuple(b["times"]), f"da {b['times'][0]} a {b['times'][1]} volte"), b["job"]] for b in shape["beats"]]
        beats += [f"**{shape['name']}** (`{ident}`, {shape['video_seconds'][0]}-{shape['video_seconds'][1]} secondi). {shape['promise']} {shape['picture']}", "", c.md_table(["Parte", "Durata", "Quante", "Che cosa deve fare"], rows), "", f"Loop: {shape['loop'][0].lower()}{shape['loop'][1:]}", ""]
    return {
        "ossature": "\n".join(beats).rstrip(),
        "aperture": c.md_table(["Schema", "Perché ferma", "Esempio", "Quando fallisce", "Allora"], [[f"`{p['id']}`", p["mechanism"], p["example"], p["fails_when"], p["if_it_fails"]] for p in hooks]),
        "inneschi": c.md_table(["Innesco", "Che cosa chiede", "Esempio", "Il rischio", "La prova prima di usarlo"], [[f"`{p['id']}`", p["what"], p["question"], p["risk"], p["test"]] for p in triggers]),
    }


def pages() -> dict:
    """{percorso: testo} di tutte le pagine, come dovrebbero essere adesso. Una pagina cancellata o una tabella tolta a mano restano così."""
    when, out = dates(), {}
    for week, scripts in lots().items():
        out[c.P.scripts / (f"LOTTO-{week:02d}.md" if week else "LOTTO-senza-data.md")] = lot_page(week, scripts, when)
    for path, blocks in ((c.P.intel / "viral_formats.md", catalogues()), (c.P.intel / "niche_matrix.md", score_niches.tables(score_niches.load())), (c.P.goals, okr.tables())):
        if path.exists():
            text = path.read_text(encoding="utf-8")
            for name, body in blocks.items():
                text = c.replace_block(text, name, body) if f"<!-- AUTO:{name} -->" in text else text
            out[path] = text
    return out


def write() -> list:
    """Riscrive solo le pagine cambiate e ne ritorna i percorsi."""
    changed = {path: text for path, text in pages().items() if not path.exists() or path.read_text(encoding="utf-8") != text}
    for path, text in changed.items():
        c.write_text(path, text)
    return list(changed)


def main() -> int:
    changed = write()
    print("\n".join(f"Riscritta {c.rel(p)}" for p in changed) or "Tutte le pagine erano già aggiornate")
    return 0


if __name__ == "__main__":
    sys.exit(main())
