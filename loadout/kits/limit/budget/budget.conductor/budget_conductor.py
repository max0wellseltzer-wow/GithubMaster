"""budget.conductor: attributes the usage-saving hooks' footprints in the session transcript, one owner meter line per Stop, and at most one cross-saver tip per reply.

    Stop hook:  python -S -B .claude/hooks/budget_conductor.py --hook
    python budget_conductor.py --selftest

Each saver acts alone and prints its own text: a deny reason, a replaced shell output, a refusal. The transcript keeps
those texts (the hooks' JSON answers in the hook attachment rows, a shell output as its tool result). This hook reads
the whole transcript at each Stop, finds the signature of each saver it can verify, counts each tool call once, and
sizes it from the numbers the saver prints itself (trim.pointer's byte header, read.outline's file size), else bytes/4
(marked "~"). Savers without a verified signature are listed as not traced and count nothing.

It answers with {"systemMessage": ..., "suppressOutput": true}: one line for the owner, never for the model, so it
adds nothing to the context. Silent when no saver acted. Tips are small rules over the same transcript: the same
shell command cut three times (grep the saved file), an outline served and the file then read whole (read ranges),
a large context with a state packet saved (/clear), a loop_guard refusal (name the blocker). Each tip is given once
per session; state lives in .claude/state/conductor.json for other hooks. Any error: silent, exit 0.

Traced savers (signature, tools judged, how a saved amount is sized):
    trim       "[trim.pointer: N lines, B bytes"  Bash, PowerShell   B minus the bytes the session got
    outline    "[read.outline: F has N lines, B bytes"  Read           B minus the bytes of the outline it got
    loop       "loop_guard: "                     Bash               the last error's bytes (a lower bound), /4
    glob       "glob_guard: "                     Glob               counted, not sized
    agent      "agent_route: "                    Agent              AGENT_SAVED, agent_route.py's own measure
    fractal    "... is a fractal pack, and a whole Read dumps it"  Read  the pack's bytes, /4
Not traced: rtk_guard and cache_keep (they ask, and print no saving), turn_meter (a meter, not a saver), and
the RTK rewrite (rtk's own hook, not a piece of this kit).

Standard library only (checkup's `stdlib` check): it runs as `python -S`. The helpers: loadout/kits/hookkit.py.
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
sys.path[:0] = [str(HERE)] + [str(p) for p in HERE.parents if p.name == "kits"][:1]
import hookkit as kit  # noqa: E402

STATE = Path(".claude") / "state" / "conductor.json"
CONTEXT_TIP = 150000             # tokens of context from which a /clear is worth saying (turn_meter's RELAY is a delta)
AGENT_SAVED = 26600              # agent_route.py's docstring: a general-purpose birth 32k, its lean sibling 5.4k
EVENTS = ("PreToolUse", "PostToolUse", "PostToolUseFailure")
SHELLS = ("Bash", "PowerShell")
# saver -> (the text it prints, the tools it judges)
SAVERS = {
    "trim": ("[trim.pointer:", SHELLS),
    "outline": ("[read.outline:", ("Read",)),
    "loop": ("loop_guard:", ("Bash",)),
    "glob": ("glob_guard:", ("Glob",)),
    "agent": ("agent_route:", ("Agent", "Task")),
    "fractal": (" is a fractal pack, and a whole Read dumps it", ("Read",)),
}
ORDER = list(SAVERS)


def fmt(n: float) -> str:
    n = round(n)
    return f"{n / 1000:.0f}k" if n >= 1000 else str(n)


def parts_of(row: dict) -> list:
    msg = row.get("message")
    content = msg.get("content") if isinstance(msg, dict) else None
    return [p for p in content if isinstance(p, dict)] if isinstance(content, list) else []


def tool_result_text(part: dict) -> str:
    content = part.get("content")
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        return "\n".join(str(p.get("text") or "") for p in content if isinstance(p, dict))
    return ""


def hook_texts(att: dict) -> list:
    """The texts one hook printed: its JSON answer's reason, context and replaced output, and its stderr."""
    raw = str(att.get("stdout") or "")
    texts = [str(att.get("stderr") or "")]
    try:
        answer = json.loads(raw)
    except ValueError:
        return texts + [raw]
    spec = answer.get("hookSpecificOutput") if isinstance(answer, dict) else None
    if isinstance(spec, dict):
        texts += [str(spec.get(k) or "") for k in ("permissionDecisionReason", "additionalContext")]
        replaced = spec.get("updatedToolOutput")
        if isinstance(replaced, dict):
            texts.append(str(replaced.get("stdout") or ""))
    return texts


def matches(saver: str, text: str) -> bool:
    prefix = SAVERS[saver][0]
    body = text.lstrip()
    return prefix in body if saver == "fractal" else body.startswith(prefix)


def size(saver: str, text: str, inp: dict, top: Path) -> tuple[float, str | None]:
    """(tokens saved, the path the saver names for its saved output or None)."""
    body = text.lstrip()
    path = re.search(r"whole text is in (\S+?)[ ;(]", body)
    path = path.group(1) if path else None
    if saver == "trim":
        head = re.match(r"\[trim\.pointer: (\d+) lines, (\d+) bytes", body)
        cut = re.match(r"\[trim\.pointer: Claude Code cut (\d+) characters", body)
        if head:
            return max(0, int(head.group(2)) - len(text.encode("utf-8"))) / 4, path
        return (int(cut.group(1)) / 4 if cut else 0), path
    if saver == "outline":
        head = re.match(r"\[read\.outline: .*? has \d+ lines, (\d+) bytes", body, re.S)
        return (max(0, int(head.group(1)) - len(text.encode("utf-8"))) / 4 if head else 0), None
    if saver == "loop":
        last = re.search(r"Last error: (.*)", body, re.S)
        return (len(last.group(1).encode("utf-8")) / 4 if last else 0), None
    if saver == "agent":
        return AGENT_SAVED, None
    if saver == "fractal":
        name = str(inp.get("file_path") or "")
        try:
            return (Path(name) if Path(name).is_absolute() else top / name).stat().st_size / 4, None
        except OSError:
            return 0, None
    return 0, None


def trace(rows: list, top: Path) -> tuple[list, dict]:
    """(one act per saver per tool call, what the tip rules read). A saver's act counts once however many rows
    carry its text (the hook's answer and the tool result both do)."""
    uses = {}
    for n, row in enumerate(rows):
        if row.get("type") == "assistant":
            for part in parts_of(row):
                if part.get("type") == "tool_use":
                    inp = part.get("input") if isinstance(part.get("input"), dict) else {}
                    uses[str(part.get("id"))] = {"name": str(part.get("name") or ""), "input": inp, "index": n}
    seen = []
    for n, row in enumerate(rows):
        if row.get("type") == "attachment" and isinstance(row.get("attachment"), dict):
            att = row["attachment"]
            if att.get("hookEvent") in EVENTS:
                seen += [(n, str(att.get("toolUseID")), text, True) for text in hook_texts(att)]
        elif row.get("type") == "user":
            seen += [(n, str(p.get("tool_use_id")), tool_result_text(p), False)
                     for p in parts_of(row) if p.get("type") == "tool_result"]
    found = {}
    for _, tid, text, from_hook in seen:
        use = uses.get(tid)
        if not use:
            continue
        for saver, (_, tools) in SAVERS.items():
            if use["name"] not in tools or not (from_hook or saver == "trim") or not matches(saver, text):
                continue
            tokens, path = size(saver, text, use["input"], top)
            key = (saver, tid)
            if key not in found or tokens > found[key]["tokens"]:
                inp = use["input"]
                found[key] = {"saver": saver, "id": tid, "index": use["index"], "tokens": tokens, "path": path,
                              "command": str(inp.get("command") or ""), "file": str(inp.get("file_path") or "")}
    acts = sorted(found.values(), key=lambda a: a["index"])
    reads = [{"index": u["index"], "id": tid, "file": u["input"].get("file_path"),
              "whole": u["input"].get("offset") is None and u["input"].get("limit") is None}
             for tid, u in uses.items() if u["name"] == "Read"]
    return acts, {"acts": acts, "reads": reads, "context": context_tokens(rows)}


def context_tokens(rows: list) -> int:
    """The context the last reply sent: its input, cache reads and cache writes."""
    for row in reversed(rows):
        msg = row.get("message") if row.get("type") == "assistant" and not row.get("isSidechain") else None
        usage = msg.get("usage") if isinstance(msg, dict) else None
        size = sum(int(usage.get(k) or 0) for k in ("input_tokens", "cache_read_input_tokens", "cache_creation_input_tokens")) if isinstance(usage, dict) else 0
        if size:                                      # an API error is logged with a usage of zeros: look further back
            return size
    return 0


# Tips: each rule returns candidates (key, text); the key is what makes a tip "the same" for never-twice.
def tip_loop(facts: dict) -> list:
    return [(f"loop:{a['command'][:120]}", f"loop_guard stopped `{a['command'][:60]}`: name what changed (the file, "
             "the flag, the input) before running it again.") for a in facts["acts"] if a["saver"] == "loop"]


def tip_grep(facts: dict) -> list:
    cuts = [a for a in facts["acts"] if a["saver"] == "trim" and a["command"].strip()]
    counts = Counter(a["command"].strip() for a in cuts)
    out = []
    for cmd, n in counts.items():
        if n >= 3:
            path = next((a["path"] for a in cuts if a["command"].strip() == cmd and a["path"]), None)
            where = f" {path}" if path else " its saved file"
            out.append((f"grep:{cmd[:120]}", f"`{cmd[:60]}` was cut {n} times this session: grep{where} instead of "
                        "rerunning it."))
    return out


def tip_ranges(facts: dict) -> list:
    out = []
    for served in (a for a in facts["acts"] if a["saver"] == "outline"):
        if any(r["file"] == served["file"] and r["whole"] and r["index"] > served["index"] and r["id"] != served["id"]
               for r in facts["reads"]):
            out.append((f"ranges:{served['file'][:120]}", f"{served['file']} had its outline served, then was read "
                        "whole: read the lines you need with offset and limit (the outline gives the line numbers)."))
    return out


def tip_clear(facts: dict) -> list:
    if facts["context"] >= CONTEXT_TIP and facts.get("packet"):
        return [("clear", f"the context is {fmt(facts['context'])} tokens and the state packet is saved: /clear now, "
                 "the packet restores the work.")]
    return []


TIPS = (tip_loop, tip_grep, tip_ranges, tip_clear)


def pick(facts: dict, given: list):
    """The first candidate of the first rule whose key was not given before, or None."""
    for rule in TIPS:
        for key, text in rule(facts):
            if key not in given:
                return key, text
    return None


def tally(acts: list) -> dict:
    out = {name: {"acts": 0, "tokens": 0.0} for name in ORDER}
    for a in acts:
        out[a["saver"]]["acts"] += 1
        out[a["saver"]]["tokens"] += a["tokens"]
    return out


def line(totals: dict, tip) -> str:
    total = sum(v["tokens"] for v in totals.values())
    parts = [(f"{name} {fmt(v['tokens'])}" if v["tokens"] else f"{name} x{v['acts']}")
             for name, v in ((n, totals[n]) for n in ORDER) if v["acts"]]
    text = f"savers: ~{fmt(total)} saved" + "".join(f" · {p}" for p in parts)
    return text + (f" · tip: {tip[1]}" if tip else "")


def load_state(top: Path) -> dict:
    try:
        got = json.loads((top / STATE).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return got if isinstance(got, dict) else {}


def save_state(top: Path, state: dict) -> None:
    """Atomic: a reader sees the old file or the new one, never half of one."""
    path = top / STATE
    fresh = not path.exists()
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=str(path.parent), prefix=".conductor-", suffix=".tmp")
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        f.write(json.dumps(state, indent=1, sort_keys=True))
    os.replace(tmp, path)
    if fresh:
        kit.exclude(top, ".claude/state/")


def reply(ev: dict) -> dict | None:
    """What the hook answers for one Stop: the owner's line, or None when no saver acted."""
    try:
        top = kit.root(ev)
        acts, facts = trace(kit.transcript(ev), top)
        facts["packet"] = (kit.home(top) / "ghm-packet.md").is_file()
        state = load_state(top)
        given = [k for k in state.get("tips", []) if isinstance(k, str)]
        tip = pick(facts, given)
        totals = tally(acts)
        if tip:
            given.append(tip[0])
        save_state(top, {"savers": totals, "saved_tokens": round(sum(v["tokens"] for v in totals.values())),
                         "tips": given[-200:]})
        if not acts:
            return None
        return {"systemMessage": line(totals, tip), "suppressOutput": True}
    except Exception:
        return None


def selftest() -> int:
    bad = []
    top = kit.sandbox()
    ev = lambda rows, name="t.jsonl": {"hook_event_name": "Stop", "cwd": str(top), "transcript_path": write(rows, name)}
    write = lambda rows, name: (lambda p: (p.write_text("\n".join(json.dumps(r) for r in rows), encoding="utf-8"),
                                           str(p))[1])(top / name)

    def use(tid, name, inp, index=None):
        return {"type": "assistant", "message": {"role": "assistant", "content": [
            {"type": "tool_use", "id": tid, "name": name, "input": inp}],
            "usage": {"input_tokens": 10, "cache_read_input_tokens": 0, "cache_creation_input_tokens": 0}}}

    def result(tid, text):
        return {"type": "user", "message": {"role": "user", "content": [
            {"type": "tool_result", "tool_use_id": tid, "content": text}]}}

    def hook(tid, event, answer=None, stderr=""):
        return {"type": "attachment", "attachment": {"type": "hook_success", "hookEvent": event, "toolUseID": tid,
                "stdout": json.dumps(answer) if answer is not None else "", "stderr": stderr}}

    def deny(reason):
        return {"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny",
                                       "permissionDecisionReason": reason}}

    trimmed = "[trim.pointer: 900 lines, 40000 bytes (~10000 tokens); the middle is left out; the whole text is in " \
              "scratch/out/a.txt (Claude Code)\n" + "x" * 2000
    trim_rows = []
    for i in range(3):
        tid = f"t{i}"
        trim_rows += [use(tid, "Bash", {"command": "pytest -q"}),
                      hook(tid, "PostToolUse", {"hookSpecificOutput": {"hookEventName": "PostToolUse",
                                                "updatedToolOutput": {"stdout": trimmed}}}),
                      result(tid, trimmed)]
    got = reply(ev(trim_rows))
    text = (got or {}).get("systemMessage", "")
    bad += ["trim: three cuts were not one line with the saved amount"] * (
        not text.startswith("savers: ~") or "trim 28k" not in text)
    bad += ["trim: the same command cut 3 times gave no grep tip"] * ("grep scratch/out/a.txt instead" not in text)
    again = reply(ev(trim_rows)) or {}
    bad += ["a tip was given twice in one session"] * ("tip:" in again.get("systemMessage", ""))

    outline = "[read.outline: big.py has 900 lines, 36000 bytes; a whole read stays in the context. Its outline:]\n" \
              "1-10  def f"
    rows = [use("o1", "Read", {"file_path": "big.py"}), hook("o1", "PreToolUse", deny(outline)),
            use("o2", "Read", {"file_path": "big.py"}), result("o2", "whole file")]
    text = (reply(ev(rows)) or {}).get("systemMessage", "")
    bad += ["outline: a served outline was not counted"] * ("outline" not in text)
    bad += ["outline: no ranges tip after a whole read"] * ("offset and limit" not in text)

    loop_reason = "loop_guard: this exact command failed 2 times and no file has changed since. Last error: boom"
    text = (reply(ev([use("l1", "Bash", {"command": "make t"}), hook("l1", "PreToolUse", deny(loop_reason))])) or {}) \
        .get("systemMessage", "")
    bad += ["loop: a refused command was not counted or named"] * ("loop 1" not in text or "`make t`" not in text)

    glob = "glob_guard: /x holds 3 repos (a, b, c); a recursive Glob over all of them often times out."
    text = (reply(ev([use("g1", "Glob", {"pattern": "**/*.py"}), hook("g1", "PreToolUse", deny(glob))])) or {}) \
        .get("systemMessage", "")
    bad += ["glob: a refused Glob was not counted"] * ("glob x1" not in text)

    agent = {"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "allow",
                                    "permissionDecisionReason": "agent_route: general-purpose -> lean-reader "
                                    "(no web/MCP named)"}}
    text = (reply(ev([use("a1", "Agent", {"prompt": "x"}), hook("a1", "PreToolUse", agent)])) or {}).get("systemMessage", "")
    bad += ["agent: a reroute was not counted"] * ("agent 27k" not in text)

    pack = top / "packs" / "x.fzm"
    pack.parent.mkdir(exist_ok=True)
    pack.write_bytes(b"x" * 8000)
    fractal = "packs/x.fzm is a fractal pack, and a whole Read dumps it into context. Search it instead."
    text = (reply(ev([use("f1", "Read", {"file_path": "packs/x.fzm"}), hook("f1", "PreToolUse", stderr=fractal)]))
            or {}).get("systemMessage", "")
    bad += ["fractal: a refused whole Read of a pack was not sized"] * ("fractal 2k" not in text)

    quiet = [{"type": "user", "message": {"role": "user", "content": "loop_guard: is what I wrote"}},
             use("r1", "Read", {"file_path": "src.py"}),
             result("r1", "[trim.pointer: 5 lines, 900 bytes (~225 tokens)] a source file that quotes the saver")]
    bad += ["nothing acted, yet a line was printed"] * (reply(ev(quiet)) is not None)
    bad += ["an empty transcript was answered"] * (reply({"hook_event_name": "Stop", "cwd": str(top)}) is not None)
    bad += ["a broken event was answered"] * (reply({"cwd": "/no/such/place", "transcript_path": "/no/such"}) is not None)

    packet = kit.home(top) / "ghm-packet.md"
    packet.write_text("state", encoding="utf-8")
    big = [use("c1", "Bash", {"command": "ls"}), result("c1", "ok"),
           use("g2", "Glob", {"pattern": "**/*.py"}), hook("g2", "PreToolUse", deny(glob))]
    for row in big:
        if row["type"] == "assistant":
            row["message"]["usage"]["input_tokens"] = 160000
    text = (reply(ev(big)) or {}).get("systemMessage", "")
    bad += ["context over the bar with a packet did not say /clear"] * ("/clear now" not in text)
    packet.unlink()

    bad += ["grep rule fired on two cuts"] * bool(tip_grep({"acts": [{"saver": "trim", "command": "a", "path": None}] * 2}))
    bad += ["ranges rule fired on a read with a limit"] * bool(tip_ranges({"acts": [
        {"saver": "outline", "file": "f", "index": 1, "id": "a"}], "reads": [
        {"file": "f", "whole": False, "index": 2, "id": "b"}]}))
    bad += ["clear rule fired under the bar"] * bool(tip_clear({"context": CONTEXT_TIP - 1, "packet": True}))
    bad += ["a given tip was picked again"] * (pick({"acts": [{"saver": "loop", "command": "x"}], "reads": [],
                                                     "context": 0}, ["loop:x"]) is not None)
    return kit.report("budget.conductor", bad)


if __name__ == "__main__":
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else kit.run(reply)
