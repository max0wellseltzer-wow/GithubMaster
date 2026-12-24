"""Find hooks that run twice: the same script registered in two settings layers under different paths.

    python dupes_hooks.py <repo>            # lists each twin and what it costs a start (bytes its output adds)
    python dupes_hooks.py <repo> --fix      # removes the twin from .claude/settings.local.json; the shared file wins
    python dupes_hooks.py --selftest

Two hooks are twins when they run on the same event and matcher and their commands are equal once the script's
folder is dropped: `.claude/hooks/fractal.py hook` and `loadout/kits/find/fractal/fractal.base/fractal.py hook` are one
hook. Claude Code runs both (it merges identical command strings only), so a SessionStart twin puts its whole
output into every start twice and a PreToolUse twin runs on every call twice. Found 2026-11-25 in GithubMaster:
an older install's settings.local.json still held 9 of the shared file's hooks under .claude/hooks/ paths.
Only settings.local.json is edited (it is the machine's own file, never committed); --fix keeps a copy beside it.
"""
import json
import os
import re
import shlex
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)] + [str(p / "kits") for p in HERE.parents if p.name == "loadout"][:1]
import hookkit as kit  # noqa: E402

LAYERS = (".claude/settings.json", ".claude/settings.local.json")


def key(event, matcher, command):
    try:
        parts = shlex.split(command)
    except ValueError:
        parts = command.split()
    norm = [os.path.basename(p) if re.search(r"\.(py|sh|js)$", p) else p for p in parts]
    norm = [p for p in norm if p not in ("-S", "-B")]
    return (event, matcher or "", " ".join(norm))


def shared(path, d):
    """settings.json's hooks as they run: where a switchboard runs them, its slots stand in place of its one entry
    per event (doctorGHM.through_board). A copy of this file installed alone cannot reach it and
    reads the file as written."""
    path = Path(path)
    loadout = next((q for q in Path(__file__).resolve().parents if (q / "doctorGHM.py").is_file()), None)
    if path.name != "settings.json" or not loadout or not path.with_name("switchboard.json").is_file():
        return d
    sys.path.insert(0, str(loadout))
    import doctorGHM
    return doctorGHM.through_board(path.parent.parent, d)


def hooks(path):
    try:
        d = shared(path, json.loads(Path(path).read_text(encoding="utf-8")))
    except (OSError, ValueError):
        return []
    out = []
    for event, groups in (d.get("hooks") or {}).items():
        for g in groups:
            for h in g.get("hooks", []):
                if h.get("type", "command") == "command":
                    out.append((event, g.get("matcher", ""), h.get("command", "")))
    return out


def twins(repo):
    repo = Path(repo)
    shared = {}
    for e, m, c in hooks(repo / LAYERS[0]):
        shared.setdefault(key(e, m, c), c)
    for row in kit.hooks_in_force(repo):      # a slot or a startpack line runs too: its copy in the local file is a twin
        if row["source"] in ("switchboard.json", "startpack.txt") and not row["runner"]:
            shared.setdefault(key(row["event"], row["matcher"], row["command"]), row["command"])
    found = []
    for e, m, c in hooks(repo / LAYERS[1]):
        k = key(e, m, c)
        if k in shared and shared[k] != c:
            found.append((e, m, c, shared[k]))
    return found


def cost(repo, command):
    env = {**os.environ, "CLAUDE_PROJECT_DIR": str(Path(repo).resolve())}
    try:
        p = subprocess.run(command, shell=True, cwd=repo, env=env, input="{}", capture_output=True, text=True, timeout=60)
        return len(p.stdout.encode())
    except subprocess.TimeoutExpired:
        return -1


def fix(repo):
    repo = Path(repo)
    local = repo / LAYERS[1]
    drop = {(e, m, c) for e, m, c, _ in twins(repo)}
    if not drop:
        return 0
    d = json.loads(local.read_text(encoding="utf-8"))
    local.with_suffix(".json.bak").write_text(json.dumps(d, indent=2), encoding="utf-8")
    n = 0
    for event, groups in list(d.get("hooks", {}).items()):
        for g in groups:
            keep = [h for h in g.get("hooks", []) if (event, g.get("matcher", ""), h.get("command", "")) not in drop]
            n += len(g.get("hooks", [])) - len(keep)
            g["hooks"] = keep
        d["hooks"][event] = [g for g in groups if g.get("hooks")]
        if not d["hooks"][event]:
            del d["hooks"][event]
    local.write_text(json.dumps(d, indent=2) + "\n", encoding="utf-8")
    return n


def selftest():
    import tempfile
    bad = []
    with tempfile.TemporaryDirectory() as t:
        r = Path(t)
        (r / ".claude").mkdir()
        hook = lambda c, m="": {"matcher": m, "hooks": [{"type": "command", "command": c}]}
        (r / LAYERS[0]).write_text(json.dumps({"hooks": {"SessionStart": [hook('python -S -B "$D/loadout/x/fractal.py" hook')],
                                                         "PreToolUse": [hook("rtk hook claude", "Bash")]}}))
        (r / LAYERS[1]).write_text(json.dumps({"hooks": {"SessionStart": [hook('python -S -B "$D/.claude/hooks/fractal.py" hook'),
                                                                          hook('python "$D/.claude/hooks/fractal.py" other')],
                                                         "PreToolUse": [hook("rtk hook claude", "Bash"), hook("rtk hook claude", "Edit")]}}))
        tw = twins(r)
        bad += [f"found {len(tw)} twins, want 1 (same args, other folder)"] * (len(tw) != 1)
        bad += ["fix removed the wrong count"] * (fix(r) != 1)
        left = hooks(r / LAYERS[1])
        bad += ["fix removed a hook that is not a twin"] * (len(left) != 3)
        bad += ["no backup kept"] * (not (r / ".claude/settings.local.json.bak").exists())
        bad += ["second fix changed something"] * (fix(r) != 0)
        (r / LAYERS[0]).write_text(json.dumps({"hooks": {"Stop": [hook('python -S -B "$D/.claude/hooks/switchboard.py" run Stop')]}}))
        (r / ".claude/switchboard.json").write_text(json.dumps({"slots": [{"id": "Stop:s", "event": "Stop", "matcher": "", "mode": "on",
                                                                          "command": 'python -S -B "$D/loadout/x/slotted.py"'}]}))
        (r / LAYERS[1]).write_text(json.dumps({"hooks": {"Stop": [hook('python -S -B "$D/.claude/hooks/slotted.py"')]}}))
        bad += ["a twin of a switchboard slot is not found"] * (len(twins(r)) != 1)
    for b in bad:
        print("  " + b)
    print("DUPES HOOKS FAILED" if bad else "DUPES HOOKS OK (twin by script name, identical strings left to Claude Code, fix keeps a backup)")
    return 1 if bad else 0


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[:1] == ["--selftest"]:
        sys.exit(selftest())
    repo = Path(a[0] if a else ".")
    tw = twins(repo)
    total = 0
    for e, m, c, s in tw:
        b = cost(repo, c) if e == "SessionStart" else 0
        total += max(b, 0)
        print(f"{e}\t{m or '*'}\t{b if e == 'SessionStart' else 'every call'}\t{c}\n\t\ttwin of: {s}")
    print(f"{len(tw)} twin hooks; SessionStart twins add {total} bytes (~{total // 4} tokens) to every start")
    if "--fix" in a:
        print(f"removed {fix(repo)} from {LAYERS[1]} (backup beside it)")
