"""followup_scan - turn the unfinished follow-ups a branch's own commit messages admit to into a checked list.

Reads every commit message in BASE..BRANCH and flags lines with: "to write", "to do", "TODO", "NEEDS_MAX",
"needs Max", "not registered", "unregistered", "not done", "pending", "follow-up"/"followup", "DO NOT LAND",
"not yet", "WIP". Each hit becomes a checklist item, and some are checked mechanically at the branch tip:
  ERRATUM   "E77 to write" -> is E77 defined (a line starting with it) in an errata.md at the tip?   DONE / OPEN
  TESTS     "not registered" -> every `def test_*` in test files the branch added or changed, is its name in a
            tests.json at the tip?                                                              DONE / OPEN (names)
  MAX       NEEDS_MAX / needs Max / DO NOT LAND -> always OPEN (only Max closes it; quote his words when you do)
  MANUAL    anything else -> OPEN until a human ticks it
    python followup_scan.py --repo R --branch origin/claude/x [--base origin/main] [--json]
    python followup_scan.py --selftest
Exit: 0 nothing open, 1 at least one OPEN item, 2 bad args / git error. Read-only.
"""
from __future__ import annotations

import json
import os
import re
import shutil
import stat
import subprocess
import sys
import tempfile
from pathlib import Path

CUE = re.compile(r"(to write|to do\b|\bTODO\b|NEEDS[_ ]MAX|needs max|not registered|unregistered|not done|pending|"
                 r"follow-?ups?\b|DO[- ]NOT[- ]LAND|not yet|\bWIP\b)", re.I)
MAX_CUE = re.compile(r"NEEDS[_ ]MAX|needs max|DO[- ]NOT[- ]LAND", re.I)
ERRATUM = re.compile(r"\b(E\d+)\b")
TEST_CUE = re.compile(r"not registered|unregistered|register", re.I)


class GitError(Exception):
    pass


def _git(repo: Path, *args: str, check: bool = True) -> str:
    r = subprocess.run(["git", "-C", str(repo), *args], capture_output=True)
    if check and r.returncode != 0:
        raise GitError(f"git {' '.join(args)}: {r.stderr.decode('utf-8', 'replace').strip()}")
    return r.stdout.decode("utf-8", "replace")


def commits(repo: Path, base: str, branch: str) -> list:
    raw = _git(repo, "log", "--format=%H%x00%B%x1e", f"{base}..{branch}")
    out = []
    for rec in raw.split("\x1e"):
        rec = rec.strip("\r\n")
        if "\x00" in rec:
            sha, msg = rec.split("\x00", 1)
            out.append((sha.strip(), msg))
    return out


def _files_at(repo: Path, ref: str, name: str) -> list:
    return [f for f in _git(repo, "ls-tree", "-r", "--name-only", "-z", ref).split("\0") if f and Path(f).name == name]


def erratum_written(repo: Path, ref: str, eid: str) -> bool:
    pat = re.compile(r"^[ \t]*(?:[-*|#]+[ \t]*)*(?:\*\*)?" + re.escape(eid) + r"\b", re.M)
    return any(pat.search(_git(repo, "show", f"{ref}:{f}")) for f in _files_at(repo, ref, "errata.md"))


def unregistered_tests(repo: Path, base: str, ref: str) -> list:
    changed = [f for f in _git(repo, "diff", "--name-only", "-z", "--diff-filter=AM", f"{base}...{ref}").split("\0")
               if f and re.search(r"(^|/)test_[^/]*\.py$", f)]
    registry = "".join(_git(repo, "show", f"{ref}:{f}") for f in _files_at(repo, ref, "tests.json"))
    missing = []
    for f in changed:
        for name in re.findall(r"^\s*def (test_\w+)", _git(repo, "show", f"{ref}:{f}"), re.M):
            if name not in registry:
                missing.append(f"{f}::{name}")
    return missing


def scan(repo: Path, base: str, branch: str) -> list:
    items = []
    for sha, msg in commits(repo, base, branch):
        for line in msg.splitlines():
            if not CUE.search(line):
                continue
            found = []                       # one line can carry several follow-ups ("tests ...; errata E77 to write")

            def item(**kw):
                d = {"commit": sha[:9], "line": line.strip(), "kind": "MANUAL", "state": "OPEN", "detail": ""}
                d.update(kw)
                found.append(d)
            if MAX_CUE.search(line):
                item(kind="MAX", detail="only Max closes this; quote his words and source")
            if re.search(r"errat", line, re.I) and ERRATUM.search(line):
                ids = ERRATUM.findall(line)
                missing = [e for e in ids if not erratum_written(repo, branch, e)]
                item(kind="ERRATUM", state="OPEN" if missing else "DONE",
                     detail=("missing at tip: " + ", ".join(missing)) if missing else "written: " + ", ".join(ids))
            if TEST_CUE.search(line) and re.search(r"test", line, re.I):
                miss = unregistered_tests(repo, base, branch)
                item(kind="TESTS", state="OPEN" if miss else "DONE",
                     detail=("not in tests.json: " + ", ".join(miss)) if miss else "all test names registered")
            if not found:
                item()
            items += found
    return items


# ---------------------------------------------------------------- selftest ----------------------------------------

def _rmtree(p: Path) -> None:
    def onerr(func, path, _exc):
        os.chmod(path, stat.S_IWRITE)
        func(path)
    if sys.version_info >= (3, 12):
        shutil.rmtree(p, onexc=onerr)
    else:
        shutil.rmtree(p, onerror=onerr)


def _sandbox() -> Path:
    tmp = Path(tempfile.mkdtemp(prefix="followup_selftest_"))
    cfg = tmp / "gitconfig"
    cfg.write_text("[user]\n\tname = selftest\n\temail = \n[core]\n\tautocrlf = false\n[init]\n\tdefaultBranch = main\n",
                   encoding="utf-8")
    os.environ["GIT_CONFIG_GLOBAL"] = str(cfg)
    os.environ["GIT_CONFIG_NOSYSTEM"] = "1"
    return tmp


def _selftest() -> bool:
    ok = {}
    tmp = _sandbox()
    try:
        r = tmp / "repo"
        r.mkdir()
        _git(r, "init", "-q")
        (r / "errata.md").write_text("- E76 old\n", encoding="utf-8")
        (r / "tests.json").write_text('{"checks": [{"id": "old", "test": "tests/test_old.py::test_old"}]}\n',
                                      encoding="utf-8")
        _git(r, "add", ".")
        _git(r, "commit", "-qm", "base")
        _git(r, "checkout", "-qb", "w3")
        (r / "tests").mkdir()
        (r / "tests" / "test_null.py").write_text("def test_a():\n    pass\n\ndef test_b():\n    pass\n",
                                                  encoding="utf-8")
        _git(r, "add", ".")
        _git(r, "commit", "-qm", "W3 blocked null\n\nThree tests not registered yet; errata E77 to write.\n"
                                 "GT35 threshold (NEEDS_MAX)\nplain line with no cue")
        items = scan(r, "main", "w3")
        kinds = {i["kind"]: i for i in items}
        ok["every follow-up on a cue line becomes an item (3 from 2 lines)"] = len(items) == 3
        ok["E77 not written -> ERRATUM OPEN"] = kinds["ERRATUM"]["state"] == "OPEN" and "E77" in kinds["ERRATUM"]["detail"]
        ok["unregistered tests named -> TESTS OPEN"] = (kinds["TESTS"]["state"] == "OPEN"
                                                       and "test_a" in kinds["TESTS"]["detail"]
                                                       and "test_b" in kinds["TESTS"]["detail"])
        ok["NEEDS_MAX -> MAX OPEN"] = kinds["MAX"]["state"] == "OPEN"
        (r / "errata.md").write_text("- E76 old\n- E77 [NA] the blocked null fix\n", encoding="utf-8")
        (r / "tests.json").write_text('{"checks": [{"id": "old", "test": "tests/test_old.py::test_old"},'
                                      '{"id": "a", "test": "tests/test_null.py::test_a"},'
                                      '{"id": "b", "test": "tests/test_null.py::test_b"}]}\n', encoding="utf-8")
        _git(r, "commit", "-qam", "register tests and write the erratum")
        kinds = {i["kind"]: i for i in scan(r, "main", "w3")}
        ok["after the follow-up commit: ERRATUM DONE"] = kinds["ERRATUM"]["state"] == "DONE"
        ok["after the follow-up commit: TESTS DONE"] = kinds["TESTS"]["state"] == "DONE"
        _git(r, "checkout", "-qb", "prose", "main")
        (r / "errata.md").write_text("- E76 old, superseded by E77 later\n", encoding="utf-8")
        _git(r, "commit", "-qam", "prose")
        ok["a mention of E77 in prose does not count (definition needed)"] = (
            not erratum_written(r, "prose", "E77") and erratum_written(r, "w3", "E77"))
        _git(r, "checkout", "-q", "w3")
        rc = subprocess.run([sys.executable, "-B", str(Path(__file__).resolve()), "--repo", str(r), "--branch", "w3",
                             "--base", "main"], capture_output=True, text=True)
        ok["CLI exits 1 while MAX item open"] = rc.returncode == 1 and "OPEN" in rc.stdout
        _git(r, "checkout", "-qb", "clean", "main")
        (r / "x.txt").write_text("x\n", encoding="utf-8")
        _git(r, "add", ".")
        _git(r, "commit", "-qm", "small fix")
        ok["a branch with no cues has no items"] = scan(r, "main", "clean") == []
        (r / "x.txt").write_text("y\n", encoding="utf-8")
        _git(r, "commit", "-qam", "nightly chain\n\nTODO wire the Windows task")
        man = scan(r, "main", "clean")
        ok["any other cue -> one MANUAL OPEN item"] = [(i["kind"], i["state"]) for i in man] == [("MANUAL", "OPEN")]
    finally:
        _rmtree(tmp)
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    return all(ok.values())


def main(argv: list) -> int:
    if argv[:1] == ["--selftest"]:
        return 0 if _selftest() else 1
    o, as_json, i = {"--repo": ".", "--branch": None, "--base": "origin/main"}, False, 0
    while i < len(argv):
        if argv[i] in o and i + 1 < len(argv):
            o[argv[i]] = argv[i + 1]
            i += 2
        elif argv[i] == "--json":
            as_json, i = True, i + 1
        else:
            print(f"bad argument {argv[i]}")
            return 2
    if not o["--branch"]:
        print(__doc__)
        return 2
    try:
        items = scan(Path(o["--repo"]), o["--base"], o["--branch"])
    except GitError as e:
        print(f"ERROR {e}")
        return 2
    if as_json:
        print(json.dumps(items, indent=1))
    else:
        for it in items:
            box = "[x]" if it["state"] == "DONE" else "[ ]"
            print(f"{box} {it['kind']:8s} {it['commit']} {it['line'][:90]}")
            if it["detail"]:
                print(f"      {it['detail']}")
        n_open = sum(it["state"] == "OPEN" for it in items)
        print(f"{len(items)} follow-up(s), {n_open} OPEN" + (" - do not land until closed or Max says so"
                                                              if n_open else ""))
    return 1 if any(it["state"] == "OPEN" for it in items) else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
