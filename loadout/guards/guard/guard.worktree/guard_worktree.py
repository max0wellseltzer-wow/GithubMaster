"""guard.worktree: refuses removing a git worktree that still holds work nobody has kept.

    PreToolUse hook (Bash, PowerShell, Monitor):  python -S -B .claude/hooks/guard_worktree.py --hook
    python guard_worktree.py --selftest

Why: 2026-12-18, a session ran `git worktree remove --force` on its own worktree and lost a changed file Max had not
seen. Refused: `git worktree remove` with --force or -f (any count), and a plain `git worktree remove` or `rm -r` of a
worktree that has a changed or new file, or a commit on no remote branch. Also work that plain `git status` does not
show (2027-01-01, read out of two worktree managers): new files hidden by status.showUntrackedFiles=no, edits behind
assume-unchanged or skip-worktree, and an ignored .env, key or database that the main checkout does not hold. Also
`orca worktree rm|remove|delete` with --force, or without it for a worktree that holds such work. A clean worktree whose commits are pushed is let through; `git worktree prune` is let
through. `rm -r` of a folder above worktrees (`.claude/worktrees`), or of a
pattern (`.claude/worktrees/*`), is refused when one in it holds such work.
The line is read with kit.commands, as guard.forcepush reads it.
Cost every session: 0 at start; one parse per shell command, and git status only when a worktree is being removed.
Measured: not measured.
"""

from __future__ import annotations

import filecmp
import glob
import os
import re
import shlex
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)] + [str(p / "kits") for p in HERE.parents if p.name == "loadout"][:1]
import hookkit as kit  # noqa: E402

GIT_TAKES = ("-c", "--git-dir", "--work-tree", "--namespace", "--exec-path")
LOOK = 2000          # folders looked through for worktrees below one that rm -r names
PRECIOUS = (".env", ".env.*", "*.pem", "*.key", "*.p12", "*.pfx", "*.jks", "*.keystore", "*.db", "*.sqlite", "*.sqlite3")
SPECS = [f":(glob)**/{name}" for name in PRECIOUS] + [f":(exclude,glob)**/{name}" for name in
         ("node_modules/**", ".venv/**", "venv/**", "*.example", "*.sample", "*.template")]


def worktree_risk(folder: Path) -> str:
    """Why removing this worktree would lose work, or "" when everything in it is committed and on a remote."""
    if not (folder / ".git").exists():
        return ""
    changed = kit.git(folder, "status", "--porcelain", "--untracked-files=normal").splitlines()   # whatever the config says
    if changed:
        return f"{len(changed)} changed or new file(s), e.g. {changed[0].strip()}"
    hidden = hidden_edits(folder) or ignored_only_here(folder)
    if hidden:
        return f"{len(hidden)} file(s) git status does not show, e.g. {hidden[0]}"
    unpushed = kit.git(folder, "rev-list", "HEAD", "--not", "--remotes").split()
    if unpushed:
        return f"{len(unpushed)} commit(s) on no remote branch"
    return ""


def hidden_edits(folder: Path) -> list[str]:
    """Files edited behind `update-index --assume-unchanged` (a lower-case tag) or `--skip-worktree` (S)."""
    found = []
    for row in kit.git(folder, "ls-files", "-v", "-s", "-z").split("\0"):
        meta, _, name = row.partition("\t")
        parts = meta.split()
        if name and (parts[0].islower() or parts[0] == "S") and parts[1].startswith("100") and (folder / name).is_file():
            if kit.git(folder, "hash-object", "--", name).strip() != parts[2]:
                found.append(name)
    return found


def ignored_only_here(folder: Path) -> list[str]:
    """Ignored keys, .env files and databases, which nothing rebuilds. One the main checkout holds byte for byte at
    the same place (copied in when the worktree was made) is not lost."""
    names = [n for n in kit.git(folder, "ls-files", "-z", "--others", "--ignored", "--exclude-standard", "--", *SPECS).split("\0") if n]
    if not names:
        return []
    main = Path(kit.git(folder, "worktree", "list", "--porcelain").partition("\n")[0].removeprefix("worktree "))

    def kept(name: str) -> bool:
        try:
            return filecmp.cmp(folder / name, main / name, shallow=False)
        except OSError:
            return False
    return [n for n in names if not kept(n)]


def worktrees_below(folder: Path) -> list[Path]:
    """The linked worktrees inside a folder, three levels down (.claude/worktrees/NAME seen from the repo), after LOOK folders
    at most: `rm -rf node_modules` must not wait for this."""
    found, todo, looked = [], [(folder, 0)], 0
    while todo and looked < LOOK:
        at, deep = todo.pop(0)
        looked += 1
        try:
            if deep and (at / ".git").is_file():
                if "/worktrees/" in (at / ".git").read_text(encoding="utf-8", errors="replace").replace("\\", "/"):   # not a submodule
                    found.append(at)
            elif deep < 3:
                todo += [(Path(e.path), deep + 1) for e in os.scandir(at) if e.name not in (".git", "node_modules") and e.is_dir(follow_symlinks=False)]
        except OSError:
            continue
    return found


def orca_folder(words: list[str], cwd: Path) -> Path | None:
    """The folder `--worktree path:P`, `id:REPO::P` or `branch:B` names; None for a selector only Orca can resolve."""
    text = " ".join(words)
    named = re.search(r"--worktree[= ](path:|id:[^ ]*?::|branch:(?:refs/heads/)?)(.+?)(?= --|$)", text)
    if not named:
        return None
    if not named[1].startswith("branch:"):
        return (cwd / named[2]).resolve()
    for block in kit.git(cwd, "worktree", "list", "--porcelain").split("\n\n"):
        if f"\nbranch refs/heads/{named[2]}\n" in f"{block}\n":
            return Path(block.partition("\n")[0].removeprefix("worktree "))
    return None


def removals(command: str, cwd: Path) -> list[tuple[str, Path | None]]:
    """(the forced flag or "", the folder) for each worktree the command removes. Follows `cd` and `git -C`."""
    found = []
    for words in kit.commands(command, slashes=os.name == "nt"):
        while words[:1] == ["rtk"]:
            words = words[2:] if words[1:2] == ["proxy"] else words[1:]
        if words[:1] == ["cd"] and len(words) > 1:
            cwd = (cwd / os.path.expanduser(words[1])).resolve()
            continue
        if words[:2] == ["orca", "worktree"] and words[2:3] in (["rm"], ["remove"], ["delete"]):   # Orca's own removal
            if "--force" in words:
                found.append(("--force", None))
            else:                   # unforced, it still destroys ignored files
                found.append(("", orca_folder(words, cwd)))
        elif words and words[0].lower() in ("git", "git.exe"):
            at, rest = cwd, words[1:]
            while rest[:1] and rest[0].startswith("-"):
                if rest[0] == "-C" and len(rest) > 1:
                    at = (at / rest[1]).resolve()
                rest = rest[2 if rest[0] in ("-C", *GIT_TAKES) else 1:]
            if rest[:2] != ["worktree", "remove"]:
                continue
            args = rest[2:]
            forced = next((a for a in args if (len(a) > 2 and "--force".startswith(a)) or re.fullmatch(r"-[a-z]*f[a-z]*", a)), "")
            paths = [a for a in args if not a.startswith("-")]
            found.append((forced, (at / paths[0]).resolve() if paths else None))
        elif words[:1] == ["rm"] and any(re.fullmatch(r"-[a-zA-Z]*[rR][a-zA-Z]*|--recursive", a) for a in words[1:]):
            for a in (a for a in words[1:] if not a.startswith("-")):
                try:
                    named = [Path(p) for p in glob.glob(str(cwd / os.path.expanduser(a)))] or [cwd / a]
                except (OSError, ValueError):
                    named = [cwd / a]
                for folder in named:
                    if (folder / ".git").is_file():
                        found.append(("rm -r", folder.resolve()))
                    elif folder.is_dir() and not folder.is_symlink():
                        found += [("below", tree.resolve()) for tree in worktrees_below(folder)]
    return found


def verdict(command: str, cwd: Path) -> str:
    for forced, folder in removals(command, cwd):
        if forced and forced not in ("rm -r", "below"):
            return f"{forced} throws away uncommitted files. Commit and push first, then `git worktree remove` without it."
        if folder is None:
            continue
        why = worktree_risk(folder)
        if why:
            keep = "Copy the ones you need out of it" if "does not show" in why else "Commit and push them"
            return f"{folder.name} still has {why}. {keep} (or ask Max), then remove it."
        if forced == "rm -r":
            return f"{folder.name} is a git worktree. Use `git worktree remove {folder}` so git can check it first."
    return ""


def reply(ev: dict) -> dict | None:
    ev = kit.as_bash(ev)
    if ev.get("tool_name") != "Bash":
        return None
    why = verdict(kit.command(ev), Path(ev.get("cwd") or os.getcwd()))
    return kit.deny(f"guard.worktree: {why}") if why else None


def selftest() -> int:
    import subprocess
    import tempfile
    bad = []
    with tempfile.TemporaryDirectory() as tmp:
        top, far = Path(tmp) / "repo", Path(tmp) / "far.git"
        run = lambda *a, at=top: subprocess.run(["git", *a], cwd=at, capture_output=True, env={  # noqa: E731
            **{k: v for k, v in os.environ.items() if not k.startswith("GIT_")}, "GIT_AUTHOR_NAME": "t",
            "GIT_AUTHOR_EMAIL": "t@t", "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@t"})
        top.mkdir()
        run("init", "-q", "-b", "main")
        (top / "a.txt").write_text("a")
        run("add", ".")
        run("commit", "-qm", "a")
        run("init", "-q", "--bare", str(far), at=tmp)
        run("remote", "add", "origin", str(far))
        run("push", "-q", "origin", "main")
        run("worktree", "add", "-q", "wt", "-b", "w")
        wt = top / "wt"
        for line in ("git worktree remove --force wt", "git worktree remove -f wt", "git worktree remove -ff wt",
                     "cd wt && cd .. && git worktree remove wt --force", *kit.disguised("git worktree remove --force wt")):
            bad += [f"not refused: {line}"] * (not verdict(line, top))
        bad += kit.refuses(reply, "git worktree remove --force wt", "git worktree remove wt", str(top))
        bad += ["a clean pushed worktree was refused"] * bool(verdict("git worktree remove wt", top))
        bad += ["git worktree prune was refused"] * bool(verdict("git worktree prune", top))
        (wt / "new.txt").write_text("x")
        for line in ("git worktree remove wt", f"git -C {shlex.quote(str(top))} worktree remove wt", "rm -rf wt", "rm -r -f wt",
                     "git -c a=b worktree remove wt", "rtk git worktree remove wt", "rtk proxy git worktree remove wt",
                     *kit.disguised("git worktree remove wt"), *kit.disguised("rm -rf wt")):
            bad += [f"a new file was not protected: {line}"] * (not verdict(line, top))
        bad += ["git -C from another folder was not followed to its repository"] * (
            not verdict(f"git -C {shlex.quote(str(top))} worktree remove wt", Path(tmp)))
        ev = {"hook_event_name": "PreToolUse", "tool_name": "Bash", "cwd": str(top), "tool_input": {"command": "git worktree remove wt"}}
        bad += ["the hook read the command from a folder other than the event's"] * (reply(ev) is None)
        run("worktree", "add", "-q", ".trees/in/wt2", "-b", "w2")
        far_down = top / ".trees" / "in" / "wt2"
        bad += ["a folder whose worktrees hold nothing new was refused"] * bool(verdict("rm -rf .trees", top))
        (far_down / "new.txt").write_text("x")
        for line in ("rm -rf .trees", "rm -rf .trees/*", "rm -rf .trees/in/*", "cd .trees && rm -rf in"):
            bad += [f"a worktree inside the folder was not protected: {line}"] * (not verdict(line, top))
        (top / "other" / "sub").mkdir(parents=True)
        bad += ["a folder without worktrees was refused"] * bool(verdict("rm -rf other/*", top))
        run("add", ".", at=wt)
        run("commit", "-qm", "x", at=wt)
        bad += ["an unpushed commit was not protected"] * (not verdict("git worktree remove wt", top))
        run("push", "-q", "origin", "w", at=wt)
        bad += ["a pushed worktree was refused"] * bool(verdict("git worktree remove wt", top))
        bad += ["rm -r of a clean worktree was not sent to git worktree remove"] * (not verdict("rm -rf wt", top))
        gone = "git worktree remove wt"
        run("config", "status.showUntrackedFiles", "no")
        (wt / "hidden.txt").write_text("x")
        bad += ["a new file that the git config hides was not protected"] * (not verdict(gone, top))
        (wt / "hidden.txt").unlink()
        run("config", "--unset", "status.showUntrackedFiles")
        (top / ".git" / "info" / "exclude").write_text(".env*\nkeys/\nnode_modules/\n*.log\n*.sqlite3\n", encoding="utf-8")
        for name in (".env", ".env.local", "keys/deploy.pem", "data.sqlite3"):
            (wt / name).parent.mkdir(exist_ok=True)
            (wt / name).write_text("made here")
            bad += [f"an ignored {name} was not protected"] * (name not in verdict(gone, top))
            (wt / name).unlink()
        for name in ("run.log", "node_modules/x/.env", ".env.example"):
            (wt / name).parent.mkdir(parents=True, exist_ok=True)
            (wt / name).write_text("can be made again")
            bad += [f"refused for a file that can be made again: {name}"] * bool(verdict(gone, top))
        (top / ".env").write_text("K=1")
        (wt / ".env").write_text("K=1")
        bad += ["refused for a .env that the main checkout also holds"] * bool(verdict(gone, top))
        (wt / ".env").write_text("K=2")
        bad += ["an ignored .env that differs from the main one was not protected"] * (not verdict(gone, top))
        (wt / ".env").unlink()
        for flag in ("assume-unchanged", "skip-worktree"):
            run("update-index", f"--{flag}", "a.txt", at=wt)
            bad += [f"refused for an unedited {flag} file"] * bool(verdict(gone, top))
            (wt / "a.txt").write_text("mine")
            bad += [f"an edit behind {flag} was not protected"] * ("a.txt" not in verdict(gone, top))
            (wt / "a.txt").write_text("a")
            run("update-index", f"--no-{flag}", "a.txt", at=wt)
        orca = "orca worktree rm --worktree path:wt --force"
        bad += [f"not refused: {orca}"] * (not verdict(orca, top))
        bad += ["orca's unforced removal of a clean worktree was refused"] * bool(verdict("orca worktree rm --worktree path:wt", top))
        for line in ("orca worktree remove --worktree path:wt --force", "orca worktree delete --worktree path:wt --force"):
            bad += [f"not refused: {line}"] * (not verdict(line, top))
        (wt / ".env").write_text("only here")
        for line in ("orca worktree rm --worktree path:wt", "orca worktree remove --worktree=branch:w",
                     f"orca worktree delete --worktree id:r::{wt.as_posix()}"):
            bad += [f"orca's removal of an ignored .env was let through: {line}"] * (".env" not in verdict(line, top))
        bad += ["orca listing was refused"] * bool(verdict("orca worktree list", top))
        (wt / ".env").unlink()
        for line in ("echo git worktree remove --force wt", "git commit -m 'git worktree remove --force wt'", "git -c a=b worktree list"):
            bad += [f"refused: {line}"] * bool(verdict(line, top))
        bad += ["a plain rm was refused"] * bool(verdict("rm -rf other", top))
    return kit.report("guard.worktree", bad)


if __name__ == "__main__":
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else kit.run(reply)
