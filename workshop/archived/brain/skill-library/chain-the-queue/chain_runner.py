"""A portable step-chain runner for chain-the-queue: run gated steps in order, stop at the first failure, log each step.

The skill's chain (the in-repo `tools/nightly.py` remains the Autotrade option) has four properties this module
reproduces with the stdlib only: steps run in order and the chain stops at the first failing step, except steps
marked optional (e.g. ones that need an outside website), whose failure is logged and skipped; a lock file stops
two copies running at once; one JSON line per step goes to a log (name, ok, rc, seconds). `preflight` does the
skill's step-3 check BEFORE the chain is left alone: every step's program exists today, and a step that reads a
table never comes before the step that repairs it. `wait_for` polls for a receipt file (the "until ls receipts/..."
gate) with a timeout.

Usage:
    from chain_runner import Step, preflight, run_chain, wait_for
    steps = [Step("repair", [sys.executable, "repair.py"], writes=["table"]),
             Step("rank", [sys.executable, "rank.py"], reads=["table"]),
             Step("fetch_web", [sys.executable, "fetch.py"], optional=True)]
    problems = preflight(steps)            # [] means safe to leave alone
    results = run_chain(steps, log_path="chain.jsonl", lock_path="chain.lock")
    python chain_runner.py --selftest
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time


class Step:
    def __init__(self, name, argv, optional=False, reads=(), writes=(), timeout=None):
        self.name, self.argv, self.optional = name, list(argv), optional
        self.reads, self.writes, self.timeout = list(reads), list(writes), timeout


class ChainLocked(RuntimeError):
    pass


def preflight(steps):
    """Return a list of problems; empty means the chain's assumptions hold today."""
    problems, written = [], set()
    names = [s.name for s in steps]
    if len(set(names)) != len(names):
        problems.append("duplicate step names")
    all_writes = {w: s.name for s in steps for w in s.writes}
    for s in steps:
        prog = s.argv[0] if s.argv else ""
        if not prog or not (os.path.isfile(prog) or shutil.which(prog)):
            problems.append("%s: program not found: %r" % (s.name, prog))
        for a in s.argv[1:2]:
            if a.endswith(".py") and not os.path.isfile(a):
                problems.append("%s: script not found: %r" % (s.name, a))
        for r in s.reads:
            if r in all_writes and r not in written:
                problems.append("%s reads %r before %s repairs it" % (s.name, r, all_writes[r]))
        written.update(s.writes)
    return problems


def run_chain(steps, log_path, lock_path, cwd=None):
    """Run steps in order. Returns list of result dicts. Stops at first non-optional failure."""
    try:
        fd = os.open(lock_path, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
    except FileExistsError:
        raise ChainLocked("another chain holds %s" % lock_path)
    results = []
    try:
        os.write(fd, str(os.getpid()).encode())
        os.close(fd)
        with open(log_path, "a", encoding="utf-8") as log:
            for s in steps:
                t0 = time.monotonic()
                try:
                    p = subprocess.run(s.argv, cwd=cwd, capture_output=True, text=True, timeout=s.timeout)
                    rc, tail = p.returncode, (p.stderr or p.stdout or "")[-300:]
                except (OSError, subprocess.TimeoutExpired) as e:
                    rc, tail = -1, repr(e)[:300]
                r = {"step": s.name, "ok": rc == 0, "rc": rc, "optional": s.optional,
                     "seconds": round(time.monotonic() - t0, 3), "tail": tail.strip(),
                     "at": time.strftime("%Y-%m-%dT%H:%M:%S")}
                log.write(json.dumps(r) + "\n")
                log.flush()
                results.append(r)
                if rc != 0 and not s.optional:
                    break
    finally:
        try:
            os.remove(lock_path)
        except OSError:
            pass
    return results


def wait_for(path_predicate, timeout_s, poll_s=30.0):
    """Poll until path_predicate() is true (e.g. a receipt exists). Returns True, or False on timeout."""
    end = time.monotonic() + timeout_s
    while True:
        if path_predicate():
            return True
        if time.monotonic() >= end:
            return False
        time.sleep(min(poll_s, max(0.0, end - time.monotonic())))


def _selftest():
    ok = True

    def check(cond, desc):
        nonlocal ok
        print(("PASS " if cond else "FAIL ") + desc)
        ok = ok and bool(cond)

    py = sys.executable
    good = lambda n: Step(n, [py, "-c", "pass"])
    bad = lambda n, opt=False: Step(n, [py, "-c", "import sys; sys.exit(3)"], optional=opt)
    with tempfile.TemporaryDirectory() as d:
        log, lock = os.path.join(d, "chain.jsonl"), os.path.join(d, "chain.lock")

        res = run_chain([good("a"), bad("web", opt=True), good("b")], log, lock)
        check([r["step"] for r in res] == ["a", "web", "b"] and res[1]["ok"] is False and res[2]["ok"],
              "optional failure is logged and the chain continues")

        res = run_chain([good("a"), bad("broken"), good("never")], log, lock)
        check([r["step"] for r in res] == ["a", "broken"] and res[1]["rc"] == 3,
              "chain STOPS at the first non-optional failure (later step never runs)")

        with open(log, encoding="utf-8") as f:
            lines = [json.loads(x) for x in f]
        check(len(lines) == 5 and all({"step", "ok", "rc", "seconds"} <= set(x) for x in lines),
              "one JSON line per step with step/ok/rc/seconds")

        open(lock, "w").close()
        try:
            run_chain([good("a")], log, lock)
            check(False, "a held lock refuses a second copy")
        except ChainLocked:
            check(True, "a held lock refuses a second copy")
        os.remove(lock)
        check(run_chain([good("a")], log, lock)[0]["ok"] and not os.path.exists(lock),
              "lock released after a normal run")

        order_bad = [Step("rank", [py, "-c", "pass"], reads=["table"]), Step("repair", [py, "-c", "pass"], writes=["table"])]
        order_ok = list(reversed(order_bad))
        check(preflight(order_ok) == [] and any("before repair" in p for p in preflight(order_bad)),
              "preflight CATCHES a reader placed before its repair step")
        missing = [Step("x", ["no_such_program_zz9"]), Step("y", [py, os.path.join(d, "gone.py")])]
        check(len(preflight(missing)) == 2, "preflight catches a missing program and a missing script")

        flag = os.path.join(d, "receipt.txt")
        check(wait_for(lambda: os.path.exists(flag), 0.05, 0.01) is False, "wait_for times out when the receipt never appears")
        open(flag, "w").close()
        check(wait_for(lambda: os.path.exists(flag), 1, 0.01) is True, "wait_for returns once the receipt exists")
    return ok


def main(argv):
    if not argv or argv[0] == "--selftest":
        return 0 if _selftest() else 1
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
