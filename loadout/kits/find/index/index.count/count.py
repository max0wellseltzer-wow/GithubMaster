"""How many real tokens is this text? Counted by the model's own side, or estimated by a fit that knows its error.

    python count.py real <file> [...] [--model haiku]     one small call a file; what the API itself counted
    python count.py fit <file> [...] [--model haiku]      real counts for these files, then a fit kept for `estimate`
    python count.py estimate <file> [...] [--within 3]    no call; refused unless the kept fit was within that percent
    python count.py folders <root>                        no call; per folder "<bytes> <files> <days since read> <folder>", with a note when atime is off

`real` sends the text as the only message of a call with no tools, no settings and a one-line system prompt, reads
the input tokens the reply reports (fresh, cache-written and cache-read together) and takes away the same for a
one-character message, measured three times: the middle one is used and their spread is printed as the noise.
`fit` explains those counts by seven things code can count (words, digits, punctuation marks, line breaks,
characters outside ASCII, letters, spaces), leaves out files under 500 bytes (one token off is a large share of
them), tests the fit on each file while leaving that file out, and keeps the worst miss beside the fit in
.claude/count-fit.json. `estimate` refuses when there is no fit or its worst miss was over --within percent.
A count is the model's named by --model; another model may count differently. Standard library only.
Carries the days-since-read column from index.size (folded 2026-12-18): `folders` costs no call; it says so when the
filesystem does not update atime, since then every folder looks old or every one looks fresh.
"""

import json
import os
import re
import shutil
import statistics
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)] + [str(p / "kits") for p in HERE.parents if p.name == "loadout"][:1]   # hookkit: beside, or in GithubMaster
from hookkit import ask  # noqa: E402

KEPT = Path(".claude") / "count-fit.json"
PARTS = (r"[A-Za-z_]+", r"[0-9]", r"[^\w\s]", r"\n", r"[^\x00-\x7f]", r"[A-Za-z_]", r"[ \t]")
LEAST = 500                                                # bytes: a shorter text is not fitted


def sent(text: str, model: str) -> int:
    """Input tokens the API counted for one call whose only message is `text`."""
    if not shutil.which("claude") and "GHM_ASK_STUB" not in os.environ:
        raise SystemExit("REFUSED: the `claude` program is not on PATH, so nothing can be counted for real.")
    out = ask(text, system="Reply with the single word ok.", model=model, more=("--output-format", "json"))
    try:
        used = json.loads(out or "")["usage"]
    except (ValueError, KeyError, TypeError):
        raise SystemExit("REFUSED: the call gave no usage; nothing was counted.") from None
    return sum(int(used.get(kind) or 0) for kind in ("input_tokens", "cache_creation_input_tokens", "cache_read_input_tokens"))


def real(texts: list[str], model: str, send=sent) -> tuple[list[int], int]:
    """Real counts of the texts, and the noise: how far three counts of the same one-character message lay apart."""
    empty = [send(".", model) for _ in range(3)]
    base = statistics.median(empty) - 1                    # the one character is itself a token
    return [max(0, round(send(text, model) - base)) for text in texts], max(empty) - min(empty)


def traits(text: str) -> list[float]:
    return [float(len(re.findall(part, text))) for part in PARTS]


def solve(rows: list[list[float]], wanted: list[float]) -> list[float]:
    """Least squares by the normal equations, with a small ridge so a trait no file has cannot divide by zero."""
    size = len(rows[0])
    left = [[sum(r[i] * r[j] for r in rows) + (1e-6 if i == j else 0.0) for j in range(size)] for i in range(size)]
    right = [sum(r[i] * w for r, w in zip(rows, wanted)) for i in range(size)]
    for i in range(size):
        pivot = max(range(i, size), key=lambda k: abs(left[k][i]))
        left[i], left[pivot], right[i], right[pivot] = left[pivot], left[i], right[pivot], right[i]
        for k in range(i + 1, size):
            share = left[k][i] / left[i][i]
            left[k] = [a - share * b for a, b in zip(left[k], left[i])]
            right[k] -= share * right[i]
    out = [0.0] * size
    for i in reversed(range(size)):
        out[i] = (right[i] - sum(left[i][j] * out[j] for j in range(i + 1, size))) / left[i][i]
    return out


def atime_works(root: Path) -> bool:
    """True when reading a file moves its access time on the filesystem holding ROOT (probe in a scratch folder under it)."""
    import tempfile
    import time
    try:
        scratch = Path(tempfile.mkdtemp(dir=root))
    except OSError:
        return True
    try:
        probe = scratch / "p"
        probe.write_text("x", encoding="utf-8")
        stamp = time.time() - 100000
        os.utime(probe, (stamp, stamp - 1))
        probe.read_text(encoding="utf-8")
        return os.stat(probe).st_atime > stamp + 1
    finally:
        shutil.rmtree(scratch, ignore_errors=True)


def folders(root: Path, now: float | None = None) -> list:
    """[(bytes, files, days since read or None, name)] for each direct folder and '.', biggest first, at most 10."""
    import time
    now, rows = now or time.time(), []
    for name in ["."] + sorted(p.name for p in root.iterdir() if p.is_dir()):
        size = files = 0
        newest = 0.0
        walked = [(root, [], [p.name for p in root.iterdir() if p.is_file()])] if name == "." else os.walk(root / name)
        for dirpath, _d, names in walked:
            for file in names:
                st = (Path(dirpath) / file).stat()
                size, files, newest = size + st.st_size, files + 1, max(newest, st.st_atime)
        if files:
            rows.append((size, files, (now - newest) / 86400 if newest else None, name))
    return sorted(rows, key=lambda r: (-r[0], r[3]))[:10]


def fit(texts: list[str], counts: list[int]) -> dict:
    """The weights, and the worst miss in percent when each text is estimated by a fit that never saw it. Texts under
    LEAST bytes are left out."""
    pairs = [(text, count) for text, count in zip(texts, counts) if len(text.encode("utf-8", "replace")) >= LEAST]
    texts, counts = [text for text, _ in pairs], [count for _, count in pairs]
    rows = [traits(text) for text in texts]
    misses = []
    for i, row in enumerate(rows):
        weights = solve(rows[:i] + rows[i + 1:], [float(c) for c in counts[:i] + counts[i + 1:]])
        guess = sum(w * x for w, x in zip(weights, row))
        misses.append(abs(guess - counts[i]) / max(counts[i], 1) * 100)
    return {"weights": solve(rows, [float(c) for c in counts]), "worst_pct": round(max(misses), 2),
            "median_pct": round(statistics.median(misses), 2), "files": len(texts)}


def estimate(text: str, kept: dict) -> int:
    return round(sum(w * x for w, x in zip(kept["weights"], traits(text))))


if __name__ == "__main__":
    if sys.argv[1:2] == ["folders"] and len(sys.argv) == 3:
        root = Path(sys.argv[2])
        if not atime_works(root):
            print("note: this filesystem does not update access times; the days column is not trustworthy")
        for size, files, days, name in folders(root):
            print(f"{size} {files} {'never' if days is None else f'{days:.0f}'} {name}")
        sys.exit(0)
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("verb", choices=["real", "fit", "estimate"])
    ap.add_argument("files", nargs="+", type=Path)
    ap.add_argument("--model", default="haiku")
    ap.add_argument("--within", type=float, default=3.0, help="estimate: the worst miss, in percent, the kept fit may have had")
    a = ap.parse_args()
    missing = [str(path) for path in a.files if not path.is_file()]
    if missing:
        sys.exit("REFUSED: not a file: " + ", ".join(missing))
    texts = [path.read_text(encoding="utf-8", errors="replace") for path in a.files]
    if a.verb == "estimate":
        kept = json.loads(KEPT.read_text(encoding="utf-8")) if KEPT.is_file() else None
        if kept is None or kept["worst_pct"] > a.within:
            sys.exit(f"REFUSED: no fit within {a.within}% is kept here (" + ("none at all" if kept is None else
                     f"the kept one missed by up to {kept['worst_pct']}% on {kept['files']} files") + "). Use `real`.")
        for path, text in zip(a.files, texts):
            print(f"{estimate(text, kept):>9,} tokens (estimate, worst miss {kept['worst_pct']}% on {kept['files']} files, {kept['model']})  {path}")
        sys.exit(0)
    counts, noise = real(texts, a.model)
    for path, text, count in zip(a.files, texts, counts):
        size = len(text.encode("utf-8"))
        print(f"{count:>9,} tokens ({a.model}; {size:,} bytes, {size / max(count, 1):.2f} bytes a token)  {path}")
    print(f"noise: three counts of the same one-character message lay {noise} tokens apart")
    if a.verb == "fit":
        if sum(len(text.encode("utf-8", "replace")) >= LEAST for text in texts) < 10:
            sys.exit(f"REFUSED: a fit needs at least 10 files of {LEAST} bytes or more; nothing was kept.")
        kept = {**fit(texts, counts), "model": a.model}
        KEPT.parent.mkdir(parents=True, exist_ok=True)
        KEPT.write_text(json.dumps(kept), encoding="utf-8")
        print(f"fit kept in {KEPT}: worst miss {kept['worst_pct']}%, median {kept['median_pct']}%, each file left out in turn")
