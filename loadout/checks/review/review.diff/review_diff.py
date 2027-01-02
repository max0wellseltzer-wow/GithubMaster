"""Stop hook: a session that changed enough lines since its last independent review is sent back once to get one.

    Stop hook:  python -S -B .claude/hooks/review_diff.py
    python review_diff.py --selftest

Quality 40, idea Q2 (workshop/bench/speed-waves.md, Max 2026-11-30: spend usage to buy quality). The session that
wrote a change is the worst judge of it: it reads what it meant, not what it wrote. A fresh helper that sees only
the diff reads what is there. The block names a review package, one file in the git folder with the commits, stat and
diff of the written files, so the helper does not have to guess its own range.

Reads the transcript (the event's transcript_path, JSONL). Counts the lines written by Edit/MultiEdit/Write/
NotebookEdit tool calls, and by shell commands that write files (a redirect, tee, sed -i; a heredoc counts its
lines, any other write 1), after the last review: an Agent (or Task) tool call whose prompt or description holds the word
"review" (a helper asked only about "the diff" is not a review). Lines written to data and generated files (SKIP:
.json, .jsonl, .canvas, .lock, .csv) are not counted. At MIN_LINES or more, the stop is blocked once with the steps of a review. Silent when the event says
stop_hook_active, when the same edits were already asked about (state: ghm-review-diff.json in the git folder), or
when the transcript cannot be read.
"""

from __future__ import annotations

import json
import os
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)]
if not (HERE / "hookkit.py").is_file() and HERE.parent.name != ".claude":      # beside decides; in GithubMaster the kit's folder, after the standard library
    sys.path += [str(p / "kits") for p in HERE.parents if p.name == "loadout"][:1]
import hookkit as kit  # noqa: E402

MIN_LINES = 80       # was 20 until 2027-01-01: 28 of 65 real asks were for less than 80 lines
STATE = "ghm-review-diff.json"
PACK_MAX = 200_000
REVIEW = re.compile(r"\breview", re.I)
SKIP = (".json", ".jsonl", ".canvas", ".lock", ".csv")   # data and generated files: not counted
SECRET = re.compile(r"(^|/)(\.env[^/]*|[^/]*\.(pem|key)|id_(rsa|ed25519)[^/]*)$", re.I)
HELPERS = ("Agent", "Task")



def written(name: str, ask: dict) -> tuple:
    """(lines written, files) of one tool call; (0, []) for anything that writes nothing (kit.writes, kit.lines)."""
    files = kit.writes(name, ask)
    return (kit.lines(name, ask), files) if files else (0, [])


def scan(lines: list) -> tuple:
    """(lines written since the last review, files they touched, position of the last edit, time of the first)."""
    count, files, last, since = 0, set(), -1, ""
    for n, line in enumerate(lines):
        try:
            record = json.loads(line)
            msg = record.get("message") or {}
        except (ValueError, AttributeError):
            continue
        parts = msg.get("content") if msg.get("role") == "assistant" else None
        for part in parts if isinstance(parts, list) else []:
            if not isinstance(part, dict) or part.get("type") != "tool_use":
                continue
            name, ask = part.get("name"), part.get("input") or {}
            if name in HELPERS and REVIEW.search(str(ask.get("prompt") or "") + str(ask.get("description") or "")):
                count, files, since = 0, set(), ""
                continue
            got, paths = written(str(name), ask if isinstance(ask, dict) else {})
            paths = [path for path in paths if not path.lower().endswith(SKIP)]
            if got and paths:
                count, last, since = count + got, n, since or str(record.get("timestamp") or "")
                files.update(paths)
    return count, files, last, since


def package(top: Path, files: set, since: str) -> tuple:
    """(file, was it cut) holding the commits, stat and diff of `files` since the last commit made before `since`;
    ("", False) when there is nothing to show, so a reviewer is never handed an empty or unrelated diff. The base is
    taken from HEAD's own history, so HEAD always descends from it. Files that may hold secrets, that git ignores or
    that lie outside the checkout are named, not copied. Method: superpowers' review-package (MIT, Jesse Vincent)."""
    paths, left = [], []
    for name in sorted(files):
        try:
            rel = (top / name).resolve().relative_to(top.resolve()).as_posix()
        except (ValueError, OSError):
            left.append(f"{name} (outside this checkout)")
            continue
        if SECRET.search(rel):
            left.append(f"{rel} (may hold secrets)")
        elif kit.git(top, "check-ignore", rel).strip():
            left.append(f"{rel} (ignored by git)")
        else:
            paths.append(rel)
    if not paths:
        return "", False
    git = lambda *args: kit.git(top, "--literal-pathspecs", *args, "--", *paths)  # noqa: E731
    base = (since and kit.git(top, "rev-list", "-1", f"--before={since}", "HEAD").strip()) or kit.git(top, "rev-parse", "HEAD").strip()
    if not base:
        return "", False
    plain = ("--no-ext-diff", "--no-textconv")
    diff = git("diff", "-U10", *plain, base)
    for new in git("ls-files", "--others", "--exclude-standard", "-z").split("\0"):
        if new:
            diff += kit.git(top, "diff", "--no-index", *plain, "--", os.devnull, new)
    if not diff:
        return "", False
    text = "\n".join([f"# Review package: {base[:12]}..HEAD plus uncommitted work", "", "## Commits",
                      git("log", "--format=medium", f"{base}..HEAD") or "(none)", "## Files changed",
                      git("diff", "--stat", *plain, base) or "(only new files)",
                      *(["## Not in this package", *left, ""] if left else []), "## Diff", diff])
    cut = len(text) > PACK_MAX
    if cut:
        text = text[:PACK_MAX] + "\n[CUT here: read the rest with git diff]\n"
    out = kit.home(top) / f"ghm-review-{base[:7]}.diff"
    try:
        out.write_text(text, encoding="utf-8", newline="\n")
    except OSError:
        return "", False
    return out.as_posix(), cut


def reply(ev: dict) -> dict | None:
    if ev.get("stop_hook_active"):
        return None
    try:
        lines = Path(str(ev.get("transcript_path"))).read_text(encoding="utf-8").splitlines()
    except OSError:
        return None
    count, files, last, since = scan(lines)
    if count < MIN_LINES:
        return None
    top = kit.root(ev)
    seen = kit.load(top, STATE)
    mark = f"{ev.get('transcript_path')}:{last}"
    if seen.get("asked") == mark:
        return None
    kit.save(top, STATE, {"asked": mark})
    path, cut = package(top, files, since)
    show = (f"that file's path. Review package: {path} (commits, stat and diff in one file"
            + ("; too long, so cut: tell the helper to read the rest with `git diff`" if cut else "") + ")."
            if path else "the command that shows the change (`git diff`, or `git show <commit>` if committed).")
    return kit.block(
        f"[review.diff] You wrote {count} lines in {len(files)} file(s) since the last independent review. Before "
        "ending: 1. start a fresh read-only helper (apex-reader) with a prompt that holds the word review, the user's "
        f"ask in one line, and {show} "
        "2. Ask it for bugs, missed parts of the ask, and claims the diff does not back, each with file:line. "
        "3. Fix what it finds that is real, and say what it found. Asked once per set of edits.")


def selftest() -> int:
    top, bad = kit.sandbox(), []

    def row(*parts: dict) -> str:
        return json.dumps({"type": "assistant", "message": {"role": "assistant", "content": list(parts)}})

    edit = lambda k: row({"type": "tool_use", "name": "Edit", "input": {"file_path": "a.py", "new_string": "x\n" * k}})  # noqa: E731
    write = lambda k: row({"type": "tool_use", "name": "Write", "input": {"file_path": "b.py", "content": "y\n" * k}})  # noqa: E731
    agent = lambda p: row({"type": "tool_use", "name": "Agent", "input": {"prompt": p}})  # noqa: E731
    say = row({"type": "text", "text": "Done."})
    cases = {"small edit": ([edit(70), say], False),
             "big edit": ([edit(80), say], True),
             "just under the mark": ([write(78), say], False),
             "just at the mark": ([write(79), say], True),
             "two files add up": ([edit(40), write(40), say], True),
             "reviewed after": ([edit(90), agent("Review this diff: git diff"), say], False),
             "edited after review": ([edit(90), agent("review git diff"), write(85), say], True),
             "helper not a review": ([edit(90), agent("count the files in src"), say], True),
             "helper about a diff, no review": ([edit(90), agent("explain the diff format"), say], True),
             "data file only": ([row({"type": "tool_use", "name": "Write",
                                      "input": {"file_path": "m.json", "content": "{}\n" * 140}}), say], False),
             "no edits": ([say], False),
             "heredoc write": ([row({"type": "tool_use", "name": "Bash", "input": {"command":
                                "cat >> shop/cart.py <<'EOF'\n" + "x = 1\n" * 85 + "EOF"}}), say], True),
             "reading shell only": ([row({"type": "tool_use", "name": "Bash", "input": {"command":
                                     "cat a.py 2>&1 | head -50 > /dev/null; pytest -q"}}), say], False)}
    for i, (name, (lines, blocked)) in enumerate(cases.items()):
        path = top / f"t{i}.jsonl"
        path.write_text("\n".join(lines), encoding="utf-8")
        ev = {"transcript_path": str(path), "cwd": str(top)}
        # asked first: after a block the same edits are not asked about again, which would hide a second block in a row
        bad += [f"{name}: blocked twice in a row"] * (reply({**ev, "stop_hook_active": True}) is not None)
        got = reply(ev)
        bad += [f"{name}: blocked={got is not None}"] * ((got is not None) != blocked)
        bad += [f"{name}: asked again about the same edits"] * (reply(ev) is not None)
    bad += ["no transcript spoke"] * (reply({}) is not None)
    bad += package_cases()
    return kit.report("REVIEW.DIFF", bad)


def package_cases() -> list:
    """The block reason names one file that holds what the reviewer needs: commits, stat, diff."""
    top, bad = kit.sandbox(), []
    date = lambda when: {"GIT_AUTHOR_DATE": when, "GIT_COMMITTER_DATE": when}  # noqa: E731

    def commit(name: str, text: str, message: str, when: str) -> None:
        (top / name).write_text(text, encoding="utf-8")
        kit.git(top, "add", "-f", name)
        kit.git(top, "commit", "-q", "--no-verify", "-m", message, given=date(when))

    def asked(files: list, when: str = "2030-01-02T00:00:00Z") -> str:
        rows = [{"type": "assistant", "timestamp": when, "message": {"role": "assistant", "content": [
            {"type": "tool_use", "name": "Write", "input": {"file_path": str(top / f), "content": "z\n" * 30}}]}} for f in files]
        (top / ".git" / "t.jsonl").write_text("\n".join(map(json.dumps, rows)), encoding="utf-8")
        (kit.home(top) / STATE).unlink(missing_ok=True)
        return (reply({"transcript_path": str(top / ".git" / "t.jsonl"), "cwd": str(top)}) or {}).get("reason", "")

    def held(reason: str) -> str:
        found = re.search(r"Review package: (.+?\.diff)\b", reason)
        return Path(found.group(1)).read_text(encoding="utf-8") if found else ""

    commit("a.py", "old = 1\n", "before the session", "2030-01-01T00:00:00Z")
    commit("a.py", "committed_in_session = 2\n", "the session's commit", "2030-01-03T00:00:00Z")
    (top / "a.py").write_text("committed_in_session = 2\nuncommitted = 3\n", encoding="utf-8")
    (top / "b.py").write_text("brand_new = 4\n", encoding="utf-8")
    (top / ".env").write_text("TOKEN=do-not-copy\n", encoding="utf-8")
    (top / "other.py").write_text("somebody_else = 5\n", encoding="utf-8")
    text = held(asked(["a.py", "b.py", ".env"]))
    for want in ("the session's commit", "a.py |", "-old = 1", "+committed_in_session = 2", "+uncommitted = 3", "+brand_new = 4"):
        bad += [f"package lacks {want!r}"] * (want not in text)
    for never in ("do-not-copy", "somebody_else", "before the session"):
        bad += [f"package holds {never!r}"] * (never in text)
    kit.git(top, "add", "a.py", "b.py")
    kit.git(top, "commit", "-q", "--no-verify", "-m", "rest", given=date("2030-01-03T01:00:00Z"))
    bad += ["committed work is missing from the package"] * ("+brand_new = 4" not in held(asked(["a.py", "b.py"])))
    empty = asked(["a.py"], "2031-01-01T00:00:00Z")
    bad += ["an empty package was named"] * ("Review package:" in empty or "git diff" not in empty)
    (top / "c.py").write_text("x = 1\n" * 40_000, encoding="utf-8")
    long = held(asked(["c.py"]))
    bad += ["a huge diff was not cut, or the cut not told"] * (len(long) > PACK_MAX + 200 or "CUT" not in long)
    return bad


if __name__ == "__main__":
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else kit.run(reply)
