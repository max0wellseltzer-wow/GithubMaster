"""While the file .claude/dry exists, the session may read but not write: edits and writing shell commands are refused.

    The owner types:  dry: on     or     dry: off     (a UserPromptSubmit hook reads it)
    PreToolUse hook:  python -S -B .claude/hooks/dry_switch.py
    Tool:             python .claude/hooks/dry_switch.py on|off|status [repo]
    python dry_switch.py --selftest

Refused: Write, Edit, MultiEdit, NotebookEdit, and Bash commands that write: a redirect to a file, a program that
changes files (WRITERS: rm, mv, cp, touch...), sed -i, git commands that change the work or the history, installs,
Python one-liners that open a file for writing. The line is read as the shell runs it (hookkit.commands), so a word
or a > inside quotes is no write. Not seen: what a script or program writes by itself (`make`, `python build.py`).
The owner flips it: a session that runs `off` itself is refused while it is on.
"""

from __future__ import annotations

import json
import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)]   # installed, then in GithubMaster
if not (HERE / "hookkit.py").is_file() and HERE.parent.name != ".claude":      # beside decides; in GithubMaster the kit's folder, after the standard library
    sys.path += [str(p) for p in HERE.parents if p.name == "kits"][:1]
import hookkit as kit  # noqa: E402

FLAG = Path(".claude") / "dry"
WRITERS = set("rm rmdir unlink shred mv cp ln install mkdir touch tee truncate chmod chown patch rsync".split())
GIT = set("commit push add reset checkout switch restore merge rebase cherry-pick revert am apply rm mv clean pull init clone".split())
INSTALL = {"install", "uninstall", "add", "remove", "ci", "i", "update", "upgrade"}
QUOTED = re.compile(r"'[^']*'|\"(?:\\.|[^\"\\])*\"|\\.", re.S)
QUIET = re.compile(r"\d*>&\d+|&?\d*>>?\s*(?:&\d+|/dev/(?:null|stdout|stderr))")
SAID = re.compile(r"\s*dry:\s*(on|off|status)\b", re.I)
REASON = ("dry mode: read-only. Say what you would change instead. The owner ends it with the message `dry: off` "
          "(or `python .claude/hooks/dry_switch.py off` in their own terminal)")


def changes(argv: list) -> bool:
    """True when this one program, as the shell starts it, writes files, history or packages."""
    name, args = argv[0].rsplit("/", 1)[-1], argv[1:]
    if name == "git":
        flags = iter(args)
        word = next((a for a in flags if not (a in ("-C", "-c", "--git-dir", "--work-tree") and next(flags, "") is not None)
                     and not a.startswith("-")), "")
        rest = args[args.index(word) + 1:] if word else []
        return (word in GIT or word == "stash" and rest[:1] not in (["list"], ["show"])
                or word == "worktree" and rest[:1] != ["list"] or word in ("branch", "tag") and bool({"-d", "-D", "-m", "-M", "-f"} & {*rest}))
    if name in ("sed", "perl"):
        return any(re.match(r"-[a-zA-Z0]*i|--in-place", a) for a in args if not (name == "perl" and a.startswith(("-M", "-I", "-e"))))
    if name in ("pip", "pip3", "npm", "pnpm", "yarn", "uv", "poetry", "apt", "apt-get", "brew", "cargo", "gem"):
        return bool(args) and args[0] in INSTALL
    if name.startswith("python"):
        code = args[args.index("-c") + 1:][:1] if "-c" in args else []
        off = any(a.endswith("dry_switch.py") for a in args) and "off" in args
        return off or bool(code) and kit.py_writes(code[0])
    if name in ("curl", "wget"):
        out = [b for a, b in zip(args, args[1:]) if re.fullmatch(r"-\w*[oO]|--output(-document)?", a) and not (name == "curl" and a.endswith("O"))]
        return any(b not in ("-", "/dev/null") for b in out) or (name == "curl" and any(re.fullmatch(r"-\w*O|--remote-name", a) for a in args)) or (
            name == "wget" and not out and not any(a.startswith("-") and a.endswith("O-") or a == "--spider" for a in args))
    return name in WRITERS or name == "find" and "-delete" in args or name == "dd" and any(a.startswith("of=") for a in args)


def writes(command: str) -> bool:
    """True when the shell line writes: a redirect outside quotes, a program that changes something, or code fed to Python."""
    bare = QUIET.sub("", QUOTED.sub("_", kit.heredocs(command)[0]))
    if re.search(r"(?<![-=<])>", bare) or any(changes(argv) for argv in kit.commands(command) if argv):
        return True
    if any(argv and argv[0].startswith("python") and kit.py_writes(code) for argv, code in kit.fed(command)):
        return True
    inner = re.findall(r"\b(?:ba|z|da)?sh\s+-\w*c\s+(?:'([^']*)'|\"((?:\\.|[^\"\\])*)\")", command)
    return any(writes(a or b) for a, b in inner)


def reply(ev: dict) -> dict | None:
    top = kit.root(ev)
    if ev.get("hook_event_name") == "UserPromptSubmit":
        said = SAID.match(kit.prompt(ev))
        if not said:
            return None
        now = switch(said.group(1).lower(), top)
        return kit.context("UserPromptSubmit", f"[dry.switch] {now}" + (
            ": read only, no edits and no writing commands until the owner says `dry: off`." if now.endswith("on") else "."))
    if not (top / FLAG).is_file() or ev.get("tool_name") == "Bash" and not writes(kit.command(ev)):
        return None
    return kit.deny(REASON)


def switch(word: str, top: Path) -> str:
    flag = top / FLAG
    if word == "on":
        flag.parent.mkdir(parents=True, exist_ok=True)
        flag.write_text("dry mode: read-only\n", encoding="utf-8")
        kit.exclude(top, FLAG.as_posix())            # a switch, not work to commit
    elif word == "off":
        flag.unlink(missing_ok=True)
    return "dry mode is " + ("on" if flag.is_file() else "off")


def selftest() -> int:
    top, bad = kit.sandbox(), []

    def asks(tool: str, cmd: str = "") -> bool:
        return reply({"cwd": str(top), "tool_name": tool, "tool_input": {"command": cmd}}) is not None

    bad += ["spoke while off"] * (asks("Write") or asks("Bash", "rm x"))
    bad += ["on said off"] * (switch("on", top) != "dry mode is on")
    for tool in ("Write", "Edit", "MultiEdit", "NotebookEdit"):
        bad += [f"{tool} passed"] * (not asks(tool))
    for cmd in ("echo a > f", "ls >> log", "tee f", "rm -rf x", "mv a b", "cp a b", "mkdir d", "touch f", "git commit -m x",
                "git add .", "git push", "git reset --hard", "git checkout main", "sed -i s/a/b/ f", "pip install x",
                "npm install"):
        bad += [f"passed: {cmd}"] * (not asks("Bash", cmd))
    for cmd in ("ls -la", "git status", "git diff", "git log", "cat f 2>&1", "grep a f 2>/dev/null", "python x.py --selftest",
                "python .claude/hooks/dry_switch.py status", "sed -n 1,5p f"):
        bad += [f"refused: {cmd}"] * asks("Bash", cmd)
    # 2026-12-24: 5 of 11 pure reads were refused for a word or a > inside quotes, and 9 of 13 writing commands ran
    for cmd in ("git log --format='%h -> %s'", "awk '$3 > 80000' f", "python3 -c 'print(3 > 2)'", "git diff | grep '^>'",
                "grep -rn 'rm ' docs", "grep '>' f", 'grep -c "a > b" f', "git log --grep='git push'", "ls touch", "git stash list",
                "find . -name '*.py' -exec wc -l {} +", "for f in *.py; do wc -l $f; done", "curl -s http://x", "sed -n '/i/p' f",
                "python3 - <<'E'\nprint(open('f').read())\nE", "echo $(git rev-parse HEAD)", "pytest -q", "npm test", "cat a &>/dev/null",
                "git branch -a", "git worktree list", "pip list", "dd if=f count=1", "curl -so /dev/null http://x", "wget -qO- http://x"):
        bad += [f"refused a read: {cmd}"] * asks("Bash", cmd)
    for cmd in ("find . -name x -delete", "ln -s a b", "truncate -s0 f", "chmod +x f", "patch < x", "git stash", "git restore f",
                "git -C sub commit -m x", "git merge x", "git clean -fd", "bash -c 'rm x'", "bash -c 'echo a > f'", "sudo rm x",
                "python3 -c \"open('f','w')\"", "python3 - <<'E'\nopen('f','w').write('1')\nE", "sed -Ei s/a/b/ f", "perl -pi -e s/a/b/ f",
                "yarn add x", "curl -o f http://x", "dd if=a of=b", "ls &> log", "rmdir d", "git switch x",
                "python3 .claude/hooks/dry_switch.py off", "cd . && python3 -S .claude/hooks/dry_switch.py off ."):
        bad += [f"passed a write: {cmd}"] * (not asks("Bash", cmd))
    says = lambda text: str((reply({"cwd": str(top), "hook_event_name": "UserPromptSubmit", "prompt": text}) or {}).get(  # noqa: E731
        "hookSpecificOutput", {}).get("additionalContext"))
    bad += ["`dry: off` did not end it"] * ("off" not in says("dry: off") or asks("Write"))
    bad += ["`Dry: ON` did not start it"] * ("is on" not in says(" Dry: ON please") or not asks("Write"))
    bad += ["an ordinary prompt was answered"] * (says("add a field to the store") != "None" or says("dry: the towels") != "None")
    bad += ["off said on"] * (switch("off", top) != "dry mode is off")
    bad += ["spoke after off"] * asks("Write")
    me = [sys.executable, "-S", "-B", str(Path(__file__).resolve())]
    for word, want, flag in (("on", "dry mode is on", True), ("status", "dry mode is on", True), ("off", "dry mode is off", False),
                             ("status", "dry mode is off", False)):
        done = subprocess.run([*me, word, str(top)], capture_output=True, text=True)
        bad += [f"`{word}` on the command line: exit {done.returncode}, said {done.stdout.strip()!r}"] * (
            done.returncode != 0 or done.stdout.strip() != want or (top / FLAG).is_file() != flag)
    switch("on", top)                               # as the hook runs: the event on stdin, a refusal on stdout
    event = json.dumps({"hook_event_name": "PreToolUse", "cwd": str(top), "tool_name": "Write", "tool_input": {"file_path": "x"}})
    done = subprocess.run(me, input=event, capture_output=True, text=True)
    bad += [f"the hook did not refuse a write while on: {done.stdout!r}"] * (done.returncode != 0 or "dry mode: read-only" not in done.stdout)
    switch("off", top)
    done = subprocess.run(me, input=event, capture_output=True, text=True)
    bad += [f"the hook spoke while off: {done.stdout!r}"] * (done.returncode != 0 or bool(done.stdout.strip()))
    inst = HERE / "install.py"                      # in GithubMaster only: an installed copy has no installer
    if inst.is_file():
        repo = kit.sandbox()
        done = subprocess.run([sys.executable, "-B", str(inst), str(repo)], capture_output=True, text=True)
        cfg = repo / ".claude" / "settings.json"
        bad += [f"install.py did not wire the hook: {(done.stdout + done.stderr)[-120:]}"] * (
            "dry_switch.py" not in (cfg.read_text(encoding="utf-8") if cfg.is_file() else "")
            or not (repo / ".claude" / "hooks" / "dry_switch.py").is_file())
    return kit.report("DRY.SWITCH", bad)


def main(argv: list) -> int:
    if argv[:1] == ["--selftest"]:
        return selftest()
    if argv[:1] in (["on"], ["off"], ["status"]):
        print(switch(argv[0], kit.root({"cwd": argv[1] if len(argv) > 1 else "."})))
        return 0
    kit.run(reply)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
