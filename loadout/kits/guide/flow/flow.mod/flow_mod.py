"""flow.mod: the meta piece. Widens or narrows what any installed piece does, without touching the piece.

    python -S -B .claude/hooks/flow_mod.py --hook          SessionStart: lessons; UserPromptSubmit, PreToolUse: just-in-time
                                                           flow lines; Stop: imprint lessons from this session's waste
    python -S -B .claude/hooks/flow_mod.py wrap <id>       another piece's hook, run through a gene's rules (below)
    python -S -B .claude/hooks/flow_mod.py fuse <id>       several hooks of one event as one: one process, lines deduped
    python -S -B .claude/hooks/flow_mod.py quorum <id>     several signal hooks; speaks only when k of them speak
    python -S -B .claude/hooks/flow_mod.py census [<repo>] per wrapped hook: events, fired, spoke, quiet sessions
    python flow_mod.py --selftest

The rules live in .claude/hooks/flow-mod.json (install.py writes it). Eleven ways to change a piece's range, each a
key of a wrap rule or a section of the file (the research note: workshop/research/2026-12-18_stackable-forge/):
  1 phase      after:N / before:N    fire only past / before about N transcript tokens (file bytes / 4)
  2 receptor   tool:RE cmd:RE prompt:RE    fire only when the tool name, its command or input, or the prompt matches
  3 refractory once / every:N        once a session / on every Nth event
  4 dose       cap:N                 what the piece says is cut to N characters
  5 inversion  soften / harden       a refusal becomes a hint / a hint becomes a refusal (PreToolUse)
  6 habitat    files_over:N / files_under:N   fire only in a repo with more / fewer tracked files (polymorph: two
                                     pieces gated on one line take turns by repo size)
  7 apoptosis  die:N                 a hook that fired and said nothing in N sessions in a row stops running; census
                                     names it
  8 chimera    fuse                  hooks of one event fused: one process, duplicate lines said once
  9 quorum     quorum                k of n signal hooks must agree before the session hears any of them
 10 transposon jit                   a flow line (a preset's workflow step) moved out of the start text: said once, at
                                     the first prompt or tool call it is about, not on every request
 11 imprint    Stop                  this session's waste (a command rerun 3+ times, a file read 3+ times, whole-file
                                     reads) becomes a lesson line shown at the next sessions' start, most-seen first
A wrapped hook that fails, or a rule file that is missing, fails open: the piece runs as it would have, or not at all.
State (per-session counters, census, lessons) lives in the git folder, never tracked.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)] + [str(p / "kits") for p in HERE.parents if p.name == "loadout"][:1]
import hookkit as kit  # noqa: E402

RULES = Path(".claude") / "hooks" / "flow-mod.json"
STATE, STATS, LESSONS = "flow-mod-state.json", "flow-mod-stats.json", "flow-mod-lessons.json"
SHOWN = 6            # lessons shown at start
TIMEOUT = 60


def rules(top: Path) -> dict:
    """The rules file, each section kept only in its own shape: a hand-edited section of the wrong kind is dropped,
    never half-read (the hooks fail open to the piece as it was)."""
    try:
        got = json.loads((top / RULES).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    shapes = {"wrap": dict, "fuse": dict, "quorum": dict, "jit": list, "imprint": bool}
    return {k: v for k, v in got.items() if isinstance(v, shapes.get(k, object))} if isinstance(got, dict) else {}


def tokens(ev: dict) -> int:
    try:
        return os.path.getsize(str(ev.get("transcript_path") or "")) // 4
    except OSError:
        return 0


def said(ev: dict) -> str:
    """What the event is about, as one string a receptor can match: the prompt, or the tool's command or input."""
    if ev.get("hook_event_name") == "UserPromptSubmit":
        return kit.prompt(ev)
    ask = ev.get("tool_input") if isinstance(ev.get("tool_input"), dict) else {}
    return str(ask.get("command") or json.dumps(ask, sort_keys=True))


def tracked(top: Path) -> int:
    return len(kit.git(top, "ls-files").splitlines())


def parse(spec: str) -> dict:
    """'after:5000,once,cap:900' -> {'after': '5000', 'once': True, 'cap': '900'}."""
    out = {}
    for part in filter(None, (p.strip() for p in str(spec).split(","))):
        name, _, value = part.partition(":")
        out[name] = value if _ else True
    return out


def session_state(top: Path, ev: dict) -> dict:
    """Counters that last one session: a new session_id starts them again."""
    st = kit.load(top, STATE)
    sid = str(ev.get("session_id") or "")
    if st.get("session") != sid:
        st = {"session": sid, "seen": {}, "fired": {}, "jit": []}
    return st


def opens(rule: dict, ev: dict, top: Path, rid: str, st: dict, stats: dict) -> bool:
    """Methods 1, 2, 3, 6, 7: whether the wrapped hook runs on this event."""
    n = st["seen"][rid] = st["seen"].get(rid, 0) + 1
    t = tokens(ev)
    if "after" in rule and t < int(rule["after"]):
        return False
    if "before" in rule and t >= int(rule["before"]):
        return False
    if "tool" in rule and not re.search(rule["tool"], str(ev.get("tool_name") or "")):
        return False
    if "cmd" in rule and not re.search(rule["cmd"], said(ev)):
        return False
    if "prompt" in rule and not re.search(rule["prompt"], kit.prompt(ev)):
        return False
    if "files_over" in rule and tracked(top) <= int(rule["files_over"]):
        return False
    if "files_under" in rule and tracked(top) >= int(rule["files_under"]):
        return False
    if rule.get("once") and st["fired"].get(rid):
        return False
    if "every" in rule and (n - 1) % max(1, int(rule["every"])):
        return False
    if "die" in rule and stats.get(rid, {}).get("quiet", 0) >= int(rule["die"]):
        return False
    return True


def launch_hook(command: str, ev: dict, top: Path) -> tuple[int, str, str]:
    env = {**os.environ, "CLAUDE_PROJECT_DIR": os.environ.get("CLAUDE_PROJECT_DIR") or str(top)}
    line = re.sub(r"\$\{?CLAUDE_PROJECT_DIR\}?", lambda _: env["CLAUDE_PROJECT_DIR"].replace("\\", "/"), command)
    try:
        done = subprocess.run(line, shell=True, input=json.dumps(ev), capture_output=True, text=True,
                              encoding="utf-8", errors="replace", timeout=TIMEOUT, cwd=str(top), env=env)
    except (OSError, subprocess.SubprocessError):
        return 0, "", ""
    return done.returncode, done.stdout, done.stderr


def answer_words(out: str) -> tuple[dict | None, str]:
    """(the hook's JSON answer or None, the words it says)."""
    try:
        got = json.loads(out) if out.strip().startswith("{") else None
    except ValueError:
        got = None
    if not isinstance(got, dict):
        return None, out.strip()
    spec = got.get("hookSpecificOutput") or {}
    words = spec.get("additionalContext") or spec.get("permissionDecisionReason") or got.get("reason") or got.get("systemMessage") or ""
    return got, str(words)


def shaped(name: str, code: int, out: str, err: str, rule: dict) -> tuple[int, str, str]:
    """Methods 4 and 5: dose and inversion, on what the wrapped hook answered."""
    got, words = answer_words(out)
    cap = int(rule["cap"]) if "cap" in rule else 0
    if rule.get("soften"):
        refused = code == 2 or (got and ((got.get("hookSpecificOutput") or {}).get("permissionDecision") == "deny"
                                         or got.get("decision") == "block"))
        if refused:
            why = (err.strip() if code == 2 else words) or "a guard objected"
            why = why[:cap] if cap else why
            if name == "Stop":
                return 0, json.dumps({"systemMessage": "[soft] " + why}), ""
            return 0, json.dumps(kit.context(name, "[soft: hint, not a wall] " + why)), ""
    if rule.get("harden") and name == "PreToolUse" and code == 0 and words \
            and not ((got or {}).get("hookSpecificOutput") or {}).get("permissionDecision"):
        return 0, json.dumps(kit.deny("[hardened] " + (words[:cap] if cap else words))), ""
    if cap and words and len(words) > cap:
        cut = words[:cap] + f" [flow.mod: cut at {cap} of {len(words)} chars]"
        if got is None:
            return code, cut, err[:cap]
        spec = got.get("hookSpecificOutput")
        if isinstance(spec, dict) and spec.get("additionalContext"):
            spec["additionalContext"] = cut
        return code, json.dumps(got), err[:cap]
    return code, out, err


def count(top: Path, rid: str, ev: dict, fired: bool, spoke: bool) -> dict:
    """Method 7's ledger: per wrapped hook, events, fired, spoke, and sessions in a row it fired and said nothing."""
    stats = kit.load(top, STATS)
    s = stats.setdefault(rid, {"events": 0, "fired": 0, "spoke": 0, "quiet": 0, "session": "", "said": False})
    sid = str(ev.get("session_id") or "")
    if s["session"] != sid:
        if s["session"] and s.get("fired_here") and not s["said"]:
            s["quiet"] += 1
        s.update(session=sid, said=False, fired_here=False)
    s["events"] += 1
    s["fired"] += fired
    s["fired_here"] = s.get("fired_here") or fired
    s["spoke"] += spoke
    if spoke:
        s.update(said=True, quiet=0)
    kit.save(top, STATS, stats)
    return stats


def wrap(rid: str, ev: dict) -> tuple[int, str, str]:
    top = kit.root(ev)
    rule = (rules(top).get("wrap") or {}).get(rid)
    if not isinstance(rule, dict) or not rule.get("command"):
        return 0, "", ""
    spec = parse(rule.get("spec", ""))
    st = session_state(top, ev)
    if not opens(spec, ev, top, rid, st, kit.load(top, STATS)):
        kit.save(top, STATE, st)
        count(top, rid, ev, False, False)
        return 0, "", ""
    code, out, err = launch_hook(rule["command"], ev, top)
    st["fired"][rid] = st["fired"].get(rid, 0) + 1
    kit.save(top, STATE, st)
    count(top, rid, ev, True, bool(out.strip()) or code == 2)
    return shaped(str(ev.get("hook_event_name") or ""), code, out, err, spec)


def fuse(rid: str, ev: dict) -> tuple[int, str, str]:
    """Method 8: one process runs every hook of the group; a refusal wins; every other line is said once."""
    top = kit.root(ev)
    name = str(ev.get("hook_event_name") or "")
    lines, seen = [], set()
    for command in (rules(top).get("fuse") or {}).get(rid) or []:
        code, out, err = launch_hook(command, ev, top)
        got, words = answer_words(out)
        if code == 2 or (got and (got.get("hookSpecificOutput") or {}).get("permissionDecision") in ("deny", "ask")) \
                or (got and got.get("decision") == "block"):
            return code, out, err
        for line in words.splitlines():
            if line.strip() and line.strip() not in seen:
                seen.add(line.strip())
                lines.append(line)
    if not lines:
        return 0, "", ""
    if name in ("SessionStart", "UserPromptSubmit", "PreToolUse", "PostToolUse"):
        return 0, json.dumps(kit.context(name, "\n".join(lines))), ""
    return 0, "\n".join(lines), ""


def quorum(rid: str, ev: dict) -> tuple[int, str, str]:
    """Method 9: k of n signal hooks must speak before the session hears any; then it hears all that spoke, once."""
    top = kit.root(ev)
    rule = (rules(top).get("quorum") or {}).get(rid) or {}
    name = str(ev.get("hook_event_name") or "")
    voices = []
    for command in rule.get("commands") or []:
        code, out, err = launch_hook(command, ev, top)
        words = answer_words(out)[1] or (err.strip() if code == 2 else "")
        if words:
            voices.append(words.splitlines()[0][:300])
    if len(voices) < int(rule.get("k") or 2):
        return 0, "", ""
    head = f"[quorum {len(voices)} of {len(rule.get('commands') or [])}] {rule.get('say') or ''}".rstrip()
    text = head + "\n" + "\n".join("- " + v for v in voices)
    return 0, json.dumps(kit.context(name, text) if name != "Stop" else {"systemMessage": text}), ""


# ---- the piece's own hook: methods 10 and 11 --------------------------------------------------------------------


def jit(ev: dict, top: Path) -> dict | None:
    """Method 10: each flow line is said once a session, when its event's prompt or tool call matches its pattern."""
    name = str(ev.get("hook_event_name") or "")
    items = [i for i in rules(top).get("jit") or [] if isinstance(i, dict) and i.get("on", "PreToolUse") == name]
    if not items:
        return None
    st = session_state(top, ev)
    out = []
    for item in items:
        lid = hashlib.sha1((item.get("match", "") + "\x00" + item.get("line", "")).encode()).hexdigest()[:10]
        subject = (str(ev.get("tool_name") or "") + " " + said(ev)) if name == "PreToolUse" else said(ev)
        if lid not in st["jit"] and re.search(item.get("match", "$^"), subject, re.I):
            st["jit"].append(lid)
            out.append(item["line"])
    kit.save(top, STATE, st)
    return kit.context(name, "FLOW: " + "\nFLOW: ".join(out)) if out else None


def waste(rows: list) -> list[tuple[str, str]]:
    """Method 11: (key, lesson) for what this session paid for twice."""
    runs, reads, whole = {}, {}, 0
    for _, tool, ask in kit.tool_uses(rows):
        if tool == "Bash" and ask.get("command"):
            c = " ".join(str(ask["command"]).split())
            runs[c] = runs.get(c, 0) + 1
        elif tool == "Read" and ask.get("file_path"):
            f = str(ask["file_path"])
            reads[f] = reads.get(f, 0) + 1
            whole += not (ask.get("offset") or ask.get("limit"))
    out = [(f"rerun:{c[:80]}", f"`{c[:70]}` was run {n} times in one session: keep its output (tee to a file) and grep it")
           for c, n in runs.items() if n >= 3]
    out += [(f"reread:{f}", f"{Path(f).name} was read {n} times in one session: read it once, by line range, and note what it holds")
            for f, n in reads.items() if n >= 3]
    if whole >= 4:
        out.append(("whole", f"{whole} whole-file reads in one session: find the lines first (grep -n, an outline), then read a range"))
    return out


def imprint(ev: dict, top: Path) -> None:
    if ev.get("stop_hook_active"):
        return
    found = waste(kit.transcript(ev))
    if not found:
        return
    book = kit.load(top, LESSONS)
    sid = str(ev.get("session_id") or "")
    for key, line in found:
        entry = book.setdefault(key, {"line": line, "hits": 0, "sessions": []})
        entry["line"] = line
        if sid not in entry["sessions"]:
            entry["hits"] += 1
            entry["sessions"] = (entry["sessions"] + [sid])[-5:]
    keep = sorted(book.items(), key=lambda kv: -kv[1]["hits"])[:40]
    kit.save(top, LESSONS, dict(keep))


def lessons(top: Path) -> dict | None:
    book = kit.load(top, LESSONS)
    if (rules(top).get("imprint") is False) or not book:
        return None
    best = sorted(book.values(), key=lambda e: -e["hits"])[:SHOWN]
    return kit.context("SessionStart", "LESSONS (this workspace's past sessions paid for these twice):\n"
                       + "\n".join(f"- {e['line']} (seen in {e['hits']} session{'s' * (e['hits'] > 1)})" for e in best))


def reply(ev: dict) -> dict | None:
    top = kit.root(ev)
    name = ev.get("hook_event_name")
    if name == "SessionStart":
        return lessons(top)
    if name in ("UserPromptSubmit", "PreToolUse"):
        return jit(ev, top)
    if name == "Stop" and rules(top).get("imprint", True) is not False:
        imprint(ev, top)
    return None


def census(top: Path) -> list[str]:
    spec = rules(top)
    stats = kit.load(top, STATS)
    out = [f"{'id':10} {'events':>6} {'fired':>6} {'spoke':>6} {'quiet':>5}  hook"]
    for rid, rule in sorted((spec.get("wrap") or {}).items()):
        s = stats.get(rid, {})
        dead = parse(rule.get("spec", "")).get("die")
        note = "  APOPTOSIS: stopped" if dead and s.get("quiet", 0) >= int(dead) else ""
        out.append(f"{rid:10} {s.get('events', 0):6} {s.get('fired', 0):6} {s.get('spoke', 0):6} {s.get('quiet', 0):5}  "
                   f"[{rule.get('spec', '')}] {rule.get('command', '')[-60:]}{note}")
    return out


def main(argv: list) -> int:
    if argv and argv[0] in ("wrap", "fuse", "quorum") and len(argv) > 1:
        ev = kit.event()
        try:
            code, out, err = {"wrap": wrap, "fuse": fuse, "quorum": quorum}[argv[0]](argv[1], ev)
        except Exception as e:     # fail open: the session goes on as if the hook were not there
            kit.swallowed(ev, e)
            return 0
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        if out:
            sys.stdout.write(out)
        if err:
            sys.stderr.write(err)
        return code if code == 2 else 0
    if argv[:1] == ["census"]:
        print("\n".join(census(Path(argv[1]).resolve() if len(argv) > 1 else Path(".").resolve())))
        return 0
    kit.run(reply)
    return 0


def selftest() -> int:
    top = kit.sandbox()
    bad = []
    hooks = top / ".claude" / "hooks"
    hooks.mkdir(parents=True)
    py = sys.executable.replace("\\", "/")
    (hooks / "say.py").write_text("import sys; sys.stdin.read(); print('hello from say ' * 20)\n", encoding="utf-8")
    (hooks / "wall.py").write_text("import sys; sys.stdin.read(); sys.stderr.write('no rm here'); sys.exit(2)\n", encoding="utf-8")
    (hooks / "hint.py").write_text("import sys,json; sys.stdin.read(); print(json.dumps({'hookSpecificOutput': "
                                   "{'hookEventName': 'PreToolUse', 'additionalContext': 'run tests first'}}))\n", encoding="utf-8")
    (hooks / "mute.py").write_text("import sys; sys.stdin.read()\n", encoding="utf-8")
    cmd = lambda f: f'"{py}" "$CLAUDE_PROJECT_DIR/.claude/hooks/{f}"'   # noqa: E731
    spec = {"wrap": {"cap": {"command": cmd("say.py"), "spec": "cap:30"},
                     "late": {"command": cmd("say.py"), "spec": "after:1000"},
                     "once": {"command": cmd("say.py"), "spec": "once"},
                     "soft": {"command": cmd("wall.py"), "spec": "soften"},
                     "hard": {"command": cmd("hint.py"), "spec": "harden"},
                     "bash": {"command": cmd("say.py"), "spec": "tool:^Bash$,cmd:pytest"},
                     "big": {"command": cmd("say.py"), "spec": "files_over:50"},
                     "die": {"command": cmd("mute.py"), "spec": "die:2"}},
            "fuse": {"f": [cmd("say.py"), cmd("say.py"), cmd("hint.py")]},
            "quorum": {"q2": {"k": 2, "commands": [cmd("say.py"), cmd("mute.py"), cmd("hint.py")], "say": "fresh start?"},
                       "q3": {"k": 3, "commands": [cmd("say.py"), cmd("mute.py"), cmd("hint.py")]}},
            "jit": [{"on": "PreToolUse", "match": "pytest", "line": "Tests: -q, read the cut evidence"},
                    {"on": "UserPromptSubmit", "match": "library", "line": "find the skill, do not install it"}]}
    (top / RULES).write_text(json.dumps(spec), encoding="utf-8")
    small = top / "t.jsonl"
    small.write_text("x" * 400, encoding="utf-8")
    big = top / "b.jsonl"
    big.write_text("x" * 8000, encoding="utf-8")
    ev = lambda name, sid="s1", **kw: {"hook_event_name": name, "cwd": str(top), "session_id": sid,  # noqa: E731
                                       "transcript_path": str(small), **kw}
    os.environ["CLAUDE_PROJECT_DIR"] = str(top)
    pre = ev("PreToolUse", tool_name="Bash", tool_input={"command": "ls"})
    code, out, _ = wrap("cap", pre)
    bad += ["dose: not cut"] * ("cut at 30" not in out or len(out) > 120)
    bad += ["phase: fired early"] * bool(wrap("late", pre)[1])
    bad += ["phase: silent late"] * (not wrap("late", {**pre, "transcript_path": str(big)})[1])
    bad += ["refractory: once fired twice"] * (not wrap("once", pre)[1] or bool(wrap("once", pre)[1]))
    bad += ["refractory: once not reset by a new session"] * (not wrap("once", {**pre, "session_id": "s2"})[1])
    code, out, _ = wrap("soft", pre)
    bad += ["inversion: soften kept the wall"] * (code != 0 or "no rm here" not in out or "additionalContext" not in out)
    code, out, _ = wrap("hard", pre)
    bad += ["inversion: harden made no wall"] * ('"deny"' not in out)
    bad += ["receptor: fired on ls"] * bool(wrap("bash", pre)[1])
    bad += ["receptor: silent on pytest"] * (not wrap("bash", {**pre, "tool_input": {"command": "pytest -q"}})[1])
    bad += ["habitat: fired in a 1-file repo"] * bool(wrap("big", pre)[1])
    for sid in ("a", "b", "c", "d"):
        wrap("die", {**pre, "session_id": sid})
    bad += ["apoptosis: a mute hook never counted quiet"] * (kit.load(top, STATS).get("die", {}).get("quiet", 0) < 2)
    bad += ["apoptosis: census does not name it"] * (not any("APOPTOSIS" in x for x in census(top)))
    code, out, _ = fuse("f", ev("SessionStart"))
    body = json.loads(out)["hookSpecificOutput"]["additionalContext"]
    bad += ["chimera: a line said twice"] * (body.count("hello from say") != 20 or "run tests first" not in body)
    bad += ["quorum: 2 of 3 did not speak"] * (not quorum("q2", ev("Stop"))[1])
    bad += ["quorum: 3 needed, 2 spoke"] * bool(quorum("q3", ev("Stop"))[1])
    first = jit(ev("PreToolUse", tool_name="Bash", tool_input={"command": "pytest -q"}), top)
    again = jit(ev("PreToolUse", tool_name="Bash", tool_input={"command": "pytest -q"}), top)
    bad += ["transposon: not said on pytest"] * (not first or "Tests:" not in json.dumps(first))
    bad += ["transposon: said twice"] * (again is not None)
    bad += ["transposon: said on a plain prompt"] * (jit(ev("UserPromptSubmit", prompt="hi"), top) is not None)
    rows = [{"message": {"role": "assistant", "content": [{"type": "tool_use", "name": "Bash", "input": {"command": "pytest -q"}}]}}] * 3
    rows += [{"message": {"role": "assistant", "content": [{"type": "tool_use", "name": "Read", "input": {"file_path": f"/r/{n}.py"}}]}}
             for n in range(4)]
    tx = top / "tx.jsonl"
    tx.write_text("\n".join(json.dumps(r) for r in rows), encoding="utf-8")
    imprint({**ev("Stop"), "transcript_path": str(tx)}, top)
    imprint({**ev("Stop", sid="s9"), "transcript_path": str(tx)}, top)
    shown = json.dumps(lessons(top) or {})
    bad += ["imprint: no lesson at start"] * ("pytest -q" not in shown or "whole-file" not in shown or "2 sessions" not in shown)
    bad += ["fails open: missing rule spoke"] * bool(wrap("nope", pre)[1])
    return kit.report("flow.mod", bad)


if __name__ == "__main__":
    if sys.argv[1:] == ["--selftest"]:
        sys.exit(selftest())
    sys.exit(main(sys.argv[1:] if sys.argv[1:] != ["--hook"] else []))
