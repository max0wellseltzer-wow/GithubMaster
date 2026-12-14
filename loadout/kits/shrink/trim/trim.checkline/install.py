"""A check line for compressed notes: code takes four facts from a note and a later reader can take them again.

    python <GithubMaster>/loadout/kits/shrink/trim/trim.checkline/install.py <repo>
    python install.py --selftest

Copies check_line.py to .claude/hooks/ (its docstring gives the two commands, the line and what it cannot catch)
and names it in that folder's README where there is one.
Why: compressing a note removes the repetition that lets a reader notice a misreading; the owner's write-up
reports a decision that was read back flipped. The line is made by code, so it costs no model
output, and a note that lost a "not", changed a digit or had a decision flipped fails verify with the field named.
The line carries the decision words themselves, in order: a count of decisions does not change when one is flipped
(2026-11-24, haiku readers, a count-only line: 0 of 5 flips caught, 5 of 5 changed digits). With the words
(2026-11-27, haiku readers, 10 notes): 10 of 10 flips caught, 10 of 10 untouched notes passed; by code 10 of 10.
A flip that keeps every word and the sum (two numbers swapped) still passes; check_line.py lists what is not caught.
Cost every session: nothing. No hook, nothing read at start; each checked note is one line (about 50 to 90 bytes) longer.
Quality floor: on the selftest's notes, verify never passes a note with a changed digit, a removed negation word
or a flipped decision, never fails an untouched one, and never calls a note without a check line valid. Not measured on the bench.
Refuses a folder that does not exist. Stacks on anything. Safe to run again.
"""

import argparse
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(next(p for p in HERE.parents if p.name == "loadout")), str(HERE)]
import settings_merge  # noqa: E402
import check_line  # noqa: E402

TOOL = ".claude/hooks/check_line.py"


def install(repo: Path) -> None:
    repo = Path(repo).resolve()
    if not repo.is_dir():
        raise SystemExit(f"trim.checkline: {repo} is not a folder; nothing installed")
    (repo / TOOL).parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(HERE / "check_line.py", repo / TOOL)
    settings_merge.name_in_readme(repo, TOOL, "kits/shrink/trim/trim.checkline")


def selftest() -> int:
    import os
    import tempfile
    bad, repo = [], Path(tempfile.mkdtemp())
    (repo / ".claude" / "hooks").mkdir(parents=True)
    (repo / ".claude" / "hooks" / "README.md").write_text("# hooks\n", encoding="utf-8")
    install(repo)
    install(repo)
    listed = (repo / ".claude" / "hooks" / "README.md").read_text(encoding="utf-8")
    bad += ["the hooks README does not name the tool once"] * (listed.count("check_line.py") != 1)
    note = repo / "note.md"
    text = ("cache: keep 5 min\nttl is not 60, not 90\nuse rtk\nnever raw logs\ndrop the old map\npick jq\n"
            "no retries without a log; none left\nit cannot wait, don't guess, won\u2019t retry\nbudget 12.5k\n")
    counted = ("6", "335/2", "cannot:1,n't:2,never:1,no:1,none:1,not:2,without:1", "keep,not,not,use,never,drop,pick")
    line = "check: decisions=%s sum=%s neg=%s words=%s\n" % counted

    def run(command, body=None, path=note, isolated=("-I",), **env):
        name = str(path)
        try:
            name.encode(sys.getfilesystemencoding())
        except UnicodeEncodeError:                          # an ASCII-only machine (LC_ALL=C): hand the name over as bytes (2026-12-04)
            name = name.encode("utf-8")
        if body is not None:
            with open(name, "wb") as handle:
                handle.write(body.encode("utf-8"))          # bytes: the line ends are the test's, not the platform's
        done = subprocess.run([sys.executable, "-S", "-B", *isolated, str(repo / TOOL), command, name],
                              capture_output=True, text=True, encoding="utf-8", env=dict(os.environ, **env))
        return done.returncode, done.stdout

    def held(path=note):
        return path.read_bytes().decode("utf-8")

    code, out = run("verify", text)
    bad += ["a note with no check line was not reported as unchecked"] * (code != 2 or "UNCHECKED" not in out)
    run("add")
    run("add")
    bad += ["the check line was written twice or the note changed"] * (held() != text + line)
    bad += ["an untouched note did not verify"] * (run("verify")[0] != 0)
    code, out = run("verify", (text + line).replace("60", "61", 1))
    bad += ["a changed digit was not caught"] * (code != 1 or "sum was 335/2" not in out)
    code, out = run("verify", (text + line).replace(", not 90", ", 90", 1))
    bad += ["a removed not was not caught while another not remains"] * (
        code != 1 or "not:2,without:1, is now" not in out or "decisions" in out)
    bad += ["the four fields were taken wrong"] * (check_line.fields(text) != counted)
    code, out = run("verify", (text + line).replace("keep 5 min", "drop 5 min", 1))
    bad += ["a flipped decision was not caught (the count stays, the words must not)"] * (
        code != 1 or "words was keep,not,not" not in out or "decisions was" in out)
    code, out = run("verify", text + "check: decisions=6 sum=335/2 neg=%s\n" % counted[2])
    bad += ["an older check line, with no words, passed as if it vouched for the decisions"] * (
        code != 1 or "not recorded (an older check line)" not in out)
    run("add", text.replace("\n", "\r\n"))
    bad += ["a CRLF note did not keep its line ends or did not verify"] * (
        held() != (text + line).replace("\n", "\r\n") or run("verify")[0] != 0)
    for body, want in (("keep 5\n\n\n", "keep 5\n\n\n"), ("", ""), ("keep 5", "keep 5\n")):
        run("add", body)
        bad += [f"add changed the note {body!r} beyond its check line"] * (
            held() != want + "check: decisions=%d sum=%d neg=- words=%s\n" % (bool(body), 5 * bool(body), "keep" if body else "-")
            or run("verify")[0] != 0)
    code, out = run("verify", text + line + "drop 9\n")
    bad += ["text added after the check line was not reported as a change"] * (
        code != 1 or "decisions was 6, is now 7" not in out)
    run("add")
    bad += ["add after appended text left the old check line in the note"] * (
        held() != text + "drop 9\n" + line.replace("=6 ", "=7 ").replace("335/2", "353/2").replace("pick\n", "pick,drop\n"))
    run("add", line + text + line)
    bad += ["of two check lines the first was renewed, not the last"] * (not held().startswith(line + text + "check"))
    long_run ="id " + "7" * 5000 + "\n"
    bad += ["a long digit run was not counted"] * (run("add", long_run)[0] != 0 or run("verify")[0] != 0)
    odd = repo / "n\u00f6t\u00e9.md"
    run("add", text, odd)
    code, out = run("verify", None, odd, (), PYTHONIOENCODING="ascii")
    bad += ["a path the output cannot print made an untouched note fail"] * (code != 0 or "OK" not in out)
    (repo / "note.md.tmp").mkdir()
    code, out = run("add", text)
    bad += ["a failed write did not exit 2 or did not leave the note whole"] * (
        code != 2 or "failed" not in out or held() != text)
    code, out = run("verify", None, repo / "nofile.md")
    bad += ["a note that cannot be read did not exit 2 saying so"] * (code != 2 or "cannot read" not in out)
    code, out = run("add", None, repo / "nofile.md")
    bad += ["add on a note that cannot be read did not exit 2"] * (code != 2 or (repo / "nofile.md").exists())
    if os.name != "nt":
        moded = repo / "moded.md"
        run("add", text, moded)
        moded.chmod(0o640)
        run("add", None, moded)
        bad += [f"add changed the note's mode to {oct(moded.stat().st_mode & 0o777)}"] * ((moded.stat().st_mode & 0o777) != 0o640)
    try:
        install(repo / "absent")
        bad.append("a missing folder was not refused")
    except SystemExit:
        bad += ["a refused install wrote something"] * (repo / "absent").exists()
    shutil.rmtree(repo, ignore_errors=True)
    for item in bad:
        print("  " + item)
    print("TRIM CHECKLINE FAILED" if bad else "TRIM CHECKLINE OK (18 cases)")
    return 1 if bad else 0


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("repo", nargs="?", type=Path)
    parser.add_argument("--selftest", action="store_true")
    args = parser.parse_args()
    if args.selftest:
        sys.exit(selftest())
    if args.repo is None:
        parser.error("give the workspace folder, or --selftest")
    install(args.repo)
    print("trim.checkline installed")
