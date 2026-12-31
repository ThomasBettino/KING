"""Regia: script JSON + hook -> growth/media_ready/{video_id}/ con video, copertina, sottotitoli, metadati.

    python3 -m pipelines.video_factory QR-001 --hook A
    python3 -m pipelines.video_factory QR-001 --hook tutti --voce edge
    python3 -m pipelines.video_factory --test          growth/media_ready/test_001.mp4
    python3 -m pipelines.video_factory --scarica-voce  voce gratuita Kokoro, una volta sola
    python3 -m pipelines.video_factory --riprendi-voci FILE   le frasi già lette, salvate da apps.preview
"""
from __future__ import annotations

import argparse
import copy
import hashlib
import json
import multiprocessing
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

from pipelines import common as c
from pipelines import validate
from pipelines.video_factory import captions, qa, scenes, sound, stock, voice
from pipelines.video_factory.presets import DIGEST, RHYTHM, VIDEO

GAP = RHYTHM["gap_s"]  # respiro fra un beat e il successivo
HOLD = RHYTHM["hold_s"]  # tempo in più per leggere
MIN_BEAT = RHYTHM["min_beat_s"]
COVER_AT = RHYTHM["cover_at_s"]  # tutte le righe dell'hook sono entrate
VOICE_ROLE = {"side_a": "a", "side_b": "b"}
QUOTE = re.compile(r"«[^»]+»")
FORMAT_VERSION = 9  # cambia quando cambia la grafica: i video vecchi risultano da rifare


def missing_tool() -> str | None:
    """Che cosa installare prima di poter montare un video."""
    if shutil.which("ffmpeg") and shutil.which("ffprobe"):
        return None
    return "Manca ffmpeg, che monta i video: sudo apt install ffmpeg (Mac: brew install ffmpeg, Windows: winget install ffmpeg)"


def video_id(content_id: str, hook: str) -> str:
    return f"{content_id}_{hook}"


def folder(content_id: str, hook: str) -> Path:
    return c.P.media / video_id(content_id, hook)


def script_hash(script: dict) -> str:
    """Impronta di ciò che finisce nel video: se cambia, il video va rifatto."""
    seen = {k: script.get(k) for k in ("format", "topic", "stake", "hooks", "body", "payoff", "cta", "cast", "data", "source_line")}
    seen["trigger"] = script["comment_trigger"]["pattern"]  # decide se la domanda finale mostra lo scontrino
    return hashlib.sha256(json.dumps([FORMAT_VERSION, DIGEST, seen], sort_keys=True, ensure_ascii=False).encode()).hexdigest()[:16]


# --- voce e tempi ----------------------------------------------------------------

def turns(script: dict, beat: dict) -> list:
    """[(frase, voce)] di un beat: una sola, tranne nell'apertura CONFLITTO_DIRETTO, che è un botta e risposta."""
    cast = script.get("cast", {})
    if beat["role"] in VOICE_ROLE:
        return [(beat["voice"], cast[VOICE_ROLE[beat["role"]]].get("voice", "n"))]
    if beat.get("pattern") == "CONFLITTO_DIRETTO":
        return [(line, cast[side].get("voice", "n")) for side, line in zip("ab", QUOTE.findall(beat["voice"]))]
    return [(beat["voice"], "n")]


def lines(script: dict, beats: list) -> list:
    """Per ogni beat [(frase, voce, frase prima, frase dopo)]: chi legge sa che cosa c'è intorno, e l'intonazione non riparte da capo.

    Valgono solo le frasi vicine della stessa voce. L'apertura non fa mai da «prima»: ce ne sono tre, e il corpo si legge una volta sola.
    """
    said = [turns(script, b) for b in beats]
    alone = [x[0] if len(x) == 1 else ("", "") for x in said]

    def near(i: int, role: str) -> str:
        return alone[i][0] if 0 < i < len(alone) and alone[i][1] == role else ""

    return [[(text, role, near(i - 1, role), near(i + 1, role)) for text, role in x] for i, x in enumerate(said)]


def speak(script: dict, hook: str, wanted: str):
    """Voce di tutti i beat con lo stesso motore; se una voce di riserva si blocca si passa alla successiva."""
    beats = c.timeline(script, hook)
    texts = [b["voice"] for b in beats]
    human = voice.recorded(script["id"], hook, texts) if wanted in ("auto", "umana") else None
    if human:
        return beats, human, {"engine": "voce registrata", "synthetic": False, "draft": False, "licence": "Voce propria", "voices": {}}
    if wanted == "umana":
        raise voice.VoiceError(f"manca la registrazione: growth/scripts/vo/{script['id']}_hook{hook}.wav e {script['id']}_corpo.wav")
    errors, old = [], {p.get("voice") for p in script.get("cast", {}).values() if p.get("age") == "anziano"}
    for engine in voice.candidates(wanted):
        try:
            said = [voice.join([voice.aged(voice.synth(engine, *line)) if line[1] in old else voice.synth(engine, *line) for line in beat]) for beat in lines(script, beats)]
            info = {"engine": engine.name, "synthetic": True, "draft": voice.reserve(engine), "licence": engine.licence, "voices": engine.voices}
            if errors:
                info["skipped"] = errors
            return beats, said, info
        except Exception as exc:
            errors.append(f"{engine.name}: " + ("" if isinstance(exc, voice.VoiceError) else f"{type(exc).__name__}: ") + str(exc)[:200])
            print(f"  voce {errors[-1]}")
    raise voice.VoiceError("; ".join(errors) or voice.advice())


def save_voices(videos: list, path) -> tuple:
    """Le frasi dei video [(id, apertura)] in un file, per rifarli uguali su un altro computer: (salvate, mai lette)."""
    engine, scripts = voice.ENGINES[voice.VOICE["engine"]](), c.load_scripts()
    return voice.pack([(engine, *line) for sid, hook in videos for beat in lines(scripts[sid], c.timeline(scripts[sid], hook)) for line in beat], path)


def retime(beats: list, said: list) -> list:
    """Durate reali prese dall'audio. Restituisce [(secondo, campioni)] per il mix."""
    clock, track = 0.0, []
    for b, speech in zip(beats, said):
        length = max(speech.seconds + GAP + HOLD.get(b["role"], 0.0), MIN_BEAT.get(b["role"], 1.0))
        b["start"], b["end"] = round(clock, 3), round(clock + length, 3)
        shift = b["start"] + 0.02
        words = [voice.Word(w.text, w.start + shift, w.end + shift) for w in speech.words]
        b["words"] = [{"text": w.text, "start": round(w.start, 3), "end": round(w.end, 3)} for w in words]
        b["chunks"] = captions.chunk_words(words, b["end"])
        track.append((shift, speech.samples))
        clock = b["end"]
    return track


# --- fotogrammi in parallelo -------------------------------------------------------

_SCENE = None


def _scene(script, hook, beats, broll_dir, fps):
    return scenes.Scene(script, hook, beats, stock.Broll(broll_dir) if broll_dir else None, fps)


def _start_worker(make, args):
    global _SCENE
    _SCENE = make(*args)


def _render(second: float) -> bytes:
    return _SCENE.frame(second).tobytes()


def encode(make, args: tuple, total: float, fps: int, audio, out) -> None:
    """make(*args) costruisce, in ogni processo, un oggetto con frame(secondo) -> immagine."""
    frames = int(round(total * fps))
    cmd = [
        "ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{scenes.W}x{scenes.H}", "-r", str(fps), "-i", "pipe:0", "-i", str(audio),
        "-vf", "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p", "-c:v", "libx264", "-preset", VIDEO["x264_preset"], "-crf", str(VIDEO["crf"]), "-maxrate", VIDEO["maxrate"], "-bufsize", VIDEO["bufsize"],
        "-profile:v", VIDEO["profile"], "-g", str(fps * VIDEO["keyframe_s"]), "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-color_range", "tv",
        "-c:a", "aac", "-b:a", VIDEO["audio_bitrate"], "-ar", str(voice.RATE), "-t", f"{total:.3f}", "-movflags", "+faststart", str(out),
    ]  # fmt: skip
    workers = max(1, min(os.cpu_count() or 1, 8))
    ffmpeg = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    try:
        with multiprocessing.Pool(workers, _start_worker, (make, args)) as pool:
            for first in range(0, frames, workers * 6):  # a blocchi: la memoria resta limitata
                for data in pool.map(_render, [i / fps for i in range(first, min(first + workers * 6, frames))]):
                    ffmpeg.stdin.write(data)
        ffmpeg.stdin.close()
        if ffmpeg.wait():
            raise RuntimeError("ffmpeg non ha completato la codifica")
    finally:
        if ffmpeg.poll() is None:
            ffmpeg.kill()


# --- un video ------------------------------------------------------------------

def with_credit(platforms: dict, clip: dict | None) -> dict:
    """Pexels e Pixabay chiedono di citare la fonte della clip: la riga va in fondo ai testi."""
    if not clip:
        return platforms
    out = copy.deepcopy(platforms)
    for name, texts in out.items():
        line = f"\n\nClip: {clip['author']} / {clip['provider']}"
        if name == "youtube":
            texts["description"] += f"{line} {clip['page']}"
        elif name == "instagram":
            texts["caption"] += line
    return out


def papers(script: dict, hook: str, beats: list, clip: dict | None) -> dict:
    """I metadati che non dipendono dalle immagini: testi per le piattaforme e prova della settimana."""
    test = c.tests_by_content().get(script["id"], {})
    return {
        "title": script["title"],
        "test": {"id": test["id"], "problems": validate.test_problems(script, hook, test["rule"], beats)} if "rule" in test else None,
        "platforms": with_credit(script["platforms"], clip),
    }


def refresh_papers(script: dict, hook: str) -> bool:
    """Una didascalia corretta dopo il montaggio: il video resta, si riscrivono i metadati. True se erano vecchi."""
    path = folder(script["id"], hook) / "metadata.json"
    meta = qa.load_metadata(path.parent)
    fresh = papers(script, hook, meta["beats"], meta.get("stock"))
    if all(meta.get(k) == v for k, v in fresh.items()):
        return False
    c.write_json(path, {**meta, **fresh})
    return True


def build(script: dict, hook: str, engine: str = "auto", use_stock: bool = True, fps: int = VIDEO["fps"], out_dir=None) -> dict:
    """Produce la cartella del video e restituisce i metadati."""
    report = validate.check_script(script)
    if not report.ok:
        raise ValueError(f"{script['id']} non valido: {report.errors[0]}")
    started = time.time()
    beats, said, voice_info = speak(script, hook, engine)
    track = retime(beats, said)
    total = beats[-1]["end"]
    vid = video_id(script["id"], hook)
    out_dir = Path(out_dir or folder(script["id"], hook))
    out_dir.parent.mkdir(parents=True, exist_ok=True)

    with tempfile.TemporaryDirectory(dir=out_dir.parent, prefix=f".{vid}.") as tmp:
        tmp = Path(tmp)
        clip = stock.find_clip(script["stock_query"]) if use_stock and script.get("stock_query") else None
        broll_dir = None
        if clip:
            until = max(b["end"] for b in beats if b["role"] in scenes.BROLL_ROLES)
            stock.Broll.extract(clip["path"], tmp / "broll", until, fps)
            broll_dir = str(tmp / "broll")
        loudness = sound.master(sound.mix(track, beats, script["format"], total, scenes.cuts(beats)), tmp / "audio.wav")
        encode(_scene, (script, hook, beats, broll_dir, fps), total, fps, tmp / "audio.wav", tmp / "video.mp4")
        scenes.cover(script, hook).save(tmp / "cover.jpg", quality=92, subsampling=0)
        (tmp / "captions.srt").write_text(captions.srt(beats), encoding="utf-8")
        checks = qa.check(tmp / "video.mp4", script["format"], loudness)
        if beats[0]["end"] > validate.MAX_HOOK_S + validate.SPARE_S:
            checks["warnings"].append(f"apertura di {c.num_it(beats[0]['end'], 1)} s, massimo {c.num_it(validate.MAX_HOOK_S, 1)}")

        blockers = list(checks["errors"])
        if voice_info["draft"]:
            blockers.append(f"voce di riserva ({voice_info['engine']}): si pubblica solo con {voice.label()} o con una voce registrata")
        cut_times = scenes.cuts(beats) + [total]
        meta = {
            "schema_version": "2026.1",
            "video_id": vid,
            "content_id": script["id"],
            "hook": hook,
            "format": script["format"],
            "niche": script["niche"],
            "created_at": c.now().isoformat(),
            "script_hash": script_hash(script),
            "publishable": not blockers,
            "blockers": blockers,
            "ai_generated": voice_info["synthetic"],
            "cover_ms": int(min(COVER_AT, beats[0]["end"] - 0.1) * 1000),
            "voice": voice_info,
            "captions": {"burned": True, "timing": sorted({s.timing for s in said}), "file": "captions.srt"},
            "stock": {k: clip[k] for k in ("provider", "page", "author", "id")} if clip else None,
            "longest_shot_s": round(max(b - a for a, b in zip(cut_times, cut_times[1:])), 2),
            "silence_removed_s": round(sum(s.cut for s in said), 2),
            "loudness": loudness,
            "file": checks,
            "beats": [{"role": b["role"], "start": b["start"], "end": b["end"], "voice": b["voice"], "words": b["words"]} for b in beats],
            **papers(script, hook, beats, clip),
        }
        out_dir.mkdir(parents=True, exist_ok=True)
        for name in ("video.mp4", "cover.jpg", "captions.srt"):
            os.replace(tmp / name, out_dir / name)
        c.write_json(out_dir / "metadata.json", meta)
    meta["render_seconds"] = round(time.time() - started, 1)
    return meta


def is_current(script: dict, hook: str) -> bool:
    """True se il video c'è già, è integro, corrisponde allo script di oggi e non aspetta la voce scelta."""
    meta = qa.load_metadata(folder(script["id"], hook))
    path = folder(script["id"], hook) / "video.mp4"
    if not (meta and path.exists() and meta["script_hash"] == script_hash(script) and path.stat().st_size == meta["file"]["size_bytes"]):
        return False
    if meta["voice"]["synthetic"] and voice.recordings(script["id"], hook):
        return False  # è arrivata la registrazione di una persona
    return not (meta["voice"].get("draft") and voice.publishable())


def make_test(engine: str = "auto") -> dict:
    """Prova da idea a file: growth/media_ready/test_001.mp4, copertina e metadati."""
    script = c.load_scripts()["QR-001"]
    meta = build(script, "A", engine)
    source = folder("QR-001", "A")
    for name, target in (("video.mp4", "test_001.mp4"), ("cover.jpg", "test_001_cover.jpg"), ("metadata.json", "test_001_metadata.json")):
        shutil.copyfile(source / name, c.P.media / target)
    return meta


def describe(meta: dict) -> str:
    f = meta["file"]
    state = "pubblicabile" if meta["publishable"] else "NON pubblicabile: " + "; ".join(meta["blockers"])
    if meta["test"]:
        state += f", prova {meta['test']['id']} " + (f"NON applicata: {'; '.join(meta['test']['problems'])}" if meta["test"]["problems"] else "applicata")
    if f["warnings"]:
        state += ". Attenzione: " + "; ".join(f["warnings"])
    return (
        f"{meta['video_id']}: {f['width']}x{f['height']} {f['fps']:g} fps, {f['duration_s']} s, {f['size_bytes'] / 1e6:.1f} MB, "
        f"{meta['loudness']['lufs']} LUFS, inquadratura più lunga {meta['longest_shot_s']} s, voce {meta['voice']['engine']}, {state}"
    )


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="python3 -m pipelines.video_factory", description="Da script a video finito.")
    ap.add_argument("ids", nargs="*", help="id degli script, per esempio QR-001")
    ap.add_argument("--hook", default="A", choices=["A", "B", "C", "tutti"])
    ap.add_argument("--voce", default="auto", choices=["auto", "umana", *voice.ENGINES])
    ap.add_argument("--fps", type=int, default=VIDEO["fps"], choices=[30, 60])
    ap.add_argument("--senza-stock", action="store_true")
    ap.add_argument("--rifai", action="store_true", help="rigenera anche i video già pronti")
    ap.add_argument("--test", action="store_true", help="genera growth/media_ready/test_001.mp4")
    ap.add_argument("--scarica-voce", action="store_true", help="scarica una volta la voce gratuita Kokoro (350 MB)")
    ap.add_argument("--riprendi-voci", metavar="FILE", help="rimette nella cache le frasi già lette: gli stessi video si rifanno senza chiedere di nuovo la voce")
    args = ap.parse_args(argv)
    c.load_env()
    if args.riprendi_voci:
        try:
            print(f"Voci riprese: {voice.unpack(args.riprendi_voci)}")
        except (voice.VoiceError, OSError, ValueError, KeyError) as exc:
            print(f"voci non riprese: {exc}")
            return 1
    if args.scarica_voce:
        kokoro = voice.Kokoro()
        try:
            if kokoro.no_package():
                raise voice.VoiceError(kokoro.no_package())
            kokoro.download()
        except (voice.VoiceError, OSError) as exc:
            print(f"voce non scaricata: {exc}")
            return 1
    if (args.test or args.ids) and missing_tool():
        print(missing_tool())
        return 1
    if args.test:
        print(describe(make_test(args.voce)))
    if args.test or args.scarica_voce or (args.riprendi_voci and not args.ids):
        return 0
    if not args.ids:
        ap.error("indica almeno uno script, oppure --test")
    scripts, failed = c.load_scripts(), 0
    for sid in args.ids:
        if sid not in scripts:
            print(f"{sid}: script non trovato")
            failed += 1
            continue
        for hook in c.HOOKS if args.hook == "tutti" else [args.hook]:
            if not args.rifai and is_current(scripts[sid], hook):
                print(f"{video_id(sid, hook)}: già pronto")
                continue
            try:
                print(describe(build(scripts[sid], hook, args.voce, not args.senza_stock, args.fps)))
            except (ValueError, RuntimeError) as exc:
                print(f"{video_id(sid, hook)}: {exc}")
                failed += 1
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
