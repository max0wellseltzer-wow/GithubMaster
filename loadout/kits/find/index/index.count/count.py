"""How many real tokens is this text? Counted by the model's own side, or estimated by a fit that knows its error.

    python count.py real <file> [...] [--model haiku]     one small call a file; what the API itself counted
    python count.py fit <file> [...] [--model haiku]      real counts for these files, then a fit kept for `estimate`
    python count.py estimate <file> [...] [--within 3]    no call; refused unless the kept fit was within that percent

`real` sends the text as the only message of a call with no tools, no settings and a one-line system prompt, reads
the input tokens the reply reports (fresh, cache-written and cache-read together) and takes away the same for a
one-character message, measured three times: the middle one is used and their spread is printed as the noise.
`fit` explains those counts by five things code can count (words, digits, punctuation marks, line breaks, bytes
outside ASCII), tests the fit on each file while leaving that file out, and keeps the worst miss beside the fit in
.claude/count-fit.json. `estimate` refuses when there is no fit or its worst miss was over --within percent.
A count is the model's named by --model; another model may count differently. Standard library only.
"""

import json
import os
import re
import shutil
import statistics
import subprocess
import sys
import tempfile
from pathlib import Path

KEPT = Path(".claude") / "count-fit.json"
PARTS = (r"[A-Za-z_]+", r"[0-9]", r"[^\w\s]", r"\n", r"[^\x00-\x7f]")


def sent(text: str, model: str) -> int:
    """Input tokens the API counted for one call whose only message is `text`."""
    exe = shutil.which("claude")
    if not exe:
        raise SystemExit("REFUSED: the `claude` program is not on PATH, so nothing can be counted for real.")
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as empty:
        done = subprocess.run([exe, "-p", "--model", model, "--system-prompt", "Reply with the single word ok.", "--tools", "",
                               "--disable-slash-commands", "--strict-mcp-config", "--setting-sources", "",
                               "--no-session-persistence", "--output-format", "json"], input=text, cwd=empty,
                              capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=270,
                              env={**os.environ, "CLAUDE_CODE_PROMPT_CACHE_TTL": "5m"})
    try:
        used = json.loads(done.stdout)["usage"]
    except (ValueError, KeyError):
        raise SystemExit(f"REFUSED: the call gave no usage (exit {done.returncode}); nothing was counted.") from None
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


def fit(texts: list[str], counts: list[int]) -> dict:
    """The weights, and the worst miss in percent when each text is estimated by a fit that never saw it."""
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
        if len(texts) < 10:
            sys.exit("REFUSED: a fit needs at least 10 files; nothing was kept.")
        kept = {**fit(texts, counts), "model": a.model}
        KEPT.parent.mkdir(parents=True, exist_ok=True)
        KEPT.write_text(json.dumps(kept), encoding="utf-8")
        print(f"fit kept in {KEPT}: worst miss {kept['worst_pct']}%, median {kept['median_pct']}%, each file left out in turn")
