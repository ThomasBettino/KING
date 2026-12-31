"""Anteprima dei video in partenza: una pagina da guardare, anche dal telefono, prima di dire «vai».

    python3 -m apps.preview 2027-01-01 2027-01-05 [--guida LINK]     scrive apps/anteprima/: pagina, copie leggere dei video, copertine

Una storia per riquadro, con il primo dei suoi post a uscire; orari, testi e primo commento sono quelli della coda. La cartella resta
fuori da git: si apre con un doppio clic, oppure si pubblica come pagina privata. Dentro c'è anche voci.json, con le frasi già lette:
se i video si perdono, «python3 -m pipelines.video_factory --riprendi-voci FILE» li fa rifare con la stessa voce approvata.
"""
from __future__ import annotations

import argparse
import base64
import html
import json
import shutil
import subprocess
import sys
from pathlib import Path

from PIL import Image

from pipelines import common as c
from pipelines import launch
from pipelines.autoposter import scheduler
from pipelines.video_factory import factory

HERE = Path(__file__).parent
FONT = c.REPO_ROOT / "pipelines" / "assets" / "fonts" / "Anton-Regular.ttf"
SIGN = c.REPO_ROOT / "growth" / "library" / "segno.png"
LIGHT = ["-vf", "scale=720:-2", "-c:v", "libx264", "-preset", "medium", "-crf", "28", "-pix_fmt", "yuv420p", "-movflags", "+faststart", "-c:a", "aac", "-b:a", "80k", "-ac", "1"]


def stories(day: str) -> list:
    """Le storie di un giorno nell'ordine in cui escono: titolo, post e che cosa manca ancora."""
    scripts, found = c.load_scripts(), {}
    for post in json.loads(scheduler.day_sheet(day, as_json=True)):
        found.setdefault(Path(post["video"]).parent.name.rsplit("_", 1)[0], []).append(post)
    out = []
    for content, posts in found.items():
        posts.sort(key=lambda p: p["publish_at"])
        title = scripts[content]["platforms"].get("youtube", {}).get("title") or scripts[content]["title"]
        out.append({"id": content, "title": title, "posts": posts, "missing": sorted({r for p in posts for r in p["reasons"]})})
    return sorted(out, key=lambda s: s["posts"][0]["publish_at"])


def light(folder: Path, out: Path) -> str:
    """Copia leggera del video e copertina piccola: si rifanno solo se il video è cambiato."""
    video, cover = out / f"{folder.name}.mp4", out / f"{folder.name}.jpg"
    if not video.exists() or video.stat().st_mtime < (folder / "video.mp4").stat().st_mtime:
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(folder / "video.mp4"), *LIGHT, str(video)], check=True)
        with Image.open(folder / "cover.jpg") as image:
            image.convert("RGB").resize((540, 960), Image.LANCZOS).save(cover, quality=80)
    return folder.name


def texts(posts: list) -> str:
    """Quello che si legge sotto ogni post; il primo commento una volta sola, se è uguale per tutti."""
    said = {p["first_comment"] for p in posts}
    parts = [(c.PLATFORM_NAMES[p["platform"]], "\n\n".join(filter(None, [p.get("title"), p["text"], p["first_comment"] and len(said) > 1 and f"Primo commento: {p['first_comment']}"]))) for p in posts]
    if len(said) == 1 and any(said):
        parts.append(("Il nostro primo commento", *said))
    return "".join(f"<h4>{html.escape(name)}</h4><p>{html.escape(text)}</p>" for name, text in parts)


def block(story: dict, name: str) -> str:
    title = html.escape(story["title"])
    hours = "".join(f"<li><b>{p['publish_at'][11:16]}</b> {c.PLATFORM_NAMES[p['platform']]}</li>" for p in story["posts"])
    return (
        f'<article><video controls playsinline preload="none" poster="{name}.jpg" src="{name}.mp4" width="720" height="1280" aria-label="{title}"></video>'
        f'<h3>{title}</h3><ul class="ore">{hours}</ul><details><summary>I testi dei post</summary>{texts(story["posts"])}</details></article>'
    )


def build(first: str, last: str, guide: str = "") -> tuple:
    """(cartella, storie in pagina, storie che aspettano ancora qualcosa)."""
    out = c.P.root / "apps" / "anteprima"
    out.mkdir(parents=True, exist_ok=True)
    start, days, shown, waiting, posts = c.parse_day(first), [], [], [], 0
    for day in c.day_range(start, (c.parse_day(last) - start).days + 1):
        blocks = []
        for story in stories(day.isoformat()):
            if story["missing"]:
                waiting.append(story)
                continue
            blocks.append(block(story, light(c.P.root / Path(story["posts"][0]["video"]).parent, out)))
            shown.append(story)
            posts += len(story["posts"])
        if blocks:
            days.append(f'<section class="giorno"><h2><span><b>{c.WEEKDAYS[day.weekday()].capitalize()}</b> {c.date_it(day)}</span></h2><div class="storie">\n' + "\n".join(blocks) + "\n</div></section>")
    title = f"I video {c.date_it(start, prep='del')}" if first == last else f"I video {c.date_it(start, prep='dal').removesuffix(' ' + c.MONTHS[start.month - 1]) if first[:7] == last[:7] else c.date_it(start, prep='dal')} {c.date_it(c.parse_day(last), prep='al')}"
    count = f"{len(shown)} {'storia' if len(shown) == 1 else 'storie'}, {posts} post"
    air = [c.PLATFORM_NAMES[p].split()[0] for p in c.on_air()]
    where = " e ".join(filter(None, [", ".join(air[:-1]), air[-1]]))
    lead = f"{count}. " + (f"Su {where} ogni storia comincia in modo diverso: qui ne vedi uno. " if len(air) > 1 else "") + "Guardali con l'audio."
    yes = "scrivimi «vai» nella chat."
    if not launch.started():
        yes = (f'apri i social con <a href="{html.escape(guide)}">la guida</a>, poi ' if guide.startswith("https://") else "apri i social, poi ") + yes
    page = (HERE / "anteprima.template.html").read_text(encoding="utf-8")
    for key, value in {
        "__FONT__": base64.b64encode(FONT.read_bytes()).decode(), "__TITLE__": html.escape(title), "__LEAD__": html.escape(lead), "__DAYS__": "\n".join(days),
        "__SEARCH__": html.escape(f"Anteprima di {len(shown)} video verticali per {where}, da guardare prima che escano. Fra gli altri: {'; '.join(s['title'] for s in shown[:5])}. Per ogni video ci sono orari, testi dei post e primo commento."),
        "__YES__": yes,
    }.items():  # fmt: skip
        page = page.replace(key, value)
    c.write_text(out / "index.html", page)
    shutil.copy(SIGN, out / SIGN.name)
    factory.save_voices([Path(p["video"]).parent.name.rsplit("_", 1) for s in shown for p in s["posts"]], out / "voci.json")
    for old in [*out.glob("*.mp4"), *out.glob("*.jpg")]:  # i video usciti dal periodo non restano nella cartella
        if f'src="{old.stem}.mp4"' not in page:
            old.unlink()
    return out, shown, waiting


def main(argv: list | None = None) -> int:
    ap = argparse.ArgumentParser(prog="python3 -m apps.preview", description="Una pagina con i video in partenza, da guardare prima di dire «vai».")
    ap.add_argument("primo", help="primo giorno, AAAA-MM-GG")
    ap.add_argument("ultimo", nargs="?", help="ultimo giorno; se manca, solo il primo")
    ap.add_argument("--guida", default="", metavar="LINK", help="pagina con le istruzioni per aprire i social")
    args = ap.parse_args(argv)
    out, shown, waiting = build(args.primo, args.ultimo or args.primo, args.guida)
    print(f"Anteprima: {c.rel(out / 'index.html')}, {len(shown)} storie, {sum(f.stat().st_size for f in out.iterdir()) / 1e6:.0f} MB")
    for story in waiting:
        print(f"  resta fuori {story['id']}: {'; '.join(story['missing'])}")
    return 0 if shown else 1


if __name__ == "__main__":
    c.load_env()
    sys.exit(main())
