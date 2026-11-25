"""budget.fresh: tell the owner, once, when a fresh session with a handoff has become cheaper than going on.

    python <GithubMaster>/loadout/kits/budget/budget.fresh/install.py <repo> [--handoff 3000] [--reread 15000]
    python install.py --selftest

Copies fresh_start.py to <repo>/.claude/hooks/ and adds one Stop hook (its docstring has the rule: ski rental).
Why, from three places that agree: C++ compiles each translation unit alone and links them (a long session is one
huge unit re-read every turn); Max's own D201 sets a 180k handoff threshold and token_usage_guide prices a
switch; Anthropic's context-engineering note and Chroma's context-rot study both say less context also answers
better. The ski rule replaces the fixed 180k with a number that pays for itself, from the session's own turns.
Proven on real data (2026-11-25, split.py replays): a 144-turn session -13%, beating every fixed threshold
tried (40k-250k); with a 46k smaller start, -38%. Short sessions are never told. Not measured yet: a bench row
where a told session really restarts (the handoff's quality decides whether the saving holds).
Cost: one hook run per reply; no tokens (a systemMessage). Safe to run again.
"""
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
G = HERE.parents[2]
sys.path.insert(0, str(G))
import settings_merge  # noqa: E402

HOOK = 'python -S -B "$CLAUDE_PROJECT_DIR/.claude/hooks/fresh_start.py"'


def install(repo: Path, handoff: int | None = None, reread: int | None = None) -> Path:
    repo = Path(repo).resolve()
    dest = repo / ".claude" / "hooks" / "fresh_start.py"
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(HERE / "fresh_start.py", dest)
    given = {"GHM_FRESH_HANDOFF": handoff, "GHM_FRESH_REREAD": reread}
    settings_merge.env(repo, {k: str(v) for k, v in given.items() if v is not None}, replace=True)
    settings_merge.merge(repo, {"Stop": [{"hooks": [{"type": "command", "command": HOOK}]}]})
    settings_merge.ignore(repo, [".claude/fresh-start.said"], "budget.fresh: the sessions already told, this clone's own")
    return dest


def selftest() -> int:
    sys.path.insert(0, str(HERE))
    import fresh_start as f
    grow = [40_000 + 2_000 * i for i in range(120)]          # a session growing 2k a turn
    speak, line = f.verdict(grow)
    assert speak and "FRESH START PAYS NOW" in line, line
    assert not f.verdict(grow[:10])[0]                        # a short one is never told
    assert not f.verdict([60_000] * 300)[0]                   # nor a flat one, however long
    compacted = grow[:60] + [45_000 + 1_000 * i for i in range(10)]
    assert not f.verdict(compacted)[0]                        # rent restarts after a /compact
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
        repo = t / "repo"
        repo.mkdir()
        subprocess.run(["git", "init", "-q", str(repo)])
        install(repo)
        install(repo)
        hooks = json.loads((repo / ".claude" / "settings.json").read_text())["hooks"]["Stop"]
        assert json.dumps(hooks).count("fresh_start.py") == 1, hooks                    # idempotent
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
