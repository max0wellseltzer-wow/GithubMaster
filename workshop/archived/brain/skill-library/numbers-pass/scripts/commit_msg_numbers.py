"""commit_msg_numbers.py - the numbers pass as a commit-msg hook: every count in a commit message must be in the
saved evidence (the check's own output, tests.json), or the commit is refused.

    python commit_msg_numbers.py save FILE [FILE ...] [--repo R]    # copy check/pytest output into <git-dir>/numbers_evidence/
    python commit_msg_numbers.py MSGFILE [--evidence PATH ...] [--tests-json PATH ...] [--min-digits 2] [--dates]
    python commit_msg_numbers.py --selftest

As a hook git calls it with the message file: exit 0 = every number with >= 2 digits is found as a whole token in the
evidence; exit 2 = some number is not (each printed), or the message has numbers and no evidence was saved.
Evidence = every file in <git-dir>/numbers_evidence/ plus --evidence paths; --tests-json adds its entry count.
Not checked: comment lines (#), trailers (Co-Authored-By:, Signed-off-by:), ids (E36, D62, #41), shas, dates (unless
--dates), and numbers marked as estimates: "~30", "about 30", "30 (estimate)".

Hook (NOT installed by this tool - activation is Max's call):
    .git/hooks/commit-msg:   python "<path>/commit_msg_numbers.py" "$1"
"""
from __future__ import annotations

import json
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

NUMBER = re.compile(r"(?<![\w.#~])[-+]?\d[\d,]*(?:\.\d+)?(?:[%x])?(?![\w])")
DATE = re.compile(r"\b\d{4}-\d\d-\d\d(?:[T ]\d\d:\d\d(?::\d\d)?Z?)?\b")
TRAILER = re.compile(r"^\s*(Co-Authored-By|Signed-off-by|Reviewed-by|Change-Id)\s*:", re.I)
HEXISH = re.compile(r"\b[0-9a-f]{7,40}\b")
ESTIMATE_BEFORE = re.compile(r"(?:~|\babout |\baround |\broughly |\bapprox\.? |\bestimated? )$", re.I)
ESTIMATE_AFTER = re.compile(r"^\S*\s*\((?:est|estimate|approx|from memory)", re.I)


def norm(tok: str) -> str:
    t = tok.replace(",", "").rstrip("%x").lstrip("+")
    return t[:-2] if t.endswith(".0") else t


def claimed(msg: str, min_digits: int = 2, dates: bool = False) -> list[tuple[int, str]]:
    out = []
    for n, line in enumerate(msg.splitlines(), 1):
        if line.lstrip().startswith("#") or TRAILER.match(line):
            continue
        if dates:
            out += [(n, d) for d in DATE.findall(line)]
        body = HEXISH.sub(" ", DATE.sub(" ", line))
        for m in NUMBER.finditer(body):
            tok = m.group(0)
            if sum(c.isdigit() for c in tok) < min_digits:
                continue
            if ESTIMATE_BEFORE.search(body[:m.start()]) or ESTIMATE_AFTER.match(body[m.start():]):
                continue
            out.append((n, tok))
    return out


def evidence_tokens(texts: list[str]) -> set[str]:
    have: set[str] = set()
    for t in texts:
        have |= set(DATE.findall(t))
        for m in NUMBER.finditer(DATE.sub(" ", t)):
            have.add(norm(m.group(0)))
    return have


def tests_json_count(path: Path) -> list[str]:
    data = json.loads(path.read_text(encoding="utf-8"))
    if isinstance(data, dict):
        data = data.get("tests", data)
    return [str(len(data))]


def git_dir(repo: Path) -> Path | None:
    p = subprocess.run(["git", "-C", str(repo), "rev-parse", "--git-dir"], capture_output=True, text=True)
    if p.returncode != 0:
        return None
    d = Path(p.stdout.strip())
    return d if d.is_absolute() else repo / d


def judge(msg: str, evidence: list[str], min_digits: int = 2, dates: bool = False) -> tuple[int, list[str]]:
    nums = claimed(msg, min_digits, dates)
    if not nums:
        return 0, []
    if not any(e.strip() for e in evidence):
        return 2, [f"line {n}: {tok}" for n, tok in nums] + ["no evidence saved: run `commit_msg_numbers.py save "
                                                              "<check output>` first, or mark the number as an estimate"]
    have = evidence_tokens(evidence)
    bad = [(n, tok) for n, tok in nums if norm(tok) not in have]
    return (2 if bad else 0), [f"line {n}: '{tok}' is not in the evidence" for n, tok in bad]


def run_hook(msgfile: Path, extra: list[Path], tests_json: list[Path], min_digits: int, dates: bool,
             repo: Path) -> tuple[int, list[str]]:
    texts = []
    gd = git_dir(repo)
    if gd is not None and (gd / "numbers_evidence").is_dir():
        texts += [f.read_text(encoding="utf-8", errors="replace") for f in sorted((gd / "numbers_evidence").iterdir())
                  if f.is_file()]
    texts += [p.read_text(encoding="utf-8", errors="replace") for p in extra if p.is_file()]
    texts += [" ".join(tests_json_count(p)) for p in tests_json if p.is_file()]
    return judge(msgfile.read_text(encoding="utf-8", errors="replace"), texts, min_digits, dates)


# ----------------------------------------------------------------------------------------------------- selftest
def _selftest() -> bool:
    ok = True

    def check(name: str, cond: bool) -> None:
        nonlocal ok
        ok &= bool(cond)
        print(("PASS " if cond else "FAIL ") + name)

    ev = "===== 19 passed, 2 skipped in 41.27s =====\nCHECK_ALL PASSED"
    check("the real 2026-10-12 case: '26 tests' when pytest collected 19 is refused",
          judge("Add the replay suite (26 tests)", [ev])[0] == 2)
    check("'19 tests' passes", judge("Add the replay suite (19 tests)", [ev]) == (0, []))
    check("trailer 'Opus 5.5', ids E36/D62/#41, a sha and a date are not claims",
          judge("Fix E36 per D62 (#41), after a5d00c5 on 2026-10-13\n\nCo-Authored-By: Claude Opus 5.5 <x>", [ev])
          == (0, []))
    check("estimates are skipped: '~30', 'about 30', '30 (estimate)'",
          judge("~30 files, about 30 rows, 30 (estimate) min", []) == (0, []))
    check("numbers with no evidence saved: refused", judge("112 registered", [])[0] == 2)
    check("comment lines (#) are ignored", judge("ok\n# 99 lines below are git's", [ev]) == (0, []))
    with tempfile.TemporaryDirectory() as td:
        r = Path(td) / "repo"
        r.mkdir()
        g = lambda *a: subprocess.run(["git", "-C", str(r), *a], capture_output=True, text=True)  # noqa: E731
        g("init", "-q")
        g("config", "user.email", "selftest@example.invalid")
        g("config", "user.name", "selftest")
        tj = r / "tests.json"
        tj.write_text(json.dumps([{"id": f"t{i}"} for i in range(104)]), encoding="utf-8")
        out = Path(td) / "pytest.txt"
        out.write_text(ev, encoding="utf-8")
        check("save copies the evidence into <git-dir>/numbers_evidence",
              main(["save", str(out), "--repo", str(r)]) == 0 and (r / ".git" / "numbers_evidence" / "pytest.txt").exists())
        msg = Path(td) / "msg.txt"
        msg.write_text("tests.json: 104 registered; 19 passed\n", encoding="utf-8")
        check("tests.json entry count is evidence (104 registered: tv-blend E1's truth)",
              run_hook(msg, [], [tj], 2, False, r)[0] == 0)
        msg.write_text("tests.json: 112 registered\n", encoding="utf-8")
        check("'112 registered' against a 104-entry tests.json is refused", run_hook(msg, [], [tj], 2, False, r)[0] == 2)
        hook = r / ".git" / "hooks" / "commit-msg"
        hook.write_text(f'#!/bin/sh\n"{Path(sys.executable).as_posix()}" "{Path(__file__).resolve().as_posix()}" '
                        f'"$1"\n', encoding="utf-8", newline="\n")
        hook.chmod(0o755)
        (r / "a.txt").write_text("a\n", encoding="utf-8")
        g("add", "a.txt")
        p = g("commit", "-q", "-m", "Add a (26 tests)")
        check("hook: a commit message claiming 26 tests is refused", p.returncode != 0 and "26" in p.stdout + p.stderr)
        p = g("commit", "-q", "-m", "Add a (19 tests)")
        check("hook: the true count commits", p.returncode == 0)
    print("SELFTEST", "PASS" if ok else "FAIL")
    return ok


def main(argv: list[str]) -> int:
    if not argv or argv[0] in ("-h", "--help"):
        print(__doc__)
        return 2
    if argv[0] == "--selftest":
        return 0 if _selftest() else 1

    def opt_list(flag: str) -> list[Path]:
        return [Path(argv[i + 1]) for i, a in enumerate(argv) if a == flag and i + 1 < len(argv)]
    flagged = {i + 1 for i, a in enumerate(argv) if a in ("--evidence", "--tests-json", "--repo", "--min-digits")}
    repo = opt_list("--repo")[0] if opt_list("--repo") else Path.cwd()
    if argv[0] == "save":
        gd = git_dir(repo)
        if gd is None:
            print("not a git repo")
            return 2
        dest = gd / "numbers_evidence"
        dest.mkdir(exist_ok=True)
        files = [Path(a) for i, a in enumerate(argv[1:], 1) if not a.startswith("--") and i not in flagged]
        for f in files:
            shutil.copy(f, dest / f.name)
        print(f"saved {len(files)} evidence file(s) in {dest}")
        return 0
    md = int(argv[argv.index("--min-digits") + 1]) if "--min-digits" in argv else 2
    code, lines = run_hook(Path(argv[0]), opt_list("--evidence"), opt_list("--tests-json"), md, "--dates" in argv, repo)
    for ln in lines:
        print("numbers-pass: " + ln)
    if code:
        print("numbers-pass: commit REFUSED - correct the number from its source, or mark it '(estimate)'")
    return code


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
