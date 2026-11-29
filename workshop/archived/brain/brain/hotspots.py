"""Where Autotrade's real mistakes and changes pile up: commits per source file times errata naming it.
Report only. Writes brain/library/research-2026-11-02/hotspots.tsv and prints the top rows. Run: python -I -B brain/hotspots.py
Why: churn beat folklore metrics as a bug predictor (research-2026-11-02/code-quality.md); errata are this project's own record.
"""
import collections as C, pathlib, re, subprocess, sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
SUBS = "tv-core tv-screener tv-harvest tv-ledger tv-forward tv-tests tv-lab tv-guard tv-shapes quality-kit tv-blend".split()
PLAIN = "tv-lens tv-forge tv-desk tv-exec".split()
SKIP = re.compile(r"(^|/)(tests?|\.[^/]+|__pycache__)/|(^|/)test_")


def log(cwd, path="."):
    r = subprocess.run(["git", "log", "--format=", "--name-only", "--", path], cwd=cwd, capture_output=True, text=True, encoding="utf8", errors="replace")
    return C.Counter(x for x in r.stdout.splitlines() if x.endswith(".py"))


rows = []
for p in SUBS + PLAIN:
    churn = log(ROOT / p) if p in SUBS else log(ROOT, p)
    e = ROOT / p / "errata.md"
    text = e.read_text(encoding="utf8", errors="replace") if e.exists() else ""
    for f, n in churn.items():
        rel = f if f.startswith(p + "/") else f"{p}/{f}"
        if SKIP.search(rel) or not (ROOT / rel).is_file():
            continue
        stem = pathlib.Path(rel).stem
        hits = len(re.findall(rf"\b{re.escape(stem)}\b", text)) if stem not in ("__init__", "__main__") else 0
        rows.append(((n * (1 + hits)), n, hits, rel))
rows.sort(reverse=True)
out = ROOT / "brain/library/research-2026-11-02/hotspots.tsv"
out.write_text("score\tcommits\terrata_mentions\tfile\n" + "".join(f"{a}\t{b}\t{c}\t{d}\n" for a, b, c, d in rows), encoding="utf8", newline="\n")
print(len(rows), "files")
for r in rows[:int(sys.argv[1]) if len(sys.argv) > 1 else 15]:
    print(*r, sep="\t")
