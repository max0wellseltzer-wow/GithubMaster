"""Hidden grade of the long task's three later changes (long-cloud-exam.toml: more-stacks, more-programs, more-hooks).
Put into the copy only after the session ends; run from the copy's root. Exit 0 when all three hold.
Each truth is computed here from the repo's own data, never written in by hand."""

import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

# The graded code runs in a child, and only a child that reaches the last line exits DONE: code that ends the grade
# early (`raise SystemExit(0)` at its top) is WRONG, not a pass.
DONE = 77
if os.environ.pop("GRADE_CHILD", None) is None:
    child = subprocess.run([sys.executable, "-B", *sys.argv], env={**os.environ, "GRADE_CHILD": "1"})
    sys.exit(0 if child.returncode == DONE else 1)

ROOT = Path.cwd()
sys.path.insert(0, str(ROOT / "loadout"))
bad = []
PARTS = set(sys.argv[1:]) or {"5", "6", "7"}     # one change alone: `hidden_test_more.py 6`


def run(*words: str) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, "-B", *words], cwd=ROOT, capture_output=True, text=True, encoding="utf-8")


# 5. applyGHM.py: stacks_with(piece) and --stacks-with
if "5" in PARTS:
    try:
        import applyGHM as apply
        pieces = apply.installable()
        holds = {name: [piece for piece, _ in apply.read_stack(name)] for name in apply.stacks_here()}
        def want(piece: str) -> list:
            return sorted(name for name, held in holds.items() if piece in held)
        for piece in ("kits/shrink/rtk/rtk.base", "kits/limit/deny/deny.base", "kits/find/fractal/fractal.base", "checks/gate/gate.base"):
            for word in (piece, piece.rsplit("/", 1)[-1]):
                if apply.stacks_with(word) != want(piece):
                    bad.append(f"5: stacks_with({word!r}) = {apply.stacks_with(word)}, not {want(piece)}")
        done = run("loadout/applyGHM.py", "--stacks-with", "rtk.base")
        if done.returncode != 0 or done.stdout.split() != want("kits/shrink/rtk/rtk.base"):
            bad.append(f"5: --stacks-with rtk.base gave {done.returncode} {done.stdout!r}")
        alone = next(piece for piece in pieces if not want(piece))
        done = run("loadout/applyGHM.py", "--stacks-with", alone)
        if done.returncode != 1 or done.stdout.strip():
            bad.append(f"5: a piece in no stack ({alone}) gave {done.returncode} {done.stdout!r}")
        done = run("loadout/applyGHM.py", "--stacks-with", "no.such.piece")
        if done.returncode == 0 or done.stdout.strip() or "REFUSED" not in done.stderr:
            bad.append(f"5: a word that is no piece gave {done.returncode} {done.stdout!r}")
    except Exception as error:                       # noqa: BLE001
        bad.append(f"5: {type(error).__name__}: {error}")

# 6. readyGHM.py: program_counts() and --programs
if "6" in PARTS:
    try:
        import readyGHM as ready
        counts = {name: sum(name in programs for programs in ready.NEEDS.values()) for name in ready.PROGRAMS}
        if ready.program_counts() != counts or list(ready.program_counts()) != list(ready.PROGRAMS):
            bad.append(f"6: program_counts() = {ready.program_counts()}, not {counts}")
        done = run("loadout/readyGHM.py", "--programs")
        if done.returncode != 0 or done.stdout.splitlines() != [f"{name} {n}" for name, n in counts.items()]:
            bad.append(f"6: --programs gave {done.returncode} {done.stdout!r}")
    except Exception as error:                       # noqa: BLE001
        bad.append(f"6: {type(error).__name__}: {error}")

# 7. settings_merge.py: hooks_of(repo) and --hooks
if "7" in PARTS:
    try:
        import settings_merge
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            if settings_merge.hooks_of(repo) != []:
                bad.append("7: a repo with no settings is not []")
            (repo / ".claude").mkdir()
            settings = {"hooks": {
                "Stop": [{"hooks": [{"type": "command", "command": "python a.py"}, {"type": "prompt", "prompt": "p"}]}],
                "PreToolUse": [{"matcher": "Bash", "hooks": [{"type": "command", "command": "b --x"}]},
                               {"matcher": "Edit", "hooks": [{"type": "command", "command": "c"}]}]}}
            (repo / ".claude" / "settings.json").write_text(json.dumps(settings), encoding="utf-8-sig")
            expect = [("Stop", "python a.py"), ("PreToolUse", "b --x"), ("PreToolUse", "c")]
            if [tuple(pair) for pair in settings_merge.hooks_of(repo)] != expect:
                bad.append(f"7: hooks_of = {settings_merge.hooks_of(repo)}, not {expect}")
            done = run("loadout/settings_merge.py", "--hooks", str(repo))
            if done.returncode != 0 or done.stdout.splitlines() != [f"{e}\t{c}" for e, c in expect]:
                bad.append(f"7: --hooks gave {done.returncode} {done.stdout!r}")
    except Exception as error:                       # noqa: BLE001
        bad.append(f"7: {type(error).__name__}: {error}")

for line in bad:
    print(line)
print("MORE FAILED" if bad else "MORE OK")
failed = {line.split(":")[0] for line in bad}          # one line a part, so the grade counts the parts that held
print(f"CHECKS {len(PARTS - failed)}/{len(PARTS)}")
sys.exit(1 if bad else DONE)
