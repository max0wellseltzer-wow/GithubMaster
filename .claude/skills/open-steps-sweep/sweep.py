"""open-steps-sweep: never let the user be the one who remembers what is left.

Reads the session transcript itself (never memory): every message the user typed or sent mid-turn, plus the
assistant's own open promises (promise-ledger), and turns them into a checklist where a line is done only with
evidence. `check` exits 1 while anything is open, so "done" is a fact, not a feeling.

    python sweep.py find                                   # the newest transcript of the project you are in
    python sweep.py asks [TRANSCRIPT] [--last N] [--since ISO] [--grep WORD]   # the user's own words, newest last
    python sweep.py promises [TRANSCRIPT]                  # the assistant's promises with no evidence yet
    python sweep.py write OUT.md [TRANSCRIPT] [--last N] [--since ISO]        # a checklist: one line per ask + promise
    python sweep.py check OUT.md                           # exit 1 while a line is open or ticked without evidence
    python sweep.py --selftest

A checklist line is `- [ ] <text>`; it is done as `- [x] <text> -- evidence: <commit, file, output line>` or set
aside as `- [~] <text> -- waits on: <who/what>` (only for things the user must do or decide).
"""
from __future__ import annotations

import json
import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
PROJECTS = Path.home() / ".claude" / "projects"
NOT_USER = ("<", "[Request interrupted", "This session is being continued", "Base directory for this skill",
            "Another Claude session sent", "Traceback")


def project_dir(cwd: Path | None = None) -> Path:
    """Claude Code keeps a project's transcripts under ~/.claude/projects/<cwd with : \\ / replaced by ->."""
    cwd = (cwd or Path.cwd()).resolve()
    return PROJECTS / re.sub(r"[:\\/]", "-", str(cwd))


def find(cwd: Path | None = None) -> Path | None:
    d = project_dir(cwd)
    files = sorted(d.glob("*.jsonl"), key=lambda p: p.stat().st_mtime) if d.is_dir() else []
    return files[-1] if files else None


def asks(transcript: Path) -> list[dict]:
    """The user's own messages, in order: typed turns and mid-turn (queued_command) messages. Skips tool results,
    harness wrappers, agent hand-backs, task notifications, skill loads and compaction summaries."""
    out = []
    for ln in transcript.open(encoding="utf-8", errors="replace"):
        try:
            r = json.loads(ln)
        except ValueError:
            continue
        if r.get("isSidechain") or r.get("isCompactSummary"):
            continue
        texts, mid = [], False
        if r.get("type") == "user":
            c = (r.get("message") or {}).get("content")
            if isinstance(c, str):
                texts.append(c)
            elif isinstance(c, list):
                texts += [x.get("text", "") for x in c if isinstance(x, dict) and x.get("type") == "text"]
        a = r.get("attachment") or {}
        if a.get("type") == "queued_command" and isinstance(a.get("prompt"), str):
            texts.append(a["prompt"])
            mid = True
        for t in texts:
            s = t.strip()
            if s and not s.startswith(NOT_USER) and "agent-message" not in s[:200] and "task-notification" not in s[:200]:
                out.append({"t": (r.get("timestamp") or "")[:16], "mid": mid, "text": s})
    return out


def promises(transcript: Path) -> list[dict] | None:
    """Open promises (NO EVIDENCE) from promise-ledger; None when nothing was checked: that skill is not beside this
    one, or its answer cannot be read."""
    pl = HERE.parent / "promise-ledger" / "promise_ledger.py"
    if not pl.is_file():
        return None
    r = subprocess.run([sys.executable, str(pl), "ledger", str(transcript), "--json"], capture_output=True, text=True,
                       encoding="utf-8", errors="replace")
    try:
        rows = json.loads(r.stdout).get("rows", [])
    except ValueError:
        return None
    return [x for x in rows if str(x.get("verdict", "")).upper().startswith("NO EVIDENCE")]


def select(items: list[dict], last: int | None, since: str | None, grep: str | None = None) -> list[dict]:
    if since:
        items = [x for x in items if x["t"] >= since]
    if grep:
        items = [x for x in items if grep.lower() in x["text"].lower()]
    return items[-last:] if last else items


def write(out: Path, ask_rows: list[dict], open_promises: list[dict] | None) -> int:
    L = ["# Open steps (written by open-steps-sweep from the transcript; tick only with evidence)", ""]
    L.append("## What the user asked (their own words, oldest first)")
    for x in ask_rows:
        one = re.sub(r"\s+", " ", x["text"])[:400]
        L.append(f"- [ ] ({x['t']}{', mid-turn' if x['mid'] else ''}) {one}")
    L += ["", "## What I promised and have not shown done (promise-ledger: NO EVIDENCE)"]
    for p in open_promises or []:
        txt = re.sub(r"\s+", " ", str(p.get("promise") or p.get("text") or p))[:300]
        txt += f" (transcript line {p['line']})" if p.get("line") else ""
        L.append(f"- [ ] {txt}")
    if not open_promises:
        L.append("- (none open)" if open_promises is not None else "- (NOT CHECKED: promise-ledger is not here)")
    L += ["", "Mark: `- [x] ... -- evidence: <sha / file / output line>`; `- [~] ... -- waits on: <who>`."]
    out.write_text("\n".join(L) + "\n", encoding="utf-8")
    return len(ask_rows) + len(open_promises or [])


def check(path: Path) -> tuple[list[str], list[str], list[str]]:
    """(open lines, ticked-without-evidence lines, waiting lines)."""
    op, noev, wait = [], [], []
    for ln in path.read_text(encoding="utf-8").splitlines():
        s = ln.strip()
        if s.startswith("- [ ]"):
            op.append(s)
        elif s.startswith("- [x]") and not re.search(r"--\s*evidence:\s*\S", s):
            noev.append(s)
        elif s.startswith("- [~]"):
            (wait if re.search(r"--\s*waits on:\s*\S", s) else noev).append(s)
    return op, noev, wait


def _selftest() -> bool:
    import tempfile
    ok = []
    with tempfile.TemporaryDirectory() as td:
        t = Path(td) / "s.jsonl"
        rows = [{"type": "user", "timestamp": "2026-10-18T10:00:00", "message": {"content": "build the thing"}},
                {"type": "user", "timestamp": "2026-10-18T10:01:00", "message": {"content": [{"type": "tool_result"}]}},
                {"type": "attachment", "timestamp": "2026-10-18T10:02:00",
                 "attachment": {"type": "queued_command", "prompt": "also test it"}},
                {"type": "user", "timestamp": "2026-10-18T10:03:00", "message": {"content": "<system-reminder>x</system-reminder>"}},
                {"type": "user", "timestamp": "2026-10-18T10:04:00", "isCompactSummary": True,
                 "message": {"content": "This session is being continued"}},
                {"type": "attachment", "attachment": {"type": "queued_command",
                                                      "prompt": "Another Claude session sent a message: hi"}}]
        t.write_text("\n".join(json.dumps(r) for r in rows) + "\nnot json\n", encoding="utf-8")
        a = asks(t)
        ok.append([x["text"] for x in a] == ["build the thing", "also test it"] and a[1]["mid"])
        ok.append([x["text"] for x in select(a, 1, None)] == ["also test it"]
                  and [x["text"] for x in select(a, None, "2026-10-18T10:02")] == ["also test it"])
        f = Path(td) / "o.md"
        ok.append(write(f, a, []) == 2 and f.read_text(encoding="utf-8").count("- [ ]") == 2)
        ok.append(write(f, a, promises(t)) == 2 and "none open" not in f.read_text(encoding="utf-8")
                  if not (HERE.parent / "promise-ledger").is_dir() else True)       # no checker here: not "none open"
        f.write_text("- [x] a -- evidence: abc123\n- [x] b\n- [~] c -- waits on: Max\n- [ ] d\n- [~] e\n", encoding="utf-8")
        op, noev, wait = check(f)
        ok.append(len(op) == 1 and len(noev) == 2 and len(wait) == 1)
        ok.append(re.sub(r"[:\\/]", "-", "X:\\Work\\proj") == "X--Work-proj")    # the projects-folder naming rule
    print(f"SELFTEST {'PASS' if all(ok) else 'FAIL'} {sum(ok)}/{len(ok)}")
    return all(ok)


def _opt(argv, flag, default=None):
    return argv[argv.index(flag) + 1] if flag in argv and argv.index(flag) + 1 < len(argv) else default


def main(argv: list[str]) -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    if not argv or argv[0] in ("-h", "--help"):
        print(__doc__)
        return 0
    if argv[0] == "--selftest":
        return 0 if _selftest() else 1
    pos = [a for i, a in enumerate(argv) if not a.startswith("--") and (i == 0 or argv[i - 1] not in
                                                                           ("--last", "--since", "--grep"))]
    cmd = pos[0]
    last = int(_opt(argv, "--last")) if _opt(argv, "--last") else None
    since, grep = _opt(argv, "--since"), _opt(argv, "--grep")

    def transcript(i: int) -> Path | None:
        return Path(pos[i]) if len(pos) > i else find()

    if cmd == "find":
        f = find()
        print(f or f"NO_TRANSCRIPT under {project_dir()}")
        return 0 if f else 2
    if cmd == "check" and len(pos) > 1:
        op, noev, wait = check(Path(pos[1]))
        for s in op:
            print("OPEN       ", s[:200])
        for s in noev:
            print("NO_EVIDENCE", s[:200])
        for s in wait:
            print("WAITS      ", s[:200])
        print(f"CHECK {'DONE' if not op and not noev else 'NOT_DONE'}: {len(op)} open, {len(noev)} without evidence, "
              f"{len(wait)} waiting on someone else")
        return 0 if not op and not noev else 1
    if cmd == "write" and len(pos) > 1:
        t = transcript(2)
        if not t or not t.is_file():
            print("NO_TRANSCRIPT")
            return 2
        n = write(Path(pos[1]), select(asks(t), last, since), promises(t))
        print(f"WROTE {pos[1]}: {n} lines from {t.name}; now tick each with evidence, then `sweep.py check {pos[1]}`")
        return 0
    if cmd in ("asks", "promises"):
        t = transcript(1)
        if not t or not t.is_file():
            print("NO_TRANSCRIPT")
            return 2
        if cmd == "asks":
            rows = select(asks(t), last, since, grep)
            for x in rows:
                print(f"{x['t']} {'(mid) ' if x['mid'] else ''}| {re.sub(chr(10), ' ', x['text'])[:600]}")
            print(f"ASKS {len(rows)} from {t.name}")
        else:
            rows = promises(t)
            if rows is None:
                print("PROMISES NOT CHECKED: promise-ledger is not here, or gave no answer")
                return 2
            for p in rows:
                print("-", re.sub(r"\s+", " ", str(p.get("promise") or p.get("text") or p))[:300],
                      f"(line {p.get('line')})")
            print(f"OPEN_PROMISES {len(rows)}")
        return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
