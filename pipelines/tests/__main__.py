"""Tutti i test, una classe per processo, in parallelo.

    python3 -m pipelines.tests              tutto
    python3 -m pipelines.tests Render Live  solo le classi o i moduli che contengono queste parole
"""
from __future__ import annotations

import os
import re
import subprocess
import sys
import time
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from pipelines import common as c

ROOT = Path(__file__).resolve().parents[2]
SLOW = ("RealRender", "Render", "SafeZoneSM", "SafeZoneQR", "SafeZoneCR", "Quality", "Captions", "Diagnosis")  # partono per prime: il totale si accorcia


def classes(words: list) -> list:
    found = {}

    def walk(suite):
        for item in suite:
            if isinstance(item, unittest.TestSuite):
                walk(item)
            else:
                name = f"{type(item).__module__}.{type(item).__qualname__}"
                found[name] = found.get(name, 0) + 1

    walk(unittest.defaultTestLoader.discover(str(ROOT / "pipelines" / "tests"), top_level_dir=str(ROOT)))
    names = [n for n in found if not words or any(w.lower() in n.lower() for w in words)]
    return sorted(names, key=lambda n: SLOW.index(n.rsplit(".", 1)[1]) if n.rsplit(".", 1)[1] in SLOW else len(SLOW))


def run(name: str) -> tuple:
    started = time.time()
    done = subprocess.run([sys.executable, "-m", "unittest", name], cwd=ROOT, capture_output=True, text=True, env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"})
    count = re.search(r"Ran (\d+) test", done.stderr)
    skipped = re.search(r"skipped=(\d+)", done.stderr)
    return name, done.returncode, int(count.group(1)) if count else 0, int(skipped.group(1)) if skipped else 0, time.time() - started, done.stderr


def main() -> int:
    c.need_libraries()
    names, started, failed, total, skipped = classes(sys.argv[1:]), time.time(), [], 0, 0
    if not names:
        print("nessun test con questo nome")
        return 2
    with ThreadPoolExecutor(max(2, os.cpu_count() or 2)) as pool:
        for name, code, count, off, seconds, output in pool.map(run, names):
            total, skipped = total + count, skipped + off
            print(f"{'ok' if code == 0 else 'NO'}  {name.split('.', 2)[2]:34} {count:3} test  {seconds:5.1f} s", flush=True)
            if code:
                failed.append(output)
    for output in failed:
        print("\n" + output)
    print(f"\n{total} test in {time.time() - started:.0f} s, {len(failed)} gruppi con errori" + (f", {skipped} saltati" if skipped else ""))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
