"""patchgate.drop: Codex's apply_patch is judged hunk by hunk; the bad hunks are cut out, the rest is applied.

    python <GithubMaster>/loadout/guards/patchgate/patchgate.drop/install.py <repo>
    python install.py --selftest

Why: a guard can only say yes or no to a whole patch, so one bad line in one file loses every good edit with it.
Cost every session: 0 tokens at start; one process per apply_patch, no output unless a hunk is refused.
Copies patchgate.py, kits/hookkit.py, mirror.graft's mirror_graft.py and four guards into <repo>/.ghm/patchgate/ and adds one PreToolUse hook to
<repo>/.codex/hooks.json; what was there stays. Codex asks once, by `/hooks`, whether you trust it. Codex only:
Claude Code has no apply_patch. A second hook that denies the same patch wins over this one (safe, but nothing is kept).
Safe to run again.
"""

import json
import os
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
sys.path.insert(1, str(HERE))
import settings_merge  # noqa: E402

MARK = "patchgate.py"
GRAFT = settings_merge.LOADOUT / "kits" / "mirror" / "mirror" / "mirror.graft" / "mirror_graft.py"      # finds the guards


def install(repo: Path) -> None:
    import patchgate
    file = repo / ".codex" / "hooks.json"
    try:
        have = json.loads(file.read_text(encoding="utf-8")) if file.is_file() else {}
        groups = have.setdefault("hooks", {}).setdefault("PreToolUse", [])
        groups[:] = [g for g in groups if MARK not in json.dumps(g)]
    except (ValueError, AttributeError, TypeError) as error:
        raise SystemExit(f"REFUSED: {file} is not plain settings JSON ({error}); add the hook there by hand, or mend the file")
    home = repo / ".ghm" / "patchgate"
    home.mkdir(parents=True, exist_ok=True)
    for source in (HERE / MARK, settings_merge.LOADOUT / "kits" / "hookkit.py", GRAFT, *map(patchgate.find, patchgate.GUARDS)):
        shutil.copyfile(source, home / source.name)
    py = "python" if os.name == "nt" else "python3"
    run = {"type": "command", "command": f'{py} -S -B "$(git rev-parse --show-toplevel)/.ghm/patchgate/{MARK}"', "onFailure": "block"}
    groups.append({"matcher": "apply_patch", "hooks": [run]})
    file.parent.mkdir(parents=True, exist_ok=True)
    file.write_text(json.dumps(have, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")


def selftest() -> int:
    import subprocess
    import tempfile
    with tempfile.TemporaryDirectory() as t:
        repo = Path(t)
        (repo / ".codex").mkdir()
        (repo / ".codex" / "hooks.json").write_text(json.dumps({"hooks": {"PreToolUse": [{"hooks": [{"type": "command", "command": "mine"}]}]}}), encoding="utf-8")
        install(repo)
        once = (repo / ".codex" / "hooks.json").read_bytes()
        install(repo)
        assert (repo / ".codex" / "hooks.json").read_bytes() == once, "a second run changed something"
        assert len(json.loads(once)["hooks"]["PreToolUse"]) == 2, once
        key = "ghp_" + "q7Rk2ZtB9wLxC4mN" + "8vYpD1sHf5JgT3aE6uKo"
        patch = f"*** Begin Patch\n*** Add File: a.py\n+x = 1\n*** Add File: b.py\n+T = '{key}'\n*** End Patch"
        event = json.dumps({"tool_name": "apply_patch", "tool_input": {"command": patch}, "cwd": t})
        ran = subprocess.run([sys.executable, "-B", str(repo / ".ghm/patchgate" / MARK)], input=event, capture_output=True, text=True, cwd=t)
        out = json.loads(ran.stdout)["hookSpecificOutput"]
        assert out["updatedInput"]["command"] == "*** Begin Patch\n*** Add File: a.py\n+x = 1\n*** End Patch", (ran.stdout, ran.stderr)
        (repo / ".codex" / "hooks.json").write_text("{ // mine\n}", encoding="utf-8")
        try:
            install(repo)
        except SystemExit as stop:
            assert str(stop).startswith("REFUSED"), stop
        else:
            raise AssertionError("a settings file that is not plain JSON was written over")
    print("selftest ok")
    return 0


if __name__ == "__main__":
    if sys.argv[1:] == ["--selftest"]:
        sys.exit(selftest())
    install(Path(settings_merge.repo_arg(sys.argv[1:], __doc__)).resolve())
    print("patchgate.drop installed for Codex: open Codex in the repo and trust the hook with /hooks")
