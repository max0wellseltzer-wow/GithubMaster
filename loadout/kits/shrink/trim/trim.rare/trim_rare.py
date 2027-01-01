"""trim.rare: Replaces an output that shares its rarest trigrams with an earlier one by only the diff.

    PostToolUse (Bash|PowerShell) hook:  python -S -B .claude/hooks/trim_rare.py --hook    a near-repeat becomes header + diff
    SessionStart (compact|clear) hook:   same command                                       forgets the outputs
    python .claude/hooks/trim_rare.py get <id>                                              the exact earlier or later output
    python trim_rare.py --selftest

Why: card 035, bred from child trigrare (prior art: winnowing fingerprints). A test run repeated after a small fix
prints almost the same text; trim.diff covers a re-Read, reads.search a repeated search, nothing the same
command's changed output. Each shell output of 400 bytes or more gets a fingerprint: its 24 smallest CRC-32 values
among the trigrams that occur once in it and hold two letters or digits (a trigram that occurs once in a text and is
shared by two texts marks them as one; a hash order picks which, as winnowing does). Two outputs sharing 60% of the
fingerprint count as one: the session gets a header naming the earlier output and the unified diff (one line of
context), when the diff is at most half the new text; else the output passes whole. Every output is kept whole by id
(first 12 hex of its SHA-256) in .git/ghm-rare/, so `get <id>` returns the exact bytes at any time: the full output
is always recoverable. The last 12 outputs are kept; a compaction or /clear forgets at SessionStart. Silent on the
first output, a short one, an unlike one, and on any tool but Bash and PowerShell. Outputs are kept apart for the
session and each of its helpers (agent_id): a helper has read nothing the lead read. Cost every session: one hook run a
shell call. Measured: not measured; it dies if it is no better than trim.diff on test output repeated across runs.
Standard library only.
"""

from __future__ import annotations

import difflib
import hashlib
import shutil
import sys
import zlib
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)] + [str(p) for p in HERE.parents if p.name == "kits"][:1]
import hookkit as kit  # noqa: E402

STATE, MIN, K, LIKE, KEEP = "ghm-rare.json", 400, 24, 0.6, 12


def fingerprint(text: str) -> list:
    once = [g for g, n in Counter(text[i:i + 3] for i in range(min(len(text), 60_000) - 2)).items()
            if n == 1 and sum(c.isalnum() for c in g) >= 2]
    return sorted({zlib.crc32(g.encode("utf-8", "replace")) for g in once})[:K]


def folder(top: Path) -> Path:
    return kit.home(top) / "ghm-rare"


def reply(ev: dict) -> dict | None:
    top = kit.root(ev)
    if ev.get("hook_event_name") == "SessionStart":
        shutil.rmtree(folder(top), ignore_errors=True)
        kit.save(top, STATE, {})
        return None
    resp = ev.get("tool_response")
    out = resp.get("stdout") if isinstance(resp, dict) else None
    if ev.get("tool_name") not in ("Bash", "PowerShell") or not isinstance(out, str) or len(out.encode("utf-8", "replace")) < MIN:
        return None
    new, state = hashlib.sha256(out.encode("utf-8", "replace")).hexdigest()[:12], kit.load(top, STATE)
    if state.get("session") != ev.get("session_id"):
        shutil.rmtree(folder(top), ignore_errors=True)
        state = {"session": ev.get("session_id")}
    who = f"seen {ev.get('agent_id') or ''}"                  # a helper has its lead's session_id and none of its context
    seen, mark = state.get(who, []), fingerprint(out)
    best = max(seen, key=lambda s: len(set(s["print"]) & set(mark)), default=None)
    folder(top).mkdir(parents=True, exist_ok=True)
    (folder(top) / f"{new}.txt").write_bytes(out.encode("utf-8", "replace"))
    seen = [s for s in seen if s["id"] != new] + [{"id": new, "print": mark}]
    state[who] = seen[-KEEP:]
    held = {s["id"] for key, kept in state.items() if key.startswith("seen ") for s in kept}
    for old in seen[:-KEEP]:
        if old["id"] not in held:
            (folder(top) / f"{old['id']}.txt").unlink(missing_ok=True)
    kit.save(top, STATE, state)
    if not best or len(set(best["print"]) & set(mark)) < LIKE * min(K, max(len(mark), 1)):
        return None
    way = f"Whole text: python -S -B .claude/hooks/trim_rare.py get {new}"
    if best["id"] == new:
        return kit.replace(resp, f"[rare] output {new} is the same as earlier output {new}; nothing changed. {way}")
    try:
        before = (folder(top) / f"{best['id']}.txt").read_text(encoding="utf-8")
    except OSError:
        return None
    diff = "".join(difflib.unified_diff(before.splitlines(True), out.splitlines(True), best["id"], new, n=1))
    if not diff or len(diff) * 2 > len(out):
        return None
    return kit.replace(resp, f"[rare] output {new} is like earlier output {best['id']}; only the diff follows. {way}\n" + diff)


def selftest() -> int:
    top = kit.sandbox()
    log = [f"tests/test_case_{n}.py::test_value_{n * 31 % 97} PASSED in 0.{n * 17 % 90 + 10}s" for n in range(40)]
    near = log[:12] + ["tests/test_case_12.py::test_value_X FAILED expected 5 got 7 at line 88"] + log[13:30] + ["summary: 1 failed"] + log[31:]
    other = [f"completely different build output row {n} compiled module_{n * 13} ok" for n in range(40)]
    tool = lambda text, sid="s1", name="Bash": {"hook_event_name": "PostToolUse", "tool_name": name, "cwd": str(top),  # noqa: E731
                                              "session_id": sid, "tool_response": {"stdout": text, "stderr": "e"}}
    a, b, c = "\n".join(log) + "\n", "\n".join(near) + "\n", "\n".join(other) + "\n"
    bad = ["first output was touched"] * (reply(tool(a)) is not None)
    got = reply(tool(b))
    text = got["hookSpecificOutput"]["updatedToolOutput"]["stdout"] if got else ""
    bad += ["near repeat not header and diff"] * (not text.startswith("[rare]") or "+tests/test_case_12.py::test_value_X" not in text)
    bad += ["diff not shorter"] * (len(text) >= len(b))
    newid = hashlib.sha256(b.encode("utf-8")).hexdigest()[:12]
    bad += ["whole output not recoverable"] * ((folder(top) / f"{newid}.txt").read_text(encoding="utf-8") != b)
    bad += ["unlike output was touched"] * (reply(tool(c)) is not None)
    bad += ["short output was touched"] * (reply(tool("ok\n")) is not None)
    bad += ["another tool was touched"] * (reply(tool(b, name="Read")) is not None)
    bad += ["stderr lost"] * (not got or got["hookSpecificOutput"]["updatedToolOutput"]["stderr"] != "e")
    again = reply(tool(b))
    text = again["hookSpecificOutput"]["updatedToolOutput"]["stdout"] if again else ""
    bad += ["an output that is the same names no way to its text"] * (f"trim_rare.py get {newid}" not in text)
    aide = lambda text: {**tool(text), "agent_id": "h1"}      # noqa: E731
    bad += ["a helper was told of an output only the lead had read"] * (reply(aide(a)) is not None or reply(aide(c)) is not None)
    bad += ["a helper's own repeat passed whole"] * (reply(aide(b)) is None)
    bad += ["the lead's outputs were forgotten when a helper spoke"] * (reply(tool(a)) is None)
    many = lambda k: "\n".join(f"{k * 7919 + n * 31} row {k} of batch {n * k + 13}" for n in range(40)) + "\n"   # noqa: E731
    for k in range(KEEP + 3):
        reply(aide(many(k)))
    bad += ["a helper's outputs pushed the lead's out"] * (not (folder(top) / f"{newid}.txt").is_file())
    reply({"hook_event_name": "SessionStart", "cwd": str(top), "session_id": "s1", "source": "clear"})
    bad += ["clear did not forget"] * (reply(tool(a)) is not None)
    return kit.report("TRIM RARE", bad)


if __name__ == "__main__":
    if sys.argv[1:2] == ["get"] and len(sys.argv) == 3:
        sys.stdout.write((folder(kit.root({})) / f"{Path(sys.argv[2]).name}.txt").read_text(encoding="utf-8"))
    elif sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    else:
        kit.run(reply)
