"""duty: the guards a flow's step brings along. flow.py puts them on when the step begins and takes them off when it ends.

A guard is named as in a stack (`secrets.write`), or is a rule in the form of a permission rule, for what may not be done
in this step: `Edit(src/*)` (edits, and shell commands that write there), `Bash(git push:*)`, `WebFetch`.

At a run's start every piece is installed by its own install.py into .flow/<run>/guards/<piece>/, never into the project.
While a step that wants it is on, <git folder>/flow-duty/<run>.json names it, and the hook of the kit flow.guards asks it.
When the step ends that file is written anew or taken away. Nothing else has to be undone.

    faults(names)            what cannot be a guard, by name alone
    staged(folder, names)    {"posts": {piece: {hooks, deny}}}; a piece that needs more than hooks and deny rules is refused
    post(repo, state)        write or remove the run's duty file, for the step the run is on now
    deaf(repo, live)         why the hook would not ask them here, or ""
    python duty.py --selftest
"""

from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path

LOADOUT = next(p for p in Path(__file__).resolve().parents if p.name == "loadout")
KIT = LOADOUT / "kits" / "guide" / "flow" / "flow.guards"
sys.path[:0] = [p for p in (str(LOADOUT), str(LOADOUT / "kits"), str(KIT)) if p not in sys.path]
import flow_guards  # noqa: E402  the hook: where duty files are, which moments it hears
import hookkit as kit  # noqa: E402
import settings_merge  # noqa: E402

RULE = re.compile(r"[A-Z]\w*(\(.+\))?|mcp__[\w-]+")
FRESH = 120           # seconds: the hook saw the very call that runs flow.py, so its mark is new
AT = re.compile(r"(?:HERE|__file__\)\.resolve\(\))\.parents\[\d")
PLAIN = {".claude/settings.json", ".gitignore"}


def faults(names: list) -> list[str]:
    bad = []
    for name in names:
        if RULE.fullmatch(name):
            why = flow_guards.rule_fault(name)
            bad += [f"guards: {name} cannot hold: {why}"] * bool(why)
            continue
        try:
            settings_merge.find_piece(name)
        except LookupError:
            bad.append(f"guards: {name} is no piece of GithubMaster, and no rule such as Edit(src/*)")
    return bad


def staged(folder: Path, names: list) -> dict:
    posts = {}
    for name in names:
        if RULE.fullmatch(name):
            continue
        home = folder / "guards" / name
        home.mkdir(parents=True)
        kit.git(home, "init", "-q")                       # an installer asks git where it is: here, not in the project
        ran = subprocess.run([sys.executable, "-B", str(settings_merge.find_piece(name) / "install.py"), str(home)], capture_output=True, text=True,
                             encoding="utf-8", errors="replace", stdin=subprocess.DEVNULL, timeout=120)
        if ran.returncode:
            raise SystemExit(f"REFUSED: {name} cannot stand for one step: {((ran.stdout + ran.stderr).strip().splitlines() or ['its installer stopped'])[-1]}")
        kit.shutil.rmtree(home / ".git", ignore_errors=True)
        settings = home / ".claude" / "settings.json"
        got = json.loads(settings.read_text(encoding="utf-8")) if settings.is_file() else {}
        files = [p.relative_to(home).as_posix() for p in home.rglob("*") if p.is_file()]
        own = [f for f in files if f not in PLAIN and not f.startswith(".claude/hooks/")]
        own += [k for k in got if k not in ("$schema", "hooks", "permissions", "env")] + ["ask rules"] * bool(got.get("permissions", {}).get("ask"))
        if own:
            raise SystemExit(f"REFUSED: {name} cannot stand for one step: it needs {', '.join(own[:3])} in the project itself. Install it there for good.")
        # out of `.claude`: a piece that looks for its project upwards from itself then finds the real one, not this folder
        lost = [p.name for p in home.glob(".claude/hooks/*.py") if (text := p.read_text(encoding="utf-8")) and AT.search(text) and "for p in HERE.parents if (p" not in text]
        if lost:
            raise SystemExit(f"REFUSED: {name} cannot stand for one step: {lost[0]} finds its project by the folder it lies in. Install it there for good.")
        if (home / ".claude" / "hooks").is_dir():
            (home / ".claude" / "hooks").rename(home / "hooks")
        kit.shutil.rmtree(home / ".claude", ignore_errors=True)
        here = (home.resolve() / "hooks").as_posix()
        hooks = [[event, group.get("matcher", ""), h["command"].replace("$CLAUDE_PROJECT_DIR/.claude/hooks", here)]
                 for event, groups in got.get("hooks", {}).items() for group in groups for h in group["hooks"]]
        deny = got.get("permissions", {}).get("deny", [])
        heard = {h[0] for h in hooks} & {*flow_guards.EVENTS, "SessionStart"}
        if not heard and not deny:
            raise SystemExit(f"REFUSED: {name} cannot stand for one step: it has no hook a step could switch on.")
        for lost in sorted({h[0] for h in hooks} - heard):
            print(f"note: {name} also listens at {lost}, a moment that is not passed on to a step's guards")
        posts[name] = {"hooks": hooks, "deny": deny}
    return {"posts": posts, "rules": [n for n in names if RULE.fullmatch(n)]} if names else {}


def seen(repo: Path, _first: dict = {}) -> dict:
    """The hook's mark as it was when this process first asked: a slow gate gives another session time to leave its own."""
    key = str(Path(repo).resolve())
    if key not in _first:
        got = flow_guards.mark(repo)
        _first[key] = got if got and os.environ.get("CLAUDECODE") and time.time() - got["at"] < FRESH else {}
    return _first[key]


def post(repo: Path, state: dict) -> None:
    """The step the run is on now, and its guards; no file when the run is over or the step has none."""
    path = flow_guards.board(repo) / f"{state['id']}.json"
    op = state["prog"][state["pc"]] if state["status"] == "running" and state["pc"] < len(state["prog"]) else {}
    if not op.get("guards"):
        path.unlink(missing_ok=True)
        return
    if seen(repo) and not state.get("anyone"):
        state["owner"] = seen(repo)["session"]                  # whoever moves the run on is the one its guards watch
    path.parent.mkdir(parents=True, exist_ok=True)
    kit.save(repo, f"{path.parent.name}/{path.name}", {
        "top": kit.root({"cwd": str(repo)}).as_posix(), "folder": (Path(repo).resolve() / ".flow" / state["id"]).as_posix(), "run": state["id"], "step": f"{state['id']}/{state['steps']}", "block": op["name"], "goal": state["goal"], "owner": state.get("owner", ""),
        "rules": [g for g in op["guards"] if g not in state["posts"]], "guards": {g: state["posts"][g] for g in op["guards"] if g in state["posts"]}})


def deaf(repo: Path, live: bool) -> str:
    if live and seen(repo):
        return ""
    heard = {r["event"] for r in kit.hooks_in_force(kit.root({"cwd": str(repo)})) if "flow_guards.py" in r["command"]}
    if not set(flow_guards.EVENTS) <= heard:
        return f"the hook that asks them is not in this project. Put it in: python {(KIT / 'install.py').as_posix()} \"{kit.root({'cwd': str(repo)}).as_posix()}\""
    if live and os.environ.get("CLAUDECODE"):
        return "the hook that asks them is installed, but it did not see this command: this session started before it was put in. Start a new session here."
    return ""


def selftest() -> int:
    top, bad = kit.sandbox(), []
    folder = top / ".flow" / "r"
    bad += [f"a good guard is called wrong: {faults(['secrets.write', 'Edit(a, b/*)', 'WebFetch'])}"] * bool(faults(["secrets.write", "Edit(a, b/*)", "WebFetch"]))
    bad += ["a piece that is not there may stand"] * (len(faults(["no.such", "nothing"])) != 2)
    got = staged(folder, ["secrets.write", "Edit(*)"])
    bad += [f"the project's own settings were written: {kit.git(top, 'status', '--short')}"] * (top / ".claude").exists()
    bad += [f"its hook does not run from the run's folder: {got}"] * ("/guards/secrets.write/hooks/" not in got["posts"]["secrets.write"]["hooks"][0][2])
    for name, why in (("gate.base", "config/checks.txt"), ("secrets.githook", "no hook"), ("gate.still", "")):
        try:
            staged(folder, [name])
            bad.append(f"{name} stands for one step")
        except SystemExit as said:
            bad += [f"{name}: {said}"] * (why not in str(said))
    kit.shutil.rmtree(top, ignore_errors=True)
    return kit.report("DUTY", bad)


if __name__ == "__main__":
    if sys.argv[1:] == ["--selftest"]:
        sys.exit(selftest())
    print(__doc__)
    sys.exit(2)
