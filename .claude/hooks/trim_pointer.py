"""A shell command's long output goes to a file; the session gets its head, its tail and the path.

    PostToolUse and PostToolUseFailure hook for the Bash and PowerShell tools:  python -S -B .claude/hooks/trim_pointer.py
    python trim_pointer.py --selftest
    python trim_pointer.py --rate [<folder>] [<transcript.jsonl> ...]    how many cuts were read back
    python trim_pointer.py --checks [checks file]    run config/checks.txt: one ok line per check, a failing one in full

RTK shortens the commands it knows. This is the floor under it for every other command: when stdout or
stderr is over LIMIT bytes the whole text is written to scratch/out/<tool_use_id>.txt (stderr: .err.txt)
and the session is given one header line (lines, bytes, about how many tokens, and the path), then the
lines that fit in KEEP bytes (GHM_TRIM_KEEP in the session's environment sets it, 1000 to 60000), half from
the start and half from the end, with one line between them counting the lines and bytes left out (Claude
Code's `updatedToolOutput`, which replaces what the model sees after the command has run). The budget is in
bytes, not lines, so one huge line cannot blow it; a line over WIDE bytes is cut. Taken from OpenAI Codex
(utils/string truncate.rs, output-truncation): the middle is what is dropped, the original size is said up
front, and the marker counts what is missing. The command itself is never changed, so no permission rule, ask
rule or guard sees anything different, and its exit status is passed through as it was. Output under the limit,
images, interrupted commands and anything this hook does not understand are left exactly alone.

Above Claude Code's own inline cap (bashOutputMaxChars, else BASH_MAX_OUTPUT_LENGTH, else 30,000 chars) the CLI
has already saved the whole output and says so in tool_response.persistedOutputPath; this hook is then handed
only its first part. Then it writes no copy: it names that file and its true size, and gives LAST LINES (read
from the end of that file) before FIRST LINES, so the tail survives the CLI's 2 KB preview (seen live
2026-11-24: before this, a 45,019-byte output was called whole in an 11,999-byte copy and lost its tail).

A command that exits non-zero fires PostToolUseFailure, not PostToolUse (seen live 2026-11-24), and that event
cannot replace the output. There this hook adds context only: a failing pytest run's evidence (FAILED lines,
E lines, the line it failed at, the tally) in at most FAIL_CAP bytes when its output is over TEST_LIMIT, and
one plain line when the CLI cut the output ('[N characters truncated]'), which it saves nowhere.

A pytest run is told apart by its real tally line ("==== 1 failed, 41 passed in 2.1s ===="): that line goes to
scratch/out/last-test.txt (the state packet names it), and a failing run over TEST_LIMIT bytes is cut to its
evidence, never to head and tail, which can cut a failure in half. Every cut is a row in
scratch/out/trim-ledger.txt, and so is every later shell command that names a cut's file (a read-back);
--rate counts both, and Read or Grep calls in the transcripts it is given. A read-back's own output is never cut
again: the session asked for that part of the saved file (since 2026-12-18; before, 3 read-backs of 91 sessions'
transcripts were cut and saved once more, trim_bench.py). Standard library only.

Carries one ok line per check plus the full FAIL output (--checks) from tools.concise (folded 2026-12-18).

PowerShell since 2026-11-23: in every transcript on Max's PC (2026-10-04 to 2026-11-23) reply() would have cut 2,903
Bash outputs by 18,308,510 bytes and, had it covered PowerShell, 264 more by 1,646,807 (measured on the 40+40-line
code of f1e556d, not on this byte budget). The hooks page says updatedToolOutput "also works for built-in tools";
it has not been seen acting on PowerShell in a live session.
"""
from __future__ import annotations

import json
import os
import re
import sys
import time
from pathlib import Path

LIMIT, KEEP, WIDE = 6000, 4000, 400          # bytes before it acts; bytes kept, half from each end; bytes kept of one line
HEAD_SAVED, TAIL_SAVED = 500, 900            # above the CLI's cap: bytes of first and last lines (the preview is 2 KB)
TEST_LIMIT, FAIL_CAP = 1500, 1500            # a test run over this is squeezed; context added on a failure, at most
SHELLS = ("Bash", "PowerShell")
LEDGER = "trim-ledger.txt"


def size(text: str) -> int:
    return len(text.encode("utf-8", "replace"))


def keep() -> int:
    """KEEP, or GHM_TRIM_KEEP when the session's environment sets a whole number (held to 1000..60000)."""
    try:
        return min(60000, max(1000, int(os.environ.get("GHM_TRIM_KEEP") or KEEP)))
    except ValueError:
        return KEEP


def cut(line: str) -> str:
    if size(line) <= WIDE:
        return line
    raw = line.encode("utf-8", "replace")                    # both ends of the line, as of the whole text
    return (raw[:WIDE // 2].decode("utf-8", "ignore") + f" …{len(raw) - WIDE} bytes left out… "
            + raw[-(WIDE // 2):].decode("utf-8", "ignore"))


def take(lines: list[str], budget: int) -> list[str]:
    """Whole lines from the front of `lines` while they fit in `budget` bytes; always at least one."""
    kept, used = [], 0
    for line in lines:
        line = cut(line)
        used += size(line) + 1
        if used > budget and kept:
            break
        kept.append(line)
    return kept


def shorten(text: str, where: str) -> str:
    lines, half = text.splitlines(), keep() // 2
    head = take(lines, half)
    rest = lines[len(head):]
    tail = take(rest[::-1], half)[::-1] if rest else []
    left = rest[:len(rest) - len(tail)]
    told = f"{len(lines)} lines, {size(text)} bytes (~{size(text) // 4} tokens)"
    if not left:                                             # every line kept, but long ones cut (minified, base64)
        return "\n".join([f"[trim.pointer: {told}; long lines cut; the whole text is in {where}]", *head, *tail])
    gone = f"… {len(left)} lines, {size(chr(10).join(left))} bytes left out here …"
    marks = signal(left, len(head))
    if marks:
        gone = "\n".join([gone, "[signal lines from the left-out middle, line number first:]", *marks])
    return "\n".join([f"[trim.pointer: {told}; the middle is left out; the whole text is in {where}. "
                      f"Read it with offset and limit, or grep it; do not print it whole.]", *head, gone, *tail])


SIGNAL = 1500                                                # bytes of signal lines kept from the left-out middle
SIGNS = re.compile(r"\[exit -?\d+\]|\bexit=-?\d+|Exit code -?\d+|Error|\berror(?:\[\w+\])?:|\bERROR\b|Traceback|FAIL|REFUSED|(?:OK|HOLDS)\s*$"
                   r"|^\s*(?:=====|###|== )")
FAILED = re.compile(r"\[exit -?[1-9]\d*\]|\bexit=-?[1-9]\d*|Exit code -?[1-9]\d*")


def signal(left: list[str], before: int) -> list[str]:
    """Lines of the left-out middle that carry signal (exit codes, errors, verdicts, section headers), deduped, each
    with its line number, in at most SIGNAL bytes: without them a long run of commands loses which one failed. When
    they do not all fit, the last line says how many are hidden and where the first one is."""
    rows, seen, used, hidden = [], set(), 0, []
    for i, line in enumerate(left):
        if not SIGNS.search(line) or (line in seen and not FAILED.search(line)):
            continue                                         # a repeated failure is kept: each one is news
        seen.add(line)
        row = f"{before + i + 1}: {line.strip()[:160]}"
        if hidden or used + size(row) + 1 > SIGNAL:
            hidden.append(row)
            continue
        used += size(row) + 1
        rows.append(row)
    more = lambda: f"[{len(hidden)} more signal lines hidden, first at line {hidden[0].split(':')[0]}]"  # noqa: E731
    while hidden and rows and used + size(more()) + 1 > SIGNAL:
        used -= size(rows[-1]) + 1
        hidden.insert(0, rows.pop())
    return rows + ([more()] if hidden else [])


COUNTED = r"\d+ (?:passed|failed|errors?|skipped|xfailed|xpassed|deselected|warnings?|rerun)"
TALLY = re.compile(rf"^\s*=*\s*({COUNTED}(?:, {COUNTED})* in \d+(?:\.\d+)?s(?: \(\d+:\d\d:\d\d\))?)\s*=*\s*$")
# pytest's only text after the seconds is " (0:02:03)" on a long run; anything else (a `cat` of last-test.txt,
# whose line ends in "(<command>)") is not a test run (seen live 2026-11-28: such a cat was squeezed)
# pytest's first line: the rule over its header or its failures, or its row of dots
BEGINS = re.compile(r"^(?:={3,} (?:test session starts|FAILURES|ERRORS|short test summary info) ={3,}|[.FEsxX]{1,72}(?:\s+\[ *\d+%\])?)\s*$")
AHEAD = 1500                # bytes of another command's text ahead of the run that stay as they are; more, and the pointer stands for it
EVIDENCE = re.compile(r"^(E |FAILED |ERROR |_{3,} .+ _{3,}$|={3,} .+ ={3,}$|\S+\.py:\d+:|>\s)")


def test_run(text: str) -> str | None:
    """pytest's last tally line ("2 failed, 40 passed in 3.1s"), or None when this is not a pytest run. Only a whole
    line in pytest's own form counts, and it must stand among the last three lines: source code, a log or a protocol
    printed with cat that merely holds the words is not a test run (2026-11-25, a handoff cut to nothing)."""
    tail = [line for line in text.splitlines() if line.strip()][-3:]
    tallies = [found.group(1) for line in tail if (found := TALLY.match(line))]
    return tallies[-1] if tallies else None


def squeeze_tests(text: str, where: str) -> str:
    """A pytest run cut to its evidence: every failure's header, the line it failed at, its E lines and the tally.
    Tracebacks and test output are the evidence a fix is made from (arXiv 2607.12161: cut redundant retrieval,
    keep dense evidence), so nothing of a failure's own lines is dropped; only passing noise and frame bodies are.
    What another command of the same line printed ahead of the run stays (`git diff; pytest`: the diff of the owner's
    unfinished work was cut with the dots, seen live 2026-12-31)."""
    lines = text.splitlines()
    start = next((n for n, line in enumerate(lines) if BEGINS.match(line)), 0)
    ahead = lines[:start] if size("\n".join(lines[:start])) <= AHEAD else [line for line in lines[:start] if EVIDENCE.match(line)]
    kept = [line if len(line) <= WIDE else line[:WIDE] + " …" for line in ahead + [line for line in lines[start:]
            if EVIDENCE.match(line) or TALLY.match(line)]]       # pytest -q prints its tally bare, with no ==== round it
    kept.append(f"[trim.pointer: pytest cut to its failures; the whole {len(text.encode())} bytes are in {where}]")
    return "\n".join(kept)


def places(told: dict) -> tuple[Path, Path]:
    """The folder a command ran in, and scratch/out in the session's folder (CLAUDE_PROJECT_DIR), whose ignore or
    exclude file covers scratch/: in a session with several repos a cd into one of them left untracked files in
    that repo (2026-11-24, brain)."""
    here = Path(told.get("cwd") or ".")
    return here, Path(os.environ.get("CLAUDE_PROJECT_DIR") or here) / "scratch" / "out"


def make(folder: Path) -> None:
    """Create scratch/out with a .gitignore of `*` inside it: whole command outputs (env dumps, tokens in a log) must never
    reach a commit, in a project whose own .gitignore does not list scratch/ (a `ghm new project` skeleton did not)."""
    folder.mkdir(parents=True, exist_ok=True)
    mark = folder / ".gitignore"
    if not mark.exists():
        try:
            mark.write_text("*\n", encoding="utf-8")
        except OSError:
            pass


FLAT = dict.fromkeys(map(ord, "\t\n\r\x0b\x0c\x1c\x1d\x1e\x85\u2028\u2029"), " ")  # a tab or any break cuts()' splitlines()
                                                        # reads, in a folder name, would cut a row or forge one


def ledger(folder: Path, *fields) -> None:
    """One tab-separated row: time, kind (cut | back), tool_use_id, then the kind's own fields."""
    try:
        make(folder)
        with (folder / LEDGER).open("a", encoding="utf-8", newline="\n") as rows:
            rows.write("\t".join([time.strftime("%Y-%m-%dT%H:%M:%S"), *(str(one).translate(FLAT) for one in fields)]) + "\n")
    except OSError:
        pass


def cuts(folder: Path) -> list[list[str]]:
    try:
        rows = (folder / LEDGER).read_text(encoding="utf-8", errors="replace").splitlines()
    except OSError:
        return []
    return [row.split("\t") for row in rows if row.count("\t") >= 3]


def read_back(told: dict, folder: Path, name: str) -> bool:
    """A shell command that names the file of an earlier cut is a read-back: one `back` row per file it names. True
    when it is one: its output is what the session asked of a file this hook saved, so it is never cut again (a
    `sed -n 40,150p` of a saved file, cut once more, sends the session back a third time: 3 read-backs in 91
    sessions, 2026-12-18). The name must stand whole: `toolu_02.txt.bak` does not name `toolu_02.txt`."""
    command = str((told.get("tool_input") or {}).get("command") or "")
    if not command:
        return False
    back = False
    for row in cuts(folder):
        if row[1] == "cut" and re.search(rf"(?<![\w.-]){re.escape(Path(row[-1]).name)}(?![\w.-])", command):
            ledger(folder, "back", name, row[2], row[-1])
            back = True
    return back


def tail_of(path: str, budget: int) -> tuple[list[str], str, int, int]:
    """The last lines of a saved file that fit in `budget` bytes, its last 4 KB as text, its bytes and lines."""
    with open(path, "rb") as f:
        whole = os.fstat(f.fileno()).st_size
        lines = sum(block.count(b"\n") for block in iter(lambda: f.read(1 << 20), b""))
        f.seek(max(0, whole - 4096))
        end = f.read().decode("utf-8", "replace")
    rows = end.splitlines()[1 if whole > 4096 else 0:]
    return take(rows[::-1], budget)[::-1], end, whole, lines + (not end.endswith("\n") and bool(end))


def saved(out: dict, path: str) -> tuple[str, str]:
    """The short form of an output the CLI saved itself: true path and size, LAST LINES, then FIRST LINES."""
    try:
        tail, end, whole, lines = tail_of(path, TAIL_SAVED)
        told = f"{lines} lines, {whole} bytes (~{whole // 4} tokens)"
    except OSError:                                          # the file is gone: say what is known, keep the part handed in
        rest = out["stdout"].splitlines()
        tail, end = take(rest[::-1], TAIL_SAVED)[::-1], out["stdout"][-4096:]
        whole = out.get("persistedOutputSize")
        told = f"{whole} bytes" if whole else "size unknown"
        told += "; its end could not be read, these are the last lines handed to this hook"
    head = take(out["stdout"].splitlines(), HEAD_SAVED)
    return "\n".join([f"[trim.pointer: {told}; the whole text is in {path} (Claude Code saved it; no copy made). "
                      f"Grep it, or Read it with offset and limit; do not print it whole. LAST LINES:]",
                      *tail, "[FIRST LINES:]", *head,
                      "[the output's real end is under LAST LINES, above]"]), end


def reply(told: dict) -> dict | None:
    out = told.get("tool_response")
    if told.get("tool_name") not in SHELLS or not isinstance(out, dict) or not isinstance(out.get("stdout"), str):
        return None
    if out.get("isImage") or out.get("interrupted"):
        return None
    name = re.sub(r"[^A-Za-z0-9_-]", "", str(told.get("tool_use_id") or "out"))[-24:] or "out"
    here, folder = places(told)
    back = read_back(told, folder, name)                     # a look into a file this hook saved: left as asked
    new, path = dict(out), out.get("persistedOutputPath")
    if isinstance(path, str) and path:
        new["stdout"], end = saved(out, path)
        ledger(folder, "cut", name, out.get("persistedOutputSize") or size(out["stdout"]), size(new["stdout"]), path)
    else:
        end = out["stdout"]
    tally = test_run(end)
    if tally:                                                 # the state packet names the last test run
        make(folder)
        command = str((told.get("tool_input") or {}).get("command") or "")[:120]
        (folder / "last-test.txt").write_text(f"{tally}  ({command})", encoding="utf-8", errors="replace")
    failing = bool(tally and ("failed" in tally or "error" in tally))
    for key, file in (("stdout", f"{name}.txt"), ("stderr", f"{name}.err.txt")):
        text, squeeze = out.get(key), failing and key == "stdout"
        if back or (key == "stdout" and path) or not isinstance(text, str) or size(text) <= (TEST_LIMIT if squeeze else LIMIT):
            continue
        where = f"scratch/out/{file}" if folder.parent.parent == here else (folder / file).as_posix()
        short = squeeze_tests(text, where) if squeeze else shorten(text, where)
        if size(short) >= size(text):
            continue
        make(folder)
        (folder / file).write_text(text, encoding="utf-8", errors="replace")
        ledger(folder, "cut", name, size(text), size(short), where)
        new[key] = short
    if new == out:
        return None
    return {"hookSpecificOutput": {"hookEventName": "PostToolUse", "updatedToolOutput": new}}


def failed(told: dict) -> dict | None:
    """PostToolUseFailure: the output cannot be replaced, so add what a fix needs and what the CLI threw away."""
    error = told.get("error")
    if told.get("tool_name") not in SHELLS or told.get("is_interrupt") or not isinstance(error, str):
        return None
    name = re.sub(r"[^A-Za-z0-9_-]", "", str(told.get("tool_use_id") or "out"))[-24:] or "out"
    folder = places(told)[1]
    read_back(told, folder, name)
    parts, tally = [], test_run(error)
    if tally:
        make(folder)
        command = str((told.get("tool_input") or {}).get("command") or "")[:120]
        (folder / "last-test.txt").write_text(f"{tally}  ({command})", encoding="utf-8", errors="replace")
    gone = re.search(r"\[(\d[\d,]*) characters truncated\]", error)
    rerun = ("run it once more with its output sent to a file (`... > scratch/out/run.txt 2>&1`), then grep or tail "
             "that file; do not print it whole.]")
    if gone and tally:                                       # the tally is pytest's last line: the end survived
        parts.append(f"[trim.pointer: Claude Code cut {gone.group(1)} characters out of the middle of this output and "
                     "saved them nowhere; its end is shown. A failure in the cut part is missing above: if what is "
                     "shown is not enough, " + rerun)
    elif gone:
        parts.append(f"[trim.pointer: Claude Code cut {gone.group(1)} characters out of this failed command's output "
                     "and saved them nowhere, so the end above may not be its real end. Before guessing, " + rerun)
    if tally and size(error) > TEST_LIMIT:
        evidence = [cut(line) for line in error.splitlines() if EVIDENCE.match(line) and not TALLY.match(line)
                    and "test session starts" not in line]
        room = FAIL_CAP - size("\n".join(parts)) - size(tally) - 120
        kept = take(evidence[::-1], room)[::-1] if evidence and room > 0 else []    # the last failures, nearest the tally
        dropped = len(evidence) - len(kept)
        parts.insert(0, "\n".join(["[trim.pointer: the failing test run's evidence"
                                   + (f" ({dropped} earlier evidence lines left out)" if dropped else "") + ":]",
                                   *kept, tally]))
    if not parts:
        return None
    text = "\n".join(parts)
    while size(text) > FAIL_CAP and "\n" in text:            # never over the cap, whatever the lines were
        text = text[:text.rindex("\n", 0, max(1, len(text) - 1))]
    return {"hookSpecificOutput": {"hookEventName": "PostToolUseFailure", "additionalContext": text[:FAIL_CAP]}}


def answer(told: dict) -> dict | None:
    if told.get("hook_event_name") == "PostToolUseFailure" or ("error" in told and "tool_response" not in told):
        return failed(told)
    return reply(told)


def rate(folder: Path, transcripts: list[Path]) -> dict:
    """Cuts made, cuts read back at least once (a shell command, or a Read or Grep in the transcripts, naming the
    file), all read-backs, bytes the cuts kept out of the session."""
    rows = cuts(folder / "scratch" / "out")
    made = {row[-1]: row for row in rows if row[1] == "cut"}
    backs = [row[-1] for row in rows if row[1] == "back"]
    for transcript in transcripts:
        for line in transcript.read_text(encoding="utf-8", errors="replace").splitlines():
            try:
                content = (json.loads(line).get("message") or {}).get("content") or []
            except (ValueError, AttributeError):
                continue
            for block in content if isinstance(content, list) else []:
                if isinstance(block, dict) and block.get("type") == "tool_use" and block.get("name") in ("Read", "Grep"):
                    named = json.dumps(block.get("input") or {})
                    backs += [path for path in made if Path(path).name in named]
    kept_out = sum(int(row[3]) - int(row[4]) for row in made.values() if row[3].isdigit() and row[4].isdigit())
    return {"cuts": len(made), "back": len(set(backs) & set(made)), "reads": len(backs), "bytes_kept_out": kept_out}


def checks_of(file: Path) -> list[str]:
    """The commands of a checks file: one a line, blanks and # comments skipped; [] when it cannot be read."""
    try:
        raw = file.read_text(encoding="utf-8")
    except OSError:
        return []
    return [text for text in map(str.strip, raw.splitlines()) if text and text[0] != "#"]


def run_check_list(commands: list[str], where: Path) -> tuple[list[str], int]:
    """Each command run from here: a pass is one line `ok   <command>  (1.2s, N lines in <file>)` with its output in
    <where>/NN.txt; a failure is `FAIL <command>  (exit N)` and its whole output, never cut. Returns (lines, failures)."""
    import subprocess
    out, failed = [], 0
    where.mkdir(parents=True, exist_ok=True)
    for n, command in enumerate(commands, 1):
        began = time.time()
        done = subprocess.run(command, shell=True, capture_output=True, text=True, encoding="utf-8", errors="replace")
        text = (done.stdout or "") + (done.stderr or "")
        file = where / f"{n:02d}.txt"
        file.write_text(text, encoding="utf-8")
        if done.returncode == 0:
            out.append(f"ok   {command}  ({time.time() - began:.1f}s, {len(text.splitlines())} lines in {file.as_posix()})")
        else:
            failed += 1
            out.append(f"FAIL {command}  (exit {done.returncode})\n{text.rstrip()}")
    return out, failed


def selftest() -> int:
    import tempfile
    bad, tmp = [], tempfile.mkdtemp()
    os.environ.pop("GHM_TRIM_KEEP", None)
    session = os.environ.pop("CLAUDE_PROJECT_DIR", None)    # the cases below are a session in tmp itself
    top, repo = Path(tempfile.mkdtemp()), Path(tempfile.mkdtemp())    # a multi-repo session folder, a cd into a repo
    os.environ["CLAUDE_PROJECT_DIR"] = str(top)
    far = reply({"tool_name": "Bash", "cwd": str(repo), "tool_use_id": "toolu_01FAR",
                 "tool_response": {"stdout": "\n".join("y" * 70 for _ in range(3000)), "stderr": ""}})
    away = failed({"tool_name": "Bash", "cwd": str(repo), "tool_use_id": "toolu_01FARF", "error":
                   "Exit code 1\n" + "x" * 2000 + "\nE   boom\nFAILED t.py::a - boom\n==== 1 failed in 0.1s ===="})
    del os.environ["CLAUDE_PROJECT_DIR"]
    rows = Path(tempfile.mkdtemp())                         # a folder name with a tab or a break: one row, not a cut or forged one
    for cut in ("\n", "\r", "\u2028", "\u2029", "\x85", "\x0b", "\x0c", "\x1c", "\x1d", "\x1e", "\t"):
        ledger(rows, "cut", "n", 1, 1, f"/w/a{cut}b\tcut\tforged\t1\t1\tc")
    bad += [f"a break in a ledger field cut or forged a row: {cuts(rows)!r}"] * (len(cuts(rows)) != 11 or any(row[2] != "n" for row in cuts(rows)))
    bad += ["after a cd into a repo the output landed in that repo, not the session's folder"] * (
        (repo / "scratch").exists() or not (top / "scratch" / "out" / "toolu_01FAR.txt").is_file()
        or (top / "scratch" / "out" / "toolu_01FAR.txt").as_posix() not in str(far))
    import subprocess
    subprocess.run(["git", "init", "-q", str(top)], capture_output=True)
    ign = subprocess.run(["git", "-C", str(top), "check-ignore", "scratch/out/toolu_01FAR.txt", "scratch/out/last-test.txt"], capture_output=True, text=True)
    bad += ["a whole output in scratch/out is not ignored by git (a secret in a log would be committed)"] * (len(ign.stdout.split()) != 2)
    bad += ["scratch/out/.gitignore was written over a user's own"] * (
        (lambda f: (f.parent.mkdir(parents=True, exist_ok=True), f.write_text("mine\n"), make(f.parent), f.read_text() != "mine\n")[-1])(Path(tempfile.mkdtemp()) / "out" / ".gitignore"))
    bad += ["a failing run in a repo was not recorded in the session's folder"] * (
        not away or not (top / "scratch" / "out" / "last-test.txt").is_file())
    ask = lambda stdout, **more: reply({"tool_name": "Bash", "cwd": tmp, "tool_use_id": "toolu_01ABC",       # noqa: E731
                                        "tool_response": {"stdout": stdout, "stderr": "warn", "interrupted": False, "isImage": False, **more}})
    long = "\n".join(f"line {i} " + "x" * 60 for i in range(3000))
    got = ask(long)
    new = got["hookSpecificOutput"]["updatedToolOutput"] if got else {}
    short = new.get("stdout", "")
    shell = reply({"tool_name": "PowerShell", "cwd": tmp, "tool_use_id": "toolu_01PS", "tool_response": {"stdout": long, "stderr": ""}})
    bad += ["a long PowerShell output was left whole"] * (shell is None)
    kept = Path(tmp) / "scratch" / "out" / "toolu_01ABC.txt"
    bad += ["long output was left alone"] * (not got)
    bad += ["the whole output is not in the file"] * (not kept.is_file() or kept.read_text(encoding="utf-8") != long)
    bad += [f"the short form is {len(short.encode())} bytes, over the budget"] * (len(short.encode()) > KEEP + 2 * WIDE + 400)
    bad += ["the first or last line is gone"] * ("line 0 " not in short or "line 2999 " not in short)
    bad += ["the path is not named"] * ("scratch/out/toolu_01ABC.txt" not in short)
    bad += ["the header does not come first with lines, bytes and tokens"] * (
        not re.match(r"\[trim\.pointer: 3000 lines, \d+ bytes \(~\d+ tokens\)", short))
    bad += ["the marker does not count what was left out"] * (not re.search(r"… \d+ lines, \d+ bytes left out here …", short))
    bad += ["stderr or a flag was changed"] * (new.get("stderr") != "warn" or new.get("interrupted") is not False or new.get("isImage") is not False)
    multi = "\n".join(f"===== cmd{n}\n" + "\n".join(f"row {n}.{i} " + "w" * 50 for i in range(60)) + f"\n[exit {2 if n in (7, 9) else 0}]" for n in range(12))
    mid = ask(multi)
    mids = mid["hookSpecificOutput"]["updatedToolOutput"]["stdout"] if mid else ""
    bad += ["the middle commands' header and exit line were lost in the cut"] * (
        not re.search(r"^\d+: ===== cmd7$", mids, re.M) or len(re.findall(r"^\d+: \[exit 2\]$", mids, re.M)) != 2)
    bad += ["signal lines are over their byte cap"] * (len(mids.encode()) > KEEP + SIGNAL + 4 * WIDE + 400)
    for word in ("Error", "error", "ERROR", "error[E0308]"):
        many = signal([f"{word}: number {i} went wrong in some file" for i in range(50)] + ["12 errors were expected"], 100)
        shown = len(many) - 1
        bad += [f"`{word}:` lines were hidden without a word: {many[-1:]}"] * (
            shown < 20 or many[-1] != f"[{50 - shown} more signal lines hidden, first at line {101 + shown}]" or size("\n".join(many)) > SIGNAL)
    few = signal(["error: a", "plain", "error: b"], 0)
    bad += [f"signal lines that all fit were counted as hidden: {few}"] * (few != ["1: error: a", "3: error: b"])
    bad += ["short output was changed"] * (ask("ok\n" * 50) is not None)
    bad += ["an image was changed"] * (ask(long, isImage=True) is not None)
    bad += ["an interrupted command's output was changed"] * (ask(long, interrupted=True) is not None)
    bad += ["another tool's output was changed"] * (reply({"tool_name": "Read", "tool_response": {"stdout": long}}) is not None)
    bad += ["a response that is not an object was changed"] * (reply({"tool_name": "Bash", "tool_response": long}) is not None)
    err = ask("ok", stderr=long)
    loud = err["hookSpecificOutput"]["updatedToolOutput"] if err else {}
    bad += ["long stderr was left alone, or stdout changed with it"] * (
        not err or loud.get("stdout") != "ok" or "line 2999 " not in loud.get("stderr", "") or len(loud.get("stderr", "")) > 6000)
    bad += ["the whole stderr is not in its own file"] * (not (Path(tmp) / "scratch" / "out" / "toolu_01ABC.err.txt").is_file())
    one = ask("y" * 50000 + "END")
    bad += ["one very long line was not cut, or lost its end"] * (
        not one or len(one["hookSpecificOutput"]["updatedToolOutput"]["stdout"]) > 1000
        or not one["hookSpecificOutput"]["updatedToolOutput"]["stdout"].endswith("END"))
    wide = ask("\n".join("z" * 5000 for _ in range(30)))
    bad += ["thirty very long lines blew the budget"] * (not wide or len(wide["hookSpecificOutput"]["updatedToolOutput"]["stdout"]) > KEEP + 2 * WIDE + 400)
    os.environ["GHM_TRIM_KEEP"] = "1200"
    small = (ask(long) or {}).get("hookSpecificOutput", {}).get("updatedToolOutput", {}).get("stdout", "")
    os.environ.pop("GHM_TRIM_KEEP")
    bad += ["GHM_TRIM_KEEP did not set the budget"] * (not small or size(small) > 1200 + 400 or "line 2999 " not in small)

    frames = "\n".join(f"    frame {i} body line" for i in range(60))
    failing = ("============ FAILURES ============\n____ test_rsi ____\n" + frames + "\n>       assert r.value == 57.92\n"
               "E       assert 59.81 == 57.92\ntests/market/test_bars.py:40: AssertionError\n" + "PASSED x\n" * 40 +
               "FAILED tests/market/test_bars.py::test_rsi - assert 59.81 == 57.92\n==== 1 failed, 41 passed in 2.1s ====")
    squeezed = ask(failing)
    told = (squeezed or {}).get("hookSpecificOutput", {}).get("updatedToolOutput", {}).get("stdout", "")
    for want in ("E       assert 59.81 == 57.92", "tests/market/test_bars.py:40:", "FAILED tests/market", "1 failed, 41 passed",
                 "assert r.value == 57.92", "____ test_rsi ____"):
        bad += [f"the squeezed test run lost {want!r}"] * (want not in told)
    bad += ["frame bodies were kept"] * ("frame 30 body" in told)
    both = (ask(" M src/label.py\n+def short(item):\n" + failing) or {}).get("hookSpecificOutput", {}).get("updatedToolOutput", {}).get("stdout", "")
    bad += ["another command's text ahead of the run was cut"] * ("+def short(item):" not in both or "frame 30 body" in both)
    both = (ask("a line of a long file\n" * 200 + failing) or {}).get("hookSpecificOutput", {}).get("updatedToolOutput", {}).get("stdout", "")
    bad += ["a long text ahead of the run was kept whole"] * ("a line of a long file" in both or "1 failed, 41 passed" not in both)
    quiet = failing.replace("==== 1 failed, 41 passed in 2.1s ====", "1 failed, 41 passed in 2.1s")   # pytest -q: no ====
    told_q = ((ask(quiet) or {}).get("hookSpecificOutput", {}).get("updatedToolOutput", {}).get("stdout", ""))
    bad += ["a pytest -q run was squeezed without its tally line"] * ("1 failed, 41 passed in 2.1s" not in told_q)
    last = Path(tmp) / "scratch" / "out" / "last-test.txt"
    bad += ["the last test run was not recorded"] * (not last.is_file() or "1 failed, 41 passed" not in last.read_text(encoding="utf-8"))
    prose = ("# Protocol\n\n" + "\n".join(f"Step {i}: if the run FAILED, say so; 3 passed means go on." for i in range(200))
             + "\nFAILED tests/x.py::t - an example in a doc\nOnce a run said 2 failed, 40 passed in 3.1s.\n## End\nmore prose\n")
    doc = (ask(prose) or {}).get("hookSpecificOutput", {}).get("updatedToolOutput", {}).get("stdout", "")
    bad += ["a markdown file naming FAILED and passed was taken for a pytest run"] * (
        "pytest cut" in doc or "Step 0:" not in doc or "more prose" not in doc)
    bad += ["a markdown file was recorded as the last test run"] * ("Protocol" in last.read_text(encoding="utf-8")
                                                                     or "2 failed, 40" in last.read_text(encoding="utf-8"))
    bad += ["a short passing run was changed"] * (ask("..........\n10 passed in 0.5s\n") is not None)
    source = 'x = "FAILED a\\n==== 1 failed, 41 passed in 2.1s ===="\n' + "passed = 1  # 3 passed in the log\n" * 200
    last.unlink()
    ask(source)
    bad += ["source code that holds a tally's words was taken for a test run"] * last.is_file()
    ask("noise\n" * 300 + "1 failed, 41 passed in 2.1s  (python -m pytest -v)\n")       # a cat of last-test.txt
    bad += ["last-test.txt's own line was taken for a test run"] * last.is_file()
    bad += ["a long run's tally with its clock was not taken"] * (test_run("== 1 passed in 125.10s (0:02:05) ==") != "1 passed in 125.10s (0:02:05)")
    bad += ["source code that holds a tally's words was squeezed"] * (
        "pytest cut" in str((ask(source) or {}).get("hookSpecificOutput", {}).get("updatedToolOutput", {}).get("stdout", "")))

    # Above the CLI's own cap: the CLI saved the whole text; the hook is handed only its head.
    whole = "\n".join(f"row {i:04} " + "y" * 40 for i in range(900)) + "\nTAIL-MARKER the real end\n"
    cli = Path(tmp) / "tool-results" / "b0persist.txt"
    cli.parent.mkdir()
    cli.write_text(whole, encoding="utf-8", newline="\n")
    seen = len(list((Path(tmp) / "scratch" / "out").glob("*.txt")))
    big = reply({"tool_name": "Bash", "cwd": tmp, "tool_use_id": "toolu_01BIG", "tool_response": {
        "stdout": whole[:12000], "stderr": "", "interrupted": False, "isImage": False,
        "persistedOutputPath": str(cli), "persistedOutputSize": size(whole)}})
    text = (big or {}).get("hookSpecificOutput", {}).get("updatedToolOutput", {}).get("stdout", "")
    bad += ["a saved output was left alone"] * (not big)
    bad += ["a saved output's true path is not named"] * (str(cli) not in text)
    bad += ["a saved output's true size is not said"] * (f"{size(whole)} bytes" not in text)
    bad += ["a saved output's tail is gone"] * ("TAIL-MARKER the real end" not in text)
    bad += ["LAST LINES do not come before FIRST LINES"] * (not 0 < text.find("LAST LINES") < text.find("TAIL-MARKER") < text.find("[FIRST LINES:]") < text.find("row 0000"))
    bad += ["a saved output's short form is over the 2 KB preview"] * (size(text) > 2000)
    bad += ["a saved output was called whole in a partial copy"] * ("scratch/out/toolu_01BIG" in text)
    bad += ["a copy was written of an output the CLI saved"] * (len(list((Path(tmp) / "scratch" / "out").glob("*.txt"))) != seen)
    gone = reply({"tool_name": "Bash", "cwd": tmp, "tool_use_id": "toolu_01GONE", "tool_response": {
        "stdout": whole[:12000], "stderr": "", "persistedOutputPath": str(cli) + ".missing", "persistedOutputSize": 99}})
    bad += ["a saved output whose file is gone was not handled"] * ("could not be read" not in str(gone))

    # A failing command: PostToolUseFailure, context only.
    pytest_out = ("Exit code 1\n" + "\n".join(f"tests/test_long.py::test_ok[{i}] PASSED" for i in range(300)) +
                  "\n=================================== FAILURES ===================================\n"
                  "___________________________________ test_rate ___________________________________\n"
                  ">       assert rate(3) == 0.25\nE       assert 0.3333 == 0.25\ntests/test_long.py:12: AssertionError\n"
                  "FAILED tests/test_long.py::test_rate - assert 0.3333 == 0.25\n"
                  "========================= 1 failed, 300 passed in 0.91s =========================")
    fail = lambda error, **more: answer({"hook_event_name": "PostToolUseFailure", "tool_name": "Bash", "cwd": tmp,  # noqa: E731
                                         "tool_use_id": "toolu_01F", "tool_input": {"command": "pytest -v"},
                                         "error": error, "is_interrupt": False, **more})
    said = (fail(pytest_out) or {}).get("hookSpecificOutput", {})
    context = said.get("additionalContext", "")
    bad += ["a failure was not answered as PostToolUseFailure"] * (said.get("hookEventName") != "PostToolUseFailure")
    for want in ("FAILED tests/test_long.py::test_rate", "E       assert 0.3333 == 0.25", "1 failed, 300 passed in 0.91s"):
        bad += [f"a failing run's context lost {want!r}"] * (want not in context)
    bad += ["a failing run's context holds passing lines"] * ("PASSED" in context)
    bad += [f"a failing run's context is {size(context)} bytes, over {FAIL_CAP}"] * (size(context) > FAIL_CAP)
    many = pytest_out.replace("FAILED tests", "\n".join(f"FAILED tests/test_long.py::test_{i} - assert {i} == 0" for i in range(200)) + "\nFAILED tests")
    bad += ["two hundred failures blew the cap"] * (size((fail(many) or {}).get("hookSpecificOutput", {}).get("additionalContext", "x" * 9999)) > FAIL_CAP)
    bad += ["a failure did not record the last test run"] * ("1 failed, 300 passed" not in last.read_text(encoding="utf-8"))
    cut_note = (fail("Exit code 1\nrow 1\n\n... [2012 characters truncated] ...\n\nrow 9") or {}).get("hookSpecificOutput", {})
    bad += ["a cut failure was not named"] * ("2012 characters" not in cut_note.get("additionalContext", ""))
    middle = (fail(pytest_out.replace("[150] PASSED", "[150] PASSED\n\n... [9000 characters truncated] ...\n")) or {})
    bad += ["a run cut in the middle, with its tally kept, was said to have lost its end"] * (
        "its end is shown" not in middle.get("hookSpecificOutput", {}).get("additionalContext", ""))
    bad += ["a short plain failure got context"] * (fail("Exit code 2\nls: cannot access 'x'") is not None)
    bad += ["an interrupt got context"] * (fail(pytest_out, is_interrupt=True) is not None)
    bad += ["a short failing test run got its own lines again"] * (fail("Exit code 1\nFAILED t.py::a\n1 failed in 0.1s") is not None)

    # The ledger: cuts, and later commands that name a cut's file.
    lab = Path(tempfile.mkdtemp())
    run = lambda n, command, stdout: reply({"tool_name": "Bash", "cwd": str(lab), "tool_use_id": f"toolu_0{n}",   # noqa: E731
                                            "tool_input": {"command": command}, "tool_response": {"stdout": stdout, "stderr": ""}})
    for n in range(3):
        run(n, f"make step{n}", long)
    run(7, "grep -n 'line 2999' scratch/out/toolu_01.txt", "line 2999")
    counted = rate(lab, [])
    bad += [f"--rate said {counted}, not 3 cuts and 1 read back"] * (counted["cuts"] != 3 or counted["back"] != 1)
    chat = lab / "t.jsonl"
    chat.write_text(json.dumps({"message": {"content": [{"type": "tool_use", "name": "Read", "input": {
        "file_path": str(lab / "scratch/out/toolu_02.txt"), "offset": 10}}]}}) + "\n", encoding="utf-8")
    bad += ["a Read in a transcript was not counted as a read-back"] * (rate(lab, [chat])["back"] != 2)
    again = run(8, "sed -n 1,3000p scratch/out/toolu_02.txt", long)      # the session reads a saved file: never cut again
    bad += ["a read-back of a file trim.pointer saved was cut again"] * (again is not None)
    bad += ["a read-back's output was saved again"] * (lab / "scratch" / "out" / "toolu_08.txt").exists()
    bad += ["a long output of a command naming no saved file was not cut"] * (run(9, "cat toolu_02.txt.bak", long) is None)
    # --checks, folded in from tools.concise (2026-12-18): one ok line per check, a failing one in full
    chk = lab / "checks.txt"
    chk.write_text("# a comment\n" + f'"{sys.executable}" -c "print(1);print(2)"\n\n'
                   f'"{sys.executable}" -c "print(\'the evidence\');raise SystemExit(3)"\n', encoding="utf-8")
    lines, nfail = run_check_list(checks_of(chk), lab / "detail")
    bad += [f"--checks gave {len(lines)} results, not 2"] * (len(lines) != 2)
    bad += ["a passing check is not one ok line with its detail file"] * (
        len(lines) < 2 or not lines[0].startswith("ok   ") or "2 lines in" not in lines[0] or "\n" in lines[0])
    bad += ["a failing check cut its evidence"] * (len(lines) < 2 or not lines[1].startswith("FAIL ") or "the evidence" not in lines[1])
    bad += [f"{nfail} checks failed, not 1"] * (nfail != 1)
    bad += ["a missing checks file gave commands"] * bool(checks_of(lab / "none.txt"))
    for item in bad:
        print("  " + item)
    print("TRIM POINTER FAILED" if bad else f"TRIM POINTER OK ({len(long.encode())} bytes -> {len(short.encode())}; "
          f"saved {size(whole)} -> {size(text)}; failure context {size(context)} bytes)")
    if session is not None:
        os.environ["CLAUDE_PROJECT_DIR"] = session
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    if sys.argv[1:2] == ["--checks"]:
        todo = checks_of(Path(sys.argv[2] if sys.argv[2:] else "config/checks.txt"))
        if not todo:
            print("trim.pointer --checks: no checks to run (config/checks.txt is missing or empty)")
            sys.exit(1)
        shown, bad_ones = run_check_list(todo, Path(".claude/state/checks"))
        print("\n".join(shown) + f"\n{len(todo) - bad_ones} of {len(todo)} checks ok")
        sys.exit(1 if bad_ones else 0)
    if sys.argv[1:2] == ["--rate"]:
        names = sys.argv[2:]
        place = Path(names.pop(0)) if names and Path(names[0]).is_dir() else Path(".")
        got = rate(place, [Path(name) for name in names])
        print(f"trim.pointer: {got['cuts']} cuts, {got['back']} read back ({got['reads']} reads); "
              f"{got['bytes_kept_out']:,} bytes kept out of the session")
        sys.exit(0)
    try:
        said = answer(json.loads(sys.stdin.buffer.read().decode("utf-8", "replace") or "{}"))   # UTF-8, not the codepage
        if said:
            sys.stdout.reconfigure(encoding="utf-8", errors="replace")
            print(json.dumps(said))
    except Exception:                                        # whatever went wrong, the session keeps the real output
        pass
    sys.exit(0)
