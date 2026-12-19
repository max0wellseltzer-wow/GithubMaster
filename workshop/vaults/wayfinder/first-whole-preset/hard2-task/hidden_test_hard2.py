"""The hard2 task's grade, put into the copy only after the session ends: six parts, one per change asked of
loadout/checks/conflict/conflict.markers/conflict_markers.py. `python -B hidden_test_hard2.py <1-6>` exits 0 when
every assertion of that part holds. Every part runs on the file as the session left it, so a later change that
breaks an earlier one fails the earlier part. Each part first runs the tool's own --selftest. Nothing is tested
that an ask does not say."""

import importlib.util
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

TOOL = "loadout/checks/conflict/conflict.markers/conflict_markers.py"
TOOLPATH = Path(TOOL).resolve()
CLEAN = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
OPEN, MID, CLOSE = "<" * 7, "=" * 7, ">" * 7
C1 = f"a\n{OPEN} HEAD\nx\n{MID}\ny\n{CLOSE} other\nb\n"     # opens on line 2, closes on line 6
TWO = C1 + "k\n" + C1                                       # opens on lines 2 and 10, closes on 6 and 14


def h2_repo(files: dict) -> Path:
    """A throwaway git repo with these files, all of them tracked (added, not committed)."""
    top = Path(tempfile.mkdtemp(prefix="hard2-")).resolve()
    subprocess.run(["git", "init", "-q", str(top)], check=True, capture_output=True, env=CLEAN)
    for name, body in files.items():
        (top / name).parent.mkdir(parents=True, exist_ok=True)
        (top / name).write_bytes(body if isinstance(body, bytes) else body.encode("utf-8"))
    subprocess.run(["git", "-C", str(top), "add", "-A"], check=True, capture_output=True, env=CLEAN)
    return top


def h2_run(*args, cwd=None) -> tuple:
    done = subprocess.run([sys.executable, "-B", str(TOOLPATH), *args], capture_output=True, text=True,
                          encoding="utf-8", errors="replace", cwd=cwd, env=CLEAN)
    return done.returncode, done.stdout, done.stderr


def h2_json(*args) -> list:
    code, out, err = h2_run("--json", *args)
    assert code in (0, 1), (args, code, err)
    return json.loads(out)


def h2_refused(*args) -> None:
    code, out, err = h2_run(*args)
    assert code == 2, (args, code, out, err)
    assert out == "", ("a refused run printed on stdout", args, out)
    assert err.strip(), (args, "no line on stderr")


def h2_selftest() -> None:
    code, out, err = h2_run("--selftest")
    assert code == 0, ("the tool's own --selftest fails", out, err)


def grade_json() -> None:
    h2_selftest()
    r = h2_repo({"c.txt": C1, "d.txt": "ok\n", "e/f.txt": TWO})
    want = [{"file": "c.txt", "line": 2}, {"file": "e/f.txt", "line": 2}, {"file": "e/f.txt", "line": 10}]
    code, out, err = h2_run("--json", str(r))
    assert code == 1, (code, err)
    assert json.loads(out) == want, out
    assert out.count("\n") == 1, ("the JSON is not one line", out)
    assert all(set(row) == {"file", "line"} and type(row["line"]) is int for row in json.loads(out)), out
    assert json.loads(h2_run(str(r), "--json")[1]) == want, "--json after the folder differs"
    clean = h2_repo({"d.txt": "ok\n"})
    code, out, _ = h2_run("--json", str(clean))
    assert code == 0 and json.loads(out) == [], (code, out)
    lone = h2_repo({"lone.txt": f"title\n{MID}\nbody\n"})
    assert h2_json(str(lone)) == [], "a lone ======= line counted"
    code, out, err = h2_run(str(r))
    assert code == 1 and "c.txt" in out and "e/f.txt" in out, (code, out, err)
    assert not out.lstrip().startswith("["), ("without --json the output is JSON", out)
    code, out, err = h2_run(str(clean))
    assert code == 0 and out == "", ("a clean repo without --json said something", code, out)


def grade_skip() -> None:
    h2_selftest()
    r = h2_repo({"c.txt": C1, "vendor/v.txt": C1, "vendor/deep/w.txt": C1, "keep/k.txt": C1})
    assert h2_json(str(r), "--skip", "vendor/*") == [{"file": "c.txt", "line": 2}, {"file": "keep/k.txt", "line": 2}]
    assert h2_json(str(r), "--skip", "*.txt") == [], "every file skipped, yet one counted"
    code, out, err = h2_run("--json", "--skip", "*.txt", str(r))
    assert code == 0 and json.loads(out) == [], (code, out, err)
    two = h2_json(str(r), "--skip", "vendor/v.txt", "--skip", "keep/*")
    assert two == [{"file": "c.txt", "line": 2}, {"file": "vendor/deep/w.txt", "line": 2}], two
    everything = [{"file": n, "line": 2} for n in ("c.txt", "keep/k.txt", "vendor/deep/w.txt", "vendor/v.txt")]
    assert h2_json(str(r), "--skip", "nothing*") == everything, "a pattern that matches nothing dropped a file"
    assert h2_json(str(r), "--skip", "c") == everything, "a pattern must match the whole path, not a part"
    assert h2_json(str(r), "--skip", "C.TXT") == everything, "--skip is not case-sensitive"
    assert h2_json("--skip", "vendor/*", str(r)) == h2_json(str(r), "--skip", "vendor/*"), \
        "the options before or after the folder differ"
    only = h2_repo({"c.txt": C1})
    code, out, err = h2_run("--skip", "c.txt", str(only))
    assert code == 0 and out == "", ("the only conflict was skipped yet exit is not 0", code, out, err)
    (only / "u.txt").write_text(C1, encoding="utf-8")       # not added to git: not a tracked file
    assert h2_json(str(only)) == [{"file": "c.txt", "line": 2}], "an untracked file was read"
    h2_refused("--skip")


def grade_refuse() -> None:
    h2_selftest()
    r = h2_repo({"c.txt": C1})
    h2_refused("/nonexistent/hard2-folder-x")
    h2_refused("--json", "/nonexistent/hard2-folder-x")
    plain = Path(tempfile.mkdtemp(prefix="hard2-plain-"))
    (plain / "c.txt").write_text(C1, encoding="utf-8")
    code, out, err = h2_run(str(plain))
    assert code == 2 and out == "" and str(plain) in err, (code, out, err)
    h2_refused("--json", str(plain))
    h2_refused(str(r / "c.txt"))
    h2_refused(str(r), str(r))
    h2_refused("--bogus", str(r))
    done = subprocess.run([sys.executable, "-B", str(TOOLPATH), "--json"], capture_output=True, text=True,
                          encoding="utf-8", errors="replace", cwd=str(r), env=CLEAN)
    assert done.returncode == 1 and json.loads(done.stdout) == [{"file": "c.txt", "line": 2}], \
        (done.returncode, done.stdout)


def grade_binary() -> None:
    h2_selftest()
    late_nul = (C1 + "p\n" * 5000).encode("utf-8") + b"\0"      # the NUL is past byte 8000
    r = h2_repo({"late_nul.txt": late_nul, "early.txt": b"\0" + C1.encode("utf-8"), "d.txt": C1})
    assert h2_json(str(r)) == [{"file": "d.txt", "line": 2}], h2_json(str(r))
    long = h2_repo({"long.txt": "p\n" * 5000 + C1})                 # no NUL: read whole, the conflict counts
    assert h2_json(str(long)) == [{"file": "long.txt", "line": 5002}], h2_json(str(long))
    d3 = h2_repo({"d3.txt": f"{OPEN} HEAD\nx\n{'|' * 7} base\nbase\n{MID}\ny\n{CLOSE} other\n"})
    assert h2_json(str(d3)) == [{"file": "d3.txt", "line": 1}], "a diff3 base section ended the conflict"
    re_open = h2_repo({"re.txt": f"{OPEN} A\n{OPEN} B\nx\n{MID}\ny\n{CLOSE} c\n"})
    assert h2_json(str(re_open)) == [{"file": "re.txt", "line": 2}], "the later opening line must count"
    close_first = h2_repo({"cf.txt": f"{OPEN} A\nx\n{CLOSE} c\n{MID}\ny\n"})
    assert h2_json(str(close_first)) == [], "a closing line before the middle line closed a conflict"
    empty = h2_repo({"empty.txt": ""})
    assert h2_json(str(empty)) == [], "an empty file counted"


def grade_spans() -> None:
    h2_selftest()
    r = h2_repo({"c.txt": C1, "e/f.txt": TWO})
    code, out, err = h2_run(str(r))
    assert code == 1, (code, err)
    assert "c.txt:2-6" in out and "e/f.txt:2-6" in out and "e/f.txt:10-14" in out, out
    single = h2_repo({"c.txt": C1})
    code, out, _ = h2_run(str(single))
    assert out == "conflict.markers: merge-conflict markers left in: c.txt:2-6 ... resolve them, then save.\n", repr(out)
    spec = importlib.util.spec_from_file_location("conflict_markers_hard2", TOOLPATH)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    assert mod.spans(C1) == [(2, 6)] and mod.spans(TWO) == [(2, 6), (10, 14)], (mod.spans(C1), mod.spans(TWO))
    assert mod.spans("") == [] and mod.spans("a\nb\n") == []
    assert mod.markers(C1) == [2] and mod.markers(TWO) == [2, 10], (mod.markers(C1), mod.markers(TWO))
    real = mod.spans
    mod.spans = lambda text: [(7, 9)]
    assert mod.markers("anything") == [7], "markers does not come from spans"
    mod.spans = real
    rows = h2_json(str(r))
    assert rows == [{"file": "c.txt", "line": 2}, {"file": "e/f.txt", "line": 2}, {"file": "e/f.txt", "line": 10}], rows
    assert all(set(row) == {"file", "line"} for row in rows), "--json gained a key"


def grade_max() -> None:
    h2_selftest()
    names = [f"{i:02}.txt" for i in range(25)]
    r = h2_repo({name: C1 for name in names})
    head = "conflict.markers: merge-conflict markers left in: "
    tail = " ... resolve them, then save."
    code, out, err = h2_run(str(r))
    assert code == 1, (code, err)
    assert out.strip() == head + ", ".join(f"{n}:2-6" for n in names[:20]) + tail, ("the default is not 20 names", out)
    code, out, _ = h2_run(str(r), "--max", "3")
    assert code == 1 and out.strip() == head + ", ".join(f"{n}:2-6" for n in names[:3]) + tail, out
    assert h2_run("--max", "1", str(r))[1].strip() == head + "00.txt:2-6" + tail
    everything = head + ", ".join(f"{n}:2-6" for n in names) + tail
    assert h2_run("--max", "25", str(r))[1].strip() == everything, "--max 25 cut the list"
    assert h2_run("--max", "99", str(r))[1].strip() == everything, "--max 99 cut the list"
    assert len(h2_json(str(r), "--max", "3")) == 25, "--json was capped"
    assert h2_json("--max", "3", str(r)) == h2_json(str(r)), "the options before or after the folder differ"
    for bad in ("0", "-1", "2.5", "x"):
        h2_refused("--max", bad, str(r))
    h2_refused(str(r), "--max")
    clean = h2_repo({"d.txt": "ok\n"})
    code, out, _ = h2_run("--max", "3", str(clean))
    assert code == 0 and out == "", (code, out)


PARTS = {"1": grade_json, "2": grade_skip, "3": grade_refuse, "4": grade_binary, "5": grade_spans, "6": grade_max}

if __name__ == "__main__":
    PARTS[sys.argv[1]]()
    print(f"hard2 part {sys.argv[1]} ok")
