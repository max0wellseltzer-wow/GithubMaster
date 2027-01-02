"""Stop hook: a task ticked `[x]` in a tasks.md, whose named files did not change, is sent back once.

    Stop hook:  python -S -B .claude/hooks/claims_converge.py
    python claims_converge.py --check [repo] [--since REF]    # the same reading, for a person or CI; exit 1 on a false tick
    python claims_converge.py --selftest

claims.files crossed with spec-kit's /speckit.converge (MIT): "completion claims are not evidence", and work no task
asked for is named too. Converge is a prompt a model follows; this reads git and the transcript and costs no tokens.

Judged: tasks newly ticked since the session began (the commit then at HEAD, by the transcript's first timestamp) that
name a file (`src/a.py`) or a folder (`src/models/`). One whose files are all unchanged is a false tick. A file a task
only points at ("see x", "using x") is not what it must change. A task that
opens with run, verify, check, review and the like changes nothing and is not judged, nor is one that names no file.
With a false tick or at least one task ticked, files the session's edit calls wrote that no task names are listed once,
unless the person or the last reply names them. Silent when the session never names tasks.md or none changed, without git or a
transcript, and after it has spoken (stop_hook_active). Writes by shell commands are seen for ticks (git), not for the unasked list.
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)]
if not (HERE / "hookkit.py").is_file() and HERE.parent.name != ".claude":      # beside decides; in GithubMaster the kit's folder
    sys.path += [str(p / "kits") for p in HERE.parents if p.name == "loadout"][:1]
import hookkit as kit  # noqa: E402

TASK = re.compile(r"^[ \t]*[-*] \[([ xX])\][ \t]+(.+?)[ \t]*$", re.M)
NUMBER = re.compile(r"\**(T\d{2,5}|\d+(?:\.\d+)+)\b")
TAGS = re.compile(r"^(?:\**(?:T\d+|\d+(?:\.\d+)+)\**[:.]?\s+|\[[^\]]*\]\s*)+")
LOOKS = re.compile(r"(?:run|verify|check|review|validate|confirm|read|audit|inspect|measure|ensure|test that)\b", re.I)
EXT = r"(?:py|pyi|js|jsx|mjs|ts|tsx|md|txt|json|toml|ya?ml|sh|ps1|html|css|scss|sql|csv|go|rs|java|kt|c|cpp|h|hpp|cs|rb|php|swift)"
PATH = re.compile(rf"(?<![\w./:-])(?:\./)?((?:[\w.-]+/)*[\w-][\w.-]*\.{EXT}\b|(?:[\w.-]+/)+(?![\w.-]))")
PAPERS = re.compile(r"(?:^|/)(?:specs|\.specify|\.claude)/|(?:^|/)(?:tasks\.md|__init__\.py)$|(?:-lock\.json|\.lock)$")
REFERS = re.compile(r"\b(?:see|per|from|using|following|like|as in|defined in|described in)\s+`?$", re.I)    # read, not written
EDITS = ("Edit", "Write", "MultiEdit", "NotebookEdit")


def tasks(text: str) -> list:
    """[(key, ticked, text, named paths)] for each box. The key is the task's number, else its words."""
    out = []
    for mark, body in TASK.findall(text):
        number = NUMBER.match(body)
        out.append((number.group(1) if number else body, mark != " ", body, PATH.findall(body)))
    return out


def covers(path: str, files) -> bool:
    if path.endswith("/"):
        return any(f.startswith(path) or "/" + path in f for f in files)
    return any(f == path or f.endswith("/" + path) for f in files)


def judge(top: Path, base: str, wrote: list, excused: str) -> tuple[list, list, int]:
    """(false ticks, unasked files, tasks newly ticked) between `base` and the working tree."""
    changed = set(kit.git(top, "diff", "--name-only", "--no-renames", base).splitlines())
    changed |= set(kit.git(top, "ls-files", "--others", "--exclude-standard").splitlines())
    false, named, ticked = [], [], 0
    for file in sorted(f for f in changed if f == "tasks.md" or f.endswith("/tasks.md")):
        try:
            now = tasks((top / file).read_text(encoding="utf-8", errors="replace"))
        except OSError:
            continue
        before = {key for key, done, _, _ in tasks(kit.git(top, "show", f"{base}:{file}")) if done}
        named += [path for _, _, _, paths in now for path in paths]
        for key, done, body, paths in now:
            if not done or key in before:
                continue
            ticked += 1
            targets = [m for m in PATH.finditer(body) if not REFERS.search(body[:m.start()])]
            if targets and not LOOKS.match(TAGS.sub("", body)) and not any(covers(path, changed) for path in paths):
                false.append(f"{key if len(key) < 12 else key[:50]} ({', '.join(paths[:3])})")
    unasked = [f for f in dict.fromkeys(wrote) if f in changed and not PAPERS.search(f) and f.rsplit("/", 1)[-1] not in excused
               and not any(covers(path, [f]) for path in named)] if ticked and named else []
    return false, unasked, ticked


def session(lines: list, top: Path) -> tuple[str, list, str]:
    """(when it began, files its edit calls wrote, what the person said and the last reply)."""
    began, wrote, said, last = "", [], [], ""
    for line in lines:
        try:
            row = json.loads(line)
            body = (row.get("message") or {}).get("content")
        except (ValueError, AttributeError):
            continue
        began = began or str(row.get("timestamp") or "")
        if kit.person_row(row):
            said.append(body if isinstance(body, str) else " ".join(str(b.get("text") or "") for b in body if isinstance(b, dict)))
        for part in body if isinstance(body, list) and row.get("type") != "user" else []:
            if not isinstance(part, dict):
                continue
            if part.get("type") == "text":
                last = str(part.get("text") or last)
            elif part.get("type") == "tool_use" and part.get("name") in EDITS:
                given = part.get("input") or {}
                try:
                    wrote.append(Path(str(given.get("file_path") or given.get("notebook_path"))).resolve().relative_to(top.resolve()).as_posix())
                except (ValueError, OSError):
                    pass
    return began, wrote, " ".join(said + [last])


def words(false: list, unasked: list) -> str:
    out = []
    if false:
        out.append(f"Ticked, but none of the files the task names changed: {'; '.join(false[:6])}. Do the work or untick it.")
    if unasked:
        out.append(f"Written this session and named by no task: {', '.join(unasked[:8])}. Say why, add a task, or undo.")
    return " ".join(out)


def reply(ev: dict) -> dict | None:
    if ev.get("stop_hook_active"):
        return None
    try:
        text = Path(str(ev.get("transcript_path"))).read_text(encoding="utf-8", errors="replace")
    except OSError:
        return None
    if "tasks.md" not in text:          # ticking a box reads or writes the list: no git is started for other sessions
        return None
    lines = text.splitlines()
    top = kit.root(ev)
    began, wrote, excused = session(lines, top)
    base = (began and kit.git(top, "rev-list", "-1", f"--before={began}", "HEAD").strip()) or kit.git(top, "rev-parse", "-q", "--verify", "HEAD").strip()
    if not base:
        return None
    false, unasked, _ = judge(top, base, wrote, excused)
    return kit.block("[claims.converge] " + words(false, unasked)) if false or unasked else None


def check(argv: list) -> int:
    since = "HEAD"
    if "--since" in argv:
        at = argv.index("--since")
        since, argv = argv[at + 1], argv[:at] + argv[at + 2:]
    top = kit.root({"cwd": argv[0] if argv else "."})
    if not kit.git(top, "rev-parse", "-q", "--verify", since).strip():
        print(f"claims.converge: {since!r} is no commit here")
        return 2
    changed = kit.git(top, "diff", "--name-only", "--no-renames", since).splitlines()
    false, unasked, ticked = judge(top, since, changed, "")
    print(words(false, unasked) or f"claims.converge: {ticked} newly ticked task(s) since {since}, none false")
    return 1 if false else 0


def selftest() -> int:
    import os
    import time

    top, bad = kit.sandbox(), []
    put = lambda name, text: ((top / name).parent.mkdir(parents=True, exist_ok=True),  # noqa: E731
                              (top / name).write_text(text, encoding="utf-8"))
    boxes = ["T006 Follow the pattern from src/models/user.py", "T001 Create the parser in src/parse.py", "T002 [P] [US1] Add `User` model in src/models/user.py",
             "T003 Run the tests in tests/test_parse.py", "T004 Decide on a name", "T005 Write docs under docs/api/"]
    sheet = lambda *done: "".join(f"- [{'x' if n in done else ' '}] {body}\n" for n, body in enumerate(boxes, 0))  # noqa: E731
    put("specs/1/tasks.md", sheet())
    put("src/models/user.py", "")
    os.environ["GIT_COMMITTER_DATE"] = "2020-01-01T00:00:00Z"
    kit.git(top, "add", "-A")
    kit.git(top, "commit", "-q", "--no-verify", "-m", "plan")
    del os.environ["GIT_COMMITTER_DATE"]
    now = time.strftime("%Y-%m-%dT%H:%M:%S.000Z", time.gmtime(time.time() - 5))
    row = lambda role, content: json.dumps({"type": role, "timestamp": now, "message": {"role": role, "content": content}})  # noqa: E731
    wrote = lambda name: row("assistant", [{"type": "tool_use", "name": "Write", "input": {"file_path": str(top / name)}}])  # noqa: E731
    transcript = top.parent / (top.name + ".jsonl")

    def said(*rows, **extra) -> str:
        transcript.write_text("\n".join([row("user", "do specs/1/tasks.md"), *rows]), encoding="utf-8")
        return str((reply({"transcript_path": str(transcript), "cwd": str(top), **extra}) or {}).get("reason", ""))

    bad += ["nothing ticked, yet it spoke"] * bool(said())
    put("specs/1/tasks.md", sheet(0, 1, 2, 3, 4, 5))
    got = said()
    bad += [f"false ticks not named: {got!r}"] * (not all(key in got for key in ("T001", "T002", "T005")))
    bad += [f"a run task, one naming no file or one only pointing at a file was judged: {got!r}"] * any(k in got for k in ("T003", "T004", "T006"))
    bad += ["spoke twice"] * bool(said(stop_hook_active=True))
    put("src/parse.py", "x = 1\n")
    put("src/models/user.py", "class User: pass\n")
    put("docs/api/index.md", "# api\n")
    bad += ["work done, yet sent back"] * bool(said(wrote("src/parse.py"), wrote("src/models/user.py")))
    put("README.md", "rewritten\n")
    got = said(wrote("src/parse.py"), wrote("README.md"))
    bad += [f"an unasked edit not listed: {got!r}"] * ("README.md" not in got or "parse.py" in got)
    bad += ["an edit the reply explains was listed"] * bool(said(wrote("README.md"), row("assistant", [{"type": "text", "text": "README.md too: it was wrong."}])))
    bad += ["an edit the person asked for was listed"] * bool(said(row("user", "also fix README.md"), wrote("README.md")))
    kit.git(top, "add", "-A")
    kit.git(top, "commit", "-q", "--no-verify", "-m", "work")
    bad += ["work committed during the session was called undone"] * bool(said())
    (top / "src" / "parse.py").unlink()
    kit.git(top, "reset", "-q", "--soft", "HEAD~1")
    kit.git(top, "rm", "-q", "--cached", "src/parse.py")
    got = said()
    bad += [f"a ticked file that is gone passed: {got!r}"] * ("T001" not in got)
    bad += ["no transcript spoke"] * (reply({"cwd": str(top)}) is not None)
    bad += ["--check took a ref that is none"] * (check([str(top), "--since", "nope"]) != 2)
    bad += ["--check passed a false tick"] * (check([str(top)]) != 1)
    transcript.unlink()
    return kit.report("CLAIMS.CONVERGE", bad)


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    if sys.argv[1:2] == ["--check"]:
        sys.exit(check(sys.argv[2:]))
    kit.run(reply)
