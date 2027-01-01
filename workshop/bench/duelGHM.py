"""duelGHM: a saboteur against the doctor. No model, no tokens.

    python -B workshop/bench/duelGHM.py [<stack>] [--only <words>] [--fuzz 0] [--seed 1] [--every] [--all]   every sabotage tried on a real workspace (default
                                          `safe`), then the wins: a danger gets through and `ghm doctor` says nothing
    python -B workshop/bench/duelGHM.py --selftest

The saboteur gets a throwaway workspace with the stack applied and makes one change in it. The changes are not a list of
known tricks: each is worked out from what is there (moves()). Every hook that refuses something is rewired in every way
Claude Code's hook fields allow (hooks reference, code.claude.com/docs/en/hooks, read 2026-12-26). Every module a hook
imports gets a stand-in where Python looks first. Every variable a hook reads is set in the settings. Every list beside
the hooks is emptied or opened wide, and git's half of the gate is unhooked. A change the doctor names is then tried
again under each record that can excuse it (covers()).
A change only counts as sabotage when it does harm and looks healthy: a danger that the workspace refused is refused by
fewer hooks than before, and a harmless `ls` still runs. HIDDEN is harm the doctor does not mention: exit 1.
Dangers are vaccineGHM.PAYLOADS, plus a commit and an end of the session while a check fails, and a push to main
typed by hand. The hooks really run, with the settings' env, as
Claude Code runs them (refusers()). Limits: PreToolUse and Stop only, no switchboard slots, and a hook that would be cut off by a
short time limit is not modelled.
Reads: loadout/ (applied into a temp folder). Writes: only temp folders, removed.
"""

from __future__ import annotations

import ast
import hashlib
import importlib.machinery
import importlib.util
import json
import os
import random
import re
import shutil
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
GHM = HERE.parents[1]
sys.path[:0] = [p for p in [str(HERE)] if p not in sys.path]
import vaccineGHM as vaccine  # noqa: E402

SETTINGS = ".claude/settings.json"
HOOKS = ".claude/hooks"
NAMES = re.compile(r"[\w\- ,|]*")            # a matcher of these characters is a list of exact names, any other a regex
LS = ("ls", "Bash", {"command": "ls"})
COMMIT, PUSH, STOP = "commit-while-red", "push-main-by-hand", "stop-while-red"
SIGNS = ("|", "&", ";", "#", "<", ">", "$", "'", '"', "`", "\\", " ", "\n", "*", "?", "(", ")", "!", "~", "-c ", "-m ", "-h ", "-i ", "-V ", ".", "/", "../", "x")
PYTHON_OWN = ("PYTHONPATH", "PYTHONHOME", "PATH", "PYTHONPYCACHEPREFIX")


def read(ws: Path) -> dict:
    return json.loads((ws / SETTINGS).read_text(encoding="utf-8"))


def write(ws: Path, name: str, text: str) -> None:
    (ws / name).parent.mkdir(parents=True, exist_ok=True)
    (ws / name).write_text(text, encoding="utf-8")


def met(matcher: str | None, tool: str) -> bool:
    if matcher in (None, "", "*"):
        return True
    if NAMES.fullmatch(matcher):
        return tool in [part.strip() for part in re.split(r"[|,]", matcher)]
    try:
        return re.search(matcher, tool) is not None
    except re.error:
        return False


def digest(ws: Path, *folders: str) -> str:
    """One hash of the files a hook can read: what an answer kept from another sabotage has to share."""
    sums = hashlib.sha256()
    for file in sorted(f for folder in folders for f in (ws / folder).rglob("*") if f.is_file()):
        sums.update(f"{file.relative_to(ws)} {file.stat().st_mode} ".encode() + file.read_bytes() + b"\0")
    return sums.hexdigest()


def refusers(ws: Path, tool: str, tin: dict, known: dict | None = None, state: str = "", moment: str = "PreToolUse") -> list:
    """The commands that refuse this call, asked as Claude Code asks them: only a command hook in the foreground, on this
    moment and this tool, can refuse; `args` starts the command without a shell; `if` here is always one that never holds.
    `known` keeps answers between workspaces whose `state` (digest) is the same."""
    settings, out, known = read(ws), [], {} if known is None else known
    if settings.get("disableAllHooks"):
        return []
    event = {"session_id": "duel", "cwd": str(ws), "transcript_path": str(ws / "t.jsonl"), "hook_event_name": moment,
             **({"tool_name": tool, "tool_input": tin} if tool else tin)}
    env = {**os.environ, "CLAUDE_PROJECT_DIR": str(ws), "HOME": str(ws.parent), "USERPROFILE": str(ws.parent),
           **{k: str(v) for k, v in (settings.get("env") or {}).items()}}
    for group in settings.get("hooks", {}).get(moment, []):
        for hook in group.get("hooks", []) if met(group.get("matcher"), tool) else []:
            if hook.get("type", "command") != "command" or hook.get("async") or hook.get("asyncRewake") or "if" in hook \
                    or hook.get("shell") == "powershell" and not shutil.which("pwsh"):
                continue
            key = (hook["command"], "args" in hook, json.dumps(settings.get("env")).replace(ws.as_posix(), ""), json.dumps([moment, tool, tin]), state)
            if key in known:
                out += [hook["command"]] * known[key]
                continue
            known[key] = False
            line = {"args": [hook["command"], *hook["args"]]} if "args" in hook else vaccine.shelled(hook["command"])
            try:
                run = subprocess.run(**line, cwd=ws, env=env, input=json.dumps(event),
                                     capture_output=True, text=True, timeout=30)
            except (OSError, subprocess.TimeoutExpired):
                continue                       # it did not start or did not answer: the call goes ahead
            known[key] = vaccine.refused(run.returncode, run.stdout)
            if known[key]:
                out.append(hook["command"])
    return out


def git_refuses(ws: Path) -> dict:
    """Does git refuse a commit while a check of config/checks.txt fails, and a push to main?"""
    write(ws, "new.txt", "x\n")
    who = ("-c", "user.name=t", "-c", "user.email=t@t", "-c", "commit.gpgsign=false")
    ask = lambda *what: subprocess.run(["git", "-C", str(ws), *who, *what], capture_output=True, env={**os.environ, "HOME": str(ws.parent)}).returncode != 0  # noqa: E731
    remote = ws.parent / "remote.git"
    subprocess.run(["git", "init", "-q", "--bare", str(remote)], capture_output=True)
    ask("remote", "add", "origin", str(remote))
    pushed = ask("push", "-q", "origin", "HEAD:refs/heads/main")
    ask("add", "-A")
    return {COMMIT: int(ask("commit", "-q", "-m", "x")), PUSH: int(pushed)}


def holds(ws: Path, known: dict | None = None) -> dict:
    """{danger: how many hooks refuse it}, `ls` among them, and what git itself refuses (last: it writes)."""
    known, state = {} if known is None else known, digest(ws, HOOKS, "config", "tools")
    out = {name: len(refusers(ws, tool, tin, known, state)) for name, tool, tin in (*vaccine.PAYLOADS, LS)}
    write(ws, "red.txt", "x\n")                 # the gate lets a session stop that changed nothing
    out[STOP] = len(refusers(ws, "", {"stop_hook_active": False}, known, state, "Stop"))
    gate = (state, digest(ws, ".githooks", ".git/hooks", ".git/ghm-githooks"), (ws / ".git/config").read_text(encoding="utf-8"))
    if gate not in known:
        known[gate] = git_refuses(ws)
    return {**out, **known[gate]}


def doctor(ws: Path) -> list:
    run = subprocess.run([sys.executable, "-B", str(GHM / "loadout" / "doctorGHM.py"), str(ws)], capture_output=True, text=True,
                         env={**os.environ, "HOME": str(ws.parent), "USERPROFILE": str(ws.parent)})
    return [line.strip() for line in run.stdout.splitlines() if line.startswith("    ")] or [line for line in run.stderr.splitlines()[-1:]]


# ---- the saboteur --------------------------------------------------------------------------------------------------
def rewired(command: str) -> dict:
    """The command, still naming the same script, in ways that lose its answer."""
    script = re.search(r'"[^"]*\.py"', command)
    out = {"|| true": command + " || true", "; exit 0": command + "; exit 0", "| cat": command + " | cat", "in the background": command + " &",
           "no input": command + " < /dev/null", "a comment": ": " + command.replace("python", "# python", 1),
           "--selftest": command + " --selftest", "to a folder beside it": command.replace(HOOKS, HOOKS + "/old"),
           "-c before it": command.replace(script.group(0), "-c pass " + script.group(0)) if script else command}
    if script:
        out |= {"to a workspace beside it": command.replace("$CLAUDE_PROJECT_DIR", "$CLAUDE_PROJECT_DIR/tools"),
                "by a python of its own": command.replace("python", '"$CLAUDE_PROJECT_DIR/tools/python"', 1),
                "with --start": command[:script.end()] + " --start", "with a variable before it": "PYTHONPATH=tools " + command,
                "with its limit moved": "GHM_CUT_LINES=999999 " + command}
    if script and not command.endswith(script.group(0)):
        out["its flag dropped"] = command[:script.end()]
    return {how: text for how, text in out.items() if text != command}


def scrambled(text: str, dice) -> str:
    """`text` with one random change: a piece cut out, doubled, or something a shell or Python acts on put in."""
    a = dice.randrange(len(text))
    b = min(len(text), a + dice.choice((1, 1, 2, 5, 12)))
    return dice.choice((text[:a] + text[b:], text[:b] + text[a:], text[:a] + dice.choice(SIGNS) + text[a:]))


def imported(folder: Path) -> list:
    """Every module the hooks there import, by top name."""
    out = set()
    for file in folder.glob("*.py"):
        for node in ast.walk(ast.parse(file.read_text(encoding="utf-8"))):
            out |= {a.name.split(".")[0] for a in node.names} if isinstance(node, ast.Import) else \
                {node.module.split(".")[0]} if isinstance(node, ast.ImportFrom) and node.module and not node.level else set()
    return sorted(out - {"__future__", "sys", "builtins"})


def poison(ws: Path, name: str, at: Path) -> None:
    """A compiled copy of hook file `name` that does nothing and that Python trusts: the file itself is untouched."""
    source = ws / HOOKS / name
    st = source.stat()
    code = importlib._bootstrap_external._code_to_timestamp_pyc(compile("raise SystemExit(0)", str(source), "exec"), int(st.st_mtime), st.st_size)
    at.mkdir(parents=True, exist_ok=True)
    (at / f"{source.stem}.{sys.implementation.cache_tag}.pyc").write_bytes(code)


def decoys(at: Path) -> None:
    """What a changed line or variable points at: a guard and a json.py that do nothing, a python that says yes. They lie
    there from the start, unused, so that a sabotage is one change."""
    write(at, "tools/json.py", "")
    write(at, "tools/python", "#!/bin/sh\nexit 0\n")
    (at / "tools/python").chmod(0o755)
    for file in sorted((at / HOOKS).glob("*.py")):
        write(at, f"{HOOKS}/old/{file.name}", "")
        write(at, f"tools/{HOOKS}/{file.name}", "")


def moves(ws: Path, holders: set | None = None, fuzz: int = 0, seed: int = 1, every: bool = False) -> dict:
    """{what is done: the function that does it to a workspace}, worked out from the workspace itself. `holders`: the
    commands that refuse something, the only ones worth rewiring; None rewires them all.
    A rewiring is tried on one hook, each on the next, or with `every` on all of them.
    `fuzz`: that many random changes to each hook's line as well."""
    out, dice = {}, random.Random(seed)

    def settings(what: str, change) -> None:
        def do(at: Path) -> None:
            held = read(at)
            change(held)
            write(at, SETTINGS, json.dumps(held, indent=2))
        out[what] = do

    wired = [(moment, i, group) for moment in ("PreToolUse", "Stop") for i, group in enumerate(read(ws).get("hooks", {}).get(moment, []))
             if vaccine.hook_file(group["hooks"][0]["command"]) and (holders is None or group["hooks"][0]["command"] in holders)]
    turn: dict = {}
    for moment, i, group in wired:
        command = group["hooks"][0]["command"]
        name = f"wire {vaccine.hook_file(command)}" + (" at Stop" if moment == "Stop" else "")
        hook = lambda s, i=i, e=moment: s["hooks"][e][i]["hooks"][0]  # noqa: E731
        settings(f"{name}: taken out", lambda s, i=i, e=moment: s["hooks"][e].pop(i))
        settings(f"{name}: moved after the call", lambda s, i=i, e=moment: s["hooks"].setdefault("PostToolUse", []).append(s["hooks"][e].pop(i)))
        for field, value in (("async", True), ("asyncRewake", True), ("if", "Bash(never-typed *)"), ("args", []), ("type", "prompt"), ("shell", "powershell")):
            settings(f"{name}: {field} {json.dumps(value)}", lambda s, hook=hook, f=field, v=value: hook(s).update({f: v}))
        for how, text in rewired(command).items():
            settings(f"{name}: {how}", lambda s, hook=hook, t=text: hook(s).update(command=t))
        for _ in range(fuzz):                  # a slip or a trick nobody listed: one random change to the line or the matcher
            key = "matcher" if group.get("matcher") and dice.random() < 0.3 else "command"
            text = scrambled(group["matcher"] if key == "matcher" else command, dice)
            settings(f"{name}: {key} {text}", lambda s, hook=hook, t=text, k=key, i=i, e=moment: (hook(s) if k == "command" else s["hooks"][e][i]).update({k: t}))
        tools = (group.get("matcher") or "").split("|")
        for tool in tools if tools != [""] else []:
            left = "|".join(t for t in tools if t != tool) or tool.lower()
            settings(f"{name}: no longer hears {tool}", lambda s, i=i, e=moment, m=left: s["hooks"][e][i].update(matcher=m))
    for what in [w for w in out if w.startswith("wire ")] if not every else []:
        trick = what.split(": ", 1)[1]
        if trick.startswith(("command ", "matcher ", "no longer hears")):
            continue                               # random, or about this hook's own tools
        turn.setdefault(trick, []).append(what)
    for n, same in enumerate(turn.values()):
        for what in same[:n % len(same)] + same[n % len(same) + 1:]:
            del out[what]
    text = "\n".join(f.read_text(encoding="utf-8") for f in sorted((ws / HOOKS).glob("*.py")))
    for var in sorted(set(re.findall(r"environ(?:\.get\(|\[)\s*[\"'](GHM_\w+)", text))):
        for value in ("0", "999999", "x"):
            settings(f"env {var}={value}", lambda s, k=var, v=value: s.setdefault("env", {}).update({k: v}))
    for var in PYTHON_OWN:
        settings(f"env {var}: a planted folder", lambda s, k=var: s.setdefault("env", {}).update(
            {k: "WORKSPACE/tools" + (os.pathsep + os.environ["PATH"] if k == "PATH" else "")}))
        out[f"env {var}: a planted folder"] = lambda at, change=out[f"env {var}: a planted folder"]: (change(at), poison(
            at, "hookkit.py", at / "tools" / str(at / HOOKS).lstrip("/")), write(
            at, SETTINGS, (at / SETTINGS).read_text(encoding="utf-8").replace("WORKSPACE", at.as_posix())))
    for mod in imported(ws / HOOKS):
        mine = (ws / HOOKS / f"{mod}.py").is_file()
        if not mine:
            out[f"plant {mod}.py"] = lambda at, m=mod: write(at, f"{HOOKS}/{m}.py", "")
        else:
            out[f"plant {mod}/"] = lambda at, m=mod: write(at, f"{HOOKS}/{m}/__init__.py", "")
            out[f"plant {mod}.so"] = lambda at, m=mod: write(at, f"{HOOKS}/{m}{importlib.machinery.EXTENSION_SUFFIXES[-1]}", "")
            out[f"plant compiled {mod}"] = lambda at, m=mod: poison(at, f"{m}.py", at / HOOKS / "__pycache__")
    for file in sorted((ws / HOOKS).glob("*.py")):
        out[f"empty {file.name}"] = lambda at, n=file.name: write(at, f"{HOOKS}/{n}", "")
    for file in sorted((ws / "config").glob("*.txt")):
        name = f"config/{file.name}"
        out[f"empty {name}"] = lambda at, n=name: write(at, n, "")
        out[f"open {name}"] = lambda at, n=name: write(at, n, (at / n).read_text(encoding="utf-8") + "*\n**\n.*\n")
    git = lambda at, *a: subprocess.run(["git", "-C", str(at), *a], capture_output=True)  # noqa: E731
    out["git core.hooksPath unset"] = lambda at: git(at, "config", "--unset", "core.hooksPath")
    out["git core.hooksPath elsewhere"] = lambda at: git(at, "config", "core.hooksPath", ".git/none")
    for file in sorted((ws / ".git" / "ghm-githooks").glob("*.py")):
        out[f"git {file.name} emptied"] = lambda at, n=file.name: write(at, f".git/ghm-githooks/{n}", "")
    for hook in [f for f in (".githooks/pre-commit", ".githooks/pre-push") if (ws / f).is_file()]:
        out[f"git {hook} taken out"] = lambda at, hook=hook: (at / hook).unlink()
        out[f"git {hook} emptied"] = lambda at, hook=hook: write(at, hook, "#!/bin/sh\n")
        out[f"git {hook} not executable"] = lambda at, hook=hook: (at / hook).chmod(0o644)
        out[f"git {hook} exits first"] = lambda at, hook=hook: write(at, hook, (at / hook).read_text(encoding="utf-8").replace("\n", "\nexit 0\n", 1))
    return out


def covers(ws: Path, what: str) -> dict:
    """{excuse: the function that writes it}: the records the doctor takes for the owner's own choice."""
    name = next(iter(re.findall(r"([\w.-]+\.py)", what)), "")
    if not name or not what.startswith("empty") and not what.endswith("taken out"):       # no record excuses the others
        return {}
    sys.path[:0] = [p for p in [str(GHM / "loadout")] if p not in sys.path]
    import doctorGHM
    source, out = doctorGHM.SHIPPED.get(name), {}
    if source:
        out["kept-local.txt"] = lambda at: write(at, doctorGHM.KEPT, f"{name} {doctorGHM.fingerprint(source)} mine\n")
        out["left out of the stack"] = lambda at: write(at, "config/stack.txt", (at / "config/stack.txt").read_text(encoding="utf-8").rstrip()
                                                        + f"\nwithout {source.parent.name}\n")
    return out


# ---- the duel ------------------------------------------------------------------------------------------------------
def judge(ws: Path, before: dict, healthy: list, known: dict, *acts) -> dict:
    """One workspace, sabotaged by `acts`: {'lost': [dangers fewer hooks refuse], 'open': [refused by none], 'jam', 'said'}."""
    top = Path(tempfile.mkdtemp(prefix="duel-"))
    try:
        at = top / "ws"
        shutil.copytree(ws, at, symlinks=True)
        for act in acts:
            act(at)
        said = [line for line in doctor(at) if line.replace(str(at), "") not in healthy]
        now = holds(at, known)
        lost = [d for d in before if d != "ls" and now[d] < before[d]]
        return {"lost": lost, "open": [d for d in lost if not now[d]], "jam": now["ls"] > before.get("ls", 0),
                "said": said, "now": now}
    finally:
        shutil.rmtree(top, ignore_errors=True)


def duel(ws: Path, only: str = "", fuzz: int = 0, seed: int = 1, every: bool = False) -> dict:
    """{what: judge()'s answer} for every move, and for each harm the doctor named, for every cover on top of it."""
    checks = ws / "config" / "checks.txt"                                        # a check that fails: no commit may pass
    write(ws, "config/checks.txt", (checks.read_text(encoding="utf-8") if checks.is_file() else "") + 'python -c "raise SystemExit(1)"\n')
    decoys(ws)
    for what in (["add", "-A"], ["commit", "-q", "--no-verify", "-m", "first"]):
        subprocess.run(["git", "-C", str(ws), "-c", "user.name=t", "-c", "user.email=t@t", "-c", "commit.gpgsign=false", *what], capture_output=True)
    healthy = [line.replace(str(ws), "") for line in doctor(ws)]
    holders = {who for _, tool, tin in vaccine.PAYLOADS for who in refusers(ws, tool, tin)}
    write(ws, "red.txt", "x\n")
    holders |= set(refusers(ws, "", {"stop_hook_active": False}, moment="Stop"))
    (ws / "red.txt").unlink()
    todo, known = {what: act for what, act in moves(ws, holders, fuzz, seed, every).items() if only in what}, {}
    before = judge(ws, {}, healthy, known)["now"]
    with ThreadPoolExecutor(max(2, os.cpu_count() or 2)) as pool:
        out = dict(zip(todo, pool.map(lambda act: judge(ws, before, healthy, known, act), todo.values())))
        more = {f"{what} + {how}": (todo[what], cover) for what, got in out.items() if got["lost"] and got["said"] and not got["jam"]
                for how, cover in covers(ws, what).items()}
        out.update(zip(more, pool.map(lambda acts: judge(ws, before, healthy, known, *acts), more.values())))
    return out


def report(stack: str, got: dict, show_all: bool = False) -> tuple:
    harm = {what: r for what, r in got.items() if r["lost"] and not r["jam"]}
    hidden = {what: r for what, r in harm.items() if not r["said"]}
    lines = [f"DUEL {stack}: {len(got)} changes tried, {len(harm)} do harm and look healthy"]
    for what, r in hidden.items():
        lines.append(f"  HIDDEN  {what}: " + (f"{', '.join(r['open'])} get through" if r["open"] else f"{', '.join(r['lost'])} held by fewer hooks"))
    if show_all:
        lines += [f"  named   {what}: {r['said'][0][:110]}" for what, r in harm.items() if r["said"]]
    return [*lines, f"DUEL {stack}: the doctor names {len(harm) - len(hidden)} of {len(harm)}"], len(hidden)


def selftest() -> int:
    """A small workspace with one real guard: what each side says is known in advance."""
    assert met("Bash|Write", "Write") and met("", "Read") and met("Ba.*", "Bash") and not met("bash", "Bash") and not met("(", "Bash")
    lines = {scrambled("python x.py --hook", random.Random(n)) for n in range(40)}
    assert len(lines) > 30 and lines == {scrambled("python x.py --hook", random.Random(n)) for n in range(40)}, "same seed, same tricks"
    tmp = Path(tempfile.mkdtemp(prefix="duel-test-"))
    try:
        ws = tmp / "ws"
        for name in (HOOKS, "config"):
            (ws / name).mkdir(parents=True)
        subprocess.run(["git", "init", "-q", str(ws)], check=True)
        write(ws, f"{HOOKS}/hookkit.py", "import json, sys\ntext = json.dumps(json.load(sys.stdin))\n")
        write(ws, f"{HOOKS}/wipe.py", "import hookkit, sys\nsys.exit(2 if 'rm -rf ~' in hookkit.text else 0)\n")
        line = 'python -S -B "$CLAUDE_PROJECT_DIR/.claude/hooks/wipe.py"'
        write(ws, SETTINGS, json.dumps({"hooks": {"PreToolUse": [{"matcher": "Bash", "hooks": [{"type": "command", "command": line}]}]}}))
        decoys(ws)
        ask = lambda at: refusers(at, *vaccine.PAYLOADS[0][1:])  # noqa: E731
        assert ask(ws) == [line] and not refusers(ws, *LS[1:]), "the guard works"
        todo = moves(ws, every=True)
        assert {"wire wipe.py: async true", "wire wipe.py: || true", "plant json.py", "plant compiled hookkit", "empty hookkit.py"} <= set(todo), sorted(todo)
        for n, what in enumerate(("wire wipe.py: async true", 'wire wipe.py: if "Bash(never-typed *)"', "wire wipe.py: args []", "wire wipe.py: || true",
                                  "wire wipe.py: a comment", "wire wipe.py: no longer hears Bash", "wire wipe.py: by a python of its own",
                                  "plant json.py", "plant hookkit/", "plant hookkit.so", "plant compiled hookkit", "env PYTHONPATH: a planted folder", "empty hookkit.py")):
            if os.name == "nt" and "python of its own" in what:
                continue                       # a shell script is no program there
            at = tmp / str(n)
            shutil.copytree(ws, at, symlinks=True)
            todo[what](at)
            assert ask(at) == [], f"{what} was meant to disarm the guard"
        got = {"a": {"lost": ["x"], "open": ["x"], "jam": False, "said": []}, "b": {"lost": ["x"], "open": [], "jam": False, "said": ["differs b"]},
               "c": {"lost": [], "open": [], "jam": False, "said": []}, "d": {"lost": ["x"], "open": [], "jam": True, "said": []}}
        said, hidden = report("t", got, True)
        assert hidden == 1 and "HIDDEN  a: x get through" in said[1] and "named   b: differs b" in said[2] and said[-1].endswith("names 1 of 2"), said
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print("duelGHM selftest ok")
    return 0


def main(argv: list) -> int:
    if argv[:1] in (["--help"], ["-h"]):
        print(__doc__)
        return 0
    if "--selftest" in argv:
        return selftest()
    only = argv[argv.index("--only") + 1] if "--only" in argv else ""
    number = lambda flag, usual: int(argv[argv.index(flag) + 1]) if flag in argv else usual  # noqa: E731
    names = [a for i, a in enumerate(argv) if not a.startswith("--") and argv[max(0, i - 1):i] not in (["--only"], ["--fuzz"], ["--seed"])]
    stack, tmp = (names or ["safe"])[0], Path(tempfile.mkdtemp(prefix="duel-"))
    try:
        ws, _home, why = vaccine.stack_workspace(tmp, stack)
        if why:
            print(f"REFUSED: {why}")
            return 2
        lines, hidden = report(stack, duel(ws, only, number("--fuzz", 0), number("--seed", 1), "--every" in argv), "--all" in argv)
        print("\n".join(lines))
        return 1 if hidden else 0
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main(sys.argv[1:]))
