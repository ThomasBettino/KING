#!/usr/bin/env python3
"""Genera Reel, caroselli, storie e avatar del Tribunale delle Piccole Cose da contenuti.json (serve Pillow + ffmpeg)."""
import json
import subprocess
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

QUI = Path(__file__).parent
OUT = QUI / "media"
FONT = QUI / "fonts"
NOTTE, CREMA, LIME, CORALLO = "#14121F", "#F7F3E9", "#C8F545", "#FF6B4A"
TEMI = [(NOTTE, CREMA, LIME), (LIME, NOTTE, NOTTE), (CORALLO, NOTTE, NOTTE), (CREMA, NOTTE, CORALLO)]
FPS = 30


def font(nome, px):
    return ImageFont.truetype(str(FONT / f"{nome}.woff2"), px)


def anton(px):
    return font("anton-latin-400-normal", px)


def sans(px, bold=False):
    return font(f"dm-sans-latin-{700 if bold else 400}-normal", px)


def a_capo(d, testo, f, larghezza):
    righe = []
    for blocco in testo.split("\n"):
        riga = ""
        for parola in blocco.split():
            prova = f"{riga} {parola}".strip()
            if d.textlength(prova, font=f) <= larghezza or not riga:
                riga = prova
            else:
                righe.append(riga)
                riga = parola
        righe.append(riga)
    return righe


def titolo_adatto(d, testo, larghezza, massimo=128):
    """Il corpo più grande che rispetta gli a capo voluti dall'autore."""
    px = massimo
    while px > 60 and any(d.textlength(r, font=anton(px)) > larghezza for r in testo.split("\n")):
        px -= 4
    return anton(px), px


def blocco(d, x, y, larghezza, titolo, sotto, colore, accento, centro_y=None):
    f, px = titolo_adatto(d, titolo, larghezza)
    righe = a_capo(d, titolo, f, larghezza)
    fs = sans(46)
    sotto_righe = a_capo(d, sotto, fs, larghezza) if sotto else []
    alto = len(righe) * px * 1.16 + (70 + len(sotto_righe) * 62 if sotto else 0)
    if centro_y:
        y = centro_y - alto / 2
    d.rectangle([x, y - 46, x + 120, y - 30], fill=accento)
    for r in righe:
        d.text((x, y), r, font=f, fill=colore)
        y += px * 1.16
    y += 50
    for r in sotto_righe:
        d.text((x, y), r, font=fs, fill=colore)
        y += 62


def firma(d, x, y, colore):
    d.text((x, y), "IL TRIBUNALE DELLE PICCOLE COSE", font=anton(38), fill=colore)


def carosello(c):
    cartella = OUT / "caroselli" / c["id"]
    cartella.mkdir(parents=True, exist_ok=True)
    n = len(c["slide"])
    for i, (titolo, sotto) in enumerate(c["slide"]):
        sfondo, testo, accento = TEMI[0] if i % 2 == 0 else TEMI[3]
        if i == n - 1:
            sfondo, testo, accento = TEMI[1]
        img = Image.new("RGB", (1080, 1350), sfondo)
        d = ImageDraw.Draw(img)
        blocco(d, 90, 0, 900, titolo, sotto, testo, accento, centro_y=650)
        firma(d, 90, 1220, testo)
        d.text((990, 1250), f"{i + 1}/{n}", font=sans(34, True), fill=testo, anchor="rm")
        img.save(cartella / f"{i + 1:02d}.jpg", quality=92)


def storia(s, i):
    sfondo, testo, accento = TEMI[i % len(TEMI)]
    img = Image.new("RGB", (1080, 1920), sfondo)
    d = ImageDraw.Draw(img)
    blocco(d, 90, 0, 900, s["titolo"], "", testo, accento, centro_y=620)
    # area libera per lo sticker da aggiungere nell'app (tipo di sticker nel JSON)
    firma(d, 90, 1650, testo)
    (OUT / "storie").mkdir(parents=True, exist_ok=True)
    img.save(OUT / "storie" / f"{s['id']}.jpg", quality=92)


def reel(r):
    (OUT / "reel").mkdir(parents=True, exist_ok=True)
    out = OUT / "reel" / f"{r['id']}.mp4"
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "1080x1920",
           "-r", str(FPS), "-i", "-", "-f", "lavfi", "-i", "anullsrc=r=44100:cl=stereo", "-shortest",
           "-c:v", "libx264", "-preset", "medium", "-crf", "20", "-pix_fmt", "yuv420p", "-c:a", "aac",
           "-movflags", "+faststart", str(out)]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    totale = sum(s[2] for s in r["scene"])
    passato = 0.0
    for i, (titolo, sotto, durata) in enumerate(r["scene"]):
        sfondo, testo, accento = TEMI[i % len(TEMI)]
        piano = Image.new("RGB", (1080, 1920), sfondo)
        # margini: in alto e in basso l'interfaccia di Instagram copre il video
        blocco(ImageDraw.Draw(piano), 90, 0, 860, titolo, sotto, testo, accento, centro_y=880)
        frames = round(durata * FPS)
        for k in range(frames):
            entra = min(1.0, k / 6)  # 0,2 s di ingresso; la prima scena è subito leggibile
            dy = 0 if i == 0 else round((1 - entra) ** 3 * 90)
            img = Image.new("RGB", (1080, 1920), sfondo)
            img.paste(piano, (0, dy))
            d = ImageDraw.Draw(img)
            d.rectangle([0, 0, 1080 * (passato + k / FPS) / totale, 12], fill=accento)
            firma(d, 90, 1420, testo)
            p.stdin.write(img.tobytes())
            if i == 0 and k == 0:
                (OUT / "copertine").mkdir(exist_ok=True)
                img.save(OUT / "copertine" / f"{r['id']}.jpg", quality=92)
        passato += durata
    p.stdin.close()
    if p.wait():
        raise SystemExit(f"ffmpeg fallito per {r['id']}")


def avatar():
    """Martelletto del giudice, leggibile anche a 110 px."""
    martello = Image.new("RGBA", (1080, 1080))
    d = ImageDraw.Draw(martello)
    d.rounded_rectangle([290, 260, 790, 500], 50, fill=LIME)
    d.rounded_rectangle([495, 480, 585, 900], 45, fill=LIME)
    img = Image.new("RGB", (1080, 1080), NOTTE)
    ruotato = martello.rotate(35, resample=Image.BICUBIC, center=(540, 540))
    img.paste(ruotato, (0, -20), ruotato)
    ImageDraw.Draw(img).rounded_rectangle([250, 830, 640, 900], 30, fill=CREMA)
    img.save(OUT / "avatar.jpg", quality=95)


if __name__ == "__main__":
    dati = json.loads((QUI / "contenuti.json").read_text(encoding="utf-8"))
    OUT.mkdir(exist_ok=True)
    avatar()
    for c in dati["caroselli"]:
        carosello(c)
    for i, s in enumerate(dati["storie"]):
        storia(s, i)
    for r in dati["reel"]:
        reel(r)
    print("Fatto:", sum(1 for f in OUT.rglob("*") if f.is_file()), "file in", OUT)
