"""goal.drift: three commits in a row that touch nothing of the outcome get one line that says so.

    PostToolUse hook (Bash, PowerShell):  python -S -B .claude/hooks/goal_drift.py --hook
    python goal_drift.py --selftest

goal.line repeats the goal and goal.word keeps the owner's word for done; this watches where the work goes. The outcome is
<repo>/.claude/flow/anchor.json, {"goal": one sentence, "object": [globs of the files that ARE the outcome]}: the file the
drift-seismograph workflow writes and keeps there. After a `git commit` that worked it reads the last RUN commits' files; when none
holds an outcome file it says so once for that stretch, names the commits and asks the one question: is it on purpose? It never
refuses: the owner may want such work. Silent with no anchor, and on every commit that touches the outcome.
From Max's goal-drift detector: drift is never decided, it accretes; the only cure is to make it visible.
"""

from __future__ import annotations

import json
import re
import sys
import time
from fnmatch import fnmatch
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)] + [str(p / "kits") for p in HERE.parents if p.name == "loadout"][:1]
import hookkit as kit  # noqa: E402

RUN, STATE = 3, "ghm-flow/drift.json"


def within(glob: str) -> str:
    """`src`, `src/` and `./src/*` all mean what is in src."""
    glob = glob.strip().removeprefix("./")
    return glob + "*" if glob.endswith("/") else glob if re.search(r"[*?\[]|\.\w+$", glob) else glob + "/*"


def reply(ev: dict) -> dict | None:
    if not re.search(r"\bgit\b(?:\s+-{1,2}[\w.-]+(?:[= ](?:\"[^\"]*\"|'[^']*'|[^\s-]\S*))?)*\s+commit\b", kit.command(ev)):
        return None
    top = kit.root(ev)
    if time.time() - int(kit.git(top, "log", "-1", "--format=%ct").strip() or 0) > 300:          # it was made in another repo, or not at all
        return None
    try:
        said = json.loads((top / ".claude" / "flow" / "anchor.json").read_text(encoding="utf-8"))
        goal, globs = str(said["goal"]), [within(str(g)) for g in said["object"]]
    except (OSError, ValueError, KeyError, TypeError):
        return None
    rows = [x.split("\n") for x in kit.git(top, "log", "--no-merges", f"-{RUN + 1}", "--name-only", "--format=%x01%h %s").split("\x01")[1:]]
    rows = [(r[0], [n for n in r[1:] if n]) for r in rows]
    mine = [any(fnmatch(n, g) for n in names for g in globs) for _, names in rows]
    if len(rows) < RUN or any(mine[:RUN]):
        return None
    head = rows[0][0].split(" ")[0]
    seen = kit.load(kit.home(top), STATE, {})
    if seen.get("inside") in [r[0].split(" ")[0] for r in rows[1:]] or seen.get("inside") == head:      # the same stretch: said already
        kit.save(kit.home(top), STATE, {"inside": head})
        return None
    kit.save(kit.home(top), STATE, {"inside": head})
    return kit.context("PostToolUse", f"[goal.drift] The last {RUN} commits touch nothing of the outcome ({goal[:160]}): "
                       + "; ".join(r[0][:70] for r in rows[:RUN]) + ". Is that on purpose? If yes, say so to the owner in a line; if not, make the next act one on the outcome.")


def selftest() -> int:
    top = kit.sandbox()

    def commit(name: str, command: str = "git commit -qm x") -> str:
        path = top / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(path.read_text(encoding="utf-8") + "x\n" if path.is_file() else "x\n", encoding="utf-8")
        kit.git(top, "add", "-A")
        kit.git(top, "commit", "-q", "--no-verify", "-m", f"about {name}")
        return str(reply({"hook_event_name": "PostToolUse", "tool_name": "Bash", "cwd": str(top), "tool_input": {"command": command}}) or "")
    bad = ["it speaks with no anchor"] * any([commit("tools/a.py"), commit("tools/b.py"), commit("tools/c.py")])
    (top / ".claude" / "flow").mkdir(parents=True)
    (top / ".claude" / "flow" / "anchor.json").write_text(json.dumps({"goal": "people can order a kettle", "object": ["shop/*"]}), encoding="utf-8")
    said = [commit("shop/till.py"), commit("tools/a.py"), commit("tools/b.py"), commit("tools/c.py"), commit("tools/d.py"), commit("tools/a.py")]
    bad += [f"three commits off the outcome: spoke at {[bool(x) for x in said]}, not only at the third"] * ([bool(x) for x in said] != [False, False, False, True, False, False])
    bad += ["it does not name the goal"] * ("order a kettle" not in said[3])
    said = [commit("shop/till.py"), commit("tools/a.py"), commit("tools/b.py"), commit("tools/c.py")]
    bad += ["a new stretch is not named"] * (not said[3] or any(said[:3]))
    bad += ["it speaks after a command that is no commit"] * bool(commit("tools/z.py", "git status") or commit("tools/z.py", "git log --grep commit"))
    bad += [f"{g!r} is not read as what is in src" for g in ("src", "src/", "./src/*") if not fnmatch("src/a/b.py", within(g))] + ["a file is read as a folder"] * (within("app.py") != "app.py")
    (top / ".claude" / "flow" / "anchor.json").write_text("[1]", encoding="utf-8")
    bad += ["an anchor that is not one is not passed over"] * bool(commit("tools/z.py"))
    return kit.report("goal.drift", bad)


if __name__ == "__main__":
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else kit.run(reply)
