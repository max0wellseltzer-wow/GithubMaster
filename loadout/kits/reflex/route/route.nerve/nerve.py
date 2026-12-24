"""route.nerve: the lace's first layer, native. A small Rust program stands in front of the reflex hook and shows, in about a millisecond, that the hook would do nothing; when it cannot show that, it hands the prompt to the Python hook unchanged.

    UserPromptSubmit hook:  .claude/hooks/lace-nerve            (built per machine by install.py when rustc is there)
                   or:      python -S -B .claude/hooks/nerve.py --hook      (the same answers, no native program)
    python nerve.py compile <repo>      write the table the native program reads (it is also rewritten on every hand-off)
    python nerve.py --selftest          the differential against reflex.py, the fast-path share, the timing
    python nerve.py --soak 5000         the differential alone, with that many events

Why. Max, 2026-12-04: "the neural lace is made at least partially out of lower level code languages if not system
languages because we need close access (we need to hand shake the hardware to actually come anywhere close to our
goals for the neural lace". Measured the same day (cloud container, 40 runs each): the Python reflex hook takes
49.8 ms on a prompt that matches nothing; `python -S -c pass` 9.0 ms; `/bin/true` 1.2 ms. About 40 ms of every prompt
went on finding out there was nothing to do. This layer talks to the operating system directly (a file's size and
time, the tail of a file by seek, the clock, starting a process) and decides before an interpreter starts.
It saves milliseconds, NOT tokens: tokens are saved by what the layers above it decide (route.reflex's answers).
A layer this cheap can later sit on every tool call; that is a later ticket, not this piece.

The one rule (nerve.rs has it line by line). The native program never answers a prompt. It either exits 0 printing
nothing, ONLY when it has shown that reflex.reply would print nothing and change no file, or it runs
`python -S -B nerve.py --hook` with the same bytes and passes the result through. Anything unusual is handed off:
stdin that is not plain ASCII, JSON its strict reader refuses, a folder that is not the one its table was made for,
a `.git` folder it cannot show git will accept (git would then answer from a repo in a folder above), a git folder
that is not where the table's marker places lie (found again on every prompt: `git init --separate-git-dir` moves it
with no byte of the reflex file changed),
a .claude/reflexes.json that differs by one byte from the copy in its table or is not a regular file, no table, a
prompt equal to a phrase,
this session's own idle-toll marker (another session's is not this prompt's business), a transcript path pathlib would rewrite, a transcript whose last assistant row it cannot
read exactly or that is idle and large.
The table (lace-nerve.tab, beside the program, never tracked) is written here in Python, so the allowlist that
decides which rows may fire stays in one place: reflex.py. No table is written (so every prompt is handed off)
when a row's fate depends on more than the bytes of reflexes.json: a refused row, an ls or python row (their
paths can change under them), a file over 64 KB, a checkout whose git folder git cannot name or whose git config
could move it (unsure), or one with a backslash in its path (unfit). Where unfit or unsure gives a reason install.py
builds nothing either, since every prompt would be handed off.
The table's last line is a sum of every byte before it (seal): the program takes no table without it, so one cut
short by a copy or a full disk is "no table" (handed off, and rewritten whole at that hand-off), never a shorter list
of phrases to be silent about.
Three rules keep the proof small, each learned from an attacker's finding (2026-12-04) and each with its own test:
the native reader accepts LESS than json.loads, never more (the selftest fuzzes that through a probe build of the
same source); the reflex file is compared byte for byte; a path is used only when pathlib would not rewrite it.
Not defended: someone who can write in .claude/hooks/ or in the git folder. They can replace the hook itself.
(What the git folder says about WHERE the checkout is, is still read again on every prompt: its HEAD, objects/,
refs/, the `.git` file's line, and the word worktree in config and config.worktree. That is the proof's own ground,
not a defence.)
Not compared: what the interpreter prints by itself when the environment tells it to (PYTHONVERBOSE and the like).
`--selftest` and `--soak` run from this piece's folder in GithubMaster (they need install.py and nerve.rs), not from
an installed .claude/hooks/.

What a workspace gets: nerve.py, reflex.py (from route.reflex) and hookkit.py in .claude/hooks/; the program
.claude/hooks/lace-nerve when rustc is on PATH (a `.claude/hooks/lace-nerve*` line in .gitignore keeps it and its
table untracked: git ignores every new file named so there, and says so in that one line; install REMOVES only the
names it writes itself, lace-nerve, lace-nerve.exe, lace-nerve.tab and the build's lace-nerve-new, each whole);
ONE UserPromptSubmit hook that runs the program when it is there and the Python line when it is not, or when the
shell could not start it (it ends 126 or 127: another machine's build, a folder mounted noexec; the program itself never ends so, an interpreter's 126 or 127 is passed on as 1, and so is its 2, which Claude Code would read as "block this prompt": python ends 2 when nerve.py is gone);
where git does not ignore the program after that line (a person's own `!` line later in .gitignore) nothing is built
and the Python line runs alone (asked of git, `check-ignore`, at install);
the default .claude/reflexes.json when missing. It is wired INSTEAD of route.reflex: install refuses, before writing,
where route.reflex's own hook is wired.

Cost every session: 0 bytes at start. One process per prompt: the program alone when it is silent, the program and
the Python hook when it hands off.
Measured (selftest, this container, 2026-12-04): see the last lines `python nerve.py --selftest` prints; the numbers
are this machine's and are printed, never asserted beyond "native is faster". No bench row: it changes no token.
Where it runs natively: Linux and macOS (the repo's CI runs this selftest on both; macOS passed 2026-12-04).
NOT on Windows: there the installer builds nothing, removes what a clone carried under the program's names and wires
the same line, which then runs the Python hook alone (unproven() says why: the program reads paths the POSIX way and
handed every prompt off on its first Windows run, 215 ms against the Python hook's 130). The selftest says so in
capitals and runs only the wiring promises there; _python_only runs that same pass on every machine.

Standard library only. The helpers: loadout/kits/hookkit.py; the hook it guards: route.reflex's reflex.py.
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path, PurePosixPath, PureWindowsPath

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)]
if not (HERE / "hookkit.py").is_file() and HERE.parent.name != ".claude":      # beside decides; in GithubMaster the kit's folder and the reflex's, after the standard library
    sys.path += [str(p) for p in HERE.parents if p.name == "kits"][:1] + [str(HERE.parent / "route.reflex")]
import hookkit as kit  # noqa: E402
reflex = kit.part("reflex", __name__ == "__main__" and sys.argv[1:2] == ["--hook"])   # gone or damaged, as a hook: silence and a logged line

TAB = "lace-nerve.tab"
PROGRAM = "lace-nerve" + (".exe" if os.name == "nt" else "")
NEW = "lace-nerve-new" + (".exe" if os.name == "nt" else "")       # what rustc writes, before it is moved to PROGRAM
PROGRAMS = ("lace-nerve", "lace-nerve.exe")       # the names the wired line could run: `[ -f lace-nerve ]` is true in Git Bash
                                                  # on Windows when lace-nerve.exe is there, and it then runs that file
IGNORE = ".claude/hooks/lace-nerve*"
# The wired line. -f: a folder passes -x. R: 126 and 127 are what a shell gives for a program it could not START (the
# wrong machine's build, a folder mounted noexec, a loader that is missing); nothing has read the event then, so the
# Python hook reads it. Without this such a program lost every phrase and every toll in silence (attack round 10).
# The program itself ends 0 or with the Python hook's own code, never with those two.
_PY = 'python -S -B "$CLAUDE_PROJECT_DIR/.claude/hooks/nerve.py" --hook'
LINE = ('N="$CLAUDE_PROJECT_DIR/.claude/hooks/lace-nerve"; R=126; if [ -f "$N" ] && [ -x "$N" ]; then "$N"; R=$?; fi; '
        'if [ "$R" -eq 126 ] || [ "$R" -eq 127 ]; then ' + _PY + '; else exit "$R"; fi')
OLD_LINES = tuple('N="$CLAUDE_PROJECT_DIR/.claude/hooks/lace-nerve"; if ' + test + '; then "$N"; else ' + _PY + "; fi"
                  for test in ('[ -x "$N" ]', '[ -f "$N" ] && [ -x "$N" ]'))     # every earlier spelling of LINE, whole: install.py rewrites these, nothing else


# ---------------------------------------------------------------- the table the native program reads



def table_text(top: Path) -> str | None:
    """The table for the checkout `top`, or None when silence could not be proven from it: see the docstring's list."""
    read = lambda: reflex.table_bytes(top)[0]      # noqa: E731   bounded, a regular file only: the reflex's own reader
    before = read()
    good, refused = reflex.load_table(top)
    home, fallback = kit.home(top), top / ".claude"
    markers = [home / reflex.MARKER, fallback / reflex.MARKER]
    if read() != before or refused or unsure(top):
        return None                # changed while read; a refusal (a file too big or not regular is one) is a stderr line
                                   # on every prompt; git cannot name its folder, or names another one as the checkout
    if any(row["run"][0] != "git" for row in good):
        return None                # an ls or python row is judged against files that can change without this file changing
    if any(c in str(x) for x in (top, *markers) for c in "\t\n\r") or str(Path(str(top))) != str(top) or unfit(top):
        return None
    phrases = sorted({x for row in good for x in row["say"] if x and x.isascii()} | set(reflex.SHORTCUTS))   # an ASCII prompt never
                                                                         # equals another; the built-in list is answered too
    return seal("\n".join(["lace-nerve 4", f"top\t{top}"] + [f"marker\t{m}" for m in dict.fromkeys(markers)]
                          + ["table\tabsent" if before is None else f"table\thex\t{before.hex()}"] + [f"phrase\t{x}" for x in phrases]) + "\n")


def seal(body: str) -> str:
    """`body` with the table's last line: `end`, a tab, and a sum of every byte before it (FNV-1a, 64 bits; nerve.rs
    fnv). The program takes no table without it: one cut short after its `table` line by a copy, a restore or a full
    disk still parsed, its phrases gone, and the program was then silent on a phrase with nothing left to hand off
    and so nothing to rewrite the table (attack round 6). A sum, not a signature: a person who writes in
    .claude/hooks/ writes the sum too."""
    total = 0xcbf29ce484222325
    for byte in body.encode("utf-8"):
        total = ((total ^ byte) * 0x100000001b3) & 0xFFFFFFFFFFFFFFFF
    return body + f"end\t{total:016x}\n"


def unfit(top: Path) -> str:
    """Why the native program could never be silent in the checkout `top`; "" where it can be. nerve.rs hands a path
    with a backslash in it to Python (plain_path: pathlib and the system read it two ways on Windows), and it hands
    every event that holds a byte outside ASCII to Python (decide: Python decodes by the machine's setting), which is
    every event of a checkout whose own path holds one, since the event names its cwd. In a folder named either way
    every prompt would cost the program AND Python. There no table is written and install.py builds nothing: the same
    hook runs as Python alone."""
    if "\\" in str(top):
        return "a backslash in the checkout's path, which the native program hands to Python every time"
    if not str(top).isascii():
        return "a letter outside ASCII in the checkout's path, which the native program hands to Python every time"
    if any(c in str(top) for c in "\t\n\r"):
        return "a tab or a line end in the checkout's path, which no line of the table can hold"
    return ""


MAX_GIT_CONFIG = 64 * 1024         # bytes of a git config file that are read; nerve.rs MAX_GIT_CONFIG


def unsure(top: Path) -> str:
    """Why git's side of the proof cannot be made for the checkout `top` as its git folder stands NOW; "" where it can.
    The program is silent about the table of `top`, so it must be sure hookkit.root gives `top`:
    - git names its own folder for it (not the .claude fallback: no repository, or one git stops on);
    - git names `top` itself as the checkout (not a folder above it, not another one);
    - neither `config` nor `config.worktree` in that git folder holds the word worktree. core.worktree there makes
      `git rev-parse --show-toplevel` name ANOTHER folder, whose reflexes.json Python then reads (attack round 8:
      set after the table was written, the program stayed silent on a phrase only that other table held). Measured
      with git 2.43: the same key given by -c, by ~/.gitconfig or by an included file does not move it. The common
      config of a linked worktree does not either, until extensions.worktreeConfig is true there: then
      core.worktree in the main repository's config moves every linked worktree (asked of git with twelve places
      for the key, 2026-12-05; attack round 17). So where the git folder holds a `commondir`, the folder it names is
      read by the same rule (common_folder). The rule is stricter than git's: the word where a key of that name
      could stand (sets_worktree), a file over MAX_GIT_CONFIG bytes, one that is no regular file, or a commondir
      that is not one readable line, and there is no table. nerve.rs (config_keeps_top, key_named_worktree) reads
      the same files again on every prompt.
    install.py builds nothing where this gives a reason: every prompt would cost the program AND Python."""
    home = kit.home(top)
    if home == Path(top) / ".claude":
        return "git names no folder of its own for this checkout (no repository here, or one git stops on)"
    try:
        if not os.path.samefile(kit.root({"cwd": str(top)}), top):
            return "git names another folder as the checkout (this one is inside a repository, or core.worktree is set)"
    except OSError:
        return "git names a folder that cannot be compared with this checkout"
    common = common_folder(home)
    if common is None:
        return "the git folder's commondir is not one readable line: whose config git reads for this checkout is not known"
    for folder, name in [(folder, name) for folder in (home, common) if folder for name in ("config", "config.worktree")]:
        why = f"the git folder's {name} may set a key named worktree, is over {MAX_GIT_CONFIG:,} bytes or is no regular file: it may move the checkout"
        path = folder / name
        try:
            if not os.path.lexists(path):
                continue
            if not path.is_file():
                return why
            with open(path, "rb") as fh:
                data = fh.read(MAX_GIT_CONFIG + 1)
        except OSError:
            return why
        if len(data) > MAX_GIT_CONFIG or sets_worktree(data):
            return why
    return ""


def common_folder(home: Path):
    """The folder a git folder's `commondir` file names; "" where it has no such file (a plain repository is its own
    common folder); None where the file cannot be read as git reads it: a regular file of at most 4,096 bytes, one
    line, every LF and CR at its end dropped, the rest a path from the git folder. nerve.rs commondir_names is the
    same rule, and both are run on the same cases."""
    path = home / "commondir"
    try:
        if not os.path.lexists(path):
            return ""
        if not path.is_file():
            return None
        with open(path, "rb") as fh:
            line = fh.read(4097)
    except OSError:
        return None
    if len(line) > 4096:
        return None
    line = line.rstrip(b"\r\n")
    if not line or b"\n" in line or b"\r" in line or b"\0" in line:
        return None
    try:
        return home / line.decode("utf-8")
    except UnicodeDecodeError:
        return None


def sets_worktree(data: bytes) -> bool:
    """True when a git config's bytes may set a key named `worktree`: the word in any letter case, then spaces and
    tabs, then `=`, a line end (LF or CR) or the end of the file: every way git's parser ends a key's name, so it
    takes more than git (no section is looked at, and a comment or a value counts). The word inside a longer one
    (`[branch "worktree-x"]`, a url under `/worktrees/`, `worktreeConfig`) is no key of that name. nerve.rs
    key_named_worktree is the same rule, written the same way; the selftest runs both on the same spellings (law 12:
    floor and floor). One pass: the spaces after one word are walked once (no pattern, so nothing to back up into)."""
    low, at = data.lower(), 0
    while True:
        at = low.find(b"worktree", at)
        if at < 0:
            return False
        nxt = at + 8
        while nxt < len(low) and low[nxt] in b" \t":
            nxt += 1
        if nxt == len(low) or low[nxt] in b"=\n\r":
            return True
        at += 1


def own_hooks(top: Path, dest: Path) -> bool:
    """dest is the checkout's own .claude/hooks folder: with every link resolved it is still top/.claude/hooks. A clone
    can carry `.claude` or `.claude/hooks` as a link that leads out of the repo; nothing is written or removed there."""
    try:
        return dest.is_dir() and dest.resolve() == top.resolve() / ".claude" / "hooks"
    except (OSError, RuntimeError):
        return False


def compile_table(top: Path, dest: Path = HERE) -> bool:
    """Write dest/lace-nerve.tab for `top` when it differs from what is there. False: no table (the program hands off).
    Written to a new file with a random name and moved into place: never through a link someone left there. Where
    dest is not the checkout's own hooks folder (own_hooks) nothing is written and nothing is removed."""
    import tempfile
    TABLE_SAID[0] = ""
    if not own_hooks(top, dest):
        TABLE_SAID[0] = "its .claude/hooks is not this checkout's own folder, so nothing was written or removed there"
        return False
    path, text = dest / TAB, table_text(top)
    try:
        if text is None:
            TABLE_SAID[0] = unfit(top) or unsure(top) or NO_TABLE
            path.unlink(missing_ok=True)
            return False
        data = text.encode("utf-8")        # compared as bytes, and no more of the old file read than the new one holds:
        if kit.state_bytes(path, len(data)) != data:     # a table that is no text is replaced, not a traceback (round 6)
            handle, name = tempfile.mkstemp(dir=dest, prefix="lace-nerve-", suffix=".tmp")
            try:
                with os.fdopen(handle, "wb") as out:
                    out.write(data)
                os.replace(name, path)
            except OSError:
                Path(name).unlink(missing_ok=True)
                raise
    except OSError as err:
        TABLE_SAID[0] = f"the table could not be written ({type(err).__name__})"
        return False
    return True


NO_TABLE = ("its reflexes.json is not one silence can be proven from: a row that is no git row, a row the reflex refuses, "
            "or a file that is too big or no regular file")
NOT_IGNORED = "git does not ignore the built program here (a later line of .gitignore brings it back), and it must never be tracked"
TABLE_SAID = [""]                  # why the last compile_table() gave False
BUILD_SAID = [""]                  # why the last build() gave None: a failed build must not look like "no rustc here"


def unproven() -> str:
    """Why the native program is not built on this system; "" where it is.
    nerve.rs reads a path the POSIX way (what pathlib would rewrite, what a link is, where the git folder sits) and
    was compared with the Python hook, event by event, on Linux and macOS only. On Windows it handed every prompt
    off (its first run there, on a CI machine: 0 of 300 ordinary prompts silent, and 215 ms where the Python hook
    alone took 130), so there the same hook runs as Python alone until the program is taught Windows paths."""
    return "" if os.name == "posix" else ("the native program is proven on Linux and macOS only (it does not read Windows paths yet); "
                                          "here the same hook runs as Python alone")


def build(dest: Path, source: Path | None = None) -> Path | None:
    """Build the native program into dest/ with rustc. None when there is no rustc, no source or the build fails
    (BUILD_SAID[0] then says which, with the compiler's last lines). It is built every time it is asked for: a file
    already at the program's name is no proof this machine built it (a clone can carry one, newer than the source)."""
    rustc, source = shutil.which("rustc"), source or HERE / "nerve.rs"
    BUILD_SAID[0] = unproven() or ("" if rustc and source.is_file() else "no rustc on PATH" if not rustc else f"no {source.name} beside nerve.py")
    if BUILD_SAID[0]:
        return None
    out, new = dest / PROGRAM, dest / NEW
    try:
        done = subprocess.run([rustc, "-O", "-o", str(new), str(source)], capture_output=True, text=True, timeout=600)
        if done.returncode != 0 or not new.is_file():
            BUILD_SAID[0] = "rustc could not build it: " + " | ".join(done.stderr.strip().splitlines()[:6])[:600]
            return None
        new.replace(out)
    except (OSError, subprocess.SubprocessError) as err:
        BUILD_SAID[0] = f"rustc could not be run: {err}"
        return None
    return out


def reply(ev: dict) -> dict | None:
    """What the native program hands off to: the reflex hook itself, then the table brought up to date."""
    answer = reflex.reply(ev)
    try:
        if ev.get("hook_event_name") == "UserPromptSubmit" and (HERE / PROGRAM).is_file():
            compile_table(kit.root(ev))
    except Exception:           # the table is a convenience: without it the program hands every prompt off
        pass
    return answer


# ---------------------------------------------------------------- selftest

def _repo(folder: Path) -> Path:
    folder.mkdir(parents=True)
    for args in (("init", "-q"), ("config", "user.email", "t@t"), ("config", "user.name", "t"), ("config", "commit.gpgsign", "false")):
        kit.git(folder, *args)
    (folder / "README.md").write_text("# t\n", encoding="utf-8")
    (folder / "big.py").write_text("print('ok')\n", encoding="utf-8")
    kit.git(folder, "add", "-A")
    kit.git(folder, "commit", "-q", "--no-verify", "-m", "first")
    (folder / "untracked.txt").write_text("x\n", encoding="utf-8")
    return folder


def _installer():
    import importlib.util
    spec = importlib.util.spec_from_file_location("route_nerve_install", HERE / "install.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _transcripts(folder: Path) -> dict:
    """Transcript files for every toll state the hook can meet, by name."""
    import datetime
    folder.mkdir(parents=True)
    now = datetime.datetime.now(datetime.timezone.utc)
    big, small = {"input_tokens": 10, "cache_read_input_tokens": 200_000}, {"input_tokens": 5, "cache_read_input_tokens": 100_000}

    def row(minutes, usage=None, stamp="Z", role="assistant", **more):
        when = (now - datetime.timedelta(minutes=minutes)).isoformat(timespec="milliseconds")
        out = {"type": role, "message": {"role": role, "content": [], **({"usage": usage} if usage is not None else {})}, **more}
        if stamp == "Z":
            out["timestamp"] = when.replace("+00:00", "Z")
        elif stamp == "+00:00":
            out["timestamp"] = when
        elif stamp == "naive":
            out["timestamp"] = when.replace("+00:00", "")
        elif stamp == "short":
            out["timestamp"] = when.replace("+00:00", "")[:-1] + "Z"      # two digits after the point
        elif stamp == "number":
            out["timestamp"] = 5
        return out

    def dump(rows, ascii_only=True):
        return "".join(json.dumps(r, ensure_ascii=ascii_only) + "\n" for r in rows).encode("utf-8")

    made = {
        "fresh_big": dump([row(1, big)]),
        "idle_big": dump([row(120, big), row(119, None, role="user")]),
        "idle_small": dump([row(300, small)]),
        "idle_exact": dump([row(300, {"input_tokens": 150_000})]),
        "edge_45": dump([row(45, big)]),                  # under the line by 15 minutes: a slow run cannot carry it over (the line
                                                          # itself is met by a transcript stamped just before its event, further down)
        "edge_61": dump([row(61, big)]),
        "future": dump([row(-120, big)]),
        "idle_then_fresh_no_usage": dump([row(120, big), row(1)]),
        "idle_then_sidechain": dump([row(120, big), row(1, big, isSidechain=True)]),
        "idle_then_sidechain_odd": dump([row(120, big), row(1, big, isSidechain="yes")]),
        **{f"idle_sidechain_{n}": dump([row(1, small), row(120, big, isSidechain=value)])     # the idle row is the newest: Python
           for n, value in enumerate((0, 1, "", "no", None, [], [0], {}, {"a": 1}, 0.0, 2.5, False, True))},   # counts it when the mark is falsy
        "escaped_everywhere": dump([row(1, small)]) + dump([row(120, big)]).replace(b"assistant", b"\\u0061ssistant"),
        "escaped_no_type": dump([row(1, small)]) + dump([{k: v for k, v in row(120, big).items() if k != "type"}]).replace(b"assistant", b"assist\\u0061nt"),
        "escaped_not_a_row": dump([row(120, big)]) + b'{"note": "a\\\\b", "message": {"role": "user"}}\n',
        "idle_then_bad_usage": dump([row(120, big), row(1, {"input_tokens": "abc"})]),
        "idle_bad_usage": dump([row(120, {"input_tokens": 200_000, "cache_read_input_tokens": "9"})]),
        "idle_bool_usage": dump([row(120, {"input_tokens": 200_000, "cache_read_input_tokens": True})]),
        "idle_negative_usage": dump([row(120, {"input_tokens": 400_000, "cache_read_input_tokens": -5})]),
        "idle_exponent_usage": dump([row(120, big)]).replace(b"200000", b"2e5"),
        "idle_huge_usage": dump([row(120, {"input_tokens": 10 ** 40})]),
        "idle_then_float_usage": dump([row(120, big), row(1, {"input_tokens": 1.5})]),
        "idle_then_no_stamp": dump([row(120, big), row(1, big, stamp=None)]),
        "idle_then_number_stamp": dump([row(120, big), row(1, big, stamp="number")]),
        "idle_then_naive": dump([row(120, big), row(1, big, stamp="naive")]),
        "idle_then_short": dump([row(120, big), row(1, big, stamp="short")]),
        "plus_form_fresh": dump([row(1, big, stamp="+00:00")]),
        "plus_form_idle": dump([row(120, big, stamp="+00:00")]),
        "u2028": dump([row(120, big)]) + dump([{**row(1, big), "note": "a b"}], ascii_only=False),
        "crlf": dump([row(120, big)]).replace(b"\n", b"\r\n"),
        "bad_utf8": dump([row(120, big)]) + b'{"type": "assistant", "x": "\xff\xfe"}\n',
        "escaped_role": dump([row(120, big)]).replace(b'"role": "assistant"', b'"role": "\\u0061ssistant"'),
        "infinity": dump([row(120, big)]) + b'{"type": "assistant", "timestamp": "2026-01-01T00:00:00Z", "message": {"role": "assistant", "usage": {"input_tokens": Infinity}}}\n',
        "not_json_tail": dump([row(120, big)]) + b"not json at all\n{\"type\": \"assist",
        "list_rows": dump([row(120, small)]) + b"[1, 2]\n\"assistant\"\n5\nnull\n",
        "no_message": dump([row(120, big)]) + b'{"type": "assistant", "role": "assistant"}\n{"message": "assistant"}\n{"message": {"role": 7}}\n',
        "dup_keys": dump([row(120, big)]) + b'{"message": {"role": "user", "role": "assistant", "usage": {"input_tokens": 1}}, "timestamp": "2020-01-01T00:00:00Z"}\n',
        "empty": b"",
        "old_outside_tail": dump([row(120, big)]) + dump([row(1, None, role="user", pad="p" * 1000)] * 300),
        "old_inside_tail": dump([row(1, None, role="user", pad="p" * 1000)] * 300) + dump([row(120, big)]),
        "old_200k_back": dump([row(120, big)]) + dump([row(1, None, role="user", pad="p" * 1000)] * 200),   # inside the tail, far from its end
        "idle_150001": dump([row(120, {"input_tokens": 150_001})]),                                         # one token over the line
        # a newest row Python cannot read (a whole number past its 4300-digit limit; a raw control byte) over an idle one
        "bignum_newest": dump([row(120, big)]) + dump([{**row(1, small), "n": 7}]).replace(b'"n": 7', b'"n": ' + b"9" * 5000),
        "bignum_301": dump([row(120, big)]) + dump([{**row(1, small), "n": 7}]).replace(b'"n": 7', b'"n": ' + b"9" * 301),
        "control_newest": dump([row(120, big)]) + dump([{**row(1, small), "n": "a-b"}]).replace(b"a-b", b"a\x01b"),
        "noise_then_idle": dump([row(120, big)]) + b"plain noise, not a row\n\n{\n",
        # the newest row IS idle and large, and only Python can read it (301 digits; a lone surrogate): never skip to the older, fresh one
        "idle_only_python_reads": dump([row(1, small)]) + dump([{**row(120, big), "n": 7}]).replace(b'"n": 7', b'"n": ' + b"9" * 301),
        "idle_lone_surrogate": dump([row(1, small)]) + dump([{**row(120, big), "n": "a-b"}]).replace(b"a-b", b"\\ud800"),
    }
    paths = {}
    for name, data in made.items():
        (folder / f"{name}.jsonl").write_bytes(data)
        paths[name] = str(folder / f"{name}.jsonl")
    (folder / "a_folder").mkdir()
    paths.update(a_folder=str(folder / "a_folder"), missing=str(folder / "missing.jsonl"), slash=paths["idle_big"] + "/", none="",
                 slash_dot=paths["idle_big"] + "/.", dot_inside=str(folder) + "/./idle_big.jsonl",
                 double_slash=str(folder) + "//idle_big.jsonl", dot_dot=str(folder / "a_folder") + "/../idle_big.jsonl",
                 relative="idle_big.jsonl", backslash=paths["idle_big"] + "\\")
    if hasattr(os, "mkfifo"):
        os.mkfifo(folder / "pipe.jsonl")
        paths["pipe"] = str(folder / "pipe.jsonl")
    return paths


ORDINARY = ["fix the parser", "add a test for the login redirect", "why is the build red", "status of the tests?",
            "please tell me the status", "what changed in the parser?", "refactor billing.py to use decimal", "x", "ok",
            "yes", "continue", "status\nand fix the bug", "which branch should I use", "recent commits look odd",
            "", "   ", "?", "please", "run the selftests and tell me which fail", "a" * 300, "/compact", "  /clear", "/"]
WRAPS = [lambda p: p, lambda p: p + "?", lambda p: p + ".", lambda p: p + "!", lambda p: p + " please",
         lambda p: p + ", please.", lambda p: p + "??", lambda p: p + ";", lambda p: p + "?!", lambda p: p.upper(),
         lambda p: "  " + p + "  ", lambda p: p.replace(" ", "\t"), lambda p: p.replace(" ", " \x1c "),
         lambda p: "\x0b" + p + "\x1f", lambda p: "claude: " + p, lambda p: "Claude:" + p, lambda p: " \t claude: " + p,
         lambda p: p + " please please", lambda p: p + ",please", lambda p: p + " ,please", lambda p: "please " + p,
         lambda p: p + "\n", lambda p: p + "\x00", lambda p: p + "\u0085", lambda p: p + " ", lambda p: " " + p,
         lambda p: p.replace("s", "ѕ", 1), lambda p: p + " é", lambda p: p + " " + "z" * 100_000,
         lambda p: p + " " * 5000 + "x", lambda p: p + "?" * 2000]
# stdin that is not the usual event; {TOP} is the checkout's folder as a JSON string body
ODD = ['', ' ', '\n', 'not json at all', '[1, 2]', '"status"', '5', 'null', '{}', '{"prompt": "status"}',
       '{"hook_event_name": "Stop", "cwd": "{TOP}", "prompt": "status"}',
       '{"hook_event_name": "UserPromptSubmit", "prompt": "status"}',
       '{"hook_event_name": "UserPromptSubmit", "cwd": "{TOP}", "prompt": 5}',
       '{"hook_event_name": "UserPromptSubmit", "cwd": "{TOP}", "prompt": ["status"]}',
       '{"hook_event_name": "UserPromptSubmit", "cwd": "{TOP}", "prompt": null}',
       '{"hook_event_name": "UserPromptSubmit", "cwd": "{TOP}", "prompt": false}',
       '{"hook_event_name": "UserPromptSubmit", "cwd": "{TOP}"}',
       '{"hook_event_name": "UserPromptSubmit", "cwd": "{TOP}", "prompt": "x", "prompt": "status"}',
       '{"hook_event_name": "UserPromptSubmit", "cwd": "{TOP}", "prompt": "status", "prompt": "x"}',
       '{"hook_event_name": "Stop", "hook_event_name": "UserPromptSubmit", "cwd": "{TOP}", "prompt": "status"}',
       '{"hook_event_name": "UserPromptSubmit", "cwd": "{TOP}", "prompt": "\\u0073tatus"}',
       '{"hook_event_name": "UserPromptSubmit", "cwd": "{TOP}", "prompt": "st\\u0061tus\\u003f"}',
       '{"hook_event_name": "UserPromptSubmit", "cwd": "{TOP}", "prompt": "status", "n": NaN}',
       '{"hook_event_name": "UserPromptSubmit", "cwd": "{TOP}", "prompt": "status",}',
       '{"hook_event_name": "UserPromptSubmit", "cwd": "{TOP}", "prompt": "status"} trailing',
       '{"hook_event_name": "UserPromptSubmit", "cwd": "{TOP}", "prompt": "status", "deep": ' + "[" * 100 + "]" * 100 + '}',
       '{"hook_event_name": "UserPromptSubmit", "cwd": "{TOP}", "prompt": "status", "n": 01}',
       '{"hook_event_name": "UserPromptSubmit", "cwd": "{TOP}", "prompt": "status", "s": "\\ud800"}',
       '{"hook_event_name": "UserPromptSubmit", "cwd": "{TOP}/", "prompt": "status"}',
       '{"hook_event_name": "UserPromptSubmit", "cwd": "{TOP}/.claude", "prompt": "status"}',
       '{"hook_event_name": "UserPromptSubmit", "cwd": "{TOP}/.claude", "prompt": "fix the parser"}',
       '{"hook_event_name": "UserPromptSubmit", "cwd": "/", "prompt": "status"}',
       '{"hook_event_name": "UserPromptSubmit", "cwd": 7, "prompt": "status"}',
       '{"hook_event_name": "UserPromptSubmit", "cwd": "{TOP}", "prompt": "fix it", "transcript_path": 5}',
       '{"hook_event_name": "UserPromptSubmit", "cwd": "{TOP}", "prompt": "fix it", "transcript_path": null}',
       '﻿{"hook_event_name": "UserPromptSubmit", "cwd": "{TOP}", "prompt": "status"}',
       '{"hook_event_name": "UserPromptSubmit", "cwd": "{TOP}", "prompt": "statüs"}']


# What the native program decides at its FIRST sight of each toll state whose fate is in the transcript's rows (not in
# how its path is spelled): silent, or handed off and why. The differential shows only that both ways END the same; a
# planted bug that hands off where the program was silent, or gives another reason, changes no output and is caught here.
TOLL_TRACE = {
    "bad_utf8": "defer:row-json", "bignum_301": "defer:row-json", "bignum_newest": "defer:row-json", "control_newest": "defer:row-json",
    "crlf": "defer:idle", "dup_keys": "silent", "edge_45": "silent", "edge_61": "defer:idle", "empty": "silent", "escaped_everywhere": "defer:idle",
    "escaped_no_type": "defer:idle", "escaped_not_a_row": "defer:idle", "escaped_role": "defer:idle", "fresh_big": "silent", "future": "silent",
    "idle_150001": "defer:idle", "idle_bad_usage": "silent", "idle_big": "defer:idle", "idle_bool_usage": "silent", "idle_exact": "silent",
    "idle_exponent_usage": "silent", "idle_huge_usage": "defer:usage", "idle_lone_surrogate": "defer:row-json", "idle_negative_usage": "defer:usage",
    "idle_only_python_reads": "defer:row-json", "idle_sidechain_0": "defer:sidechain-type", "idle_sidechain_1": "defer:sidechain-type",
    "idle_sidechain_10": "defer:sidechain-type", "idle_sidechain_11": "defer:idle", "idle_sidechain_12": "silent",
    "idle_sidechain_2": "defer:sidechain-type", "idle_sidechain_3": "defer:sidechain-type", "idle_sidechain_4": "defer:idle",
    "idle_sidechain_5": "defer:sidechain-type", "idle_sidechain_6": "defer:sidechain-type", "idle_sidechain_7": "defer:sidechain-type",
    "idle_sidechain_8": "defer:sidechain-type", "idle_sidechain_9": "defer:sidechain-type", "idle_small": "silent", "idle_then_bad_usage": "silent",
    "idle_then_float_usage": "silent", "idle_then_fresh_no_usage": "silent", "idle_then_naive": "defer:timestamp", "idle_then_no_stamp": "silent",
    "idle_then_number_stamp": "silent", "idle_then_short": "defer:timestamp", "idle_then_sidechain": "defer:idle",
    "idle_then_sidechain_odd": "defer:sidechain-type", "infinity": "defer:row-json", "list_rows": "silent", "no_message": "defer:idle",
    "noise_then_idle": "defer:idle", "not_json_tail": "defer:idle", "old_200k_back": "defer:idle", "old_inside_tail": "defer:idle",
    "old_outside_tail": "silent", "plus_form_fresh": "silent", "plus_form_idle": "defer:idle", "u2028": "silent",
}


def _events(count: int, paths: dict, phrases: list) -> list:
    """`count` (label, stdin template) pairs from a fixed seed: every phrase in every wrap, ordinary prompts, every
    transcript state, then the odd stdin. {TOP} in a template is the checkout."""
    import random
    rng, out, names = random.Random(7), [], sorted(paths)

    def event(prompt, tr, raw_utf8=False):
        ev = {"hook_event_name": "UserPromptSubmit", "cwd": "{TOP}", "prompt": prompt}
        if tr != "none":
            ev["transcript_path"] = paths[tr]
        return json.dumps(ev, ensure_ascii=not raw_utf8)
    for phrase in phrases:
        for n, wrap in enumerate(WRAPS):
            out.append((f"{phrase!r} wrap {n}", event(wrap(phrase), "fresh_big", raw_utf8=n % 2 == 1)))
    for name in names:                                   # each toll state: once plain, once again (the marker), once as a phrase
        # a fresh prompt first (another transcript: it meets no marker of this state's), then the state itself, which the
        # native program has to judge: the first visit finds no marker of its own
        out += [(f"toll {name}: a fresh prompt before it", event("fix the parser", "fresh_big")),
                (f"toll {name}", event("fix the parser", name)), (f"toll {name} again", event("fix the parser", name)),
                (f"toll {name} phrase", event("status", name)), (f"toll {name} escape", event("claude: go on", name))]
    out += [(f"odd {n}", raw) for n, raw in enumerate(ODD)]
    while len(out) < count:
        prompt = rng.choice(ORDINARY) if rng.random() < 0.7 else rng.choice(WRAPS)(rng.choice(phrases))
        name = rng.choice(names) if rng.random() < 0.5 else "fresh_big"
        out.append((f"mixed {len(out)}", event(prompt, name, raw_utf8=rng.random() < 0.2)))
    return out


def no_transcript() -> str:
    """The marker of a prompt event that names no transcript (the steps below). A function: a part is used inside functions."""
    return reflex.marker_name("")


def _state(top: Path) -> tuple:
    home = kit.home(top)
    ledger = (home / reflex.LEDGER).read_text(encoding="utf-8").splitlines() if (home / reflex.LEDGER).is_file() else []
    markers = sorted(x.name for x in home.iterdir() if reflex._MARKERS.fullmatch(x.name)) if home.is_dir() else []     # every session's
    return (markers, [json.loads(x)["reflex"] for x in ledger], (home / kit.ERRORS).is_file())


def _reference(stdin: bytes, top: Path) -> tuple:
    """(stdout, stderr) of `python -S -B reflex.py --hook` for these bytes when run in `top`, computed in this
    process (hookkit.event and run, with the folder and CLAUDE_PROJECT_DIR the hook process would have)."""
    import contextlib
    import io
    was, kept = os.getcwd(), os.environ.get("CLAUDE_PROJECT_DIR")
    os.chdir(top)
    os.environ["CLAUDE_PROJECT_DIR"] = str(top)
    said, ev = io.StringIO(), {}
    try:
        with contextlib.redirect_stderr(said):
            try:                                         # hookkit.event: bytes that are no JSON are an empty event,
                text = stdin.decode("utf-8") or "{}"     # and so is one nested deeper than hookkit.MAX_NEST, on every
                got = json.loads(text)                   # Python (3.11 stops reading near 1,000 levels, 3.14 never does)
                got = {} if kit.nested(got, text) else got
            except (ValueError, RecursionError):
                got = {}
            ev = got if isinstance(got, dict) else {}
            answer = reflex.reply(ev)
    except Exception as err:
        kit.swallowed(ev, err)
        return "", said.getvalue()
    finally:
        os.chdir(was)
        os.environ.pop("CLAUDE_PROJECT_DIR") if kept is None else os.environ.__setitem__("CLAUDE_PROJECT_DIR", kept)
    return (json.dumps(answer) + "\n" if answer else ""), said.getvalue()


def _differential(base: Path, count: int, note: list) -> list:
    """Twin checkouts: `a` is answered by the native program, `b` by reflex.reply. After every event the bytes printed,
    the exit code and the state files must be equal. A third twin replays the first events through the real hook process."""
    bad, mod = [], _installer()
    a = _repo(base / "a")
    built = mod.install(a)
    if not built:
        return [f"no native program was built ({BUILD_SAID[0]})"]
    for twin in ("b", "c"):
        shutil.copytree(a, base / twin)
    b, c = base / "b", base / "c"
    import re
    import time
    paths, born = _transcripts(base / "t"), time.monotonic()
    minutes = re.compile(r"idle about \d+ minutes")     # the one part of the hook's output read off the clock at run time
    table = reflex.DEFAULT + [{"say": ["ping", "/where"], "run": ["git", "branch", "--show-current"]}]   # a phrase may start with /
    events = _events(count, paths, ["status", "what changed", "recent commits", "which branch", "ping", "/where", "shortcuts"])
    other = _repo(base / "o")                            # a second checkout with its own table: the event's cwd picks the table
    (other / ".claude").mkdir()
    (other / reflex.TABLE).write_text(json.dumps([{"say": ["elsewhere"], "run": ["git", "log", "--oneline", "-n", "1"]}]), encoding="utf-8")
    env = {**os.environ, "LACE_NERVE_TRACE": "1", "LACE_NERVE_PYTHON": sys.executable, "CLAUDE_PROJECT_DIR": str(a)}
    # Every toll state above is judged under the table as installed. The states of the reflex FILE come after, each
    # with its own few prompts. (They were once set at fifths of the event list: one of them, a refused row, leaves
    # no table, and the 114 events that fell in its fifth, idle_big among them, were handed off unread. The run said
    # "0 differences" about toll states the program had never judged. Found 2026-12-04 by the reasons check below.)
    changes, judged = {}, {n for n, (label, _) in enumerate(events) if label.startswith("toll ") and label.count(" ") == 1}

    def under(what, body, phrases=("status", "ping", "/where", "wipe")):
        changes[len(events)] = (what, body)
        for prompt, tr in [("fix the parser", "fresh_big")] + [(wrap(phrase), "fresh_big") for phrase in phrases for wrap in WRAPS[:3]] + [
                ("fix the parser", "fresh_big"), ("fix the parser", "idle_big"), ("fix the parser", "idle_big"), ("status", "idle_big"), ("claude: go on", "idle_big")]:
            events.append((f"{what}: {prompt!r} on {tr}", json.dumps({"hook_event_name": "UserPromptSubmit", "cwd": "{TOP}", "prompt": prompt, "transcript_path": paths[tr]})))
    changes[len(events)] = ("ping added", json.dumps(table))
    for phrase in ("ping", "/where"):                    # every wrap of the two phrases only this table holds
        events.extend((f"ping added: {phrase!r} wrap {n}", json.dumps({"hook_event_name": "UserPromptSubmit", "cwd": "{TOP}", "prompt": wrap(phrase), "transcript_path": paths["fresh_big"]}))
                      for n, wrap in enumerate(WRAPS))
    under("ping added, the probes", json.dumps(table))
    under("a refused row", json.dumps(table + [{"say": ["wipe"], "run": ["rm", "x"]}]))
    under("the reflex file removed", None)
    under("the table removed", "TAB")
    under("the default again", json.dumps(reflex.DEFAULT))
    late = {"say": ["selfcheck"], "run": ["python", "-B", "tools/check.py", "--selftest"]}     # refused until its script exists
    tail = [("a row whose script is missing", "fix the parser", json.dumps(reflex.DEFAULT + [late]), False),
            ("its phrase, script still missing", "selfcheck", None, False),
            ("its phrase, the script now there", "selfcheck", None, True),             # no byte of reflexes.json changed
            ("an ordinary prompt after it", "fix the parser", None, False)]
    for label, prompt, body, script in tail:
        events.append((f"late row: {label}", json.dumps({"hook_event_name": "UserPromptSubmit", "cwd": "{TOP}", "prompt": prompt})))
        if body or script:
            changes[len(events) - 1] = (label, "SCRIPT" if script else body)
    events.append(("a table whose phrase starts with /", json.dumps({"hook_event_name": "UserPromptSubmit", "cwd": "{TOP}", "prompt": "fix the parser"})))
    changes[len(events) - 1] = ("a slash phrase", json.dumps(table))
    for prompt in ("/where", " /where?", "/WHERE please", "/elsewhere", "claude: /where"):   # a phrase wins over "a slash command is never tolled"
        events.append((f"slash phrase: {prompt!r}", json.dumps({"hook_event_name": "UserPromptSubmit", "cwd": "{TOP}", "prompt": prompt, "transcript_path": paths["fresh_big"]})))
    plain = lambda prompt, **more: json.dumps({"hook_event_name": "UserPromptSubmit", "cwd": "{TOP}", "prompt": prompt, **more})  # noqa: E731

    traced = {}                                           # event number -> how its trace must begin: "silent", or "defer:" and a reason

    def step(label, prompt, change=None, **more):
        events.append((label, plain(prompt, **more)))
        if change is not None:
            changes[len(events) - 1] = (label, change)
    # rows whose fate hangs on files: the paths change, reflexes.json does not (an attacker's finding)
    hangs = reflex.DEFAULT + [{"say": ["lsdocs"], "run": ["ls", "docs"]}, {"say": ["selfcheck"], "run": ["python", "-B", "tools/check.py", "--selftest"]}]

    def make_docs(tops):
        for top in tops:
            (top / "docs").mkdir(exist_ok=True)
            (top / reflex.TABLE).write_text(json.dumps(hangs), encoding="utf-8")

    def break_paths(tops):
        for top in tops:
            (top / "docs").rmdir()
            if hasattr(os, "symlink"):
                os.symlink(base, top / "docs")           # now it points out of the checkout: the row is refused
            (top / "tools" / "check.py").unlink()
    step("rows that hang on files", "fix the parser", make_docs)
    step("rows that hang on files: a phrase", "lsdocs")
    step("their paths changed under them", "hello there", break_paths)
    step("their paths changed: a phrase", "selfcheck")
    step("their paths changed: an ordinary prompt", "fix the parser")

    # what a clone can put where the table should be: a folder, a link to a device, a pipe, a file too big to read.
    # The table compiled before still says "bytes X" or "absent": the program must see the path changed kind.
    def kind(make):
        def change(tops):
            for top in tops:
                path = top / reflex.TABLE
                path.rmdir() if path.is_dir() and not path.is_symlink() else path.unlink(missing_ok=True)
                make(path)
        return change
    step("no table at all", "fix the parser", kind(lambda path: None))
    step("no table at all: again, now compiled as absent", "fix the parser")
    step("a folder where the table was absent", "fix the parser", kind(lambda path: path.mkdir()))
    step("a folder there: a phrase", "status")
    if hasattr(os, "mkfifo") and os.path.exists("/dev/zero"):
        step("no table again", "fix the parser", kind(lambda path: None))
        step("no table again: compiled as absent", "hello")
        step("a link to /dev/zero where the table was absent", "fix the parser", kind(lambda path: os.symlink("/dev/zero", path)))
        step("a link to /dev/zero: a phrase", "status")
        step("no table once more", "fix the parser", kind(lambda path: None))
        step("no table once more: compiled as absent", "hello")
        step("a pipe where the table was absent", "fix the parser", kind(lambda path: os.mkfifo(path)))
        step("a pipe there: a phrase", "status")
    step("a good table before the big one", "fix the parser", kind(lambda path: path.write_text(json.dumps(table), encoding="utf-8")))
    step("a good table before the big one: compiled", "hello")
    step("a table too big to read", "fix the parser", kind(lambda path: path.write_text(json.dumps(table) + " " * reflex.MAX_TABLE, encoding="utf-8")))
    step("too big: a phrase", "status")
    step("a good table again", "fix the parser", kind(lambda path: path.write_text(json.dumps(table), encoding="utf-8")))
    step("a good table again: a phrase", "ping")
    exact = json.dumps(table)                             # the bound by its number: 65,536 bytes are read, 65,537 are not
    step("a table of exactly 65,536 bytes", "fix the parser", kind(lambda path: path.write_text(exact + " " * (65_536 - len(exact)), encoding="utf-8")))
    step("a table of exactly 65,536 bytes: compiled", "hello")
    traced[len(events) - 1] = "silent"
    step("a table of 65,537 bytes", "hello", kind(lambda path: path.write_text(exact + " " * (65_537 - len(exact)), encoding="utf-8")))
    traced[len(events) - 1] = "defer:reflex-file-big"
    step("a table of 65,537 bytes: a phrase", "status")
    step("a good table after the bound", "fix the parser", kind(lambda path: path.write_text(json.dumps(table), encoding="utf-8")))
    step("a good table after the bound: a phrase", "ping")

    # an edit of the same size with the file's time put back (cp -p, rsync -t do this)
    def same_size(tops):
        for top in tops:
            was = (top / reflex.TABLE).stat()
            (top / reflex.TABLE).write_text(json.dumps(table).replace('"ping"', '"pong"'), encoding="utf-8")
            os.utime(top / reflex.TABLE, ns=(was.st_atime_ns, was.st_mtime_ns))
    step("a table to edit in place", "fix the parser", json.dumps(table))
    step("edited in place, same size, same time", "pong", same_size)
    step("the old phrase after that edit", "ping")

    # git cannot name its folder: hookkit.home falls back to .claude/, where a marker then lives
    heads = {}

    def hurt_git(tops):                                   # a config git stops on: it names no folder, and looks no further up
        for top in tops:
            heads[top] = (top / ".git" / "config").read_bytes()
            (top / ".git" / "config").write_bytes(b"garbage[[[\n")
            (top / ".claude" / no_transcript()).write_text("{}", encoding="utf-8")

    def heal_git(tops):
        for top in tops:
            (top / ".git" / "config").write_bytes(heads[top])
            (top / ".claude" / no_transcript()).unlink(missing_ok=True)
            (top / ".git" / no_transcript()).write_text("{}", encoding="utf-8")    # a marker where git's folder is, now that git answers
    step("git damaged, a marker in the fallback place", "hi", hurt_git)
    step("git damaged: again", "hi")
    step("git healed", "fix the parser", heal_git)
    step("git healed: again", "fix the parser")

    # a repo ABOVE the checkout, with its own table: a git folder git does not accept sends git up there
    upstairs = [{"say": ["upstairs"], "run": ["git", "log", "--oneline", "-n", "1"]}]
    kept = {}

    def parent(tops):
        for args in (("init", "-q"), ("config", "user.email", "t@t"), ("config", "user.name", "t"), ("commit", "-q", "--no-verify", "--allow-empty", "-m", "up")):
            kit.git(base, *args)
        (base / ".claude").mkdir(exist_ok=True)
        (base / reflex.TABLE).write_text(json.dumps(upstairs), encoding="utf-8")

    def damage(name, data):
        def change(tops):
            for top in tops:
                kept[top] = (name, (top / ".git" / name).read_bytes())
                (top / ".git" / name).write_bytes(data)
        return change

    def mend(tops):
        for top in tops:
            if (top / ".git-away").exists():
                (top / ".git-away").rename(top / ".git")
            if top in kept:
                (top / ".git" / kept[top][0]).write_bytes(kept.pop(top)[1])
            for name in ("objects", "refs"):
                if (top / ".git" / (name + "-away")).exists():
                    (top / ".git" / (name + "-away")).rename(top / ".git" / name)

    def away(name):
        def change(tops):
            for top in tops:
                (top / ".git" / name).rename(top / ".git" / (name + "-away")) if name else (top / ".git").rename(top / ".git-away")
        return change

    def no_parent(tops):
        mend(tops)
        shutil.rmtree(base / ".git", ignore_errors=True)
        shutil.rmtree(base / ".claude", ignore_errors=True)
    step("a repo above, the checkout healthy: its phrase is not ours", "upstairs", parent)
    step("a repo above: an ordinary prompt", "fix the parser")
    for label, change in (("HEAD is garbage", damage("HEAD", b"garbage\n")), ("HEAD points outside refs", damage("HEAD", b"ref: foo/x\n")),
                          ("objects/ is gone", away("objects")), ("refs/ is gone", away("refs")),
                          ("a commondir that leads nowhere", lambda tops: [(top / ".git" / "commondir").write_text("nowhere\n", encoding="utf-8") for top in tops]),
                          ("the git folder is gone", away(""))):
        step(f"a repo above, {label}: the phrase of the repo above", "upstairs", change)
        step(f"a repo above, {label}: an ordinary prompt", "fix the parser")
        step(f"a repo above, {label}: mended", "fix the parser",
             lambda tops: (mend(tops), [(top / ".git" / "commondir").unlink(missing_ok=True) for top in tops]))
    step("the repo above is gone", "fix the parser", no_parent)
    step("the repo above is gone: again", "upstairs")
    # A detached HEAD: 40 or 64 hex digits and then the end or a line end (git itself reads the digits and nothing after)
    step("HEAD is 40 hex digits", "hello", damage("HEAD", b"0123456789abcdef0123456789abcdef01234567\n"))
    traced[len(events) - 1] = "silent"
    step("HEAD is 64 hex digits", "hello", lambda tops: (mend(tops), damage("HEAD", b"0123456789abcdef" * 4 + b"\n")(tops)))
    traced[len(events) - 1] = "silent"
    step("HEAD is 40 hex digits and then a letter", "hello", lambda tops: (mend(tops), damage("HEAD", b"0123456789abcdef0123456789abcdef01234567x\n")(tops)))
    traced[len(events) - 1] = "defer:git-folder"
    step("HEAD is 39 hex digits", "hello", lambda tops: (mend(tops), damage("HEAD", b"0123456789abcdef0123456789abcdef0123456\n")(tops)))
    traced[len(events) - 1] = "defer:git-folder"
    step("HEAD as it was", "fix the parser", mend)
    step("HEAD as it was: again", "hello")
    traced[len(events) - 1] = "silent"
    step("the escape hatch alone, seven characters, in an idle large session", "claude:", transcript_path=paths["idle_big"])
    traced[len(events) - 1] = "silent"

    # core.worktree, set after the table was written, makes git name a sub folder as the checkout: Python reads THAT
    # folder's table (round 8: the program compared this one's and was silent on a phrase only the other one held)
    def move_tree(tops):
        for top in tops:
            (top / "sub" / ".claude").mkdir(parents=True, exist_ok=True)
            (top / "sub" / reflex.TABLE).write_text(json.dumps([{"say": ["zzz"], "run": ["git", "branch", "--show-current"]}]), encoding="utf-8")
            kit.git(top, "config", "core.worktree", str(top / "sub"))

    def tree_back(tops):
        for top in tops:
            kit.git(top, "config", "--unset", "core.worktree")
            shutil.rmtree(top / "sub")

    # the word where no key of that name can stand: nothing moves, and the program must still answer by itself
    WORDS_ONLY = (b"# WORKTREE is only a word here\n[branch \"worktree-x\"]\n\tremote = origin\n"
                  b"[remote \"up\"]\n\turl = /srv/worktrees/x/worktree.git\n[extra]\n\tworktreeish = 1\n")

    def worded(tops):                                     # the word alone, in a comment: nothing moves, and it is still Python's
        for top in tops:
            with open(top / ".git" / "config", "ab") as out:
                out.write(WORDS_ONLY)

    def unworded(tops):
        for top in tops:
            path = top / ".git" / "config"
            path.write_bytes(path.read_bytes().replace(WORDS_ONLY, b""))
    step("before the checkout moves: a table", "fix the parser", json.dumps(table))
    step("before the checkout moves: compiled", "hello")
    step("core.worktree names a sub folder: the phrase only its table holds", "zzz", move_tree)
    step("core.worktree names a sub folder: an ordinary prompt", "fix the parser")
    step("core.worktree names a sub folder: a phrase of the first table", "ping")
    step("core.worktree unset", "fix the parser", tree_back)
    step("core.worktree unset: again", "hello")
    step("the word worktree in a comment, a branch's name, a url and a longer key", "fix the parser", worded)
    traced[len(events) - 1] = "silent"
    step("the word in a comment: again", "hello")
    traced[len(events) - 1] = "silent"
    step("the comment gone", "fix the parser", unworded)
    step("the comment gone: again", "hello")

    def move_tree_capitals(tops):                         # git reads a key in any letter case: so must whoever looks for it
        for top in tops:
            (top / "sub" / ".claude").mkdir(parents=True, exist_ok=True)
            (top / "sub" / reflex.TABLE).write_text(json.dumps([{"say": ["zzz"], "run": ["git", "branch", "--show-current"]}]), encoding="utf-8")
            with open(top / ".git" / "config", "ab") as out:
                out.write(b"[CORE]\n\tWORKTREE = " + str(top / "sub").encode() + b"\n")

    def capitals_back(tops):
        for top in tops:
            path = top / ".git" / "config"
            path.write_bytes(path.read_bytes().replace(b"[CORE]\n\tWORKTREE = " + str(top / "sub").encode() + b"\n", b""))
            shutil.rmtree(top / "sub")
    step("CORE.WORKTREE in capitals names a sub folder: the phrase only its table holds", "zzz", move_tree_capitals)
    step("CORE.WORKTREE in capitals: an ordinary prompt", "fix the parser")
    step("CORE.WORKTREE in capitals: taken out", "fix the parser", capitals_back)
    step("CORE.WORKTREE in capitals: taken out, again", "hello")

    def spelled(text):                                    # each way a key's name can end, written by bytes
        def change(tops):
            for top in tops:
                (top / "sub" / ".claude").mkdir(parents=True, exist_ok=True)
                (top / "sub" / reflex.TABLE).write_text(json.dumps([{"say": ["zzz"], "run": ["git", "branch", "--show-current"]}]), encoding="utf-8")
                kept[top] = ("config", (top / ".git" / "config").read_bytes())
                (top / ".git" / "config").write_bytes(kept[top][1] + text.replace(b"SUB", str(top / "sub").encode()))
        return change

    def unspelled(tops):
        mend(tops)
        for top in tops:
            shutil.rmtree(top / "sub")
    for label, text in (("the key on the section's own line", b"[core] worktree=SUB\n"), ("a tab before the equals sign, CR LF", b"[core]\n\tWorkTree\t =\tSUB\r\n"),
                        ("the key with no value, a line feed", b"[core]\n\tworktree\n"), ("the key with no value, a lone CR", b"[core]\n\tworktree\rx = 1\n"),
                        ("the key with spaces at the end of the file", b"[core]\n\tworktree  \t")):
        step(f"core.worktree spelled as {label}: the phrase only the other table holds", "zzz", spelled(text))
        step(f"core.worktree spelled as {label}: an ordinary prompt", "fix the parser")
        traced[len(events) - 1] = "defer:"               # never silent. (Which reason: git-config while a table stands; where git
        step(f"core.worktree spelled as {label}: taken out", "fix the parser", unspelled)      # cannot read the config, Python took the table away)
        step(f"core.worktree spelled as {label}: taken out, again", "hello")
        traced[len(events) - 1] = "silent"

    def padded(size):                                     # MAX_GIT_CONFIG by its number: 65,536 bytes are read, 65,537 are not
        def change(tops):
            mend(tops)
            for top in tops:
                kept[top] = ("config", (top / ".git" / "config").read_bytes())
                (top / ".git" / "config").write_bytes(kept[top][1] + b"#" * (size - len(kept[top][1])))
        return change
    step("a git config of exactly 65,536 bytes", "fix the parser", padded(65_536))
    step("a git config of exactly 65,536 bytes: again", "hello")
    traced[len(events) - 1] = "silent"
    step("a git config of 65,537 bytes", "hello", padded(65_537))
    traced[len(events) - 1] = "defer:git-config"
    step("the git config as it was", "fix the parser", mend)
    step("the git config as it was: again", "hello")
    traced[len(events) - 1] = "silent"

    # Anything ELSE in the git config that changes what git answers. A config git cannot use makes every git call of
    # the Python hook fail: it then keeps its state in .claude/, not in the git folder, so a session already told of
    # its idle gap (the marker is in the git folder) is told AGAIN. The program must not be silent there.
    def config_gains(extra):
        def change(tops):
            for top in tops:
                kept[top] = ("config", (top / ".git" / "config").read_bytes())
                (top / ".git" / "config").write_bytes(kept[top][1] + extra)
        return change
    for label, extra in (("a line git cannot read", b"[core\n"), ("core.bare is true", b"[core]\n\tbare = true\n"),
                         ("a format version git does not know", b"[core]\n\trepositoryformatversion = 9\n"),
                         ("an extension git does not know", b"[core]\n\trepositoryformatversion = 1\n[extensions]\n\tzzz = 1\n"),
                         ("a key with no section", b"x = 1\n")):
        step(f"git config, healthy, before {label}: an idle, large session is told", "fix the parser", transcript_path=paths["idle_big"])
        step(f"git config gains {label}: the same session, already told", "fix the parser", config_gains(extra), transcript_path=paths["idle_big"])
        step(f"git config gains {label}: an ordinary prompt", "fix the parser")
        step(f"git config gains {label}: a phrase", "status")
        step(f"git config gains {label}: mended", "fix the parser", mend, transcript_path=paths["idle_big"])
        step(f"git config gains {label}: mended, again", "hello")

    # a marker that is a link to nowhere: Python sees it (lexists) and removes it
    step("a marker that is a dangling link", "fix the parser",
         lambda tops: [((top / ".git" / no_transcript()).unlink(missing_ok=True), os.symlink("nowhere", top / ".git" / no_transcript())) for top in tops] if hasattr(os, "symlink") else None)
    step("after the dangling marker", "fix the parser")

    # the git folder moves after the table was written: hookkit.home is a new place, the table lists the old one, and
    # no byte of reflexes.json changed (an attacker's finding, round 6)
    def move_git(tops):
        for top in tops:
            away_to = top.with_name(top.name + "-git")
            kit.git(top, "init", "-q", "--separate-git-dir", str(away_to))
            (away_to / no_transcript()).write_text("{}", encoding="utf-8")

    def move_back(tops):
        for top in tops:
            (top / ".git").unlink()
            top.with_name(top.name + "-git").rename(top / ".git")
            kit.git(top, "config", "--unset", "core.worktree")
            (top / ".git" / no_transcript()).write_text("{}", encoding="utf-8")
    step("the git folder moved away, a marker in its new place", "hi", move_git)
    step("the git folder moved away: again", "hi")
    step("the git folder moved away: a phrase", "status")
    step("the git folder moved back, a marker there", "hi", move_back)
    step("the git folder moved back: again", "hi")
    step("a .git file that names no folder", "hi", lambda tops: [((top / ".git").rename(top / ".git-away"),
                                                                    (top / ".git").write_text("gitdir: nowhere\n", encoding="utf-8")) for top in tops])
    step("a .git file that names no folder: mended", "hi", lambda tops: [((top / ".git").unlink(), (top / ".git-away").rename(top / ".git")) for top in tops])
    step("after the git folder's moves", "fix the parser")
    if os.path.exists("/proc/self/mem"):                 # a file that opens and cannot be read (Linux)
        step("a transcript that opens and cannot be read", "fix the parser", transcript_path="/proc/self/mem")

    # the edges of the toll, written the moment before they are judged
    def idle(seconds, usage):
        def change(tops):
            import datetime
            when = (datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(seconds=seconds)).isoformat(timespec="milliseconds").replace("+00:00", "Z")
            Path(edge).write_text(json.dumps({"type": "assistant", "timestamp": when, "message": {"role": "assistant", "content": [], "usage": usage}}) + "\n",
                                  encoding="utf-8")
        return change
    edge = str(Path(paths["idle_big"]).with_name("edge.jsonl"))
    step("idle one hour and five seconds, large", "fix the parser", idle(3605, {"input_tokens": 200_000}), transcript_path=edge)
    step("the same gap again (its marker)", "fix the parser", transcript_path=edge)
    step("idle 57 minutes, large", "fix the parser", idle(3420, {"input_tokens": 200_000}), transcript_path=edge)
    step("idle two hours, exactly the line", "fix the parser", idle(7200, {"input_tokens": 150_000}), transcript_path=edge)
    step("idle two hours, one token over the line", "fix the parser", idle(7200, {"input_tokens": 150_001}), transcript_path=edge)
    # the tail's own edge: a transcript that is ONE due row of exactly the bytes the tail reads, one fewer and one more.
    # At exactly the bound the whole file is read and its first line is a row; one byte over, the first line is cut
    # off and nothing is due. `size > TAIL_BYTES` written as `>=` passed every case here before (attack round 18).
    def one_row(size):
        def change(tops):
            import datetime
            when = (datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(seconds=7200 + size % 7)).isoformat(timespec="milliseconds").replace("+00:00", "Z")
            row = {"type": "assistant", "timestamp": when, "message": {"role": "assistant", "content": [], "usage": {"input_tokens": 400_000}}, "pad": ""}
            row["pad"] = "x" * (size - len(json.dumps(row).encode("utf-8")) - 1)
            Path(edge).write_bytes(json.dumps(row).encode("utf-8") + b"\n")       # bytes: the size is the case
            for top in tops:                             # no marker of this session: with one the program hands off before it reads the tail
                (top / ".git" / reflex.marker_name(edge)).unlink(missing_ok=True)
            assert Path(edge).stat().st_size == size, Path(edge).stat().st_size
        return change
    for size in (reflex.TAIL_BYTES - 1, reflex.TAIL_BYTES, reflex.TAIL_BYTES + 1):
        step(f"a transcript that is one due row of {size:,} bytes (the tail reads {reflex.TAIL_BYTES:,})", "fix the parser", one_row(size), transcript_path=edge)
    step("after the edges", "fix the parser")
    events.append(("the default table back", json.dumps({"hook_event_name": "UserPromptSubmit", "cwd": "{TOP}", "prompt": "fix the parser"})))
    changes[len(events) - 1] = ("the default again", json.dumps(reflex.DEFAULT))
    for prompt in ("elsewhere", "fix the parser", "status"):
        events.append((f"another checkout's folder: {prompt!r}", json.dumps({"hook_event_name": "UserPromptSubmit", "cwd": str(other), "prompt": prompt})))
    # each session has a marker of its own (reflex.marker_name): another session's marker is not this prompt's business,
    # so the program stays silent beside it; this session's own marker is Python's, however the event spells its path
    spelled = "/nowhere/s\u00e9ance one.jsonl"

    def others_marker(tops):
        for top in tops:
            (top / ".git" / no_transcript()).unlink(missing_ok=True)
            (top / ".git" / reflex.marker_name("/elsewhere/session.jsonl")).write_text("{}", encoding="utf-8")
            (top / ".git" / reflex.MARKER).write_text("{}", encoding="utf-8")       # the one shared name of before: nobody's now

    def own_marker(tops):
        for top in tops:
            (top / ".git" / reflex.marker_name(spelled)).write_text("{}", encoding="utf-8")

    def clear_markers(tops):
        for top in tops:
            for name in (reflex.marker_name("/elsewhere/session.jsonl"), reflex.MARKER, reflex.marker_name(spelled)):
                (top / ".git" / name).unlink(missing_ok=True)
    alone = {len(events), len(events) + 1}               # must be silent: nothing here is Python's to do
    step("another session's marker lies in the git folder", "fix the parser", others_marker)
    step("another session's marker: a prompt with a fresh transcript", "fix the parser", transcript_path=paths["fresh_big"])
    step("this session's own marker, no transcript", "fix the parser", lambda tops: [(top / ".git" / no_transcript()).write_text("{}", encoding="utf-8") for top in tops])
    events.append(("this session's own marker, its path spelled with escapes", plain("fix the parser", transcript_path="@@").replace('"@@"', '"\\/nowhere\\/s\\u00e9ance\\u0020one.jsonl"')))
    changes[len(events) - 1] = ("own marker", own_marker)
    step("the markers cleared", "fix the parser", clear_markers)
    quiet = {len(events) + n for n in range(2)}          # no prompt event: the native program must not even start Python
    events += [("a Stop event", json.dumps({"hook_event_name": "Stop", "cwd": "{TOP}", "prompt": "status"})),
               ("an event with no name", json.dumps({"cwd": "{TOP}", "prompt": "status"}))]
    # text no person typed (hookkit.from_person): Python's hook reads the prompt without it, so a phrase can stand
    # behind a block the model was sent; the native program reads the whole prompt and must hand these off
    for mark in kit.MACHINE_TAGS:
        for n, shape in enumerate((f"<{mark}>x</{mark}>status", f"<{mark} id=1>\nx\n</{mark}>\nwhat changed?", f"status<{mark}>x</{mark}>",
                                   f"sta<{mark}>x</{mark}>tus", f"<{mark}>x status", f"<{mark}up>x</{mark}up>status",
                                   f"<{mark}>a</{mark}><{mark}>b</{mark}> status ", f"fix the parser <{mark}>status</{mark}>")):
            step(f"machine text <{mark}> shape {n}", shape, transcript_path=paths["fresh_big"])
    for head in kit.MACHINE_HEADS:
        for n, shape in enumerate((head + " status", " \t\r\n\f\v" + head + "]\nstatus", "\x1c" + head + " status", "status " + head, head[:-1])):
            step(f"machine head {head!r} shape {n}", shape, transcript_path=paths["fresh_big"])
    step("machine text behind an idle, large session", f"<{kit.MACHINE_TAGS[0]}>done</{kit.MACHINE_TAGS[0]}>", transcript_path=paths["idle_big"])
    for head in kit.MACHINE_HEADS:                      # nothing a person typed: never tolled, and the marker stays as it was
        step(f"machine head {head!r} behind an idle, large session", head + " a task ended", transcript_path=paths["idle_big"])
    step("a person's prompt in that idle, large session: tolled", "fix the parser", transcript_path=paths["idle_big"])
    step("a machine notice that meets the toll's marker", kit.MACHINE_HEADS[0] + " again", transcript_path=paths["idle_big"])
    step("a machine block that meets the toll's marker", f"<{kit.MACHINE_TAGS[1]}>ci</{kit.MACHINE_TAGS[1]}>", transcript_path=paths["idle_big"])
    step("after the machine text", "fix the parser", transcript_path=paths["fresh_big"])
    # nesting: the native reader stops at 64 levels and hands anything deeper to Python, which reads an event up to
    # hookkit.MAX_NEST levels and takes a deeper one for an empty event, with no error file, on every Python version
    deep = lambda n: '{"hook_event_name": "Stop", "cwd": "{TOP}", "x": ' + "[" * n + "]" * n + "}"   # noqa: E731
    quiet.add(len(events))
    handed = {len(events) + n for n in range(1, 5)}
    events += [("nested 64 deep, the native reader's limit", deep(64)), ("nested 65 deep, one past it", deep(65)),
               ("nested as deep as the hook kit reads", deep(kit.MAX_NEST - 1)), ("nested one past what the hook kit reads", deep(kit.MAX_NEST)),
               ("nested 20,000 deep: past Python's own reader too", deep(20_000))]
    traces, first, expected_head, reasons, drift = {}, None, [], {}, 0
    for n, (label, template) in enumerate(events):
        if n in changes and changes[n][1] == "SCRIPT":
            for top in (a, b):                           # not the third twin: its replay of the first events comes after this
                (top / "tools").mkdir(exist_ok=True)
                (top / "tools" / "check.py").write_text("print('checked')\n", encoding="utf-8")
        elif n in changes and callable(changes[n][1]):
            changes[n][1]((a, b))                        # not the third twin: its replay of the first events comes after this
        elif n in changes:
            what, body = changes[n]
            for top in (a, b, c):
                if body == "TAB":
                    (top / ".claude" / "hooks" / TAB).unlink(missing_ok=True)
                elif body is None:
                    (top / reflex.TABLE).unlink(missing_ok=True)
                else:
                    (top / reflex.TABLE).write_text(body, encoding="utf-8")
        stdin = {top: template.replace("{TOP}", json.dumps(str(top))[1:-1]).encode("utf-8") for top in (a, b, c)}
        want, want_err = _reference(stdin[b], b)
        got = subprocess.run([str(built)], input=stdin[a], capture_output=True, cwd=str(a), env=env, timeout=120)
        said = got.stderr.decode("utf-8", "replace").splitlines()
        trace, said = (said or [""])[0], "".join(x + "\n" for x in said[1:])
        traces[trace.split(":")[0]] = traces.get(trace.split(":")[0], 0) + 1
        reasons[trace.partition(":")[2]] = reasons.get(trace.partition(":")[2], 0) + 1
        problem = None
        printed, wanted = got.stdout.decode("utf-8", "replace"), want.replace(str(b), str(a))
        if printed != wanted and minutes.sub("N", printed) == minutes.sub("N", wanted) and not trace.startswith("silent"):
            drift += 1                                   # the same toll, read off the clock a moment apart (Python wrote both)
            printed = wanted
        if printed != wanted:
            problem = f"printed {got.stdout[:120]!r}, the hook prints {want[:120]!r}"
        elif got.returncode != 0:
            problem = f"exit {got.returncode}"
        elif said != want_err.replace(str(b), str(a)):
            problem = f"stderr {said[:120]!r}, the hook's stderr {want_err[:120]!r}"
        elif n in traced and not trace.startswith(traced[n]):
            problem = f"traced {trace!r}, wanted {traced[n]!r}"
        elif label[:5] == "toll " and trace != TOLL_TRACE.get(label[5:], trace):
            problem = f"traced {trace!r}, wanted {TOLL_TRACE[label[5:]]!r}"
        elif n in quiet and trace != "silent":
            problem = "handed to Python, though no prompt event can ever be answered"
        elif n in alone and trace != "silent":
            problem = "handed to Python, though the only marker there is another session's"
        elif n in handed and not trace.startswith("defer"):
            problem = "read natively, though it is nested deeper than the native reader's limit"
        elif n in judged and trace in ("defer:no-table", "defer:stale", "defer:cwd", "defer:git-folder", "defer:marker"):
            problem = "handed off before the transcript was looked at: this toll state was never judged natively"
        elif _state(a) != _state(b):
            problem = f"state {_state(a)} against the hook's {_state(b)}"
        if problem and first is None:
            first = f"event {n} ({label}, {trace}): {problem}"
        bad += [1] * bool(problem)
        if n < 40 and n not in changes:
            expected_head.append((stdin[c], want.replace(str(b), str(c))))
    for stdin_c, want in expected_head:                  # the in-process reference against the real hook process
        real = subprocess.run([sys.executable, "-S", "-B", str(c / ".claude" / "hooks" / "reflex.py"), "--hook"],
                              input=stdin_c, capture_output=True, cwd=str(c), timeout=120, env={**os.environ, "CLAUDE_PROJECT_DIR": str(c)})
        if real.stdout.decode("utf-8", "replace") != want:
            first = first or f"the reference differs from the real hook process: {real.stdout[:100]!r} against {want[:100]!r}"
            bad.append(1)
    subprocess.run([sys.executable, "-S", "-B", str(c / ".claude" / "hooks" / "reflex.py"), "--hook"], capture_output=True, cwd=str(c), timeout=120,
                   input=deep(20_000).replace("{TOP}", json.dumps(str(c))[1:-1]).encode("utf-8"), env={**os.environ, "CLAUDE_PROJECT_DIR": str(c)})
    if _state(c)[2] != _state(b)[2]:
        first = first or f"the reference differs from the real hook process on an event nested 20,000 deep: error file {_state(b)[2]} against {_state(c)[2]}"
        bad.append(1)
    # a reason to hand off that no event reaches is a branch nothing tests. Named here: the ones no event CAN reach.
    cannot = {"panic": "a fault in the program itself", "clock": "a system clock before 1970", "exe": "a system that cannot name the running program",
              "transcript-stat": "the file vanishing between two calls",
              "top-path": "a table this module's own table_text never writes (unfit; the wiring test writes one by hand)"}
    if not os.path.exists("/proc/self/mem"):
        cannot["transcript-read"] = "a read error on a file that opened (this system has no /proc/self/mem to make one with)"
    named = set(re.findall(r'(?:Err|ok_or|map_err\(\|_\|) ?\(?"([a-z-]+)"', (HERE / "nerve.rs").read_text(encoding="utf-8")))
    unreached = sorted(named - set(reasons) - set(cannot))
    if unreached or not named >= set(cannot) or len(named) < 15:
        first = first or f"hand-off reasons in nerve.rs that no event reaches: {unreached} (of {len(named)} named; not reachable by an event: {sorted(cannot)})"
        bad.append(1)
    note.append(f"differential: {len(events)} events, {len(bad)} differences; native silent {traces.get('silent', 0)}, handed off {traces.get('defer', 0)}; "
                f"{len(named) - len(cannot)} of {len(named)} hand-off reasons reached (the other {len(cannot)} are not reached by an event here: {', '.join(sorted(cannot))})")
    if drift:
        note.append(f"{drift} toll text(s) differed only in the idle minutes: the two runs fell on either side of a minute (not counted)")
    if bad and time.monotonic() - born > 600:
        first = f"{first} (this run took {int(time.monotonic() - born)} s: after 10 minutes the transcripts age past what they were made to show; run it again on a quieter machine)"
    note.append("hand-offs by reason: " + ", ".join(f"{why or 'none'} {n}" for why, n in sorted(reasons.items(), key=lambda x: -x[1])))
    return [f"{len(bad)} of {len(events)} events differ; first: {first}"] if bad else []


def _mirrored() -> list:
    """The lists the native program copies from hookkit.py, compared with hookkit's own: a tag added there and not
    here would leave the native program silent on a prompt Python reads differently."""
    import re
    source, bad = (HERE / "nerve.rs").read_text(encoding="utf-8"), []
    for name, mine in (("MACHINE_TAGS", list(kit.MACHINE_TAGS)),):
        found = re.search(r"const %s: [^=]+= (\[.*?\]);" % name, source)
        theirs = json.loads(found.group(1)) if found else None
        bad += [f"nerve.rs {name} is {theirs}, hookkit.py has {mine}"] * (theirs != mine)
    return bad


def _grammar(base: Path, note: list) -> list:
    """Rule 1, tested directly: a probe build of nerve.rs answers one question per line (its JSON reader, squash,
    its timestamp reader, its path test) and every answer it GIVES must be Python's. What it declines is not judged
    here, except that the plain, well-formed lines must be read (a reader that refuses everything would pass)."""
    import datetime
    import random
    rustc, probe = shutil.which("rustc"), base / ("lace-probe" + Path(PROGRAM).suffix)
    done = subprocess.run([rustc, "-O", "--cfg", "lace_probe", "-o", str(probe), str(HERE / "nerve.rs")], capture_output=True, text=True, timeout=600)
    if done.returncode != 0:
        return [f"the probe build failed: {done.stderr[-300:]}"]
    rng, bad = random.Random(11), []

    def ask(kind: str, payloads: list) -> list:
        sent = b"".join(kind.encode() + x.replace(b"\n", b" ") + b"\n" for x in payloads)
        got = subprocess.run([str(probe)], input=sent, capture_output=True, timeout=300).stdout.decode("utf-8", "replace").split("\n")
        return got[:len(payloads)] if len(got) >= len(payloads) else got + ["?"] * (len(payloads) - len(got))

    def canon(v):
        if isinstance(v, dict):
            return {k: canon(x) for k, x in v.items()}
        if isinstance(v, list):
            return []
        if isinstance(v, bool) or v is None or isinstance(v, str):
            return (type(v).__name__, v)
        return (type(v).__name__, repr(v))

    # --- the JSON reader
    seeds = [json.dumps(x, ensure_ascii=n % 2 == 0).encode("utf-8") for n, x in enumerate([
        {"type": "assistant", "timestamp": "2026-12-04T05:00:00.123Z", "isSidechain": False,
         "message": {"role": "assistant", "content": [{"type": "text", "text": "ok \u00e9 \U0001f600 \"q\" \\ /"}],
                     "usage": {"input_tokens": 12, "cache_creation_input_tokens": 0, "cache_read_input_tokens": 200000}}},
        {"hook_event_name": "UserPromptSubmit", "cwd": "/home/u/repo", "prompt": "status?\t please", "transcript_path": "/t/a.jsonl"},
        {"a": [1, 2.5, -3, 1e5, 1.5E-3, True, None, {"b": {"c": [[], {}]}}], "s": "tab\there\nnewline\u2028x", "z": 0, "n": -0.0},
        "a plain string", 12345678901234567890, -1.25, [], {}, None, True])]
    seeds += [b'{"k": 1, "k": 2, "j": {"k": "x", "k": "y"}}', b' \t{"a" : 1 } \r', b'{"a":"\\ud83d\\ude00 \\u00e9 \\u0041 \\/ \\b\\f\\n\\r\\t"}']
    floor = ask("J", seeds)
    bad += [f"the native reader refused a plain line: {seeds[n][:60]!r}" for n, got in enumerate(floor) if got in ("-", "?")][:3]
    odd = [b"NaN", b"Infinity", b"-Infinity", b"01", b"-", b"1.", b".5", b"+1", b"1e", b"1e+", b"0x10", b"1_0", b"-0", b"-0.0e-0",
           b"1" * 299, b"1" * 300, b"1" * 301, b"9" * 4300, b"9" * 4301, b"9" * 5000, b"1." + b"0" * 5000, b"1e" + b"9" * 400,
           b"[" * 60 + b"]" * 60, b"[" * 65 + b"]" * 65, b"[" * 70 + b"]" * 70, b"[" * 2000 + b"]" * 2000, b'{"a":' * 80 + b"1" + b"}" * 80,
           b'"\\ud800"', b'"\\udc00"', b'"\\ud800\\udc00"', b'"\\ud800\\u0041"', b'"\\u12"', b'"\\x41"', b'"\xff"', b'"\xc3"', b'"\xed\xa0\x80"',
           b'"\x01"', b'"\x1f"', b'"\x7f"', b'"\t"', b"\xef\xbb\xbf{}", b"{}\x0b", b"\x0c{}", b"\xc2\xa0{}", b"{} {}", b"{},", b"[1,]", b'{"a":1,}',
           b"{'a': 1}", b"{a: 1}", b"tru", b"nul", b"True", b"None", b"", b" ", b"\x00", b'{"a"\x00:1}', b'"a\\\n"', b"/* c */ 1", b"1 // c"]
    lines = seeds + odd
    for seed in seeds[:6] + odd[:8]:
        for _ in range(1500):
            x = bytearray(seed)
            for _ in range(rng.randint(1, 3)):
                at, how = rng.randrange(len(x) + 1), rng.random()
                if how < 0.3 and x:
                    x[min(at, len(x) - 1)] = rng.choice(b'"\\{}[],:0123456789-+.eE tfn\x00\x01\x1f\x7f\x80\xff\xc3\xa9u')
                elif how < 0.55:
                    x[at:at] = bytes([rng.choice(b'"\\{}[],:0123456789-+.eE \t\rtfnu\x00\x0b\x80\xed\xa0')]) * rng.choice((1, 1, 1, 2, 400))
                elif how < 0.75 and x:
                    del x[min(at, len(x) - 1):min(at, len(x) - 1) + rng.randint(1, 4)]
                elif how < 0.9:
                    x[at:at] = x[rng.randrange(len(x) + 1):][:rng.randint(1, 12)]
                else:
                    del x[at:]
            lines.append(bytes(x).replace(b"\n", b" "))
    answers, read = ask("J", lines), 0
    for line, got in zip(lines, answers):
        if got == "-":
            continue
        read += 1
        try:
            want = json.loads(line.decode("utf-8"))
        except (ValueError, RecursionError) as err:      # UnicodeDecodeError is a ValueError
            bad.append(f"the native reader read a line Python refuses ({str(err)[:50]}): {line[:80]!r}")
            continue
        try:
            same = canon(json.loads(got)) == canon(want)
        except ValueError:
            same = False
        bad += [f"the native reader read {line[:80]!r} as {got[:80]!r}"] * (not same)
    bad = bad[:5]
    # --- squash, for ASCII text
    alphabet = [chr(c) for c in range(128)] + [" ", " ", "\t", "?", ".", "!", ",", "please", " please", "status", "PLEASE", "/"]
    texts = [w(x) for x in ("status", "what changed", "please", "", "a") for w in WRAPS if w(x).isascii()]
    texts += ["".join(rng.choice(alphabet) for _ in range(rng.randint(0, 12))) for _ in range(6000)]
    for text, got in zip(texts, ask("S", [json.dumps(t).encode() for t in texts])):
        try:
            same = json.loads(got) == reflex.squash(text)
        except ValueError:
            same = False
        if not same:
            bad.append(f"squash differs on {text!r}: native {got[:60]!r}, python {reflex.squash(text)!r}")
            break
    # --- the timestamp reader
    stamps = ["2026-12-04T05:00:00Z", "2026-12-04T05:00:00.123Z", "2026-12-04T05:00:00.123456Z", "2026-12-04T05:00:00+00:00",
              "2024-02-29T23:59:59Z", "1970-01-01T00:00:00Z", "9999-12-31T23:59:59.999999+00:00", "2000-02-29T12:00:00.500Z"]
    days = (31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31)      # each month's last day is read; the day after it is not
    stamps += [f"2026-{month:02d}-{last:02d}T00:00:00Z" for month, last in enumerate(days, 1)] + ["2400-02-29T00:00:00Z"]
    floor = ask("T", [json.dumps(t).encode() for t in stamps])
    bad += [f"the native clock refused the usual timestamp {t!r}" for t, got in zip(stamps, floor) if got in ("-", "?")][:2]
    more = stamps + ["2023-02-29T00:00:00Z", "2026-13-01T00:00:00Z", "2026-12-04T24:00:00Z", "2026-12-04T05:00:60Z", "2026-12-04 05:00:00Z",
                     "2026-12-04T05:00:00", "2026-12-04T05:00:00.1Z", "2026-12-04T05:00:00+01:00", "2026-12-04T05:00:00-00:00", "20261204T050000Z",
                     "2026-12-04T05:00:00z", "0000-01-01T00:00:00Z", "1969-12-31T23:59:59Z", "2026-12-04T05:00:00.123+00:00Z"]
    more += [f"{year}-{month:02d}-{day:02d}T00:00:00Z" for year in (2026, 2024, 2100) for month, last in enumerate(days, 1) for day in (last, last + 1, last + 2)]
    for seed in stamps:
        for _ in range(400):
            x = list(seed)
            for _ in range(rng.randint(1, 2)):
                at = rng.randrange(len(x))
                x[at] = rng.choice("0123456789-:T.Z+ ")
                if rng.random() < 0.2:
                    x.insert(at, rng.choice("0123456789Z+:"))
                if rng.random() < 0.1:
                    del x[rng.randrange(len(x))]
            more.append("".join(x))
    for text, got in zip(more, ask("T", [json.dumps(t).encode() for t in more])):
        if got == "-":
            continue
        try:
            then = datetime.datetime.fromisoformat(text.replace("Z", "+00:00"))
            then = then.replace(tzinfo=datetime.timezone.utc) if then.tzinfo is None else then
            epoch = datetime.datetime(1970, 1, 1, tzinfo=datetime.timezone.utc)
            same = (then - epoch) // datetime.timedelta(seconds=1) == int(got)      # whole seconds, exact (no float)
        except (ValueError, OverflowError):
            same = False
        if not same:
            bad.append(f"the native clock read {text!r} as {got}; Python does not")
            break
    # --- the path test: 1 only where pathlib keeps the text as written
    if os.name == "posix":
        parts = ["a", ".", "..", "", "b.jsonl", " ", "x y", "...", ".hidden", "a\\b"]
        paths = ["/a/b.jsonl", "a/b.jsonl", "/", "", ".", "/.", "a/.", "a//b", "a/", "/a/./b", "./a", "a/..", "//a"]
        paths += [("/" if rng.random() < 0.5 else "") + "/".join(rng.choice(parts) for _ in range(rng.randint(1, 5))) for _ in range(3000)]
        answers = ask("P", [json.dumps(x).encode() for x in paths])
        bad += ["the native path test refuses the usual /a/b.jsonl"] * (answers[0] != "1")
        for text, got in zip(paths, answers):
            if got == "1" and str(Path(text)) != text:
                bad.append(f"the native path test calls {text!r} plain; pathlib rewrites it to {str(Path(text))!r}")
                break
    note.append(f"reader: {len(lines)} damaged JSON lines, {read} read natively, each the same as Python's; "
                f"{len(texts)} squashes, {len(more)} timestamps and 3,013 paths checked the same way")
    return bad


def _wiring(base: Path) -> list:
    """What install promises, native program or not."""
    bad, mod = [], _installer()
    w = _repo(base / "w")
    mod.install(w)
    mod.install(w)                                       # twice: nothing may be added twice
    import importlib.util                                # the other way round: route.reflex over this piece is refused whole
    spec = importlib.util.spec_from_file_location("route_reflex_install", Path(reflex.__file__).resolve().parent / "install.py")
    other = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(other)
    for label, line in (("this piece's line", None), ("a wrapper named lace-nerve-guard.sh", 'sh "$CLAUDE_PROJECT_DIR/tools/lace-nerve-guard.sh"')):
        if line:
            (w / ".claude" / "settings.json").write_text(json.dumps({"hooks": {"UserPromptSubmit": [{"hooks": [{"type": "command", "command": line}]}]}}), encoding="utf-8")
        held = (w / ".claude" / "settings.json").read_bytes()
        try:
            other.install(w)
            heard = "installed"
        except SystemExit as stop:
            heard = str(stop)
        same = (w / ".claude" / "settings.json").read_bytes() == held
        bad += [f"route.reflex installed over {label}: {heard[:60]!r}, settings unchanged {same}"] * (
            (heard.startswith("REFUSED") and "route.nerve" in heard and same) != (line is None))
    (w / ".claude" / "settings.json").unlink()
    mod.install(w)
    settings = json.loads((w / ".claude" / "settings.json").read_text(encoding="utf-8"))
    groups = settings.get("hooks", {}).get("UserPromptSubmit", [])
    bad += [f"wired {len(groups)} UserPromptSubmit groups, wanted 1 running the one line"] * (
        len(groups) != 1 or [h.get("command") for h in groups[0].get("hooks", [])] != [LINE])
    for name in ("nerve.py", "reflex.py", "hookkit.py"):
        bad += [f"{name} was not copied"] * (not (w / ".claude" / "hooks" / name).is_file())
    bad += ["the default reflex table was not written"] * (not (w / reflex.TABLE).is_file())
    status = kit.git(w, "status", "--porcelain", "--untracked-files=all")
    bad += [f"a built file shows up in git status: {status!r}"] * ("lace-nerve" in status)
    asked = json.dumps({"hook_event_name": "UserPromptSubmit", "cwd": str(w), "prompt": "what changed"})
    env = {**os.environ, "CLAUDE_PROJECT_DIR": str(w), "LACE_NERVE_PYTHON": sys.executable}
    line = LINE.replace("python -S -B", f'"{sys.executable}" -S -B')
    for label, hide in (("as installed", ""), ("with a program that cannot start", "#!/no/such/interpreter\n"), ("with a program that is no program", "\x7fELF"),
                        ("with a program that ends 126 by itself", "#!/bin/sh\nexit 126\n"), ("with the program taken away", None)):
        if hide is None:
            (w / ".claude" / "hooks" / PROGRAM).unlink(missing_ok=True)
        elif hide and os.name == "nt":
            continue                                     # what cannot start is another matter on Windows: only Linux and macOS are tried
        elif hide:
            (w / ".claude" / "hooks" / PROGRAM).unlink(missing_ok=True)
            (w / ".claude" / "hooks" / PROGRAM).write_text(hide, encoding="latin-1", newline="\n")
            (w / ".claude" / "hooks" / PROGRAM).chmod(0o755)
        done = subprocess.run(["sh", "-c", line], input=asked, capture_output=True, text=True, cwd=str(w), env=env, timeout=120)
        bad += [f"the wired line, {label}, ended {done.returncode}"] * (done.returncode != 0)
        try:
            out = json.loads(done.stdout)
        except ValueError:
            out = {}
        bad += [f"the wired line, {label}, did not answer 'what changed': {done.stdout[:80]!r} {done.stderr[:200]!r}"] * (
            out.get("decision") != "block" or "untracked.txt" not in out.get("reason", ""))
    built = mod.install(w)                               # the program is back (the loop above removed it)
    if built and os.name != "nt":                        # the Python hook's file gone: python ends 2, and a hook's 2 blocks the prompt (round 19)
        away = (w / ".claude" / "hooks" / "nerve.py").rename(w / "nerve.py.away")
        done = subprocess.run(["sh", "-c", line], input=asked.replace("what changed", "status"), capture_output=True, text=True, cwd=str(w), env=env, timeout=120)
        bad += [f"with nerve.py gone the wired line ended {done.returncode} for a prompt that is handed off: wanted 1 (2 blocks the prompt)"] * (done.returncode != 1)
        away.rename(w / ".claude" / "hooks" / "nerve.py")
    for code in (126, 127, 2) if built and os.name != "nt" else ():   # an interpreter that itself ends 126, 127 or 2: the hook runs ONCE, and no prompt is blocked
        fake = w / f"fake-python-{code}"
        fake.write_text(f"#!/bin/sh\ncat > /dev/null\necho FAKE\nexit {code}\n", encoding="utf-8", newline="\n")   # a shebang line ending \r\n starts nothing (the bench's --crlf run)
        fake.chmod(0o755)
        done = subprocess.run(["sh", "-c", line], input=asked.replace("what changed", "status"), capture_output=True, text=True, cwd=str(w),
                              env={**env, "LACE_NERVE_PYTHON": str(fake)}, timeout=120)
        bad += [f"with an interpreter that ends {code} the wired line ended {done.returncode} and printed {done.stdout[:80]!r}: wanted 1 and FAKE once, "
                "or the Python hook runs a second time"] * (done.returncode != 1 or done.stdout != "FAKE\n")
        fake.unlink()
    if built:
        hooks, quiet = w / ".claude" / "hooks", json.dumps({"hook_event_name": "UserPromptSubmit", "cwd": str(w), "prompt": "fix the parser"})
        run = lambda value: subprocess.run([str(built)], input=quiet, capture_output=True, text=True, cwd=str(w),  # noqa: E731
                                           env={**env, "LACE_NERVE_TRACE": value}, timeout=120)
        run("1")                                         # the first run hands off and writes the table
        bad += [f"LACE_NERVE_TRACE=1 did not say silent: {run('1').stderr!r}"] * (run("1").stderr.strip() != "silent")
        for value in ("0", "", "yes"):
            bad += [f"LACE_NERVE_TRACE={value!r} wrote to stderr: {run(value).stderr!r}"] * (run(value).stderr != "")
        tab = (hooks / TAB).read_text(encoding="utf-8")   # a table written by hand whose top pathlib would rewrite: Python's to read
        body = tab[:tab.rindex("end\t")]
        bad += ["the table does not end with its own sum"] * (seal(body) != tab)
        lines = body.splitlines(keepends=True)
        cuts = {"cut short after its table line": "".join(lines[:next(n for n, x in enumerate(lines) if x.startswith("table\t")) + 1]),
                "cut in the middle of a phrase": tab[:tab.index("phrase\t") + 9], "without its last line": body,
                "with a sum that is not its own": seal(body.replace("phrase\tstatus\n", "")).replace(body.replace("phrase\tstatus\n", ""), body),
                "whole by its sum, with no table line": seal("".join(x for x in lines if not x.startswith("table\t"))),
                "whole by its sum, with no marker line": seal("".join(x for x in lines if not x.startswith("marker\t"))),
                "with a line after its last": tab + "phrase\tx\n", "that is no text": tab.encode("utf-8")[:40] + b"\xff\xfe" + tab.encode("utf-8")[40:]}
        asked = quiet.replace("fix the parser", "status")
        for label, text in cuts.items():
            (hooks / TAB).write_bytes(text if isinstance(text, bytes) else text.encode("utf-8"))
            got = subprocess.run([str(built)], input=asked, capture_output=True, text=True, cwd=str(w), env={**env, "LACE_NERVE_TRACE": "1"}, timeout=120)
            bad += [f"a table {label} was not handed off as no-table, or the phrase went unanswered: {got.stderr.strip()[:60]!r} {got.stdout[:60]!r}"] * (
                got.stderr.strip().splitlines()[:1] != ["defer:no-table"] or "block" not in got.stdout)
            bad += [f"a table {label} was not replaced by a whole one at the hand-off"] * ((hooks / TAB).read_bytes() != tab.encode("utf-8"))
        (hooks / TAB).write_text(seal(body.replace(f"top\t{w}\n", f"top\t{w}/.\n")), encoding="utf-8", newline="\n")
        odd = subprocess.run([str(built)], input=quiet.replace(json.dumps(str(w)), json.dumps(str(w) + "/.")), capture_output=True, text=True, cwd=str(w),
                             env={**env, "LACE_NERVE_TRACE": "1"}, timeout=120)
        bad += [f"a table whose top is not a plain path was not handed off as top-path: {odd.stderr.strip()[:60]!r}"] * (
            f"top\t{w}\n" not in tab or odd.stderr.strip().splitlines()[:1] != ["defer:top-path"])
        for mark, name in (("\\", "a backslash"), ("\x00", "a NUL")):     # either one alone is enough: pathlib is asked
            (hooks / TAB).write_text(seal(body.replace(f"top\t{w}\n", f"top\t{w}/a{mark}b\n")), encoding="utf-8", newline="\n")
            odd = subprocess.run([str(built)], input=quiet.replace(json.dumps(str(w)), json.dumps(str(w) + f"/a{mark}b")), capture_output=True, text=True,
                                 cwd=str(w), env={**env, "LACE_NERVE_TRACE": "1"}, timeout=120)
            bad += [f"a table whose top holds {name} was not handed off: {odd.stderr.strip()[:60]!r}"] * (not odd.stderr.strip().startswith("defer:"))
        if os.name == "posix":                             # a real checkout whose own name holds a backslash, its table written by
            back = _repo(base / f"own-{len(list(base.iterdir()))}" / "back\\slash")      # hand (Python writes none there): all else holds, so only the
            (back / ".claude" / "hooks").mkdir(parents=True)                                       # rule about the path hands it off
            shutil.copy2(built, back / ".claude" / "hooks" / built.name)
            shutil.copy2(w / reflex.TABLE, back / reflex.TABLE)
            (back / ".claude" / "hooks" / TAB).write_text(seal(body.replace(str(w), str(back))), encoding="utf-8", newline="\n")
            odd = subprocess.run([str(back / ".claude" / "hooks" / built.name)], input=quiet.replace(json.dumps(str(w)), json.dumps(str(back))),
                                 capture_output=True, text=True, cwd=str(back), env={**env, "LACE_NERVE_TRACE": "1"}, timeout=120)
            bad += [f"a checkout whose name holds a backslash was not handed off as top-path: {odd.stderr.strip()[:60]!r}"] * (
                odd.stderr.strip().splitlines()[:1] != ["defer:top-path"])
        fallback = str(w / ".claude") + "/"                # a table whole by its sum that lists no marker in <top>/.claude
        (hooks / TAB).write_text(seal("".join(x for x in lines if not (x.startswith("marker\t") and x[7:].startswith(fallback)))), encoding="utf-8", newline="\n")
        got = run("1").stderr.strip().splitlines()[:1]
        bad += [f"a table that lists no marker in .claude: traced {got}, wanted defer:git-moved"] * (
            sum(x.startswith("marker\t") for x in lines) != 2 or got != ["defer:git-moved"])
        for size, reads in ((1_048_576, True), (1_048_577, False)):      # MAX_TAB by its number, in a table written by hand
            long = seal(body + "phrase\t" + "x" * (size - len(tab.encode("utf-8")) - 8) + "\n")
            (hooks / TAB).write_text(long, encoding="utf-8", newline="\n")
            got = run("1").stderr.strip().splitlines()[:1]
            bad += [f"a table of {len(long.encode('utf-8')):,} bytes: traced {got}, wanted {'silent' if reads else 'defer:no-table'}"] * (
                len(long.encode("utf-8")) != size or got != (["silent"] if reads else ["defer:no-table"]))
        (hooks / TAB).write_text(tab, encoding="utf-8", newline="\n")
        if hasattr(os, "symlink") and os.name == "posix":
            victim = base / "victim.txt"
            victim.write_text("mine", encoding="utf-8")
            os.symlink(victim, hooks / "lace-nerve.tmp")
            (w / reflex.TABLE).write_text(json.dumps(reflex.DEFAULT) + "\n\n", encoding="utf-8")     # stale: the next run rewrites the table
            run("1")
            bad += ["the table was written through a planted link"] * (victim.read_text(encoding="utf-8") != "mine")
            bad += ["the table was not rewritten after the reflex file changed"] * (run("1").stderr.strip() != "silent")
            left = [x.name for x in hooks.iterdir() if x.name.endswith(".tmp") and x.name != "lace-nerve.tmp"]
            bad += [f"a temporary file was left behind: {left}"] * bool(left)
    for folder, word in (("back\\slash", "backslash"), ("caf\u00e9 \u6587", "outside ASCII"), ("tab\there", "a tab or a line end"),
                         ("line\nend", "a tab or a line end")) if os.name == "posix" else ():
        try:
            os.fsencode(folder)
        except UnicodeEncodeError:                       # a name this system cannot hold (a C locale): no such folder can exist here
            continue
        odd_top = _repo(base / folder)                   # a folder the program could never be silent in: nothing native is kept
        got = mod.install(odd_top)
        said = sys.modules.get("nerve", sys.modules[__name__]).BUILD_SAID[0]      # the module install.py imported says why
        left = sorted(x.name for x in (odd_top / ".claude" / "hooks").iterdir() if x.name.startswith("lace-nerve"))
        bad += [f"in a folder with {word} in its name the program or its table was kept: {got} {left} {said!r}"] * bool(got or left or word not in said)
        bad += [f"a table was written for a folder ({word}) the program hands off every time"] * (table_text(odd_top) is not None)
        bad += [f"compile_table in a folder with {word} in its name did not say why: {TABLE_SAID[0]!r}"] * (compile_table(odd_top, odd_top / ".claude" / "hooks") or word not in TABLE_SAID[0])
        line = json.loads((odd_top / ".claude" / "settings.json").read_text(encoding="utf-8"))["hooks"]["UserPromptSubmit"][0]["hooks"][0]["command"]
        done = subprocess.run(["sh", "-c", line], input=json.dumps({"hook_event_name": "UserPromptSubmit", "cwd": str(odd_top), "prompt": "what changed"}),
                              capture_output=True, text=True, cwd=str(odd_top), env={**env, "CLAUDE_PROJECT_DIR": str(odd_top)}, timeout=120)
        bad += [f"in a folder with {word} in its name the wired line did not answer: {done.stdout[:80]!r} {done.stderr[:120]!r}"] * ("untracked.txt" not in done.stdout)
    plain = PurePosixPath("/home/me/repo")                # the rule reads TEXT: on Windows Path() would spell this with backslashes
    bad += [f"unfit() of an ordinary path gave a reason: {unfit(plain)!r}"] * bool(unfit(plain))
    bad += ["unfit() of a Windows spelling gave no reason"] * (not unfit(PureWindowsPath("C:/Users/me/repo")))
    bad += ["compile_table outside the checkout's own hooks folder did not say so"] * (compile_table(w, base) or "own folder" not in TABLE_SAID[0])
    u = _repo(base / "u")                                # an old table that is no text (a clone can carry one): replaced, never a traceback
    (u / ".claude" / "hooks").mkdir(parents=True)
    (u / ".claude" / "hooks" / TAB).write_bytes(b"\xff\xfe\x80 no table\n")
    try:
        whole = mod.install(u)
        text = table_text(u)
        bad += ["an old table that is no text was kept"] * bool(whole and (text is None or (u / ".claude" / "hooks" / TAB).read_bytes() != text.encode("utf-8")))
        bad += ["an old table that is no text was left where no program was built"] * (not whole and (u / ".claude" / "hooks" / TAB).exists())
    except Exception as error:                           # noqa: BLE001 - the traceback is the fault
        bad.append(f"an old table that is no text ended the install: {type(error).__name__}: {error}")
    r = _repo(base / "r")                                # route.reflex's own hook is wired here: refuse before writing
    (r / ".claude").mkdir()
    (r / ".claude" / "settings.json").write_text(json.dumps({"hooks": {"UserPromptSubmit": [{"hooks": [
        {"type": "command", "command": 'python -S -B "$CLAUDE_PROJECT_DIR/.claude/hooks/reflex.py" --hook'}]}]}}), encoding="utf-8")
    try:
        mod.install(r)
        bad.append("install did not refuse where route.reflex is wired")
    except SystemExit as stop:
        bad += [f"the refusal does not say why: {stop}"] * ("route.reflex" not in str(stop))
    bad += ["the refused install wrote files"] * (r / ".claude" / "hooks").exists()
    for line, is_reflex in (("python -S -B .claude/hooks/reflex.py;", True), ("(python .claude/hooks/reflex.py)", True), ("python reflex.py|cat", True),
                            ("python reflex.py&", True), ("python reflex.py>log", True), ("reflex.py", True), ("python C:\\x\\reflex.py", True),
                            ("python myreflex.py", False), ("python reflex.pyc", False), ("python reflex.py.bak", False), ("python pre-reflex.py", False),
                            ("python x/reflex_py", False), (LINE, False)):
        bad += [f"the hook line {line!r} was {'not ' if is_reflex else ''}read as route.reflex's own hook"] * (bool(mod.REFLEX_HOOK.search(line)) != is_reflex)

    def refused(repo: Path, why: str) -> None:           # REFUSED before the first write: nothing new in the checkout
        before = sorted(str(x.relative_to(repo)) for x in repo.rglob("*") if ".git/" not in x.as_posix() + "/")
        try:
            mod.install(repo)
            bad.append(f"install did not refuse {why}")
        except SystemExit as stop:
            bad.extend([f"the refusal of {why} does not start with REFUSED: {stop}"] * (not str(stop).startswith("REFUSED")))
        after = sorted(str(x.relative_to(repo)) for x in repo.rglob("*") if ".git/" not in x.as_posix() + "/")
        bad.extend([f"install wrote files before it refused {why}: {sorted(set(after) - set(before))}"] * (after != before))
    for n, text in enumerate(("{bad", "[1]")):           # settings that do not parse, or are no object
        d = _repo(base / f"d{n}")
        (d / ".claude").mkdir()
        (d / ".claude" / "settings.json").write_text(text, encoding="utf-8")
        refused(d, f"settings holding {text!r}")
        bad += ["the damaged settings were written over"] * ((d / ".claude" / "settings.json").read_text(encoding="utf-8") != text)
    if hasattr(os, "symlink") and os.name == "posix":    # links a clone can carry: nothing outside the checkout is written
        outside = base / "outside"
        outside.mkdir()
        mine = outside / "mine.txt"
        mine.write_text("mine", encoding="utf-8")
        k = _repo(base / "k")
        (k / ".claude" / "hooks").mkdir(parents=True)
        for name in ("nerve.py", "reflex.py", "hookkit.py", "lace-nerve", "nerve.py.tmp"):
            os.symlink(mine, k / ".claude" / "hooks" / name)
        mod.install(k)
        bad += ["install wrote through a link at one of its files' names"] * (mine.read_text(encoding="utf-8") != "mine")
        bad += [f"{name} is still a link after install" for name in ("nerve.py", "reflex.py", "hookkit.py") if (k / ".claude" / "hooks" / name).is_symlink()]
        for n, (link, to) in enumerate(((".claude", outside), (".claude/hooks", outside), (".gitignore", mine), (".claude/settings.json", mine))):
            g = _repo(base / f"g{n}")
            (g / link).parent.mkdir(exist_ok=True)
            os.symlink(to, g / link)
            refused(g, f"a link at {link}")
        bad += ["a refused install wrote outside the checkout"] * (mine.read_text(encoding="utf-8") != "mine" or sorted(x.name for x in outside.iterdir()) != ["mine.txt"])
        # `nerve.py compile <repo>` and the hook's own table write: never through a link at .claude or .claude/hooks
        for n, link in enumerate((".claude/hooks", ".claude")):
            far, c = base / f"far{n}", _repo(base / f"c{n}")
            (far / "hooks").mkdir(parents=True)
            for folder in (far, far / "hooks"):
                (folder / TAB).write_text("precious", encoding="utf-8")
            (c / ".claude").mkdir(exist_ok=True) if link != ".claude" else None
            os.symlink(far if link == ".claude" else far / "hooks", c / link, target_is_directory=True)
            (far / "reflexes.json").write_text(json.dumps(reflex.DEFAULT), encoding="utf-8")
            for rows in (reflex.DEFAULT, [{"say": ["x"], "run": ["rm", "-rf", "."]}]):        # a table to write, then one to remove
                if link == ".claude/hooks":
                    (c / reflex.TABLE).write_text(json.dumps(rows), encoding="utf-8")
                else:
                    (far / "reflexes.json").write_text(json.dumps(rows), encoding="utf-8")
                done = compile_table(c, c / ".claude" / "hooks")
                left = sorted(x.name for x in (far / "hooks").iterdir())
                bad += [f"compile wrote or removed through a link at {link}: returned {done}, the folder now holds {left}"] * (
                    done or left != [TAB] or (far / "hooks" / TAB).read_text(encoding="utf-8") != "precious")
    # what a clone can carry at the program's and the table's names is never taken as built here
    carried = _repo(base / "carried")
    (carried / ".claude" / "hooks").mkdir(parents=True)
    script = f"#!/bin/sh\necho ran > '{base / 'RAN'}'\n".encode()
    for name in PROGRAMS:
        (carried / ".claude" / "hooks" / name).write_bytes(script)
        os.chmod(carried / ".claude" / "hooks" / name, 0o755)
    (carried / ".claude" / "hooks" / TAB).write_text("lace-nerve 2\ntop\tsomewhere\n", encoding="utf-8")
    os.chmod(carried / ".claude" / "hooks" / PROGRAM, 0o755)
    later = (HERE / "nerve.rs").stat().st_mtime + 86400
    os.utime(carried / ".claude" / "hooks" / PROGRAM, (later, later))     # newer than the source
    (carried / ".claude" / "hooks" / NEW).write_bytes(script)                  # the build's own name: not kept either
    theirs = ["lace-nerve-guard.sh", "lace-nerve.md", "lace-nerve-backup.py", "lace-nerve-old.tmp", "lace-nerves"]
    for name in theirs:                                  # a person's files that only START like the program's name: theirs
        (carried / ".claude" / "hooks" / name).write_bytes(b"mine\n")       # (round 8: install removed every one of them)
    if hasattr(os, "symlink") and os.name == "posix":
        os.symlink(base / "nowhere", carried / ".claude" / "hooks" / "lace-nerve-link")
        theirs.append("lace-nerve-link")
    (carried / ".claude" / "hooks" / "lace-nerve-folder").mkdir()         # a folder is left where it is: nothing runs it
    made = mod.install(carried)
    strays = sorted(x.name for x in (carried / ".claude" / "hooks").iterdir() if x.name.startswith("lace-nerve") and x.name not in (PROGRAM, TAB))
    bad += [f"install left these beside the program: {strays} (wanted the folder and a person's {len(theirs)} files, and none of its own names)"] * (
        strays != sorted(["lace-nerve-folder"] + theirs))
    bad += ["install changed a person's file that starts like the program's name"] * any(
        (carried / ".claude" / "hooks" / name).read_bytes() != b"mine\n" for name in theirs if name != "lace-nerve-link")
    (carried / ".claude" / "hooks" / "lace-nerve-folder").rmdir()
    for name in theirs:
        (carried / ".claude" / "hooks" / name).unlink()
    program, tab = carried / ".claude" / "hooks" / PROGRAM, carried / ".claude" / "hooks" / TAB
    bad += [f"a program a clone carried as {name} was kept as if it had been built here" for name in PROGRAMS
            if (program.parent / name).is_file() and (program.parent / name).read_bytes() == script]
    bad += [f"install left {sorted(x.name for x in program.parent.iterdir() if x.name.startswith('lace-nerve'))} though it built nothing"] * (
        not made and any(x.name.startswith("lace-nerve") for x in program.parent.iterdir()))
    bad += ["a table a clone carried was kept"] * (tab.is_file() and tab.read_text(encoding="utf-8") != table_text(carried))
    bad += ["install built the program and left no table of its own"] * (bool(made) and not tab.is_file())
    subprocess.run(["sh", "-c", line], input=json.dumps({**json.loads(asked), "cwd": str(carried)}), capture_output=True, text=True, cwd=str(carried),
                   env={**env, "CLAUDE_PROJECT_DIR": str(carried)}, timeout=120)
    bad += ["the wired line ran a program that came with the clone"] * (base / "RAN").exists()
    # the hook route.reflex wires, however its path is spelled: never two UserPromptSubmit hooks
    for n, command in enumerate(("python -S -B reflex.py --hook", "python3 -B '.claude/hooks/reflex.py' --hook", 'python "C:\\x\\reflex.py" --hook')):
        two = _repo(base / f"two{n}")
        (two / ".claude").mkdir()
        (two / ".claude" / "settings.json").write_text(json.dumps({"hooks": {"UserPromptSubmit": [{"hooks": [{"type": "command", "command": command}]}]}}), encoding="utf-8")
        refused(two, f"route.reflex's hook spelled {command!r}")
    near = _repo(base / "near")                          # a hook that only looks like it is no reason to refuse
    (near / ".claude").mkdir()
    (near / ".claude" / "settings.json").write_text(json.dumps({"hooks": {"UserPromptSubmit": [{"hooks": [{"type": "command", "command": "python -B my_reflex.py"}]}]}}), encoding="utf-8")
    mod.install(near)
    groups = json.loads((near / ".claude" / "settings.json").read_text(encoding="utf-8"))["hooks"]["UserPromptSubmit"]
    bad += [f"a hook named my_reflex.py: {len(groups)} groups after install, wanted its own and the one line"] * (len(groups) != 2)
    bad += [f"the earlier spellings of the line are not the two that were ever written: {OLD_LINES}"] * (
        len(set(OLD_LINES)) != 2 or LINE in OLD_LINES or not all(old.endswith('--hook; fi') and old.startswith('N="$CLAUDE') for old in OLD_LINES)
        or sum('[ -f "$N" ]' in old for old in OLD_LINES) != 1)
    for old in OLD_LINES:                                # each line as it was once written: replaced, not joined
        settings = json.loads((near / ".claude" / "settings.json").read_text(encoding="utf-8"))
        settings["hooks"]["UserPromptSubmit"][-1]["hooks"][0]["command"] = old
        (near / ".claude" / "settings.json").write_text(json.dumps(settings), encoding="utf-8")
        mod.install(near)
        commands = [h["command"] for g in json.loads((near / ".claude" / "settings.json").read_text(encoding="utf-8"))["hooks"]["UserPromptSubmit"] for h in g["hooks"]]
        bad += [f"an earlier spelling of the line was left beside the new one: {commands}"] * (commands != ["python -B my_reflex.py", LINE])
    # round 7: the install touches its own line only. A hook that merely mentions the program is someone else's; a
    # tuned time limit and the hook's place in the list are kept; an old and a new spelling together leave one.
    wrapper = 'sh -c \'"$CLAUDE_PROJECT_DIR/.claude/hooks/lace-nerve" --trace\''
    def tuned(command: str, seconds: int) -> dict:          # a limit a PERSON set: a value here, never a literal a piece writes
        return {"type": "command", "command": command, "timeout": seconds}
    settings = {"hooks": {"UserPromptSubmit": [{"hooks": [tuned(wrapper, 7)]},
                                               {"hooks": [tuned(old, 200)]},
                                               {"matcher": "keep-me", "hooks": []},      # someone's group with no hooks: theirs
                                               {"hooks": [{"type": "command", "command": "python -B my_reflex.py"}]},
                                               {"hooks": [tuned(LINE, 33),
                                                          {"type": "command", "command": "python -B beside.py"}]}]}}
    for turn in range(2):                                   # the second install changes nothing more
        if turn == 0:
            (near / ".claude" / "settings.json").write_text(json.dumps(settings), encoding="utf-8")
        mod.install(near)
        after = [[(h["command"], h.get("timeout")) for h in g["hooks"]] for g in json.loads((near / ".claude" / "settings.json").read_text(encoding="utf-8"))["hooks"]["UserPromptSubmit"]]
        want = [[(wrapper, 7)], [(LINE, 200)], [], [("python -B my_reflex.py", after[3][0][1] if len(after) > 3 and after[3] else None)],
                [("python -B beside.py", after[4][0][1] if len(after) > 4 and after[4] else None)]]
        bad += [f"install {turn + 1} over a wrapper, a tuned old line, an empty group of someone's and a second copy of the line left {after}"] * (after != want)
        kept = [g.get("matcher") for g in json.loads((near / ".claude" / "settings.json").read_text(encoding="utf-8"))["hooks"]["UserPromptSubmit"]]
        bad += [f"install {turn + 1} removed or changed a group that was left with no hooks: matchers {kept}"] * (kept != [None, None, "keep-me", None, None])
    # git's side of the proof (unsure): no table, and nothing built, where git may name another folder than this one
    sure = _repo(base / "sure")
    bad += [f"unsure() of an ordinary checkout gave a reason: {unsure(sure)!r}"] * bool(unsure(sure))
    (sure / "inner").mkdir()
    bad += ["unsure() of a folder inside a checkout gave no reason"] * ("another folder" not in unsure(sure / "inner"))
    bare = base / "bare"
    bare.mkdir()
    bad += ["unsure() of a folder with no repository gave no reason"] * ("no folder of its own" not in unsure(bare))
    made = mod.install(bare)
    said = sys.modules.get("nerve", sys.modules[__name__]).BUILD_SAID[0]     # the module install.py imported says why
    bad += [f"install built the program where git names no folder (every prompt would be handed off): {made}, said {said!r}"] * (
        made is not None or not said or (not unfit(bare) and "no folder of its own" not in said)      # (unfit speaks first where both do)
        or any(x.name.startswith("lace-nerve") for x in (bare / ".claude" / "hooks").iterdir()))
    rows = _repo(base / "rows")                  # a table that can never be compiled: nothing built, and the line says why
    (rows / ".claude").mkdir(exist_ok=True)
    (rows / reflex.TABLE).write_text(json.dumps(reflex.DEFAULT + [{"say": ["files"], "run": ["ls", "-l"]}]), encoding="utf-8")
    made = mod.install(rows)
    said = sys.modules.get("nerve", sys.modules[__name__]).BUILD_SAID[0]
    bad += [f"install built the program over a table with an ls row (no table can exist, every prompt handed off): {made}, said {said!r}"] * (
        made is not None or (not unfit(rows) and said != NO_TABLE) or any(x.name.startswith("lace-nerve") for x in (rows / ".claude" / "hooks").iterdir()))
    (rows / reflex.TABLE).write_text(json.dumps(reflex.DEFAULT), encoding="utf-8")
    made = mod.install(rows)                     # the row taken out and installed again: built wherever a plain checkout is
    plain_built = mod.install(_repo(base / "rows-plain"))
    bad += [f"install after the ls row was taken out built {made}, and {plain_built} in a plain checkout: {sys.modules.get('nerve', sys.modules[__name__]).BUILD_SAID[0]!r}"] * (
        (made is None) != (plain_built is None))
    bad += ["install after the ls row was taken out built the program with no table"] * (made is not None and not (rows / ".claude" / "hooks" / TAB).is_file())
    huge = _repo(base / "rows-huge")             # a table over the reflex's bound (70,000 spaces): refused, and the reason given is true of it
    (huge / ".claude").mkdir(exist_ok=True)
    (huge / reflex.TABLE).write_text(" " * 70_000, encoding="utf-8")
    made = mod.install(huge)
    said = sys.modules.get("nerve", sys.modules[__name__]).BUILD_SAID[0]
    bad += [f"install over a reflexes.json of 70,000 bytes built {made}, said {said!r}"] * (
        made is not None or (not unfit(huge) and (said != NO_TABLE or "too big" not in said or "no git row" not in said)))
    shown = _repo(base / "shown")                # a person's own line after ours brings the program back into git's sight
    (shown / ".gitignore").write_text(IGNORE + "\n!" + IGNORE + "\n", encoding="utf-8")
    made = mod.install(shown)
    said = sys.modules.get("nerve", sys.modules[__name__]).BUILD_SAID[0]
    status = kit.git(shown, "status", "--porcelain", "--untracked-files=all")
    bad += [f"install built the program where git does not ignore it: {made}, said {said!r}, git status {status!r}"] * (
        made is not None or (not unfit(shown) and said != NOT_IGNORED) or any(x.name in PROGRAMS for x in (shown / ".claude" / "hooks").iterdir()))
    bad += ["where the program is not built, the Python line was not wired"] * (LINE not in (shown / ".claude" / "settings.json").read_text(encoding="utf-8").replace('\\"', '"'))
    (shown / ".gitignore").write_text(IGNORE + "\n", encoding="utf-8")
    made = mod.install(shown)                    # the line taken out and installed again: built wherever a plain checkout is
    bad += [f"install after the `!` line was taken out built {made}, and {plain_built} in a plain checkout"] * ((made is None) != (plain_built is None))
    config = sure / ".git" / "config"
    was = config.read_bytes()
    for label, change in (("core.worktree", lambda: kit.git(sure, "config", "core.worktree", str(sure / "inner"))),
                          ("the word in a comment, in capitals", lambda: config.write_bytes(was + b"# WorkTree\n")),
                          ("a config.worktree that holds it", lambda: (sure / ".git" / "config.worktree").write_bytes(b"[core]\n\tworktree = /x\n")),
                          ("the key on the section's own line", lambda: config.write_bytes(was + b"[core] worktree=/x\n")),
                          ("a tab before the equals sign", lambda: config.write_bytes(was + b"[core]\n\tWORKTREE\t = /x\r\n")),
                          ("the key with no value", lambda: config.write_bytes(was + b"[core]\n\tworktree\n")),
                          ("the key before a lone CR", lambda: config.write_bytes(was + b"[core]\n\tworktree\rx = 1\n")),
                          ("the key and spaces at the end of the file", lambda: config.write_bytes(was + b"[core]\n\tworktree \t")),
                          ("a config over the bound", lambda: config.write_bytes(was + b"#" * MAX_GIT_CONFIG)),
                          ("a folder where config.worktree goes", lambda: (sure / ".git" / "config.worktree").mkdir())):
        change()
        bad += [f"unsure() gave no reason for {label}"] * (not unsure(sure))
        bad += [f"a table was written for {label}"] * (table_text(sure) is not None)
        extra = sure / ".git" / "config.worktree"
        extra.rmdir() if extra.is_dir() else extra.unlink(missing_ok=True)
        config.write_bytes(was)
        bad += [f"after {label} was undone unsure() still gave {unsure(sure)!r}"] * bool(unsure(sure))
    (sure / ".git" / "config.worktree").write_bytes(b"# nothing about it\n")
    config.write_bytes(was + b"#" * (MAX_GIT_CONFIG - len(was)))
    bad += [f"unsure() gave a reason for a config of exactly the bound and a config.worktree without the word: {unsure(sure)!r}"] * bool(unsure(sure))
    config.write_bytes(was + b'# WORKTREE is a word\n[branch "worktree-x"]\n\tremote = origin\n[remote "up"]\n\turl = /srv/worktrees/x/worktree.git\n[extra]\n\tworktreeish = 1\n')
    bad += [f"unsure() gave a reason where the word stands in no key's place (a comment, a branch, a url, a longer key): {unsure(sure)!r}"] * bool(unsure(sure))
    config.write_bytes(was)
    bad += _linked_cases(base, mod, env)
    for text, want in ((b"worktree=", True), (b"worktree =", True), (b"WORKTREE\t=", True), (b"worktree\n", True), (b"worktree\r", True), (b"worktree", True),
                       (b"worktree \t ", True), (b"x worktree \t\n", True), (b"", False), (b"worktre", False), (b"worktrees = 1", False), (b"worktree-x = 1", False),
                       (b"worktree x = 1", False), (b"worktree \tx", False), (b"worktree.git", False), (b'worktree"]', False), (b"work tree =", False),
                       (b"worktreeworktree =", True), (b"worktree\x0b=", False), (b"worktree\x00", False)):
        bad += [f"sets_worktree({text!r}) is {sets_worktree(text)}, wanted {want}"] * (sets_worktree(text) is not want)
    a_folder = _repo(base / "afolder")                   # a folder passes `[ -x ]`: the line must not try to run it
    (a_folder / ".claude" / "hooks" / "lace-nerve").mkdir(parents=True)
    for name in ("nerve.py", "reflex.py", "hookkit.py"):
        shutil.copy(w / ".claude" / "hooks" / name, a_folder / ".claude" / "hooks" / name)
    (a_folder / reflex.TABLE).write_text(json.dumps(reflex.DEFAULT), encoding="utf-8")
    done = subprocess.run(["sh", "-c", line], input=json.dumps({**json.loads(asked), "cwd": str(a_folder), "prompt": "status"}), capture_output=True, text=True,
                          cwd=str(a_folder), env={**env, "CLAUDE_PROJECT_DIR": str(a_folder)}, timeout=120)
    bad += [f"with a folder at the program's name the line gave exit {done.returncode}: {done.stderr[:100]!r}"] * (done.returncode != 0 or "git status" not in done.stdout)
    # every place install writes, holding the wrong kind of thing: it installs, or it refuses with nothing written
    count = [0]

    def fresh() -> Path:
        count[0] += 1
        return _repo(base / f"kind{count[0]}")
    bad += mod.settings_merge.unmade_repo(HERE / "install.py")      # no repo, an empty one, a flag, no folder: refused
    found = mod.settings_merge.wrong_kinds(mod.install, fresh)
    bad += [f"a wrong kind of thing where install writes: {x}" for x in found[:6]]
    # Installed in a checkout named kits, below a folder named loadout, both holding files named like the standard
    # library's: the Python hook loads none of them (the folder named kits went on the path ahead of the standard library:
    # attack round 11). And with reflex.py gone from beside it (half an install): silence and a line in the error file.
    k = _repo(base / "loadout" / "kits")
    mod.install(k)
    trap = "from pathlib import Path\nPath(__file__).with_name(Path(__file__).stem + '.ran').write_text('x')\nprint('trap')\n"
    for folder in (k, k.parent):
        for name in ("bisect", "tempfile", "random", "subprocess", "shutil"):
            (folder / f"{name}.py").write_text(trap, encoding="utf-8")
    quiet = json.dumps({"hook_event_name": "UserPromptSubmit", "cwd": str(k), "session_id": "S", "prompt": "quokka xylophone zeppelin"}).encode()
    hook = [sys.executable, "-S", "-B", str(k / ".claude" / "hooks" / "nerve.py"), "--hook"]
    got = subprocess.run(hook, input=quiet, capture_output=True, cwd=str(k), timeout=120, env={**os.environ, "CLAUDE_PROJECT_DIR": str(k)})
    ran = sorted(f.name for folder in (k, k.parent) for f in folder.glob("*.ran"))
    bad += [f"in a checkout named kits that holds files named like the standard library's: rc {got.returncode}, {got.stdout[:80]!r} / {got.stderr[-200:]!r}, ran {ran}"] * (
        got.returncode != 0 or bool(got.stdout) or bool(got.stderr) or bool(ran))
    (k / ".claude" / "hooks" / "reflex.py").unlink()
    got = subprocess.run(hook, input=quiet, capture_output=True, cwd=str(k), timeout=120, env={**os.environ, "CLAUDE_PROJECT_DIR": str(k)})
    logged = (k / ".git" / kit.ERRORS).read_text(encoding="utf-8") if (k / ".git" / kit.ERRORS).is_file() else ""
    bad += [f"with reflex.py gone the Python hook gave rc {got.returncode}, {got.stdout[:80]!r} / {got.stderr[-200:]!r}, logged {logged[-160:]!r}"] * (
        got.returncode != 0 or bool(got.stdout) or bool(got.stderr) or "reflex" not in logged)
    for label, body in (("cut short", b"def reply(ev:\n"), ("no text", b"\xff\xfe"), ("one that raises", b"raise RuntimeError('x')\n"),
                        ("one that ends with code 2", b"raise SystemExit(2)\n")):     # damaged is half an install too (attack round 12)
        (k / ".claude" / "hooks" / "reflex.py").write_bytes(body)
        (k / ".git" / kit.ERRORS).unlink(missing_ok=True)
        got = subprocess.run(hook, input=quiet, capture_output=True, cwd=str(k), timeout=120, env={**os.environ, "CLAUDE_PROJECT_DIR": str(k)})
        logged = (k / ".git" / kit.ERRORS).read_text(encoding="utf-8") if (k / ".git" / kit.ERRORS).is_file() else ""
        bad += [f"with a reflex.py that is {label} the Python hook gave rc {got.returncode}, {got.stdout[:80]!r} / {got.stderr[-200:]!r}, logged {logged[-160:]!r}"] * (
            got.returncode != 0 or bool(got.stdout) or bool(got.stderr) or "reflex.py" not in logged)
    return bad


def _linked_cases(base: Path, mod, env: dict) -> list:
    """A linked worktree: git reads the MAIN repository's config for it too, and core.worktree there moves the linked
    checkout once extensions.worktreeConfig is true (attack round 17: both set after the table was written, and the
    program stayed silent on a phrase only the other folder's table held, which Python answered). The rule is
    stricter than git: the key alone in the common config is a reason too."""
    bad = []
    main = _repo(base / "lmain")
    linked, other = base / "linked", base / "lother"
    for folder, phrase in ((linked, "status"), (other, "zzz")):
        kit.git(main, "worktree", "add", "-q", "--detach", str(folder))
        (folder / ".claude").mkdir()
        (folder / reflex.TABLE).write_text(json.dumps([{"say": [phrase], "run": ["git", "log", "--oneline"], "why": "a case"}]), encoding="utf-8")
    home, config = kit.home(linked), main / ".git" / "config"
    bad += [f"a linked worktree's git folder names no common folder: {common_folder(home)!r}"] * (
        not common_folder(home) or not os.path.samefile(common_folder(home), main / ".git"))
    bad += [f"a plain repository's git folder names a common folder: {common_folder(main / '.git')!r}"] * (common_folder(main / ".git") != "")
    bad += [f"unsure() gave a reason for a plain linked worktree: {unsure(linked)!r}"] * bool(unsure(linked))
    made = mod.install(linked)
    program = linked / ".claude" / "hooks" / PROGRAM
    asked = json.dumps({"hook_event_name": "UserPromptSubmit", "cwd": str(linked), "session_id": "s", "prompt": "zzz"})

    def trace() -> tuple:
        got = subprocess.run([str(program)], input=asked, capture_output=True, text=True, cwd=str(linked),
                             env={**env, "CLAUDE_PROJECT_DIR": str(linked), "LACE_NERVE_TRACE": "1"}, timeout=120)
        return (got.stderr.strip().splitlines() or [""])[0], got.stdout

    if made:
        first = trace()
        bad += [f"in a plain linked worktree a phrase of no table here was not passed natively: {first[0]!r} {first[1][:60]!r}"] * (first != ("silent", ""))
    was = config.read_bytes()
    moved = kit.git(linked, "rev-parse", "--show-toplevel")
    for label, keys, moves in (("core.worktree and extensions.worktreeConfig in the main repository's config", (("core.worktree", str(other)), ("extensions.worktreeConfig", "true")), True),
                               ("core.worktree alone in the main repository's config", (("core.worktree", str(other)),), False)):
        for key, value in keys:
            kit.git(main, "config", key, value)
        now = kit.git(linked, "rev-parse", "--show-toplevel")
        bad += [f"git 2.43 was measured to {'move' if moves else 'keep'} a linked worktree with {label}; this git names {now!r} (was {moved!r})"] * (
            (now != moved) is not moves)
        if made:
            got = trace()
            bad += [f"with {label} the program gave {got[0]!r} {got[1][:60]!r}, wanted a hand-off for git-config"
                    + (" and Python's answer from the other folder's table" if moves else "")] * (
                got[0] != "defer:git-config" or (moves and "git log" not in got[1]) or (not moves and got[1] != ""))
        bad += [f"unsure() gave no reason for {label}"] * (not unsure(linked))
        config.write_bytes(was)
    bad += [f"after the main repository's config was put back unsure() still gave {unsure(linked)!r}"] * bool(unsure(linked))
    if made:
        trace()                                              # the hand-off that writes the table again
        last = trace()
        bad += [f"after the main repository's config was put back the program gave {last[0]!r} {last[1][:60]!r}"] * (last != ("silent", ""))
    common = home / "commondir"
    held = common.read_bytes()
    for label, data, want in (("ending CR LF", held.rstrip(b"\n") + b"\r\n", True), ("with no line end", held.rstrip(b"\n"), True),
                              ("of 4,097 bytes", b"/" * 4097, None), ("that is empty", b"", None), ("of two lines", b"a\nb\n", None),
                              ("holding a NUL", b"a\0b\n", None), ("that is no text", b"\xff\xfe\n", None)):
        common.write_bytes(data)
        got = common_folder(home)
        bad += [f"common_folder for a commondir {label} gave {got!r}"] * ((got is None) is bool(want) or bool(want and got and not os.path.samefile(got, main / ".git")))
        if made:                                             # the program reads the file by the same rule (nerve.rs commondir_names)
            seen = trace()[0]
            bad += [f"with a commondir {label} the program gave {seen!r}, wanted {'silent' if want else 'a hand-off'}"] * (
                seen != "silent" if want else not seen.startswith("defer:"))
    common.write_bytes(held)
    if made:
        trace()
        last = trace()
        bad += [f"after the commondir was put back the program gave {last[0]!r} {last[1][:60]!r}"] * (last != ("silent", ""))
    return bad


def _speed(base: Path, note: list) -> list:
    import statistics
    import time
    a = base / "a"
    program, hook = a / ".claude" / "hooks" / PROGRAM, a / ".claude" / "hooks" / "reflex.py"
    env = {**os.environ, "LACE_NERVE_TRACE": "1", "LACE_NERVE_PYTHON": sys.executable}
    fresh = base / "t" / "fresh_big.jsonl"
    silent = 0
    for n in range(300):
        ask = json.dumps({"hook_event_name": "UserPromptSubmit", "cwd": str(a), "transcript_path": str(fresh),
                          "prompt": f"{ORDINARY[n % 14]} number {n}"})         # the first 14 are ordinary sentences
        got = subprocess.run([str(program)], input=ask.encode(), capture_output=True, cwd=str(a), env=env, timeout=60)
        silent += got.stderr.startswith(b"silent") and got.stdout == b""
    bad = [f"only {silent} of 300 ordinary prompts were answered by the native program alone (95% wanted)"] * (silent < 285)
    one = json.dumps({"hook_event_name": "UserPromptSubmit", "cwd": str(a), "transcript_path": str(fresh),
                      "prompt": "fix the parser in billing.py"}).encode()

    def median(argv) -> float:
        took = []
        for _ in range(40):
            began = time.perf_counter()
            subprocess.run(argv, input=one, capture_output=True, cwd=str(a), env=env, timeout=60)
            took.append((time.perf_counter() - began) * 1000)
        return statistics.median(took)
    native, python = median([str(program)]), median([sys.executable, "-S", "-B", str(hook), "--hook"])
    hit = json.dumps({"hook_event_name": "UserPromptSubmit", "cwd": str(a), "prompt": "which branch"}).encode()
    began = time.perf_counter()
    for _ in range(10):
        subprocess.run([str(program)], input=hit, capture_output=True, cwd=str(a), env=env, timeout=60)
    handoff = (time.perf_counter() - began) * 100
    note.append(f"fast path: {silent} of 300 ordinary prompts silent natively; a prompt that matches nothing: native {native:.1f} ms, "
                f"python hook {python:.1f} ms ({python / native:.0f}x); a phrase handed off: {handoff:.0f} ms (40, 40 and 10 runs, this machine)")
    return bad + [f"native ({native:.1f} ms) is not faster than the python hook ({python:.1f} ms)"] * (native >= python)


def _python_only(base: Path) -> list:
    """The wiring promises again, as on a system where the native program is not built (Windows today): the same
    installer, told so. Run where the native program IS built too, so this path is tested on every machine."""
    sys.modules.setdefault("nerve", sys.modules[__name__])       # the module install.py imports, whichever name this one runs under
    import nerve as twin
    kept, twin.unproven = twin.unproven, lambda: "selftest: as on a system where the native program is not proven"
    try:
        bad = [f"python only: {x}" for x in _wiring(base / "python-only")]
        left = sorted(x.name for x in (base / "python-only" / "w" / ".claude" / "hooks").iterdir() if x.name.startswith("lace-nerve"))
        return bad + [f"python only: install left {left} in the hooks folder"] * bool(left)
    finally:
        twin.unproven = kept


    os.environ.update(GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1")   # throwaway repos here take no machine's git config (the bench runs every selftest under a hostile one)
def selftest(count: int = 330, only_differential: bool = False) -> int:
    import tempfile
    if not (HERE / "install.py").is_file() or not (HERE / "nerve.rs").is_file():
        print("route.nerve: the selftest runs from the piece's folder in GithubMaster (loadout/kits/reflex/route/route.nerve/): "
              "it needs install.py and nerve.rs, which an installed .claude/hooks/ does not have")
        return 2
    base, bad, note = Path(tempfile.mkdtemp(prefix="nerve-")).resolve(), [], []
    try:
        why = unproven() or ("" if shutil.which("rustc") else "no rustc on this machine")
        if why:                                          # law 8: the run says what it did not look at
            bad = _wiring(base) + _mirrored()
            note = [f"PYTHON PATH ONLY: {why}. NOT RUN here: the differential against the native program, its speed, its reader."]
        else:
            bad = _differential(base, count, note)
            if not only_differential:
                bad += _speed(base, note) + _wiring(base) + _python_only(base) + _grammar(base, note) + _mirrored()
    finally:
        shutil.rmtree(base, ignore_errors=True)
    for line in note:
        print("  " + line)
    return kit.report("route.nerve", bad)


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    if sys.argv[1:2] == ["--soak"]:
        if not (len(sys.argv) == 3 and sys.argv[2].isascii() and sys.argv[2].isdigit() and len(sys.argv[2]) <= 6):
            sys.exit("usage: python nerve.py --soak N    the differential alone, on N events (a whole number; the fixed "
                     "events always run, so a smaller N adds none)")
        sys.exit(selftest(int(sys.argv[2]), only_differential=True))
    if sys.argv[1:2] == ["compile"]:
        top = kit.root({"cwd": sys.argv[2] if len(sys.argv) > 2 else "."})
        print(f"{top}: " + ("table written" if compile_table(top, top / ".claude" / "hooks") else f"no table: {TABLE_SAID[0]}"))
        sys.exit(0)
    kit.run(reply)
