"""Run a list of real commands one by one; record exit code, seconds, and the head/tail of the output.

    python tour_example.py [--screener DIR] [name ...]     # run every row, or only the named ones
    python tour_example.py --selftest                       # hermetic check of the runner (temp dir, no real commands)
    python tour_example.py --coverage help1.txt [...]       # saved --help outputs: documented flags no row tours

The commands run inside the screener project. Where it is: --screener DIR, else $TOUR_SCREENER_DIR, else
`tv-screener` under the git root of the current directory (or the git root itself when that IS tv-screener; from
inside a submodule, its superproject's root is used).
"""
import json
import os
import re
import shlex
import subprocess
import sys
import time
from pathlib import Path

T = Path(Path(__file__).parent.as_posix())
C = "../data/stocks/cache"
CSV = "../data/stocks/yahoo/1d"
F, E = (T / "fun.toml").as_posix(), (T / "edge.toml").as_posix()
L = "python -m screener.layouts"
X = "python -m screener.explain"
CMDS = [
    # ---- layouts: fun
    ("fun-plain", f"{L} {F} --cache {C} --max-age-days 7 --show 5"),
    ("fun-volume", f"{L} {F} --cache {C} --ask 'volume gain' --max-age-days 7 --show 0"),
    ("fun-every-question", f"{L} {F} --cache {C} --ask 'volume gain' --ask 'volume gain median' --ask 'dollar volume' "
                           f"--ask 'price gain' --ask 'price gain 5' --ask 'price gain 20' --ask volatility --ask 'near highs' "
                           f"--max-age-days 7 --show 0"),
    ("fun-raw-metrics", f"{L} {F} --cache {C} --ask 'max adx_dmi.ADX' --ask 'count market.Close' --ask 'min rsi.RSI' "
                        f"--max-age-days 7 --show 0"),
    ("fun-conditions", f"{L} {F} --cache {C} --ask conditions --max-age-days 7 --show 0"),
    ("fun-doubt", f"{L} {F} --cache {C} --ask 'volume gain' --doubt --csv-dir {CSV} --oracle-sample 20 --max-age-days 7 "
                  f"--show 0"),
    ("fun-only", f"{L} {F} --cache {C} --only breakout,trend_rider --show 8 --max-age-days 7"),
    ("fun-json", f"{L} {F} --cache {C} --ask 'volume gain' --json --max-age-days 7"),
    ("fun-no-freshness", f"{L} {F} --cache {C} --show 0"),
    # ---- layouts: edges and refusals
    ("edge-all", f"{L} {E} --cache {C} --ask 'volume gain' --centroid --max-age-days 7 --show 3"),
    ("refuse-typo", f"{L} {(T / 'typo.toml').as_posix()} --cache {C}"),
    ("refuse-badop", f"{L} {(T / 'badop.toml').as_posix()} --cache {C}"),
    ("refuse-no-indicator", f"{L} {(T / 'noind.toml').as_posix()} --cache {C}"),
    ("refuse-question-typo", f"{L} {F} --cache {C} --ask 'volume gian'"),
    ("refuse-missing-file", f"{L} {(T / 'nope.toml').as_posix()} --cache {C}"),
    ("refuse-missing-cache", f"{L} {F} --cache {(T / 'nocache').as_posix()} --show 2"),
    # ---- explain
    ("explain-volume-spikes", f"{X} --cache {C} --target-top 'market.\"Volume Ratio\"' --n 40 --perms 19 --max-age-days 7 --show 6"),
    ("explain-biggest-losers", f"{X} --cache {C} --target-bottom 'market.\"Change 5 %\"' --n 40 --perms 19 --max-age-days 7 --show 6"),
    ("explain-near-highs", f"{X} --cache {C} --target-top 'market.\"From High %\"' --n 40 --perms 19 --max-age-days 7 --show 6"),
    ("explain-megacaps", f"{X} --cache {C} --target AAPL,MSFT,NVDA,AMZN,GOOGL,META,TSLA,AVGO,JPM,V,MA,UNH,XOM,LLY,COST "
                         f"--perms 19 --max-age-days 7 --show 6"),
    ("explain-layout", f"{X} --cache {C} --layouts {F} --target-layout trend_rider --perms 19 --max-age-days 7 --show 6"),
    ("explain-atlas", f"{X} --cache {C} --layouts {F} --atlas --max-age-days 7"),
    ("explain-unknown-target", f"{X} --cache {C} --target ZZZZQ --perms 9"),
    # ---- replay
    ("replay-fun-h5", f"python -m screener.replay {F} --cache {C} --horizon 5 --perms 49"),
    # ---- fast CLI (the other session's)
    ("fast-screen-rsi", f"python -m screener.fast screen --indicator rsi --plot 'RSI Oversold Cross Up' --rule nonzero "
                        f"--window 3 --cache {C} --max-age-days 7"),
    ("fast-page", f"python -m screener.fast page --cache {C} --where 'rsi.RSI < 30 and close > 5' --limit 50 "
                  f"--out {(T / 'page.html').as_posix()}"),
    ("fast-ranks-help", "python -m screener.fast ranks --help"),
    # ---- live (short)
    ("live-80s", f"python -m screener.live run --layouts {(T / 'crypto.toml').as_posix()} --db {(T / 'tour_live.db').as_posix()} "
                 f"--products BTC-USD,ETH-USD,SOL-USD,DOGE-USD,XRP-USD --minutes 1.4"),
    ("live-verify", f"python -m screener.live verify --db {(T / 'tour_live.db').as_posix()} --last 10"),
]


def _git(cwd, *args):
    try:
        r = subprocess.run(["git", "-C", str(cwd), *args], capture_output=True, text=True, timeout=30)
    except (OSError, subprocess.TimeoutExpired):
        return ""
    return r.stdout.strip() if r.returncode == 0 else ""


def screener_dir(arg=None, env=None, cwd=None):
    """Where the tour runs: --screener DIR, else $TOUR_SCREENER_DIR, else tv-screener under the git root of cwd.
    None when nothing resolves."""
    env = os.environ if env is None else env
    if arg:
        return Path(arg)
    if env.get("TOUR_SCREENER_DIR"):
        return Path(env["TOUR_SCREENER_DIR"])
    cwd = Path.cwd() if cwd is None else Path(cwd)
    top = _git(cwd, "rev-parse", "--show-superproject-working-tree") or _git(cwd, "rev-parse", "--show-toplevel")
    if not top:
        return None
    top = Path(top)
    return top if top.name == "tv-screener" else top / "tv-screener"


def run_tour(cmds, cwd, outdir, only=frozenset(), timeout=900):
    out = []
    for name, cmd in cmds:
        if only and name not in only:
            continue
        t0 = time.time()
        try:
            r = subprocess.run(shlex.split(cmd), cwd=cwd, capture_output=True, text=True, timeout=timeout)
            code, text = r.returncode, (r.stdout + r.stderr)
        except subprocess.TimeoutExpired:
            code, text = "TIMEOUT", ""
        except FileNotFoundError as e:                      # program not on PATH: a tour finding, not a crash
            code, text = "NOT_FOUND", str(e)
        secs = round(time.time() - t0, 1)
        (outdir / f"{name}.log").write_text(f"$ {cmd}\n{text}", encoding="utf-8")
        lines = text.strip().splitlines()
        row = {"name": name, "exit": code, "s": secs, "lines": len(lines), "head": lines[:2], "tail": lines[-2:]}
        out.append(row)
        print(json.dumps(row)[:300], flush=True)
    (outdir / "summary.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
    return out


def flags_in_help(text):
    """Every --long-flag a --help text documents (argparse style), in order, no duplicates; --help itself left out."""
    seen = []
    for tok in re.findall(r"(?<![\w-])--[a-z][a-z0-9-]*", text):
        if tok != "--help" and tok not in seen:
            seen.append(tok)
    return seen


def untoured(documented, cmds, exempt=()):
    """Documented commands/flags that no tour row uses (exact token match). 2026-10-22: a stale tour still exited 0
    while 5 of 29 documented commands were never toured (skill-maestro tour.py, transcript L5368/L5392)."""
    used = set()
    for _, cmd in cmds:
        try:
            toks = shlex.split(cmd)
        except ValueError:
            toks = cmd.split()
        used.update(t.split("=", 1)[0] for t in toks)
    return [d for d in documented if d not in used and d not in exempt]


def _selftest():
    """The runner on three synthetic commands (python one-liners) in a temp dir; never runs a CMDS row."""
    import contextlib
    import io
    import shutil
    import tempfile
    ok = {}
    names = [n for n, _ in CMDS]
    ok["CMDS names are unique"] = len(names) == len(set(names))
    try:
        for _, cmd in CMDS:
            shlex.split(cmd)
        ok["every CMDS row splits under shlex"] = True
    except ValueError:
        ok["every CMDS row splits under shlex"] = False
    try:
        shlex.split("python -c 'unclosed")
        ok["a planted unbalanced quote is caught by shlex"] = False
    except ValueError:
        ok["a planted unbalanced quote is caught by shlex"] = True
    helptext = ("usage: tool [-h] [--cache DIR] [--show N] [--json]\n  --cache DIR  the cache\n"
                "  --show N     rows (see also --json)\n  --zap        planted: documented, never toured\n")
    ok["flags_in_help reads every documented --flag once, without --help"] = (
        flags_in_help("-h, --help\n" + helptext) == ["--cache", "--show", "--json", "--zap"])
    rows = [("a", "tool --cache c --show=5"), ("b", "tool --json")]
    ok["a planted never-toured flag is reported"] = untoured(flags_in_help(helptext), rows) == ["--zap"]
    ok["an exempt flag and a full tour report nothing"] = (
        untoured(flags_in_help(helptext), rows, exempt=("--zap",)) == []
        and untoured(["page", "screen"], [("p", "fast page --x"), ("s", "fast screen")]) == [])
    tmp = tempfile.mkdtemp(prefix="tour_selftest_")
    try:
        d = Path(tmp)
        ok["--screener beats env, env beats git"] = (
            screener_dir("A", {"TOUR_SCREENER_DIR": "B"}, d) == Path("A")
            and screener_dir(None, {"TOUR_SCREENER_DIR": "B"}, d) == Path("B"))
        ok["outside any git repo nothing resolves"] = screener_dir(None, {}, d) is None
        py = Path(sys.executable).as_posix()
        cmds = [("ok", f"{py} -c \"print('one'); print('two'); print('three')\""),
                ("planted-fail", f"{py} -c \"import sys; print('boom'); sys.exit(3)\""),
                ("skipped", f"{py} -c \"print('never')\"")]
        with contextlib.redirect_stdout(io.StringIO()):
            rows = run_tour(cmds, d, d, only={"ok", "planted-fail"}, timeout=60)
        by = {r["name"]: r for r in rows}
        ok["rows record exit code, line count, head and tail"] = (
            by["ok"]["exit"] == 0 and by["ok"]["lines"] == 3 and by["ok"]["head"] == ["one", "two"]
            and by["ok"]["tail"] == ["two", "three"])
        ok["a planted failing command is recorded as its exit code"] = by["planted-fail"]["exit"] == 3
        (d / "ghost_out").mkdir()
        with contextlib.redirect_stdout(io.StringIO()):
            missing = run_tour([("ghost", "no-such-program-tour-selftest --x")], d, d / "ghost_out", timeout=10)
        ok["a missing program is recorded as NOT_FOUND, not a crash"] = missing[0]["exit"] == "NOT_FOUND"
        ok["name filter skips the rest; logs and summary written"] = (
            "skipped" not in by and (d / "ok.log").read_text(encoding="utf-8").startswith("$ ")
            and len(json.loads((d / "summary.json").read_text(encoding="utf-8"))) == 2)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    return all(ok.values())


def main(argv):
    if argv and argv[0] == "--selftest":
        return 0 if _selftest() else 1
    if argv and argv[0] == "--coverage":               # --coverage HELP.txt [...]: saved --help outputs vs CMDS
        if len(argv) < 2:
            print("usage: python tour_example.py --coverage HELP.txt [HELP2.txt ...]")
            return 2
        miss = []
        for h in argv[1:]:
            m = untoured(flags_in_help(Path(h).read_text(encoding="utf-8-sig", errors="replace")), CMDS)
            print(f"{h}: never toured {m}" if m else f"{h}: every documented flag toured")
            miss += m
        return 1 if miss else 0
    arg = None
    if "--screener" in argv:
        i = argv.index("--screener")
        arg = argv[i + 1] if i + 1 < len(argv) else None
        argv = argv[:i] + argv[i + 2:]
    scr = screener_dir(arg)
    if scr is None or not scr.is_dir():
        print(f"REFUSED: screener project not found ({scr}). Pass --screener DIR or set TOUR_SCREENER_DIR.")
        return 2
    run_tour(CMDS, scr, T, set(argv))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
