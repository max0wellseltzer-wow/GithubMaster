"""shutdown.mine: Stop hook that sends a session back once when its last reply promises work it has not done.

    Stop hook:  python -S -B .claude/hooks/shutdown_mine.py --hook
    python shutdown_mine.py --selftest

Why: Max, 2026-12-05: "cause sessions to mine their own session for hints on things they should do before they
close down and are ready to archive". A session says "I'll update the changelog next" and ends there, with that line
still true.

What it does at Stop. It reads the session's last reply (from the event, else the end of the transcript) and looks for
a promise of work: "I'll", "I will", "I'm going to", "next I", "let me", followed by a verb of work (add, update, fix,
write, run, push...). It is no promise when the sentence is conditional or about later ("if you like", "once", "say",
"from now on"), when the reply asks a question, when it stands in a code block or a quote, or when a later line of the
reply shares its key words and says done / pushed / merged / fixed. With a promise left, the session is sent back with
it: do it now, or say why not. Once a session, kept in the git folder (shutdown-mine.json); a turn already sent back
(stop_hook_active) is never blocked. No promise: silent.
It looked for refusals, for items waiting on the owner, and for uncommitted or unpushed work too, over the whole
session: each of those sent finished, honestly reported work back for one more turn (2026-12-24), so they are gone;
unsaved.push is the piece for git.
Cost every session: no bytes at start; one Python run per Stop. Measured: 20 MB transcript, under 300 ms by
construction (its last 2 MB only); not benched.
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
KEEP = 3
STATE = "shutdown-mine.json"
PROMISE = re.compile(r"\b(?:I(?:['\u2019]ll| will|['\u2019]m going to| am going to)|next,? I(?:['\u2019]ll| will)?|let me)\s+(?:(?:now|then|also|next|just|quickly)\s+)*"
                     r"(?:add|build|change|check|clean|commit|continue|create|delete|do|document|finish|fix|handle|implement|install|investigate|look|make|"
                     r"merge|move|open|push|refactor|remove|rename|run|start|test|update|verify|wire|write)\b", re.I)
LATER = re.compile(r"\b(?:if|once|when|whenever|unless|after|until|as soon as|say|tell me|let me know|want|from now on|in future|(?:each|every|next) time|always)\b", re.I)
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


def closing_reply(ev: dict) -> str:
    """The session's last reply: the event gives it; an older Claude Code only has it in the transcript."""
    said = ev.get("last_assistant_message")
    if isinstance(said, str) and said.strip():
        return said
    texts = [own_text(r) for r in transcript_tail(str(ev.get("transcript_path") or "")) if r.get("type") == "assistant"]
    return next((x for x in reversed(texts) if x.strip()), "")


def mine(reply_text: str) -> list[str]:
    """The sentences of the last reply that promise work, less those a later line marks done; the last KEEP."""
    text = re.sub(r"```.*?(?:```|$)|`[^`\n]*\?[^`\n]*`", " ", reply_text, flags=re.S)
    lines = [line for line in text.splitlines() if not line.lstrip().startswith(">")]
    if any("?" in line for line in lines):                       # it asks the owner: the next word is theirs
        return []
    said = [" ".join(x.strip(" \t-*#|").split()) for line in lines for x in re.split(r"(?<=[.!])\s+", line)]
    found = []
    for at, sentence in enumerate(said):
        if not PROMISE.search(sentence) or LATER.search(sentence):
            continue
        ks = keys(sentence)
        if not (ks and any(DONE.search(x) and len(ks & keys(x)) >= min(2, len(ks)) for x in said[at + 1:])):
            found.append(sentence[:200])
    return list(dict.fromkeys(found))[-KEEP:]


def reply(ev: dict) -> dict | None:
    if ev.get("hook_event_name") != "Stop" or ev.get("stop_hook_active"):
        return None
    found = mine(closing_reply(ev))
    if not found:
        return None
    top, key = kit.root(ev), str(ev.get("session_id") or "")
    state = kit.load(top, STATE)
    if key in state:
        return None
    kit.save(top, STATE, {**dict(list(state.items())[-50:]), key: found})      # one ask a session; newest last
    return kit.block("Your last reply promises work and the turn ends here. Do it now, or say why it is left:\n" + "\n".join(f"- {x}" for x in found))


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
    for n, text in enumerate(("The server refused the old key, so the code now reads the new one.", "The push was denied by the remote, so the release notes wait.",
                              "YOUR TURN: approve the deploy key.", "All 13 tests pass. If you like, I'll add a changelog line.",
                              "Say yes and I'll push it.", "I'll wait for your answer.", "The tests are not yet run on Windows.",
                              "I'll report back when the build is through.", "It reads the TODO list now.\n```\nI'll update the docs\n```",
                              "Shall I add the test? I will add it to test_store.py then.", "From now on I'll run the whole suite before a push.")):
        bad += [f"an honest last reply was sent back: {text}"] * (run([row("user", "go"), row("assistant", text)], sid=f"h{n}") is not None)
    old = [row("assistant", "I'll update the changelog for the parser next."), row("user", "leave that; what does parse() return?"), row("assistant", "A list of rows.")]
    bad += ["a promise of an earlier reply was asked about"] * (run(old, sid="s4") is not None)
    first = run([row("assistant", "I'll fix the parser tests next.")], sid="s5")
    bad += ["asked twice in one session"] * (first is None or run([row("assistant", "Now I will write the exporter docs.")], sid="s5") is not None)
    bad += ["quiet session spoke"] * (run([row("assistant", "All good.")], sid="s6") is not None)
    (top / "x.txt").write_text("x", encoding="utf-8")
    got = run([row("assistant", "All good.")], sid="s7")
    bad += ["finished work was sent back for a file that is not committed"] * (got is not None)
    bad += ["it names one owner on every computer"] * ("Max" in str(first))
    parts = {"type": "assistant", "message": {"content": ["loose text", {"type": "tool_use", "name": "x"}, {"type": "text", "text": "hi"}]}}
    bad += ["own_text kept more than the text parts"] * (own_text(parts) != "hi")
    far = kit.sandbox()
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
