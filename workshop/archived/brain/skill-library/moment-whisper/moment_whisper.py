"""moment_whisper - name the existing skill at the moment a tool call needs it (2026-10-24).

Since 2026-10-23 almost every skill is name-only in Claude's listing and the only discovery hook reads the PROMPT.
The moment a skill matters is mid-task ("about to Write reg_tests.py"), so this hook reads the TOOL CALL.

  PostToolUse  hint rules: prints {"hookSpecificOutput": {"hookEventName": "PostToolUse", "additionalContext": ...}}
               naming the skill, exit 0. Each rule at most once per session per GAP seconds.
  PreToolUse   hazard rules (only rebase-then-push on one Bash line): reason on stderr, exit 2. Never rate-limited.

Rules live in rules.json next to this file. Any error exits 0 silently (fail open).

    python moment_whisper.py < hook-event.json          (the hook; event taken from hook_event_name)
    python moment_whisper.py --explain "<command or path>"
    python moment_whisper.py --replay TRANSCRIPT.jsonl [--show RULE_ID]   (read-only: how often each rule fires)
    python moment_whisper.py --selftest
"""
from __future__ import annotations

import json
import os
import re
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
RULES = HERE / "rules.json"
SKILLS = HERE.parent
GAP = 1800  # seconds: one rule fires at most once per session per 30 minutes
STATE = Path(os.environ.get("LOCALAPPDATA") or os.environ.get("TEMP") or HERE) / "Temp" / "moment-whisper"
FLAGS = re.IGNORECASE


# ---------------------------------------------------------------- rules
def load_rules(path: Path = RULES) -> dict:
    data = json.loads(path.read_text(encoding="utf-8-sig"))
    for r in data["rules"]:
        r["_tool"] = re.compile(r["tool"])
        r["_match"] = [(f, re.compile(p, FLAGS)) for f, p in r["match"].items()]
    return data


def field_text(tool_input: dict, field: str) -> str:
    if field == "__keys__":
        return " ".join(str(k) for k in tool_input)
    if field == "any":
        return "\n".join(v for v in tool_input.values() if isinstance(v, str))
    v = tool_input.get(field)
    return v if isinstance(v, str) else ""


# ---------------------------------------------------------------- hazard checks
_QUOTED = re.compile(r"'[^']*'|\"(?:\\.|[^\"\\])*\"")
_HEREDOC = re.compile(r"<<-?\s*['\"]?(\w+)['\"]?[^\n]*\n[\s\S]*?\n\s*\1\b")
_GIT = r"\bgit(?:\s+(?:-C\s+\S+|-c\s+\S+|--?[\w-]+(?:=\S+)?))*\s+"
_REBASE = re.compile(_GIT + r"(rebase|pull)\b")
_PUSH = re.compile(_GIT + r"push\b")
_REDIR = re.compile(r"\d*>&\d*|&>")


def rebase_then_push(command: str) -> bool:
    """True when a git rebase/pull is followed on the same command by git push with ; | || & or a newline between."""
    text = _HEREDOC.sub(" ", command)
    text = _QUOTED.sub("''", text)
    for m in _REBASE.finditer(text):
        p = _PUSH.search(text, m.end())
        if not p:
            continue
        between = _REDIR.sub(" ", text[m.end():p.start()])
        own_pipeline = between.split("&&", 1)[0]  # a pipe AFTER the first && belongs to a later stage: harmless
        if "|" in own_pipeline or re.search(r"[;\n]|\|\||(?<!&)&(?!&)", between):
            return True
    return False


CHECKS = {"rebase_then_push": rebase_then_push}


# ---------------------------------------------------------------- matching
def fires(rule: dict, event: dict, hook_event: str | None) -> bool:
    if hook_event and rule["event"] != hook_event:
        return False
    if not rule["_tool"].search(str(event.get("tool_name") or "")):
        return False
    ti = event.get("tool_input") or {}
    if not isinstance(ti, dict):
        return False
    for field, rx in rule["_match"]:
        text = field_text(ti, field)
        if rule.get("strip_quotes"):  # match only the shell words, not quoted patterns or messages
            text = _QUOTED.sub("''", _HEREDOC.sub(" ", text))
        if not rx.search(text):
            return False
    check = rule.get("check")
    if check:
        return CHECKS[check](field_text(ti, "command"))
    return True


def allowed(rule_id: str, session: str, now: float, state_dir: Path) -> bool:
    """Rate limit: True (and records the time) if rule_id has not fired in this session within GAP seconds."""
    state_dir.mkdir(parents=True, exist_ok=True)
    f = state_dir / (re.sub(r"[^\w-]", "_", session)[:60] + ".json")
    try:
        seen = json.loads(f.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        seen = {}
    if rule_id in seen and now - float(seen[rule_id]) < GAP:
        return False
    seen[rule_id] = now
    f.write_text(json.dumps(seen), encoding="utf-8")
    return True


def handle(event: dict, rules: dict, now: float | None = None, state_dir: Path | None = None) -> tuple[int, str, str]:
    """(exit code, stdout, stderr) for one hook event."""
    now = time.time() if now is None else now
    state_dir = STATE if state_dir is None else state_dir
    hook_event = str(event.get("hook_event_name") or "PostToolUse")
    session = str(event.get("session_id") or "nosession")
    hazards, hints = [], []
    for r in rules["rules"]:
        if not fires(r, event, hook_event):
            continue
        (hazards if r["kind"] == "hazard" else hints).append(r)
    if hook_event == "PreToolUse" and hazards:
        r = hazards[0]
        return 2, "", f"moment-whisper {r['id']} (see {', '.join(r['skills'])}): {r['hint']}"
    lines = [f"moment-whisper: {' + '.join(r['skills'])} exists for this - {r['hint']}"
             for r in hints if allowed(r["id"], session, now, state_dir)]
    if not lines:
        return 0, "", ""
    out = {"hookSpecificOutput": {"hookEventName": hook_event, "additionalContext": " | ".join(lines)}}
    return 0, json.dumps(out), ""


def main(argv: list[str]) -> int:
    if argv[:1] == ["--selftest"]:
        return selftest()
    if argv[:1] == ["--explain"] and len(argv) > 1:
        return explain(" ".join(argv[1:]))
    if argv[:1] == ["--replay"] and len(argv) > 1:
        return replay(Path(argv[1]), argv[3] if argv[2:3] == ["--show"] and len(argv) > 3 else None)
    try:
        raw = sys.stdin.buffer.read().decode("utf-8-sig", errors="replace")
        code, out, err = handle(json.loads(raw or "{}"), load_rules())
        if out:
            print(out)
        if err:
            print(err, file=sys.stderr)
        return code
    except Exception:  # noqa: BLE001 - fail open: a hint hook must never stop real work by crashing
        return 0


# ---------------------------------------------------------------- explain / replay
def pseudo_events(s: str) -> list[dict]:
    return [
        {"tool_name": "Bash", "tool_input": {"command": s}},
        {"tool_name": "PowerShell", "tool_input": {"command": s}},
        {"tool_name": "Write", "tool_input": {"file_path": s, "content": s}},
        {"tool_name": "Edit", "tool_input": {"file_path": s, "old_string": "", "new_string": s}},
    ]


def explain(s: str) -> int:
    rules = load_rules()
    hit = 0
    for ev in pseudo_events(s):
        for r in rules["rules"]:
            if fires(r, ev, None):
                hit += 1
                print(f"{r['id']} {r['kind']:6} as {ev['tool_name']:10} -> {', '.join(r['skills'])}: {r['hint']}")
    if not hit:
        print("no rule fires")
    return 0


def replay(transcript: Path, show: str | None = None) -> int:
    """Count, read-only, how often each rule would have fired on the tool calls in a transcript (no rate limit).
    With show=RULE_ID also print the first 160 characters of each matching call's input."""
    rules = load_rules()
    counts = {r["id"]: 0 for r in rules["rules"]}
    first: dict[str, int] = {}
    calls = 0
    with open(transcript, encoding="utf-8", errors="replace") as fh:
        for n, line in enumerate(fh, 1):
            if '"tool_use"' not in line:
                continue
            try:
                rec = json.loads(line)
            except ValueError:
                continue
            for b in (rec.get("message") or {}).get("content") or []:
                if not (isinstance(b, dict) and b.get("type") == "tool_use"):
                    continue
                calls += 1
                ev = {"tool_name": b.get("name"), "tool_input": b.get("input") or {}}
                for r in rules["rules"]:
                    if fires(r, ev, None):
                        counts[r["id"]] += 1
                        first.setdefault(r["id"], n)
                        if r["id"] == show:
                            print(f"L{n} {ev['tool_name']}: {json.dumps(ev['tool_input'])[:160]}")
    print(f"{calls} tool calls in {transcript.name}")
    for r in rules["rules"]:
        at = f" (first L{first[r['id']]})" if r["id"] in first else ""
        print(f"{r['id']} {r['kind']:6} {counts[r['id']]:4}{at}  {', '.join(r['skills'])}")
    return 0


# ---------------------------------------------------------------- selftest
def validate(rules: dict, skills_dir: Path = SKILLS) -> list[str]:
    """Problems with a rule table: bad fields, unknown skills, missing check, pos not firing, neg firing."""
    bad = []
    pending = set(rules.get("pending") or [])
    ids = set()
    for r in rules["rules"]:
        rid = r.get("id", "?")
        if rid in ids:
            bad.append(f"{rid}: duplicate id")
        ids.add(rid)
        for k in ("event", "tool", "match", "skills", "hint", "why", "kind", "pos", "neg"):
            if k not in r:
                bad.append(f"{rid}: missing {k}")
        if r.get("event") not in ("PreToolUse", "PostToolUse"):
            bad.append(f"{rid}: event {r.get('event')!r}")
        if r.get("kind") == "hazard" and (r.get("event") != "PreToolUse" or r.get("check") not in CHECKS):
            bad.append(f"{rid}: hazard needs PreToolUse and a known check")
        if r.get("kind") == "hint" and r.get("event") != "PostToolUse":
            bad.append(f"{rid}: hint rules are PostToolUse")
        for s in r.get("skills") or []:
            if s not in pending and not (skills_dir / s / "SKILL.md").is_file():
                bad.append(f"{rid}: skill {s} has no folder")
        try:
            if not fires(r, r["pos"], r["event"]):
                bad.append(f"{rid}: pos example does not fire")
            if fires(r, r["neg"], r["event"]):
                bad.append(f"{rid}: neg example fires")
        except Exception as e:  # noqa: BLE001
            bad.append(f"{rid}: {type(e).__name__} {e}")
    return bad


def selftest() -> int:
    import tempfile
    ok = True
    results = []

    def check(cond: bool, what: str):
        nonlocal ok
        ok = ok and cond
        results.append(f"{'PASS' if cond else 'FAIL'} {what}")

    rules = load_rules()
    problems = validate(rules)
    check(not problems, f"{len(rules['rules'])} rules: pos fires, neg silent, skills exist" +
          ("" if not problems else " -> " + "; ".join(problems)))

    hz = [
        ("git rebase origin/main && git push", False),
        ("git pull --rebase && git push origin HEAD:main", False),
        ("git rebase -q origin/main && grep -c x f; git push -q origin HEAD:main", True),
        ("git rebase origin/main 2>&1 | tail -1 && git push", True),
        ("git pull\ngit push", True),
        ("git -C repo rebase origin/main || true; git -C repo push", True),
        ("git commit -m \"then git rebase; git push\" && git push", False),
        ("git rebase origin/main 2>&1 && git push", False),
        ("git push; git rebase origin/main", False),
        ("git rebase -q origin/main && grep -o x f | tr a b && git push 2>&1 | tail -1", False),
        ("git rebase origin/main && make || echo skip && git push", True),
        ("git rebase origin/main & git push", True),
    ]
    for cmd, want in hz:
        check(rebase_then_push(cmd) is want, f"hazard {'blocks' if want else 'passes'}: {cmd!r}")

    with tempfile.TemporaryDirectory() as t:
        sd = Path(t) / "state"
        pos = dict(rules["rules"][0]["pos"], hook_event_name="PostToolUse", session_id="s1")
        c1, o1, _ = handle(pos, rules, now=1000.0, state_dir=sd)
        doc = json.loads(o1) if o1 else {}
        check(c1 == 0 and doc.get("hookSpecificOutput", {}).get("additionalContext", "").startswith("moment-whisper: "),
              "hint prints PostToolUse additionalContext, exit 0")
        check(handle(pos, rules, now=1000.0 + 60, state_dir=sd)[1] == "", "rate limit: same rule silent inside 30 min")
        check(handle(pos, rules, now=1000.0 + GAP + 1, state_dir=sd)[1] != "", "rate limit: fires again after 30 min")
        check(handle(dict(pos, session_id="s2"), rules, now=1000.0 + 60, state_dir=sd)[1] != "",
              "rate limit is per session")
        hzev = dict(next(r for r in rules["rules"] if r["kind"] == "hazard")["pos"],
                    hook_event_name="PreToolUse", session_id="s1")
        c2, _, e2 = handle(hzev, rules, now=1.0, state_dir=sd)
        c3, _, _ = handle(hzev, rules, now=2.0, state_dir=sd)
        check(c2 == 2 and "&&" in e2 and c3 == 2, "hazard exits 2 with an && reason, every time")
        check(handle(dict(hzev, hook_event_name="PostToolUse"), rules, now=1.0, state_dir=sd)[0] == 0,
              "hazard does not fire on PostToolUse")

        # malformed input through the real entry point: must exit 0, print nothing
        import io
        saved_in, saved_out = sys.stdin, sys.stdout
        try:
            for raw in (b"{not json", b"", b"\xef\xbb\xbf[1,2]", b'{"tool_name": "Bash", "tool_input": "str"}'):
                sys.stdin = io.TextIOWrapper(io.BytesIO(raw), encoding="utf-8")
                sys.stdout = io.StringIO()
                rc = main([])
                printed = sys.stdout.getvalue()
                sys.stdout = saved_out
                check(rc == 0 and printed == "", f"malformed input {raw[:12]!r} exits 0 silently")
            bom = b"\xef\xbb\xbf" + json.dumps(dict(hzev)).encode()
            sys.stdin = io.TextIOWrapper(io.BytesIO(bom), encoding="utf-8")
            sys.stderr, saved_err = io.StringIO(), sys.stderr
            rc = main([])
            sys.stderr = saved_err
            check(rc == 2, "UTF-8 BOM input (PowerShell) still decodes and blocks")
        finally:
            sys.stdin, sys.stdout = saved_in, saved_out

        # planted bugs: each must make validate() complain
        planted = 0
        caught = 0
        for name, mutate in (
            ("R01 regex broken", lambda d: d["rules"][0]["match"].update(file_path="reg_NEVER\\.py$")),
            ("R09 strip_quotes dropped", lambda d: d["rules"][8].pop("strip_quotes")),
            ("skill renamed", lambda d: d["rules"][0].update(skills=["tests-json-registar"])),
            ("hazard check dropped", lambda d: d["rules"][-1].pop("check")),
        ):
            d = json.loads(RULES.read_text(encoding="utf-8-sig"))
            mutate(d)
            p = Path(t) / "planted.json"
            p.write_text(json.dumps(d), encoding="utf-8")
            planted += 1
            try:
                caught += bool(validate(load_rules(p)))
            except Exception:  # noqa: BLE001 - a crash in validate also counts as caught
                caught += 1
        check(caught == planted, f"planted {planted}, caught {caught}")

        # speed: 50 hook runs in-process (load rules + handle), the work each hook call does
        ev = dict(rules["rules"][4]["pos"], hook_event_name="PostToolUse", session_id="speed")
        t0 = time.perf_counter()
        for i in range(50):
            handle(ev, load_rules(), now=float(i), state_dir=sd)
        ms = (time.perf_counter() - t0) * 1000 / 50
        check(ms < 100, f"speed: {ms:.2f} ms per call (load + match + state), 50 runs")

    print("\n".join(results))
    print(f"{'PASS' if ok else 'FAIL'} moment_whisper selftest ({sum(r.startswith('PASS') for r in results)}/{len(results)})")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
