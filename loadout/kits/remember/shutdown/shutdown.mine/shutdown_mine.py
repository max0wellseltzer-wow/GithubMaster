"""shutdown.mine: Stop hook that mines the session's own transcript for owed work and blocks once with a list.

    Stop hook:  python -S -B .claude/hooks/shutdown_mine.py --hook
    python shutdown_mine.py --selftest

Why: Max, 2026-12-05: "cause sessions to mine their own session for hints on things they should do before they
close down and are ready to archive". A session says "I'll do X next", lists what waits on the owner, or is refused
a step, and then ends with those lines still true.

What it does at Stop. It reads the end of the session's transcript (the last 2 MB, plus the first user message) and
keeps only the user's and the assistant's own text, never tool output. It looks for three kinds of line:
  owed      promises: "I'll", "next I", "then I will", "still to do", TODO, "left undone", "not yet", "follow-up"
  yours     what the assistant listed for the owner: "YOUR TURN", "Needs your permission", "waiting on you"
  denied    "denied", "refused", "blocked by"
Duplicates are merged. A line is dropped when a LATER line shares its key words and says done / pushed / merged /
fixed. The last 12 stay. Git is read too: uncommitted files and unpushed commits (local only, no network, and no
check for a missing PR). With any finding, the session is sent back ONCE with the list and "settle each: do it, or
say why not / hand it to Max". The set is remembered in the git folder (shutdown-mine.json), so the same set never
blocks twice; a turn already sent back (stop_hook_active) is never blocked. No findings: silent. It writes no cards
(the weekly sweep makes those).
Cost every session: no bytes at start; one Python run per Stop, a tail read of at most 2 MB. Measured: 20 MB
transcript, under 300 ms by construction (tail only); not benched.
Standard library only (checkup's `stdlib` check): it runs as `python -S`. Helpers: loadout/kits/hookkit.py.
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)] + [str(p) for p in HERE.parents if p.name == "kits"][:1]
import hookkit as kit  # noqa: E402

TAIL = 2 * 1024 * 1024
KEEP = 12
STATE = "shutdown-mine.json"
KINDS = {
    "owed": re.compile(r"\b(?:I'll|I will|next,? I|then I(?: will|'ll)?|still to do|TODO|left undone|not yet|follow-?up)\b", re.I),
    "yours": re.compile(r"YOUR TURN|Needs your permission|waiting on you", re.I),
    "denied": re.compile(r"\b(?:denied|refused|blocked by)\b", re.I),
}
DONE = re.compile(r"\b(?:done|pushed|merged|fixed|finished|completed|committed)\b", re.I)
WORD = re.compile(r"[a-z][a-z0-9_.\-/]{3,}", re.I)
STOP = {"will", "that", "this", "then", "next", "have", "with", "from", "still", "over", "also", "need", "needs",
        "done", "pushed", "merged", "fixed", "denied", "refused", "blocked", "permission", "your", "turn", "waiting",
        "follow", "todo", "left", "undone", "not", "yet", "the", "and", "for", "you"}


def transcript_tail(path: str) -> list[dict]:
    """Rows of the transcript's tail (last TAIL bytes) plus its first row that is a user message."""
    try:
        with open(path, "rb") as f:
            f.seek(0, 2)
            size = f.tell()
            head = b""
            if size > TAIL:
                f.seek(0)
                head = f.read(65536)
                f.seek(size - TAIL)
                f.readline()                      # drop the cut line
            else:
                f.seek(0)
            body = f.read()
    except (OSError, TypeError, ValueError):
        return []
    rows = []
    if head:
        for line in head.splitlines()[:-1]:
            row = _json(line)
            if row and row.get("type") == "user":
                rows.append(row)
                break
    rows += [r for r in map(_json, body.splitlines()) if r]
    return rows


def _json(line: bytes) -> dict | None:
    try:
        row = json.loads(line.decode("utf-8", "replace"))
    except ValueError:
        return None
    return row if isinstance(row, dict) else None


def own_text(row: dict) -> str:
    """What the user or the assistant wrote in this row: text parts only, never tool calls or tool results."""
    if row.get("type") not in ("user", "assistant") or row.get("isSidechain"):
        return ""
    content = (row.get("message") or {}).get("content")
    if isinstance(content, list):
        content = "\n".join(p.get("text", "") for p in content if isinstance(p, dict) and p.get("type") == "text")
    if not isinstance(content, str):
        return ""
    return kit.from_person(content) if row["type"] == "user" else content


def keys(line: str) -> set[str]:
    return {w.lower() for w in WORD.findall(line)} - STOP


def mine(rows: list[dict]) -> list[tuple[str, str]]:
    """(kind, line) pairs, deduped, minus lines a later line marks done, the last KEEP."""
    lines: list[tuple[str, str, bool]] = []     # kind, text, from the assistant
    for row in rows:
        mine_row = row.get("type") == "assistant"
        for raw in own_text(row).splitlines():
            line = " ".join(raw.strip(" \t-*>#`|").split())
            if 8 <= len(line) <= 400:
                for kind, rx in KINDS.items():
                    if rx.search(line):
                        lines.append((kind, line, mine_row))
                        break
                else:
                    lines.append(("", line, mine_row))
    found: list[tuple[str, str]] = []
    seen: set[str] = set()
    for at, (kind, line, by_me) in enumerate(lines):
        if not kind or (kind == "owed" and not by_me):
            continue
        ks = keys(line)
        marker = line.lower()
        if marker in seen:
            continue
        later_done = ks and any(DONE.search(t) and len(ks & keys(t)) >= max(1, min(2, len(ks)))
                                for _, t, _ in lines[at + 1:])
        if later_done:
            continue
        seen.add(marker)
        found.append((kind, line[:200]))
    return found[-KEEP:]


def git_notes(top) -> list[str]:
    notes = []
    dirty = [l for l in kit.git(top, "status", "--porcelain").splitlines() if l.strip()]
    if dirty:
        notes.append(f"{len(dirty)} uncommitted file(s): " + ", ".join(l[3:] for l in dirty[:5]))
    ahead = kit.git(top, "rev-list", "--count", "@{u}..HEAD").strip()
    if ahead.isdigit() and int(ahead) > 0:
        notes.append(f"{ahead} unpushed commit(s)")
    return notes


def reply(ev: dict) -> dict | None:
    if ev.get("hook_event_name") != "Stop" or ev.get("stop_hook_active"):
        return None
    top = kit.root(ev)
    found = mine(transcript_tail(str(ev.get("transcript_path") or "")))
    notes = git_notes(top)
    if not found and not notes:
        return None
    sig = sorted(f"{k}:{l}" for k, l in found) + notes
    state = kit.load(top, STATE)
    key = str(ev.get("session_id") or "")
    if state.get(key) == sig:
        return None
    state.pop(key, None)
    state[key] = sig                     # keep other sessions' entries; newest last
    kit.save(top, STATE, dict(list(state.items())[-50:]))
    out = ["Before closing, settle each: do it, or say why not / hand it to Max."]
    out += [f"- [{k}] {l}" for k, l in found]
    out += [f"- git: {n}" for n in notes]
    return kit.block("\n".join(out))


def selftest() -> int:
    import tempfile
    top = kit.sandbox()
    tdir = Path(tempfile.mkdtemp(prefix="mine-"))

    def row(kind, text):
        return {"type": kind, "message": {"content": [{"type": "text", "text": text}]}}

    def tool(text):
        return {"type": "user", "message": {"content": [{"type": "tool_result", "content": text}]}}

    def run(rows, **kw):
        path = tdir / "t.jsonl"
        path.write_text("\n".join(json.dumps(r) for r in rows), encoding="utf-8")
        return reply({"hook_event_name": "Stop", "cwd": str(top), "transcript_path": str(path),
                      "session_id": kw.pop("sid", "s1"), **kw})

    bad = []
    promise = [row("user", "please fix the parser"), row("assistant", "I'll update the changelog for the parser next."),
               tool("TODO in tool output must be ignored refused")]
    got = run(promise)
    bad += ["promise not found"] * (not got or "changelog" not in got.get("reason", ""))
    bad += ["tool output was read"] * bool(got and "tool output" in got.get("reason", ""))
    bad += ["second Stop blocked again"] * (run(promise) is not None)
    run([row("assistant", "I will add the tests next.")], sid="s8")
    bad += ["other session reset state"] * (run(promise) is not None)
    bad += ["blocked a turn already sent back"] * (run(promise, sid="s2", stop_hook_active=True) is not None)
    done = promise[:2] + [row("assistant", "The changelog update for the parser is done and pushed.")]
    bad += ["done promise kept"] * (run(done, sid="s3") is not None)
    got = run([row("assistant", "The push was denied by the remote, so release notes wait.")], sid="s4")
    bad += ["denial not found"] * (not got or "denied" not in got.get("reason", ""))
    got = run([row("assistant", "YOUR TURN: approve the deploy key.")], sid="s5")
    bad += ["owner item not found"] * (not got or "YOUR TURN" not in got.get("reason", ""))
    bad += ["quiet session spoke"] * (run([row("assistant", "All good.")], sid="s6") is not None)
    (top / "x.txt").write_text("x", encoding="utf-8")
    got = run([row("assistant", "All good.")], sid="s7")
    bad += ["uncommitted not noted"] * (not got or "uncommitted" not in got.get("reason", ""))
    parts = {"type": "assistant", "message": {"content": ["loose text", {"type": "tool_use", "name": "x"}, {"type": "text", "text": "hi"}]}}
    bad += ["own_text kept more than the text parts"] * (own_text(parts) != "hi")
    far, work = kit.sandbox(), kit.sandbox()
    kit.git(work, "init", "-q", "--bare", str(far / "remote.git"))
    kit.git(work, "remote", "add", "origin", str(far / "remote.git"))
    kit.git(work, "push", "-q", "-u", "origin", "HEAD")
    bad += ["a pushed repo had notes"] * (git_notes(work) != [])
    (work / "n.txt").write_text("n\n", encoding="utf-8")
    kit.git(work, "add", "n.txt")
    kit.git(work, "commit", "-q", "--no-verify", "-m", "ahead")
    bad += [f"one unpushed commit was not named: {git_notes(work)}"] * (git_notes(work) != ["1 unpushed commit(s)"])
    long = far / "long.jsonl"
    first = json.dumps({"type": "user", "message": {"content": "FIRSTASK I will do the first thing"}})
    pad = json.dumps({"type": "assistant", "message": {"content": [{"type": "text", "text": "x" * 1000}]}})
    long.write_text(first + "\n" + (pad + "\n") * (TAIL // 1000 + 50), encoding="utf-8")
    kept = transcript_tail(str(long))
    bad += ["the first user message of a long transcript was dropped"] * (not kept or "FIRSTASK" not in json.dumps(kept[0]))
    if (HERE / "install.py").is_file():     # the installer copies the hook and wires it (absent once installed)
        import subprocess
        repo = kit.sandbox()
        done = subprocess.run([sys.executable, "-B", str(HERE / "install.py"), str(repo)], capture_output=True, text=True)
        wired = repo / ".claude" / "settings.json"
        bad += ["install.py did not copy and wire shutdown_mine.py"] * (
            done.returncode != 0 or not (repo / ".claude" / "hooks" / "shutdown_mine.py").is_file()
            or "shutdown_mine.py" not in (wired.read_text(encoding="utf-8") if wired.is_file() else ""))
    return kit.report("shutdown.mine", bad)


if __name__ == "__main__":
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else kit.run(reply)
