"""wound.wake: a sleeping piece wakes only in a project where the failure it would have stopped has happened; a coin then tests it.

    python <GithubMaster>/loadout/kits/reflex/wound/wound.wake/install.py <repo>
    python install.py build        reads PIECES in wounds.py, runs each piece's own installer in a throwaway repo, writes wounds.json
    python install.py --selftest   wounds.json is what build would write, and an install plays a failure to its waking

Why: 108 pieces slept behind names nobody types (wakesGHM.py asleep, 2026-12-26), and waking them all would have cost every
session for a trouble most projects never have. So 15 of them wait here for the trouble itself, read by code from the
session that had it. Then the other half of the question: does the piece stop it? Each session runs with or without the woken
piece by a coin, and the failure is counted on both sides. The same coin goes over five pieces of advice that are awake everywhere.
nearest: switchboard.trial (a coin over a switchboard's slots); delta: that one counts dollars, about 55 sessions a side for a
saving of a fifth; this counts the failure the piece is for, in any project, and needs 10 to 40.
Comes with moments.base, which wakes it from its row; installed alone it wires the same events itself.
What it adds: wounds.py, wound_signs.py, wounds.json, the core's list (never tossed), the 15 pieces' scripts. Safe to run again.
Cost every session: 0 bytes; a process at a start and at a stop; more only where something woke. Not measured in a session with a model.
"""

import importlib.util
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
G = next(p for p in HERE.parents if p.name == "loadout")
sys.path[:0] = [str(HERE), str(G)]
import settings_merge  # noqa: E402

BASE = G / "kits/reflex/moments/moments.base"
MINE = ("wounds.py", "wound_signs.py", "wounds.json")
TOOLS = "Read|Grep|Glob|Bash|PowerShell|Edit|Write|MultiEdit|NotebookEdit"
MATCH = {"PreToolUse": TOOLS, "PostToolUse": TOOLS, "PostToolUseFailure": "Bash|PowerShell"}


def base_installer():
    """moments.base's installer: it already knows what another piece's installer puts in a repo."""
    spec = importlib.util.spec_from_file_location("install_of_moments", BASE / "install.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def build() -> dict:
    """{"hooks": {piece: {event: [hook]}}, "files": {name in .claude/hooks: its place in loadout/}}"""
    import wounds
    with ThreadPoolExecutor(4) as pool:
        made = dict(zip(wounds.PIECES, pool.map(base_installer().installed, wounds.PIECES)))
    homes: dict = {}
    for path in sorted(G.rglob("*.py")):
        homes.setdefault(path.name, []).append(path)
    files = {}
    for piece, got in made.items():
        for rel, data in got["files"].items():
            name = Path(rel).name
            if name != "hookkit.py":
                files[name] = next(p for p in homes[name] if p.read_bytes().replace(b"\r\n", b"\n") == data).relative_to(G).as_posix()
    return {"hooks": {piece: got["hooks"] for piece, got in made.items()}, "files": dict(sorted(files.items()))}


def install(repo: Path) -> None:
    board = json.loads((HERE / "wounds.json").read_text(encoding="utf-8"))
    for name, place in {**board["files"], "moments.py": BASE / "moments.py", "ears.py": "kits/ears.py", "wound_signs.py": HERE / "wound_signs.py",
                        "wounds.json": HERE / "wounds.json", "core.jsonl": "core.jsonl"}.items():
        settings_merge.place((G / place).parent, repo, name)
    settings_merge.place(HERE, repo, "wounds.py")
    settings_merge.place(G / "kits", repo, "hookkit.py")
    events = {event for hooks in board["hooks"].values() for event in hooks} | {"SessionStart", "Stop", "SessionEnd"}
    line = 'python -S -B "$CLAUDE_PROJECT_DIR/.claude/hooks/wounds.py" run '
    settings_merge.merge(Path(repo).resolve(), {event: [{**({"matcher": MATCH[event]} if event in MATCH else {}),
                                                         "hooks": [{"type": "command", "command": line + event}]}] for event in sorted(events)})


def staged_for(repo: Path) -> dict:
    """{piece: the events at which it must answer the last one, once it is awake}, with the files they need laid in `repo`."""
    import wound_signs
    told = lambda name, *steps: str(lay(name, "\n".join(map(json.dumps, wound_signs.told(*steps)))))      # noqa: E731

    def lay(name: str, text: str) -> Path:
        (repo / name).parent.mkdir(parents=True, exist_ok=True)
        (repo / name).write_text(text, encoding="utf-8")
        return repo / name
    for name, text in {"a.py": "x = 1\n", "test_a.py": "import a\n", ".pytest_cache/v/cache/lastfailed": '{"test_a.py::test_x": true}', "node_modules/a/x.js": "x",
                       "__pycache__/a.cpython-312.pyc": "x", **{f"many/{n}.txt": "x" for n in range(230)}}.items():
        lay(name, text)
    asks, code, boom = "does the export include deleted invoices?", str(repo / "a.py"), "Traceback\nValueError: bad colour name 'red'"
    use = lambda tool, ask, event="PreToolUse", **more: (event, {"tool_name": tool, "tool_input": ask, **more})      # noqa: E731
    ran = lambda line, out: use("Bash", {"command": line}, "PostToolUse", tool_response={"stdout": out})             # noqa: E731
    fell = use("Bash", {"command": "python3 a.py"}, "PostToolUseFailure", error=boom)
    seen = use("Read", {"file_path": code}, "PostToolUse", tool_response={"file": {"content": "x = 1"}})
    stop = lambda path, last="Done.": ("Stop", {"transcript_path": path, "last_assistant_message": last})            # noqa: E731
    return {
        "recall.ledger": [seen, ("SessionStart", {"source": "compact"})],
        "subagents.card": [("SubagentStop", {"agent_id": "a1", "agent_type": "general-purpose", "last_assistant_message": "y" * 9000, "agent_transcript_path": told("h.jsonl", "go")})],
        "sweep.pycache": [ran("python3 a.py", "")],
        "memory.errors": [fell, use("Edit", {"file_path": code, "old_string": "1", "new_string": "2"}, "PostToolUse", tool_response={}), ran("python3 a.py", "ok"), fell],
        "rescue.reflog": [ran("git branch -D old", "Deleted branch old (was 1234567).")],
        "watch.mood": [("UserPromptSubmit", {"prompt": "it still doesn't work"})],
        "watch.selfmood": [stop(told("s.jsonl", "a", ("say", "Sorry, fixed."), "b", ("say", "You're right, sorry.")))],
        "claims.answers": [stop(told("q.jsonl", asks, ("say", "Done.")))],
        "cache.freeze": [use("Edit", {"file_path": str(repo / ".claude/settings.json"), "old_string": "a", "new_string": "b"}, transcript_path=told("l.jsonl", *[f"ask {n}" for n in range(9)]))],
        "paidfuse.fuse": [use("Bash", {"command": "for i in 1 2; do claude -p hi; done"})],
        "deny.junk": [use("Grep", {"pattern": "x", "path": str(repo / "node_modules")})],
        "deny.widesearch": [use("Glob", {"pattern": "many/*.txt", "path": str(repo)})],
        "tests.lastfail": [("SessionStart", {"source": "startup"})],
        "tests.near": [seen],
        "dusk.promises": [stop(told("p.jsonl", "add it", ("say", "I'll add a test for the parser later.")), "I'll add a test for the parser later."), ("SessionStart", {"source": "startup"})]}


def answers(repo: Path) -> list:
    """What is wrong with the pieces once awake: each must answer at its own moment, and not in the coin's other half."""
    import wounds
    bad, scripts = [], repo / ".claude/hooks"
    wounds.HERE, was = scripts, wounds.HERE
    wounds.later, looks = lambda *_: None, wounds.later       # no look back from a made-up Stop: it would write its own finding over the next piece's
    try:
        for piece, events in staged_for(repo).items():
            wounds.keep(repo, {piece: {"day": "2026-01-01", "why": "a test", "told": True}})
            for left in (False, True):
                if left and piece in wounds.GUARDS:
                    continue
                sid = next(s for s in (f"{piece}{n}" for n in range(99)) if wounds.left_out(piece, s) is left)
                got: tuple = ()
                for event, ev in events:
                    got = wounds.answer(event, {"hook_event_name": event, "session_id": sid, "cwd": str(repo), **ev}, repo)
                spoke = not (repo / "__pycache__").exists() if piece == "sweep.pycache" else bool(got[0] == 2 or {k: v for k, v in got[1].items() if k != "systemMessage"})
                (repo / "__pycache__").mkdir(exist_ok=True)
                bad += [f"{piece}: awake, and " + ("it answers in a session the coin left it out of" if left else "silent at its moment")] * (spoke is left)
    finally:
        wounds.HERE, wounds.later = was, looks
    return bad


def selftest() -> int:
    import wound_signs
    bad = ["wounds.json is not what build writes: install.py build"] * (json.loads((HERE / "wounds.json").read_text(encoding="utf-8")) != build())
    tmp = tempfile.mkdtemp(prefix="wounds-")                    # not TemporaryDirectory: a forked hook would clean it away as it ends
    try:
        repo = Path(tmp).resolve() / "repo"
        repo.mkdir()
        env = {**settings_merge.unsigned(), "CLAUDE_PROJECT_DIR": str(repo), "GHM_DATA": str(Path(tmp) / "data")}
        subprocess.run(["git", "init", "-q", str(repo)], env=env, check=True, capture_output=True)
        install(repo)
        install(repo)
        made = json.loads((repo / ".claude/settings.json").read_text(encoding="utf-8"))["hooks"]
        bad += [f"{event}: {len(groups)} groups after two installs" for event, groups in made.items() if len(groups) != 1]
        page = Path(tmp) / "t.jsonl"
        page.write_text("\n".join(map(json.dumps, wound_signs.told(*wound_signs.cases()["deny.junk"][0]))), encoding="utf-8")

        def tell(event: str, sid: str, **ev) -> str:
            done = subprocess.run([sys.executable, "-S", "-B", str(repo / ".claude/hooks/wounds.py"), "run", event], cwd=repo, env=env, text=True, encoding="utf-8",
                                  input=json.dumps({"hook_event_name": event, "session_id": sid, "cwd": str(repo), "transcript_path": str(page), **ev}), capture_output=True)
            return done.stdout + done.stderr
        grep = {"tool_name": "Grep", "tool_input": {"pattern": "x", "path": str(repo / "node_modules")}}
        bad += ["it speaks before anything went wrong"] * bool(tell("PreToolUse", "a", **grep) or tell("Stop", "a"))
        until = time.monotonic() + 30                          # the look back runs in a process nobody waits for
        while not (repo / ".git/ghm-wounds.json").is_file() and time.monotonic() < until:
            time.sleep(0.05)
        said = [tell("PreToolUse", f"s{n}", **grep) for n in range(12)]
        bad += [f"woken, it was in {sum(map(bool, said))} of 12 sessions"] * (not 0 < sum(map(bool, said)) < 12)
        bad += [f"it does not say why: {said}"] * ("node_modules" not in "".join(said))
        kept = {key: os.environ.get(key) for key in ("CLAUDE_PROJECT_DIR", "GHM_DATA")}
        os.environ.update({key: env[key] for key in kept})
        try:
            bad += answers(repo)
        finally:
            for key, value in kept.items():
                os.environ.pop(key, None) if value is None else os.environ.update({key: value})
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    for line in bad:
        print("  " + line)
    print("WOUND WAKE FAILED" if bad else "WOUND WAKE OK")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:] == ["build"]:
        text = json.dumps(build(), indent=1, ensure_ascii=False) + "\n"
        settings_merge.swap_in(HERE / "wounds.json", text)
        print(f"wounds.json: {len(json.loads(text)['hooks'])} pieces, {os.path.getsize(HERE / 'wounds.json'):,} bytes")
    elif "--selftest" in sys.argv:
        raise SystemExit(selftest())
    else:
        install(settings_merge.repo_arg(sys.argv[1:], __doc__))
        print("wound.wake installed")
