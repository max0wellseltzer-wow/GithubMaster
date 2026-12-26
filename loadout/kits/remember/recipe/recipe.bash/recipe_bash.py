"""Records each shell command that succeeded in a session and prints them as a replayable bash script.

    PostToolUse hook (Bash, Edit, Write), UserPromptSubmit hook:  python -S -B .claude/hooks/recipe_bash.py --hook
    python recipe_bash.py [session_id|last]      the script for a session (default: the newest)
    python recipe_bash.py propose [--min 3] [--out DIR]   a run of commands done by hand in 3+ sessions, as a proposal
    python recipe_bash.py --selftest

Failed or interrupted commands are not kept. Each command is kept with the folder it began in (the event names the
folder it ENDED in, so that is the one the call before ended in; until 2026-12-24 a `cd x && ...` was replayed from
inside x), and the script has a cd line where the two do not follow on. It leaves out lines made only of read-only
commands (ls, cat, grep, git status, git log, git diff and the like); `ls; touch x` stays whole. A file changed with
Edit or Write is no command: it stands as a `# changed by hand` line, so a replay is not taken for the whole session.
Kept in the git folder (recipe-bash.json), the last 20 sessions.

The hook speaks twice. When the last TELL or more commands were also run in a row in two earlier sessions, it says so
once and names `propose`. When the owner asks for a script of what was done, it names `last`.

propose (the recipe compiler, wayfinder systems/06): by code, no model. It reads every session this clone kept
(the main checkout's git folder and each worktree's) and memory.recipes' ghm-recipes.jsonl beside them, finds a run
of 2 to 6 commands done in MIN or more sessions (the session's folder written as `.`), and writes it twice, as
<name>.sh and as a slash command <name>.md, each naming the sessions it came from. PROPOSED, never installed: the
files go to the git folder's recipe-proposals/ (or --out), an existing file is never overwritten, and moving one
to scripts/ or .claude/commands/ is the owner's call.
"""

from __future__ import annotations

import datetime
import os
import re
import shlex
import sys
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)]
if not (HERE / "hookkit.py").is_file() and HERE.parent.name != ".claude":      # beside decides; in GithubMaster the kit's folder, after the standard library
    sys.path += [str(p) for p in HERE.parents if p.name == "kits"][:1]
import hookkit as kit  # noqa: E402

STATE = "recipe-bash.json"
SESSIONS = 20
QUIET = re.compile(r"^\s*(ls|cat|head|tail|grep|rg|pwd|echo|wc|sort|uniq|stat|file|which|diff|find(?!.*\s-(?:delete|exec|execdir|ok|okdir|fprint)\b)|git\s+(status|log|diff|show)"
                   r"|git\s+branch(?=(?:\s+-(?:a|r|v+|-all|-remotes|-list|-show-current))*\s*$))(?![\w-])", re.S)
TELL = 3
ASKED = re.compile(r"\b(?:script|recipe)\b[^.\n]{0,40}\b(?:what (?:you|we)(?:'ve)? (?:just )?(?:did|ran|done|run)|(?:these|those|the|your) (?:commands|steps)|this session)\b"
                   r"|\breplay (?:what (?:you|we)|this session|these commands|those commands)\b", re.I)


def quiet(cmd: str) -> bool:
    """The line only reads: every command in it is on the QUIET list and nothing is written with `>`."""
    bare = re.sub(r"'[^']*'|\"[^\"$`]*\"", "Q", cmd)
    bare = re.sub(r"\d?>&\d|[\d&]?>\s*/dev/null", " ", bare)
    if ">" in bare or "$(" in bare or "`" in bare:
        return False
    return all(QUIET.match(part) for part in re.split(r"&&|\|\||[;|&\n]", bare) if part.strip())


def worked(resp) -> bool:
    if not isinstance(resp, dict):
        return True
    code = resp.get("exit_code", resp.get("exitCode"))
    if resp.get("interrupted") or (code not in (None, 0)):
        return False
    return code == 0 or "error" not in str(resp.get("stderr") or "").lower()


def again(runs: dict, sid: str, told: list) -> tuple:
    """The last TELL or more commands of this session, when two other sessions ran them in a row too; () when not, or told."""
    lists = {s: doing_steps([r.get("cmd", "") for r in steps], next((r.get("cwd", "") for r in steps if r.get("cwd")), "")) for s, steps in runs.items()}
    mine = lists.pop(sid, [])
    for n in range(min(LONGEST, len(mine)), TELL - 1, -1):
        tail = mine[-n:]
        if sum(any(cmds[i:i + n] == tail for i in range(len(cmds) - n + 1)) for cmds in lists.values()) >= MIN - 1:
            return () if any(set(tail[:2]) <= set(old) for old in told) else tuple(tail)
    return ()


def reply(ev: dict) -> dict | None:
    if ev.get("hook_event_name") == "UserPromptSubmit":
        return kit.context("UserPromptSubmit", "[recipe] The commands that worked this session, as a script to run again: "
                           "python3 .claude/hooks/recipe_bash.py last") if ASKED.search(kit.prompt(ev)) else None
    edited = str((ev.get("tool_input") or {}).get("file_path") or "") if ev.get("tool_name") in ("Edit", "Write") else ""
    cmd = "" if edited else kit.command(ev)
    if not (edited or cmd.strip()) or not worked(ev.get("tool_response") if cmd else {}):
        return None
    top = kit.root(ev)
    data = kit.load(top, STATE)
    sid = str(ev.get("session_id") or "none")
    runs = data.get("runs", {})
    steps, after = runs.setdefault(sid, []), str(ev.get("cwd") or "")
    before = steps[-1].get("after", steps[-1].get("cwd", "")) if steps else os.environ.get("CLAUDE_PROJECT_DIR") or after
    here, file = Path(top).resolve(), Path(edited).resolve()        # a folder reached through a link has two names
    name = file.relative_to(here).as_posix() if edited and here in file.parents else edited
    if not (edited and steps and steps[-1].get("edited") == name):
        steps.append({**({"edited": name} if edited else {"cmd": cmd}), "cwd": before, "after": after})
    order = [s for s in data.get("order", []) if s != sid] + [sid]
    told = data.get("told") if isinstance(data.get("told"), list) else []
    run = again(runs, sid, told) if cmd and not quiet(cmd) else ()
    kit.save(top, STATE, {"order": order[-SESSIONS:], "runs": {s: runs[s] for s in order[-SESSIONS:] if s in runs}, "told": (told + [list(run)])[-20:] if run else told})
    return kit.context("PostToolUse", f"[recipe] The last {len(run)} commands were run one after another in {MIN - 1} or more earlier sessions too. "
                       "At the end of this task, offer the owner a script for them: python3 .claude/hooks/recipe_bash.py propose") if run else None


def script(steps: list) -> str:
    out, where = ["#!/usr/bin/env bash", "set -e"], ""
    for step in steps:
        if step.get("edited"):
            out.append(f"# changed by hand, not replayed: {step['edited']}")
            continue
        if quiet(step["cmd"]):                      # `echo x > f` writes: it stays
            continue
        if step["cwd"] and step["cwd"] != where:
            out.append(f"cd {shlex.quote(step['cwd'])}")
        out.append(step["cmd"].strip())
        where = step.get("after") or step["cwd"]
    return "\n".join(out)


MIN, LONGEST, MOST = 3, 6, 5


def stores(top) -> list:
    """Every git folder of this clone: the shared one and each worktree's (sessions in worktrees keep their own)."""
    common = kit.git(top, "rev-parse", "--git-common-dir").strip()
    if not common:
        return [kit.home(top)]
    common = (Path(top) / common).resolve()
    return [common] + sorted(p for p in (common / "worktrees").glob("*") if p.is_dir())


def doing_steps(cmds: list, cwd: str = "") -> list:
    """The commands that change something, the session's own folder written as `.`, a repeat in a row once."""
    out = []
    for cmd in cmds:
        cmd = " ".join((cmd.replace(cwd, ".") if len(cwd) > 1 else cmd).split())
        if cmd and not quiet(cmd) and (not out or out[-1] != cmd):
            out.append(cmd)
    return out


def sessions(top) -> dict:
    """source -> its commands, from recipe.bash's records and memory.recipes' recipes in every git folder."""
    import json
    found = {}
    for where in stores(top):
        try:
            data = json.loads((where / STATE).read_text(encoding="utf-8"))
        except (OSError, ValueError):
            data = {}
        for sid, runs in (data.get("runs") or {}).items():
            found[f"session {sid}"] = doing_steps([r.get("cmd", "") for r in runs], next((r.get("cwd", "") for r in runs if r.get("cwd")), ""))
        try:
            lines = (where / "ghm-recipes.jsonl").read_text(encoding="utf-8").splitlines()
        except OSError:
            lines = []
        for line in lines:
            try:
                r = json.loads(line)
            except ValueError:
                continue
            found[f"memory.recipes {r.get('t', '')}: {str(r.get('asked', ''))[:50]}"] = doing_steps(list(r.get("commands") or []) + [r.get("test") or ""])
    return found


def repeats(found: dict, least: int = MIN) -> list:
    """(commands, sources) for each run of 2..LONGEST commands done in `least`+ sources; longest first, and a run
    inside a kept one is left out unless more sources did it."""
    seen = defaultdict(set)
    for source, cmds in found.items():
        for n in range(2, LONGEST + 1):
            for i in range(len(cmds) - n + 1):
                seen[tuple(cmds[i:i + n])].add(source)
    kept = []
    for run, who in sorted(((r, w) for r, w in seen.items() if len(w) >= least), key=lambda x: (-len(x[0]), -len(x[1]), x[0])):
        inside = lambda big: any(big[i:i + len(run)] == run for i in range(len(big) - len(run) + 1))  # noqa: E731
        if not any(inside(big) and who <= bigwho for big, bigwho in kept):
            kept.append((run, who))
    return kept[:MOST]


def proposal_name(run: tuple) -> str:
    words = [w for c in (run[0], run[-1]) for w in re.findall(r"[a-z][a-z0-9]*", c.lower().split("&&")[-1])[:2]]
    return "-".join(words)[:40].strip("-") or "recipe"


def propose(top, least: int = MIN, out: Path | None = None) -> list:
    """Write each repeated run as a proposed script and slash command; the paths written."""
    out = Path(out) if out else kit.home(top) / "recipe-proposals"
    day, written = datetime.date.today().isoformat(), []
    for run, who in repeats(sessions(top), least):
        name, who = proposal_name(run), sorted(who)
        froms = "".join(f"#   {w}\n" for w in who)
        body = "\n".join(run)
        sh = (f"#!/usr/bin/env bash\n# PROPOSED by recipe.bash propose on {day}; not installed. Done by hand in "
              f"{len(who)} sessions:\n{froms}# To keep it: move it to scripts/ and chmod +x. Run it from the folder those "
              f"sessions ran it in (`.`).\nset -e\n{body}\n")
        md = (f"---\ndescription: {name}: {len(run)} commands done by hand in {len(who)} sessions (proposed by recipe.bash)\n"
              f"allowed-tools: Bash\n---\nPROPOSED on {day}, not installed: to keep it, move this file to "
              f".claude/commands/{name}.md.\nCame from:\n" + "".join(f"- {w}\n" for w in who) +
              f"\nRun these in order from the project folder; stop at the first that fails and say which:\n\n```bash\n{body}\n```\n")
        for path, text in ((out / f"{name}.sh", sh), (out / f"{name}.md", md)):
            if not path.exists():
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(text, encoding="utf-8")
            written.append(path)
    return written


def selftest() -> int:
    os.environ.pop("CLAUDE_PROJECT_DIR", None)        # a selftest run from a session: its cases name their own folder
    top = kit.sandbox()
    sub = top / "sub"
    sub.mkdir()
    ev = lambda cmd, resp, cwd=str(top): {"cwd": cwd, "session_id": "s1", "tool_input": {"command": cmd}, "tool_response": resp}
    reply(ev("make build", {"stdout": "ok"}))
    reply(ev("ls", {"stdout": "a"}))
    reply(ev("git status", {"exit_code": 0}))
    reply(ev("false", {"exit_code": 1}))
    reply(ev("sleep 9", {"interrupted": True}))
    reply(ev("bad", {"stderr": "Error: x"}))
    reply(ev("cd sub && make test", {"exit_code": 0}, str(sub)))      # the event names the folder the command ended in
    reply(ev("echo hi > out.txt", {"exit_code": 0}, str(sub)))
    data = kit.load(top, STATE)
    bad = ["wrong kept"] * ([s["cmd"] for s in data["runs"]["s1"]] != ["make build", "ls", "git status", "cd sub && make test", "echo hi > out.txt"])
    got = script(data["runs"]["s1"]).splitlines()
    bad += ["script wrong"] * (got[2:] != [f"cd {shlex.quote(str(top))}", "make build", "cd sub && make test", "echo hi > out.txt"])
    bad += replay_selftest()
    reply({**ev("touch plain", "ok"), "session_id": "r1"})                     # a response that is not a dict still counts
    reply({**ev("touch none", {}), "tool_response": None, "session_id": "r2"})
    bad += ["a non-dict response was not kept"] * ([s["cmd"] for s in kit.load(top, STATE)["runs"].get("r1", [])] != ["touch plain"]
                                                   or [s["cmd"] for s in kit.load(top, STATE)["runs"].get("r2", [])] != ["touch none"])
    for n in range(SESSIONS + 2):
        reply({**ev(f"true {n}", {"exit_code": 0}), "session_id": f"n{n}"})
    bad += [f"the ring holds {len(kit.load(top, STATE)['order'])} sessions, not 20"] * (len(kit.load(top, STATE)["order"]) != 20)
    if (HERE / "install.py").is_file():     # the installer copies the hook and wires it (absent once installed)
        import subprocess
        repo = kit.sandbox()
        done = subprocess.run([sys.executable, "-B", str(HERE / "install.py"), str(repo)], capture_output=True, text=True)
        wired = repo / ".claude" / "settings.json"
        bad += ["install.py did not copy and wire recipe_bash.py"] * (
            done.returncode != 0 or not (repo / ".claude" / "hooks" / "recipe_bash.py").is_file()
            or "recipe_bash.py" not in (wired.read_text(encoding="utf-8") if wired.is_file() else ""))
    bad += propose_selftest()
    return kit.report("RECIPE BASH", bad)


def replay_selftest() -> list:
    """The script does what the session did: run on the same start, it leaves the same files."""
    import shutil
    import subprocess
    bad, top = [], kit.sandbox()
    for name in ("sub", "made"):
        (top / name).mkdir()
    os.environ["CLAUDE_PROJECT_DIR"] = str(top)
    did = lambda cmd, after: reply({"cwd": str(after), "session_id": "r", "tool_name": "Bash", "tool_input": {"command": cmd}, "tool_response": {"exit_code": 0}})  # noqa: E731
    did("cd sub && touch in-sub", top / "sub")
    did("cd .. && touch in-top", top)
    did("ls; touch after-ls", top)
    did("git log 2>&1 | head -3", top)
    did("grep -rn 'a|b' . | sort | head", top)
    reply({"cwd": str(top), "session_id": "r", "tool_name": "Edit", "tool_input": {"file_path": str(top / "README.md")}, "tool_response": {"filePath": "x"}})
    del os.environ["CLAUDE_PROJECT_DIR"]
    text = script(kit.load(top, STATE)["runs"]["r"])
    git = Path(shutil.which("git") or "git").resolve()      # Windows' own `bash` is WSL's: Git's sits beside git.exe
    shell = next((str(b) for up in list(git.parents)[1:3] for b in [up / "bin" / "bash.exe"] if os.name == "nt" and b.is_file()), "bash")
    done = subprocess.run([shell, "-c", text], capture_output=True, text=True, cwd=str(top / "made"))
    missing = [n for n in ("sub/in-sub", "in-top", "after-ls") if not (top / n).is_file()]
    bad += [f"the replay left out {missing}, exit {done.returncode}: {done.stderr[-200:]}"] * (bool(missing) or done.returncode != 0)
    bad += [f"a read-only line was kept: {text}"] * ("git log" in text or "grep" in text)
    bad += ["an edit made with Edit is not named"] * ("# changed by hand, not replayed: README.md" not in text)
    for cmd, want in (("find . -name x -delete", False), ("git branch new", False), ("git branch -vv", True), ("cat a > b", False), ("ls 2>/dev/null", True), ("echo $(rm x)", False), ("lsof", False)):
        bad += [f"quiet({cmd!r}) is not {want}"] * (quiet(cmd) != want)
    # the third session that runs the same three commands in a row is told, once
    top = kit.sandbox()
    def session(sid, cmds):
        return [reply({"hook_event_name": "PostToolUse", "cwd": str(top), "session_id": sid, "tool_name": "Bash", "tool_input": {"command": c}, "tool_response": {"exit_code": 0}}) for c in cmds]
    chore = ["make clean", "make build", "ls", "make ship"]
    first = session("a", chore) + session("b", ["git pull", *chore]) + session("other", ["make build", "make test"])
    bad += ["told before the third time"] * any(first)
    third = session("c", chore + ["make notes"])
    bad += [f"the third time was told {sum(map(bool, third))} times"] * (sum(map(bool, third)) != 1 or "propose" not in str(third[3]))
    bad += ["told again in a fourth session"] * any(session("d", chore))
    say = lambda t: reply({"hook_event_name": "UserPromptSubmit", "cwd": str(top), "prompt": t})  # noqa: E731
    bad += ["a wish for a script of the session got no command"] * ("recipe_bash.py last" not in str(say("make a script of what you just did")))
    bad += ["an ordinary prompt was answered"] * (say("write a script that backs up the data") is not None or say("fix the build script") is not None)
    return bad


def propose_selftest() -> list:
    """Three sessions (one in a worktree, one a memory.recipes recipe) share build+test; two share only a lint."""
    import json
    top = kit.sandbox()
    wt = top.parent / (top.name + "-wt")
    kit.git(top, "worktree", "add", "-q", "-b", "wt", str(wt))
    def session(sid, cmds, where):
        for c in cmds:
            reply({"cwd": str(where), "session_id": sid, "tool_input": {"command": c}, "tool_response": {"exit_code": 0}})
    session("a1", ["git pull", "ls", f"cd {top} && make build", "make test", "git push"], top)
    session("a2", ["ruff check .", f"cd {wt} && make build", "git status", "make test"], wt)
    session("a3", ["ruff check .", "make clean"], top)
    (kit.home(top) / "ghm-recipes.jsonl").write_text(json.dumps(
        {"t": "2026-12-15", "asked": "fix the parser", "commands": ["cd . && make build"], "test": "make test"}) + "\n", encoding="utf-8")
    bad = []
    found = sessions(top)
    bad += ["propose did not read the worktree's sessions"] * ("session a2" not in found)
    got = repeats(found)
    bad += [f"propose found {[(r, sorted(w)) for r, w in got]}, not build+test in 3"] * (
        [r for r, _ in got] != [("cd . && make build", "make test")] or len(got[0][1]) != 3)
    bad += ["a run in 2 sessions was proposed"] * any("ruff check ." in r for r, _ in got)
    files = propose(top)
    texts = {p.suffix: p.read_text(encoding="utf-8") for p in files}
    bad += [f"propose wrote {[p.name for p in files]}"] * ([p.name for p in files] != ["make-build-make-test.sh", "make-build-make-test.md"])
    bad += ["the proposal does not name its sessions"] * any(w not in texts.get(".sh", "") + texts.get(".md", "")
                                                              for w in ("session a1", "session a2", "memory.recipes 2026-12-15"))
    bad += ["the proposal says nothing of being not installed"] * ("not installed" not in texts.get(".md", ""))
    bad += ["a proposal went into .claude/"] * (top / ".claude" / "commands").exists()
    if files:
        files[0].write_text("mine", encoding="utf-8")
        propose(top)
        bad += ["propose overwrote a proposal"] * (files[0].read_text(encoding="utf-8") != "mine")
    return bad


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    elif sys.argv[1:2] == ["propose"]:
        args = sys.argv[2:]
        pick = lambda flag, d: args[args.index(flag) + 1] if flag in args[:-1] else d  # noqa: E731
        made = propose(kit.root({}), int(pick("--min", MIN)), pick("--out", None))
        for path in made:
            print(path)
        print(f"recipe.bash propose: {len(made) // 2} run(s) done by hand in {pick('--min', MIN)}+ sessions; proposed, not installed")
    elif "--hook" in sys.argv:
        kit.run(reply)
    else:
        data = kit.load(kit.root({}), STATE)
        want = sys.argv[1] if sys.argv[1:2] and sys.argv[1] != "last" else (data.get("order") or [""])[-1]
        print(script(data.get("runs", {}).get(want, [])) if want in data.get("runs", {}) else f"no recipe for session '{want}'")
