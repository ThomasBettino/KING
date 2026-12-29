"""Clip verticali da Pexels o Pixabay (API ufficiali, chiave gratuita). Facoltative.

Senza chiave il video usa la grafica generata, che resta il cuore del format: la clip
fa solo da sfondo scuro ai primi secondi.
"""
from __future__ import annotations

import hashlib
import json
import os
import subprocess
import urllib.parse
import urllib.request
from pathlib import Path

from PIL import Image

from pipelines.video_factory.scenes import H, W
from pipelines.video_factory.voice import cache_dir

PEXELS = os.environ.get("PEXELS_API_BASE", "https://api.pexels.com/v1")
PIXABAY = os.environ.get("PIXABAY_API_BASE", "https://pixabay.com/api")


def _get(url: str, headers=None) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": "video-factory/1.0", **(headers or {})})
    with urllib.request.urlopen(req, timeout=60) as resp:
        return resp.read()


def _pexels(query: str) -> dict | None:
    key = os.environ.get("PEXELS_API_KEY")
    if not key:
        return None
    params = urllib.parse.urlencode({"query": query, "orientation": "portrait", "per_page": 10})
    data = json.loads(_get(f"{PEXELS}/videos/search?{params}", {"Authorization": key}))
    for video in data.get("videos", []):
        files = [f for f in video["video_files"] if (f.get("height") or 0) >= 1280 and (f.get("height") or 0) > (f.get("width") or 0)]
        if files and video.get("duration", 0) >= 4:
            best = min(files, key=lambda f: abs(f["height"] - H))
            return {"provider": "Pexels", "url": best["link"], "page": video["url"], "author": video["user"]["name"], "id": video["id"]}
    return None


def _pixabay(query: str) -> dict | None:
    key = os.environ.get("PIXABAY_API_KEY")
    if not key:
        return None
    params = urllib.parse.urlencode({"key": key, "q": query, "per_page": 20, "safesearch": "true"})
    data = json.loads(_get(f"{PIXABAY}/videos/?{params}"))
    for video in data.get("hits", []):
        best = video["videos"].get("large") or {}
        best = best if best.get("url") else video["videos"].get("medium") or {}
        if best.get("url") and video.get("duration", 0) >= 4:
            return {"provider": "Pixabay", "url": best["url"], "page": video["pageURL"], "author": video["user"], "id": video["id"]}
    return None


def find_clip(query: str) -> dict | None:
    """Cerca, scarica una volta sola e restituisce {path, provider, page, author}."""
    for provider in (_pexels, _pixabay):
        try:
            found = provider(query)
        except Exception as exc:  # rete, chiave o quota: il video si fa comunque
            print(f"  stock: {provider.__name__[1:]} non disponibile ({type(exc).__name__})")
            continue
        if found:
            path = cache_dir() / "stock" / f"{found['provider'].lower()}_{hashlib.sha256(found['url'].encode()).hexdigest()[:12]}.mp4"
            if not path.exists():
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(_get(found["url"]))
            return {**found, "path": str(path)}
    return None


class Broll:
    """Fotogrammi della clip, scuriti per far leggere i testi. Su disco: ogni processo legge i suoi."""

    def __init__(self, folder: str):
        self.folder = Path(folder)
        self.count = len(list(self.folder.glob("*.jpg")))

    @classmethod
    def extract(cls, clip: str, folder: str, seconds: float, fps: int) -> "Broll":
        Path(folder).mkdir(parents=True, exist_ok=True)
        look = f"scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},fps={fps},lutrgb=r=val*0.36:g=val*0.36:b=val*0.42"
        subprocess.run(
            ["ffmpeg", "-v", "error", "-y", "-stream_loop", "-1", "-i", str(clip), "-t", f"{seconds:.2f}", "-an", "-vf", look, "-q:v", "3", str(Path(folder) / "%05d.jpg")],
            check=True,
        )
        return cls(folder)

    def frame(self, index: int):
        path = self.folder / f"{min(index, self.count - 1) + 1:05d}.jpg"
        return Image.open(path).convert("RGB") if self.count and index < self.count else None
