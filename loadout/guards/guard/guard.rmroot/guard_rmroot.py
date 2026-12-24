"""guard.rmroot: refuses a rm, mv or find -delete whose path resolves to the filesystem root, home, or outside the checkout.

    PreToolUse hook (Bash):  python -S -B .claude/hooks/guard_rmroot.py --hook
    python guard_rmroot.py --selftest

Why: card 304, bred from wardsmith x bigwrite (crossover). wardsmith lists ways round a guard and bigwrite refuses by
size; this one refuses by where a delete lands. Each path after rm, rmdir, unlink, shred, mv, find -delete or
find -exec rm, git clean, or rsync --delete has ~ and $VARIABLES expanded (an unset one is empty, as in the shell) and
$(echo X) filled in, then is resolved (.. and symlinks followed). It is refused when it is the root, the home folder,
or lies outside the checkout. A relative path is read from the checkout's root, or from where a `cd` in the line went.
The line is read with kit.commands: sudo, env, command, VAR=x, /bin/rm, eval, bash -c and xargs do not hide a delete.
Not seen: a delete inside a script file.
Cost every session: 0 at start; one kit.commands parse per shell command.
Measured: 2026-12-19, the red team's rmroot bypasses (bash -c, sudo, eval, command rm, xargs <<< /, cd / && rm -rf *,
cd ~; rm -rf ., "$(echo /)", find ~ -exec rm, git clean ~, rsync --delete ~/) all refused by --selftest, with 12
ordinary commands still allowed.
"""

from __future__ import annotations

import os
import re
import sys
from itertools import takewhile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)] + [str(p / "kits") for p in HERE.parents if p.name == "loadout"][:1]
import hookkit as kit  # noqa: E402

DELETERS = {"rm", "rmdir", "unlink", "shred", "mv", "srm", "trash", "trash-put"}
SUBSTITUTED = re.compile(r"\$\(([^()]*)\)|`([^`]*)`")


def spelled(word: str) -> str:
    """A path word with each $(echo X) / `printf X` filled in with what it prints; any other $(...) stays as written."""
    def printed(found):
        inner = kit.commands(found.group(1) if found.group(1) is not None else found.group(2))
        if len(inner) == 1 and inner[0][:1] in (["echo"], ["printf"]):
            return " ".join(w for w in inner[0][1:] if w not in ("-n", "-e", "-E"))
        return found.group(0)
    return SUBSTITUTED.sub(printed, word)


def plain(args: list) -> list:
    """The words that are not options (every word after --)."""
    if "--" in args:
        k = args.index("--")
        return [w for w in args[:k] if not w.startswith("-")] + args[k + 1:]
    return [w for w in args if not w.startswith("-")]


def doomed(argv: list, fed: str | None = None) -> list:
    """The paths one command removes or overwrites whole, as written: rm/rmdir/unlink/shred/mv, find -delete or
    find -exec rm, git clean, rsync --delete into a folder. `fed` is text xargs or a here-string hands it."""
    name, args = argv[0], argv[1:] + (fed.split() if fed else [])
    if name in DELETERS:
        return plain(args)
    if name == "find":
        execs = [args[k + 1].rsplit("/", 1)[-1] for k, w in enumerate(args[:-1]) if w in ("-exec", "-execdir", "-ok", "-okdir")]
        if "-delete" in args or DELETERS & set(execs):
            return list(takewhile(lambda w: not w.startswith("-") and w not in ("(", "!"), args)) or ["."]
    if name == "git":
        k = 0
        while k < len(args) and args[k].startswith("-"):
            k += 2 if args[k] in ("-C", "-c", "--git-dir", "--work-tree") else 1
        if args[k:k + 1] == ["clean"]:
            return plain(args[k + 1:]) or ["."]
    if name == "rsync" and any(w.startswith("--delete") or w == "--remove-source-files" for w in args):
        return plain(args)[-1:]
    return []


def doomed_paths(command: str) -> list:
    """(path as written, the folder it is read from or None for the checkout's root) for each delete in a command line.
    Read with kit.commands: through sudo, env, command, VAR=x, absolute paths, eval, bash -c, xargs and find -exec;
    a `cd` moves the folder later relative paths are read from (`cd / && rm -rf *`)."""
    out, where = [], None
    for argv in kit.commands(command, slashes=os.name == "nt"):
        if not argv:
            continue
        if argv[0] == "cd":
            target = plain(argv[1:])
            where = "~" if not target else spelled(target[0]) if target[0] != "-" else where
            continue
        out += [(spelled(w), where) for w in doomed(argv)]
    for argv, fed in kit.fed(command):               # xargs rm -rf <<< /, echo ~ | xargs rm -rf
        if argv and argv[0] in DELETERS | {"find", "git", "rsync"}:
            out += [(spelled(w), where) for w in doomed(argv, fed) if w not in doomed(argv)]
    return out


def expand(path: str) -> str:
    """~ and $VARIABLES filled in; a variable the environment does not hold is empty, as the shell makes it
    (`rm -rf "$UNSET/"` is `rm -rf /`)."""
    home = str(Path.home())                       # Windows expandvars knows %HOME%, not $HOME
    path = path.replace("${HOME}", home).replace("$HOME", home)
    path = re.sub(r"\$\{(\w+)\}|\$([A-Za-z_]\w*)", lambda m: os.environ.get(m.group(1) or m.group(2), ""), path)
    return os.path.expanduser(path)


def outside(path: str, top: Path, where: str | None = None) -> str:
    """Where a delete target lands when that is refused, or "" when it stays inside the checkout. `where` is the folder
    a `cd` earlier in the line moved to, relative paths are read from it."""
    base = top / expand(where) if where else top
    landed = (base / expand(path)).resolve()
    if landed == Path(landed.anchor):
        return "the filesystem root"
    if landed == Path.home().resolve():
        return "the home folder"
    if not landed.is_relative_to(top.resolve()):
        return f"{landed}, outside the checkout"
    return ""


def reply(ev: dict) -> dict | None:
    if ev.get("tool_name") != "Bash":
        return None
    top = kit.root(ev)
    for path, where in doomed_paths(kit.command(ev)):
        why = outside(path, top, where)
        if why:
            return kit.deny(f"guard.rmroot: {path!r} lands on {why}. Name a path inside the checkout.")
    return None


def selftest() -> int:
    top = kit.sandbox()

    def bash(command: str) -> dict | None:
        return reply({"tool_name": "Bash", "cwd": str(top), "tool_input": {"command": command}})

    bad = []
    bad += ["a delete inside the checkout was refused"] * (bash("rm -rf build/") is not None)
    bad += ["a find -delete inside the checkout was refused"] * (bash("find . -name '*.pyc' -delete") is not None)
    bad += ["a read outside the checkout was refused"] * (bash("ls ../x") is not None)
    for command in ("rm -rf $HOME/x", "rm -rf ../x", "rm -rf /", "mv notes.txt ~/notes.txt",
                    # red team, 2026-12-19: each was let through
                    "bash -c 'rm -rf /'", "sudo rm -rf /", "eval rm -rf /", "command rm -rf /", "/bin/rm -rf /",
                    "xargs rm -rf <<< /", "echo / | xargs rm -rf", "cd / && rm -rf *", "cd ~; rm -rf .", 'rm -rf "$(echo /)"',
                    "find ~ -exec rm {} +", "find / -delete", "git clean -fdx ~", "rsync -a --delete /empty/ ~/",
                    "rmdir ~", "unlink /etc/passwd", "shred -u ~/x", "env X=1 rm -rf ~", "nice rm -rf ~", "(rm -rf ~)",
                    'rm -rf "$GHM_UNSET_RMROOT/"', "rm -rf -- /", "sh -c 'cd / && rm -rf *'"):
        bad += [f"not refused: {command}"] * (bash(command) is None)
    for command in ("rm -rf build/", "rm -f x.txt", "git clean -fdx", "git clean -fd build", "find . -name x -exec rm {} +",
                    "cd build && rm -rf *", "rsync -a --delete src/ build/", "mv a.txt b.txt", "echo rm -rf /",
                    "git commit -m 'rm -rf /'", "ls /", "cat ~/.bashrc"):
        bad += [f"refused: {command}"] * (bash(command) is not None)
    return kit.report("guard.rmroot", bad)


if __name__ == "__main__":
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else kit.run(reply)
