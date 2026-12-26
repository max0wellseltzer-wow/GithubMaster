"""hook_canary.py: what each hook event really receives, and what a hook's answer really does, on this CLI version.

    python -B workshop/bench/hook_canary.py [--dir FOLDER] [--model haiku]   seven tiny live runs, the table, the diff
    python -B workshop/bench/hook_canary.py --no-write                       print only; hook-fields.txt is left
    python -B workshop/bench/hook_canary.py --selftest                       no CLI, no tokens

Why: every piece reads hook field names that move between CLI versions (the four cold-return fields on a resume,
PostCompact, PostToolBatch were found by r26's logging hook). This reruns that probe: a logging hook on every
event of this build's hook table (from cli_levers' map in levers.txt, or a scan) in a throwaway folder, then
seven `claude -p` runs on haiku (about $0.03 together):

    start      a fresh one-word run                     SessionStart:startup, UserPromptSubmit, Stop, SessionEnd
    resume     --resume of it                           SessionStart:resume and its cold fields
    compact    /compact sent into it                    PreCompact, PostCompact, SessionStart:compact
    clear      /clear sent into it                      SessionEnd:clear, SessionStart:clear
    block      UserPromptSubmit answers decision block  effect: no model call, cost 0
    deny       PreToolUse(Bash) answers deny            effect: the command is refused
    rewrite    PreToolUse(Read) answers updatedInput    effect: the model reads the other file

hook-fields.txt (beside this file) holds one block per CLI version in cli_levers' format: `fields <event[:qualifier]>
<count> <stdin keys>` and `effect <name> <1|0> <what was seen>`. Each run prints the diff against the stored block
of the same version, else the newest older one: an event that came or went, a key that came or went, an effect
that changed. The folder (default: a new one under the system temp) is kept for reading; no log holds a secret:
the hook stores stdin and the names (not values) of CLAUDE* variables.
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[1] / "loadout")]
import cli_levers  # noqa: E402
import settings_merge  # noqa: E402

FIELDS = HERE / "hook-fields.txt"
QUALIFIERS = ("source", "reason", "trigger", "tool_name", "notification_type")
# The logging hook written into the throwaway folder: stdin to hooklog.jsonl, an answer from respond.json by
# "<event>:<qualifier>" or "<event>". Fails open: any error is a silent exit 0.
HOOK = r'''import json, os, sys, time
try:
    raw = sys.stdin.read()
    d = os.environ.get("CLAUDE_PROJECT_DIR") or os.getcwd()
    try:
        j = json.loads(raw)
    except ValueError:
        j = {"_raw": raw[:2000]}
    names = sorted(k for k in os.environ if k.startswith("CLAUDE"))
    with open(os.path.join(d, "hooklog.jsonl"), "a", encoding="utf-8") as f:
        f.write(json.dumps({"t": time.time(), "stdin": j, "env": names}) + "\n")
    try:
        resp = json.load(open(os.path.join(d, "respond.json"), encoding="utf-8"))
    except (OSError, ValueError):
        resp = {}
    ev = j.get("hook_event_name", "")
    r = None
    for q in ("source", "reason", "trigger", "tool_name"):
        if j.get(q) and ev + ":" + str(j.get(q)) in resp:
            r = resp[ev + ":" + str(j.get(q))]
    r = resp.get(ev) if r is None else r
    if r is not None and not (ev == "Stop" and j.get("stop_hook_active")):
        print(json.dumps(r))
except Exception:
    pass
'''
SCENES = [
    ("start", "Reply with the single word OK.", [], {}),
    ("resume", "Reply with the single word OK.", ["resume"], {}),
    ("compact", "/compact", ["resume"], {}),
    ("clear", "/clear", ["resume"], {}),
    ("block", "Reply with the single word OK.", [], {"UserPromptSubmit": {"decision": "block", "reason": "CANARY-HOLD: held by a hook."}}),
    ("deny", "Use the Bash tool to run exactly: echo canary-41 . Then reply DONE.", [],
     {"PreToolUse:Bash": {"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny",
                                                 "permissionDecisionReason": "CANARY-DENY-77: refused by a hook."}}}),
    ("rewrite", "Use the Read tool on the file a.txt in this folder and reply with the one word it holds.", [],
     {"PreToolUse:Read": {"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "allow",
                                                 "updatedInput": {"file_path": "@B"}}}}),
]


def version() -> str:
    try:
        done = subprocess.run([shutil.which("claude") or "claude", "--version"], capture_output=True, text=True, timeout=60)
        return done.stdout.split()[0]
    except (OSError, IndexError, subprocess.SubprocessError):
        return "unknown"


def events(ver: str) -> list[str]:
    """This build's hook table: cli_levers' stored map for this version, else a scan of the binary."""
    have = cli_levers.stored(cli_levers.LEVERS).get(ver)
    if have:
        return sorted(n for (k, n), (_, text) in have["rows"].items() if k == "event" and text)
    path = cli_levers.binary()
    return sorted(cli_levers.scan(path)["events"]) if path else list(cli_levers.SEED["event"])


def prepare(folder: Path, names: list[str]) -> None:
    """A throwaway project: git, two small files, the logging hook on every event."""
    folder.mkdir(parents=True, exist_ok=True)
    subprocess.run(["git", "init", "-q", str(folder)], capture_output=True)
    (folder / "a.txt").write_text("APPLE\n", encoding="utf-8")
    (folder / "b.txt").write_text("BANANA\n", encoding="utf-8")
    (folder / "hooklog.jsonl").unlink(missing_ok=True)   # a reused --dir must not feed the last run's log into scene one
    hook =folder / ".claude" / "hooks" / "canary_hook.py"
    hook.parent.mkdir(parents=True, exist_ok=True)
    hook.write_text(HOOK, encoding="utf-8")
    command = f'python3 -B "{hook}"'
    settings_merge.merge(folder, hooks={e: [{"hooks": [{"type": "command", "command": command}]}] for e in names})


def claude(folder: Path, prompt: str, extra: list[str], model: str) -> list[dict]:
    """One headless run; its stream-json rows."""
    env = {k: v for k, v in os.environ.items() if k != "CLAUDE_PROJECT_DIR"}
    done = subprocess.run([shutil.which("claude") or "claude", "-p", prompt, "--model", model, "--setting-sources",
                           "project,local", "--output-format", "stream-json", "--verbose", "--max-turns", "4", *extra],
                          cwd=folder, capture_output=True, text=True, encoding="utf-8", errors="replace", env=env, timeout=600)
    rows = []
    for line in done.stdout.splitlines():
        try:
            rows.append(json.loads(line))
        except ValueError:
            pass
    return rows


def hooklog(folder: Path, start: int) -> tuple[list[dict], int]:
    path = folder / "hooklog.jsonl"
    lines = path.read_text(encoding="utf-8").splitlines() if path.is_file() else []
    out = []
    for line in lines[start:]:
        try:
            out.append(json.loads(line)["stdin"])
        except (ValueError, KeyError):
            pass
    return out, len(lines)


def label(stdin: dict) -> str:
    ev = str(stdin.get("hook_event_name") or "?")
    for q in QUALIFIERS:
        if stdin.get(q):
            return f"{ev}:{stdin[q]}" if q != "tool_name" else f"{ev}[{stdin[q]}]"
    return ev


def effects(scene: str, rows: list[dict], seen: list[dict]) -> dict[str, tuple[int, str]]:
    result = next((r for r in reversed(rows) if r.get("type") == "result"), {})
    said = str(result.get("result") or "")
    labels = {label(s) for s in seen}
    if scene == "start":
        return {"start fires SessionStart:startup": (int("SessionStart:startup" in labels), "")}
    if scene == "resume":
        cold = next((s for s in seen if label(s) == "SessionStart:resume"), {})
        keys = [k for k in ("seconds_since_last_response", "context_tokens", "prompt_cache_likely_expired",
                            "estimated_cache_write_usd") if k in cold]
        return {"resume carries the four cold fields": (int(len(keys) == 4), ",".join(keys))}
    if scene == "compact":
        boundary = any(r.get("type") == "system" and r.get("subtype") == "compact_boundary" for r in rows)
        return {"compact: boundary row": (int(boundary), ""),
                "compact: PostCompact carries compact_summary": (int(any(label(s).startswith("PostCompact") and "compact_summary" in s for s in seen)), "")}
    if scene == "clear":
        return {"clear: SessionEnd:clear then SessionStart:clear": (int({"SessionEnd:clear", "SessionStart:clear"} <= labels), "")}
    if scene == "block":
        free = result.get("num_turns") == 0 and not result.get("total_cost_usd")
        held = "UserPromptSubmit" in labels          # else "Stop not fired" would hold for a run that never started
        return {"block: no model call, cost 0": (int(free and held), f"turns {result.get('num_turns')} cost {result.get('total_cost_usd')}"),
                "block: Stop not fired": (int(held and not any(l.startswith("Stop") for l in labels)), "")}
    if scene == "deny":
        # a -p run can refuse Bash on its own (permission mode); only the hook's reason text proves the hook did it
        denied = "CANARY-DENY-77" in json.dumps([r for r in rows if r.get("type") == "user"])
        return {"deny: the command is refused": (int(denied), f"denials {len(result.get('permission_denials') or [])}")}
    if scene == "rewrite":
        return {"rewrite: updatedInput reads the other file": (int("BANANA" in said.upper()), said[:40].replace("\t", " "))}
    return {}


def canary(folder: Path, model: str = "haiku", run=claude, names: list[str] | None = None) -> tuple[dict, float]:
    """(kind, name) -> (count, text) for every event seen and every effect, and the cost of the runs."""
    prepare(folder, names or events(version()))
    keys: dict[str, set] = {}
    rows_out: dict = {}
    session, cost, at = "", 0.0, 0
    for scene, prompt, extra, respond in SCENES:
        text = json.dumps(respond).replace('"@B"', json.dumps(str(folder / "b.txt")))
        (folder / "respond.json").write_text(text, encoding="utf-8")
        args = ["--resume", session] if extra == ["resume"] and session else []
        rows = run(folder, prompt, args, model)
        seen, at = hooklog(folder, at)
        if scene == "start":
            session = next((r.get("session_id") for r in rows if r.get("session_id")), "")
        cost += sum(float(r.get("total_cost_usd") or 0) for r in rows if r.get("type") == "result")
        for s in seen:
            keys.setdefault(label(s), set()).update(s)
        for name, value in effects(scene, rows, seen).items():
            rows_out[("effect", name)] = value
    (folder / "respond.json").write_text("{}", encoding="utf-8")
    for name, have in keys.items():
        rows_out[("fields", name)] = (len(have), ",".join(sorted(have)))
    return rows_out, cost


def diff(old: dict, new: dict) -> list[str]:
    lines = []
    for key in sorted(set(old) | set(new)):
        (oc, ot), (nc, nt) = old.get(key, (None, "")), new.get(key, (None, ""))
        if oc is None or nc is None:
            lines.append(f"{'+' if oc is None else '-'} {key[0]} {key[1]}" + (f": {nt or ot}" if key[0] == "fields" else ""))
        elif key[0] == "fields" and ot != nt:
            a, b = set(ot.split(",")), set(nt.split(","))
            lines.append(f"~ fields {key[1]}: " + " ".join([f"+{k}" for k in sorted(b - a)] + [f"-{k}" for k in sorted(a - b)]))
        elif key[0] == "effect" and oc != nc:
            lines.append(f"~ effect {key[1]}: {oc} -> {nc} ({nt})")
    return lines


def record(rows: dict, ver: str, store: Path, keep: bool, where: str) -> list[str]:
    have = cli_levers.stored(store)
    base = have.get(ver) or next((have[v] for v in sorted(have, key=cli_levers.vkey, reverse=True)
                                  if cli_levers.vkey(v) < cli_levers.vkey(ver)), None)
    changes = diff(base["rows"], rows) if base else []
    if keep:
        cli_levers.write(store, ver, f"## {ver} {time.strftime('%Y-%m-%d')} {where}", rows)
    return [f"diff against {base['head'][3:] if base else '(nothing stored)'}: {len(changes)} change{'s' * (len(changes) != 1)}"] \
        + ["  " + c for c in changes]


def selftest() -> int:
    bad = []
    tmp = Path(tempfile.mkdtemp())
    try:
        folder = tmp / "f"
        prepare(folder, ["SessionStart", "PreToolUse"])
        settings = json.loads((folder / ".claude" / "settings.json").read_text(encoding="utf-8"))
        bad += ["the hook is not on every event asked"] * (sorted(settings.get("hooks", {})) != ["PreToolUse", "SessionStart"])
        (folder / "respond.json").write_text(json.dumps({"PreToolUse:Read": {"x": 1}}), encoding="utf-8")
        hook = folder / ".claude" / "hooks" / "canary_hook.py"
        env = {**os.environ, "CLAUDE_PROJECT_DIR": str(folder)}
        done = subprocess.run([sys.executable, "-B", str(hook)], input=json.dumps(
            {"hook_event_name": "PreToolUse", "tool_name": "Read", "session_id": "s"}), capture_output=True, text=True, env=env)
        bad += [f"the hook answered {done.stdout!r}"] * (done.stdout.strip() != '{"x": 1}')
        seen, _ = hooklog(folder, 0)
        bad += ["the hook did not log stdin"] * (not seen or seen[0].get("session_id") != "s")

        def fake(f, prompt, extra, model, drop=False):
            log = (f / "hooklog.jsonl").open("a", encoding="utf-8")
            resp = json.loads((f / "respond.json").read_text(encoding="utf-8"))
            sid = "S2" if prompt == "/clear" else "S1"
            fire = [{"hook_event_name": "SessionStart", "source": "resume" if extra else "startup",
                     **({"seconds_since_last_response": 3, "context_tokens": 9, "prompt_cache_likely_expired": False,
                         "estimated_cache_write_usd": 0.1} if extra and not drop else {})}]
            rows = [{"type": "system", "subtype": "init", "session_id": sid}]
            if prompt == "/compact":
                fire += [{"hook_event_name": "PreCompact", "trigger": "manual"}, {"hook_event_name": "PostCompact", "trigger": "manual", "compact_summary": "s"}]
                rows.append({"type": "system", "subtype": "compact_boundary"})
            elif prompt == "/clear":
                fire += [{"hook_event_name": "SessionEnd", "reason": "clear"}, {"hook_event_name": "SessionStart", "source": "clear"}]
            elif "UserPromptSubmit" in resp:
                fire.append({"hook_event_name": "UserPromptSubmit", "prompt": prompt})
                rows.append({"type": "result", "num_turns": 0, "total_cost_usd": 0})
            elif "Bash" in prompt:
                fire.append({"hook_event_name": "PreToolUse", "tool_name": "Bash", "tool_input": {}})
                why = json.dumps(resp.get("PreToolUse:Bash", {}).get("hookSpecificOutput", {}).get("permissionDecisionReason", "denied by mode"))
                rows.append({"type": "user", "message": {"content": [{"type": "tool_result", "content": why}]}})
                rows.append({"type": "result", "num_turns": 2, "total_cost_usd": 0.004, "permission_denials": [{}]})
            else:
                rows.append({"type": "result", "num_turns": 1, "total_cost_usd": 0.003, "result": "BANANA" if "Read" in prompt else "OK"})
            for s in fire:
                log.write(json.dumps({"stdin": {"session_id": sid, "cwd": str(f), **s}}) + "\n")
            log.close()
            return rows
        store = tmp / "hook-fields.txt"
        rows, cost = canary(tmp / "g", run=fake, names=["SessionStart"])
        bad += [f"effects not all seen: {[k for k, v in rows.items() if k[0] == 'effect' and not v[0]]}"] * \
            any(not v[0] for k, v in rows.items() if k[0] == "effect")
        bad += [f"cost {cost}"] * (abs(cost - 0.013) > 1e-9)
        record(rows, "9.0.1", store, True, "fake")
        again, _ = canary(tmp / "h", run=fake, names=["SessionStart"])
        lines = record(again, "9.0.1", store, True, "fake")
        bad += [f"an unchanged rerun gave a diff: {lines}"] * (lines[0].split(": ")[-1] != "0 changes")
        moved, _ = canary(tmp / "i", run=lambda *a: fake(*a, drop=True), names=["SessionStart"])
        lines = record(moved, "9.0.2", store, True, "fake")
        bad += [f"a dropped cold field was not shown: {lines}"] * (not any("-context_tokens" in l for l in lines)
                                                                   or not any("cold fields: 1 -> 0" in l for l in lines))
        bad += ["hook-fields.txt does not hold both versions"] * (sorted(cli_levers.stored(store)) != ["9.0.1", "9.0.2"])
        reused, _ = canary(tmp / "g", run=fake, names=["SessionStart"])
        bad += ["a reused folder fed the last run's log into scene one"] * \
            (reused != rows or hooklog(tmp / "g", 0)[1] != hooklog(tmp / "h", 0)[1])
        mode = [{"type": "user", "message": {"content": [{"type": "tool_result", "content": "denied by mode"}]}},
                {"type": "result", "permission_denials": [{}]}]
        bad += ["a deny the hook did not give counted as the hook's"] * effects("deny", mode, [])["deny: the command is refused"][0]
        bad += ["Stop not fired counted for a block run that never fired"] * effects("block", [], [])["block: Stop not fired"][0]
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    for item in bad:
        print("  " + item)
    print("HOOK CANARY FAILED" if bad else "HOOK CANARY OK (hook logs and answers, seven scenes, effects, stored diff, empty rerun)")
    return 1 if bad else 0


def main(argv: list[str]) -> int:
    if "--selftest" in argv:
        return selftest()
    wrong = [a for a in argv if a.startswith("-") and a not in ("--dir", "--model", "--no-write")]
    if wrong:                                   # what follows starts paid sessions: never on a misspelled word
        print(f"hook_canary: {wrong[0]} is no option of it (--dir, --model, --no-write, --selftest, --help)")
        return 2
    folder = Path(argv[argv.index("--dir") + 1]) if "--dir" in argv else Path(tempfile.mkdtemp(prefix="hook-canary-"))
    model = argv[argv.index("--model") + 1] if "--model" in argv else "haiku"
    ver = version()
    names = events(ver)
    rows, cost = canary(folder.resolve(), model, names=names)
    print(f"hook_canary: CLI {ver}, {len(names)} events hooked, {len(SCENES)} runs on {model}, ${cost:.4f}, folder {folder}")
    for (kind, name), (count, text) in sorted(rows.items()):
        print(f"  {kind:<6} {name:<48} {count:>3}  {text[:150]}")
    print("\n".join(record(rows, ver, FIELDS, "--no-write" not in argv, f"{model}, {len(SCENES)} runs, ${cost:.4f}")))
    return 0


if __name__ == "__main__":
    if sys.argv[1:2] in (["--help"], ["-h"]):
        sys.exit(print(__doc__))
    sys.exit(main(sys.argv[1:]))
