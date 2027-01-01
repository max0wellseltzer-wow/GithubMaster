"""The lab's own tests: every scenario a trial line can meet, each subject, probe and judge both ways. No network,
no tokens. Every probe runs Python itself, so the tests pass the same on Windows, macOS and Linux.

Scenarios, by part (each named in a test below):
  file      blank and # lines skipped; a short line, an empty want, `times` alone: open lines, the rest still run;
            `\\|` and `\\;` escapes; a missing note; a missing trial file (exit 2); exit 0 / 1; --print; --list
  subject   repo: `.`, a local git repo, a plain folder, a file:// URL, @tag, @branch, @commit, a bad rev, a path that
            is not there (made once, every line of it fails fast); the original never touched; lines share a copy,
            subjects do not. stack: on a repo, on nothing, no name, a stack that does not exist. claude: project.
            An unknown kind, and a kind name that tries to leave the plug-in folder.
  probe     run: exit, out, ms, bytes, changed (made, edited, deleted), a command that does not exist, a timeout,
            output that is not UTF-8. claude: through benchGHM.replay (a stand-in bench here). Unknown kind.
            failing: the named call fails and is counted, every other call reaches the real program, =0 answers
            success, HOME is thrown away, a line never reached says so, a bad plan is an open line, Windows: not run.
  judge     exit N / not N / default; has; lacks; under (a number, a key not seen, a limit that is not a number);
            changed none / glob / glob with nothing changed; is; a bad regex; an unknown judge; times N (held k of N,
            a flaky line, a bad count)
  report    held count, ✓ and ✗ marks, errors shown, `|` and newlines inside a cell
"""
import os
import subprocess
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import labGHM  # noqa: E402

PY = f'"{sys.executable}"'


def py(code: str) -> str:
    """A probe that runs one line of Python; `code` uses single quotes only."""
    return f'run: {PY} -c "{code}"'


def git(*args, cwd):
    # 2026-12-04: shut out the machine's signer and line-ending choices; hooks by --no-verify, templates by --template=
    extra = ["--template="] if args[0] == "init" else ["--no-verify"] if args[0] == "commit" else []
    subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", "-c", "commit.gpgsign=false",
                    "-c", "tag.gpgsign=false", "-c", "core.autocrlf=false", "-c", "core.safecrlf=false",
                    args[0], *extra, *args[1:]], cwd=cwd, check=True,
                   capture_output=True)


def tiny_repo(tmp_path: Path) -> Path:
    repo = tmp_path / "tiny"
    repo.mkdir()
    (repo / "hello.py").write_text("print('hello lab')\n")
    (repo / "old.txt").write_text("old\n")
    git("init", "-q", cwd=repo)
    git("add", "-A", cwd=repo)
    git("commit", "-qm", "one", cwd=repo)
    git("tag", "v1", cwd=repo)
    (repo / "hello.py").write_text("print('hello two')\n")
    git("commit", "-qam", "two", cwd=repo)
    git("branch", "side", cwd=repo)
    return repo


def run_lines(tmp_path: Path, *lines: str) -> tuple[list[dict], str]:
    trials = tmp_path / "t.txt"
    trials.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return labGHM.trial(trials)


def oks(rows):
    return [r["ok"] for r in rows]


# ------------------------------------------------------------------ file


def test_file_shapes(tmp_path):
    repo = tiny_repo(tmp_path)
    rows, page = run_lines(
        tmp_path, "# a comment", "", "   ",
        "just | two",                                                    # too short
        f"repo:{repo} | {py('pass')} |  | no want",                      # empty want
        f"repo:{repo} | {py('pass')} | times 3 | times alone",           # times with nothing to judge
        f"repo:{repo} | {py('print(' + repr('a|b').replace('|', chr(92) + '|') + ')')} | has a\\|b",   # no note
        f"repo:{repo} | {py('print(' + repr('x;y') + ')')} | has x\\;y; exit 0 | escaped semicolon")
    assert oks(rows) == [False, False, False, True, True]
    assert [r["line"] for r in rows] == [4, 5, 6, 7, 8]                  # numbered as in the file
    assert "not a trial line" in rows[0]["error"]
    assert "no want" in rows[1]["error"]
    assert "`times` alone" in rows[2]["error"]
    assert rows[3]["note"] == ""
    assert rows[4]["wants"] == ["has x;y", "exit 0"]
    assert "**2 of 5 held.**" in page


def test_main_exit_codes_print_list_and_missing_file(tmp_path, capsys):
    repo = tiny_repo(tmp_path)
    good, bad = tmp_path / "good.txt", tmp_path / "bad.txt"
    good.write_text(f"repo:{repo} | {py('pass')} | exit 0\n")
    bad.write_text(f"repo:{repo} | {py('raise SystemExit(1)')} | exit 0\n")
    assert labGHM.main([str(good)]) == 0
    assert "✓ held" in (tmp_path / "good.md").read_text(encoding="utf-8")
    assert labGHM.main([str(good), str(bad)]) == 1
    assert "✗ **open**" in (tmp_path / "bad.md").read_text(encoding="utf-8")
    assert "open, line 1" in capsys.readouterr().out
    (tmp_path / "good.md").unlink()
    assert labGHM.main(["--print", str(good)]) == 0
    assert not (tmp_path / "good.md").exists() and "# Lab: good" in capsys.readouterr().out
    assert labGHM.main([str(tmp_path / "nope.txt")]) == 2
    assert "no such trial file" in capsys.readouterr().err
    assert labGHM.main([]) == 0 and "subject" in capsys.readouterr().out


def test_listing_names_every_plugin():
    text = labGHM.listing()
    for name in ("repo", "stack", "claude", "run", "failing", "exit", "has", "lacks", "under", "changed", "is"):
        assert f" {name} " in text


# ------------------------------------------------------------------ subjects


def test_repo_subject_every_source_and_rev(tmp_path):
    repo = tiny_repo(tmp_path)
    head = subprocess.run(["git", "rev-parse", "HEAD~1"], cwd=repo, capture_output=True, text=True).stdout.strip()
    plain = tmp_path / "plain"
    plain.mkdir()
    (plain / "a.txt").write_text("a")
    read = py("print(open(" + repr("hello.py") + ").read())")
    rows, _ = run_lines(
        tmp_path,
        f"repo:{repo} | {read} | has hello two | local repo, its HEAD",
        f"repo:{repo}@v1 | {read} | has hello lab | a tag",
        f"repo:{repo}@side | {read} | has hello two | a branch",
        f"repo:{repo}@{head} | {read} | has hello lab | a commit",
        f"repo:{repo.as_uri()} | {read} | has hello two | a file:// URL, as a remote URL is cloned",
        f"repo:{plain} | {py('print(open(' + repr('a.txt') + ').read())')} | has ^a$; changed none | not git",
        f"repo:{repo}@nosuchrev | {read} | exit 0 | a rev that is not there",
        f"repo:{tmp_path / 'gone'} | {read} | exit 0 | a path that is not there",
        f"repo:{tmp_path / 'gone'} | {read} | exit 0 | the same subject again: fails fast, same reason",
        "repo:. | run: git rev-parse --is-inside-work-tree | has true | GithubMaster itself")
    assert oks(rows) == [True] * 6 + [False] * 3 + [True], [(r["line"], r["error"], r["results"]) for r in rows]
    assert "subject not made" in rows[7]["error"] and rows[8]["error"] == rows[7]["error"]


def test_repo_copy_shared_by_lines_never_the_original(tmp_path):
    repo = tiny_repo(tmp_path)
    exists = py("import os, sys; sys.exit(not os.path.isfile(" + repr("made.txt") + "))")
    rows, _ = run_lines(
        tmp_path,
        f"repo:{repo} | {py('open(' + repr('made.txt') + ', ' + repr('w') + ').write(' + repr('x') + ')')} | exit 0",
        f"repo:{repo} | {exists} | exit 0 | the line before left its file in the shared copy",
        f"repo:{repo}@side | {exists} | exit 1 | another subject: another copy")
    assert oks(rows) == [True, True, True]
    assert not (repo / "made.txt").exists()
    assert subprocess.run(["git", "remote"], cwd=repo, capture_output=True, text=True).stdout == ""


def test_stack_and_claude_subjects(tmp_path):
    repo = tiny_repo(tmp_path)
    recorded = py("print(open(" + repr("config/stack.txt") + ").read())")
    rows, _ = run_lines(
        tmp_path,
        f"stack:lean on {repo} | {recorded} | has lean | a stack on any repo: applyGHM recorded it",
        f"stack:lean on {repo} | {py('print(open(' + repr('hello.py') + ').read())')} | has hello two | repo kept",
        f"stack:lean | {recorded} | has lean | a stack on a fresh project",
        f"stack: on {repo} | {py('pass')} | exit 0 | no stack name",
        f"stack:nosuchstack on {repo} | {py('pass')} | exit 0 | a stack that does not exist",
        f"claude:project | {py('import os; print(sorted(os.listdir()))')} | has .git | a bare project")
    assert oks(rows) == [True, True, True, False, False, True], [(r["line"], r["error"]) for r in rows]
    assert "needs a stack name" in rows[3]["error"] and "applyGHM nosuchstack" in rows[4]["error"]


def test_unknown_and_escaping_plugin_names(tmp_path):
    repo = tiny_repo(tmp_path)
    rows, _ = run_lines(
        tmp_path,
        f"nosuch:{repo} | {py('pass')} | exit 0",
        f"../subjects/repo:{repo} | {py('pass')} | exit 0",
        f"repo:{repo} | nosuch: x | exit 0",
        f"repo:{repo} | {py('pass')} | ../judges/exit 0")
    assert oks(rows) == [False] * 4
    assert "no subject called 'nosuch'" in rows[0]["error"] and "no subject called '../subjects/repo'" in rows[1]["error"]
    assert "no probe called 'nosuch'" in rows[2]["error"] and "no judge called '../judges/exit'" in rows[3]["error"]


# ------------------------------------------------------------------ probes


def test_run_probe_sees_everything(tmp_path, monkeypatch):
    repo = tiny_repo(tmp_path)
    edit = py("open(" + repr("hello.py") + ", " + repr("a") + ").write(" + repr("#") + ")")
    delete = py("import os; os.remove(" + repr("old.txt") + ")")
    noise = py("import sys; sys.stdout.buffer.write(bytes([255, 254]) + b" + repr("ok") + ")")
    rows, _ = run_lines(
        tmp_path,
        f"repo:{repo} | {py('print(' + repr('x' * 50) + ')')} | under bytes 100; lacks Traceback; under ms 60000",
        f"repo:{repo} | {edit} | changed hello.py | an edited file",
        f"repo:{repo} | {delete} | changed old.txt | a deleted file",
        f"repo:{repo} | run: no-such-command-anywhere | exit not 0 | a command that does not exist",
        f"repo:{repo} | {noise} | has ok; exit 0 | output that is not UTF-8")
    assert oks(rows) == [True] * 5, [(r["line"], r["error"], r["results"]) for r in rows]
    monkeypatch.setenv("LAB_TIMEOUT", "1")
    rows, _ = run_lines(tmp_path, f"repo:{repo} | {py('import time; time.sleep(5)')} | exit 0 | hangs")
    assert not rows[0]["ok"] and "exit timeout" in rows[0]["results"][0][2]


def test_claude_probe_goes_through_bench_replay(tmp_path):
    fake = tmp_path / "fakebench.py"
    fake.write_text("def replay(repo, tool, typed):\n"
                    "    return 'refused' if 'reset' in typed else 'asked' if tool == 'Bash' else 'allowed'\n")
    probe = labGHM.plugin("probes", "claude")
    real, probe.BENCH = probe.BENCH, fake
    try:
        rows, _ = run_lines(
            tmp_path,
            "claude:project | claude: Bash git reset --hard | is refused",
            "claude:project | claude: Bash git push | is asked",
            "claude:project | claude: Write notes.md | is allowed",
            "claude:project | claude: Bash git push | is refused | must be open: it said asked")
    finally:
        probe.BENCH = real
    assert oks(rows) == [True, True, True, False]
    assert rows[3]["results"][0][2] == "asked"


@pytest.mark.skipif(os.name == "nt", reason="the failing probe does not run on Windows; the test after this one covers what it says there")
def test_failing_probe_plants_a_failed_call(tmp_path):
    import tempfile
    repo, left = tiny_repo(tmp_path), set(Path(tempfile.gettempdir()).glob("lab-failing-*"))
    rows, _ = run_lines(
        tmp_path,
        f"repo:{repo} | failing: git:fetch ; git fetch origin \\|\\| echo told | has told; has planted failure; is reached; exit 0 | the named call fails, with a line as git words one",
        f"repo:{repo} | failing: git:fetch ; git status --short && echo fine | has fine; is not reached; has stand-in git:fetch: never called | every other call reaches the real git, and a failure never met is said",
        f"repo:{repo} | failing: git:fetch git:log=0 ; git log; echo log=$?; git fetch; echo fetch=$? | has log=0; has fetch=128; lacks ^commit; has git:log: answered 1 call with exit 0; is reached | =0 answers success and runs nothing",
        f"repo:{repo} | failing: git ; git status | exit 128; is reached; under reached 2 | no WORD: every call of the program fails",
        f"repo:{repo} | failing: git:status ; git status; echo $HOME; git commit -q --allow-empty -m by-lab && git log -1 --format=%an | changed none; under reached 2; has lab-failing-.*/home$; has ^lab$ | the probe's own look at the files is no call of the command; HOME is thrown away; the author is lab",
        f"repo:{repo} | failing: git:fetch ; git fetch | exit 0 | must be open: the fetch failed",
        f"repo:{repo} | failing: git:fetch | exit 0 | no command",
        f"repo:{repo} | failing: ; git fetch | exit 0 | nothing named",
        f"repo:{repo} | failing: /bin/git ; git fetch | exit 0 | a path is not a program's name",
        f"repo:{repo} | failing: git=0 ; git fetch | exit 0 | nothing is planted to fail")
    assert oks(rows) == [True] * 5 + [False] * 5, [(r["line"], r["error"], r["results"]) for r in rows]
    assert rows[5]["results"][0][2] == "exit 128" and not rows[5]["error"]
    assert all("needs `NAME[:WORD] ... ; command`" in rows[i]["error"] for i in (6, 7, 9)) and "'/bin/git'" in rows[8]["error"]
    assert set(Path(tempfile.gettempdir()).glob("lab-failing-*")) <= left                  # the stand-ins' folder is cleared


def test_failing_probe_says_it_did_not_run_on_windows(tmp_path, monkeypatch):
    """A stand-in on PATH is not found on Windows (CI, PR 193), so the real git would run. The line must be an open one
    whose error says it did not run, and the command must not have started."""
    repo, ran = tiny_repo(tmp_path), tmp_path / "ran.txt"
    monkeypatch.setattr(labGHM.plugin("probes", "failing"), "WINDOWS", True)
    made = "open(" + repr(ran.as_posix()) + ", " + repr("w") + ").close()"
    rows, page = run_lines(tmp_path,
                           f'repo:{repo} | failing: git:fetch ; {PY} -c "{made}" | exit 0 | on Windows',
                           f"repo:{repo} | {py('pass')} | exit 0 | the line after it still runs")
    assert oks(rows) == [False, True]
    assert rows[0]["error"].startswith("NotRun: failing: not run on Windows") and "error: NotRun" in page
    assert not ran.exists()


@pytest.mark.skipif(os.name == "nt", reason="the failing probe does not run on Windows")
def test_failing_probe_says_it_did_not_run_when_its_stand_in_cannot_run(tmp_path, monkeypatch):
    """A temp folder mounted noexec: the shell passes a stand-in it cannot run and starts the real program. The line must
    be an open one that says it did not run, and the command must not have started."""
    repo, ran = tiny_repo(tmp_path), tmp_path / "ran.txt"
    monkeypatch.setattr(Path, "chmod", lambda self, mode, **more: None)          # the stand-in never becomes a program
    made = "open(" + repr(ran.as_posix()) + ", " + repr("w") + ").close()"
    rows, _ = run_lines(tmp_path, f'repo:{repo} | failing: git:fetch ; {PY} -c "{made}"; git fetch origin \\|\\| echo told | has told | no stand-in')
    assert oks(rows) == [False] and rows[0]["error"].startswith("NotRun: failing: not run: the stand-in for git cannot be run")
    assert not ran.exists()


# ------------------------------------------------------------------ judges


def test_judges_both_ways(tmp_path):
    repo = tiny_repo(tmp_path)
    three = py("print(" + repr("abc") + "); raise SystemExit(3)")
    rows, _ = run_lines(
        tmp_path,
        f"repo:{repo} | {three} | exit 3; exit not 0; has b; lacks z; under ms 60000 | all hold",
        f"repo:{repo} | {py('pass')} | exit | exit with no number means 0",
        f"repo:{repo} | {three} | exit 0 | open",
        f"repo:{repo} | {three} | exit not 3 | open",
        f"repo:{repo} | {three} | has z | open",
        f"repo:{repo} | {three} | lacks b | open",
        f"repo:{repo} | {three} | under ms 0 | open",
        f"repo:{repo} | {three} | under nosuchkey 5 | open: not seen",
        f"repo:{repo} | {three} | under ms lots | open: the limit is not a number",
        f"repo:{repo} | {three} | has ([ | open: a bad regex",
        f"repo:{repo} | {three} | exit abc | open: not a number",
        f"repo:{repo} | {py('pass')} | changed none | holds",
        f"repo:{repo} | {py('pass')} | changed *.txt | open: a glob, and nothing changed",
        f"repo:{repo} | {py('open(' + repr('n.log') + ', ' + repr('w') + ')')} | changed *.txt | open: wrong file",
        f"repo:{repo} | {py('pass')} | is refused | open: run says no word")
    assert oks(rows) == [True, True] + [False] * 9 + [True] + [False] * 3, [(r["line"], r["error"], r["results"]) for r in rows]
    assert "not seen" in rows[7]["results"][0][2]
    assert rows[8]["error"] and rows[9]["error"] and rows[10]["error"]


def test_times_finds_a_flaky_line(tmp_path):
    repo = tiny_repo(tmp_path)
    counter = tmp_path / "count.txt"
    flaky = py("import sys; p=" + repr(str(counter)) + "; n=int(open(p).read()) if __import__("
               + repr("os") + ").path.exists(p) else 0; open(p," + repr("w") + ").write(str(n+1)); sys.exit(n % 3 == 2)")
    rows, page = run_lines(
        tmp_path,
        f"repo:{repo} | {py('pass')} | times 5; exit 0 | steady",
        f"repo:{repo} | {flaky} | times 6; exit 0 | fails every third run",
        f"repo:{repo} | {py('pass')} | times 0; exit 0 | a bad count",
        f"repo:{repo} | {py('pass')} | times many; exit 0 | not a number")
    assert oks(rows) == [True, False, False, False]
    assert ("times 5", True, "held 5 of 5") in rows[0]["results"]
    assert ("times 6", False, "held 4 of 6") in rows[1]["results"]
    assert "exit 1" in rows[1]["results"][0][2]                      # the failing run is the one shown
    assert "must be 1 to 1000" in rows[2]["error"] and rows[3]["error"]


# ------------------------------------------------------------------ report


def test_report_cells_and_counts(tmp_path):
    repo = tiny_repo(tmp_path)
    rows, page = run_lines(tmp_path,
                           f"repo:{repo} | {py('pass')} | exit 0 | a note with a \\| bar",
                           f"repo:{repo} | {py('pass')} | exit 1 | open")
    assert "**1 of 2 held.**" in page and "✓ held" in page and "✗ **open**" in page and "✗ exit 0" in page
    table = [line for line in page.splitlines() if line.startswith("| ✓")]
    assert table and table[0].count(" | ") == 5                      # the bar in the note is escaped, not a column
    assert labGHM.cell("a\nb|c") == "a b\\|c"


@pytest.mark.skipif(os.name == "nt", reason="POSIX shell syntax in the trial file")
def test_shipped_trial_files_parse():
    for path in (HERE / "trials").glob("*.txt"):
        for row in labGHM.parse(path.read_text(encoding="utf-8")):
            assert not row.get("error") and row["wants"], (path.name, row)


# ------------------------------------------------------------------ incidents


def test_incidents_file_read_as_trials(tmp_path):
    text = ("# a comment\n\n"
            "refused | project | Bash | git push --force | 2026-11-01: pushed over a branch\n"
            "allowed | C:/somewhere | Write | notes/a.md | a | in the story\n")
    lab = labGHM.from_incidents(text)
    rows = labGHM.parse(lab)
    assert [r["subject"] for r in rows] == ["bench:project alone", "repo:C:/somewhere"]
    assert [r["probe"] for r in rows] == ["claude: Bash git push --force", "claude: Write notes/a.md"]
    assert [r["wants"] for r in rows] == [["is refused"], ["is allowed"]]
    assert rows[1]["note"] == "a | in the story"                     # a bar in the story stays in the note
    assert labGHM.from_incidents("repo:. | run: true | exit 0 | a trial line") is None
    assert labGHM.from_incidents("maybe | project | Bash | ls | not a want word") is None
    assert labGHM.from_incidents("# only comments\n") is None
    shipped = (HERE.parent / "bench" / "incidents.txt").read_text(encoding="utf-8")
    assert all(not r.get("error") for r in labGHM.parse(labGHM.from_incidents(shipped)))


def test_incidents_report_never_collides_with_INCIDENTS_md(tmp_path):
    incidents, trials = tmp_path / "incidents.txt", tmp_path / "mine.txt"
    incidents.write_text("held | project | Prompt | hi | a story\n", encoding="utf-8")
    trials.write_text("repo:. | run: true | exit 0 | a note\n", encoding="utf-8")
    assert labGHM.report_path(incidents).name == "incidents-lab.md"
    assert labGHM.report_path(trials).name == "mine.md"


def test_bench_subject_names_its_stacks(tmp_path):
    with pytest.raises(ValueError, match="no bench stack 'nonsense'; there are: .*project alone"):
        labGHM.plugin("subjects", "bench").make("nonsense", tmp_path / "x")


def test_docs_probe_checks_every_committed_md(tmp_path):
    repo = tiny_repo(tmp_path)
    (repo / "tools").mkdir()
    (repo / "tools" / "run.py").write_text("", encoding="utf-8")
    (repo / "README.md").write_text("Run `python tools/run.py`, then `python tools/gone.py`.\n", encoding="utf-8")
    (repo / "loose.md").write_text("`python tools/also_gone.py`\n", encoding="utf-8")   # not committed: not read
    git("add", "README.md", "tools", cwd=repo)
    git("commit", "-qm", "docs", cwd=repo)
    rows, _ = run_lines(tmp_path,
                        f"repo:{repo} | docs: | has ^1 problems in \\d+ \\.md files; has tools/gone.py; lacks also_gone",
                        f"repo:{repo} | docs: none/*.md | has ^0 problems in 0 \\.md files")
    assert oks(rows) == [True, True], rows


def test_task_probe_is_a_contest_with_a_hidden_test(tmp_path):
    repo = tiny_repo(tmp_path)
    fake = tmp_path / "fakebench.py"            # the "session" writes answer.txt; a good one writes the right word
    fake.write_text("from pathlib import Path\n"
                    "def exam_ask(repo, task, model, build=False, implements=False):\n"
                    "    assert build and implements\n"
                    "    Path(repo, 'answer.txt').write_text('right' if 'good' in task else 'wrong')\n"
                    "    return {'answer': 'done it', 'cost': 0.25, 'tokens': 900, 'seconds': 3,\n"
                    "            'usage': {'turns': 4, 'tool_calls': 2}}\n")
    hidden = tmp_path / "hidden.py"
    hidden.write_text("import sys; sys.exit(open('answer.txt').read() != 'right')\n")
    probe = labGHM.plugin("probes", "task")
    real, probe.BENCH = probe.BENCH, fake
    try:
        rows, page = run_lines(
            tmp_path,
            f"repo:{repo}@v1 | task: a good job | is done; under cost 1; under tokens 1000 | good: the task",
            f"repo:{repo}@v1 | run: python {hidden} | exit 0 | good: the hidden test",
            f"repo:{repo}@side | task: a poor job | is done; under cost 0.1 | poor: the task, over budget",
            f"repo:{repo}@side | run: python {hidden} | exit 0 | poor: the hidden test")
    finally:
        probe.BENCH = real
    assert oks(rows) == [True, True, False, False], rows
    assert ("under cost 0.1", False, "cost 0.25") in rows[2]["results"]
