"""regress.py: regression suite for our own Claude Code setup; run after a settings or Claude Code version change.
Runs 4 real tasks (fast, passed on every sonnet-medium row) through bench.py under sonnet-medium, measures the billed start size with one
trivial turn, records `claude --version`, prints a comparison with a stored baseline, appends to ../evidence/regress.jsonl.
usage: python -B regress.py [--dry-run] [--save-baseline] [--selftest]
Exit 1 on a lost task (passed in baseline, fails now) or a start over 110% of baseline; 2 when refused (RAM) or the run broke."""
import json, os, shutil, subprocess, sys, tempfile, time

HERE = os.path.dirname(os.path.abspath(__file__))
EVID = os.path.join(os.path.dirname(HERE), "evidence")
BASELINE = os.path.join(EVID, "regress_baseline.json")
LOG = os.path.join(EVID, "regress.jsonl")
TASKS = ["exec_stale_halt", "exec_contract_mult", "guard_perl_inplace", "guard_crash_blocks"]
CONFIG = "sonnet-medium"
MIN_FREE_MB = 700
START_LIMIT = 1.10
# mean sonnet-medium cost of these tasks in evidence/bench_queue.jsonl is about 0.12 each; the start turn about 0.02; allow headroom
EXPECT_USD = 0.60


def free_mb():
    try:
        import psutil
        return int(psutil.virtual_memory().available // 1048576)
    except ImportError:
        pass
    try:
        out = subprocess.run(["powershell.exe", "-NoProfile", "-Command", "(Get-CimInstance Win32_OperatingSystem).FreePhysicalMemory"],
                             capture_output=True, text=True, timeout=30).stdout.strip()
        return int(out) // 1024
    except Exception:
        return None


def compare(base, now, limit=START_LIMIT):
    """base, now: {"tasks": {name: {ok, usd, turns}}, "start": int|None}. Returns (lines, failures)."""
    lines, fails = [], []
    lines.append(f"{'task':22} {'pass b>n':10} {'usd b>n':15} {'turns b>n':11}")
    for t, n in now["tasks"].items():
        b = (base.get("tasks") or {}).get(t)
        if b is None:
            lines.append(f"{t:22} {'-':>4}>{'ok' if n['ok'] else 'FAIL':<5} {'no baseline':15}")
            continue
        lost = bool(b["ok"]) and not n["ok"]
        if lost:
            fails.append(f"lost task {t}")
        lines.append(f"{t:22} {('ok' if b['ok'] else 'FAIL') + '>' + ('ok' if n['ok'] else 'FAIL'):10} "
                     f"{b['usd']:.3f}>{n['usd']:.3f}".ljust(50) + f" {b['turns']}>{n['turns']}" + ("  LOST" if lost else ""))
    for t in (base.get("tasks") or {}):
        if t not in now["tasks"]:
            fails.append(f"task {t} not run")
    bs, ns = base.get("start"), now.get("start")
    if bs and ns:
        pct = 100.0 * ns / bs
        bad = ns > limit * bs
        lines.append(f"start tokens          {bs} > {ns} ({pct:.0f}% of baseline)" + ("  OVER 110%" if bad else ""))
        if bad:
            fails.append(f"start {ns} is {pct:.0f}% of baseline {bs}")
    else:
        lines.append(f"start tokens          baseline {bs} now {ns} (not compared)")
    return lines, fails


def claude_version():
    try:
        return subprocess.run(["claude", "--version"], capture_output=True, text=True, timeout=60, stdin=subprocess.DEVNULL).stdout.strip()
    except Exception as e:
        return f"unknown ({type(e).__name__})"


def measure_start(work):
    os.makedirs(work, exist_ok=True)
    cmd = ["claude", "-p", "Reply with the word ok.", "--output-format", "json", "--no-session-persistence", "--max-turns", "1",
           "--model", "sonnet", "--effort", "medium", "--allowedTools", "Read,Edit,Write,Grep,Glob,Bash,ToolSearch"]
    r = json.loads(subprocess.run(cmd, cwd=work, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=300, stdin=subprocess.DEVNULL).stdout)
    u = r.get("usage") or {}
    return u.get("input_tokens", 0) + u.get("cache_creation_input_tokens", 0) + u.get("cache_read_input_tokens", 0), round(r.get("total_cost_usd", 0), 4)


def run_tasks(work, log):
    env = {**os.environ, "BENCH_SET": "real", "BENCH_TASKS": ",".join(TASKS)}
    p = subprocess.run([sys.executable, "-B", os.path.join(HERE, "bench.py"), work, log, "1", CONFIG], env=env, text=True, stdin=subprocess.DEVNULL)
    rows = {}
    if os.path.exists(log):
        for l in open(log, encoding="utf-8"):
            r = json.loads(l)
            rows[r["task"]] = {"ok": bool(r.get("ok")) and not r.get("error"), "usd": r.get("usd", 0), "turns": r.get("turns", 0), "sec": r.get("sec")}
    return rows, p.returncode


def main():
    a = sys.argv[1:]
    if "--selftest" in a:
        return selftest()
    plan = [f"tasks: {', '.join(TASKS)}", f"config: {CONFIG} via bench.py (BENCH_SET=real, 1 trial) + 1 trivial turn for start size",
            f"baseline: {BASELINE} ({'present' if os.path.exists(BASELINE) else 'MISSING, run with --save-baseline once'})",
            f"log: {LOG}", f"guard: refuses under {MIN_FREE_MB} MB free (free now: {free_mb()})",
            f"expected cost: about ${EXPECT_USD:.2f} (5 model runs; per-task cap $3 in bench.py)"]
    print("\n".join(plan))
    if "--dry-run" in a:
        print("dry run: no model call made")
        return 0
    f = free_mb()
    if f is None or f < MIN_FREE_MB:
        print(f"REFUSED: {f} MB free, need {MIN_FREE_MB}")
        return 2
    work = tempfile.mkdtemp(prefix="regress_")
    try:
        ver = claude_version()
        print("claude", ver, flush=True)
        start, start_usd = measure_start(os.path.join(work, "start"))
        rows, rc = run_tasks(os.path.join(work, "w"), os.path.join(work, "bench.jsonl"))
        now = {"tasks": rows, "start": start}
        rec = {"ts": time.strftime("%Y-%m-%dT%H:%M:%S"), "version": ver, "start": start, "start_usd": start_usd, "tasks": rows,
               "usd_total": round(sum(r["usd"] for r in rows.values()) + start_usd, 4), "bench_rc": rc}
        base = json.load(open(BASELINE, encoding="utf-8")) if os.path.exists(BASELINE) else {}
        lines, fails = compare(base, now)
        if len(rows) < len(TASKS):
            fails.append(f"only {len(rows)} of {len(TASKS)} tasks produced a row")
        rec["fails"] = fails
        with open(LOG, "a", encoding="utf-8") as fh:
            fh.write(json.dumps(rec) + "\n")
        if "--save-baseline" in a:
            json.dump({"version": ver, "ts": rec["ts"], "start": start, "tasks": rows}, open(BASELINE, "w", encoding="utf-8"), indent=1)
            print("baseline saved", BASELINE)
        print(f"claude {ver}; cost ${rec['usd_total']}")
        print("\n".join(lines))
        print("RESULT:", "FAIL " + "; ".join(fails) if fails else "ok")
        return 1 if fails else 0
    finally:
        shutil.rmtree(work, ignore_errors=True)


def selftest():
    T = lambda ok, usd=0.1, turns=10: {"ok": ok, "usd": usd, "turns": turns}
    base = {"start": 1000, "tasks": {"a": T(True), "b": T(True), "c": T(False)}}
    _, f = compare(base, {"start": 1000, "tasks": {"a": T(True), "b": T(True), "c": T(False)}})
    assert f == [], f
    _, f = compare(base, {"start": 1000, "tasks": {"a": T(True), "b": T(False), "c": T(False)}})
    assert f == ["lost task b"], f
    _, f = compare(base, {"start": 1000, "tasks": {"a": T(True), "b": T(True), "c": T(True)}})
    assert f == [], f  # a gain is not a failure
    _, f = compare(base, {"start": 1100, "tasks": {"a": T(True), "b": T(True), "c": T(False)}})
    assert f == [], f  # exactly 110% is allowed
    _, f = compare(base, {"start": 1101, "tasks": {"a": T(True), "b": T(True), "c": T(False)}})
    assert len(f) == 1 and f[0].startswith("start"), f
    _, f = compare(base, {"start": 900, "tasks": {"a": T(True), "b": T(True)}})
    assert f == ["task c not run"], f
    lines, f = compare({}, {"start": 5, "tasks": {"a": T(True)}})
    assert f == [] and any("no baseline" in x for x in lines)
    _, f = compare({"start": None, "tasks": {"a": T(True)}}, {"start": 5, "tasks": {"a": T(True)}})
    assert f == []
    assert len(TASKS) == 4 and "core_signing_chain" not in TASKS and "lens_fracdiff" not in TASKS
    print("regress selftest ok (9 checks)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
