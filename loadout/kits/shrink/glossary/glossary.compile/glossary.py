"""A glossary compiled from this repo's own tool outputs: the long strings that keep coming back get a short code.

    SessionStart and PostToolUse hook for Bash and PowerShell:  python -S -B .claude/hooks/glossary.py
    python .claude/hooks/glossary.py build [<repo>]     compile now and print the glossary (writes it if it changed)
    python .claude/hooks/glossary.py show  [<repo>]     the glossary as it is
    python glossary.py --selftest

Why: the same long strings come back in output after output: the repo's absolute path, a deep folder, a long
command, a test id. Each time they are bytes a session reads again, and pays for again on every later turn, because
every turn re-reads the whole context. A glossary told once at the start, where it sits in the cached prefix (a
cache read costs a tenth of plain input), lets every later output carry `{§3}` in place of the 60 bytes it stands for.
Compression by a shared dictionary is old (LZ78, zstd's trained dictionaries); here the dictionary is trained on the
repo's own transcripts, and the model is the decoder.

How: at a session's first start (source "startup") the hook reads the tool results in this repo's last SESSIONS
transcripts (as text by compact.drop's block_text, copied beside this file) (the folder of the transcript Claude
Code names; helpers left out). A candidate is a run of non-space text of LONG bytes or more that holds a `/`, a
`\\`, a `.` or a `_` (paths, dotted names, ids), with its quotes and closing marks trimmed. One that came back in at
least SPREAD sessions and TIMES times in all gets a place, ranked by bytes it would have saved (each folder of a
path is a candidate too, since files differ and folders repeat; a term holding a chosen one is kept only when its
own part saves enough); the best KEEP are the glossary. It is written to .claude/glossary.md, and only when it
changed in substance: a term that stays keeps its code, a new one takes the next free number, and the file is
rewritten only when at least CHURN of its terms would change. So the start text stays byte for byte the same from
one session to the next, and the prompt cache holds (cache.lint would name it otherwise). Each start (a compaction
and /clear included, since they empty the context) then tells the session the glossary, and keeps the very terms it
was told, so a glossary rebuilt by another session in the middle of this one never hands this one a code it was not
told.

PostToolUse: a Bash or PowerShell stdout of MIN bytes or more gets each term replaced by its code, longest first,
when that saves SAVE bytes or more, with one line in front that says so. A code
is braced, `{§12}`, so it never runs into the digits after it. What is left alone, on purpose:
  - output of a command that prints a file's text (cat, head, tail, sed, nl, awk, less, more, bat, type,
    Get-Content, git show/diff/blame): a session copies such text into Edit's `old_string`, which must match the
    file byte for byte, so it must see the file as it is;
  - a command ending in ` # all`: the raw output, as trim.pointer and trim.novel also do;
  - Read, Grep and Glob: Read is a file's text (above); a Grep or Glob answer is a list of paths a session reads
    next, and how Claude Code shows a changed Grep or Glob answer has not been seen live;
  - a helper (agent_id set): it is not shown a parent's start text, so it was never told the codes;
  - an output with an error, an image or an interruption.
A code reaches no file and runs nothing: the session writes the full string whenever it acts (the start text says
so). Nothing leaves the PC; no tokens are spent but the glossary's own (KEEP terms, about 2 KB at most).

Limits: a code the session misreads is a wrong path in a command, which fails loudly, not silently. The glossary is
from past outputs, so a repo's first sessions have none. A term only one session ever printed is never in it.
"""
from __future__ import annotations

import json
import os
import re
import sys
import tempfile
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)] + ([] if HERE.parent.name == ".claude" else [str(HERE.parents[2] / "remember" / "compact" / "compact.drop")])   # installed: beside it, and no folder above is asked. Here: its piece
from compact_drop import block_text  # noqa: E402

LONG = 25                  # bytes: a shorter string is not worth a code
SPREAD = 3                 # sessions a term must have come back in
TIMES = 8                  # times in all
KEEP = 40                  # terms in the glossary
CHURN = 0.25               # share of the terms that must change before the file is rewritten
SESSIONS = 40              # newest transcripts read
MIN = 400                  # bytes: a shorter output is left as it is
SAVE = 80                  # bytes an output must lose, or it is left as it is
FILE = Path(".claude") / "glossary.md"
HOME = Path(tempfile.gettempdir()) / "ghm-glossary"
TERM = re.compile(r"[^\s'\"`<>()\[\]{},;|]{%d,}" % LONG)
PRINTS = re.compile(r"^\s*(cat|head|tail|sed|nl|awk|less|more|bat|type|get-content|gc)\b|^\s*git\s+(show|diff|blame)\b",
                    re.IGNORECASE)
LINE = re.compile(r"^- `\{§(\d+)\}` = `(.+)`$")


def gloss_texts(transcript: Path) -> list[str]:
    """The text of every tool result in one transcript."""
    found = []
    try:
        with transcript.open(encoding="utf-8", errors="replace") as handle:
            for line in handle:
                if '"tool_result"' not in line:
                    continue
                try:
                    content = (json.loads(line).get("message") or {}).get("content")
                except ValueError:
                    continue
                for part in content if isinstance(content, list) else []:
                    if not isinstance(part, dict) or part.get("type") != "tool_result":
                        continue
                    found.append(block_text(part.get("content")))
    except OSError:
        pass
    return found


def gloss_candidates(text: str) -> list[str]:
    out = []
    for raw in TERM.findall(text):
        term = raw.strip(".:=!?*")
        if len(term) >= LONG and re.search(r"[/\\._]", term) and "§" not in term and "`" not in term:
            out.append(term)
            out += [term[:cut.end()] for cut in re.finditer(r"[/\\]", term[:-1]) if cut.end() >= LONG]
    return out


def gloss_rank(folder: Path, skip: str = "") -> list[str]:
    """The best KEEP terms of the folder's newest SESSIONS transcripts, best first."""
    paths = sorted((p for p in folder.glob("*.jsonl") if p.stem != skip), key=lambda p: p.stat().st_mtime)[-SESSIONS:]
    times, spread = Counter(), Counter()
    for path in paths:
        seen = Counter(term for text in gloss_texts(path) for term in gloss_candidates(text))
        times.update(seen)
        spread.update(seen.keys())
    worth = {term: (len(term.encode("utf-8")) - 4) * count for term, count in times.items()
             if count >= TIMES and spread[term] >= SPREAD}
    chosen = []
    for term in sorted(worth, key=lambda term: (-worth[term], term)):
        within = [t for t in chosen if t in term]
        if not within or (len(term) - max(map(len, within))) * times[term] >= LONG * TIMES:
            chosen.append(term)
        if len(chosen) == KEEP:
            break
    return chosen


def gloss_read(repo: Path) -> dict[str, int]:
    """term: code number, from the repo's glossary file."""
    try:
        lines = (repo / FILE).read_text(encoding="utf-8").splitlines()
    except OSError:
        return {}
    return {m.group(2): int(m.group(1)) for m in map(LINE.match, lines) if m}


def gloss_text(terms: dict[str, int]) -> str:
    rows = [f"- `{{§{code}}}` = `{term}`" for term, code in sorted(terms.items(), key=lambda item: item[1])]
    return ("# Glossary (glossary.compile; generated, do not edit: `python .claude/hooks/glossary.py build`)\n\n"
            "In shell output a code `{§N}` stands for the string beside it. Write the full string whenever you act "
            "(a command, a path, an edit); a code means nothing to a shell or a file. ` # all` at a command's end "
            "gives its raw output.\n\n" + "\n".join(rows) + "\n")


def gloss_build(repo: Path, folder: Path, skip: str = "") -> dict[str, int]:
    """Compile the glossary; write it only when CHURN of its terms would change. Returns what the file holds."""
    old = gloss_read(repo)
    best = gloss_rank(folder, skip)
    if not best or (old and len(set(best) ^ set(old)) < CHURN * max(len(old), len(best))):
        return old
    kept = {term: code for term, code in old.items() if term in best}
    free = (n for n in range(1, 10 * KEEP) if n not in kept.values())
    terms = {**kept, **{term: next(free) for term in best if term not in kept}}
    (repo / FILE).parent.mkdir(parents=True, exist_ok=True)
    (repo / FILE).write_text(gloss_text(terms), encoding="utf-8")
    return terms


def gloss_state(told: dict, home: Path) -> Path:
    return home / ((re.sub(r"[^A-Za-z0-9_-]", "", str(told.get("session_id") or ""))[:80] or "none") + ".json")


def gloss_swap(text: str, terms: dict[str, int]) -> tuple[str, list[int]]:
    used = []
    for term in sorted(terms, key=len, reverse=True):
        if term in text:
            text = text.replace(term, f"{{§{terms[term]}}}")
            used.append(terms[term])
    return text, used


def reply(told: dict, home: Path = HOME, repo: Path | None = None) -> dict | None:
    event = told.get("hook_event_name")
    repo = Path(repo or os.environ.get("CLAUDE_PROJECT_DIR") or told.get("cwd") or ".")
    if event == "SessionStart":
        transcript = Path(str(told.get("transcript_path") or ""))
        if told.get("source", "startup") == "startup" and transcript.name and transcript.parent.is_dir():
            terms = gloss_build(repo, transcript.parent, transcript.stem)
        else:
            terms = gloss_read(repo)
        state = gloss_state(told, home)
        state.parent.mkdir(parents=True, exist_ok=True)
        state.write_text(json.dumps(terms), encoding="utf-8")
        if not terms:
            return None
        return {"hookSpecificOutput": {"hookEventName": "SessionStart", "additionalContext": gloss_text(terms)}}
    out, command = told.get("tool_response"), str((told.get("tool_input") or {}).get("command") or "")
    if (event != "PostToolUse" or told.get("tool_name") not in ("Bash", "PowerShell") or told.get("agent_id")
            or not isinstance(out, dict) or not isinstance(out.get("stdout"), str) or out.get("isImage")
            or out.get("interrupted") or out.get("stderr") or command.rstrip().endswith("# all")
            or any(PRINTS.search(part) for part in re.split(r"&&|\|\||;|\|", command))):
        return None
    try:
        terms = json.loads(gloss_state(told, home).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    text = out["stdout"]
    if len(text.encode("utf-8")) < MIN:
        return None
    short, used = gloss_swap(text, terms)
    if len(text.encode("utf-8")) - len(short.encode("utf-8")) < SAVE:
        return None
    codes = ", ".join(f"{{§{n}}}" for n in sorted(used))
    note = f"[glossary: {codes} are codes from the glossary told at the start; ` # all` for the raw output]"
    return {"hookSpecificOutput": {"hookEventName": "PostToolUse",
                                   "updatedToolOutput": {**out, "stdout": note + "\n" + short}}}


def selftest() -> int:
    bad, root = [], Path(tempfile.mkdtemp())
    repo, folder, home = root / "repo", root / "projects" / "-repo", root / "state"
    repo.mkdir()
    folder.mkdir(parents=True)
    deep = "/home/someone/work/billing-service/src/invoices/postgres"
    cmd = "python -m pytest tests/integration/test_invoice_sync.py"
    def session(name, *texts):
        rows = [{"type": "user", "message": {"content": [{"type": "tool_result", "content": t}]}} for t in texts]
        (folder / f"{name}.jsonl").write_text("\n".join(map(json.dumps, rows)) + "\n", encoding="utf-8")
    for n in range(4):
        session(f"s{n}", f"{deep}/a.py\n{deep}/b.py", f"ran {cmd} ok", [{"type": "text", "text": f"{deep}/c.py {cmd}"}],
                "once/only/in/one/session/never/again.txt", "short/p.py")
    start = {"hook_event_name": "SessionStart", "source": "startup", "session_id": "now",
             "transcript_path": str(folder / "now.jsonl")}
    said = reply(start, home, repo)
    context = said and said["hookSpecificOutput"]["additionalContext"]
    terms = gloss_read(repo)
    bad += ["no glossary was told"] * (not context)
    bad += ["a term that came back was left out"] * (not ({deep, cmd} <= set(terms) or any(deep in t for t in terms)))
    bad += ["a term from one session got a code"] * any("once/only" in t for t in terms)
    bad += ["a short string got a code"] * ("short/p.py" in terms)
    before = (repo / FILE).read_bytes()
    reply(start, home, repo)
    bad += ["the file changed with nothing new"] * ((repo / FILE).read_bytes() != before)
    def run(stdout, command="pytest -q", agent="", session_id="now", **extra):
        return reply({"hook_event_name": "PostToolUse", "session_id": session_id, "agent_id": agent,
                      "tool_name": "Bash",
                      "tool_input": {"command": command}, "tool_response": {"stdout": stdout, **extra}}, home, repo)
    big = "\n".join(f"{deep}/file{n}.py passed" for n in range(20))
    cut = run(big)
    text = cut and cut["hookSpecificOutput"]["updatedToolOutput"]["stdout"]
    bad += ["a long repeated path was not coded"] * (not text or deep in text)
    if text:
        back = text.split("\n", 1)[1]
        for term, number in sorted(terms.items(), key=lambda item: -len(item[0])):
            back = back.replace(f"{{§{number}}}", term)
        bad += ["the coded output does not decode back"] * (back != big)
    bad += ["a file's text (cat) was coded"] * (run(big, f"cat {deep}/a.py") is not None)
    bad += ["git diff was coded"] * (run(big, "git add -A && git diff --cached") is not None)
    bad += ["' # all' was coded"] * (run(big, "pytest -q # all") is not None)
    bad += ["a helper was given codes"] * (run(big, agent="h1") is not None)
    bad += ["a session never told the glossary was given codes"] * (run(big, session_id="other") is not None)
    bad += ["a short output was coded"] * (run(f"{deep}/x.py") is not None)
    bad += ["an output with an error was coded"] * (run(big, stderr="boom") is not None)
    for n in range(4, 8):
        session(f"t{n}", *[f"/srv/other/place/that/is/new/and/long/f{k}.txt" for k in range(3)] * 3)
    os.utime(folder / "s0.jsonl", (1, 1))
    new = gloss_build(repo, folder)
    bad += ["a term that stayed lost its code"] * any(new.get(t, c) != c for t, c in terms.items())
    for item in bad:
        print("  " + item)
    print("GLOSSARY FAILED" if bad else "GLOSSARY OK")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    if sys.argv[1:2] in (["build"], ["show"]):
        where = Path(sys.argv[2] if len(sys.argv) > 2 else os.environ.get("CLAUDE_PROJECT_DIR") or ".").resolve()
        if sys.argv[1] == "build":
            name = "-" + re.sub(r"[^A-Za-z0-9]", "-", str(where)).lstrip("-")
            gloss_build(where, Path.home() / ".claude" / "projects" / name)
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        terms = gloss_read(where)
        print(gloss_text(terms) if terms else "no glossary yet: too few sessions, or nothing repeats")
        sys.exit(0)
    try:
        event = json.loads(sys.stdin.read() or "{}")
        event = event if isinstance(event, dict) else {}
        answer = reply(event)
        if answer:
            sys.stdout.reconfigure(encoding="utf-8", errors="replace")
            print(json.dumps(answer))
    except Exception:                                        # whatever went wrong, the session keeps the real output
        pass
    sys.exit(0)
