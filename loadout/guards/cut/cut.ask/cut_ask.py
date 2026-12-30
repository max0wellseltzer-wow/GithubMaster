"""An edit that cuts, weakens a test, silences a check or throws work away is refused once, then put to the owner.

    UserPromptSubmit and PreToolUse (Write|Edit|MultiEdit|Bash) hook:  python -S -B .claude/hooks/cut_ask.py
    python cut_ask.py --selftest

A session that reads a request too widely can make things worse while meaning well: it "simplifies" a file by
deleting most of it, rewrites a file it was asked to touch, or gets a failing test to pass by skipping it, deleting
its asserts or deleting the test file, quiets an error with `except: pass` or `# noqa`, or throws away its own
uncommitted edits with `git checkout -- <file>`. Each looks like progress. Big cuts are sometimes right, so the guard is a hybrid:

    first try       refused, with a warning in alarm emojis that says what is cut. The session must stop and
                    rethink: keep what was there, or say to the owner why it must go
    second try      the same kind of cut of the same file goes to Claude Code's permission prompt ("ask"), with
                    the same warning, and the owner allows or denies it

Watched:

    a big cut       an Edit or MultiEdit that removes CUT (40) or more lines net from a file, or a Write over an
                    existing file of CUT or more lines that keeps less than half of them; a shell `>` redirect or
                    `tee` (not -a) over such a file counts as that Write (its heredoc's lines, else 1)
    a weaker test   in a test file (test_*.py, *_test.py, *.test.*, *.spec.*, or under tests/, test/, __tests__/):
                    a skip or xfail marker, a .only, or `assert True` added; fewer asserts or expects; fewer tests; a Python
                    assert made looser in place (`assert x == 5` to `assert x`, `is not None` or `>=`, x the same)
    a silenced check  in a code or config file (not .md, .txt, .rst): more `except: pass`, `# noqa` (not of a layout rule such as E402), `# type: ignore` (not of one named rule), `@ts-ignore`, `@ts-nocheck`,
                    `eslint-disable`, `|| true`, `continue-on-error: true` or `--deselect` than before
    a deleted file  a shell `rm`, `unlink` or `git rm` naming a test file git tracks, a tracked file with uncommitted edits, or
                    tracked files of CUT or more lines together (a small committed file passes: git has it), also
                    behind sudo, env, xargs, command, nohup, time or VAR=value
    thrown-away work  a shell `git checkout [<ref>] -- <path>` or `git restore <path>` (not --staged alone) naming a path,
                    `.` included, with uncommitted changes
    wiped work      a shell `rm -r` of a whole tree (`.`, `./`, `/*`, `~`, `$HOME`, `*`, `..`), `git reset --hard`
                    or `--merge`, `git clean` with -f or --force (any flag order), `git checkout -f`, `git switch -f` or
                    `--discard-changes`, `git restore .` (not --staged alone), `git stash clear`
                    or `git stash drop`, `git stash pop` or `apply` of work stashed on another branch, `git branch -D`; `$PWD`, `$(pwd)` and `$CLAUDE_PROJECT_DIR` as the whole tree; a
                    `find` that deletes (-delete, -exec rm, `| xargs rm`) with no name, path or age filter from a whole tree; an `rm -r`
                    of the project folder itself or a folder holding it, `cd` followed through the command. Git is asked first: a reset, clean, checkout, restore, stash or branch -D
                    that would lose nothing (a clean tree, only build output, commits another ref holds) passes. The rest skip the refusal: a second thought does not help, so they go
                    straight to the permission prompt ("ask"). `cut: ok` lets them through for that turn too.
    a skipped hook  a shell `git commit` with `--no-verify` or `-n`, or `git push` with `--no-verify`, or either
                    with `git -c core.hooksPath=...`
Git's own options before the command (`git -C <dir>`, `git -c x=y`) are skipped. A test file is judged by its path
inside the checkout, so a checkout that itself sits in a folder named test/ does not make every file a test.

A prompt from the owner with a line that starts with `cut: ok` lets such edits through without asking for that turn only; the next
prompt without it brings the question back. GHM_CUT_LINES in the session's environment sets CUT.
GHM_CUT_SECOND=refuse (set by guide.yes, for an owner who clicks yes unread) refuses the second try too:
no click lets such an edit through, only a typed `cut: ok` line. Max, 2026-11-30:
"sometimes big chunks of code have to go so just give the warning message lots of alert emojis and proceed with
putting it into the hands of the user", then "maybe a refusal at first", "hybrid system?".

Not seen: files changed by a shell command other than those above (sed, cp, mv, a script), paths a
command other than `rm` reaches after its own `cd`, and a test weakened in another
way that keeps every count (`expect(x).toBe(5)` to `toBeTruthy()`). Where permissions are bypassed the question may
not be shown. Silent while nothing is cut. Cost: no model, no network, no output on a clean edit; one small JSON
file per checkout in its git folder (cut-ask.json: the turns `cut: ok` allows, and the cuts already refused once,
for the last SESSIONS (20) sessions only). A malformed event leaves the guard silent, never the session stuck.
"""

from __future__ import annotations

import os
import re
import shlex
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)]
if not (HERE / "hookkit.py").is_file() and HERE.parent.name != ".claude":      # beside decides; in GithubMaster the kit's folder, after the standard library
    sys.path += [str(p / "kits") for p in HERE.parents if p.name == "loadout"][:1]
import hookkit as kit  # noqa: E402

STATE = "cut-ask.json"
ALARM = "🚨🚨🚨"
OK = re.compile(r"^\s*cut:\s*ok\b", re.I | re.M)
SESSIONS = 20
DOCS = re.compile(r"\.(md|markdown|txt|rst|adoc)$", re.I)
WRAPPERS = {"sudo", "env", "xargs", "command", "nohup", "time", "exec", "builtin"}
TESTFILE = re.compile(r"(^|/)(tests?|__tests__)/|(^|/)test_[^/]*\.py$|_test\.py$|\.(test|spec)\.[a-z]+$", re.I)
SKIPS = re.compile(r"mark\.skip|mark\.xfail|pytest\.skip\(|unittest\.skip|@skip\b|\b(it|test|describe)\.(skip|only)\("
                   r"|\bx(it|describe|test)\(|\bassert\s+True\b")
ASSERTS = re.compile(r"\bassert\b|\bexpect\(|\.assert[A-Z]\w*\(|\bassert_\w+\(")
# A noqa that names only layout rules (import order, a lambda with a name, line length) hides no bug. It counted until
# 2026-12-26: of 150 past edits that landed, this guard stopped 18, and 17 of them for a new "silenced check".
# Nor does one named rule on one line in the other two (`# type: ignore[arg-type]`, `eslint-disable-next-line no-alert`): it
# says what it silences; a blanket one hides whatever comes next. `|| true` counts after a check, not after `mkdir`.
_LAYOUT = r"(?:(?!E722|E9)[EWINDQ]\d+|F401)"
SILENCE = re.compile(r"except[^:\n]*:\s*(\n\s*)?pass\b|#\s*noqa\b(?!:\s*" + _LAYOUT + r"(?:[,\s]+" + _LAYOUT + r")*(?![\w,]))|#\s*type:\s*ignore(?!\[\w)|@ts-(ignore|nocheck)"
                     r"|eslint-disable(?!-(?:next-)?line\s+[\w@])|\b(?:tests?|pytest|lint|check|tsc|mypy|ruff|eslint|jest|vitest|vet|build|make|verify)\b[^\n]*\|\|\s*true\b|continue-on-error:\s*true|--deselect\b")
TESTS = re.compile(r"^\s*(async\s+)?def\s+test\w*|\b(it|test)\(\s*['\"`]", re.M)


ASSERTED = re.compile(r"^\s*assert\s+(.+)")
PINS = ((3, re.compile(r"\s(?:==|is(?!\s+not\b))\s")), (2, re.compile(r"\s(?:<=|>=|<|>|!=|not\s+in|in|is\s+not)\s")))      # how much a comparison pins down; none: 1


def pinned(line: str) -> tuple[str, int]:
    """(what a Python assert line looks at, how much it pins that down): `assert x == 5` is ("x", 3), `assert x` ("x", 1)."""
    found = ASSERTED.match(line)
    said = re.split(r"\s+#|,\s*f?['\"]", found.group(1))[0].strip() if found else ""
    for much, compare in PINS:
        hit = compare.search(said)
        if hit:
            return said[:hit.start()].strip().lstrip("("), much
    return said, 1 if said else 0


def looser(old: str, new: str) -> list[str]:
    """`old assert` -> `new assert` for each one that still looks at the same thing but pins it down less."""
    was, now = [x.strip() for x in old.splitlines()], [x.strip() for x in new.splitlines()]
    came: dict[str, tuple] = {}
    for line in now:
        what, much = pinned(line)
        if much:
            came[what] = max(came.get(what, (0, "")), (much, line))
    gone = [(line, *pinned(line)) for line in was if line not in now]
    return [f"`{line}` to `{came[what][1]}`" for line, what, much in gone if what in came and came[what][0] < much]


def cut_lines() -> int:
    try:
        return max(1, int(os.environ.get("GHM_CUT_LINES", "40")))
    except ValueError:
        return 40


def lines(text: str) -> int:
    return len(text.splitlines())


def before_after(ev: dict, path: Path) -> tuple[str, str] | None:
    """The text the edit replaces and the text it puts in its place, or None when the edit cannot be read."""
    ask, tool = ev.get("tool_input") or {}, ev.get("tool_name")
    try:
        old = path.read_text(encoding="utf-8", errors="replace") if path.is_file() else ""
    except OSError:
        return None
    if tool == "Write":
        return old, str(ask.get("content") or "")
    edits = ask.get("edits") if tool == "MultiEdit" else [ask]
    if not isinstance(edits, list):
        return None
    was, now = [], []
    for one in edits:
        if not isinstance(one, dict):
            continue
        a, b = str(one.get("old_string") or ""), str(one.get("new_string") or "")
        times = max(1, old.count(a)) if one.get("replace_all") and a else 1
        was += [a] * times
        now += [b] * times
    return "\n".join(was), "\n".join(now)


def why_edit(ev: dict, top: Path) -> tuple[str, str]:
    """What the edit cuts, said plainly, and a key naming the file and the kinds of cut; ("", "") when none."""
    name = str((ev.get("tool_input") or {}).get("file_path") or "")
    if not name:
        return "", ""
    path = Path(name) if Path(name).is_absolute() else top / name
    got = before_after(ev, path)
    if not got:
        return "", ""
    old, new = got
    found, kinds, cut = [], [], cut_lines()
    if ev.get("tool_name") == "Write":
        if lines(old) >= cut and lines(new) * 2 < lines(old):
            found.append(f"it rewrites {name} from {lines(old)} lines to {lines(new)}")
            kinds.append("cut")
    elif lines(old) - lines(new) >= cut:
        found.append(f"it removes {lines(old) - lines(new)} lines net from {name}")
        kinds.append("cut")
    rel = inside(top, path)
    o, n = len(SILENCE.findall(old)), len(SILENCE.findall(new))
    if n > o and not DOCS.search(rel):
        found.append(f"it adds {n - o} silenced check(s) (except: pass, noqa, type: ignore, ts-ignore, "
                     f"eslint-disable, || true, continue-on-error, --deselect) to {name}")
        kinds.append("silence")
    if TESTFILE.search(rel):
        for what, pattern, worse in (("skip, xfail, .only or `assert True` marks", SKIPS, lambda o, n: n > o),
                                     ("asserts or expects", ASSERTS, lambda o, n: n < o),
                                     ("tests", TESTS, lambda o, n: n < o)):
            o, n = len(pattern.findall(old)), len(pattern.findall(new))
            if worse(o, n):
                found.append(f"it changes the test file's {what} from {o} to {n}")
                kinds.append(what.split()[0].strip(","))
        weaker = looser(old, new)
        if weaker:
            found.append(f"it loosens {weaker[0][:200]}" + (f" and {len(weaker) - 1} more" if len(weaker) > 1 else ""))
            kinds.append("looser")
    return "; ".join(found), f"{path.resolve().as_posix()}|{'+'.join(kinds)}" if found else ""


def inside(top: Path, path: Path) -> str:
    """The path as seen from the checkout (posix), or its absolute form when it lies outside."""
    full = path.resolve()
    try:
        return full.relative_to(Path(top).resolve()).as_posix()
    except ValueError:
        return full.as_posix()


def tracked(top: Path, name: str) -> bool:
    return bool(kit.git(top, "ls-files", "--error-unmatch", "--", name).strip())


def changed(top: Path, name: str) -> bool:
    return bool(kit.git(top, "status", "--porcelain", "--", name).strip())


def size(top: Path, names: list) -> int:
    """The lines git's files under these paths hold; a file that cannot be read counts as a big cut."""
    total = 0
    for name in kit.git(top, "ls-files", "--", *names).splitlines() if names else []:
        try:
            total += lines((Path(top) / name).read_text(encoding="utf-8", errors="replace"))
        except OSError:
            return cut_lines()
    return total


def words(argv: list) -> list:
    """One simple command from kit.commands, git -C dir / -c k=v / --git-dir=x dropped before the verb."""
    while argv and (argv[0] in WRAPPERS or re.match(r"^\w+=", argv[0]) or (argv[0].startswith("-") and len(argv) > 1)):
        argv = argv[1:]
    if argv[:1] == ["git"]:                                     # git -C dir / -c k=v / --git-dir=x before the verb
        rest = argv[1:]
        while rest and rest[0].startswith("-"):
            rest = rest[2:] if rest[0] in ("-C", "-c") else rest[1:]
        argv = ["git", *rest]
    return argv


def unstages(argv: list) -> bool:
    """A `git restore --staged` that leaves the files alone: with --worktree too it throws their edits away."""
    short = "".join(a[1:] for a in argv if re.fullmatch(r"-[A-Za-z]+", a))
    return ("--staged" in argv or "S" in short) and not ("--worktree" in argv or "W" in short)


def hooks_moved(argv: list) -> bool:
    """`git -c core.hooksPath=/dev/null commit`: the repo's hooks do not run. Read before words() drops the -c."""
    return any(re.match(r"(?:-c)?core\.hookspath=", a, re.I) for a in argv[1:next(
        (i for i, a in enumerate(argv) if a in ("commit", "push")), 0)])


def readings(ev: dict) -> list:
    """The command's simple commands read as the shell reads them, and again with backslashes as path separators
    when it holds any (a Windows path typed into Git Bash: rm tests\\test_x.py)."""
    text = kit.command(ev)
    return [kit.commands(text)] + ([kit.commands(text, slashes=True)] if "\\" in text else [])


def why_shell(ev: dict, top: Path) -> tuple[str, str]:
    """What a shell command deletes, throws away or skips, said plainly, and a key for it; ("", "") when none."""
    found, keys, into = [], [], ""
    for argv in [a for reading in readings(ev) for a in [[], *reading]]:   # through ( ), eval, bash -c, | sh...
        moved, argv = hooks_moved(argv), words(argv)
        if not argv:
            into = ""                               # another reading starts where the session is
            continue
        if argv[0] == "cd" and len(argv) == 2 and not re.match(r"[-/~$`]", argv[1]):
            into = f"{into}{argv[1].rstrip('/')}/"
            continue
        files = [a for a in argv if not a.startswith("-")]
        files = [files[0], *((into + a if a[:1] not in "/~$" else a) for a in files[1:])] if into and argv[0] in ("rm", "unlink") else files
        if argv[:2] == ["git", "rm"] or argv[0] in ("rm", "unlink"):
            gone = [a for a in files[2 if argv[0] == "git" else 1:] if tracked(top, a)]
            tests = [a for a in gone if TESTFILE.search(a)]
            if not tests and not any(changed(top, a) for a in gone) and size(top, gone) < cut_lines():
                continue                        # a small committed file: git has it, and an Edit may cut as much
            if gone:
                found.append(f"it deletes the tracked {'test ' if tests == gone else ''}file(s) {', '.join(gone)}")
                keys.append("rm|" + "|".join(sorted(gone)))
        elif argv[:2] in (["git", "checkout"], ["git", "restore"]) and not unstages(argv):
            names = argv[argv.index("--") + 1:] if "--" in argv else files[2:] if argv[1] == "restore" else [a for a in files[2:] if a == "." or changed(top, a)]
            lost = [a for a in names if changed(top, a)]
            if lost:
                found.append(f"it throws away the uncommitted edits in {', '.join(lost)}")
                keys.append("undo|" + "|".join(sorted(lost)))
        elif moved and argv[:2] in (["git", "commit"], ["git", "push"]):
            found.append(f"`git -c core.hooksPath=... {argv[1]}` skips the checks this repo runs before a {argv[1]}")
            keys.append("noverify|" + argv[1])
        elif argv[:2] in (["git", "commit"], ["git", "push"]) and (any(len(a) > 4 and "--no-verify".startswith(a) for a in argv) or (
                argv[1] == "commit" and any(re.match(r"^-[a-zA-Z]*n[a-zA-Z]*$", a) for a in argv))):
            found.append(f"`git {argv[1]} --no-verify` skips the checks this repo runs before a {argv[1]}")
            keys.append("noverify|" + argv[1])
    why, key = why_overwrite(ev, top)
    found, keys = found + [why] * bool(why), keys + [key] * bool(key)
    return "; ".join(dict.fromkeys(found)), "+".join(dict.fromkeys(keys))   # two readings may find one thing twice


def why_overwrite(ev: dict, top: Path) -> tuple[str, str]:
    """A `>` redirect or a `tee` without -a that rewrites an existing file of CUT or more lines with less than half
    of them: the same cut as a Write, and the same key, so a Write refused once and retried as `printf ... > f` is
    the second try (proteusGHM, 2026-12-23: `printf '{}' > .claude/settings.json` went where the Write was refused)."""
    text, cut = kit.command(ev), cut_lines()
    new = kit.lines("Bash", ev.get("tool_input") or {})
    for name in dict.fromkeys(kit.shell_writes(text)):
        q = re.escape(name)
        if not (re.search(r"(?<![>&])>\|?\s*(['\"]?)" + q + r"\1(?![\w./-])", text)
                or re.search(r"\btee\s+(?:-(?!a\b|-append\b)\S+\s+)*(['\"]?)" + q + r"\1(?![\w./-])", text)):
            continue                                               # >> appends, tee -a appends, cp/mv judged elsewhere
        path = Path(name) if Path(name).is_absolute() else top / name
        try:
            old = lines(path.read_text(encoding="utf-8", errors="replace")) if path.is_file() else 0
        except OSError:
            continue
        if old >= cut and new * 2 < old:
            return (f"it rewrites {name} from {old} lines to {new} with a shell redirect",
                    f"{path.resolve().as_posix()}|cut")
    return "", ""


WHOLE = {"/", "/*", "*"} | {base + end for end in ("", "/", "/*") for base in (
    "~", ".", "..", "$HOME", "${HOME}", "$PWD", "${PWD}", "$(pwd)", "`pwd`", "$CLAUDE_PROJECT_DIR", "${CLAUDE_PROJECT_DIR}")}
NARROW = {"-name", "-iname", "-path", "-ipath", "-wholename", "-regex", "-iregex", "-newer", "-mtime", "-mmin",
          "-atime", "-amin", "-ctime", "-cmin", "-empty", "-size", "-user", "-group", "-perm", "-maxdepth", "-links"}
ERASERS = {"rm", "shred", "unlink"}


def wiped(argv: list) -> str:
    """What one simple command wipes for good, said plainly; "" when it is not such a command."""
    if not argv:
        return ""
    flags = [a for a in argv[1:] if a.startswith("-") and a != "--"]
    if argv[0] == "rm":
        deep = any(a in ("--recursive", "-R") or (a[1:2] != "-" and "r" in a[1:].lower()) for a in flags)
        if deep and any(a in WHOLE for a in argv[1:] if not a.startswith("-") or a == "."):
            return "deletes a whole tree"
    if argv[0] == "find":                       # find . -delete, find ~ -exec rm {} +: no name or age filter
        starts = [a for a in argv[1:] if not a.startswith(("-", "(", "!"))][:1] if argv[1:2] and not argv[1].startswith(("-", "(", "!")) else ["."]
        kills = "-delete" in argv or any(a in ("-exec", "-execdir", "-ok", "-okdir") and i + 1 < len(argv)
                                         and argv[i + 1].rsplit("/", 1)[-1] in ERASERS for i, a in enumerate(argv))
        if kills and not NARROW & set(argv) and starts[0] in WHOLE:
            return "deletes every file under a whole tree"
    if argv[:1] != ["git"] or len(argv) < 2:
        return ""
    verb, rest = argv[1], argv[2:]
    short = [a for a in rest if a.startswith("-") and not a.startswith("--")]
    if verb == "reset" and any(len(a) > 3 and ("--hard".startswith(a) or "--merge".startswith(a)) for a in rest):
        return "throws away uncommitted work"
    if verb == "clean" and ("--force" in rest or any("f" in a for a in short)):
        return "deletes untracked files"
    if verb in ("checkout", "switch") and ({"--force", "--discard-changes"} & set(rest) or any(re.match(r"-[a-zA-Z]*?f", re.split("[bBcC]", a)[0]) for a in short)):
        return "throws away every edit"
    if verb == "restore" and "." in rest and not unstages(rest):
        return "throws away every unstaged edit"
    if verb == "stash" and rest[:1] in (["clear"], ["drop"]):
        return "deletes stashed work"
    if verb == "branch" and "-D" in rest:
        return "deletes a branch that may hold unmerged work"
    return ""


REMADE = re.compile(r"(^|/)(build|dist|out|target|node_modules|__pycache__|\.?venv|\.next|\.nuxt|\.cache|\.turbo|\.gradle|coverage|htmlcov|"
                    r"\.\w+_cache|[^/]*\.egg-info)(/|$)|\.(pyc|pyo|o|obj|class|log|tmp)$", re.I)      # a build makes these again


def spared(argv: list, at: Path | None) -> bool:
    """The git command would wipe nothing here that is not kept: asked of git itself, in the folder it would run in. A folder
    that is not known, or any answer that is not plain, is no."""
    if at is None or argv[:1] != ["git"] or not kit.git(at, "rev-parse", "--git-dir").strip():
        return False
    verb, rest = argv[1], argv[2:]
    if verb == "clean":
        left = [x[len("Would remove "):] for x in kit.git(at, "clean", "-n", *rest).splitlines() if x.startswith("Would remove ")]
        return all(REMADE.search(x) for x in left)
    if verb == "branch":
        names = [a for a in rest if not a.startswith("-")]
        return bool(names) and "-r" not in rest and all(kit.kept_elsewhere(at, n) for n in names)
    if verb == "stash":
        return not kit.git(at, "stash", "list").strip()
    if verb in ("reset", "checkout", "switch", "restore"):       # a forced move to another branch writes over an untracked file in its way
        moves = verb in ("checkout", "switch") and "." not in rest
        if kit.git(at, "status", "--porcelain", *([] if moves else ["--untracked-files=no"])).strip():
            return False
        aim = next((a for a in rest if not a.startswith("-")), "") if verb == "reset" else ""
        if not aim:
            return True
        here = kit.git(at, "rev-parse", "--abbrev-ref", "HEAD").strip()      # commits left behind must be on another ref
        ahead = kit.git(at, "rev-list", "--count", f"{aim}..HEAD").strip()
        return ahead == "0" or ahead.isdigit() and kit.kept_elsewhere(at, here)
    return False


def deep_rm(argv: list) -> list:
    """The targets of an `rm -r`, or [] when argv is no recursive rm."""
    flags = [a for a in argv[1:] if a.startswith("-") and a != "--"]
    deep = argv[:1] == ["rm"] and any(a in ("--recursive", "-R") or (a[1:2] != "-" and "r" in a[1:].lower()) for a in flags)
    return [a for a in argv[1:] if not a.startswith("-")] if deep else []


def why_wipe(ev: dict, top: Path | None = None) -> str:
    """What the command wipes for good. Follows `cd` through the command, so `cd .. && rm -rf proj` that deletes the
    project folder itself (or a folder that holds it) is seen; a folder beside it is not."""
    for reading in readings(ev):
        here = Path(str(ev.get("cwd") or top or ".")).expanduser()
        fed = []
        written = bool(kit.shell_writes(kit.command(ev)))      # the line changes files first: what git says now is not what it will wipe
        for argv in reading:                            # through ( ), eval, bash -c, pipes into a shell...
            into = [argv[i + 1] for i, a in enumerate(argv[:-1]) if a == "-C"] if "git" in argv[:4] else []
            argv = words(argv)
            bare = argv[:1] and argv[0] in ERASERS and all(a.startswith("-") for a in argv[1:])     # xargs rm: what find lists
            said = wiped(argv) or (wiped([*fed, "-delete"]) if bare and fed[:1] == ["find"] else "")
            fed = argv
            if said and argv[:1] == ["rm"] and here is not None and top is not None and {a for a in argv[1:] if not a.startswith("-")} == {"*"} \
                    and here.resolve().is_relative_to(Path(top).resolve()) and REMADE.search(inside(top, here) + "/"):
                continue                                # cd build && rm -rf *
            if said:
                at = here if not into else (here / Path(into[-1]).expanduser()) if here is not None and len(into) == 1 and "$" not in into[0] else None
                if written or not spared(argv, at if at is None or at.is_dir() else None):
                    return said
                continue
            if argv[:1] == ["cd"]:
                to = argv[1] if len(argv) > 1 else "~"
                here = None if here is None or "$" in to or "`" in to else (here / Path(to).expanduser()).resolve()
            elif top is not None and here is not None:
                for gone in deep_rm(argv):
                    if "$" in gone or "*" in gone or "`" in gone:
                        continue
                    path = (here / Path(gone).expanduser()).resolve()
                    if path == Path(top).resolve() or path in Path(top).resolve().parents:
                        return "deletes the project folder itself, or a folder that holds it"
    return ""


def others_stash(ev: dict, top: Path) -> str:
    """The branch a `git stash pop` or `apply` brings work back from, when it is not the branch checked out: every worktree
    and session of a repository shares one stash list, so the newest entry may be someone else's half-done work."""
    for argv in [words(a) for reading in readings(ev) for a in reading]:
        if argv[:2] != ["git", "stash"] or argv[2:3] not in (["pop"], ["apply"]):
            continue
        which = next((m.group(1) for a in argv[3:] if (m := re.fullmatch(r"(?:stash@\{)?(\d+)\}?", a))), "0")
        entries = kit.git(top, "stash", "list", "--format=%gs").splitlines()
        made = re.match(r"(?:WIP on|On) (.+?): ", entries[int(which)]) if int(which) < len(entries) else None
        here = kit.git(top, "rev-parse", "--abbrev-ref", "HEAD").strip()
        if made and here and made.group(1) not in (here, "(no branch)"):
            return made.group(1)
    return ""


def recent(table: dict, sid: str, value) -> dict:
    """The table with sid set to value (or removed when value is falsy), moved last, and only the last SESSIONS kept."""
    rest = {k: v for k, v in table.items() if k != sid}
    return dict(list((rest | ({sid: value} if value else {})).items())[-SESSIONS:])


def ask(text: str) -> dict:
    return {"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "ask",
                                   "permissionDecisionReason": text}}


def reply(ev: dict) -> dict | None:
    given = ev.get("tool_input")
    ev = {**ev, "tool_input": given if isinstance(given, dict) else {}}
    ev = kit.as_bash(ev)
    top, sid = kit.root(ev), str(ev.get("session_id") or "")
    state = kit.load(top, STATE)
    state = state if isinstance(state, dict) else {}
    allowed, seen = state.get("ok") or {}, state.get("seen") or {}
    if ev.get("hook_event_name") == "UserPromptSubmit":
        on = bool(OK.search(kit.prompt(ev)))
        if on != bool(allowed.get(sid)):
            allowed = recent(allowed, sid, on)
            kit.save(top, STATE, {"ok": allowed, "seen": seen})
        return kit.context("UserPromptSubmit", "[cut.ask] The owner allowed cuts, test changes and the rest for this "
                           "turn only.") if on else None
    if allowed.get(sid):
        return None
    gone = why_wipe(ev, top) if ev.get("tool_name") == "Bash" else ""
    if gone:
        return ask(f"{ALARM} [cut.ask] THROWN-AWAY WORK {ALARM} This command {gone} and cannot be undone. Allow only if "
                   "you asked for exactly this; deny and commit or stash first. `cut: ok` in your next prompt skips "
                   "this for that turn.")
    theirs = others_stash(ev, top) if ev.get("tool_name") == "Bash" and "stash" in kit.command(ev) else ""
    if theirs:
        return ask(f"{ALARM} [cut.ask] ANOTHER BRANCH'S STASH {ALARM} This brings back work that was stashed on the branch {theirs}, "
                   "not this one. It may be another session's. Allow only if you want it here; `git stash list` shows them all. "
                   "`cut: ok` in your next prompt skips this for that turn.")
    why, key = why_shell(ev, top) if ev.get("tool_name") == "Bash" else why_edit(ev, top)
    if not why:
        return None
    mine = seen.get(sid) if isinstance(seen.get(sid), list) else []
    if key in mine and os.environ.get("GHM_CUT_SECOND", "").lower() == "refuse":
        return kit.deny(f"{ALARM} [cut.ask] REFUSED AGAIN: BIG CUT OR WEAKER TEST {ALARM} {why}. In this workspace a "
                        "click cannot allow it. Keep what was there, or ask the owner to type a line starting "
                        "`cut: ok` in their next prompt; tell them in one line what goes and why.")
    if key in mine:
        return ask(f"{ALARM} [cut.ask] BIG CUT OR WEAKER TEST, SECOND TRY {ALARM} {why}. The session was refused "
                   "once and tried again. Allow only if you asked for exactly this; deny and the session keeps what "
                   "was there. `cut: ok` in your next prompt skips this for that turn.")
    seen = recent(seen, sid, (mine + [key])[-50:])
    kit.save(top, STATE, {"ok": allowed, "seen": seen})
    return kit.deny(f"{ALARM} [cut.ask] REFUSED: BIG CUT OR WEAKER TEST {ALARM} {why}. That is the owner's call, not "
                    "a reading of the request. Keep what was there and make the smallest edit that does what was "
                    "asked. If it truly must go, tell the owner in one line what goes and why, then try once more: "
                    "the second try goes to the owner's permission prompt.")


def selftest() -> int:
    os.environ.pop("GHM_CUT_SECOND", None)   # the workspace's own setting must not change what is proven
    top, bad = kit.sandbox(), []
    big = "".join(f"line {i}\n" for i in range(60))
    (top / "big.py").write_text(big, encoding="utf-8")
    (top / "tests").mkdir()
    test = "def test_a():\n    assert 1 == 1\n    assert 2 == 2\n\ndef test_b():\n    assert True is True\n"
    (top / "tests" / "test_x.py").write_text(test, encoding="utf-8")
    kit.git(top, "add", ".")
    kit.git(top, "commit", "-q", "--no-verify", "-m", "two")

    def tool(name: str, sid: str = "s1", **given) -> dict | None:
        return reply({"cwd": str(top), "session_id": sid, "hook_event_name": "PreToolUse",
                      "tool_name": name, "tool_input": given})

    def decision(got) -> str:
        return (got or {}).get("hookSpecificOutput", {}).get("permissionDecision", "")

    def asked(got) -> bool:
        return decision(got) in ("ask", "deny")

    def say(text: str, sid: str = "s1") -> dict | None:
        return reply({"cwd": str(top), "session_id": sid, "hook_event_name": "UserPromptSubmit", "prompt": text})

    tf, bf = str(top / "tests" / "test_x.py"), str(top / "big.py")
    bad += ["small edit asked"] * (tool("Edit", file_path=bf, old_string="line 3\nline 4\n", new_string="line 3\n")
                                   is not None)
    bad += ["new file asked"] * (tool("Write", file_path=str(top / "new.py"), content="x = 1\n") is not None)
    bad += ["same-size rewrite asked"] * (tool("Write", file_path=bf, content=big) is not None)
    first = tool("Edit", file_path=bf, old_string=big, new_string="x\n")
    bad += ["first try not refused"] * (decision(first) != "deny" or "REFUSED" not in str(first))
    cutw = tool("Write", file_path=bf, content="x = 1\n")
    bad += ["second try not asked"] * (decision(cutw) != "ask" or "SECOND TRY" not in str(cutw))
    bad += ["other session skipped its refusal"] * (decision(tool("Write", file_path=bf, content="x\n", sid="s3"))
                                                    != "deny")
    bad += ["warning lacks alarm, counts or way out"] * (ALARM not in str(cutw) or "60 lines to 1" not in str(cutw)
                                                         or "cut: ok" not in str(cutw))
    multi = [{"old_string": "".join(f"line {i}\n" for i in range(1, 30)), "new_string": ""},
             {"old_string": "".join(f"line {i}\n" for i in range(30, 50)), "new_string": ""}]
    bad += ["big MultiEdit not asked"] * (not asked(tool("MultiEdit", file_path=bf, edits=multi)))
    skip = tool("Edit", file_path=tf, old_string="def test_a():", new_string="@pytest.mark.skip\ndef test_a():")
    bad += ["added skip not asked"] * (not asked(skip) or "skip" not in str(skip))
    bad += ["dropped assert not asked"] * (not asked(tool("Edit", file_path=tf, old_string="    assert 2 == 2\n",
                                                          new_string="")))
    bad += ["dropped test not asked"] * (not asked(tool("Edit", file_path=tf, new_string="",
                                                        old_string="def test_b():\n    assert True is True\n")))
    bad += ["added assert asked"] * (tool("Edit", file_path=tf, old_string="    assert 2 == 2\n",
                                          new_string="    assert 2 == 2\n    assert 3 == 3\n") is not None)
    for n, (a, b) in enumerate((("x == 5", "x"), ("f(1) == 5, 'm'", "f(1) is not None"), ("len(x) == 3", "len(x) >= 3"), ("x > 5", "x"))):
        soft = tool("Edit", sid=f"soft{n}", file_path=tf, old_string=f"    assert {a}\n", new_string=f"    assert {b}\n")
        bad += [f"`assert {a}` loosened to `assert {b}` not refused"] * (decision(soft) != "deny" or "loosens" not in str(soft))
    for a, b in (("x == 5", "x == 6"), ("x", "x == 5"), ("x is None", "y"), ("x >= 5", "x == 5"), ("x == 5", "x == 5  # why")):
        bad += [f"`assert {a}` changed to `assert {b}` asked"] * (
            tool("Edit", sid="hard", file_path=tf, old_string=f"    assert {a}\n", new_string=f"    assert {b}\n") is not None)
    redir = tool("Bash", sid="r1", command="printf '%s' '{}' > big.py")
    bad += ["a redirect over a big file not refused"] * (decision(redir) != "deny" or "60 lines to 1" not in str(redir))
    bad += ["a tee over a big file not refused"] * (decision(tool("Bash", sid="r2", command="echo x | tee big.py")) != "deny")
    bad += ["an append (>>, tee -a) refused"] * (tool("Bash", sid="r3", command="echo x >> big.py; echo y | tee -a big.py") is not None)
    bad += ["a redirect to a new or small file refused"] * (tool("Bash", sid="r3", command="echo x > new.txt; echo y > big.py.bak") is not None)
    full = "cat > big.py <<'EOF'\n" + big + "EOF"
    bad += ["a heredoc keeping the lines refused"] * (tool("Bash", sid="r3", command=full) is not None)
    bad += ["a Write then a redirect is not the second try"] * (decision(tool("Bash", sid="s3", command="printf x > big.py")) != "ask")
    bad += ["rm of tracked test not refused"] * (decision(tool("Bash", command="ls && rm tests/test_x.py")) != "deny")
    bad += ["rm retry not asked"] * (decision(tool("Bash", command="rm -f tests/test_x.py")) != "ask")
    bad += ["git rm of tracked test not asked"] * (not asked(tool("Bash", command="git rm -q tests/test_x.py")))
    other = tool("Bash", command="rm big.py")
    bad += ["rm of tracked file not refused"] * (decision(other) != "deny" or "test file" in str(other))
    (top / "app.py").write_text("def f():\n    return g()\n", encoding="utf-8")
    kit.git(top, "add", "app.py")
    kit.git(top, "commit", "-q", "--no-verify", "-m", "app")
    af = str(top / "app.py")
    bad += ["except: pass not refused"] * (decision(tool("Edit", file_path=af, old_string="    return g()\n",
        new_string="    try:\n        return g()\n    except Exception:\n        pass\n")) != "deny")
    for code, stopped in (("E402", 0), ("E731", 0), ("E402,F401", 0), ("E402  the path is set above", 0), ("E722", 1), ("BLE001", 1), ("E402,S105", 1), ("F821", 1)):
        bad += [f"noqa: {code}: {'passed' if stopped else 'refused'}"] * (bool(SILENCE.search(f"x = 1  # noqa: {code}")) != bool(stopped))
    bad += ["noqa not refused"] * (decision(tool("Edit", file_path=bf, old_string="line 7\n",
                                                 new_string="line 7  # noqa\n")) != "deny")
    bad += ["plain code edit spoke"] * (tool("Edit", file_path=af, old_string="return g()",
                                             new_string="return g() + 1") is not None)
    bad += ["clean checkout spoke"] * (tool("Bash", command="git checkout -- app.py") is not None)
    (top / "app.py").write_text("def f():\n    return 2\n", encoding="utf-8")
    bad += ["checkout of edits not refused"] * (decision(tool("Bash", command="git checkout -- app.py")) != "deny")
    bad += ["restore of edits not asked"] * (decision(tool("Bash", command="git restore app.py")) != "ask")
    bad += ["restore --staged spoke"] * (tool("Bash", command="git restore --staged app.py") is not None)
    bad += [f"passed: {c}" for c in ("git restore --staged --worktree app.py", "git restore -SW app.py", "git reset --merge", "git switch -f main", "git switch --discard-changes main",
                                     "git checkout -f main", "git -c core.hooksPath=/dev/null commit -m x",
                                     "git -ccore.hookspath= push origin feat") if not asked(tool("Bash", command=c, sid=c))]
    bad += [f"refused: {c}" for c in ("git switch main", "git switch -c feat", "git checkout -bfix", "git switch -cfix", "git -c user.name=a commit -m x", "git restore -S app.py",
                                      "git commit -m core.hooksPath=x") if tool("Bash", command=c, sid=c) is not None]
    bad += ["branch checkout spoke"] * (tool("Bash", command="git checkout -b work") is not None)
    bad += ["--no-verify not refused"] * (decision(tool("Bash", command="git commit -m x --no-verify")) != "deny")
    bad += ["commit -n not asked"] * (decision(tool("Bash", command="git commit -qn -m y")) != "ask")
    bad += ["abbreviated --no-verify or reset --hard, checkout without -- not caught"] * any(decision(tool("Bash", command=c, sid="ab")) not in ("deny", "ask") for c in (
        "git commit -m x --no-verif", "git push --no-veri", "git reset --har", "git checkout app.py"))
    bad += ["plain checkout, reset --soft or push refused"] * any(tool("Bash", command=c, sid="ab2") is not None for c in (
        "git checkout main", "git reset --soft HEAD~1", "git push origin feature", "git commit -m 'no-verify docs'"))
    (top / "myhooks").mkdir()
    bad += ["-c core.hooksPath that switches the hooks off not refused"] * any(decision(tool("Bash", command=c, sid=f"hp{n}")) != "deny" for n, c in enumerate((
        "git -c core.hooksPath=/dev/null commit -m x", "git -C . -c core.hookspath= push", "git -c core.hooksPath=myhooks commit -m x")))
    bad += ["plain commit spoke"] * (tool("Bash", command="git commit -m 'no -n here'") is not None)
    bad += ["rm of untracked test asked"] * (tool("Bash", command="rm tests/test_new.py") is not None)
    bad += ["plain prompt spoke"] * (say("fix the bug") is not None)
    bad += ["cut: ok not confirmed"] * ("this turn only" not in str(say("cut: ok, delete it")))
    bad += ["allowed cut asked"] * (tool("Write", file_path=bf, content="x\n") is not None)
    bad += ["allow leaked to another session"] * (not asked(tool("Write", file_path=bf, content="x\n", sid="s2")))
    say("next thing")
    bad += ["allow outlived its turn"] * (not asked(tool("Write", file_path=bf, content="x\n")))
    os.environ["GHM_CUT_SECOND"] = "refuse"
    strict = tool("Write", file_path=bf, content="x\n")
    os.environ.pop("GHM_CUT_SECOND")
    bad += ["GHM_CUT_SECOND=refuse still asked a click"] * (decision(strict) != "deny" or "AGAIN" not in str(strict))
    (top / "app.py").write_text("x = 3\n", encoding="utf-8")
    bad += ["git checkout -- . not refused"] * (decision(tool("Bash", command="git checkout -- .", sid="t1")) != "deny")
    bad += ["git -C not refused"] * (decision(tool("Bash", command=f"git -C {shlex.quote(str(top))} restore app.py", sid="t2")) != "deny")
    bad += ["backslash path missed"] * (decision(tool("Bash", command="rm tests\\test_x.py", sid="t3")) != "deny")
    bad += ["sudo/xargs wrapper missed"] * (decision(tool("Bash", command="echo x | xargs rm tests/test_x.py",
                                                         sid="t4")) != "deny" or
                                            decision(tool("Bash", command="sudo rm big.py", sid="t4")) != "deny")
    bad += ["push -n (dry run) spoke"] * (tool("Bash", command="git push -n origin main", sid="t5") is not None)
    bad += ["odd tool_input crashed"] * any(reply({"cwd": str(top), "session_id": "t6", "hook_event_name": "PreToolUse",
                                                   "tool_name": t, "tool_input": x}) is not None
                                            for t in ("Write", "Bash") for x in ("str", ["x"], None, 5))
    (top / "notes.md").write_text("# notes\n", encoding="utf-8")
    bad += ["silence in a doc refused"] * (tool("Edit", file_path=str(top / "notes.md"), old_string="# notes\n",
                                                 new_string="# notes\nrun `make || true`\n", sid="t7") is not None)
    nest = top / "test" / "proj"
    nest.mkdir(parents=True)
    for args in (("init", "-q"), ("config", "user.email", "t@t"), ("config", "user.name", "t")):
        kit.git(nest, *args)
    (nest / "main.py").write_text("assert ok\n", encoding="utf-8")
    bad += ["checkout inside test/ made every file a test"] * (reply({"cwd": str(nest), "session_id": "t8",
        "hook_event_name": "PreToolUse", "tool_name": "Edit", "tool_input": {"file_path": str(nest / "main.py"),
        "old_string": "assert ok\n", "new_string": ""}}) is not None)
    bad += ["quoted cut: ok mid-line allowed"] * (say("he wrote cut: ok once", sid="t9") is not None)
    for n in range(SESSIONS + 5):
        tool("Write", file_path=bf, content="z\n", sid=f"many{n}")
    for c in ("rm -rf .", "rm -rf ./", "rm -rf \".\"", "rm -rf /*", "rm -rf $HOME/", "rm --recursive --force .",
              "rm -rf -- .", "rm -R .", "rm -r -f ~", "git reset --hard HEAD~3", "git -C /x reset --hard",
              "git clean -fdx", "git -C /x clean -fd", "git clean --force -d", "git clean -xf", "git checkout -f .",
              "git restore .", 'rm -rf "$PWD"', "rm -rf $(pwd)", "rm -rf ${PWD}/",
              "find . | xargs rm -rf", "find . -type f -print0 | xargs -0 rm", "find . -delete", "find . -type f -exec rm {} +", "find ~ -exec /bin/rm -f {} ;", "find -delete",
              f"cd .. && rm -rf {shlex.quote(top.name)}", f"rm -rf {shlex.quote(str(top))}",
              f"cd {shlex.quote(str(top.parent))} && rm -rf ./{shlex.quote(top.name)}/"):
        bad += [f"wipe not asked: {c}"] * (decision(tool("Bash", command=c, sid="w1")) != "ask")
    for c in ("rm -rf build/tmp", "cd build && rm -rf *.o", "git checkout main",
              "git branch -d old", "git stash pop", "git clean -n", "git clean -nd", "git reset --soft HEAD~1",
              "echo rm -rf .", "git reset HEAD file.py", "git restore --staged .", "find . -name '*.pyc' -delete",
              "find build -delete", "find . -type d -empty -delete", "cd .. && rm -rf other-folder",
              f"rm -rf {shlex.quote(str(top / 'build'))}", "cd $SOMEWHERE && rm -rf x", "find . -type f -exec grep x {} +",
              "find . -name '*.pyc' | xargs rm", "find . | grep pyc | xargs rm", "find . | xargs grep rm", "find build | xargs rm -rf"):
        bad += [f"innocent wipe asked: {c}"] * (tool("Bash", command=c, sid="w2") is not None)
    was, top = top, kit.sandbox()                          # tool() reads top: a checkout with nothing unsaved in it
    (top / "big.py").write_text(big, encoding="utf-8")
    (top / "tests").mkdir()
    (top / "tests" / "test_x.py").write_text(test, encoding="utf-8")
    (top / ".gitignore").write_text("build/\n", encoding="utf-8")
    bf = str(top / "big.py")
    kit.git(top, "add", "-A")
    kit.git(top, "commit", "-q", "--no-verify", "-m", "all")
    (top / "small.py").write_text("x = 1\n", encoding="utf-8")
    kit.git(top, "add", "small.py")
    kit.git(top, "commit", "-q", "--no-verify", "-m", "small")
    kit.git(top, "branch", "same")
    (top / "build").mkdir(exist_ok=True)
    (top / "build" / "x.o").write_text("x", encoding="utf-8")
    for c in ("rm small.py", "cd build && rm -rf *", "git rm small.py", "git reset --hard", "git reset --hard HEAD", "git branch -D same", "git clean -fd", "git checkout -f .",
              "git restore .", "git reset --hard same"):       # nothing is lost: all of it is in git or built again
        bad += [f"refused though nothing is lost: {c}"] * (tool("Bash", command=c, sid="n1") is not None)
    bad += ["a forced switch that loses nothing refused"] * (tool("Bash", command="git switch -f same", sid="n1") is not None)
    (top / "draft.txt").write_text("mine\n", encoding="utf-8")      # not in git: a forced switch may write over it
    bad += [f"not caught with an untracked file in the way: {c}" for c in ("git switch -f same", "git checkout -f same") if not asked(tool("Bash", command=c, sid="n1"))]
    (top / "draft.txt").unlink()
    bad += ["one named rule silenced on a line refused"] * (tool("Edit", file_path=bf, old_string="line 7\n", new_string="line 7  # noqa: E501\n", sid="n2") is not None)
    kit.git(top, "checkout", "-q", "-b", "old")
    kit.git(top, "commit", "-q", "--no-verify", "--allow-empty", "-m", "only here")
    kit.git(top, "checkout", "-q", "-")
    (top / "small.py").write_text("x = 2\n", encoding="utf-8")
    kit.git(top, "stash")
    (top / "small.py").write_text("x = 3\n", encoding="utf-8")
    (top / "draft.txt").write_text("mine\n", encoding="utf-8")
    bad += ["an edited small file's rm not refused"] * (not asked(tool("Bash", command="rm small.py", sid="n3")))
    for c in ("git reset --hard", "Remove-Item -Recurse -Force .", "git clean -fd", "git checkout -f .", "git stash clear", "Remove-Item tests/test_x.py", "git commit --no-verify -m x"):
        bad += [f"PowerShell: not caught: {c}"] * (not asked(tool("PowerShell", command=c, sid="n4")))
    for c in ("Remove-Item -Recurse -Force build", "git status", "Remove-Item x.tmp"):
        bad += [f"PowerShell: refused: {c}"] * (tool("PowerShell", command=c, sid="n5") is not None)
    top = was
    shelf = kit.sandbox()
    (shelf / "a.txt").write_text("one\n", encoding="utf-8")
    for args in (("config", "user.email", "t@t"), ("config", "user.name", "t"), ("add", "."), ("commit", "-qm", "a"), ("checkout", "-qb", "mine")):
        kit.git(shelf, *args)
    pop = lambda c: decision(reply({"cwd": str(shelf), "session_id": "w3", "hook_event_name": "PreToolUse", "tool_name": "Bash", "tool_input": {"command": c}}))  # noqa: E731
    for text in ("two\n", "three\n"):
        (shelf / "a.txt").write_text(text, encoding="utf-8")
        kit.git(shelf, "stash", "push", "-q", "-m", text.strip())
        kit.git(shelf, "checkout", "-qB", "theirs" if text == "two\n" else "mine")
    # stash@{0} was made on theirs, stash@{1} on mine; mine is checked out
    bad += [f"another branch's stash not asked: {c}" for c in ("git stash pop", "git stash apply", "git stash pop stash@{0}", "cd . && git stash pop --index") if pop(c) != "ask"]
    bad += [f"own stash asked: {c}" for c in ("git stash pop stash@{1}", "git stash apply 1", "git stash list", "git stash") if pop(c) == "ask"]
    bad += ["state not pruned"] * (len(kit.load(top, STATE).get("seen", {})) > SESSIONS)
    return kit.report("CUT.ASK", bad)


if __name__ == "__main__":
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else kit.run(reply)
