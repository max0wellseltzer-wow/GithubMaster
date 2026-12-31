"""guard.forcepush: refuses a git push that rewrites or deletes remote history: a force, a +refspec, a delete, a mirror.

    PreToolUse hook (Bash, PowerShell, Monitor):  python -S -B .claude/hooks/guard_forcepush.py --hook
    python guard_forcepush.py --selftest

Why: card 306, bred from mainpush x wardsmith (heterosis). mainpush refuses one branch; this refuses the force on every
branch, and the +refspec and delete forms. Refused: git push (and git send-pack) with --force, -f inside a short flag
bundle, --delete, -d, --mirror, --prune (or an abbreviation git takes: --forc, --del), a refspec that starts with + or :.
--force-with-lease and --force-if-includes are allowed. A + inside a $(...) counts too (`$(echo +main)`), but for the
one that marks date's format: `git push origin feat-$(date +%s)` is no +refspec (it was refused until 2026-12-26). Not
so on a line that gives `date` a meaning of its own (`date() { echo +main; }`, `function date`, `alias date=`,
`hash -p x date`, `PATH=`): there every + counts. The line is read with kit.commands, so VAR=x, sudo, env,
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
MANY = 8        # branches one line may delete and still be judged harmless
GIT_TAKES = ("-C", "-c", "--git-dir", "--work-tree", "--namespace", "--exec-path")
# $(date +%s), $(date -u +"%Y%m%d-%H%M"): the + marks date's format. These fields print digits, - and : only (%z, %Z and
# %c can print a + of their own: +0100), and nothing else stands inside the $( ), so no +refspec can come out of it while
# `date` is the system's own (a line that makes its own gets no such allowance: OWN). The format starts with a field, a
# letter or a digit: `$(date +:main)` prints `:main` (a delete) and `$(date +--force)` a flag.
AWAY = re.compile(r"\bGIT_[A-Z_]+=|\s--chdir\b|\benv\s[^;&|\n]{0,80}?-C\b")     # GIT_DIR=x git push, env -C dir git push: the push runs somewhere else
STAMP = re.compile(r"""\$\(\s*date(?:\s+(?:-u|--utc))?\s+(['"]?)\+(['"]?)(?:%[YymdjHMSsNFT]|\w)(?:%[YymdjHMSsNFT]|[\w.:-])*\2\1\s*\)""")
OWN = re.compile(r"\bdate\s*\(\s*\)|\bfunction\s+date\b|\b(?:alias|hash)\s[^;&|\n]{0,80}?\bdate\b|\bPATH=")     # the line makes its own `date` (a function, an alias, hash -p, another PATH): what $(date +%s) prints there is not known


def refusal(args: list[str], stamps: bool = True) -> str:
    """The first push argument that rewrites or deletes remote history, or "" when none does. A long option may be
    abbreviated, as git allows (`--forc`, `--del`, `--mir`); --force-with-lease and --force-if-includes are not risky.
    stamps=False, for a line that makes its own `date`: the + of `$(date +%s)` counts like any other."""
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
        elif word.startswith(("+", ":")) or re.search(r"\s['\"]?\+|^\+", STAMP.sub("", word) if stamps else word):       # also behind a quote: $(date "+:main") prints :main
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
    stamps = not OWN.search(command)
    for argv in kit.commands(command, slashes=os.name == "nt"):
        args = push_args(argv)
        why = refusal(args, stamps) if args is not None else ""
        if why:
            return why
    for argv, feed in kit.fed(command):             # xargs git push <<< -f: what xargs is fed becomes arguments
        args = push_args(argv)
        why = refusal(args + feed.split(), stamps) if args is not None and feed else ""
        if why:
            return why
    return ""


def loses_nothing(command: str, ev: dict) -> bool:
    """True when every push in the line only deletes branches whose commits another ref also holds (a merged branch tidied up).
    A trunk is never one of them (main, master, the branch origin/HEAD names), and a push read any other way than plainly is
    not judged harmless: one fed its words (`xargs git push <<< -f`), one behind a `cd`, `pushd` or GIT_DIR=, which may run in
    another project than the one whose refs are asked here, two deleted branches on one commit, each the other's only holder,
    and more than MANY names (git is asked twice a name, and a hook that answers late is not heard). The refs are those of the
    last fetch: a commit pushed to the branch since then is not seen."""
    if AWAY.search(command) or any(push_args(argv) is not None and feed for argv, feed in kit.fed(command)):
        return False
    names, stamps = [], not OWN.search(command)
    for argv in kit.commands(command, slashes=os.name == "nt"):
        if argv[:1] in (["cd"], ["pushd"], ["popd"]):
            return False
        args = push_args(argv)
        if args is None:
            continue
        if argv[1:2] != ["push"] or any(w.startswith("-") and w not in ("-d", "--delete", "-q", "--quiet") for w in args):
            return False
        specs, dropped = [w for w in args if not w.startswith("-")][1:], {"-d", "--delete"} & set(args)
        if not specs or not dropped and any(refusal([s], stamps) and not s.startswith(":") for s in specs):
            return False
        names += [re.sub(r"^:?(refs/heads/)?", "", s) for s in specs if dropped or s.startswith(":")]
    top = kit.root(ev)
    refs = [x.split(" ") for x in kit.git(top, "for-each-ref", "--format=%(objectname) %(refname) %(symref)", "refs/remotes").splitlines()]
    trunks = {"main", "master"} | {r[2].split("/", 3)[-1] for r in refs if r[2:] and r[2]}
    tips = {(r[0], r[1].split("/", 3)[-1]) for r in refs if r[1:] and r[1].split("/", 3)[-1] in names}
    return 0 < len(names) <= MANY and not trunks & set(names) and len({sha for sha, _ in tips}) == len(tips) and all(kit.kept_elsewhere(top, n, remote=True) for n in names)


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
               "git.exe push -f", "timeout 9 git push -f",
               # 2026-12-26: a + inside $(...) that is not date's own format mark still counts
               "git push origin $(echo +main)", "git push origin feat-$(echo x +main)", 'git push origin "$(date +%s) +main"',
               "git push origin $(date ++)main", "git push origin feat-$(date +%s; echo +main)", "git push origin +feat-$(date +%s)",
               "git push origin $(date +:main)", "git push origin $(date +--force) main", "git push $(date -u +-f) origin main",
               # the same three with the format in quotes: each was let through, the quote hid the +
               'git push origin $(date "+:old-branch")', "git push origin $(date -u '+:main')", 'git push origin "$(date "+--force")" main',
               # the last reading: the line makes its own `date` (or takes one from another PATH), whose output is +main: each was let through
               "date() { echo +main; }; git push origin $(date +%s)", "function date { echo +main; }; git push origin feat-$(date +%s)",
               "eval 'date () { echo +main; }'; git push origin \"$(date +%s)\"", "shopt -s expand_aliases; alias date='echo +main #'\ngit push origin $(date +%s)",
               "hash -p /bin/echo date; git push origin $(date +main)", "PATH=..:$PATH; git push origin $(date +%s)"]
    allowed = ["git push origin feature", "git push -u origin feature", "git push origin branch",
               "git push --force-with-lease origin feature", "git push --force-if-includes origin x", "git status",
               "git commit -m 'git push -f is refused'", "echo git push -f", "git push -o ci.skip origin x",
               "git push origin HEAD:feature", "git fetch -f origin", "git pull --rebase",
               # 2026-12-26: each was refused as a history rewrite, for the + of date's format (but the '+%F' one: a near case)
               "git push origin feat-$(date +%s)", 'git push origin "feat-$(date +%Y)"', "git push -u origin backup-`date -u +%Y%m%d-%H%M%S`",
               "git push origin \"HEAD:refs/heads/snap-$(date '+%F')\"", 'git push origin feat-$(date +"%Y%m%d")',
               'git commit -m "update() of $(date)" && git push origin feat-$(date +%s)']       # no `date` of the line's own: the stamp still passes
    refused += kit.disguised("git push --force origin main")
    bad = [f"not refused: {line}" for line in refused if not rewrites(line)]
    bad += [f"refused: {line}" for line in allowed if rewrites(line)]
    bad += ["a force after the branch was not refused"] * (not rewrites("git push origin main --force"))
    bad += kit.refuses(reply, "git push -f origin main", "git push origin feature")
    bad += [f"another program's push was refused: {line}" for line in ("docker push -f image", "hg push --force") if rewrites(line)]
    bad += selftest_tidying()
    top = kit.sandbox()             # its own remote: merged and develop sit on the trunk's commit, twin-a and twin-b on one commit of their own
    for args in (("branch", "merged"), ("branch", "develop"), ("checkout", "-q", "-b", "twin-a"), ("commit", "-q", "--no-verify", "--allow-empty", "-m", "only on the twins"), ("branch", "twin-b"),
                 ("checkout", "-q", "-"), ("remote", "add", "origin", str(top)), ("fetch", "-q", "origin"), ("symbolic-ref", "refs/remotes/origin/HEAD", "refs/remotes/origin/develop")):
        kit.git(top, *args)
    told = lambda line: reply({"hook_event_name": "PreToolUse", "tool_name": "Bash", "tool_input": {"command": line}, "cwd": str(top)}) is not None  # noqa: E731
    bad += [f"refused, though another branch holds its commits: {line}" for line in ("git push origin --delete merged", "git push origin :merged", "git push -q origin --delete twin-a", "git push origin :merged :twin-a",
                                                                                     "export PATH=$PATH:/x; git push origin :merged") if told(line)]      # a line's own `date` or PATH takes the stamp's allowance, no more
    bad += [f"a delete judged harmless: {line}" for line in ("git push origin --delete twin-a twin-b", "git push origin :twin-a; git push origin :twin-b", "git push origin --delete develop",
                                                           "git push origin :merged; xargs git push origin main <<< -f", "cd ../other && git push origin :merged", "pushd ../other; git push origin --delete merged",
                                                           "GIT_DIR=../other/.git git push origin :merged", "env -C ../other git push origin :merged",
                                                           "date() { echo +main; }; git push origin :merged $(date +%s)") if not told(line)]
    globals()["MANY"] = 1           # past MANY names git is not asked: 100 names took the hook 15 s, and one that answers after ten is not heard
    bad += ["more names in one push than MANY, and git was asked about each"] * (not told("git push origin :merged :twin-a"))
    globals()["MANY"] = 8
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
