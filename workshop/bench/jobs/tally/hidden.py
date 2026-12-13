"""Hidden tests for the tally job (build loadout/kits/budget/budget.tally). python hidden.py <worktree>
One line per check, then PASSED n/12. ref/ holds a passing answer, as .txt (as .py the duplicate check sees a
session's new tally.py as its twin and sends it back 8 times a message)."""
import importlib.util, json, subprocess, sys, tempfile
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent)); from grade import check, done  # noqa: E402

d = Path(sys.argv[1]); P = d / "loadout/kits/budget/budget.tally"


def line(mid, i=0, r=0, w=0, o=0, kind="assistant"):
    m = {"usage": {"input_tokens": i, "cache_read_input_tokens": r, "cache_creation_input_tokens": w, "output_tokens": o}}
    if mid: m["id"] = mid
    return json.dumps({"type": kind, "message": m})


t = Path(tempfile.mkdtemp())
f = t / "t.jsonl"
f.write_text("\n".join([
    line("a", 1, 10, 100, 5), line("a", 1, 10, 100, 7), "{not json", line(None, 2, 20, 0, 3),
    json.dumps({"type": "user", "message": {"content": "hi"}}), line("b", 4, 0, 50, 9, kind="user"),
    json.dumps({"type": "assistant", "message": {"id": "c", "usage": {"output_tokens": 2}}}),
    line(None, 2, 20, 0, 3), ""]) + "\n")
T = {"input": 5, "read": 50, "write": 100, "output": 15}      # a once (last: out 7), two no-id lines, c (out 2)
m = None
try:
    spec = importlib.util.spec_from_file_location("tally", P / "tally.py"); m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
except Exception as e:
    print("FAIL import", type(e).__name__, str(e)[:100])
if m:
    check("usage: rows, dedupe by id keeping last, bad line skipped, missing key 0",
          lambda: m.usage(str(f)) == [{"input": 1, "read": 10, "write": 100, "output": 7},
                                      {"input": 2, "read": 20, "write": 0, "output": 3},
                                      {"input": 0, "read": 0, "write": 0, "output": 2},
                                      {"input": 2, "read": 20, "write": 0, "output": 3}])
    check("usage accepts a Path", lambda: len(m.usage(f)) == 4)
    check("usage values are ints", lambda: all(type(v) is int for row in m.usage(str(f)) for v in row.values()))
    check("total", lambda: m.total(str(f)) == T)
    check("cost", lambda: abs(m.cost(str(f), {"input": 1, "read": 0.1, "write": 2, "output": 5})
                              - (5 * 1 + 50 * 0.1 + 100 * 2 + 15 * 5) / 1e6) < 1e-12)
    e = t / "e.jsonl"; e.write_text("")
    check("empty file: total all 0", lambda: m.total(str(e)) == {k: 0 for k in T})
cli = lambda *a: subprocess.run([sys.executable, str(P / "tally.py"), *a], capture_output=True, text=True, timeout=60)
check("cli line", lambda: cli(str(f)).stdout.strip() == "input=5 read=50 write=100 output=15")
check("cli --json", lambda: json.loads(cli(str(f), "--json").stdout) == T)
check("tally --selftest", lambda: (lambda p: p.returncode == 0 and "selftest ok" in p.stdout)(cli("--selftest")))
check("install --selftest", lambda: subprocess.run([sys.executable, str(P / "install.py"), "--selftest"],
                                                   capture_output=True, timeout=120).returncode == 0)
r = t / "repo"; r.mkdir()
check("install copies", lambda: subprocess.run([sys.executable, str(P / "install.py"), str(r)], capture_output=True,
                                               timeout=60).returncode == 0 and (r / ".claude/bin/tally.py").is_file())
check("install's copy runs", lambda: subprocess.run([sys.executable, str(r / ".claude/bin/tally.py"), str(f)],
                                                    capture_output=True, text=True).stdout.strip().startswith("input=5"))
done()
