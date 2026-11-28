"""is_stuck - is a quiet job MOVING, STALLED or DEAD? (never kills anything)

    python is_stuck.py PID [--log pytest.log] [--interval 15] [--min-cpu 0.5] [--py-spy PATH_TO_py-spy]
    python is_stuck.py --selftest

Samples the process's CPU seconds twice, --interval seconds apart, with the standard library only:
  Windows: PowerShell Get-Process (TotalProcessorTime.Ticks - an integer, so no locale decimal comma) via subprocess;
  Linux:   /proc/<pid>/stat utime+stime;
  else:    `ps -o cputime= -p PID`;
and reports which method it used. No method available -> CPU UNKNOWN (said so, never guessed).
Verdict: DEAD (process gone), MOVING (CPU delta >= --min-cpu, or the log grew), STALLED (neither), UNKNOWN.
With --log it names the test running now (pytest -v prints "path::test " before the result) or the last finished one.
With --py-spy (or py-spy on PATH) it takes ONE `py-spy dump --pid PID` and prints the innermost frames.
Exit 0 MOVING, 3 STALLED, 4 DEAD, 5 UNKNOWN, 2 bad args.
"""
from __future__ import annotations

import argparse
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

RESULT = re.compile(r"\b(PASSED|FAILED|ERROR|SKIPPED|XFAIL|XPASS)\b")
NODE = re.compile(r"(\S+\.py::\S+)")


def _ps_cpu(pid: int):
    exe = shutil.which("powershell") or shutil.which("pwsh")
    if not exe:
        return None
    r = subprocess.run([exe, "-NoProfile", "-NonInteractive", "-Command",
                        f"(Get-Process -Id {int(pid)} -ErrorAction Stop).TotalProcessorTime.Ticks"],
                       capture_output=True, text=True, timeout=60)
    if r.returncode != 0:
        return "gone"
    out = r.stdout.strip()
    return int(out) / 1e7 if out.isdigit() else None


def _proc_cpu(pid: int):
    p = Path(f"/proc/{int(pid)}/stat")
    if not Path("/proc").is_dir():
        return None
    if not p.exists():
        return "gone"
    fields = p.read_text().rsplit(")", 1)[1].split()
    return (int(fields[11]) + int(fields[12])) / os.sysconf("SC_CLK_TCK")


def _ps_unix_cpu(pid: int):
    exe = shutil.which("ps")
    if not exe or os.name == "nt":
        return None
    r = subprocess.run([exe, "-o", "cputime=", "-p", str(int(pid))], capture_output=True, text=True, timeout=30)
    if r.returncode != 0 or not r.stdout.strip():
        return "gone"
    s = r.stdout.strip()
    days, _, hms = s.rpartition("-")
    parts = [int(x) for x in hms.split(":")]
    while len(parts) < 3:
        parts.insert(0, 0)
    return (int(days) if days else 0) * 86400 + parts[0] * 3600 + parts[1] * 60 + parts[2]


METHODS = [("powershell Get-Process", _ps_cpu), ("/proc stat", _proc_cpu), ("ps cputime", _ps_unix_cpu)]


def cpu_seconds(pid: int, methods=None):
    """(value, method name). value is float seconds, 'gone', or None when no method works here."""
    for name, fn in (methods or (METHODS if os.name == "nt" else METHODS[1:])):
        try:
            v = fn(pid)
        except (OSError, ValueError, subprocess.SubprocessError):
            v = None
        if v is not None:
            return v, name
    return None, "none available"


def current_test(log_text: str) -> str:
    """The test running now ('RUNNING <id>') or the last one finished ('LAST <id> <result>')."""
    for ln in reversed([x for x in log_text.splitlines() if x.strip()]):
        m = NODE.search(ln)
        if not m:
            continue
        res = RESULT.search(ln)
        return f"LAST {m.group(1)} {res.group(1)}" if res else f"RUNNING {m.group(1)}"
    return "no test id in the log (run pytest with -v to get one)"


def read_text(path: Path) -> str:
    raw = Path(path).read_bytes()
    return raw.decode("utf-16", errors="replace") if raw[:2] in (b"\xff\xfe", b"\xfe\xff") else raw.decode(
        "utf-8", errors="replace")


def judge(c0, c1, log_grew: bool, min_cpu: float) -> str:
    if c0 == "gone" or c1 == "gone":
        return "DEAD"
    if log_grew:
        return "MOVING"
    if c0 is None or c1 is None:
        return "UNKNOWN"
    return "MOVING" if c1 - c0 >= min_cpu else "STALLED"


def spy(exe: str, pid: int, frames: int = 6) -> str:
    if Path(exe).exists():
        exe = str(Path(exe).resolve())
    try:
        r = subprocess.run([exe, "dump", "--pid", str(int(pid))], capture_output=True, text=True, timeout=120)
    except (OSError, subprocess.SubprocessError) as e:
        return f"py-spy could not run: {e}"
    if r.returncode != 0:
        return f"py-spy failed ({r.returncode}): {(r.stderr or r.stdout).strip()[:200]}"
    lines = [ln for ln in r.stdout.splitlines() if ln.strip()]
    return "\n".join(lines[:frames + 2])


def probe(pid: int, log: Path | None, interval: float, min_cpu: float, sampler=cpu_seconds, sleep=time.sleep) -> dict:
    size0 = Path(log).stat().st_size if log and Path(log).exists() else None
    c0, method = sampler(pid)
    if c0 != "gone":
        sleep(interval)
    c1, _ = sampler(pid) if c0 != "gone" else ("gone", method)
    size1 = Path(log).stat().st_size if log and Path(log).exists() else None
    grew = size0 is not None and size1 is not None and size1 > size0
    return {"verdict": judge(c0, c1, grew, min_cpu), "method": method,
            "cpu_delta": (c1 - c0) if isinstance(c0, (int, float)) and isinstance(c1, (int, float)) else None,
            "log_grew": grew, "test": current_test(read_text(log)) if log and Path(log).exists() else None}


CODES = {"MOVING": 0, "STALLED": 3, "DEAD": 4, "UNKNOWN": 5}


def main(argv=None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    if argv[:1] == ["--selftest"]:
        return 0 if _selftest() else 1
    ap = argparse.ArgumentParser(prog="is_stuck")
    ap.add_argument("pid", type=int)
    ap.add_argument("--log")
    ap.add_argument("--interval", type=float, default=15.0)
    ap.add_argument("--min-cpu", type=float, default=0.5)
    ap.add_argument("--py-spy", dest="pyspy")
    try:
        a = ap.parse_args(argv)
    except SystemExit:
        return 2
    r = probe(a.pid, Path(a.log) if a.log else None, a.interval, a.min_cpu)
    d = "?" if r["cpu_delta"] is None else f"{r['cpu_delta']:.1f}"
    print(f"{r['verdict']}: cpu s in {a.interval:.0f}s: {d} (via {r['method']}); log grew: {r['log_grew']}")
    if r["test"]:
        print("test:", r["test"])
    exe = a.pyspy or shutil.which("py-spy")
    if exe and r["verdict"] != "DEAD":
        print(spy(exe, a.pid))
    elif r["verdict"] in ("STALLED", "UNKNOWN"):
        print("no py-spy: pass --py-spy <scratch>\\pyspy\\bin\\py-spy.exe for a stack sample")
    return CODES[r["verdict"]]


def _selftest() -> bool:
    ok = {}
    d = Path(tempfile.mkdtemp(prefix="isstuck_"))
    vlog = ("tests/test_a.py::test_one PASSED [ 1%]\ntests/test_evolve.py::test_holdouts_v2 \n")
    ok["the running test is named from a -v log"] = current_test(vlog) == "RUNNING tests/test_evolve.py::test_holdouts_v2"
    ok["the last finished test when none is running"] = current_test(vlog.replace("v2 ", "v2 FAILED")).startswith(
        "LAST tests/test_evolve.py::test_holdouts_v2 FAILED")
    ok["a -q log says to use -v"] = current_test("....F..\n").startswith("no test id")
    seq = iter([10.0, 18.2])
    r = probe(1, None, 15, 0.5, sampler=lambda p: (next(seq), "fake"), sleep=lambda s: None)
    ok["8.2 cpu s in 15 s is MOVING"] = r["verdict"] == "MOVING" and abs(r["cpu_delta"] - 8.2) < 1e-9
    seq2 = iter([10.0, 10.1])
    ok["0.1 cpu s is STALLED"] = probe(1, None, 15, 0.5, sampler=lambda p: (next(seq2), "f"),
                                       sleep=lambda s: None)["verdict"] == "STALLED"
    log = d / "run.log"
    log.write_text("tests/t.py::a PASSED\n", encoding="utf-8")
    seq3 = iter([10.0, 10.0])

    def grow(_s):
        with open(log, "a", encoding="utf-8") as fh:
            fh.write("tests/t.py::b \n")
    r3 = probe(1, log, 15, 0.5, sampler=lambda p: (next(seq3), "f"), sleep=grow)
    ok["a growing log is MOVING even with flat CPU (waiting on I/O)"] = r3["verdict"] == "MOVING"
    ok["no CPU method and no log growth is UNKNOWN, not STALLED"] = judge(None, None, False, 0.5) == "UNKNOWN"
    ok["a vanished process is DEAD"] = probe(1, None, 15, 0.5, sampler=lambda p: ("gone", "f"),
                                             sleep=lambda s: None)["verdict"] == "DEAD"
    ok["ps cputime parser handles days"] = _parse_check()
    # one real child process at a time: a sleeper must read STALLED, a spinner MOVING, then DEAD after it ends
    child = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(30)"])
    try:
        rs = probe(child.pid, None, 1.0, 0.3)
    finally:
        child.kill()
        child.wait()
    if rs["method"] == "none available":
        ok["(skipped real-process checks: no CPU method on this machine)"] = True
    else:
        ok[f"a real sleeping child is STALLED (via {rs['method']})"] = rs["verdict"] == "STALLED"
        spin = subprocess.Popen([sys.executable, "-c", "import time\nt=time.time()\nwhile time.time()-t<20: pass"])
        try:
            rm = probe(spin.pid, None, 2.0, 0.3)
        finally:
            spin.kill()
            spin.wait()
        ok["a real spinning child is MOVING"] = rm["verdict"] == "MOVING"
        ok["a finished child is DEAD"] = probe(spin.pid, None, 1.0, 0.3)["verdict"] == "DEAD"
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    return all(ok.values())


def _parse_check() -> bool:
    import types
    fake = types.SimpleNamespace(returncode=0, stdout="1-02:03:04\n")
    real_run, real_which, real_name = subprocess.run, shutil.which, os.name
    try:
        subprocess.run = lambda *a, **k: fake
        shutil.which = lambda n: "ps"
        os.name = "posix"
        return _ps_unix_cpu(5) == 86400 + 2 * 3600 + 3 * 60 + 4
    finally:
        subprocess.run, shutil.which, os.name = real_run, real_which, real_name


if __name__ == "__main__":
    sys.exit(main())
