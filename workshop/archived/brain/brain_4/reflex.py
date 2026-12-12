"""The reflex: brain_4 answers an agent mid-task in at most 8 lines, and is silent otherwise.

Give it the file you are editing, or an error line. Within budget it returns: rulings in DECISIONS.md that touch it,
errata of its project that name it, its hotspot rank (brain/library/research-2026-11-02/hotspots.tsv), and the one best
passage in the parent brain (brain/ask.py). It keeps no notes of its own and prints nothing at session start.

Usage: reflex.py PATH_OR_TEXT [-n 8] [--selftest]
"""
from __future__ import annotations

import re
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
PARENT = ROOT / "brain"
HOTSPOTS = PARENT / "library" / "research-2026-11-02" / "hotspots.tsv"
MAX_LINES, MAX_CHARS, MAX_SECONDS = 8, 160, 3.0
STOP = set("the and for that this with from have has had not our you your can could should would will about into any all than then "
           "them they there here when what which where who how run test tests file files line lines".split())


def stems(t: str) -> set[str]:
    return {w[:6] for w in re.findall(r"[a-z0-9]+", t.lower()) if len(w) > 2 and w not in STOP}


def rulings(words: set[str], k: int = 2) -> list[str]:
    f = ROOT / "DECISIONS.md"
    if not f.exists():
        return []
    scored = []
    for line in f.read_text(encoding="utf8", errors="replace").splitlines():
        m = re.match(r"\|\s*(D\d+)\s*\|\s*\**(.+?)\**\s*\|", line)
        if not m:
            continue
        hit = len(words & stems(line[:400]))
        if hit:
            scored.append((hit, m.group(1), m.group(2)))
    return [f"{d} {t}" for _, d, t in sorted(scored, reverse=True)[:k]]


def errata(project: str, base: str, k: int = 2) -> list[str]:
    f = ROOT / project / "errata.md"
    if not project or not f.exists():
        return []
    out = []
    for i, line in enumerate(f.read_text(encoding="utf8", errors="replace").splitlines(), 1):
        if base and base in line:
            out.append(f"{project}/errata.md:{i} {line.strip().lstrip('-|# ').strip()}")
    return out[-k:]


def hotspot(rel: str) -> list[str]:
    if not HOTSPOTS.exists() or not rel:
        return []
    rows = HOTSPOTS.read_text(encoding="utf8").splitlines()[1:]
    for k, row in enumerate(rows, 1):
        cols = row.split("\t")
        if len(cols) == 4 and cols[3] == rel:
            return [f"hotspot #{k} of {len(rows)}: {cols[1]} commits, {cols[2]} errata mentions (brain/hotspots.py)"]
    return []


def passage(words: set[str], already: list[str] = ()) -> list[str]:
    ask = PARENT / "ask.py"
    if not ask.exists() or not words:
        return []
    try:
        r = subprocess.run([sys.executable, "-I", "-B", str(ask), "-n", "4", *sorted(words)[:8]], capture_output=True, text=True,
                           encoding="utf8", errors="replace", timeout=MAX_SECONDS * 3, cwd=ROOT)
    except (OSError, subprocess.TimeoutExpired):
        return []
    # pasted transcripts are not memory; the first passage from a real note wins
    for l in r.stdout.splitlines():
        if l.strip() and not l.startswith("NOT IN THE BRAIN") and "Planvibes/" not in l and "TRANSCRIPT" not in l \
                and not any(a[:40] in l for a in already):
            return [l.strip()]
    return []


def reflex(subject: str, n: int = MAX_LINES) -> list[str]:
    p = Path(subject)
    rel = p.as_posix()
    if (ROOT / rel).exists():
        project, base = rel.split("/")[0], p.name
        words = stems(" ".join(Path(rel).with_suffix("").parts))
    else:
        project, base = "", ""
        words = stems(subject)
        m = re.search(r"([\w\-]+/[\w\-/]+\.py)", subject)
        if m:
            rel = m.group(1); project, base = rel.split("/")[0], Path(rel).name
            words |= stems(" ".join(Path(rel).with_suffix("").parts))
    lines = hotspot(rel) + rulings(words) + errata(project, base)
    lines += passage(words, lines)
    return [l[:MAX_CHARS] for l in lines][:n]


def _selftest() -> bool:
    ok = {}
    passage({"brain"})  # the parent's ask index is built once per machine (about 4 s cold); the reflex is timed warm
    t0 = time.time()
    top = ""
    if HOTSPOTS.exists():
        top = HOTSPOTS.read_text(encoding="utf8").splitlines()[1].split("\t")[3]
    out = reflex(top or "tv-screener/screener/intraday/run.py")
    took = time.time() - t0
    ok["at most 8 lines of at most 160 chars"] = 0 < len(out) <= MAX_LINES and all(len(l) <= MAX_CHARS for l in out)
    ok["under 3 seconds"] = took < MAX_SECONDS
    ok["the top hotspot is named as such"] = any(l.startswith("hotspot #1") for l in out)
    ok["a ruling or an erratum is among the lines"] = any(re.match(r"D\d+ ", l) or "errata.md:" in l for l in out)
    noise = reflex("zzzz qqqq")
    ok["nonsense gets nothing, not a lecture"] = noise == []
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    print(f"{sum(ok.values())}/{len(ok)}  ({took:.2f}s)")
    return all(ok.values())


def main(argv: list[str]) -> int:
    if "--selftest" in argv:
        return 0 if _selftest() else 1
    n = int(argv[argv.index("-n") + 1]) if "-n" in argv else MAX_LINES
    subject = " ".join(a for a in argv if not a.startswith("-") and not a.isdigit())
    if not subject:
        print(__doc__.strip().splitlines()[0]); return 2
    print("\n".join(reflex(subject, n)) or "(no reflex: nothing on record touches this)")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
