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
                    with `git -c core.hooksPath=...`, `HUSKY=0` or `GIT_CONFIG_*` naming core.hooksPath; a `git config`
                    that empties, unsets or sends core.hooksPath to /dev/null
Git's own options before the command (`git -C <dir>`, `git -c x=y`) are skipped. A test file is judged by its path
inside the checkout, so a checkout that itself sits in a folder named test/ does not make every file a test.
Also wiped work (2026-12-26, each was let through): an `rm -r` of the checkout's `.git`, by name or by a glob the shell opens
to it (`.*`, `.git/*`); a brace list is opened first (`rm -rf {.,x}`); `$(git rev-parse --show-toplevel)` is the whole tree;
`git branch --delete --force`, `-d -f` and `-Dq` are `-D`. A find's filter counts only when it stands before the delete, and at
the project folder (also `"$PWD"`, `$CLAUDE_PROJECT_DIR`, `~`, `/`) one behind `!` or `-not` does not count: it keeps what it
names and deletes the rest; neither does `-maxdepth` before an `-exec rm -r`. Not wiped work: a `git clean` with `-n` or
`--dry-run` before any `--` or `--end-of-options` and no `--no-dry-run` (it only lists). Not a deleted file: `git rm --cached`
without `-f` or `--no-cached` (the file stays on disk, and git itself refuses when staged text would be in no file). Still not seen:
targets that come from a pipe other than a find's (`ls | xargs rm -rf`), a part of `.git` (`rm -rf .git/objects`), a find with `-o` or `\\( \\)`,
and a brace list that would make more than 16 words of one word (it is read unopened).
When git's answer is not taken (2026-12-26, each lost work unasked): the line runs something before the wipe that is no reader
(`git stash && git stash drop`, `git add -A && git reset --hard`, `pushd`), or says where git works (`GIT_DIR=`, `env -C`,
`--git-dir`, `-c x=y`; `git -C <dir>` alone is followed); a `cd` that does not open the line may not be taken (`(cd x); git
reset --hard`), so every folder the line stood in must lose nothing; a clean with a flag other than -f -d -x -X -e (`-q` prints
no answer); two branches deleted together that sit on one commit, or more than eight; a reset to a commit that tracks a file untracked here; a
forced `-B` or `-C`. A folder named like build output in which git tracks files is source (this repo's workshop/build/).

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
from fnmatch import fnmatchcase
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
ENDS = ("--", "--end-of-options")       # where git stops reading flags: a -n or --cached behind either is a file's name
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
            rest = rest[2:] if rest[0] in ("-C", "-c", "--git-dir", "--work-tree", "--namespace") else rest[1:]     # `--git-dir x` made x the verb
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


# Hooks can be switched off with no flag on the git command (block-no-verify in ECC, MIT, refuses the GIT_CONFIG_* form).
ENV_OFF = re.compile(r"(?i)^(?:\$env:)?(?:HUSKY=0|GIT_CONFIG_KEY_\d+=core\.hookspath|GIT_CONFIG_PARAMETERS=.*core\.hookspath.*)$")
PS_OFF = re.compile(r"""(?im)(?:^|[;{]\s*)(\$env:(?:HUSKY\s*=\s*["']?0\b|GIT_CONFIG_\w+\s*=\s*["'][^"'\n]*core\.hookspath))""")
NOWHERE = {"", "/dev/null", "nul"}


def env_off(text: str, depth: int = 0) -> str:
    """The assignment in the line that turns git hooks off for a command, or "". Only a word that stands where the shell
    reads an assignment counts: `echo 'HUSKY=0'` and a commit message that names it are text."""
    if not re.search(r"(?i)husky|git_config", text):        # every other line costs one search
        return ""
    for line in kit.heredocs(text)[0].splitlines():
        lex = shlex.shlex(line, posix=True, punctuation_chars=True)
        lex.whitespace_split = True
        try:
            got = list(lex)
        except ValueError:
            continue
        starts = True
        for i, word in enumerate(got):
            if starts and ENV_OFF.match(word):
                return word
            if depth < 3 and i and re.fullmatch(r"-[a-z]*c", got[i - 1]) and (inner := env_off(word, depth + 1)):
                return inner
            starts = bool(re.fullmatch(r"[;&|()]+", word)) or starts and (word in ("export", "env") or bool(re.match(r"\w+=|-", word)))
    return ""


def unhooked(argv: list) -> bool:
    """`git config core.hooksPath /dev/null` (or empty, or --unset): every later commit skips the repo's hooks."""
    at = next((i for i, a in enumerate(argv) if a.lower() == "core.hookspath"), 0)
    if argv[:2] != ["git", "config"] or not at:
        return False
    return any(a in ("unset", "--unset", "--unset-all") for a in argv[2:at]) or argv[at + 1:at + 2] != [] and argv[at + 1].lower() in NOWHERE


def readings(ev: dict) -> list:
    """The command's simple commands read as the shell reads them, and again with backslashes as path separators
    when it holds any (a Windows path typed into Git Bash: rm tests\\test_x.py)."""
    text = kit.command(ev)
    return [kit.commands(text)] + ([kit.commands(text, slashes=True)] if "\\" in text else [])


def why_shell(ev: dict, top: Path) -> tuple[str, str]:
    """What a shell command deletes, throws away or skips, said plainly, and a key for it; ("", "") when none."""
    found, keys, into = [], [], ""
    ps = PS_OFF.search(ev.get("powershell") or "")          # as_bash drops $env: lines, so the line as typed is read
    off = ps.group(1) if ps else env_off(kit.command(ev))
    if off and any(words(a)[:2] in (["git", "commit"], ["git", "push"]) for reading in readings(ev) for a in reading):
        found.append(f"`{off}` switches off the checks this repo runs before a commit or push")
        keys.append("noverify|env")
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
        emptied = argv[2:] if argv[:2] == ["cp", "/dev/null"] else files[1:] if argv[0] == "truncate" and any(
            a in ("-s0", "--size=0") or a == "-s" and argv[i + 1:i + 2] == ["0"] for i, a in enumerate(argv)) else []
        emptied = [a for a in emptied if tracked(top, into + a) and (changed(top, into + a) or size(top, [into + a]) >= cut_lines())]
        if emptied:
            found.append(f"it empties the tracked file(s) {', '.join(emptied)}")
            keys.append("empty|" + "|".join(sorted(emptied)))
        if argv[:2] == ["git", "rm"] or argv[0] in ("rm", "unlink"):
            index_only = argv[0] == "git" and "--cached" in argv[:next((i for i, a in enumerate(argv) if a in ENDS), None)] and not any(    # the file stays on disk
                a.startswith(("--f", "--no-c")) or a[:1] == "-" and a[1:2] != "-" and "f" in a for a in argv)    # not with -f, -rf, --force: staged text that was then written over is in no file (git refuses without it); --no-cached takes it back
            gone = [] if index_only else [a for a in files[2 if argv[0] == "git" else 1:] if tracked(top, a)]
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
        elif unhooked(argv):
            found.append("`git config` points core.hooksPath away, so later commits skip the checks this repo runs")
            keys.append("noverify|config")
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
    "~", ".", "..", "$HOME", "${HOME}", "$PWD", "${PWD}", "$(pwd)", "`pwd`", "$CLAUDE_PROJECT_DIR", "${CLAUDE_PROJECT_DIR}",
    "$(git rev-parse --show-toplevel)")}                   # the reader hands backticks over as $( ) too
FIXED = {w for w in WHOLE if w[0] in "/~$" and "pwd" not in w.lower()}     # the same tree wherever the line stands: /, ~, the project
STANDS = re.compile(r"^(?:\$PWD|\$\{PWD\}|\$\(pwd\))(?=/|$)")              # where the line stands: the folder `cd` is followed to
NARROW = {"-name", "-iname", "-path", "-ipath", "-wholename", "-regex", "-iregex", "-newer", "-mtime", "-mmin",
          "-atime", "-amin", "-ctime", "-cmin", "-empty", "-size", "-user", "-group", "-perm", "-maxdepth", "-links"}
ERASERS = {"rm", "shred", "unlink"}
BRACES = re.compile(r"(?<!\$)\{([^{},]*,[^{}]*)\}")       # no comma before the first comma: the search never walks back over a long word


def opened(word: str, room: int = 16) -> list:
    """The words the shell makes of a brace list: `{.,x}` is `.` and `x`, `src/{a,b}` is `src/a` and `src/b`. One word makes
    16 words at most: a list that would make more stays shut, so a long line costs its length and no more (with 4,096 words
    to a word, a 200 KB line of brace words took the hook 20 s to 70 s, and past ten seconds it is dropped unheard)."""
    found = BRACES.search(word) if "{" in word else None
    parts = found.group(1).split(",") if found else []
    if not parts or len(parts) > room:
        return [word]
    return [w for part in parts for w in opened(word[:found.start()] + part + word[found.end():], room // len(parts))]


def swept(argv: list, strict: bool = False) -> str:
    """The folder a `find` deletes from (-delete, -exec rm) when no name, path or age filter narrows it, else "". find works
    left to right, so a filter after the delete comes too late (`find . -delete -name '*.pyc'` deletes all). strict=True, for
    a folder known to be a whole tree: a filter behind `!` or `-not` does not count (it keeps what it names and deletes the
    rest), and neither does -maxdepth before an `rm -r` that folders reach (each folder it is handed goes whole)."""
    if argv[:1] != ["find"]:
        return ""
    kill = next((i for i, a in enumerate(argv) if a == "-delete" or a in ("-exec", "-execdir", "-ok", "-okdir")
                 and argv[i + 1:i + 2] and argv[i + 1].rsplit("/", 1)[-1] in ERASERS), 0)
    run = argv[kill + 1:argv.index("+", kill) if "+" in argv[kill:] else None] if kill and argv[kill] != "-delete" else []
    folders = all(("d" in argv[i + 1]) != (argv[i - 1] in ("!", "-not")) for i, a in enumerate(argv[:kill - 1]) if a == "-type")
    deep = strict and folders and run[:1] and run[0].rsplit("/", 1)[-1] == "rm" and deep_rm(["rm", *run[1:]])   # -exec rm -rf {} +
    kept = [a for i, a in enumerate(argv[:kill]) if a in NARROW and not (strict and (argv[i - 1] in ("!", "-not") or deep and a == "-maxdepth"))]
    return "" if not kill or kept else argv[1] if argv[1:2] and not argv[1].startswith(("-", "(", "!")) else "."


def lists(rest: list) -> bool:
    """A `git clean` that only lists what it would remove (-n, --dry-run), so -f beside it deletes nothing. Words after `--`
    or `--end-of-options` are paths (`git clean -fd -- . -n` deletes). Letters after an e in a bundle and the word after -e or
    --exclude (git takes --e and --excl too) are a pattern, no flag; --no-dry-run takes the -n back, wherever it stands: git
    reads it as a flag behind a `--` that is -e's pattern (`-n -e -- --no-dry-run -f`) and behind `-efe`."""
    ends = next((i for i, a in enumerate(rest) if a in ENDS), len(rest))
    flags = [a for i, a in enumerate(rest[:ends]) if a.startswith("-") and not (i and re.fullmatch(r"-\w*e|--e[xclude]*", rest[i - 1]))]
    return not any(a.startswith("--no-d") for a in rest) and ("--dry-run" in flags or any(
        "n" in a[1:].split("e")[0] for a in flags if not a.startswith("--")))


def wiped(argv: list) -> str:
    """What one simple command wipes for good, said plainly; "" when it is not such a command."""
    if not argv:
        return ""
    if any(w in WHOLE for w in deep_rm(argv)):
        return "deletes a whole tree"
    if swept(argv) in WHOLE or swept(argv, strict=True) in FIXED:       # find . -delete, find ~ -exec rm {} +: no name or age filter before the delete
        return "deletes every file under a whole tree"
    if argv[:1] != ["git"] or len(argv) < 2:
        return ""
    verb, rest = argv[1], argv[2:]
    short = [a for a in rest if a.startswith("-") and not a.startswith("--")]
    if verb == "reset" and any(len(a) > 3 and ("--hard".startswith(a) or "--merge".startswith(a)) for a in rest):
        return "throws away uncommitted work"
    if verb == "clean" and ("--force" in rest or any("f" in a for a in short)) and not lists(rest):
        return "deletes untracked files"
    if verb in ("checkout", "switch") and ({"--force", "--discard-changes"} & set(rest) or any(re.match(r"-[a-zA-Z]*?f", re.split("[bBcC]", a)[0]) for a in short)):
        return "throws away every edit"
    if verb == "restore" and "." in rest and not unstages(rest):
        return "throws away every unstaged edit"
    if verb == "stash" and rest[:1] in (["clear"], ["drop"]):
        return "deletes stashed work"
    if verb in ("filter-branch", "filter-repo") and not {"--help", "-h", "--analyze", "--dry-run"} & set(rest):     # 2027-01-01: gstack's incident S21 was let through
        return "rewrites every commit it reaches"
    letters = "".join(a[1:] for a in short)                 # -D is --delete --force, and git takes -d -f, -df and -Dq as well
    if verb == "branch" and ("D" in letters or ("d" in letters or any(len(a) > 2 and "--delete".startswith(a) for a in rest))
                             and ("f" in letters or any(len(a) > 5 and "--force".startswith(a) for a in rest))):
        return "deletes a branch that may hold unmerged work"
    return ""


REMADE = re.compile(r"(^|/)(build|dist|out|target|node_modules|__pycache__|\.?venv|\.next|\.nuxt|\.cache|\.turbo|\.gradle|coverage|htmlcov|"
                    r"\.\w+_cache|[^/]*\.egg-info)(?=/|$)|\.(pyc|pyo|o|obj|class|log|tmp)$", re.I)      # a build makes these again
PROBED = re.compile(r"--|-[fdxX]+|--force|-[fdxX]*e.*|--exclude(=.*)?")     # the words of a clean that leave `git clean -n` a dry run that prints its lines
MANY = 8                                                                    # branches one -D may name and still be asked about: git is asked twice a name, 100 names took the hook 15 s
LITERAL = {"GIT_LITERAL_PATHSPECS": "1"}                                    # a path git printed is a name, not a pattern


def remade(at: Path, paths: list) -> bool:
    """Every path is build output: a compiled file by its ending, or under a folder named like build output (REMADE) in which
    git tracks nothing but dot files (.gitkeep). A folder that holds tracked files is source whatever its name: GithubMaster
    keeps its own tools in workshop/build/, and a new file there passed a `git clean -fd` unasked until 2026-12-26."""
    found = {x: list(REMADE.finditer(x)) for x in paths}
    spots = {x: [x[:m.end(2)] for m in found[x] if m.group(2)] for x in paths}
    named = sorted({s for x in paths for s in spots[x]})
    held = [t for t in kit.git(at, "ls-files", "-z", "--", *named, given=LITERAL).split("\0") if t and not t.rsplit("/", 1)[-1].startswith(".")] if named else []
    return all(any(m.group(3) for m in found[x]) or any(not any(t.startswith(s + "/") for t in held) for s in spots[x]) for x in paths)


def spared(argv: list, at: Path | None) -> bool:
    """The git command would wipe nothing here that is not kept: asked of git itself, in the folder it would run in. A folder
    that is not known, or any answer that is not plain, is no. Git is handed words of the judged command only where they
    cannot change what the question does: `git clean -n --no-dry-run -f` asked that way was the clean itself, and with -q
    the answer was empty and read as "nothing to remove"."""
    if at is None or argv[:1] != ["git"] or not kit.git(at, "rev-parse", "--git-dir").strip():
        return False
    verb, rest = argv[1], argv[2:]
    if verb == "clean":
        ends = next((i for i, a in enumerate(rest) if a == "--" and not (i and re.fullmatch(r"-[fdxX]*e|--exclude", rest[i - 1]))), len(rest))   # `-e --`: a pattern, no end of flags
        if not all(PROBED.fullmatch(a) for a in rest[:ends] if a.startswith("-")):          # -q, -i, --no-dry-run, an abbreviation
            return False
        left = [x[len("Would remove "):] for x in kit.git(at, "clean", "-n", *rest, given={"LC_ALL": "C"}).splitlines() if x.startswith("Would remove ")]
        return remade(at, left)
    if verb == "branch":
        names = [a for a in rest if not a.startswith("-")]
        tips = kit.git(at, "for-each-ref", "--format=%(objectname)", *[f"refs/heads/{n}" for n in names]).split()   # two names on one commit each hold the other
        return 0 < len(names) <= MANY and "-r" not in rest and len(set(tips)) == len(names) and all(kit.kept_elsewhere(at, n) for n in names)
    if verb == "stash":
        return not kit.git(at, "stash", "list").strip()
    if verb in ("reset", "checkout", "switch", "restore"):       # a forced move to another branch writes over an untracked file in its way
        if verb in ("checkout", "switch") and any(re.match(r"-[a-zA-Z]*[BC]|--force-c", a) for a in rest):
            return False                                         # -B, -C: the branch is made again where HEAD is, its own commits on no branch
        moves = verb in ("checkout", "switch") and "." not in rest
        if kit.git(at, "status", "--porcelain", "--untracked-files=" + ("normal" if moves else "no")).strip():       # said in full: status.showUntrackedFiles may hide them
            return False
        aim = next((a for a in rest if not a.startswith("-")), "") if verb == "reset" else ""
        if not aim:
            return True
        loose = [x for x in kit.git(at, "ls-files", "-z", "--others", "--exclude-standard", "--full-name", ":/").split("\0") if x]   # a reset to a commit that tracks one of them writes over it
        if len(loose) > 200 or loose and kit.git(at, "ls-tree", "-r", "--name-only", "--full-tree", aim, "--", *loose, given=LITERAL).strip():
            return False
        here = kit.git(at, "rev-parse", "--abbrev-ref", "HEAD").strip()      # commits left behind must be on another ref
        ahead = kit.git(at, "rev-list", "--count", f"{aim}..HEAD").strip()
        return ahead == "0" or ahead.isdigit() and kit.kept_elsewhere(at, here)
    return False


IDLE = {"cd", "echo", "printf", "ls", "pwd", "true", "set", "test", "["}
AWAY = re.compile(r"\bGIT_[A-Z_]+=|\s--chdir\b|\benv\s[^;&|\n]{0,80}?-C\b")     # GIT_DIR=x git ..., env -C dir git ...: git works somewhere the reader does not show
LEADS = re.compile(r"\s*cd\s+[^;&|()<>\n]+(?:&&|;|\n)")


def idle(argv: list) -> bool:
    """A command that changes nothing git is asked about: after `git stash`, `git add -A`, `pushd` or a script, what git
    says before the line runs is not what the wipe behind them meets. A fetch may still prune the remote ref that held a branch."""
    return not argv or argv[0] in IDLE or argv[0] == "git" and argv[1:2] in (["status"], ["log"], ["diff"], ["show"], ["fetch"], ["rev-parse"])


def passed(argv: list, at: Path) -> bool:
    """spared(), for a folder the line may only have stood in: a `cd` in ( ), in a pipe or behind a test need not hold when the
    wipe runs. No repository there is as good: git would do nothing."""
    return not at.is_dir() or not kit.git(at, "rev-parse", "--git-dir").strip() or spared(argv, at)


def deep_rm(argv: list) -> list:
    """The targets of an `rm -r`, or [] when argv is no recursive rm."""
    flags = [a for a in argv[1:] if a.startswith("-") and a != "--"]
    deep = argv[:1] == ["rm"] and any(a in ("--recursive", "-R") or (a[1:2] != "-" and "r" in a[1:].lower()) for a in flags)
    return [w for a in argv[1:] if not a.startswith("-") for w in opened(a) if w or not a] if deep else []      # {a,} is `a` alone, as in the shell


def why_wipe(ev: dict, top: Path | None = None) -> str:
    """What the command wipes for good. Follows `cd` through the command, so `cd .. && rm -rf proj` that deletes the
    project folder itself (or a folder that holds it) is seen; a folder beside it is not."""
    line = kit.command(ev)
    for reading in readings(ev):
        here = Path(str(ev.get("cwd") or top or ".")).expanduser()
        fed = []
        written = bool(kit.shell_writes(line) or AWAY.search(line))    # the line changes files first, or says where git works: what git says now, here, is not what it will wipe
        stood, busy = [here], False                     # the folders the line may stand in (five or more: not asked); a command before this one that is no reader
        for n, argv in enumerate(reading):              # through ( ), eval, bash -c, pipes into a shell...
            raw = argv[argv.index("git"):] if "git" in argv[:4] else []
            argv = words(argv)
            own = raw[1:len(raw) - len(argv) + 1] if argv[:1] == ["git"] else []        # git's own options before the verb, as written: words() dropped them
            bare = argv[:1] and argv[0] in ERASERS and all(a.startswith("-") for a in argv[1:])     # xargs rm: what find lists
            piped = [*fed, "-delete"] if bare and fed[:1] == ["find"] else []                       # the find it is fed from, read as one that deletes
            said, stirred, busy = wiped(argv) or wiped(piped), busy, busy or not idle(argv)
            fed = argv
            if said and argv[:1] == ["rm"] and here is not None and top is not None and {a for a in argv[1:] if not a.startswith("-")} == {"*"} \
                    and here.resolve().is_relative_to(Path(top).resolve()) and REMADE.search(inside(top, here) + "/"):
                continue                                # cd build && rm -rf *
            if said:                                    # `git -C <dir>` alone is followed; --git-dir, --work-tree, -c x=y: the answer here is not the command's
                known = len(stood) < 5 and None not in stood and (not own or len(own) == 2 and own[0] == "-C" and "$" not in own[1])
                spots = [h / os.path.expanduser(own[1]) if own else h for h in (*stood, here)] if known else []
                try:                                    # a folder that cannot be read is not known, so the wipe is asked about: a raise left the whole line unjudged
                    at, by = spots[-1] if spots and spots[-1].is_dir() else None, {s.resolve() for s in spots[:-1]} - {s.resolve() for s in spots[-1:]}
                except (OSError, RuntimeError, ValueError):     # a link that loops (Python 3.11 and 3.12 raise), a name of 300 letters (3.13 raises too)
                    return said
                if written or stirred or not spared(argv, at) or not all(passed(argv, s) for s in by):
                    return said
                busy = any(a == "-" or not a.startswith("-") and a not in (".", "HEAD") for a in argv[2:])     # spared, and it names no branch or commit (`-` is the branch before): all is as it was
                continue
            if argv[:1] == ["cd"]:
                to = argv[1] if len(argv) > 1 else "~"
                try:
                    here = None if here is None or "$" in to or "`" in to else (here / os.path.expanduser(to)).resolve()   # ~nobody stays a name, as in the shell: Path.expanduser raises
                except (OSError, RuntimeError, ValueError):     # `cd` to a link that loops: where the line stands is not known
                    here = None
                stood = [here] if not n and LEADS.match(line) else stood if here in stood or len(stood) > 4 else stood + [here]     # only a `cd` that opens the line is surely taken
            elif top is not None and here is not None:
                start = swept(argv, strict=True) or swept(piped, strict=True)   # find . ! -name keep.txt -delete, or the same piped into xargs rm
                names = deep_rm(argv) + [start] * bool(start)
                root = Path(top).resolve() if names else None                   # only an rm -r or a find that deletes pays for it
                chain = {root, *root.parents} if names else set()               # the project folder and every folder that holds it
                for gone in names:
                    gone = STANDS.sub(".", gone)                                # "$PWD/.git", find "$PWD" ! -name keep.txt -delete
                    if "$" in gone or "`" in gone:
                        continue
                    whole = here / os.path.expanduser(re.sub(r"/\*$", "", gone))    # .git/* is all of .git; ~*.tmp, ~nobody stay names (a raise left the line unjudged)
                    if whole.name[:1] == "." and len(whole.name) < 64 and fnmatchcase(".git", whole.name.lower().replace("[^", "[!")) \
                            and whole.parent.resolve() == root and (root / ".git").exists():    # by name, or by a short glob the shell opens to it: .*, .g*, .[^.]*
                        return "deletes the repository's history (.git)"
                    if "*" in gone or ".." not in whole.parts and not os.path.exists(whole):
                        continue                # a name that is not there holds no project: one look, where resolve() walks every part (`nothere/..` is resolved as before)
                    if whole.resolve() in chain:
                        return ("deletes every file under the project folder" + " (a filter behind `!` or `-not` only says which to keep)" * bool({"!", "-not"} & set(piped or argv))
                                if start else "deletes the project folder itself, or a folder that holds it")
    return ""


def others_stash(ev: dict, top: Path) -> str:
    """The branch a `git stash pop` or `apply` brings work back from, when it is not the branch checked out: every worktree
    and session of a repository shares one stash list, so the newest entry may be someone else's half-done work."""
    for argv in [words(a) for reading in readings(ev) for a in reading]:
        if argv[:2] != ["git", "stash"] or argv[2:3] not in (["pop"], ["apply"]):
            continue
        which = next((m.group(1) for a in argv[3:] if (m := re.fullmatch(r"(?:stash@\{)?(\d{1,6})\}?", a))), "0")     # int() raises past 4,300 digits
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
    typed = kit.command(ev) if ev.get("tool_name") == "PowerShell" else ""
    ev = {**kit.as_bash(ev), "powershell": typed}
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
    bad += [f"emptied unasked: {c}" for i, c in enumerate(("truncate -s 0 big.py", "truncate --size=0 big.py", "cp /dev/null big.py"))
            if not asked(tool("Bash", f"e{i}", command=c))]
    bad += [f"asked: {c}" for i, c in enumerate(("truncate -s 10M disk.img", "cp /dev/null new.log", "truncate -s 0 new.log"))
            if asked(tool("Bash", f"f{i}", command=c))]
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
    # 2026-12-26, the cross run: each wipe in the first list was let through (the first three cleans: each only looks like a
    # dry run), and the first five harmless lines were stopped; the rest of them are the everyday lines next to the new stops
    kit.git(top, "checkout", "-q", "-b", "old")
    kit.git(top, "commit", "-q", "--no-verify", "--allow-empty", "-m", "only on old")
    kit.git(top, "checkout", "-q", "-")
    (top / "draft.md").write_text("mine\n", encoding="utf-8")       # not in git: each clean below would delete it
    for c in ("rm -rf .git", "rm -rf ./.git/", "rm -rf .git/*", "rm -rf .*", "rm -rf {build,.git}", f"cd .. && rm -rf {shlex.quote(top.name)}/.git",
              "find .git -delete", "git branch --delete --force old", "git branch -d -f old", "git branch -df old", "git branch -Dq old",
              "rm -rf $(git rev-parse --show-toplevel)", 'rm -rf "`git rev-parse --show-toplevel`"/', "rm -rf {.,x}", "find . -delete -name '*.pyc'",
              "find . ! -name keep.txt -delete", "find . -type f -not -path './tests/*' -exec rm {} +",
              "git clean -f -e -n", "git clean -n --no-dry-run -f", "git clean -fdenode_modules",
              # the review of that change: two more cleans that only look like a dry run, and spellings it still let through
              "git clean -fd -- . -n", "git clean -f --excl -n", "rm -rf .[^.]*", "git branch --d -f old", "git branch --del --forc old",
              "find . -mindepth 1 -maxdepth 1 ! -name keep.txt -exec rm -rf {} +", 'find "$PWD" ! -name keep.txt -delete',
              "find $CLAUDE_PROJECT_DIR -type f ! -name '*.md' -exec rm {} +", 'find "$(git rev-parse --show-toplevel)" -not -name keep.txt -delete',
              'rm -rf "$PWD/.git"',
              # the second review, on the joined master: git was asked with the line's own words and said nothing (-q), or was not asked where the line works
              "git clean -fdq", "git clean -q -f", "git clean -fd --quiet", "git clean -f -e -- -q", "git --git-dir .git --work-tree . clean -fd",
              # the last reading: behind --end-of-options a -n is a file's name, and a --no-dry-run counts wherever git may read it
              "git clean -fd --end-of-options -n .", "git clean -n -e -- --no-dry-run -f"):
        bad += [f"wipe not asked: {c}"] * (decision(tool("Bash", command=c, sid="x1")) != "ask")
    bad += [f"a clean that deletes read as one that only lists: git clean {c}" for c in ("-f --end-of-options --dry-run .", "-n -efe --no-dry-run -f") if lists(c.split())]
    bad += ["a clean that only lists, with its paths behind --end-of-options, not read as one"] * (not lists("-fdn --end-of-options .".split()))
    for c in ("git clean -fdn", "git clean -n -fd", "git clean -fd --dry-run", "git rm -r --cached .", "git rm --cached big.py",
              "rm -rf vendor/lib/.git", "rm -f .git/index.lock", "rm -rf .git/rebase-merge", "rm -rf .github .gitignore .pytest_cache", "rm -rf {build,dist}",
              "rm -rf src/{a,b}", "cd tests && rm -rf .*", "cd tests && find . ! -name .gitkeep -delete", "find . -name '*.pyc' ! -path './venv/*' -delete",
              "find . -newer big.py ! -name '*.py' -delete", "git branch -d old", "git branch --delete old",
              "git clean -fd -n -- .", "git clean -f -- -n", "rm -rf {build,}", "rm -rf {,dist}", "rm -rf tmp/.[^.]*", "git branch --d old", 'rm -rf "$PWD/build"',
              'cd tests && find "$PWD" ! -name .gitkeep -delete', "find . -maxdepth 1 -name '*.log' -exec rm -rf {} +",
              "find build -mindepth 1 -maxdepth 1 -exec rm -rf {} +", "find \"$CLAUDE_PROJECT_DIR\" -name '*.pyc' ! -path '*/venv/*' -delete"):
        bad += [f"harmless line stopped: {c}"] * (tool("Bash", command=c, sid="x2") is not None)
    bad += ["a file named after -- was read as --cached"] * (not asked(tool("Bash", command="git rm -- --cached big.py", sid="x3")))
    bad += [f"a `git rm` that takes the file, or staged text, read as one of the index only: {c}" for c in (
        "git rm --ignore-unmatch --end-of-options --cached tests/test_x.py", "git rm --cached --no-cached tests/test_x.py", "git rm -rf --cached .",
        "git rm --cached --forc app.py") if not asked(tool("Bash", command=c, sid="x3"))]        # app.py is edited: with -f, text staged and then written over is in no file
    try:                                        # ~*.tmp and ~nobody0 name no user: the raise left what came after them unjudged
        lost = asked(tool("Bash", command="rm -rf ~*.tmp ~nobody0/x tests/test_x.py", sid="x4")) and asked(tool("Bash", command="cd ~nobody0; git reset --hard", sid="x4")) \
            and asked(tool("Bash", command="git -C ~nobody0 reset --hard", sid="x4")) and asked(tool("Bash", command="git stash pop " + "9" * 5000 + "; rm tests/test_x.py", sid="x6"))
    except (RuntimeError, ValueError):          # and int() raises on a stash number of 5,000 digits
        lost = False
    bad += ["a ~word that names no user, or a number too long to read, left the line unjudged"] * (not lost)
    try:                                        # a link to itself: Python 3.11 and 3.12 raise on it. Where the system allows none (Windows), the name is not there: asked too
        os.symlink("loop", top / "loop")
    except OSError:
        pass
    try:                                        # and a folder name of 300 letters: Python 3.13 raises on it too
        lost = all(asked(tool("Bash", command=c, sid="x7")) for c in ("git -C loop stash drop; git reset --hard", "cd loop; git reset --hard", "git -C " + "a" * 300 + " stash drop; git reset --hard"))
    except (OSError, RuntimeError, ValueError):
        lost = False
    (top / "loop").unlink(missing_ok=True)
    bad += ["a link that loops, or a folder name too long, left the wipe behind it unjudged"] * (not lost)
    bad += ["one brace word made more than 16 words (4,096 each: 20 s on a 200 KB line)"] * (len(opened("x" + "{a,b}" * 12)) > 16)
    bad += ["a brace list was opened wrongly"] * (opened("x{a,b}") != ["xa", "xb"] or opened("{a,b}/{c,d}") != ["a/c", "a/d", "b/c", "b/d"]
                                                  or len(opened("{" + ",".join("abcdefghijklmnop") + "}")) != 16 or opened("${a,b}") != ["${a,b}"])
    bad += ["an unfiltered find was said to hold a filter behind `!`"] * ("behind" in str(tool("Bash", command=f"cd .. && find {shlex.quote(top.name)} -delete", sid="x5")))
    for n in range(SESSIONS + 5):
        tool("Write", file_path=bf, content="z\n", sid=f"many{n}")
    for c in ("rm -rf .", "rm -rf ./", "rm -rf \".\"", "rm -rf /*", "rm -rf $HOME/", "rm --recursive --force .",
              "rm -rf -- .", "rm -R .", "rm -r -f ~", "git reset --hard HEAD~3", "git -C /x reset --hard",
              "git clean -fdx", "git -C /x clean -fd", "git clean --force -d", "git clean -xf", "git checkout -f .",
              "git filter-branch --tree-filter 'rm -rf x' -- --all", "git filter-repo --path secret --invert-paths",
              "git restore .", 'rm -rf "$PWD"', "rm -rf $(pwd)", "rm -rf ${PWD}/",
              "find . | xargs rm -rf", "find . -type f -print0 | xargs -0 rm", "find . -delete", "find . -type f -exec rm {} +", "find ~ -exec /bin/rm -f {} ;", "find -delete",
              # a find piped into xargs rm is held to the rules of one that deletes by itself: the project folder by
              # path, .git, a filter behind `!` (each passed until 2026-12-31, while its -delete twin was asked about)
              "find . ! -name keep.txt | xargs rm -rf", "find . -not -name keep.txt -print0 | xargs -0 rm -f", "find .git | xargs rm -rf",
              f"find {shlex.quote(str(top))} | xargs rm -rf", f"cd .. && find {shlex.quote(top.name)} | xargs rm -rf",
              'find "$PWD" ! -name keep.txt | xargs rm',
              f"cd .. && rm -rf {shlex.quote(top.name)}", f"rm -rf {shlex.quote(str(top))}",
              f"cd {shlex.quote(str(top.parent))} && rm -rf ./{shlex.quote(top.name)}/"):
        bad += [f"wipe not asked: {c}"] * (decision(tool("Bash", command=c, sid="w1")) != "ask")
    for c in ("rm -rf build/tmp", "cd build && rm -rf *.o", "git checkout main",
              "git branch -d old", "git stash pop", "git clean -n", "git clean -nd", "git filter-repo --analyze", "git reset --soft HEAD~1",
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
    (top / "target").mkdir()
    (top / "target" / "tool.py").write_text("x = 1\n", encoding="utf-8")     # source in a folder named like build output (here: workshop/build/)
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
              "git restore .", "git reset --hard same", "git status && git reset --hard", "cd tests && git clean -fd", "git reset --hard && git clean -fd", "git fetch -q; git reset --hard HEAD"):       # nothing is lost: all of it is in git or built again
        bad += [f"refused though nothing is lost: {c}"] * (tool("Bash", command=c, sid="n1") is not None)
    for c in ("git stash && git stash drop", "git stash -u; git stash clear", "git add -A && git reset --hard", "git stash pop; git reset --hard", "pushd . >/dev/null && git reset --hard",
              "git --git-dir=.git --work-tree=. reset --hard", "GIT_DIR=.git git clean -fd", "env --chdir=. git reset --hard", "git -c core.excludesFile=/dev/null clean -fd"):
        bad += [f"spared, though the line makes the work first or says where git works: {c}"] * (not asked(tool("Bash", command=c, sid="n1")))
    (top / "target" / "new_piece.py").write_text("mine\n", encoding="utf-8")
    bad += ["a new file beside tracked source taken for build output: git clean -fd"] * (not asked(tool("Bash", command="git clean -fd", sid="n1")))
    (top / "target" / "new_piece.py").unlink()
    (top / "dist").mkdir()
    (top / "dist" / "x.whl").write_text("x", encoding="utf-8")
    bad += ["a clean of a folder of build output with nothing tracked in it refused"] * (tool("Bash", command="git clean -fd", sid="n1") is not None)
    (top / "dist" / "x.whl").unlink()
    (top / "dist").rmdir()
    bad += ["a forced switch that loses nothing refused"] * (tool("Bash", command="git switch -f same", sid="n1") is not None)
    bad += ["a wipe behind a forced switch to the branch before (`-`) judged as if it ran on this branch"] * (not asked(tool("Bash", command="git switch -f - && git reset --hard HEAD~1", sid="n1")))
    (top / "draft.txt").write_text("mine\n", encoding="utf-8")      # not in git: a forced switch may write over it
    for args in (("add", "draft.txt"), ("commit", "-q", "--no-verify", "-m", "draft"), ("branch", "drafts"), ("reset", "-q", "HEAD~1"), ("config", "status.showUntrackedFiles", "no")):
        kit.git(top, *args)                                         # drafts tracks a draft.txt; here it is untracked again, and status is set not to show it
    bad += [f"not caught with an untracked file in the way: {c}" for c in ("git switch -f same", "git checkout -f same", "git reset --hard drafts") if not asked(tool("Bash", command=c, sid="n1"))]
    bad += ["a reset to a commit that tracks none of the untracked files refused"] * (tool("Bash", command="git reset --hard same", sid="n1") is not None)
    (top / "draft.txt").unlink()
    bad += ["one named rule silenced on a line refused"] * (tool("Edit", file_path=bf, old_string="line 7\n", new_string="line 7  # noqa: E501\n", sid="n2") is not None)
    kit.git(top, "checkout", "-q", "-b", "old")
    kit.git(top, "commit", "-q", "--no-verify", "--allow-empty", "-m", "only here")
    kit.git(top, "checkout", "-q", "-")
    kit.git(top, "branch", "old-copy", "old")
    bad += ["refused: -D of a branch whose commit another branch holds"] * (tool("Bash", command="git branch -D old-copy", sid="n2") is not None)
    bad += [f"not asked, the commit would be on no branch: {c}" for c in ("git branch -D old old-copy", "git checkout -f -B old", "git switch -f -C old") if not asked(tool("Bash", command=c, sid="n2"))]
    kit.git(top, "branch", "base", "HEAD~1")
    bad += ["refused: -D of two merged branches"] * (tool("Bash", command="git branch -D same base", sid="n2") is not None)
    globals()["MANY"] = 1                                           # past MANY names git is not asked: a hook that answers after ten seconds is not heard
    bad += ["more names in one -D than MANY, and git was asked about each"] * (not asked(tool("Bash", command="git branch -D same base", sid="n2")))
    globals()["MANY"] = 8
    (top / "small.py").write_text("x = 2\n", encoding="utf-8")
    kit.git(top, "stash")
    (top / "small.py").write_text("x = 3\n", encoding="utf-8")
    (top / "draft.txt").write_text("mine\n", encoding="utf-8")
    bad += ["an edited small file's rm not refused"] * (not asked(tool("Bash", command="rm small.py", sid="n3")))
    calm = shlex.quote(str(kit.sandbox()))                          # a checkout with nothing to lose, beside this one with an edit and a stash
    bad += [f"git asked in a folder the wipe does not run in: {c}" for c in (f"(cd {calm}); git reset --hard", f"cd {calm} & git reset --hard", f"[ -d nope ] && cd {calm}; git stash clear",
                                                                            f"test -d nope && cd {calm}; git reset --hard") if not asked(tool("Bash", command=c, sid="n3"))]
    bad += ["refused: a wipe in a clean checkout the line's first `cd` goes to"] * (tool("Bash", command=f"cd {calm} && git reset --hard", sid="n3") is not None)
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
    for c in ("HUSKY=0 git commit -m x", "export HUSKY=0 && git commit -m x", "env HUSKY=0 git push",
              "GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0=core.hooksPath GIT_CONFIG_VALUE_0=/dev/null git commit -m x",
              "GIT_CONFIG_PARAMETERS=\"'core.hooksPath=/dev/null'\" git commit -m x", "bash -c 'HUSKY=0 git commit -m x'",
              "git config core.hooksPath /dev/null && git commit -m x", "git config --local core.hooksPath ''",
              "git config --unset core.hooksPath"):
        bad += [f"hooks switched off, not caught: {c}"] * (not asked(tool("Bash", command=c, sid="h" + c)))
    for c in ("git config core.hooksPath .githooks", "git config --get core.hooksPath", "git config core.hooksPath",
              "HUSKY=0 npm ci", "echo 'HUSKY=0 git commit'", "git commit -m 'set HUSKY=0 in CI'", "HUSKY=1 git commit -m x",
              "GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0=user.name GIT_CONFIG_VALUE_0=a git commit -m x"):
        bad += [f"harmless line refused: {c}"] * (tool("Bash", command=c, sid="q" + c) is not None)
    bad += ["PowerShell HUSKY not caught"] * (not asked(tool("PowerShell", command="$env:HUSKY=0; git commit -m x", sid="h-ps")))
    bad += ["state not pruned"] * (len(kit.load(top, STATE).get("seen", {})) > SESSIONS)
    return kit.report("CUT.ASK", bad)


if __name__ == "__main__":
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else kit.run(reply)
