"""claims.receipt: "tests pass" written in a note carries a line that a later session checks without the transcript.

    python claims_receipt.py run [--note HANDOFF.md] -- python -m pytest -q     runs it, prints one proof line
    python claims_receipt.py check HANDOFF.md [MORE.md ...]                     judges every proof line in the files
    python claims_receipt.py --selftest

claims.tests reads the session's transcript, so a handoff or a commit note is beyond it: the run is not there. `run`
runs the command, judges its output with claims.tests' own words, and prints

    proof rcpt-<16 hex> | pass | tree <40 hex> | note HANDOFF.md | python -m pytest -q

The tree is git's hash of the working files as they were (untracked in, ignored and caches out, the note left out, through
a copy of the index: the real one is not touched). The id is the hash of the other four fields. `check` says of each
line: holds; altered (the id is not the hash of the fields); failed, found no tests, or changed files while it ran; not
a test command; or stale, with the files that differ. A file that says tests pass and holds no line is said too.
Exit 0 all hold, 1 something does not, 2 nothing to judge. Nothing read from a file is ever run.

Not a signature: someone who computes the hash by hand can write a line that holds. It catches a line typed from
memory, an edited one, and a true one that the code has since left behind. Not seen: changes to ignored files, to the
note itself (only .md and .txt can be the note), and to anything outside the checkout.
Content-addressed evidence ids follow REA's (MIT), no code of it is here; the tree hash as proof follows claims.tree.
Cost: nothing until run. `run` and `check` each hash the tree once or twice.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import shlex
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)]
if not (HERE / "claims_tests.py").is_file() and HERE.parent.name != ".claude":   # installed, both lie beside this file
    sys.path += [str(HERE.parent / "claims.tests")]
    sys.path += [str(p / "kits") for p in HERE.parents if p.name == "loadout"][:1]
import claims_tests as claims  # noqa: E402
import hookkit as kit  # noqa: E402

PROOF = re.compile(r"\bproof (rcpt-[0-9a-f]{16}) \| (pass|fail|none|moved) \| tree ([0-9a-f]{40}) \| note ([^|\n]+?) \| ([^\n`]+)")
CACHES = ("__pycache__", ".pytest_cache", ".mypy_cache", ".ruff_cache", "node_modules", ".claude")
WHY = {"fail": "that run failed", "none": "that run found no tests", "moved": "files changed while that run went"}
READ = 2_000_000          # bytes from the end of a run's output that are judged


def ident(result: str, tree: str, note: str, command: str) -> str:
    return "rcpt-" + hashlib.sha256(json.dumps([result, tree, note, command]).encode()).hexdigest()[:16]


def checkout_tree(top: Path, note: str) -> str:
    """The working files as one git tree hash, "" where git cannot say."""
    index = top / kit.git(top, "rev-parse", "--git-path", "index").strip()
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        env = {**os.environ, "GIT_INDEX_FILE": str(Path(tmp) / "index")}
        if index.is_file():
            shutil.copy2(index, env["GIT_INDEX_FILE"])
        left_out = [f":(glob)**/{name}/**" for name in CACHES] + ([f":(literal){note}"] if note != "-" else [])
        for args in (["add", "-A"], ["rm", "--cached", "-r", "-q", "--ignore-unmatch", "--", *left_out], ["write-tree"]):
            done = subprocess.run(["git", "-c", "core.safecrlf=false", *args], cwd=top, env=env, capture_output=True, text=True, encoding="utf-8",
                                  errors="replace")
            if done.returncode:
                return ""
    return done.stdout.strip()


def run(top: Path, argv: list, note: str = "-") -> tuple[str, int]:
    """Run the command, show its output, and return (proof line, the command's exit code)."""
    before = checkout_tree(top, note)
    if not before:
        raise SystemExit("REFUSED: not a git checkout, so there is no tree to prove anything about")
    with tempfile.TemporaryFile() as out:
        try:
            code = subprocess.run(argv, cwd=top, stdin=subprocess.DEVNULL, stdout=out, stderr=subprocess.STDOUT).returncode
        except OSError as err:
            raise SystemExit(f"REFUSED: cannot run {argv[0]}: {err}") from None
        size = out.seek(0, 2)
        out.seek(max(0, size - READ))
        text = out.read().decode("utf-8", "replace")
        out.seek(0)
        sys.stdout.flush()
        shutil.copyfileobj(out, getattr(sys.stdout, "buffer", None) or open(os.devnull, "wb"))
        sys.stdout.flush()
    after = checkout_tree(top, note)
    seen = claims.outcome({"content": text})
    result = "fail" if code or seen == "red" else "moved" if after != before else "none" if seen == "none" else "pass"
    command = " ".join(shlex.join(argv).replace("`", "'").split())
    return f"proof {ident(result, after, note, command)} | {result} | tree {after} | note {note} | {command}", code


def judge(top: Path, found: re.Match) -> str:
    """"" when the proof line holds, else why it does not."""
    given, result, tree, note, command = (part.strip() for part in found.groups())
    if given != ident(result, tree, note, command):
        return "altered: the id is not the hash of the line"
    if result != "pass":
        return WHY[result]
    if not claims.RAN.search(command):
        return f"not a test command: {command}"
    if note != "-" and not note.lower().endswith((".md", ".txt")):
        return f"leaves a file out that is no note: {note}"
    now = checkout_tree(top, note)
    if now == tree:
        return ""
    changed = kit.git(top, "diff", "--name-only", tree, now).split("\n") if now else []
    return "stale: " + (", ".join(name for name in changed if name)[:300] or "the files are not the ones that run saw")


def check(top: Path, paths: list) -> int:
    bad = judged = 0
    for path in paths:
        try:
            text = Path(path).read_text(encoding="utf-8", errors="replace")
        except OSError as err:
            print(f"{path}: cannot read ({err})")
            bad += 1
            continue
        found = list(PROOF.finditer(text))
        for proof in found:
            why = judge(top, proof)
            print(f"{path}: {proof[1]} {why or 'holds'}")
            bad += bool(why)
        says = claims.CLAIM.search(text) and not claims.NEGATED.search(text)
        if says and not found:
            print(f"{path}: says tests pass and holds no proof line")
            bad += 1
        judged += len(found)
    return 1 if bad else 0 if judged else 2


def selftest() -> int:
    bad: list = []
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        top = Path(tmp).resolve() / "repo"
        top.mkdir()

        def git(*args: str) -> None:
            subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", *args], cwd=top, check=True, capture_output=True)

        def put(name: str, text: str) -> None:
            (top / name).write_text(text, encoding="utf-8", newline="\n")

        def expect(case: str, line: str, want: str) -> None:
            why = judge(top, PROOF.search(line))
            if not (why.startswith(want) if want else not why):
                bad.append(f"{case}: wanted {want or 'holds'!r}, got {why!r}")

        git("init", "-q")
        for key, value in (("core.autocrlf", "false"), ("core.safecrlf", "false"), ("commit.gpgsign", "false"), ("core.hooksPath", os.devnull)):
            git("config", key, value)                   # nothing from the machine's git config
        put(".gitignore", "build/\n")
        put("a.py", "X = 1\n")
        put("test_a.py", "import unittest, a\nclass T(unittest.TestCase):\n    def test_x(self):\n        self.assertTrue(a.X)\n")
        put("HANDOFF.md", "# notes\n")
        git("add", "-A")
        git("commit", "-qm", "one")
        tests = [sys.executable, "-m", "unittest", "-q", "test_a"]
        line, code = run(top, tests, "HANDOFF.md")
        expect("a fresh green run", line, "")
        put("HANDOFF.md", f"# notes\nTests pass.\n{line}\n")
        expect("the line pasted into its note", line, "")
        git("commit", "-qam", "two")
        expect("after a commit of the same files", line, "")
        if code or check(top, [top / "HANDOFF.md"]):
            bad.append("check of the true note did not exit 0")
        expect("an edited line", line.replace("test_a", "test_b"), "altered")
        expect("a made-up id", f"proof rcpt-{'0' * 16} | pass | tree {'1' * 40} | note - | pytest -q", "altered")
        put("a.py", "X = 2\n")
        expect("an edit after the run", line, "stale: a.py")
        put("a.py", "X = 1\n")
        put("extra.py", "")
        expect("a new untracked file", line, "stale: extra.py")
        (top / "extra.py").unlink()
        expect("the edit taken back", line, "")
        shutil.rmtree(top / "__pycache__", ignore_errors=True)   # same size, same second: a cached X = 1 would pass
        put("a.py", "X = 0\n")
        red, _ = run(top, tests)
        expect("a red run", red, "that run failed")
        expect("a red run relabelled pass", red.replace("| fail |", "| pass |"), "altered")
        expect("a command that tests nothing", run(top, [sys.executable, "-c", "print('ok')"])[0], "not a test command")
        expect("a run that finds no tests", run(top, [sys.executable, "-m", "unittest", "discover", "-s", ".", "-p", "none*.py"])[0],
               "that run")
        put("test_w.py", "open('made.py', 'a').write('#')\nimport unittest\nclass T(unittest.TestCase):\n    def test_x(self):\n        pass\n")
        expect("a run that writes files", run(top, [sys.executable, "-m", "unittest", "-q", "test_w"])[0], "files changed")
        try:
            run(top.parent, tests)
            bad.append("a run outside a checkout was not refused")
        except SystemExit:
            pass
        put("claim.md", "All tests pass.\n")
        put("quiet.md", "Nothing was run.\n")
        if check(top, [top / "claim.md"]) != 1 or check(top, [top / "quiet.md"]) != 2:
            bad.append("a claim without a proof line must be 1, a note with neither 2")
    return kit.report("claims.receipt", bad)


def main(args: list) -> int:
    if args == ["--selftest"]:
        return selftest()
    top = Path(kit.git(Path.cwd(), "rev-parse", "--show-toplevel").strip() or Path.cwd()).resolve()
    if args[:1] == ["check"] and args[1:]:
        return check(top, args[1:])
    if args[:1] == ["run"] and "--" in args and args[args.index("--") + 1:]:
        head, argv = args[1:args.index("--")], args[args.index("--") + 1:]
        note = Path(head[1]).resolve() if head[:1] == ["--note"] and len(head) == 2 else None
        if head and (not note or not note.is_relative_to(top) or note.suffix.lower() not in (".md", ".txt")):
            print("REFUSED: before -- comes only --note FILE, a .md or .txt file in this checkout")
            return 2
        line, code = run(top, argv, note.relative_to(top).as_posix() if note else "-")
        print(line)
        if note:
            with open(note, "a", encoding="utf-8", newline="\n") as out:
                out.write(f"\n{line}\n")
        return 1 if code else 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
