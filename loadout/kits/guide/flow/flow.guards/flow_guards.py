"""flow.guards: a step of a flow brings its own guards, and they are gone when the step is.

    PreToolUse, PostToolUse, PostToolUseFailure, UserPromptSubmit, Stop, SubagentStop hook:  python -S -B flow_guards.py --hook
    python flow_guards.py --selftest

flow.py (loadout/skills/flow/flow-blocks) writes <git folder>/flow-duty/<run>.json while a run stands on a step that has
`guards:`, and takes it away when the step ends. This hook reads it and asks each guard named there, by the guard's own hook,
unchanged. With no such file it says nothing. A refusal is said with the step it belongs to.
Who is watched: the session that moves the run on, and its helpers. A run started in a plain terminal watches
every session of this checkout until a session moves it on; one of `flow.py drive` always does.
On every shell command that moves a run (flow.py run, next, done, then, stop) it leaves a mark (flow-guards.json), so flow.py can tell a hook that is awake in this
session from one that is only installed.
Seen as an edit: the edit tools, redirects, tee, sed -i, rm, mv, cp, and git's rm, mv, restore and `checkout --`, also after a `cd`
at the head of the line. Not seen: what a program writes by itself (python, a formatter, git apply, find -delete, a shell loop's variable).
While a guard is on duty, an edit seen so of the duty file or of the guards' own copies is refused. Where a run's folder is gone, its guards are too.
Asking the pieces and joining their answers is GHM modular's hybrid.py.
"""

from __future__ import annotations

import json
import os
import re
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
GHM = next((p.parent for p in HERE.parents if p.name == "loadout"), None)
sys.path[:0] = [str(HERE)] + ([str(GHM / "loadout/kits"), str(GHM / "loadout/kits/guide/flow/flow.mod"), str(GHM / "apps/modular")] if GHM else [])
import hookkit as kit  # noqa: E402

EVENTS = ("PreToolUse", "PostToolUse", "PostToolUseFailure", "UserPromptSubmit", "Stop", "SubagentStop")
MARK, BOARD = "flow-guards.json", "flow-duty"
MOVES = re.compile(r"""flow\.py["']?\s+(?:run|next|done|then|stop)\b""")
TOOLS = {"Edit", "Write", "Read", "Bash", "Agent", "Task", "Glob", "Grep", "NotebookEdit", "Skill", "WebFetch", "WebSearch"}


def board(top) -> Path:
    return kit.home(top) / BOARD


def mark(top) -> dict:
    """{"session", "at"} of the last call the hook saw that names flow.py; {} when there is none."""
    got = kit.load(top, MARK)
    return got if isinstance(got.get("at"), (int, float)) and isinstance(got.get("session"), str) else {}


def watching(ev: dict) -> list[dict]:
    """Every duty file that watches this session: of the checkout it is in, and of the project it was started in."""
    rows, session = [], str(ev.get("session_id") or "")
    project = os.environ.get("CLAUDE_PROJECT_DIR")
    for top in dict.fromkeys([kit.root(ev)] + [kit.root({"cwd": project})] * bool(project)):
        for path in sorted(board(top).glob("*.json")):
            try:
                row = json.loads(path.read_text(encoding="utf-8"))
                if not (Path(row["folder"]) / "state.json").is_file():      # its run was thrown away (git clean): nothing could end it any more
                    path.unlink()
                elif row["owner"] in ("", session):
                    rows.append(row)
            except (OSError, ValueError, KeyError, TypeError):
                continue
    return rows


def rule_fault(rule: str) -> str:
    """Why a rule could never hold, or ""."""
    name, _, inside = rule.partition("(")
    if not inside:
        return "" if name in TOOLS or name.startswith("mcp__") else "names no tool of Claude Code"
    if name not in ("Edit", "Write", "Read", "Bash"):
        return "only Edit, Write, Read and Bash take something in brackets here"
    if name != "Bash" and (re.search(r"[?{}\[\]]", inside) or inside.startswith(("~", "//"))):
        return "a path here is one inside the project, and * is its only wildcard"
    return ""


def matches(pattern: str, text: str) -> bool:
    return bool(re.fullmatch("".join(".*" if c == "*" else re.escape(c) for c in re.sub(r"\*+", "*", pattern)), text, re.S))


def breaks(rule: str, tool: str, what: str) -> bool:
    """Whether this one act (a tool, and the command or the path inside the project) is what the rule forbids."""
    name, _, inside = rule.partition("(")
    if name != tool and (name, tool) != ("Edit", "Write") and not (name.startswith("mcp__") and tool.startswith(name + "__")):
        return False
    if not inside:
        return True
    inside = inside[:-1]
    if name == "Bash":
        head = inside[:-2] if inside.endswith((":*", " *")) else None
        return matches(inside, what) if head is None else matches(head, what) or matches(head + " *", what)
    inside = inside.removeprefix("./").removeprefix("/").rstrip("/")
    return matches(inside, what) or matches(inside + "/*", what) or tool == "Write" and (what == "." or inside.partition("*")[0].startswith(what + "/"))


def plain(argv: list) -> list:
    """`git -C x --no-pager push` as `git push`."""
    words = [str(w) for w in argv]
    if words and words[0].rsplit("/", 1)[-1] == "git":
        words[0] = "git"
        while len(words) > 1 and words[1].startswith("-"):
            del words[1:3 if words[1] in ("-C", "-c", "--git-dir", "--work-tree", "--namespace") else 2]
    return words


def reached(ev: dict, runs: list) -> list[str]:
    """The files and folders this call writes, moves or removes, whole paths. A `cd` at the head of a line counts for the line."""
    tool, ask = str(ev.get("tool_name") or ""), ev.get("tool_input") if isinstance(ev.get("tool_input"), dict) else {}
    base = str(ev.get("cwd") or ".")
    for argv in runs:
        if argv[:1] != ["cd"]:
            break
        base = os.path.join(base, os.path.expanduser(argv[1] if len(argv) > 1 else "~"))
    files = [f for f in kit.writes(tool, ask) if not os.path.isdir(os.path.join(base, f))]        # `mv a .` writes ./a, not the folder
    for argv in runs:
        names = [w for w in argv[1:] if not w.startswith("-")]
        if argv[:1] == ["git"]:
            verb, names = (names or [""])[0], names[1:]
            if verb == "checkout":
                names = argv[argv.index("--") + 1:] if "--" in argv else []
            files += names if verb in ("mv", "restore", "checkout") or (verb == "rm" and "--cached" not in argv) else []
        elif argv[:1] and argv[0] in ("rm", "rmdir", "unlink", "truncate", "del", "Remove-Item", "Move-Item"):
            files += names
        elif argv[:1] and argv[0] in ("cp", "rsync", "ln", "install", "mv"):
            files += names[:-1] if argv[0] == "mv" else []
            files += [os.path.join(names[-1], os.path.basename(n)) if names[-1].endswith("/") or os.path.isdir(os.path.join(base, names[-1])) else names[-1] for n in names[:-1]]
        elif argv[:1] == ["dd"]:
            files += [w[3:] for w in names if w.startswith("of=")]
        elif argv[:1] and argv[0] in ("Set-Content", "Add-Content", "Out-File"):
            files += names[:1]
    return list(dict.fromkeys(os.path.realpath(os.path.join(base, os.path.expanduser(f))) for f in files if "$" not in f))


def ruled(rules: list, ev: dict, row: dict, runs: list, files: list) -> str:
    """The step's own rule this call breaks. A rule on edits holds for what a shell command writes too, and one on commands
    for each command of a line. The run's own folder stays open, since a step has to leave its notes there."""
    tool, ask = str(ev.get("tool_name") or ""), ev.get("tool_input") if isinstance(ev.get("tool_input"), dict) else {}
    top, own = os.path.realpath(row["top"]), os.path.realpath(row["folder"])
    inside = lambda f: os.path.relpath(f, top).replace("\\", "/") if (f + os.sep).startswith(top + os.sep) else ""  # noqa: E731
    acts = [("Write", inside(f)) for f in files if inside(f) and not f.startswith(own + os.sep)]
    if tool in kit.SHELL_TOOLS:
        acts += [("Bash", str(ask.get("command") or "")), *(("Bash", " ".join(argv)) for argv in runs)]
    elif tool == "Read":
        acts.append(("Read", inside(os.path.realpath(os.path.join(str(ev.get("cwd") or top), str(ask.get("file_path") or ""))))))
    elif tool not in kit.EDIT_TOOLS:
        acts.append((tool, ""))
    return next((rule for rule in rules for act, what in acts if breaks(rule, act, what)), "")


def reply(ev: dict) -> dict | None:
    """The joined answer of every guard on duty, as hybrid.py's {v, code, out, err}."""
    name, ask = ev.get("hook_event_name"), ev.get("tool_input") if isinstance(ev.get("tool_input"), dict) else {}
    line = str(ask.get("command") or "")
    if name == "PreToolUse" and MOVES.search(line):
        seen = {"session": str(ev.get("session_id") or ""), "at": time.time()}
        for top in dict.fromkeys(kit.root({"cwd": d}) for d in (ev.get("cwd"), os.environ.get("CLAUDE_PROJECT_DIR")) if d):
            kit.save(top, MARK, seen)
    rows = watching(ev)
    if not rows or name not in EVENTS:
        return None
    import hybrid as hy
    runs = [plain(argv) for argv in kit.commands(line)] if name == "PreToolUse" and line else []
    files = reached(ev, runs) if name == "PreToolUse" else []
    answers = []
    for row in rows:
        where = f" [on duty for the step `{row['block']}` of a flow, and only until its `flow.py done`; `flow.py stop --run {row['run']} --note WHY` ends the run]"
        got, top = [], Path(row["top"])
        if name == "PreToolUse":
            kept = [os.path.realpath(p) for p in (board(top) / f"{row['run']}.json", Path(row["folder"]) / "guards", Path(row["folder"]) / "state.json")]
            if any((k + os.sep).startswith(f + os.sep) or f.startswith(k + os.sep) for f in files for k in kept):
                got.append(hy.stop_with(name, "flow.guards: this is the record of who is on duty. `flow.py done` or `flow.py stop` changes it."))
            hit = ruled(row["rules"], ev, row, runs, files)
            got += [hy.stop_with(name, f"This step does without: {hit}.")] if hit else []
        got += [hy.on_duty({"name": guard, "hooks": post["hooks"]}, "flow-" + re.sub(r"\W+", "_", guard), row["step"], row["goal"], post["deny"], ev, top)
                for guard, post in row["guards"].items() if (Path(row["folder"]) / "guards" / guard).is_dir()]
        for r in got:
            asked = ((r["js"] or {}).get("hookSpecificOutput") or {}).get("permissionDecision") == "ask"
            answers.append(hy.stop_with(name, r["words"] + where) if r["v"] == "stop" and not asked else r)
    return hy.join(name, *answers) if answers else None


def main() -> None:
    ev = {}
    try:
        ev = kit.event()
        r = reply(ev)
    except Exception as why:
        kit.swallowed(ev, why)
        return
    if r:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        sys.stdout.write(r["out"])
        sys.stderr.write(r["err"])
        sys.exit(r["code"])


def selftest() -> int:
    """A real run of the real runner, and the hook asked as Claude Code asks it."""
    import subprocess
    top, bad = kit.sandbox(), []
    flow = GHM / "loadout/skills/flow/flow-blocks/flow.py"
    own = top / ".claude" / "flow" / "flows"
    own.mkdir(parents=True)
    (own / "t.flow").write_text('goal: x\ninspire guards="Edit(*), Bash(git push:*)"\nwork guards=secrets.write\nhandoff\n', encoding="utf-8")
    here = {**os.environ, "PYTHONIOENCODING": "utf-8", "CLAUDE_PROJECT_DIR": str(top)}
    here.pop("CLAUDECODE", None)

    def run(*words, **more):
        ran = subprocess.run([sys.executable, "-B", str(flow), *words], cwd=top, env={**here, **more}, capture_output=True, text=True, encoding="utf-8", errors="replace")
        return ran.stdout + ran.stderr

    def hook(tool, session="a", event="PreToolUse", cwd=top, **ask):
        ev = {"hook_event_name": event, "cwd": str(cwd), "session_id": session, "tool_name": tool, "tool_input": ask}
        ran = subprocess.run([sys.executable, "-S", "-B", str(Path(__file__).resolve()), "--hook"], input=json.dumps(ev), cwd=top, env=here,
                             capture_output=True, text=True, encoding="utf-8")
        return ran.stdout + ran.stderr

    key = {"file_path": str(top / "k.py"), "content": 'AWS_KEY = "AKIA' + 'Q3EGRZ7TPLM4XWVB"\n'}      # made up
    plain = {"file_path": str(top / "a.py"), "content": "x = 1\n"}
    bad += ["a flow with guards runs where no hook asks them"] * ("the hook that asks them is not in this project" not in run("run", "t"))
    line = {"hooks": [{"type": "command", "command": "python flow_guards.py --hook"}]}
    (top / ".claude" / "settings.json").write_text(json.dumps({"hooks": {e: [line] for e in EVENTS}}), encoding="utf-8")
    bad += ["a hook this session never loaded counts as awake"] * ("did not see this command" not in run("run", "t", CLAUDECODE="1"))
    hook("Bash", command="python flow.py run t")
    said = run("run", "t", CLAUDECODE="1")
    bad += [f"the run did not start with its guards: {said}"] * ("on duty until this step is done: Edit(*), Bash(git push:*)" not in said)
    folder = next(p for p in (top / ".flow").iterdir() if p.is_dir())
    bad += ["a step that edits nothing lets an edit by"] * ("does without: Edit(*)" not in hook("Write", **plain))
    bad += ["it lets a shell write by"] * ("does without: Edit(*)" not in hook("Bash", command="echo 1 > .flow/../a.py"))
    bad += ["a rule on a command does not hold"] * ("Bash(git push:*)" not in hook("Bash", command="cd . && git push origin x"))
    bad += ["words about a command are taken for it"] * bool(hook("Bash", command="git commit -m 'then git push it'"))
    bad += ["the step cannot leave its own notes"] * bool(hook("Write", file_path=str(folder / "NOTE.md"), content="x"))
    bad += ["it lets a removal after a cd by"] * ("does without: Edit(*)" not in hook("Bash", command=f"cd '{top.as_posix()}' && rm README.md"))
    bad += ["git's own options hide a push"] * ("Bash(git push:*)" not in hook("Bash", command="git -C . --no-pager push origin x"))
    bad += ["a session that went elsewhere is not watched"] * ("does without" not in hook("Write", cwd=top.parent, **plain))
    bad += ["a file moved into a folder counts as the folder"] * ("who is on duty" in hook("Bash", command="mv README.md ."))
    bad += ["it refuses output kept outside the project"] * bool(hook("Bash", command="ls > /tmp/out.txt"))
    bad += ["it refuses a command that only begins alike"] * bool(hook("Bash", command="git push-info"))
    bad += ["the guards' record can be thrown away"] * ("who is on duty" not in hook("Bash", command="rm -rf .git/flow-duty"))
    bad += ["another session is watched"] * bool(hook("Write", session="b", **plain))
    bad += ["it speaks where nothing is wrong"] * bool(hook("Bash", command="ls"))
    hook("Bash", command="python flow.py done")
    run("done", "--note", "x", CLAUDECODE="1")
    got = hook("Write", **key)
    bad += [f"the second step's guard lets a key by: {got}"] * ('"deny"' not in got or "the step `work`" not in got)
    bad += ["the first step's rules are still on"] * bool(hook("Write", **plain))
    run("done", "--note", "x", CLAUDECODE="1")
    bad += [f"a guard stayed after its step: {hook('Write', **key)}"] * bool(hook("Write", **key))
    bad += ["its duty file stayed"] * any(board(top).glob("*.json"))
    run("stop", "--note", "x")
    run("run", "t")
    bad += ["a run from a terminal does not watch the sessions here"] * ("does without" not in hook("Write", session="b", **plain) and bool(mark(top)))
    run("stop", "--note", "x")
    bad += ["a stopped run still guards"] * bool(hook("Write", **plain))
    run("run", "t")
    run("done", "--note", "x")
    bad += ["the third run does not stand on its guarded step"] * ('"deny"' not in hook("Write", **key))
    run("run", "t", "--goal", "slow")
    hook("Bash", command="python flow.py next")
    run("next", CLAUDECODE="1")
    bad += ["the session that asks for the step is not the one watched"] * bool(hook("Bash", session="b", command="git push"))
    kit.shutil.rmtree(top / ".flow")
    bad += ["guards outlive a run whose folder is gone, and nothing can end them"] * bool(hook("Bash", command="git push") or hook("Write", **key))
    bad += [f"{r}: {rule_fault(r)!r}" for r in ("Edits(a)", "Edit(~/x)", "Edit(a?)", "Skill(x)", "Webfetch") if not rule_fault(r)]
    bad += ["a rule does not reach what it names"] * (not (breaks("Edit(src)", "Write", "src/a") and breaks("Edit(/src/*)", "Write", "src/a") and breaks("mcp__g", "mcp__g__x", "")
                                                      and breaks("Bash(git push *)", "Bash", "git push") and breaks("Edit", "Write", "a")
                                                      and breaks("Edit(src/*)", "Write", "src")) or breaks("Edit(src/*)", "Write", "srcs/a"))
    kit.shutil.rmtree(top, ignore_errors=True)
    return kit.report("FLOW GUARDS", bad)


if __name__ == "__main__":
    if sys.argv[1:] == ["--selftest"]:
        sys.exit(selftest())
    main()
