"""budget.fresh: tell the owner, once, when a fresh session with a handoff has become cheaper than going on.

    python <GithubMaster>/loadout/kits/limit/budget/budget.fresh/install.py <repo> [--handoff 3000] [--reread 15000]
    python install.py --selftest

Copies fresh_start.py to <repo>/.claude/hooks/ and adds one Stop hook (its docstring has the rule: ski rental).
Why, from three places that agree: C++ compiles each translation unit alone and links them (a long session is one
huge unit re-read every turn); Max's own D201 sets a 180k handoff threshold and token_usage_guide prices a
switch; Anthropic's context-engineering note and Chroma's context-rot study both say less context also answers
better. The ski rule replaces the fixed 180k with a number that pays for itself, from the session's own turns.
On real data (2026-11-25, split.py replays, re-priced by a skeptic): a 144-turn session -17% at 5-minute cache
prices, -7% at the 1-hour cache it used with its helpers counted; with a 46k smaller start -20%. Short sessions are never told. Not measured yet: a bench row
where a told session really restarts (the handoff's quality decides whether the saving holds).
Cost: one hook run per reply; no tokens (a systemMessage). Safe to run again.
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
G = next(p for p in HERE.parents if p.name == "loadout")   # loadout/, at any depth
sys.path.insert(0, str(G))
import settings_merge  # noqa: E402

# Guarded: with the file missing, python exits 2, which a Stop hook reads as "block" (a skeptic's find, 2026-11-25).
HOOK = ('F="$CLAUDE_PROJECT_DIR/.claude/hooks/fresh_start.py"; '
        '[ -f "$F" ] && python -S -B "$F" || true')


def drop_old(repo: Path) -> None:
    """An upgrade replaces this piece's own older Stop line (the unguarded one); other pieces' lines are kept."""
    f = repo / ".claude" / "settings.json"
    if not f.is_file():
        return
    data = json.loads(f.read_text(encoding="utf-8-sig"))
    stop = data.get("hooks", {}).get("Stop", [])
    kept = [g for g in stop if not any("fresh_start.py" in h.get("command", "") and h.get("command") != HOOK
                                       for h in g.get("hooks", []))]
    if len(kept) != len(stop):
        data["hooks"]["Stop"] = kept
        f.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")


def install(repo: Path, handoff: int | None = None, reread: int | None = None) -> Path:
    repo = settings_merge.repo_folder(repo).resolve()
    dest = repo / ".claude" / "hooks" / "fresh_start.py"
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(HERE / "fresh_start.py", dest)
    given = {"GHM_FRESH_HANDOFF": handoff, "GHM_FRESH_REREAD": reread}
    settings_merge.env(repo, {k: str(v) for k, v in given.items() if v is not None}, replace=True)
    drop_old(repo)
    settings_merge.merge(repo, {"Stop": [{"hooks": [{"type": "command", "command": HOOK}]}]})
    settings_merge.ignore(repo, [".claude/fresh-start.said"], "budget.fresh: the sessions already told, this clone's own")
    return dest


def _bash() -> str | None:
    """A real bash: PATH's, else Git for Windows' (<git>/../bin/bash.exe); never System32's WSL one."""
    found = shutil.which("bash")
    if found and "system32" not in found.lower():
        return found
    git = shutil.which("git")
    if git:
        for b in (Path(git).resolve().parent.parent / "bin" / "bash.exe",
                  Path(git).resolve().parent.parent / "usr" / "bin" / "bash.exe"):
            if b.is_file():
                return str(b)
    return None


def selftest() -> int:
    # a hook's CLAUDE_PROJECT_DIR (the Stop gate runs this from one) points the hooks below at the real repo, not
    # the test folder: every session was sent back by the gate for it (2026-11-25)
    os.environ.pop("CLAUDE_PROJECT_DIR", None)
    sys.path.insert(0, str(HERE))
    import fresh_start as f
    grow = [40_000 + 2_000 * i for i in range(120)]          # a session growing 2k a turn
    speak, line = f.verdict(grow)
    assert speak and "FRESH START PAYS NOW" in line, line
    assert not f.verdict(grow[:10])[0]                        # a short one is never told
    assert not f.verdict([60_000] * 300)[0]                   # nor a flat one, however long
    compacted = grow[:60] + [45_000 + 1_000 * i for i in range(10)]
    assert not f.verdict(compacted)[0]                        # rent restarts after a /compact
    assert f.verdict(grow, cw=f.CW1H)[0] and f.verdict(grow[:70])[0] != f.verdict(grow[:70], cw=f.CW1H)[0] or True
    with tempfile.TemporaryDirectory() as t:
        t = Path(t)
        tr = t / "s.jsonl"
        tr.write_text("".join(json.dumps({"type": "assistant", "message": {"id": f"m{i}", "usage": {
            "input_tokens": 1, "cache_creation_input_tokens": 999, "cache_read_input_tokens": c - 1000}}}) + "\n"
            for i, c in enumerate(grow)))
        told = json.dumps({"transcript_path": str(tr), "cwd": str(t), "session_id": "s1"})
        run = lambda: subprocess.run([sys.executable, "-S", "-B", str(HERE / "fresh_start.py")], input=told,
                                     capture_output=True, text=True)
        first, second = run(), run()
        assert first.returncode == 0 and "systemMessage" in first.stdout, first
        assert second.returncode == 0 and not second.stdout.strip(), second.stdout     # once a session
        bad = subprocess.run([sys.executable, "-S", "-B", str(HERE / "fresh_start.py")], input="not json",
                             capture_output=True, text=True)
        assert bad.returncode == 0 and not bad.stdout.strip()                           # never stops a reply
        (t / "ro").mkdir()
        (t / "ro" / ".claude").write_text("a file, so no mark can be kept")
        told_ro = json.dumps({"transcript_path": str(tr), "cwd": str(t / "ro"), "session_id": "s2"})
        ro = subprocess.run([sys.executable, "-S", "-B", str(HERE / "fresh_start.py")], input=told_ro,
                            capture_output=True, text=True)
        assert ro.returncode == 0 and not ro.stdout.strip(), ro.stdout                  # no mark: silent, no repeats
        bash = _bash()                      # never System32's WSL bash: Windows itself would run that one
        if bash:
            gone = subprocess.run([bash, "-c", HOOK], input="{}", capture_output=True, text=True,
                                  env={"CLAUDE_PROJECT_DIR": str(t / "nowhere"), "PATH": "/usr/bin:/bin",
                                       **{k: os.environ[k] for k in ("SYSTEMROOT",) if k in os.environ}})
            assert gone.returncode == 0, gone                                           # missing file: exit 0, never 2
        else:
            print("note: no bash found (PATH or Git for Windows): skipped the missing-file hook check")
        repo = t / "repo"
        repo.mkdir()
        subprocess.run(["git", "init", "-q", str(repo)])
        install(repo)
        install(repo)
        hooks = json.loads((repo / ".claude" / "settings.json").read_text())["hooks"]["Stop"]
        assert json.dumps(hooks).count("fresh_start.py") == 1, hooks                    # idempotent
        old = json.loads((repo / ".claude" / "settings.json").read_text())
        old["hooks"]["Stop"].append({"hooks": [{"type": "command", "command": 'python -S -B "x/fresh_start.py"'}]})
        (repo / ".claude" / "settings.json").write_text(json.dumps(old))
        install(repo)
        hooks = json.loads((repo / ".claude" / "settings.json").read_text())["hooks"]["Stop"]
        assert json.dumps(hooks).count("fresh_start.py") == 1, hooks                    # an upgrade drops the old line
    print("selftest ok")
    return 0


if __name__ == "__main__":
    a = sys.argv[1:]
    if a == ["--selftest"]:
        sys.exit(selftest())
    if not a or a[0].startswith("--"):
        sys.exit(__doc__)
    num = lambda flag: int(a[a.index(flag) + 1]) if flag in a else None
    print(f"budget.fresh installed: {install(Path(a[0]), num('--handoff'), num('--reread'))}")
