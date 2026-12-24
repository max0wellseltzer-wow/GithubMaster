"""ghosts.py: GHM's pieces, living and dead, read out of git at any date. The shared reader for this folder.

A piece is a folder under loadout/ that holds an install.py (not archived). Its text is its folder name plus the first
paragraph of install.py's docstring. Reads git only; writes nothing. Needs full history (`git fetch --unshallow`).
"""
from __future__ import annotations

import math
import re
import subprocess
import sys
from collections import Counter
from pathlib import Path

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[3]
STOP = set("""a an and any are as at be been before but by can do does each every for from had has have how if in into is
it its itself last like made many may more most my never new no not nothing of off on one only or other out over own per
run runs same say says so some than that the their them then there these they this to too two up was what when where
which while who why will with without would you your install installs installed piece pieces repo repos session sessions
claude hook hooks file files py md ghm githubmaster use used uses max set sets base full bench benched yet python""".split())


def git(*args: str, data: bytes | None = None) -> bytes:
    done = subprocess.run(["git", "-C", str(ROOT), *args], input=data, capture_output=True)
    if done.returncode:
        raise SystemExit(f"git {' '.join(args[:3])}: {done.stderr.decode(errors='replace').strip()[:300]}")
    return done.stdout


def blobs(names: list[str]) -> list[str]:
    """The text of many `commit:path` names through one git process."""
    raw, out, at = git("cat-file", "--batch", data="".join(n + "\n" for n in names).encode()), [], 0
    for _ in names:
        end = raw.index(b"\n", at)
        head = raw[at:end].split()
        at = end + 1
        if head[-1] == b"missing":
            out.append("")
            continue
        size = int(head[2])
        out.append(raw[at:at + size].decode(errors="replace"))
        at += size + 1
    return out


def words(text: str) -> list[str]:
    """Lower-case words with a plural or -ing/-ed ending cut, so `checks`, `checked` and `check` meet."""
    out = []
    for w in re.findall(r"[a-z]{3,}", text.lower()):
        if w in STOP:
            continue
        for end in ("ing", "ed", "es", "s"):
            if w.endswith(end) and len(w) - len(end) >= 4:
                w = w[:-len(end)]
                break
        out.append(w)
    return out


def about(source: str) -> str:
    """The first paragraph of a script's docstring."""
    hit = re.search(r'"""(.*?)(?:"""|\n\s*\n)', source, re.S)
    return " ".join(hit.group(1).split()) if hit else ""


def commit_at(day: str) -> str:
    """The last commit HEAD can reach on or before a day (YYYY-MM-DD)."""
    return git("rev-list", "-1", f"--before={day}T23:59:59", "HEAD").decode().strip()


def pieces(commit: str = "HEAD") -> dict[str, str]:
    """{short name: text} of every piece that lived at a commit. Two folders of one name are one piece."""
    paths = [p for p in git("ls-tree", "-r", "--name-only", commit, "loadout/").decode().splitlines()
             if p.endswith("/install.py") and "archived" not in p and "/evals/" not in p]
    out = {}
    for path, source in zip(paths, blobs([f"{commit}:{p}" for p in paths])):
        name = path.split("/")[-2]
        if about(source):
            out[name] = f"{name.replace('.', ' ')}. {about(source)}"
    return out


def dead() -> dict[str, tuple[str, str, str]]:
    """{short name: (path, last commit that held it, text)} of pieces git remembers and HEAD does not have."""
    alive, last, commit = set(pieces()), {}, ""
    log = git("log", "--no-renames", "--diff-filter=D", "--name-only", "--format=@%H", "--", "loadout").decode()
    for line in log.splitlines():
        if line.startswith("@"):
            commit = line[1:]
        elif line.endswith("/install.py") and "/evals/" not in line and "archived" not in line:
            last.setdefault(line.split("/")[-2], (line, commit + "^"))
    names = [n for n in last if n not in alive]
    out = {}
    for name, source in zip(names, blobs([f"{last[n][1]}:{last[n][0]}" for n in names])):
        if len(words(about(source))) >= 5:
            out[name] = (*last[name], f"{name.replace('.', ' ')}. {about(source)}")
    return out


def vectors(texts: dict[str, str]) -> tuple[dict[str, dict[str, float]], dict[str, float]]:
    """Unit TF-IDF vectors of some texts, and the word weights they were made with."""
    counts = {n: Counter(words(t)) for n, t in texts.items()}
    seen = Counter(w for c in counts.values() for w in c)
    weight = {w: math.log((1 + len(texts)) / (1 + k)) + 1 for w, k in seen.items()}
    return {n: unit({w: (1 + math.log(k)) * weight[w] for w, k in c.items()}) for n, c in counts.items() if c}, weight


def unit(vec: dict[str, float]) -> dict[str, float]:
    size = math.sqrt(sum(v * v for v in vec.values())) or 1.0
    return {w: v / size for w, v in vec.items()}


def cos(a: dict[str, float], b: dict[str, float]) -> float:
    if len(a) > len(b):
        a, b = b, a
    return sum(v * b[w] for w, v in a.items() if w in b)
