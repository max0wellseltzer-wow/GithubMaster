"""guard.forcepush: refuses a git push that rewrites or deletes remote history: a force, a +refspec, a delete, a mirror.

    PreToolUse hook (Bash, PowerShell, Monitor):  python -S -B .claude/hooks/guard_forcepush.py --hook
    python guard_forcepush.py --selftest

Why: card 306, bred from mainpush x wardsmith (heterosis). mainpush refuses one branch; this refuses the force on every
branch, and the +refspec and delete forms. Refused: git push (and git send-pack) with --force, -f inside a short flag
bundle, --delete, -d, --mirror, --prune (or an abbreviation git takes: --forc, --del), a refspec that starts with + or :.
--force-with-lease and --force-if-includes are allowed. The line is read with kit.commands, so VAR=x, sudo, env,
command, absolute paths, rtk, eval, bash -c and xargs do not hide a push. Not seen: a push inside a script file.
Cost every session: 0 at start; one kit.commands parse per shell command.
Measured: 2026-12-19, the red team's 13 forcepush bypasses (env prefix, bash -c, eval, command, /usr/bin/git, sudo,
rtk, send-pack, $x, xargs, --forc) all refused by --selftest, with 12 ordinary git commands still allowed.
"""

from __future__ import annotations

import os
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)] + [str(p / "kits") for p in HERE.parents if p.name == "loadout"][:1]
import hookkit as kit  # noqa: E402

SAFE = ("--force-with-lease", "--force-if-includes")
RISKY = ("force", "delete", "mirror", "prune")
GIT_TAKES = ("-C", "-c", "--git-dir", "--work-tree", "--namespace", "--exec-path")


def refusal(args: list[str]) -> str:
    """The first push argument that rewrites or deletes remote history, or "" when none does. A long option may be
    abbreviated, as git allows (`--forc`, `--del`, `--mir`); --force-with-lease and --force-if-includes are not risky."""
    skip = False
    for word in args:
        if skip:
            skip = False
            continue
        if word in ("-o", "--push-option", "--repo", "--receive-pack", "--exec"):
            skip = True
        elif word.startswith("--"):
            name = word[2:].split("=")[0]
            if word.split("=")[0] not in SAFE and len(name) >= 3 and any(r.startswith(name) for r in RISKY):
                return word
        elif word.startswith("-") and len(word) > 1 and set("fd") & set(word[1:]):
            return word
        elif word.startswith(("+", ":")) or re.search(r"\s\+|^\+", word):
            return word
    return ""


def push_args(argv: list) -> list | None:
    """The arguments of a git push or git send-pack, or None when argv is neither. `rtk git`, `git.exe`, `/usr/bin/git`
    and git's own options before the verb (`git -C d -c k=v push`) are read through."""
    while argv[:1] == ["rtk"]:
        argv = argv[2:] if argv[1:2] == ["proxy"] else argv[1:]
    if not argv or re.sub(r"\.exe$", "", argv[0].replace("\\", "/").rsplit("/", 1)[-1], flags=re.I).lower() != "git":
        return None
    i = 1
    while i < len(argv) and argv[i].startswith("-"):
        i += 2 if argv[i] in GIT_TAKES else 1
    return argv[i + 1:] if argv[i:i + 1] in (["push"], ["send-pack"]) else None


def rewrites(command: str) -> str:
    """The refused argument of a git push in the command line, or "" when no push there rewrites history. The line is
    read with kit.commands, as mainpush reads it: through VAR=x, sudo, env, command, nice, xargs, absolute paths, ( ),
    eval, bash -c / sh -c, `echo ... | sh`, git aliases, and a variable the line sets (`x=--force; git push $x`)."""
    for argv in kit.commands(command, slashes=os.name == "nt"):
        args = push_args(argv)
        why = refusal(args) if args is not None else ""
        if why:
            return why
    for argv, feed in kit.fed(command):             # xargs git push <<< -f: what xargs is fed becomes arguments
        args = push_args(argv)
        why = refusal(args + feed.split()) if args is not None and feed else ""
        if why:
            return why
    return ""


def loses_nothing(command: str, ev: dict) -> bool:
    """True when every push in the line only deletes branches whose commits another ref also holds (a merged branch tidied up).
    A trunk is never one of them, and a push read any other way than plainly is not judged harmless."""
    names = []
    for argv in kit.commands(command, slashes=os.name == "nt"):
        args = push_args(argv)
        if args is None:
            continue
        if argv[1:2] != ["push"] or any(w.startswith("-") and w not in ("-d", "--delete", "-q", "--quiet") for w in args):
            return False
        specs, dropped = [w for w in args if not w.startswith("-")][1:], {"-d", "--delete"} & set(args)
        if not specs or not dropped and any(refusal([s]) and not s.startswith(":") for s in specs):
            return False
        names += [re.sub(r"^:?(refs/heads/)?", "", s) for s in specs if dropped or s.startswith(":")]
    top = kit.root(ev)
    return bool(names) and not {"main", "master"} & set(names) and all(kit.kept_elsewhere(top, n, remote=True) for n in names)


def reply(ev: dict) -> dict | None:
    ev = kit.as_bash(ev)
    if ev.get("tool_name") != "Bash":
        return None
    line = kit.command(ev)
    why = rewrites(line)
    if not why or loses_nothing(line, ev):
        return None
    return kit.deny(f"guard.forcepush: {why} would rewrite or delete remote history. Push a new commit instead, "
                    "or use --force-with-lease once Max says yes.")


def selftest() -> int:
    refused = ["git push -f origin main", "git push origin +main", "git push origin :old-branch",
               "git push --delete origin old", "git push --mirror origin", "git push -fu origin topic",
               # red team, 2026-12-19: each was let through
               "GIT_X=1 git push -f origin x", "bash -c 'git push --force origin x'", 'sh -c "git push -f"',
               "eval git push --force", "command git push --force", "/usr/bin/git push --force", "sudo git push -f",
               "rtk git push -f", "git send-pack --force origin x", "x=--force; git push $x", "xargs git push -f <<< x",
               "git push --forc origin x", "git push origin +HEAD", "git push origin '+refs/heads/x:refs/heads/x'",
               "env git push -f", "nice -n 5 git push -f", "git -C /tmp push -f", "git -c a=b push --force origin x",
               "echo 'git push -f' | sh", "busybox sh -c 'git push -f'", "git push --prune origin", "(git push -f)",
               "git.exe push -f", "timeout 9 git push -f"]
    allowed = ["git push origin feature", "git push -u origin feature", "git push origin branch",
               "git push --force-with-lease origin feature", "git push --force-if-includes origin x", "git status",
               "git commit -m 'git push -f is refused'", "echo git push -f", "git push -o ci.skip origin x",
               "git push origin HEAD:feature", "git fetch -f origin", "git pull --rebase"]
    refused += kit.disguised("git push --force origin main")
    bad = [f"not refused: {line}" for line in refused if not rewrites(line)]
    bad += [f"refused: {line}" for line in allowed if rewrites(line)]
    bad += ["a force after the branch was not refused"] * (not rewrites("git push origin main --force"))
    bad += kit.refuses(reply, "git push -f origin main", "git push origin feature")
    bad += [f"another program's push was refused: {line}" for line in ("docker push -f image", "hg push --force") if rewrites(line)]
    bad += selftest_tidying()
    return kit.report("guard.forcepush", bad)


def selftest_tidying() -> list:
    """A branch whose commits another remote branch holds may be deleted; anything that would lose a commit may not."""
    top = kit.sandbox()
    far = top.parent / (top.name + "-far.git")
    kit.git(top, "init", "-q", "--bare", str(far))
    kit.git(top, "remote", "add", "origin", str(far))
    kit.git(top, "branch", "-M", "main")
    kit.git(top, "branch", "merged")
    kit.git(top, "checkout", "-q", "-b", "unmerged")
    kit.git(top, "commit", "-q", "--allow-empty", "--no-verify", "-m", "only here")
    kit.git(top, "push", "-q", "origin", "main", "merged", "unmerged")
    ask = lambda line: reply({"hook_event_name": "PreToolUse", "tool_name": "Bash", "cwd": str(top), "tool_input": {"command": line}})  # noqa: E731
    fine = ("git push origin --delete merged", "git push -d origin merged", "git push origin :merged",
            "git push -q origin :refs/heads/merged")
    lost = ("git push origin --delete unmerged", "git push origin :unmerged", "git push origin --delete main",
            "git push origin :merged +other", "git push origin +merged", "git push -f origin :merged", "git push --delete origin",
            "git send-pack origin :merged", "git push origin --delete merged && git push -f origin x")
    return ([f"tidying a merged branch was refused: {line}" for line in fine if ask(line) is not None]
            + [f"let through, though it can lose work: {line}" for line in lost if ask(line) is None])


if __name__ == "__main__":
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else kit.run(reply)
