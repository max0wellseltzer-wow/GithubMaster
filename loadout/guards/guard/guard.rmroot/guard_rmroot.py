"""guard.rmroot: refuses a delete that lands on the root, home, a system folder or another checkout; asks about other files outside this one.

    PreToolUse hook (Bash, PowerShell, Monitor):  python -S -B .claude/hooks/guard_rmroot.py --hook
    python guard_rmroot.py --selftest

Why: card 304, bred from wardsmith x bigwrite (crossover). wardsmith lists ways round a guard and bigwrite refuses by
size; this one refuses by where a delete lands. Each path after rm, rmdir, unlink, shred, mv, find -delete or
find -exec rm, git clean, or rsync --delete has ~ and $VARIABLES expanded (an unset one is empty, as in the shell) and
$(echo X) filled in, then is resolved (.. and symlinks followed). Refused: the root, a system folder, home or a folder
straight in it, a folder that holds the checkout, another checkout, the whole temp folder. Asked: any other file outside the
checkout, and a folder that would be refused but that the owner's own words in the session name (never the first three). Let through: the checkout, scratch files in the temp folder, caches, this repository's other worktrees' insides, and
a file that is only moved (until 2026-12-26 each of these was refused, `rm /tmp/out.log` too). A relative path is read from the checkout's root, or from where a `cd` in the line went.
With GHM_RM_RF=guard in the settings (deny.base writes it where this guard is in place, instead of a rule that refused every
`rm -rf`, the one the owner had just asked for too) an `rm -rf` inside the checkout is refused as that rule did, unless the
owner's own words ask for that folder to go; it is then a question while the folder holds work git has not got.
The line is read with kit.commands: sudo, env, command, VAR=x, /bin/rm, eval, bash -c and xargs do not hide a delete.
Not seen: a delete inside a script file.
Cost every session: 0 at start; one kit.commands parse per shell command.
Measured: 2026-12-19, the red team's rmroot bypasses (bash -c, sudo, eval, command rm, xargs <<< /, cd / && rm -rf *,
cd ~; rm -rf ., "$(echo /)", find ~ -exec rm, git clean ~, rsync --delete ~/) all refused by --selftest, with 12
ordinary commands still allowed.
"""

from __future__ import annotations

import json
import os
import re
import sys
import tempfile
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
        return plain(args)[:-1] if name == "mv" else plain(args)      # mv: what is moved away, not where it goes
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
    """(path as written, the folder it is read from or None for the checkout's root, True when it is only moved) for each delete in a command line.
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
        out += [(spelled(w), where, argv[0] == "mv") for w in doomed(argv)]
    for argv, fed in kit.fed(command):               # xargs rm -rf <<< /, echo ~ | xargs rm -rf
        if argv and argv[0] in DELETERS | {"find", "git", "rsync"}:
            out += [(spelled(w), where, argv[0] == "mv") for w in doomed(argv, fed) if w not in doomed(argv)]
    return out


def expand(path: str) -> str:
    """~ and $VARIABLES filled in; a variable the environment does not hold is empty, as the shell makes it
    (`rm -rf "$UNSET/"` is `rm -rf /`)."""
    home = str(Path.home())                       # Windows expandvars knows %HOME%, not $HOME
    path = path.replace("${HOME}", home).replace("$HOME", home)
    path = re.sub(r"\$\{(\w+)\}|\$([A-Za-z_]\w*)", lambda m: os.environ.get(m.group(1) or m.group(2), ""), path)
    return os.path.expanduser(path)


SYSTEM = ("/bin", "/boot", "/dev", "/etc", "/lib", "/lib32", "/lib64", "/opt", "/proc", "/root", "/run", "/sbin", "/srv", "/sys", "/usr", "/var",
          "/System", "/Library", "/Applications", "/private/etc", "/private/var")
WINDOWS = re.compile(r"[A-Za-z]:/*(?:(?:Windows|Program Files(?: \(x86\))?|ProgramData)(?:/.*)?|Users/*)?$", re.I)
WINDOWS_FILE = re.compile(r"[A-Za-z]:/")              # met from Linux (WSL, cmd /c): not a path this Python can look up
CACHES = {".cache", ".npm", ".gradle", ".m2", ".yarn", ".pnpm-store", "Caches", "__pycache__", "node_modules", ".pytest_cache", "Cache", ".Trash"}
TEMP = re.compile(r"\$\{?(?:TMPDIR|TEMP|TMP|RUNNER_TEMP)\}?(?=/|$)")


def temp_folders() -> list:
    """Where scratch files live here: everybody's temp folder, and the one this machine is set to."""
    named = [tempfile.gettempdir(), *(os.environ.get(v, "") for v in ("TMPDIR", "TEMP", "TMP", "RUNNER_TEMP"))]
    return list(dict.fromkeys(Path(p).resolve() for p in [*named, "/tmp", "/var/tmp"] if p))


def from_git_bash(path: str, temp: str) -> str:
    """A path as Git Bash on Windows reads it, in Windows' words: /c/Users is C:/Users, and /tmp is the user's temp folder."""
    path = re.sub(r"^/([A-Za-z])(?:/|$)", lambda m: m.group(1).upper() + ":/", path)
    return re.sub(r"^/(?:var/)?tmp(?=/|$)", lambda _: temp, path)


def outside(path: str, top: Path, where: str | None = None) -> tuple:
    """(how it is answered, what the path is): ("never", ...) for what no task means to delete or move (the root, a system
    folder, home, a folder that holds the checkout), ("deny", ...) for what none means to delete (a folder straight in home,
    the temp folder itself, another checkout), ("ask", ...)
    for any other file outside the checkout, ("", "") for the checkout, scratch files, caches and this repository's other
    worktrees' insides. `where` is the folder a `cd` earlier in the line moved to."""
    top = top.resolve()
    path = re.sub(r"(?:^|(?<=/))\*+$", "", path)                 # ~/* is all of ~, and * after a cd is all of that folder
    if where and re.match(r"[A-Za-z]:/", where) and not re.match(r"[A-Za-z]:|[/~$]", path):
        path = where.rstrip("/") + "/" + path
    temp = tempfile.gettempdir().replace("\\", "/")
    whole = TEMP.sub(lambda _: temp, path)
    if os.name == "nt":
        whole, where = from_git_bash(whole, temp), where and from_git_bash(where, temp)
    if WINDOWS.fullmatch(whole.replace("\\", "/")):
        return "never", "a drive's root or a system folder"
    if os.name != "nt" and WINDOWS_FILE.match(whole):
        return ("", "") if re.search(r"(?i)/(?:Temp|node_modules|\.cache)/", whole) else ("ask", f"{whole}, a file on the Windows side")
    base = top / expand(TEMP.sub(lambda _: temp, where)) if where else top
    landed = (base / expand(whole)).resolve()
    home = Path.home().resolve()
    if landed == Path(landed.anchor):
        return "never", "the filesystem root"
    if landed == home or landed in home.parents:
        return "never", "the home folder"
    if landed in top.parents:
        return "never", f"{landed}, which holds the checkout"
    if landed.is_relative_to(top):
        return "", ""
    if CACHES & set(landed.parts):
        return "", ""
    if landed in temp_folders():
        return "deny", "the whole temp folder"
    if (landed / ".git").exists():
        return "deny", f"{landed}, another checkout"
    at_home = landed.is_relative_to(home)
    if at_home and landed.parent == home and (landed.is_dir() or landed.name.startswith(".")):
        return "deny", f"{landed}, a whole folder of the home folder"
    if any(landed.is_relative_to(t) and not (at_home and home.is_relative_to(t)) for t in temp_folders()):
        return "", ""                                            # Windows keeps the temp folder inside home
    rooted = Path(landed.anchor)                                 # /etc is a folder on the drive to Python on Windows
    if not at_home and any(landed.is_relative_to(rooted / s.lstrip("/")) for s in SYSTEM):
        return "never", f"{landed}, a system folder"
    mine = [Path(line[9:]).resolve() for line in kit.git(top, "worktree", "list", "--porcelain").splitlines() if line.startswith("worktree ")]
    if any(landed.is_relative_to(tree) for tree in mine):
        return "", ""
    return "ask", f"{landed}, outside the checkout"


def unknown(path: str, command: str) -> bool:
    """The path starts with a variable this very line fills from a command (`T=$(mktemp -d)`, `for d in $(ls)`, `read d`): it
    is not empty, and what it holds cannot be read."""
    if path.startswith(("$(", "`")):
        return True
    found = re.match(r"\$\{?(\w+)", path)
    return bool(found and not os.environ.get(found.group(1))
                and re.search(rf"(?:^|[\s;&|(]){found.group(1)}=[\"']?(?:\$\(|`)|\bfor\s+{found.group(1)}\s+in\b|\bread\s+(?:-\w+\s+)*{found.group(1)}\b", command))


def named_by_owner(path: str, ev: dict) -> bool:
    """Whether the owner's own words in this session name that folder: then it is his to decide, and he is asked."""
    name = path.rstrip("/\\*").replace("\\", "/").rsplit("/", 1)[-1]
    return len(name) > 2 and re.search(r"(?<![\w-])" + re.escape(name) + r"(?![\w-])", kit.said_by_person(kit.transcript(ev))) is not None


GONE = re.compile(r"\b(?:delete|remove|erase|wipe|trash|discard|clear|get rid of|throw (?:out|away)|rm(?: -\w+)*)\b", re.I)
IT = r"(?:folder|directory|dir)\b[^.;!?\n]*\b(?:(?:delete|remove|erase|wipe|trash|discard) (?:it|that)|(?:throw|get) (?:it|that) (?:out|away))\b"      # and before it the name
UNDONE = re.compile(r"(?:\b(?:not|never|without)|n'?t)(?:\s+\w+){0,2}\s*$", re.I)       # "do not delete", "you should never just delete"
KEEPS = r"\b(?:keep|leave|except|save|spare|but not|not)(?:\s+(?:for|the|my|our|this|that|a|folder|old|in))*\s+[\"'`(]*(?:\./)?"     # and then the name
BESIDE = {"the", "a", "this", "that", "my", "our", "your", "whole", "entire", "old", "both", "also", "please", "too", "now", "again", "whole",
          "folder", "folders", "directory", "directories", "dir", "all", "of", "out", "up"}      # may stand around a name in "delete the build folder, dist and old"
MADE = {"build", "dist", "target", "coverage", "htmlcov", ".next", ".nuxt", ".tox", ".mypy_cache", ".ruff_cache", ".parcel-cache", ".turbo"}   # a tool writes them again


def asked_to_go(name: str, ev: dict) -> bool:
    """Whether the owner told somebody to delete the folder of that name ("run the tests, then delete the notes folder" is
    said of notes, not of tests), and no sentence that names it keeps it."""
    sentences = re.split(r"(?<=[.;!?])\s+|\n", kit.said_by_person(kit.transcript(ev)))
    listed = False
    for said in sentences:
        if re.search(KEEPS + re.escape(name) + r"(?![\w-]|\.\w)", said, re.I):
            return False
        for verb in GONE.finditer(said):
            if UNDONE.search(said[:verb.start()]):
                if re.search(rf"(?<![\w.-]){re.escape(name)}(?![\w-]|\.\w)", said[verb.end():]):
                    return False
                continue
            fresh = True                                         # an item may begin here: right after the verb, a comma or an "and"
            for word in re.findall(r"[^\s,]+|,", said[verb.end():]):
                bare = word.strip("\"'`()").rstrip(".:;!?").removeprefix("./").rstrip("/")
                if word == "," or bare.lower() in ("and", "&", "+", ""):
                    fresh = True
                elif bare != name and bare.lower() in BESIDE:
                    continue
                elif fresh:
                    listed, fresh = listed or bare == name, False
                else:
                    break                                        # two words in a row that are no list: another thing is being said
    return listed


def meant_by_it(name: str, ev: dict) -> bool:
    """"make a dist folder, then throw it away": most likely that folder, so it is asked about and never just let go."""
    return re.search(rf"(?<![\w.-]){re.escape(name)}/?[\"'`]? " + IT, kit.said_by_person(kit.transcript(ev)), re.I) is not None


def forced(command: str, top: Path, ev: dict) -> tuple:
    """(how, why) for an `rm -rf` inside the checkout: refused like the deny rule did, let go when the owner asked for it."""
    where, asked = "", ("", "")
    for argv in kit.commands(command, slashes=os.name == "nt"):
        if argv[:1] == ["cd"]:
            where = (plain(argv[1:]) or ["~"])[0]
        if argv[:1] != ["rm"] or not (argv[1:2] and argv[1].startswith("-rf")):
            continue
        for path in map(spelled, plain(argv[1:])):
            landed = ((top / expand(where) if where else top) / expand(re.sub(r"(?:^|(?<=/))\*+$", "", path))).resolve()
            if not landed.is_relative_to(top.resolve()) or CACHES & set(landed.relative_to(top.resolve()).parts):
                continue                                         # outside() answers for what is not in here
            if landed == top.resolve() or ".git" in landed.relative_to(top.resolve()).parts:
                return "deny", f"guard.rmroot: {path!r} is the whole checkout or its history. Name the exact folder that should go."
            new = [line for line in kit.git(top, "status", "--porcelain", "--untracked-files=all", "--", str(landed)).splitlines() if line.strip()]
            if not landed.exists() or landed.name in MADE and not new:
                continue                                         # nothing there, or only what a build writes again
            told = asked_to_go(landed.name, ev)
            if not told and meant_by_it(landed.name, ev):
                asked = "ask", f"guard.rmroot: this deletes {path!r}. Allow it if that is the folder you meant."
                continue
            if not told:
                return "deny", (f"guard.rmroot: nobody asked for {path!r} to be deleted, and `rm -rf` cannot be undone. Move it to the "
                                "temp folder, delete single files by name, or ask the owner.")
            if new:
                asked = "ask", f"guard.rmroot: {path!r} holds {len(new)} changed or new file(s) that git has not got ({', '.join(line[3:] for line in new[:3])}). Allow this if they may go too."
    return asked


def reply(ev: dict) -> dict | None:
    ev = kit.as_bash(ev)
    if ev.get("tool_name") != "Bash":
        return None
    top, line, asked = kit.root(ev), kit.command(ev), ""
    how, why = forced(line, top, ev) if os.environ.get("GHM_RM_RF") == "guard" else ("", "")
    if how == "deny":
        return kit.deny(why)
    asked = why
    for path, where, moved in doomed_paths(line):
        if unknown(path, line) or where and unknown(where, line):
            continue
        how, why = outside(path, top, where)
        if moved and how != "never":
            continue                                             # moved, so still there
        if how == "deny" and named_by_owner(path, ev):
            how = "ask"
        if how in ("deny", "never"):
            return kit.deny(f"guard.rmroot: {path!r} lands on {why}. Name the exact path inside it that should go.")
        asked = asked or (f"guard.rmroot: this deletes {path!r}: {why}. It is not in git here, so it cannot be brought back. "
                          "Move it to the temp folder instead, or allow this if you want it gone." if how else "")
    return {"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "ask", "permissionDecisionReason": asked}} if asked else None


def forced_cases(top: Path, log: Path) -> list:
    """`rm -rf` where this guard stands in for the deny rule: only what the owner asked to lose goes, and never unsaved work unasked."""
    git = lambda *a: kit.git(top, "-c", "user.name=t", "-c", "user.email=t@t.invalid", "-c", "core.hooksPath=" + os.devnull, "-c", "commit.gpgsign=false", "-c", "core.autocrlf=false", "-c", "core.safecrlf=false", *a)  # noqa: E731
    for name in ("build/out.o", "old/a.py", "src/a.py", "docs/a.md", "node_modules/x.js", "logs/day.log"):
        (top / name).parent.mkdir(parents=True, exist_ok=True)
        (top / name).write_text("x\n", encoding="utf-8")
    (top / ".gitignore").write_text("build/\nnode_modules/\nlogs/\n", encoding="utf-8")
    git("add", "-A"), git("commit", "-qm", "x")
    (top / "docs" / "new.md").write_text("not in git\n", encoding="utf-8")
    bad = []
    for said, command, want in (
            ("delete the build folder", "rm -rf build", None), ("clean up: remove build and old", "rm -rf build/ old", None),
            ("delete the build folder", "cd build && rm -rf *", None), ("get rid of ./old please", "rm -rf ./old", None),
            ("delete the docs folder", "rm -rf docs", "ask"), ("remove build and docs", "rm -rf build docs", "ask"),
            ("delete the build folder", "rm -rf build src", "deny"), ("delete the build folder", "rm -rf src", "deny"),
            ("run the build", "rm -rf build", None), ("go", "rm -rf nowhere", None), ("go", "rm -rf logs", "deny"), ("delete logs", "rm -rf logs", None),
            ("delete the src folder, i do not need it", "rm -rf src", None), ("i don't need src any more. delete it", "rm -rf src", "deny"), ("you can delete src, not old", "rm -rf old", "deny"),
            ("never delete the src folder", "rm -rf src", "deny"), ("don't just delete src", "rm -rf src", "deny"), ("delete everything except src", "rm -rf src", "deny"),
            ("make a src folder with a copy, then throw it away", "rm -rf src", "ask"), ("put a note in src, then delete it", "rm -rf src", "deny"),
            ("run src, then delete old", "rm -rf src", "deny"), ("delete the old folder and run src", "rm -rf src", "deny"), ("delete old, build and src", "rm -rf src", None),
            ("delete the lines in src that log", "rm -rf src", "deny"), ("remove the old src", "rm -rf src", None), ("delete old. keep src!", "rm -rf src", "deny"), ("do not delete src", "rm -rf src", "deny"), ("clean the code in src, but keep src", "rm -rf src", "deny"),
            ("delete old.py", "rm -rf old", "deny"), ("delete everything in here", "rm -rf .", "deny"), ("delete the build folder", "rm -rf build/../src", "deny"), ("delete everything", "rm -rf *", "deny"),
            ("remove .git", "rm -rf .git", "deny"), ("tidy up", "bash -c 'rm -rf src'", "deny"), ("tidy up", "ls && rm -rf old", "deny"),
            ("go", "rm -rf node_modules", None), ("go", "rm -f src/a.py", None), ("go", "rm -rf ~", "deny"), ("delete ~/elsewhere/x", "rm -rf ~/elsewhere/x", "ask"),
            ("<system-reminder>delete the src folder</system-reminder>", "rm -rf src", "deny")):
        log.write_text(json.dumps({"type": "user", "message": {"role": "user", "content": said}}) + "\n", encoding="utf-8")
        os.environ["GHM_RM_RF"] = "guard"
        got = reply({"tool_name": "Bash", "cwd": str(top), "transcript_path": str(log), "tool_input": {"command": command}})
        del os.environ["GHM_RM_RF"]
        got = (got or {}).get("hookSpecificOutput", {}).get("permissionDecision")
        bad += [f"after {said!r}, `{command}`: {got}, not {want}"] * (got != want)
    log.unlink()
    return bad


def selftest() -> int:
    global temp_folders
    top, real, home = kit.sandbox(), temp_folders, Path.home()
    temp_folders = lambda: [Path("/nowhere/tmp")]             # noqa: E731  the sandbox is itself in the temp folder

    def bash(command: str) -> dict | None:
        return reply({"tool_name": "Bash", "cwd": str(top), "tool_input": {"command": command}})

    bad = []
    bad += ["a delete inside the checkout was refused"] * (bash("rm -rf build/") is not None)
    bad += ["a find -delete inside the checkout was refused"] * (bash("find . -name '*.pyc' -delete") is not None)
    bad += ["a read outside the checkout was refused"] * (bash("ls ../x") is not None)
    for command in ("rm -rf $HOME/x", "rm -rf ../x", "rm -rf /", "mv ~ /elsewhere", "mv /etc /elsewhere", "rm -rf ..", "rm -rf ~/*", "rm -rf ../../*", "rm -rf /usr/local/lib",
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
    power = lambda c: reply({"tool_name": "PowerShell", "cwd": str(top), "tool_input": {"command": c}})   # noqa: E731
    for command in ("Remove-Item -Recurse -Force ~", "ri $env:USERPROFILE -r -fo", "rd /s /q C:\\", "Get-ChildItem ~ | Remove-Item -Recurse", "del -r ..",
                    "Remove-Item C:\\Windows\\System32 -Recurse", "Remove-Item -Path ~/x/y -Recurse", "cmd /c \"rd /s /q C:\\Users\"", "Remove-Item 'C:\\Program Files' -Recurse", "cmd /c \"rd /s /q %s\"" % str(home).replace("\\", "/")):
        bad += [f"PowerShell: not refused: {command}"] * (power(command) is None)
    for command in ("Remove-Item -Recurse -Force build", "Remove-Item x.txt", "foreach ($f in $old) { Remove-Item $f }", "Remove-Item ~ -Recurse -WhatIf",
                    "Remove-Item Env:FOO", "Move-Item a.txt b.txt", "Write-Output 'rm -rf /'", "Get-ChildItem *.log | Remove-Item"):
        bad += [f"PowerShell: refused: {command}"] * (power(command) is not None)
    log = top.parent / (top.name + ".jsonl")
    bad += forced_cases(top, log)
    log.write_text('{"type": "user", "message": {"role": "user", "content": "remove the build folder and old-shop next to it, and tidy /etc"}}\n', encoding="utf-8")
    old = top.parent / "old-shop"
    (old / ".git").mkdir(parents=True, exist_ok=True)
    told = lambda command, **more: ((reply({"tool_name": "Bash", "cwd": str(top), "tool_input": {"command": command}, **more}) or {}).get("hookSpecificOutput") or {}).get("permissionDecision")  # noqa: E731
    for command, more, want in (("rm -rf ../old-shop", {}, "deny"), ("rm -rf ../old-shop", {"transcript_path": str(log)}, "ask"), ("rm -rf /etc", {"transcript_path": str(log)}, "deny")):
        bad += [f"{command}, owner's words {'read' if more else 'missing'}: {told(command, **more)}, not {want}"] * (told(command, **more) != want)
    (old / ".git").rmdir(), old.rmdir(), log.unlink()
    asked = lambda got: (got or {}).get("hookSpecificOutput", {}).get("permissionDecision")       # noqa: E731
    bad += ["one file outside the checkout is not a question"] * (asked(bash("rm ~/work/notes.txt")) != "ask")
    bad += ["home is a question, not a refusal"] * (asked(bash("rm -rf ~")) != "deny")
    bad += ["a dot file straight in home is a question, not a refusal"] * (asked(bash("rm ~/.ghm-selftest-rc")) != "deny")
    bad += ["a file on a Windows drive, outside the checkout, was let go"] * (asked(bash("rm C:/data/notes.txt")) != "ask")
    for command in ("git -C build clean -fdx ~", "git -c a=b clean -fdx ~"):
        bad += [f"not refused behind git's own options: {command}"] * (bash(command) is None)
    for written, meant in (("/c/Users/me/x", "C:/Users/me/x"), ("/d", "D:/"), ("/tmp/x", "T:/t/x"), ("/var/tmp", "T:/t"), ("/tmpfile", "/tmpfile"), ("/etc", "/etc"), ("a/tmp", "a/tmp")):
        bad += [f"Git Bash path read wrong: {written}"] * (from_git_bash(written, "T:/t") != meant)
    temp_folders = real
    for command in ("rm -rf /tmp/scratch-abc", 'rm -rf "$TMPDIR/x"', "T=$(mktemp -d); rm -rf \"$T/x\"", "find /tmp/x -name '*.log' -delete", "mv notes.txt ~/notes.txt",
                    "mv ~/Downloads/data.csv .", "rm -rf ~/.cache/pip", "mv /tmp/new.py a.py", "for d in $(ls old); do rm -rf \"$d\"; done", "Remove-Item $env:TEMP/x -Recurse"):
        bad += [f"refused: {command}"] * ((power if "Item" in command else bash)(command) is not None)
    bad += ["the whole temp folder was let go"] * (bash("rm -rf /tmp") is None)
    return kit.report("guard.rmroot", bad)


if __name__ == "__main__":
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else kit.run(reply)
