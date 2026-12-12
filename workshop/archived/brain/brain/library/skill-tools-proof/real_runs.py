"""Run every new skill tool once on real project data and record what it printed. Calls no model.
The price tools use frozen weekly Kraken files from tv-tests' golden folder. Their numbers are tool demonstrations on 16 tries,
not results of record: real claims go through the harness, and nothing here says anything is tradable.
"""
import csv, json, pathlib, statistics as st, subprocess, sys, tempfile

ROOT = pathlib.Path(__file__).resolve().parents[3]
LIB = ROOT / "skill-library"
OUT = pathlib.Path(__file__).with_name("real_runs.txt")
TMP = pathlib.Path(tempfile.mkdtemp(prefix="realruns_"))
G = ROOT / "tv-tests/tests/golden/frozen"
COL = ROOT / "brain/ideas/2026-10-31_prompt-colosseum"


def closes(name):
    return {r["timestamp"]: float(r["close"]) for r in csv.DictReader((G / name).open(encoding="utf8"))}


b, e = closes("kraken_BTC_USD__7b4c9651__1w.csv"), closes("kraken_ETH_USD__d3ab6e05__1w.csv")
ts = sorted(set(b) & set(e), key=int)
btc = [b[t] for t in ts]
eth = [e[t] for t in ts]
rb = [btc[i] / btc[i - 1] - 1 for i in range(1, len(btc))]
re_ = [eth[i] / eth[i - 1] - 1 for i in range(1, len(eth))]


def rule(n):
    """Hold BTC next week when last close is above its n-week mean; 0.80% per side on each change."""
    out, pos = [], 0
    for i in range(1, len(btc)):
        new = int(i - 1 >= n and btc[i - 1] > sum(btc[i - n:i]) / n)
        out.append(new * rb[i - 1] - abs(new - pos) * 0.008)
        pos = new
    return out


s30 = rule(30)
sig = [int(i - 1 >= 30 and btc[i - 1] > sum(btc[i - 30:i]) / 30) for i in range(1, len(btc))]
with (TMP / "r.csv").open("w", newline="", encoding="utf8") as f:
    w = csv.writer(f)
    w.writerow(["btc", "eth", "rule", "signal"])
    w.writerows(zip(rb, re_, s30, sig))
(TMP / "trades.txt").write_text("\n".join(str(x) for x in s30 if x), encoding="utf8")
trials = list(range(10, 42, 2))
matrix = [rule(n) for n in trials]
with (TMP / "m.csv").open("w", newline="", encoding="utf8") as f:
    w = csv.writer(f)
    w.writerow(trials)
    w.writerows(zip(*matrix))
srs = [st.mean(m) / st.pstdev(m) for m in matrix]
(TMP / "ind.py").write_text("def sma(x):\n    return [sum(x[max(0, i - 2):i + 1]) / len(x[max(0, i - 2):i + 1]) for i in range(len(x))]\n", encoding="utf8")
(TMP / "bad.sh").write_text("cd x; cat > /dev/null; python -I - <<'E' < /dev/null\n", encoding="utf8")
g2 = COL / "playoff_g2.json"
(TMP / "old.json").write_text(json.dumps(json.loads((COL / "arms.json").read_text(encoding="utf8"))["playoff"]["lines"]), encoding="utf8")
K = str(ROOT / "brain/library/texts")
t = TMP
R = str(COL / "results.jsonl")
JOBS = [
 ("dsr-after-trials", "dsr.py", [max(srs), len(rb), len(trials), st.pvariance(srs)]),
 ("backtest-pbo", "pbo.py", [t / "m.csv", 10]),
 ("brier-book", "brier.py", ["score", ROOT / "brain/ideas/2026-11-01_ladder/forecasts.jsonl"]),
 ("note-rent", "rent.py", [8]),
 ("map-truth", "map_truth.py", [ROOT / "brain/CLAUDE.md"]),
 ("map-truth", "map_truth.py", [ROOT / "CLAUDE.md"]),
 ("spotlight-text", "spotlight.py", [t / "ind.py"]),
 ("ai-address-scan", "scan.py", [K]),
 ("p-charge", "charge.py", [0.008, 120]),
 ("fee-net", "fee.py", [0.9, 0.8, 4]),
 ("impact-at-size", "impact.py", [5000000, 50000000, 3]),
 ("equal-risk-compare", "compare.py", [t / "r.csv", "eth", "btc"]),
 ("alpha-beta", "ab.py", [t / "r.csv", "rule", "btc", 52]),
 ("sharpe-block-ci", "ci.py", [t / "r.csv", "rule", 8, 52]),
 ("best-trades-share", "share.py", [t / "trades.txt", 5]),
 ("power-check", "power.py", ["sharpe", 0.5, 6]),
 ("ohlc-lint", "lint.py", [G / "kraken_BTC_USD__7b4c9651__1w.csv", 2]),
 ("truncate-causal", "causal.py", [t / "ind.py", "sma", t / "r.csv", "btc"]),
 ("git-time-order", "order.py", ["brain/ideas/2026-10-31_prompt-colosseum/PREREGISTRATION.md", "brain/ideas/2026-10-31_prompt-colosseum/results.md"]),
 ("rotation-null-test", "rot.py", [t / "r.csv", "signal", "btc"]),
 ("purged-splits", "splits.py", [678, 4, 1, 30]),
 ("exam-new", "new.py", [t / "newexam", "PASS,FAIL", 2]),
 ("exam-lint", "exlint.py", [ROOT / "brain/ideas/2026-11-01_ladder/real"]),
 ("exam-confusion", "confusion.py", [R, "control"]),
 ("arm-compare", "armcmp.py", [R, "playoff_g2", "control", "holdout"]),
 ("arm-compare", "armcmp.py", [R, "playoff_g2", "control", "trap"]),
 ("arm-diff", "armdiff.py", [t / "old.json", g2]),
 ("start-text-weigh", "weigh.py", [ROOT / "CLAUDE.md", ROOT / "brain/CLAUDE.md", pathlib.Path.home() / ".claude/CLAUDE.md", ROOT / ".claude/skills/librarian/SKILL.md"]),
 ("stale-facts", "stale.py", [ROOT / "brain/CONTEXT.md", 3]),
 ("number-clash", "clash.py", [ROOT / "brain/ideas"]),
 ("near-duplicate-passages", "dups.py", [ROOT / "brain"]),
 ("orphan-notes", "orphans.py", [ROOT / "brain/ideas"]),
 ("handoff-board", "board.py", []),
 ("brain-diff", "bdiff.py", ["brain", "3 days ago"]),
 ("skill-lint", "slint.py", []),
 ("skill-twins", "twins.py", [LIB, 0.5, 12]),
 ("skill-reach", "reach.py", ["fee-net", "what is left after trading costs per round trip"]),
 ("skill-reach", "reach.py", ["seal-order-audit", "did the plan really come before the results"]),
 ("skill-reach", "reach.py", ["prompt-exam", "which version of this prompt is really better"]),
 ("tool-output-bill", "bill.py", [7]),
 ("failed-call-bill", "fails.py", [7]),
 ("shell-hang-lint", "hang.py", [t / "bad.sh"]),
 ("ram-wait", "ramwait.py", [0, 1, "--", sys.executable, "-c", "print('ran')"]),
 ("cost-table", "costs.py", [R]),
 ("library-dup-texts", "libdup.py", [K]),
]
ok = fail = 0
with OUT.open("w", encoding="utf8", newline="\n") as f:
    f.write(__doc__ + "\n")
    for skill, script, args in JOBS:
        cmd = [sys.executable, "-I", "-B", str(LIB / skill / "scripts" / script)] + [str(x) for x in args]
        try:
            r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf8", errors="replace", cwd=ROOT, stdin=subprocess.DEVNULL, timeout=280)
            text, code = (r.stdout.strip() if r.returncode == 0 else (r.stdout + r.stderr).strip()[-400:]), r.returncode
        except subprocess.TimeoutExpired:
            text, code = "TIMEOUT", -1
        ok += code == 0
        fail += code != 0
        shown = "\n".join(x[:200] for x in text.split("\n")[:14]).replace(str(TMP), "<tmp>")
        f.write(f"\n## {skill}  ({script}) exit {code}\n{shown}\n")
        f.flush()
        print(skill, code, flush=True)
    f.write(f"\n{ok} runs ok, {fail} failed\n")
print(ok, "ok,", fail, "failed")
