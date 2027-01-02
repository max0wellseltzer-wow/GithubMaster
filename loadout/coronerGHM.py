"""coronerGHM, GithubMaster's coroner (GHM marks a tool that lives in GithubMaster). At the start of a NEW session
it performs an autopsy on the previous session in this folder and names the cause of death, if it died badly, so
the new session picks up where it fell. It reads only: it changes nothing but its own told-once memory.

    python <GithubMaster>/loadout/coronerGHM.py <repo> [--session <id>]   every cause for the newest (or named)
                                                                          transcript, or "died peacefully"
    python <GithubMaster>/loadout/coronerGHM.py --start                   for a SessionStart hook: event JSON on
                                                                          stdin; acts on source "startup" only;
                                                                          silent when nothing to say, never exit 1
    python <GithubMaster>/loadout/coronerGHM.py --selftest

The previous session is the newest transcript in usageGHM.project_dirs(repo) that is not the event's session_id.
Causes (each line reads `<cause>  <what>  needle: <next step>`):
  cut          a tool_use anywhere with no tool_result: killed mid-action. Each is looked up on disk by the piece
               coroner.settle (took effect, not on disk, cannot tell); the newest 5 are listed
  limit        the last messages hold a usage/rate limit or API error
  failing      the last 3 tool results were all errors
  unanswered   the final assistant text ends with a question that got no reply
  orphaned     Edit/Write calls on files git still shows modified or untracked, and no `git commit` after the last edit
A session that ended cleanly (last message assistant text, no error, no question; "Anything else?" is none) gets no
lines, and --start says nothing while another Claude Code runs in this folder: the newest transcript may be its own.
Told once per dead session id (coroner-told.json in the git common dir).
Not repeated here: commits that arrived since the last session (watch_since) and handoffs written before the cache
goes cold (idle_handoff). This names how the last session ENDED, which neither says.
"""

from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import usageGHM  # noqa: E402
sys.path.insert(0, str(Path(__file__).parent / "checks" / "coroner" / "coroner.settle"))
import settle  # noqa: E402

TOLD = "coroner-told.json"      # in the repository's shared git folder
LIMIT = re.compile(r"usage limit|rate limit|hit your [\w -]{1,30}limit\b|overloaded|API Error|credit balance", re.I)
FRESH = 5 * 60                  # seconds
# a reply that closes with one of these asks nothing: "Done. Anything else?" is a clean end
COURTESY = re.compile(r"\b(?:any(?:thing)? (?:else|more|other)|any questions|how else can I|can I help|what(?:'s| is| would you like) next|does (?:that|this) "
                      r"(?:help|work|make sense|look (?:right|good|ok))|sounds? good)\b", re.I)
EDITS = {"Edit", "Write", "MultiEdit", "NotebookEdit"}


def git(repo: Path, *args: str) -> tuple[str, int]:
    try:
        run = subprocess.run(["git", *args], cwd=repo, capture_output=True, text=True, encoding="utf-8",
                             errors="replace", timeout=20)
        return run.stdout.strip("\n"), run.returncode
    except (OSError, subprocess.SubprocessError):
        return "", 1


def common(repo: Path) -> Path | None:
    out, code = git(repo, "rev-parse", "--path-format=absolute", "--git-common-dir")
    return Path(out.strip()) if code == 0 and out.strip() else None


def real(path: Path) -> str:
    """The path as this system resolves it, the way git names the checkout: a transcript can name a file through a
    link (macOS: /var is /private/var) or a Windows short name (RUNNER~1), and then no dirty file matched it. A name
    on another machine's share is left as written: asking about it would be a network request."""
    if str(path).startswith(("\\\\", "//")):
        return path.as_posix()
    try:
        return path.resolve().as_posix()
    except (OSError, ValueError, RuntimeError):
        return path.as_posix()


def one(text: str, n: int) -> str:
    text = " ".join(str(text).split())
    return text if len(text) <= n else text[: n - 1] + "…"


def parts(item: dict) -> list[dict]:
    content = (item.get("message") or {}).get("content")
    if isinstance(content, str):
        return [{"type": "text", "text": content}]
    return [p for p in content if isinstance(p, dict)] if isinstance(content, list) else []


def said_in(item: dict) -> str:
    return "".join(p.get("text", "") for p in parts(item) if p.get("type") == "text")


def last_request(msgs: list[dict]) -> str:
    for item in reversed(msgs):
        if item["type"] == "user" and not item.get("isMeta") and not item.get("isCompactSummary") and not any(p.get("type") == "tool_result" for p in parts(item)):
            text = said_in(item).strip()
            if text and not text.startswith("<"):
                return text
    return ""


def ended(lines: list[dict]) -> str:
    for item in reversed(lines):
        try:
            return datetime.fromisoformat(str(item["timestamp"]).replace("Z", "+00:00")).astimezone().strftime("%Y-%m-%d %H:%M")
        except (KeyError, ValueError):
            continue
    return "unknown time"


def autopsy(path: Path, repo: Path) -> list[str]:
    """Every cause of death shown by one transcript, one line each; [] when the session ended cleanly."""
    lines, _ = usageGHM.read_jsonl(Path(path))
    msgs = [i for i in lines if i.get("type") in ("user", "assistant") and not i.get("isSidechain")]
    if not msgs:
        return []
    last = msgs[-1]
    found = []
    results = []                                # (is_error, text)
    for item in msgs:
        for p in parts(item):
            if p.get("type") == "tool_result":
                results.append((bool(p.get("is_error")), usageGHM.message_text(p.get("content", ""))))
    for call in settle.pending(msgs)[-settle.SHOWN:]:       # not only the last message's: parallel calls are a line each
        found.append(f"cut          no result seen: {settle.line(call, Path(repo))}  "
                     "needle: do not redo what took effect")
    for item in msgs[-3:]:
        if item.get("isApiErrorMessage") or (item["type"] == "assistant" and len(said_in(item)) < 600 and LIMIT.search(said_in(item))):
            found.append(f"limit        the session hit a limit or API error: {one(said_in(item), 60)}  "
                         f"needle: the work resumes from the last user request: \"{one(last_request(msgs), 100)}\"")
            break
    if len(results) >= 3 and all(r[0] for r in results[-3:]):
        first = (results[-1][1].strip().splitlines() or [""])[0]
        found.append(f"failing      the last 3 tool results were all errors, the last: \"{one(first, 100)}\"  "
                     "needle: change approach, do not retry the same call")
    asking = last["type"] == "assistant" and not any(p.get("type") == "tool_use" for p in parts(last))
    if asking:
        text = said_in(last).strip()
        q = re.split(r"(?<=[.!?:])\s+|\n+", text)[-1]
        if text.endswith("?") and not COURTESY.search(q):
            found.append(f"unanswered   the last turn ended asking: \"{one(q, 120)}\"  needle: answer it or ask the owner")
    if asking and not found:
        return []                               # ended cleanly
    edit_at, files = -1, []
    for n, item in enumerate(msgs):
        for p in parts(item):
            if p.get("type") == "tool_use" and p.get("name") in EDITS and isinstance(p.get("input"), dict):
                target = p["input"].get("file_path") or p["input"].get("notebook_path")
                if target:
                    edit_at = n
                    files.append(str(target))
    committed = edit_at >= 0 and any(
        p.get("type") == "tool_use" and p.get("name") == "Bash" and "git commit" in str((p.get("input") or {}).get("command", ""))
        for item in msgs[edit_at + 1:] for p in parts(item))
    if files and not committed:
        top = Path(git(repo, "rev-parse", "--show-toplevel")[0] or repo).resolve()
        dirty = []
        rows = iter(git(repo, "status", "--porcelain", "-z")[0].split("\0"))     # -z: without it a name with a space or an accent comes quoted
        for row in rows:
            name = row[3:]
            if "R" in row[:2] or "C" in row[:2]:
                next(rows, "")                           # the name it had before
            if not name:
                continue
            # as_posix() drops the "/" git puts after an untracked folder; keep it so the prefix match below works
            dirty.append((top / name).as_posix() + ("/" if name.endswith("/") else ""))
        hit = []
        for f in dict.fromkeys(files):
            full = real(Path(f) if Path(f).is_absolute() else top / f)
            if any(full == d or (d.endswith("/") and full.startswith(d)) for d in dirty):
                hit.append(full[len(top.as_posix()) + 1:] if full.startswith(top.as_posix() + "/") else full)
        if hit:
            more = f" +{len(hit) - 3} more" if len(hit) > 3 else ""
            found.append(f"orphaned     edited and left uncommitted: {', '.join(hit[:3])}{more}  "
                         "needle: `git diff --stat`, then commit or discard")
    return found


def previous(repo: Path, skip: str = "", session: str = "") -> Path | None:
    paths = [p for d in usageGHM.project_dirs(repo) for p in d.glob("*.jsonl")]
    paths = [p for p in paths if p.stem.startswith(session)] if session else [p for p in paths if p.stem != skip]
    return max(paths, key=lambda p: p.stat().st_mtime, default=None)


def processes() -> dict:
    """pid -> (parent pid, name, working folder) from /proc; {} where there is none (macOS, Windows)."""
    table = {}
    for entry in Path("/proc").iterdir() if Path("/proc").is_dir() else []:
        try:
            if entry.name.isdigit():
                name, rest = (entry / "stat").read_text(encoding="utf-8", errors="replace").split("(", 1)[1].rsplit(")", 1)
                if rest.split()[0] != "Z":
                    words = (entry / "cmdline").read_bytes().decode("utf-8", "replace").split("\0")[:2]
                    claude = name == "claude" or any(w.rsplit("/", 1)[-1] == "claude" or "/claude-code/" in w for w in words)
                    table[int(entry.name)] = (int(rest.split()[1]), "claude" if claude else name, os.readlink(entry / "cwd") if claude else "")
        except (OSError, IndexError, ValueError):       # ended meanwhile, or another user's
            continue
    return table


def living(repo: Path, table: dict, me: int) -> bool | None:
    """Whether another Claude Code runs in this checkout now, beside the one this hook (`me`) runs under. None: no table."""
    if not table:
        return None

    def above(pid: int) -> list:
        chain = []
        while pid in table and pid not in chain:
            chain.append(pid)
            pid = table[pid][0]
        return chain
    mine = above(me)
    own = next((pid for pid in mine if table[pid][1] == "claude"), None)       # this session's; one it started is its own too
    inside = lambda folder: folder == str(repo) or folder.startswith(str(repo) + os.sep)  # noqa: E731
    return any(name == "claude" and inside(folder) and pid not in mine and own not in above(pid)
               for pid, (_, name, folder) in table.items())


def over(path: Path, alive: bool | None, now: float) -> bool:
    """Whether the session of this transcript has ended. While another Claude runs in the folder its record cannot be
    told from a dead one's, so nothing is said of the newest; where processes cannot be read, one written in the last
    FRESH seconds may be alive."""
    return not alive if alive is not None else now - path.stat().st_mtime > FRESH


def header(path: Path) -> str:
    lines, _ = usageGHM.read_jsonl(path)
    return f"coronerGHM: THE LAST SESSION HERE ({path.stem[:8]}, ended {ended(lines)}) DIED OF:"


def report(path: Path, repo: Path, found: list[str]) -> str:
    """The start's words: only for a session not told before; the id is then remembered."""
    keep = common(repo)
    try:
        told = json.loads((keep / TOLD).read_text(encoding="utf-8")) if keep else []
    except (OSError, ValueError):
        told = []
    told = told if isinstance(told, list) else []
    if not found or path.stem in told:
        return ""
    if keep:
        try:
            (keep / (TOLD + ".tmp")).write_text(json.dumps(told[-200:] + [path.stem]), encoding="utf-8")
            os.replace(keep / (TOLD + ".tmp"), keep / TOLD)
        except OSError:
            pass
    return "\n".join([header(path)] + ["  " + line for line in found])


def start() -> int:
    try:
        event = {} if sys.stdin.isatty() else json.load(sys.stdin)
    except (ValueError, OSError):
        event = {}
    event = event if isinstance(event, dict) else {}
    try:
        if event.get("source") == "startup":
            at = Path(event.get("cwd") or os.getcwd())
            repo = Path(git(at, "rev-parse", "--show-toplevel")[0] or at).resolve()
            path = previous(repo, skip=str(event.get("session_id") or ""))
            dead = path and over(path, living(repo, processes(), os.getpid()), time.time())
            said = report(path, repo, autopsy(path, repo)) if dead else ""
            if said:
                print(said)
    except Exception:                           # never stops a session from starting
        pass
    return 0


def selftest() -> int:
    import shutil
    import tempfile
    cases = []

    def line(role, content, **extra):
        return {"type": role, "timestamp": "2026-12-01T10:00:00Z", "message": {"role": role, "content": content}, **extra}

    def use(i, name, **inp):
        return line("assistant", [{"type": "tool_use", "id": i, "name": name, "input": inp}])

    def res(i, text="ok", err=False):
        return line("user", [{"type": "tool_result", "tool_use_id": i, "content": text, "is_error": err}])

    def say(text):
        return line("assistant", [{"type": "text", "text": text}])

    def write(path, rows):
        path.write_text("\n".join(json.dumps(r) for r in rows), encoding="utf-8")
        return path

    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        t = Path(tmp)
        repo = t / "repo"
        repo.mkdir()
        git(repo, "init", "-q", "-b", "main")
        ask = line("user", "please fix the parser")
        names = lambda rows: [x.split()[0] for x in autopsy(write(t / "s.jsonl", [ask] + rows), repo)]
        cases.append(("clean end is silent", names([say("Done.")]) == []))
        cases.append(("empty transcript is silent", autopsy(write(t / "e.jsonl", []), repo) == []))
        cut = autopsy(write(t / "c.jsonl", [ask, use("a", "Bash", command="rm -rf build")]), repo)
        cases.append(("cut names the tool and target", len(cut) == 1 and cut[0].startswith("cut") and "rm -rf build" in cut[0]))
        cases.append(("answered tool_use is not cut", names([use("a", "Bash", command="ls"), res("a"), say("ok")]) == []))
        got = autopsy(write(t / "c2.jsonl", [ask, use("a", "Bash", command="./deploy.sh prod"), use("b", "Bash", command="ls"), res("b")]), repo)
        cases.append(("an unanswered call before an answered one is cut too", len(got) == 1 and "deploy.sh" in got[0]))
        got = autopsy(write(t / "c3.jsonl", [ask, use("a", "Write", file_path="p.py", content="1"), use("b", "Read", file_path="q.py")]), repo)
        cases.append(("each of two parallel calls is named", len(got) == 2 and "p.py" in got[0] and "q.py" in got[1]))
        cases.append(("a cut call says what the disk shows", len(got) == 2 and "on disk: not on disk" in got[0]
                      and "on disk: changes nothing" in got[1]))
        lim = autopsy(write(t / "l.jsonl", [ask, say("You have hit your usage limit")]), repo)
        cases.append(("limit quotes the last request", len(lim) == 1 and lim[0].startswith("limit") and "fix the parser" in lim[0]))
        for said in ("You've hit your session limit \u00b7 resets 9:50am (UTC)", "You\u2019ve hit your weekly limit", "You've hit your Fable limit, resets 2pm"):
            cases.append((f"limit: {said}", names([say(said)]) == ["limit"]))
        cases.append(("a limit in the code is no plan limit", names([say("The list now stops when you hit the page limit.")]) == []))
        lim = autopsy(write(t / "l2.jsonl", [ask, line("user", "This session is being continued", isCompactSummary=True),
                                             say("You have hit your usage limit")]), repo)
        cases.append(("a compaction summary is not the last request", len(lim) == 1 and "fix the parser" in lim[0]))
        cases.append(("api error flag is a limit", names([line("assistant", [{"type": "text", "text": "x"}], isApiErrorMessage=True)]) == ["limit"]))
        fail = [x for i in "abc" for x in (use(i, "Bash", command=i), res(i, "boom\nmore", True))]
        got = autopsy(write(t / "f.jsonl", [ask] + fail), repo)
        cases.append(("three errors are failing", len(got) == 1 and got[0].startswith("failing") and "boom" in got[0] and "more" not in got[0]))
        mixed = [x for i, e in zip("abc", (True, False, True)) for x in (use(i, "Bash", command=i), res(i, "x", e))]
        cases.append(("mixed results are not failing", names(mixed + [say("done")]) == []))
        got = autopsy(write(t / "u.jsonl", [ask, say("I changed it. Which file do you want?")]), repo)
        cases.append(("question is unanswered", len(got) == 1 and got[0].startswith("unanswered") and "Which file" in got[0]))
        for polite in ("Done. Anything else you want?", "All 12 tests pass.\n\nIs there anything else I can help with?", "Fixed. Does that work for you?"):
            cases.append((f"a closing courtesy is no question: {polite!r}", names([say(polite)]) == []))
        cases.append(("a real question still counts", names([say("Shall I drop the old table?")]) == ["unanswered"]
                      and names([say("Is this OK to delete?")]) == ["unanswered"]))
        f = repo / "p.py"
        f.write_text("x")
        edit = [use("e", "Write", file_path=str(f)), res("e")]
        cases.append(("edits left dirty are orphaned", names(edit + [use("z", "Bash", command="ls")]) == ["cut", "orphaned"]))
        try:                                             # the same file named through a link to the repo, as macOS names /var
            (t / "link").symlink_to(repo, target_is_directory=True)
            linked = [use("e", "Write", file_path=str(t / "link" / "p.py")), res("e")]
            cases.append(("an edit named through a link is the same file", names(linked + [use("z", "Bash", command="ls")]) == ["cut", "orphaned"]))
        except OSError:                                  # Windows without the right to make links: its short names are the same case
            pass
        odd = repo / ("caf\u00e9 notes.md" if sys.getfilesystemencoding() == "utf-8" else "two words.md")     # an ASCII locale has no such name
        odd.write_text("x", encoding="utf-8")
        spaced = [use("e", "Write", file_path=str(odd)), res("e"), use("z", "Bash", command="ls")]
        cases.append(("a dirty name that git would quote is orphaned", names(spaced) == ["cut", "orphaned"]))
        odd.unlink()
        cases.append(("a clean end ignores dirty files", names(edit + [say("done")]) == []))
        commit = [use("g", "Bash", command="git commit -m x"), res("g")]
        cases.append(("a commit after the edit clears orphaned", names(edit + commit + [use("z", "Bash", command="ls")]) == ["cut"]))
        f.unlink()
        (repo / "new").mkdir()
        (repo / "new" / "q.py").write_text("x")
        inner = [use("n", "Write", file_path=str(repo / "new" / "q.py")), res("n")]
        cases.append(("an edit inside a new untracked folder is orphaned",
                      names(inner + [use("z", "Bash", command="ls")]) == ["cut", "orphaned"]))
        shutil.rmtree(repo / "new")
        cases.append(("edited files no longer dirty are not orphaned", names(edit + [use("z", "Bash", command="ls")]) == ["cut"]))
        dead = write(t / "dead.jsonl", [ask, use("a", "Bash", command="make")])
        found = autopsy(dead, repo)
        first, second = report(dead, repo, found), report(dead, repo, found)
        cases.append(("told once per session id", first.startswith("coronerGHM: THE LAST SESSION HERE (dead, ended") and second == ""))
        cases.append(("a peaceful session reports nothing", report(t / "s.jsonl", repo, []) == ""))
        os.environ["CLAUDE_CONFIG_DIR"] = str(t / "cfg")
        pd = t / "cfg" / "projects" / re.sub(r"[^A-Za-z0-9]", "-", str(repo.resolve()))
        pd.mkdir(parents=True)
        for name, when in (("aaaa1111", 2_000), ("bbbb2222", 3_000)):
            (pd / f"{name}.jsonl").write_text(dead.read_text())
            os.utime(pd / f"{name}.jsonl", (when, when))
        cases.append(("the current session is skipped", previous(repo, skip="bbbb2222").stem == "aaaa1111"))
        cases.append(("a named session is found", previous(repo, session="aaaa").stem == "aaaa1111"))
        table = {1: (0, "init", ""), 10: (1, "claude", str(repo)), 11: (10, "sh", str(repo)), 20: (1, "claude", str(repo)), 21: (20, "python3", str(repo))}
        cases.append(("another Claude running in this folder is seen", living(repo, table, 11) is True))
        cases.append(("this session's own Claude is not another one", living(repo, {k: v for k, v in table.items() if k < 20}, 11) is False))
        cases.append(("a Claude in another folder does not count", living(repo, {**table, 20: (1, "claude", str(t))}, 11) is False))
        cases.append(("a helper Claude this session started is its own", living(repo, {**table, 20: (11, "claude", str(repo))}, 11) is False))
        cases.append(("no process table is no answer", living(repo, {}, 11) is None))
        now = time.time()
        cases.append(("a session that is still working is not dead", not over(pd / "bbbb2222.jsonl", True, now)))
        cases.append(("one killed a second ago is, when no other Claude runs here", over(pd / "bbbb2222.jsonl", False, 3_001)))
        cases.append(("with no process table, a record written just now may be alive", not over(pd / "bbbb2222.jsonl", None, 3_060)))
        cases.append(("with no process table, an old record is over", over(pd / "bbbb2222.jsonl", None, now)))
        def hook(source):
            return subprocess.run([sys.executable, "-B", str(Path(__file__).resolve()), "--start"], capture_output=True,
                                  text=True, input=json.dumps({"cwd": str(repo), "source": source, "session_id": "bbbb2222"}),
                                  timeout=120)
        resumed, started = hook("resume"), hook("startup")
        cases.append(("the SessionStart hook prints the last session's death at startup, not on resume",
                      resumed.stdout == "" and started.returncode == 0 and "THE LAST SESSION HERE (aaaa1111" in started.stdout))
    problems = [label for label, held in cases if not held]
    for p in problems:
        print("  " + p, file=sys.stderr)
    print("CORONER " + ("FAILED" if problems else f"OK ({len(cases)} cases)"))
    return 1 if problems else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    if "--selftest" in sys.argv:
        sys.exit(selftest())
    if "--start" in sys.argv:
        sys.exit(start())
    argv = sys.argv[1:]
    sid = argv[argv.index("--session") + 1] if "--session" in argv and argv.index("--session") + 1 < len(argv) else ""
    args = [a for a in argv if not a.startswith("--") and a != sid]
    if not args:
        print(__doc__)
        sys.exit(0)
    folder = Path(args[0]).resolve()
    path = previous(folder, session=sid)
    if not path:
        print(f"{folder}: no transcript found")
    else:
        found = autopsy(path, folder)
        print(header(path) if found else f"{path.stem[:8]}: died peacefully")
        print("".join(f"  {x}\n" for x in found), end="")
    sys.exit(0)
