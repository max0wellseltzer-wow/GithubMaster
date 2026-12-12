"""The brain's commit history as a tune, in ABC notation (a text standard: paste it into abcjs, EasyABC or any ABC
player). Each commit that touched brain/ is one note. Pitch: how many files it touched, on a pentatonic scale so it always
sounds like a tune (one file is low C; each doubling climbs a step). Length: the silence before the next commit (under an
hour an eighth, under a day a quarter, under a week a half, longer a whole), in bars of 4/4. The charter asks for rhythms;
this is the only organ that makes one you can hear. A shallow clone hears only the last verses, and the file says so.

Usage: python -I -B brain/tune.py [--out FILE] [--selftest]   writes brain/_songs/<today>_brain-commits.abc and prints it
"""
import datetime
import math
import pathlib
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parent
SCALE = "C D E G A c d e g a".split()
LENGTHS = ((3600, 1), (86400, 2), (7 * 86400, 4), (float("inf"), 8))


def commits(repo):
    r = subprocess.run(["git", "log", "--reverse", "--format=%x01%ct%x09%h%x09%s", "--name-only", "--", ROOT.name],
                       cwd=repo, capture_output=True, text=True, encoding="utf8", errors="replace")
    out = []
    for block in r.stdout.split("\x01")[1:]:
        lines = [x for x in block.splitlines() if x.strip()]
        ts, sha, subject = lines[0].split("\t", 2)
        out.append((int(ts), sha, subject, max(1, len(lines) - 1)))
    return out


def abc(items, title, notes=()):
    body, bar, beats = [], [], 0
    for i, (ts, sha, subject, files) in enumerate(items):
        gap = items[i + 1][0] - ts if i + 1 < len(items) else 0
        length = next(n for limit, n in LENGTHS if gap < limit)
        bar.append(SCALE[min(int(math.log2(files)), len(SCALE) - 1)] + (str(length) if length > 1 else ""))
        beats += length
        if beats >= 8:
            body.append(" ".join(bar))
            bar, beats = [], 0
    if bar:
        body.append(" ".join(bar))
    head = ["X:1", f"T:{title}", "C:git log -- brain/, set by tune.py", "M:4/4", "L:1/8", "Q:1/4=96", "K:C"]
    head += ["%" + n for n in notes]
    head.append("%one note per commit: pitch = files touched (C 1, D 2, E 4, G 8, A 16, c 32 ...), length = the silence before the next commit")
    return "\n".join(head + [" | ".join(body) + " |]"]) + "\n"


def selftest():
    fails = []
    items = [(0, "a", "one", 1), (100, "b", "two", 4), (100 + 90000, "c", "three", 16), (100 + 90000 + 700000, "d", "four", 1)]
    text = abc(items, "test")
    lines = text.splitlines()
    if lines[:2] != ["X:1", "T:test"] or "K:C" not in lines:
        fails.append("the ABC header is there")
    tune = lines[-1]
    if tune != "C E4 A8 | C |]":
        fails.append(f"four commits become C E4 A8 | C |]: {tune}")
    tokens = [t for t in tune.replace("|]", "").replace("|", " ").split() if t]
    if not all(t.rstrip("1248") in SCALE for t in tokens):
        fails.append(f"every note is on the pentatonic scale: {tokens}")
    if not isinstance(commits(ROOT.parent), list):
        fails.append("git log parses")
    for f in fails:
        print("FAIL", f)
    print("selftest", "OK 4/4" if not fails else f"FAIL {4 - len(fails)}/4")
    return 1 if fails else 0


if __name__ == "__main__":
    a = sys.argv[1:]
    if a == ["--selftest"]:
        sys.exit(selftest())
    repo = ROOT.parent
    items = commits(repo)
    if not items:
        sys.exit("no commits touching brain/ are visible")
    first, last = datetime.date.fromtimestamp(items[0][0]), datetime.date.fromtimestamp(items[-1][0])
    notes = [f"{len(items)} commits, {first} to {last}"]
    if subprocess.run(["git", "rev-parse", "--is-shallow-repository"], cwd=repo, capture_output=True, text=True).stdout.strip() == "true":
        notes.append("shallow clone: only the last verses are here; on a full clone the song starts on 2026-10-27")
    text = abc(items, f"The brain, {first} to {last}", notes)
    out = pathlib.Path(a[a.index("--out") + 1]) if "--out" in a else ROOT / "_songs" / f"{datetime.date.today()}_brain-commits.abc"
    out.parent.mkdir(exist_ok=True)
    out.write_text(text, encoding="utf8", newline="\n")
    print(text, end="")
    print(f"wrote {out.relative_to(ROOT).as_posix() if out.is_relative_to(ROOT) else out}")
