"""Does maps.base bring up the right files, and stay quiet otherwise? Replayed on real words, with no model.

Requests: commit subjects after a cut date, against the code files each commit changed; the map knows past commits only up to that
date, so no request can find itself. Ordinary requests: situations.router's corpus, about other projects, where any word is one too many.
Both are split in two halves by hash: rules were set on `design`; `held` was scored after.

    python -B replay.py [held|design] [cut date, 2026-12-18]
"""
import collections
import hashlib
import json
import re
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT / "loadout/kits/find/maps/maps.base"), str(ROOT / "loadout")]
import maps  # noqa: E402

CODE = re.compile(r"\.(py|js|mjs|ts|sh|ps1|cpp|hpp|rs)$")
PATH = re.compile(r"[\w./+@-]+/[\w.+@-]+\.\w+")


class Session:
    """A session that was told nothing yet."""
    sid = "replay"

    def __init__(self):
        self.held = {}

    def once(self, *_):
        return True


def half(words: str) -> str:
    return "design" if int(hashlib.sha1(words.encode()).hexdigest(), 16) % 2 else "held"


def commits(cut: str):
    log = subprocess.run(["git", "log", "--no-merges", "--since=" + cut, "--name-only", "--format=%x01%s"], cwd=ROOT,
                         capture_output=True, text=True, encoding="utf-8").stdout
    for one in log.split("\x01")[1:]:
        subject, _, names = one.partition("\n")
        files = [f for f in names.split("\n") if CODE.search(f) and (ROOT / f).is_file()]
        if 1 <= len(files) <= 5 and len(subject.split()) >= 5 and not subject.startswith(("wip", "Merge", "autosave")):
            yield subject, files


def ordinary():
    for path in sorted((ROOT / "loadout/kits/limit/situations/situations.router/corpus").glob("*.jsonl")):
        for line in path.read_text(encoding="utf-8").splitlines():
            yield json.loads(line)["prompt"], []


def main(which: str = "held", cut: str = "2026-12-18") -> None:
    with tempfile.TemporaryDirectory() as folder:
        maps.store = lambda top: Path(folder) / "maps.db"
        maps.HISTORY = ["--until=" + cut]
        started = time.time()
        maps.make(ROOT)
        db = maps.connect(maps.store(ROOT))
        db.execute("DELETE FROM words WHERE src IN (SELECT id FROM files WHERE path LIKE '%ASKED.md')")   # it quotes the owner's requests
        print(f"map made in {time.time() - started:.1f} s, {maps.store(ROOT).stat().st_size / 1e6:.1f} MB")
        for name, asked in (("later commits", commits(cut)), ("ordinary requests", ordinary())):
            count, spoke, right, size, took = 0, 0, 0, [], []
            for words, files in asked:
                if half(words) != which:
                    continue
                count += 1
                started = time.perf_counter()
                said = maps.on_task(db, ROOT, Session(), {"prompt": words})
                took.append((time.perf_counter() - started) * 1000)
                if said:
                    spoke += 1
                    size.append(len(said.encode()))
                    right += any(f in files for f in PATH.findall(re.sub(r", used by[^\n]*", "", said)))
            print(f"{which} {name}: {count}, spoke on {spoke} ({spoke / max(1, count):.1%}), right file named in {right} "
                  f"({right / max(1, spoke):.0%} of those), median {sorted(size or [0])[len(size) // 2]} bytes, "
                  f"{sorted(took)[len(took) // 2]:.0f} ms, slowest in twenty {sorted(took)[int(len(took) * .95)]:.0f} ms")
        db.close()


if __name__ == "__main__":
    main(*sys.argv[1:3])
