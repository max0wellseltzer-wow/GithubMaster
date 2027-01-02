"""upstreamGHM - bring a workspace's hook copies level with GithubMaster's in one checked sync, its rulings kept.

    ghm upstream <ws>                  what a sync would do to each hook copy; changes nothing; exit 1 if any is not level
    ghm upstream <ws> --write          do it: the new copies are checked, and all are taken back when one fails a check;
                                       a selftest that does not end in its time is told (`SLOW`) and is no failed check
    ghm upstream <ws> --write --all    the harmony check also runs SessionStart, Stop, SessionEnd and PreCompact hooks
    python loadout/upstreamGHM.py --selftest

The doctor says `differs` and stops: a hook copy git tracks is the workspace's own, so it is told and never changed
(doctorGHM.fresh_copies). Bringing such copies level was done by hand, one file at a time (brain: 12 copies on
2026-12-13, 14 more on 2026-12-23, and its graph_fresh.py lost a ruling in a whole-file copy on the way). This does
that job for every copy at once. It is built from three parts that were already here:

    the doctor (doctorGHM)        which files are copies, of what, and which are kept different on purpose
                                  (SHIPPED, RENAMED, .claude/hooks/kept-local.txt and its fingerprints), plus the
                                  three shared files installers place beside the hooks (hookkit.py, ears.py, warmrun.py)
    Assay's `keep --gate`         a new copy that breaks a law the workspace's copy has always kept (it parses, it
                                  holds no conflict marker, it was never cut to half) is refused
    Forge's harmony, run by the   no hook may refuse or crash on a harmless event after the sync that it took
    physiotherapist's runner      before it

Each copy in <ws>/.claude/hooks that GithubMaster ships is one of:

    level      GithubMaster's bytes, line ends aside. Nothing to do
    kept       named in kept-local.txt, and its ruling sits on GithubMaster's copy as it is now. Nothing to do
    behind N   byte for byte GithubMaster's copy of N versions ago, so no local edit can be lost: replaced
    merge      named in kept-local.txt on an older copy: merged three ways (git merge-file; the base is the version
               the fingerprint names). Kept only when the merge is clean and all it differs from GithubMaster's by
               is the ruling: lines the workspace's copy added to, or took from, that base. kept-local.txt then
               gets the new fingerprint, its reason unchanged
    upstream   named in kept-local.txt, and the merge IS GithubMaster's copy: the ruling is upstream now. The plain
               copy is taken and its kept-local.txt line goes
    unruled    like no version GithubMaster has had, and kept-local.txt does not name it: a local edit without a
               ruling. Never written. Name it in kept-local.txt (file, fingerprint, why) or take GithubMaster's
    no ruling  named in kept-local.txt, yet the copy is GithubMaster's own, now or of N versions ago, byte for byte:
               the ruling is not in it (brain's graph_fresh.py lost one that way, in a whole-file copy). Never
               written: put the ruling back, or take its line out of kept-local.txt
    conflict   the merge has conflicts, or holds a change that is neither side's. Never written: merge it by hand
    lost base  no version here has the fingerprint kept-local.txt names (a typo, or a shallow clone). Never written

A version is any the source has had in GithubMaster's history, under each name it has had. One that a merge commit
made by joining two edits counts, and so does one from before a move that config/renames.txt records, when one
commit, or the merge that brought the move in, both touches the file and deletes its old path.
N is counted over all of them, newest commit first, those of merged branches too: it can be more than the count
along master's own line (skill-maestro's hookkit.py: behind 9, and 7 back on master's line, 2026-12-26).

A copy with uncommitted changes is never written: a sync has to be something `git checkout` can take back.

`--write` checks, in order. The first three refuse one file; the last two take the whole sync back:
    compiles   the new copy parses
    assay      `assay.py keep --gate` in a throwaway store: the copy's last versions from the workspace's history,
               then the new one. Assay is found by ASSAY_SRC, else a folder `assay` beside GithubMaster; without
               it the line says `not gated by Assay` and the sync goes on
    written    the new copies and kept-local.txt
    selftests  each written copy that has a --selftest: one that passed before and fails now. One that does not end
               is no failed one: the same selftest ends later on a busier machine, and no limit tells the two apart
               (a PC beside other sessions, 2027-01-01: one that takes 33 s alone had not ended in 158 s). So one
               that does not end in 120 s before the write, or after it in 120 s (or in 4 times the seconds its old
               one took here, when that is more), is stopped and is not checked: a `SLOW` line says so, and it
               takes nothing back. Stopped with it is what it started in its own process group (on Windows, its
               process tree); a child it put in a session of its own runs on
    harmony    every hook the settings run on PreToolUse, PostToolUse, UserPromptSubmit, Notification and
               SubagentStart (--all: every event) gets its harmless synthetic event before and after the write:
               one that exits non-zero, refuses or gives no answer in 60 s now, and did not before

A `BROKE` line names a link when it finds one: a written copy that imports a copy which was not written (refused, or
differing and left for a person), or a hook whose own copy was not written for one of those reasons and imports a
written copy. New and old then ran side by side, and the line of the copy that was not written says where to begin.
"""
from __future__ import annotations

import ast
import contextlib
import difflib
import hashlib
import json
import math
import os
import re
import subprocess
import sys
import tempfile
import time
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
GM = HERE.parent
sys.path[:0] = [str(HERE)]
LAST = 12              # versions of a copy handed to Assay before the new one (it rules at 3)
WAIT = 120             # seconds one selftest or one Assay call may take
ROOM = 4               # a copy just written is waited for this many times the seconds its old one took, when that is more than WAIT
LATE = float("inf")    # the seconds of a selftest that was stopped at its limit: it did not end, whatever the clock read
# What git hands a program it starts (a hook, `rebase --exec`, `bisect run`). With one of these a selftest's own git
# calls work on the repository it names, not on the scratch one they are made in: benchGHM.GIT_REPO_VARS, the same names.
LENT = ("GIT_DIR", "GIT_WORK_TREE", "GIT_IMPLICIT_WORK_TREE", "GIT_INDEX_FILE", "GIT_OBJECT_DIRECTORY",
        "GIT_ALTERNATE_OBJECT_DIRECTORIES", "GIT_COMMON_DIR", "GIT_PREFIX", "GIT_GRAFT_FILE", "GIT_SHALLOW_FILE",
        "GIT_NO_REPLACE_OBJECTS", "GIT_REPLACE_REF_BASE")
WRITTEN = ("behind", "merge", "upstream")
LEFT = ("unruled", "no ruling", "conflict", "lost base")       # never written: each needs a person
ORDER = ("level", "kept", *WRITTEN, *LEFT)
EVERY = ("SessionStart", "Stop", "SessionEnd", "PreCompact")     # the events --all adds to the physiotherapist's
# Files the installers place beside the hooks that no piece folder holds, so the doctor's SHIPPED does not list them
# (settings_merge.place). A newer hook beside an older one of these fails: brain's subagent_start.py, 2026-12-24.
SHARED = {"hookkit.py": "kits/hookkit.py", "ears.py": "kits/ears.py", "warmrun.py": "warmrun.py"}


def lf(data: bytes) -> bytes:
    return data.replace(b"\r\n", b"\n")


def mark(data: bytes) -> str:
    """The fingerprint kept-local.txt records (doctorGHM.fingerprint): 12 hex digits of the sha256, line ends LF."""
    return hashlib.sha256(lf(data)).hexdigest()[:12]


GIT = ("git", "-c", "core.quotepath=off", "-c", "color.ui=never", "-c", "log.showSignature=false")   # a machine's config reshapes what log prints


def git(root: Path, *words: str) -> tuple[int, bytes]:
    try:
        run = subprocess.run([*GIT, *words], cwd=root, capture_output=True)
    except OSError:
        return 127, b""
    return run.returncode, run.stdout


WALKS: dict = {}       # (checkout, its HEAD) -> every commit's changes, newest first: one walk serves every copy


def walk(root: Path) -> list[list[tuple]]:
    """Each commit's file changes as (old path, new path, new blob), newest commit first, renames told as such.

    A merge commit's changes are those over its first parent (--diff-merges, git 2.31 or newer; graph_fresh.py asks
    the same way). Plain `git log --raw` prints none for a merge, yet a merge that joins two edits of one file makes
    a version no other commit holds: brain's hookkit.py was one, and was called unruled until 2026-12-26.
    Reading merges costs time: git's log took 2.8 s here without them and 8.3 s with them, most of it its search for
    renames inside the merges' diffs. Its warning that it gave that search up on the biggest diffs is not read; the
    plain commit that did such a rename still is.
    An older git (Debian 11 ships 2.30) refuses that word and the log fails. It is then read once more with -m,
    which every git knows: a merge's changes over each of its parents. Measured here, 2026-12-26: the same 1,596
    versions of the 309 shipped sources and a tenth more rows; 31 sources list theirs in another order, so N can
    differ (skill-maestro's hookkit.py: behind 8 for behind 9). Without this second read no version was found
    there, and every copy that was not level read unruled or lost base.
    The log is read line by line, and a row many commits print is held once. A shallow clone prints its whole tree
    at each of its cuts: GithubMaster's cloud clone gave 287 MB of log, and read whole it took near 1 GB."""
    head = git(root, "rev-parse", "HEAD")[1].strip()
    if (str(root), head) not in WALKS:
        for merges in ("--diff-merges=first-parent", "-m"):
            commits, rows, code = [], {}, 127
            try:
                with subprocess.Popen([*GIT, "log", "--raw", "-M", "--no-abbrev", merges, "--format=%x01"],
                                      cwd=root, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL) as log:
                    for line in log.stdout:
                        if line.startswith(b"\x01"):
                            commits.append([])
                        elif line.startswith(b":"):
                            if line not in rows:
                                meta, _, names = line.decode("utf-8", "replace").rstrip("\r\n").partition("\t")
                                parts = meta.split()
                                old, _, new = names.partition("\t")
                                rows[line] = (old, new or old, parts[3]) if len(parts) == 5 and names else None
                            if rows[line]:
                                commits[-1].append(rows[line])
                code = log.returncode
            except OSError:
                pass
            if not code:
                break
        WALKS[(str(root), head)] = [] if code else commits
    return WALKS[(str(root), head)]


def former(root: Path, rel: str) -> list[str]:
    """The paths config/renames.txt says rel was moved from: by its own line, or by the line of a folder above it."""
    place = root / "config" / "renames.txt"
    out = []
    for line in place.read_text(encoding="utf-8", errors="replace").splitlines() if place.is_file() else []:
        old, arrow, new = (part.strip() for part in line.partition("->"))
        if arrow and old and new and not old.startswith("#") and (rel == new or rel.startswith(new + "/")):
            out.append(old + rel[len(new):])
    return out


def version_ids(root: Path, rel: str) -> list[str]:
    """git's blob id of every version of root/rel it holds, newest first, under each name it has had; each once.

    A name is kept once it is met, not swapped for the older one. The walk goes by date, not along one line of
    commits, so past a rename both names still turn up: the new one in the branch's commits that are older than the
    merge which brought the rename in, the old one in commits made beside that branch. With merges read, following
    one name at a time lost 25 versions of 11 hooks on GithubMaster's own history (2026-12-26).
    A move that also rewrote the file is a delete and an add to git, no rename (read_outline.py, 2026-12-24).
    config/renames.txt names the old path, and it is followed from the commit that deletes it."""
    names, blobs = {rel: former(root, rel)}, []          # a name -> the paths renames.txt says that name came from
    for changes in walk(root):
        for old, new, blob in [row for row in changes if row[1] in names]:
            if set(blob) != {"0"} and blob not in blobs:
                blobs.append(blob)
            for was in [old] + [path for path in names[new] if (path, path, "0" * len(blob)) in changes]:
                if was not in names:
                    names[was] = former(root, was)
    return blobs


def versions(root: Path, rel: str) -> list[bytes]:
    """Every version of root/rel that git holds, newest first, under each name it has had; each once (version_ids)."""
    blobs = version_ids(root, rel)
    if not blobs:
        return []
    try:
        run = subprocess.run(["git", "cat-file", "--batch"], cwd=root, capture_output=True, input="\n".join(blobs).encode() + b"\n")
    except OSError:
        return []
    out, data = [], run.stdout
    while data:
        header, _, data = data.partition(b"\n")
        words = header.split()
        if len(words) != 3 or words[1] != b"blob":
            break
        size = int(words[2])
        out.append(data[:size])
        data = data[size + 1:]
    return out


def below(root: Path, path: Path) -> str | None:
    """path as git names it inside the checkout at root, or None when root is no checkout or path is outside it."""
    code, top = git(root, "rev-parse", "--show-toplevel")
    try:
        return None if code else path.resolve().relative_to(Path(top.decode().strip()).resolve()).as_posix()
    except ValueError:
        return None


def uncommitted(ws: Path, path: Path) -> bool:
    """A file git tracks whose working copy is not what is committed: writing over it could not be taken back."""
    rel = below(ws, path)
    if rel is None or git(ws, "ls-files", "--error-unmatch", "--", str(path))[0]:
        return False
    return bool(git(ws, "status", "--porcelain", "--", str(path))[1].strip())


def kept_table(text: str) -> dict:
    """kept-local.txt as {file: (fingerprint, why)}; a comment or a short line is no entry (doctorGHM.kept_local)."""
    table = {}
    for line in text.splitlines():
        parts = line.split(None, 2)
        if line.strip() and not line.startswith("#") and len(parts) >= 2:
            table[parts[0]] = (parts[1], parts[2] if len(parts) > 2 else "")
    return table


def kept_text(text: str, moved: dict) -> str:
    """kept-local.txt with each file in `moved` given its new fingerprint, or its line taken out (None)."""
    out = []
    for line in text.splitlines():
        parts = line.split(None, 2)
        name = parts[0] if line.strip() and not line.startswith("#") and len(parts) >= 2 else None
        if name in moved and moved[name] is None:
            continue
        out.append(line if name not in moved else " ".join([name, moved[name], *parts[2:]]))
    return "\n".join(out) + "\n" if out else ""


def ruling(base: bytes, mine: bytes) -> tuple[Counter, Counter]:
    """What `mine` adds to `base` and takes from it, as lines counted: the shape of a ruling."""
    old, new = lf(base).decode("utf-8", "replace").splitlines(), lf(mine).decode("utf-8", "replace").splitlines()
    added, taken = Counter(), Counter()
    for tag, a, b, c, d in difflib.SequenceMatcher(None, old, new, autojunk=False).get_opcodes():
        if tag != "equal":
            taken.update(old[a:b])
            added.update(new[c:d])
    return added, taken


def three_way(mine: bytes, base: bytes, theirs: bytes) -> tuple[bytes, int]:
    """git merge-file on three texts: (the merge, how many conflicts; -1 when git could not run it)."""
    with tempfile.TemporaryDirectory(prefix="ghm-upstream-") as tmp:
        names = []
        for label, data in (("workspace", mine), ("base", base), ("GithubMaster", theirs)):
            (Path(tmp) / label).write_bytes(lf(data))
            names.append(label)
        try:
            run = subprocess.run(["git", "merge-file", "-p", *names], cwd=tmp, capture_output=True)
        except OSError:
            return b"", -1
        return run.stdout, run.returncode if 0 <= run.returncode < 128 else -1


def plan(ws: Path, source_of, root: Path) -> list[dict]:
    """One record per hook copy GithubMaster ships: {name, path, kind, note, new (the bytes to write, or None), mark
    (kept-local.txt's new fingerprint, None to drop its line; only where `named`)}. Reads only."""
    hooks = ws / ".claude" / "hooks"
    place = hooks / "kept-local.txt"
    kept = kept_table(place.read_text(encoding="utf-8", errors="replace")) if place.is_file() else {}
    rows = []
    for path in sorted(hooks.glob("*.py")) if hooks.is_dir() else []:
        source = source_of(path)
        if not source or not source.is_file():
            continue
        mine, theirs = lf(path.read_bytes()), lf(source.read_bytes())
        row = {"name": path.name, "path": path, "kind": "level", "note": "", "new": None, "named": path.name in kept}
        rows.append(row)
        gone = ("kept-local.txt names a ruling for it{}, yet the copy is GithubMaster's own {}, byte for byte: the ruling "
                "is not in it. Put the ruling back, or take its line out of kept-local.txt")
        why = f" ({kept[path.name][1]})" if kept.get(path.name, ("", ""))[1] else ""
        if mine == theirs:
            if path.name in kept:
                row.update(kind="no ruling", note=gone.format(why, "as it is now"), same=True)
            continue
        rel = below(root, source)
        older = [v for v in (versions(root, rel) if rel else []) if mark(v) != mark(theirs)]
        if path.name in kept:
            was = kept[path.name][0]
            if mark(mine) in [mark(v) for v in older]:
                back = [mark(v) for v in older].index(mark(mine)) + 1
                row.update(kind="no ruling", note=gone.format(why, f"of {back} version(s) ago"))
                continue
            if was == mark(theirs):
                row.update(kind="kept", note=f"its ruling sits on GithubMaster's copy as it is now{why}")
                continue
            base = next((v for v in older if mark(v) == was), None)
            if base is None:
                shallow = git(root, "rev-parse", "--is-shallow-repository")[1].strip() == b"true"
                row.update(kind="lost base", note=f"kept-local.txt names {was}, and no version of "
                           f"{rel or source.name} here has that fingerprint" + (": this GithubMaster clone is shallow, "
                           "`git fetch --unshallow` brings the older ones" if shallow else ""))
                continue
            merged, clashes = three_way(mine, base, theirs)
            if clashes:
                row.update(kind="conflict", note=f"{clashes} conflict(s) merging GithubMaster's copy in: merge it by "
                           "hand, then write the new fingerprint in kept-local.txt" if clashes > 0 else
                           "git merge-file could not be run")
                continue
            if merged == theirs:
                row.update(kind="upstream", new=theirs, mark=None,
                           note=f"GithubMaster's copy now holds the ruling itself{why}: its kept-local.txt line goes")
                continue
            (added, taken), (now_added, now_taken) = ruling(base, mine), ruling(theirs, merged)
            if now_added - added or now_taken - taken:
                row.update(kind="conflict", note="the merge differs from GithubMaster's copy by more than the ruling "
                           "did from its base: merge it by hand")
                continue
            row.update(kind="merge", new=merged, mark=mark(theirs), note="GithubMaster's copy merged in, ruling kept "
                       f"(+{sum(now_added.values())} -{sum(now_taken.values())} lines){why}")
        elif mark(mine) in [mark(v) for v in older]:
            back = [mark(v) for v in older].index(mark(mine)) + 1
            row.update(kind="behind", new=theirs, back=back,
                       note=f"GithubMaster's copy of {back} version(s) ago, byte for byte: no local edit to lose")
        else:
            row.update(kind="unruled", note="like no version GithubMaster has had, and kept-local.txt does not name "
                       "it: name its ruling there (file, fingerprint of the copy it was merged onto, why) or take "
                       "GithubMaster's copy (ghm apply)")
    return rows


def compiles(new: bytes, name: str) -> str:
    try:
        ast.parse(new.decode("utf-8"), filename=name)
    except (SyntaxError, ValueError) as error:
        return f"it does not parse ({str(error)[:100]})"
    return ""


def leans_on(text: bytes, names: set[str]) -> list[str]:
    """The files among `names` that the file `text` imports by name, anywhere in it; not those it reaches through
    another file, nor one it loads by a call (importlib)."""
    import warnings
    try:
        with warnings.catch_warnings():                     # what the parse warns of is not this function's to say
            warnings.simplefilter("ignore")
            tree = ast.parse(text)                          # the bytes: a BOM or a coding line is read as python reads it
    except (SyntaxError, ValueError, RecursionError, MemoryError):
        return []
    found = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            found.update(alias.name.split(".")[0] for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and not node.level and node.module:
            found.add(node.module.split(".")[0])
    return sorted(name for name in names if name[:-3] in found)


def beside(name: str, new: bytes, held: set[str]) -> str:
    """What a BROKE line about the written copy `name` adds when that copy imports one that was not written: the new
    copy then ran beside that file as it was, and the line above that says why it was left is the place to begin. In
    brain on a PC (2027-01-01) hookkit.py was refused for uncommitted changes and the new cut_ask.py, which calls
    hookkit.as_bash, was written: its selftest failed against the older hookkit.py, 14 copies were taken back, and no
    line told that the two were linked. '' when it imports none by name."""
    met = ", ".join(leans_on(new, held))
    return f". It imports {met}, not written (above): the new {name} ran beside the {met} left as it was" if met else ""


def under(name: str, old: bytes, written: set[str]) -> str:
    """The same link from its other end: what a BROKE line about a hook adds when the hook's file `name` was not
    written and imports copies that were. That file is as it was, so what changed for it is what it imports. '' when
    it imports none by name."""
    met = ", ".join(leans_on(old, written))
    return f". {name} was not written (above) and imports {met}, written: it ran beside the new {met}" if met else ""


def runs(command: str, name: str) -> bool:
    """Whether a hook's command names the file `name`, as a whole file name: rule_guard.py and rule-guard.py are not
    guard.py, and neither is the word guard among its arguments."""
    return re.search(r"(?<![\w.-])" + re.escape(name) + r"(?![\w])", command) is not None


def assay_home() -> Path | None:
    """Assay's command, in the checkout ASSAY_SRC names, else in a folder `assay` beside GithubMaster, else the one
    inside GithubMaster. None: ASSAY_SRC names a folder without it."""
    named = os.environ.get("ASSAY_SRC")
    spots = [Path(named)] if named else [GM.parent / "assay", GM / "vendor" / "assay"]
    return next((tool for tool in (spot / "assay" / "assay.py" for spot in spots) if tool.is_file()), None)


def assay_gate(tool: Path, ws: Path, path: Path, new: bytes) -> str:
    """'' when Assay keeps the new copy after the copy's own last versions; else its REFUSED lines, joined."""
    import warmrun
    rel = below(ws, path)
    past = list(reversed(versions(ws, rel)[:LAST])) if rel else []
    if not past or mark(past[-1]) != mark(path.read_bytes()):
        past.append(path.read_bytes())
    with tempfile.TemporaryDirectory(prefix="ghm-upstream-assay-") as tmp:
        def keep(data: bytes, *more: str):
            return warmrun.limited([sys.executable, "-I", "-B", str(tool), "keep", path.name, "-", "--repo", tmp, "--out",
                                    str(Path(tmp) / "store"), *more], WAIT, input=lf(data), capture_output=True)
        try:
            for old in past:
                keep(old)
            run = keep(new, "--gate")
        except (OSError, subprocess.TimeoutExpired) as error:
            return f"Assay could not be asked ({type(error).__name__})"
    said = run.stdout.decode("utf-8", "replace").strip().splitlines()
    return "" if run.returncode == 0 else "; ".join(line.strip() for line in said if line.strip()) or f"Assay exit {run.returncode}"


def selftest_of(ws: Path, path: Path, limit: float = WAIT) -> tuple[bool | None, float]:
    """(whether the copy's own --selftest passes, the seconds it ran); (None, 0) when it has none to run. One that has
    not ended after `limit` seconds is stopped, and what it started in its process group with it (warmrun.stop_tree;
    a child it put in a session of its own runs on), and has not passed: its seconds are then LATE."""
    import warmrun
    if b"--selftest" not in path.read_bytes():
        return None, 0.0
    # The session's project is left out of the selftest's environment, as the bench leaves it out (benchGHM.selftests).
    # Until 2026-12-31 the workspace was named as that project here, and a selftest's own hook calls trust the name
    # before the folder they are told: fractal.py's wrote into the workspace and began five rebuilds of it at once
    # (brain on the PC: 89 s without the name, not ended after 78 minutes with it), and four more selftests fail
    # whenever a project is named. Nor is it handed the repository of a git command the sync was started under:
    # memory_cloud.py's selftest commits, and with GIT_DIR set its commit landed in the workspace.
    calm = {k: v for k, v in os.environ.items() if k != "CLAUDE_PROJECT_DIR" and k not in LENT}
    # And its output goes nowhere, for only its exit code is read. Handed pipes, a selftest that had ended was still read
    # while a child of it held one, and so counted as not ended at the limit; and Windows' subprocess.run, having stopped
    # a selftest at its limit, reads the pipes to their end, which comes only when the last such child has ended.
    quiet = {"stdin": subprocess.DEVNULL, "stdout": subprocess.DEVNULL, "stderr": subprocess.DEVNULL}
    # At its limit the whole of it is stopped (warmrun.limited), not the selftest alone: the sync goes on to the next
    # copy, and what a stopped one had started would run on beside it and slow it, on a PC already too slow for the first.
    began = time.monotonic()
    try:
        passed = warmrun.limited([sys.executable, "-B", str(path), "--selftest"], limit, cwd=ws, env=calm, **quiet).returncode == 0
    except subprocess.TimeoutExpired:
        return False, LATE
    except OSError:
        passed = False
    return passed, time.monotonic() - began


def room(before: float) -> float:
    """The whole seconds the sync waits for a copy just written to end its own selftest, given what its old one took
    here: WAIT, or ROOM times the old one's seconds when that is more, so that a slow machine is measured by itself.
    It is how long the sync waits and no verdict on the copy: what has not ended by then is not checked (sync)."""
    return max(WAIT, math.ceil(ROOM * before))


def harmony(ws: Path, every: bool = False) -> dict:
    """{(event, tool, command): '' or what went wrong} for each hook the settings run, asked once with the
    physiotherapist's harmless event for it, as Claude Code would run it. One that gives no answer in time is stopped
    with what it started in its process group (on Windows, the process tree below Git's bash, which runs the hook
    there): with bash alone stopped the hook lived on, holding the pipes subprocess.run there reads to their end, so
    a hook that never answers kept the sync for good (read in CPython's subprocess.run; not seen on a PC). No answer
    in time stays a fault, where a selftest out of time is none: a hook that stops answering is what this check is for."""
    import physiotherapistGHM as physio
    import warmrun
    events = physio.PROBE_EVENTS + (EVERY if every else ())
    env, said = {**os.environ, "CLAUDE_PROJECT_DIR": str(ws)}, {}
    for hook in physio.hooks_of(ws):
        if hook["event"] not in events or (hook["async"] and not every):
            continue
        for tool in physio.tools_for(hook):
            call = physio.hook_call(hook["command"], ws)
            try:
                run = warmrun.limited(call["args"], physio.PROBE_TIMEOUT * 4, shell=call["shell"], cwd=ws, env=env,
                                      capture_output=True, text=True, input=physio.event_json(hook["event"], tool, ws),
                                      encoding="utf-8", errors="replace")
                wrong = f"exit {run.returncode}" if run.returncode else refuses(run.stdout)
            except subprocess.TimeoutExpired:
                wrong = "no answer in time"
            except OSError as error:
                wrong = f"could not run ({error})"
            said[(hook["event"], tool, hook["command"])] = wrong
    return said


def refuses(stdout: str) -> str:
    """'refuses' when a hook's answer blocks or denies; '' for any other answer, JSON or not."""
    try:
        answer = json.loads(stdout)
    except ValueError:
        return ""
    if not isinstance(answer, dict):
        return ""
    inner = answer.get("hookSpecificOutput") if isinstance(answer.get("hookSpecificOutput"), dict) else {}
    return "refuses" if answer.get("decision") == "block" or inner.get("permissionDecision") == "deny" else ""


def sync(ws: Path, source_of, root: Path, write: bool = False, every: bool = False, assay="find") -> tuple[int, list[str]]:
    """(exit code, lines). Plan: 0 when every copy is level or kept. Write: 0 when it is so afterwards."""
    rows = plan(ws, source_of, root)
    lines = [f"{row['kind'] + (' ' + str(row['back']) if row.get('back') else ''):<10} {row['name']}"
             + (f": {row['note']}" if row["note"] else "") for row in sorted(rows, key=lambda r: (ORDER.index(r["kind"]), r["name"]))]
    count = Counter(row["kind"] for row in rows)
    tally = ", ".join(f"{count[kind]} {kind}" for kind in ORDER if count[kind]) or "no copy of a GithubMaster hook"
    todo = [row for row in rows if row["kind"] in WRITTEN]
    left = sum(count[kind] for kind in LEFT)
    if not write:
        lines.append(f"UPSTREAM {ws.name}: {len(rows)} copies: {tally}"
                     + (f". `ghm upstream {ws.as_posix()} --write` brings {len(todo)} level, or takes them all back when a check fails" if todo else ""))
        return (1 if todo or left else 0), lines
    tool = assay_home() if assay == "find" else assay
    refused = []
    for row in todo:
        why = ("it has uncommitted changes: commit or stash them first" if uncommitted(ws, row["path"]) else
               compiles(row["new"], row["name"]) or (assay_gate(tool, ws, row["path"], row["new"]) if tool else ""))
        if why:
            refused.append(row)
            lines.append(f"REFUSED    {row['name']}: {why}. Left as it was")
    todo = [row for row in todo if row not in refused]
    # the copies that differ from GithubMaster's and stay so; one that kept-local.txt names yet is level in its bytes does not
    held = {row["name"]: row for row in [*refused, *(row for row in rows if row["kind"] in LEFT and not row.get("same"))]}
    if todo and not tool:
        lines.append("not gated by Assay: no checkout (ASSAY_SRC names a folder without it)")
    place = ws / ".claude" / "hooks" / "kept-local.txt"
    old_kept = place.read_bytes() if place.is_file() else None
    before = {row["name"]: (row["path"].read_bytes(), *selftest_of(ws, row["path"], WAIT)) for row in todo}
    slow = [name for name, (_, _, seconds) in before.items() if seconds == LATE]
    for name in slow:                                       # said, not silent: nothing below can tell whether it still passes
        lines.append(f"SLOW       {name}: its own selftest did not end in {WAIT:g} s before the write, so it is not checked after")
    asked = harmony(ws, every) if todo else {}
    for row in todo:
        crlf = b"\r\n" in before[row["name"]][0]
        row["path"].write_bytes(row["new"].replace(b"\n", b"\r\n") if crlf else row["new"])
    moved = {row["name"]: row["mark"] for row in todo if row["named"]}
    if moved:
        place.write_bytes(kept_text(old_kept.decode("utf-8", "replace"), moved).encode("utf-8"))
    broke = []                                              # (what did not work after, the copies it is about)
    for row in todo:
        _, passed, seconds = before[row["name"]]
        if passed:
            limit = room(seconds)
            still, took = selftest_of(ws, row["path"], limit)
            if took == LATE:                                # out of time is not a failed case, and takes nothing back:
                slow.append(row["name"])                    # it is told, with both times, and counted as not checked
                lines.append(f"SLOW       {row['name']}: its own selftest passed before in {seconds:.1f} s and did not end in "
                             f"{limit:g} s after the write, so it is not checked")
            elif not still:
                broke.append((f"{row['name']}'s own selftest passed before and fails now", [row]))
    if todo and not broke:
        broke = [(f"{event} {tool + ' ' if tool else ''}hook `{command[-70:]}` now {wrong}",
                  [row for row in [*todo, *held.values()] if runs(command, row["name"])])
                 for (event, tool, command), wrong in harmony(ws, every).items() if wrong and not asked.get((event, tool, command))]
    if broke:
        for row in todo:
            row["path"].write_bytes(before[row["name"]][0])
        if moved:
            place.write_bytes(old_kept)

        def link(row: dict) -> str:                         # asked only now, with every file back as it was
            if row["name"] not in held:
                return beside(row["name"], row["new"], set(held))
            try:
                return under(row["name"], row["path"].read_bytes(), {one["name"] for one in todo})
            except OSError:
                return ""
        lines += [f"BROKE      {text}{next(filter(None, map(link, about)), '')}" for text, about in broke]   # the first copy with a link
        lines.append(f"UPSTREAM {ws.name}: TAKEN BACK. {len(todo)} copies were written, {len(broke)} thing(s) that worked "
                     "before did not after, and every file is as it was")
        return 1, lines
    marks = sum(1 for name in moved if moved[name])
    lines.append(f"UPSTREAM {ws.name}: wrote {len(todo)} of {len(rows)} copies"
                 + (f", {marks} new fingerprint(s) and {len(moved) - marks} line(s) out of kept-local.txt" if moved else "")
                 + (f"; {len(refused)} refused" if refused else "") + (f"; {left} left for a person" if left else "")
                 + (f". Checked: each parses, {'Assay kept each' if tool else 'no Assay'}, "
                    f"{sum(1 for name, (_, passed, _) in before.items() if passed and name not in slow)} selftest(s) still pass"
                    f"{f', {len(slow)} not checked (slow)' if slow else ''}, {len(asked)} hook call(s) in harmony"
                    if todo else ": nothing to write") + (". Look with `git diff`, then commit" if todo else ""))
    return (1 if refused or left else 0), lines


def shipped(path: Path) -> Path | None:
    """GithubMaster's source of a workspace's hook copy, by the doctor's own rules; None when the file is the workspace's."""
    import doctorGHM as doctor
    if path.name in SHARED:
        return doctor.G / SHARED[path.name]
    source = doctor.G / doctor.RENAMED[path.name] if path.name in doctor.RENAMED else doctor.SHIPPED.get(path.name)
    return None if source and path.name in doctor.RENAMED and not doctor.ours(path, source) else source


@contextlib.contextmanager
def hushed(sign: Path):
    """Around the selftest's folder: when the selftest fails, the children its stop cases made are told to end (each
    looks for the file SIGN) before the folder is removed. Left running, such a child wrote into the folder for two
    minutes more, and the last error printed was the folder's `Directory not empty`, not the assert's."""
    try:
        yield
    except BaseException:
        sign.write_bytes(b"")
        time.sleep(0.3)
        raise


def selftest() -> int:
    """A made-up GithubMaster with three versions of each hook and a workspace holding every kind of copy."""
    # The made-up repos answer to no machine config (the bench's hostile machine signs, turns line ends, runs its hooks).
    calm = ["-c", "user.name=t", "-c", "user.email=t@t", "-c", "commit.gpgsign=false", "-c", "core.autocrlf=false",
            "-c", "core.safecrlf=false", "-c", f"core.hooksPath={os.devnull}"]
    body = lambda *extra: "".join(f"{line}\n" for line in ("import sys", "def answer():", "    return 1", "x = 0",  # noqa: E731
                                                            "y = 0", "z = 0", *extra, "sys.exit(0)")).encode()
    with tempfile.TemporaryDirectory(prefix="ghm-upstream-test-") as tmp, hushed(Path(tmp) / "hush"):
        src, ws = Path(tmp) / "src", Path(tmp) / "ws"
        hooks = ws / ".claude" / "hooks"
        (src / "kit").mkdir(parents=True)
        hooks.mkdir(parents=True)

        def commit(root: Path, words: str) -> None:
            # --allow-empty: with no Assay checkout the steps below reach a commit with nothing new in it
            for args in (["init", "-q", "--template="], ["add", "-A"], ["commit", "-q", "--allow-empty", "-m", words]):
                subprocess.run(["git", *calm, *args], cwd=root, capture_output=True, check=True)
        names = ("level", "behind", "ruled", "adopted", "clash", "lost", "unruled", "stale_line", "selfcheck", "kept", "bare",
                 "bare_now")
        v1 = {name: body(f"# {name} one") for name in names}
        for name in names:
            (src / "kit" / f"{name}.py").write_bytes(v1[name])
        commit(src, "one")
        v2 = {name: body(f"# {name} two") for name in names}
        for name in names:
            (src / "kit" / f"{name}.py").write_bytes(v2[name])
        commit(src, "two")
        v3 = {name: body(f"# {name} three", "w = 3") for name in names}
        v3["adopted"] = v3["adopted"].replace(b"x = 0", b"x = 9")                 # upstream takes the ruling itself
        v3["clash"] = v1["clash"].replace(b"x = 0", b"x = 5")                     # upstream changes the ruled line
        v3["kept"] = v2["kept"]                                                    # no newer copy than the ruled one
        for name in names:
            (src / "kit" / f"{name}.py").write_bytes(v3[name])
        commit(src, "three")
        (src / "kit" / "ruled.py").rename(src / "kit" / "ruled_moved.py")          # a rename upstream is followed
        commit(src, "moved")
        source_of = lambda path: (src / "kit" / ("ruled_moved.py" if path.name == "ruled.py" else path.name))  # noqa: E731
        copies = {"level": v3["level"], "behind": v1["behind"], "stale_line": v2["stale_line"], "selfcheck": v1["selfcheck"],
                  "ruled": v1["ruled"].replace(b"y = 0", b"y = 7  # ruled"), "adopted": v1["adopted"].replace(b"x = 0", b"x = 9"),
                  "clash": v1["clash"].replace(b"x = 0", b"x = 7"), "lost": v1["lost"] + b"# local\n",
                  "unruled": v2["unruled"] + b"# local\n", "kept": v2["kept"].replace(b"z = 0", b"z = 7"), "own": b"print(1)\n",
                  "bare": v2["bare"], "bare_now": v3["bare_now"]}   # each named in kept-local.txt, its ruling lost
        for name, data in copies.items():
            (hooks / f"{name}.py").write_bytes(data)
        kept_was = ("# rulings\n" + "".join(f"{name}.py {mark(base)} {why}\n" for name, base, why in (
            ("ruled", v1["ruled"], "y is seven here (owner, 2026-01-01)"), ("adopted", v1["adopted"], "x is nine"),
            ("clash", v1["clash"], "x is seven"), ("kept", v2["kept"], "z is seven"), ("bare", v1["bare"], "a lost one"),
            ("bare_now", v2["bare_now"], ""))) + "lost.py 000000000000 nobody knows\n")
        (hooks / "kept-local.txt").write_text(kept_was, encoding="utf-8", newline="\n")
        (ws / ".claude" / "settings.json").write_text(json.dumps({"hooks": {"UserPromptSubmit": [{"hooks": [
            {"type": "command", "command": f'"{Path(sys.executable).as_posix()}" "$CLAUDE_PROJECT_DIR/.claude/hooks/behind.py"',
             "timeout": 1800}]}]}}), encoding="utf-8")
        commit(ws, "the workspace")

        kinds = lambda: {row["name"][:-3]: row["kind"] for row in plan(ws, source_of, src)}  # noqa: E731
        want = {"level": "level", "behind": "behind", "stale_line": "behind", "selfcheck": "behind", "ruled": "merge",
                "adopted": "upstream", "clash": "conflict", "lost": "lost base", "unruled": "unruled", "kept": "kept",
                "bare": "no ruling", "bare_now": "no ruling"}
        assert kinds() == want, kinds()
        code, lines = sync(ws, source_of, src, assay=None)
        assert code == 1 and "behind 2   behind.py" in lines[2] and lines[-1].startswith("UPSTREAM ws: 12 copies: 1 level, "
               "1 kept, 3 behind, 1 merge, 1 upstream, 1 unruled, 2 no ruling, 1 conflict, 1 lost base. `ghm upstream "), lines
        assert ("no ruling  bare.py: kept-local.txt names a ruling for it (a lost one), yet the copy is GithubMaster's own of 1 "
                "version(s) ago, byte for byte: the ruling is not in it.") in "\n".join(lines), lines
        assert "no ruling  bare_now.py: kept-local.txt names a ruling for it, yet the copy is GithubMaster's own as it is now" in "\n".join(lines)
        assert {name: (hooks / f"{name}.py").read_bytes() for name in copies} == copies, "a plan wrote something"

        # a copy with uncommitted changes, and one whose new version does not parse, are each refused alone
        (hooks / "stale_line.py").write_bytes(v1["stale_line"])
        broken = src / "kit" / "selfcheck.py"
        broken.write_bytes(b"def answer(:\n")
        code, lines = sync(ws, source_of, src, write=True, assay=None)
        said = "\n".join(lines)
        assert code == 1 and "REFUSED    stale_line.py: it has uncommitted changes" in said, said
        assert "REFUSED    selfcheck.py: it does not parse" in said and "not gated by Assay: no checkout" in said, said
        assert "wrote 3 of 12 copies, 1 new fingerprint(s) and 1 line(s) out of kept-local.txt; 2 refused; 5 left for a person" in said, said
        assert (hooks / "behind.py").read_bytes() == v3["behind"] and (hooks / "selfcheck.py").read_bytes() == v1["selfcheck"]
        merged = (hooks / "ruled.py").read_bytes()
        assert b"y = 7  # ruled" in merged and b"# ruled three" in merged and b"w = 3" in merged, merged
        assert (hooks / "adopted.py").read_bytes() == v3["adopted"] and (hooks / "clash.py").read_bytes() == copies["clash"]
        table = kept_table((hooks / "kept-local.txt").read_text(encoding="utf-8"))
        assert table["ruled.py"] == (mark(v3["ruled"]), "y is seven here (owner, 2026-01-01)") and "adopted.py" not in table, table
        assert table["clash.py"][0] == mark(v1["clash"]) and (hooks / "kept-local.txt").read_text(encoding="utf-8").startswith("# rulings\n")
        now = kinds()
        assert (now["behind"], now["ruled"], now["adopted"], now["clash"]) == ("level", "kept", "level", "conflict"), now
        again = sync(ws, source_of, src, write=True, assay=None)                   # twice: nothing more to write
        assert (hooks / "ruled.py").read_bytes() == merged and "wrote 0 of 12 copies" in again[1][-1], again
        commit(ws, "synced")

        # Assay's gate, with a stand-in that refuses a copy holding the word CUT; then the real one where it is here
        gate = Path(tmp) / "assay" / "assay.py"
        gate.parent.mkdir()
        gate.write_text("import sys\ndata = sys.stdin.read()\nbad = '--gate' in sys.argv and 'CUT' in data\n"
                        "print('REFUSED ' + sys.argv[2] + ': it was cut' if bad else 'KEPT')\nsys.exit(1 if bad else 0)\n", encoding="utf-8")
        broken.write_bytes(body("# CUT"))
        code, lines = sync(ws, source_of, src, write=True, assay=gate)
        assert code == 1 and "REFUSED    selfcheck.py: REFUSED selfcheck.py: it was cut. Left as it was" in lines, lines
        assert (hooks / "selfcheck.py").read_bytes() == v1["selfcheck"]
        real = assay_home()
        if real:
            long = lambda n: v1["selfcheck"] + b"".join(b"# line %d\n" % i for i in range(30 + n))  # noqa: E731
            for n in range(4):                                                     # a law stands at three versions held
                (hooks / "selfcheck.py").write_bytes(long(n))
                commit(ws, f"longer {n}")
            why = assay_gate(real, ws, hooks / "selfcheck.py", b"x = 1\n")
            assert "REFUSED selfcheck.py" in why and "lost half its lines" in why, why
            assert assay_gate(real, ws, hooks / "selfcheck.py", long(5)) == ""
            (hooks / "selfcheck.py").write_bytes(v1["selfcheck"])
            commit(ws, "its upstream bytes again")

        # a copy whose selftest passed and now fails takes the whole sync back; so does a hook that starts to fail. One
        # whose selftest does not end takes nothing back: it is told, stays written and is counted as not checked; and
        # beside a hook that starts to fail it is told too, and that hook still takes the sync back
        (hooks / "stale_line.py").write_bytes(v1["stale_line"])
        commit(ws, "behind again")
        endless = "import time", "if '--selftest' in sys.argv: time.sleep(30)"          # a selftest that does not end
        failing = body("if '--selftest' in sys.argv: sys.exit(3)")                      # and one that fails at once
        late = "SLOW       selfcheck.py: its own selftest passed before in {:.1f} s and did not end in 0.1 s after the write, so it is not checked"
        for bad, told in ((failing, "selfcheck.py's own selftest passed before and fails now"),
                          (body(*endless), " s and did not end in 0.1 s after the write, so it is not checked"),
                          (None, "UserPromptSubmit hook `")):
            given, handed = room, []
            if bad:
                if bad is failing:                        # the second bad copy meets the state the first was taken back to
                    (hooks / "selfcheck.py").write_bytes(body("# --selftest passes"))
                    commit(ws, "a selftest")
                    (src / "kit" / "selfcheck.py").write_bytes(body("# --selftest passes"))
                    commit(src, "the selftest upstream")
                (src / "kit" / "selfcheck.py").write_bytes(bad)
            else:
                (src / "kit" / "selfcheck.py").write_bytes(body(*endless))
                (hooks / "behind.py").write_bytes(v2["behind"])
                commit(ws, "behind.py behind again")
                (src / "kit" / "behind.py").write_bytes(body("# behind four").replace(b"sys.exit(0)", b"sys.exit(3)"))
            was = {path.name: path.read_bytes() for path in hooks.iterdir()}
            if bad is not failing:                        # whatever the old one took on this machine, the endless one gets 0.1 s
                globals()["room"] = lambda before: handed.append(before) or 0.1
            try:
                code, lines = sync(ws, source_of, src, write=True, assay=None)
            finally:
                globals()["room"] = given
            said = "\n".join(lines)
            if bad is not failing:                        # the limit is asked for once, with the seconds the old copy took
                assert len(handed) == 1 and 0 < handed[0] < WAIT, handed
                assert late.format(handed[0]) in lines and "selfcheck.py's own selftest passed before and" not in said, said
            if bad == body(*endless):                     # out of time alone: nothing is taken back, and the count says it
                assert told in said and "BROKE" not in said and "TAKEN BACK" not in said, said
                assert sum(line.startswith("SLOW") for line in lines) == 1, said
                assert "0 selftest(s) still pass, 1 not checked (slow), 1 hook call(s) in harmony" in lines[-1], said
                assert (hooks / "selfcheck.py").read_bytes() == bad and (hooks / "stale_line.py").read_bytes() == v3["stale_line"], said
                for name, data in was.items():            # the next case starts where this one did
                    (hooks / name).write_bytes(data)
            else:
                assert code == 1 and told in said and "TAKEN BACK" in lines[-1], said
            assert {path.name: path.read_bytes() for path in hooks.iterdir()} == was, "a sync taken back left a file changed"
        assert "now exit 3" in said, said
        # the copies after one that does not end are still checked: a later one that fails takes the sync back
        passes = body("# --selftest passes")
        (src / "kit" / "stale_line.py").write_bytes(passes)
        commit(src, "stale_line.py gets a selftest")
        (hooks / "stale_line.py").write_bytes(passes)
        commit(ws, "and its copy")
        (src / "kit" / "stale_line.py").write_bytes(failing)
        (src / "kit" / "behind.py").write_bytes(v3["behind"])
        was = {path.name: path.read_bytes() for path in hooks.iterdir()}
        waits = iter((0.1, WAIT))                            # selfcheck.py's selftest gets 0.1 s, stale_line.py's its own
        globals()["room"] = lambda before: next(waits)
        try:
            code, lines = sync(ws, source_of, src, write=True, assay=None)
        finally:
            globals()["room"] = given
        assert [line[:24] for line in lines if line.startswith("SLOW")] == ["SLOW       selfcheck.py:"], lines
        assert "BROKE      stale_line.py's own selftest passed before and fails now" in lines and "TAKEN BACK" in lines[-1], lines
        assert {path.name: path.read_bytes() for path in hooks.iterdir()} == was, "a sync taken back left a file changed"
        (src / "kit" / "behind.py").write_bytes(v3["behind"] + b"# five\n")
        (src / "kit" / "selfcheck.py").write_bytes(body("# --selftest passes", "# and still does"))
        (src / "kit" / "stale_line.py").write_bytes(failing)       # a copy whose selftest failed at once before the write
        commit(src, "a selftest that fails")                       # is not a slow one: written, unchecked, nothing said
        (hooks / "stale_line.py").write_bytes(failing)
        commit(ws, "and its copy")
        (src / "kit" / "stale_line.py").write_bytes(v3["stale_line"])
        code, lines = sync(ws, source_of, src, write=True, assay=None)
        assert "1 selftest(s) still pass, 1 hook call(s) in harmony" in lines[-1] and (hooks / "behind.py").read_bytes().endswith(b"# five\n"), lines
        assert (hooks / "stale_line.py").read_bytes() == v3["stale_line"] and not any(line.startswith("SLOW") for line in lines), lines

        # a copy whose selftest did not end before the write cannot be checked after it: written, and said
        (src / "kit" / "selfcheck.py").write_bytes(body(*endless))
        commit(src, "a selftest that does not end")
        (hooks / "selfcheck.py").write_bytes(body(*endless))
        commit(ws, "and its copy")
        (src / "kit" / "selfcheck.py").write_bytes(failing + b"# and ends\n")     # it fails, and nothing runs it to see
        wait = WAIT
        globals()["WAIT"] = 0.1
        try:
            code, lines = sync(ws, source_of, src, write=True, assay=None)
        finally:
            globals()["WAIT"] = wait
        said = "\n".join(lines)
        assert "SLOW       selfcheck.py: its own selftest did not end in 0.1 s before the write, so it is not checked after" in lines, said
        assert "0 selftest(s) still pass, 1 not checked (slow), " in lines[-1], said
        assert (hooks / "selfcheck.py").read_bytes() == failing + b"# and ends\n", said

        # a workspace with nothing refused and nothing left for a person: a sync that ends with a copy not checked exits
        # 0, for nothing in it is wrong. And a hook that answered before the write and gives no answer in time after it
        # takes the sync back as one that starts to fail does: out of time is no fault in a selftest only
        lone, far = Path(tmp) / "lone", Path(tmp) / "far"
        nook = lone / ".claude" / "hooks"
        nook.mkdir(parents=True)
        (far / "kit").mkdir(parents=True)
        from_far = lambda path: far / "kit" / path.name                            # noqa: E731
        for data in (passes, body(*endless)):
            (far / "kit" / "slowly.py").write_bytes(data)
            commit(far, "slowly.py")
        (nook / "slowly.py").write_bytes(passes)
        commit(lone, "a workspace of one copy")
        asks, told = harmony, iter(("", "no answer in time", "", "exit 3"))
        globals()["room"] = lambda before: 0.1
        try:
            code, lines = sync(lone, from_far, far, write=True, assay=None)
            assert code == 0 and [line[:21] for line in lines if line.startswith("SLOW")] == ["SLOW       slowly.py:"], lines
            assert ("wrote 1 of 1 copies. Checked: each parses, no Assay, 0 selftest(s) still pass, 1 not checked (slow), "
                    "0 hook call(s) in harmony") in lines[-1] and (nook / "slowly.py").read_bytes() == body(*endless), lines
            (nook / "slowly.py").write_bytes(passes)
            globals()["harmony"] = lambda ws, every=False: {("Stop", "", "python .claude/hooks/user.py"): next(told)}
            code, lines = sync(lone, from_far, far, write=True, assay=None)
            assert code == 1 and "BROKE      Stop hook `python .claude/hooks/user.py` now no answer in time" in lines, lines
            assert "TAKEN BACK" in lines[-1] and (nook / "slowly.py").read_bytes() == passes, lines
            globals()["room"] = given                     # the selftests from here on end: each gets its real time

            # a copy that is written beside one that is not, and imports it, meets the old file: the line says so. First
            # the copy it imports is refused for its uncommitted changes and a hook of the new copy starts to fail; then
            # it is left for a person and the new copy's selftest fails; with it written too, the same selftest passes
            (nook / "slowly.py").write_bytes(body(*endless))                       # level from here on
            h1, h2 = b"# helper one\n", b"# helper two\ndef as_new():\n    return 1\n"
            u0, u2 = b"import sys\n", (b"import os, sys\nsys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))\nimport helper\n"
                                       b"# --selftest\nsys.exit(0 if hasattr(helper, 'as_new') else 3)\n")
            for helper, user in ((h1, u0), (h2, passes), (h2, u2)):
                (far / "kit" / "helper.py").write_bytes(helper)
                (far / "kit" / "user.py").write_bytes(user)
                commit(far, "helper.py and user.py")
            (nook / "helper.py").write_bytes(h1 + b"# mine\n")
            (nook / "user.py").write_bytes(u0)
            commit(lone, "two more copies")
            (nook / "helper.py").write_bytes(h1)                                   # a copy of GithubMaster's, not committed
            link = ". It imports helper.py, not written (above): the new user.py ran beside the helper.py left as it was"
            code, lines = sync(lone, from_far, far, write=True, assay=None)
            assert code == 1 and "REFUSED    helper.py: it has uncommitted changes: commit or stash them first. Left as it was" in lines, lines
            assert "BROKE      Stop hook `python .claude/hooks/user.py` now exit 3" + link in lines and "TAKEN BACK" in lines[-1], lines
            told = iter(("", "exit 3"))                   # a hook whose file name only ends in user.py is another file: no link
            globals()["harmony"] = lambda ws, every=False: {("Stop", "", "python .claude/hooks/end_user.py"): next(told)}
            code, lines = sync(lone, from_far, far, write=True, assay=None)
            assert code == 1 and "BROKE      Stop hook `python .claude/hooks/end_user.py` now exit 3" in lines, lines
            globals()["harmony"] = asks
            (nook / "user.py").write_bytes(passes)
            commit(lone, "user.py with a selftest, and helper.py as it is")
            (nook / "helper.py").write_bytes(h1 + b"# local\n")                    # no version of GithubMaster's: unruled
            code, lines = sync(lone, from_far, far, write=True, assay=None)
            assert code == 1 and any(line.startswith("unruled    helper.py") for line in lines), lines
            assert "BROKE      user.py's own selftest passed before and fails now" + link in lines and "TAKEN BACK" in lines[-1], lines
            assert (nook / "user.py").read_bytes() == passes, lines
            (nook / "helper.py").write_bytes(h1)
            code, lines = sync(lone, from_far, far, write=True, assay=None)
            assert code == 0 and "wrote 2 of 3 copies. Checked: each parses, no Assay, 1 selftest(s) still pass, 0 hook" in lines[-1], lines
            assert (nook / "helper.py").read_bytes() == h2 and (nook / "user.py").read_bytes() == u2, lines
            # the link from its other end: the hook's file is the one left for a person, and it imports a written copy
            commit(lone, "level")
            (far / "kit" / "helper.py").write_bytes(b"# helper three\n")
            (nook / "user.py").write_bytes(u2 + b"# mine\n")
            told, both = iter(("", "exit 3")), "python .claude/hooks/helper.py && python .claude/hooks/user.py"
            globals()["harmony"] = lambda ws, every=False: {("Stop", "", both): next(told)}     # each copy it names is asked
            code, lines = sync(lone, from_far, far, write=True, assay=None)
            assert code == 1 and any(line.startswith("unruled    user.py") for line in lines) and ((
                f"BROKE      Stop hook `{both}` now exit 3. user.py was not written (above) and imports "
                "helper.py, written: it ran beside the new helper.py") in lines) and (nook / "helper.py").read_bytes() == h2, lines
            globals()["harmony"] = asks
            # and no link to a copy that kept-local.txt names yet is GithubMaster's own bytes as they are now: it is not
            # written, and it is not old either
            (far / "kit" / "helper.py").write_bytes(h2)
            (far / "kit" / "user.py").write_bytes(u2.replace(b"sys.exit(0 if hasattr(helper, 'as_new') else 3)", b"sys.exit(3)"))
            (nook / "user.py").write_bytes(u2)
            (nook / "kept-local.txt").write_text(f"helper.py {mark(h1)} a ruling that is not there\n", encoding="utf-8", newline="\n")
            code, lines = sync(lone, from_far, far, write=True, assay=None)
            assert code == 1 and any(line.startswith("no ruling  helper.py") and "as it is now" in line for line in lines), lines
            assert "BROKE      user.py's own selftest passed before and fails now" in lines and "TAKEN BACK" in lines[-1], lines
        finally:
            globals()["room"], globals()["harmony"] = given, asks
        assert leans_on(b"import a.b, c\nfrom d.e import f\nfrom . import g\ndef h():\n    import i\n",
                        {"a.py", "d.py", "g.py", "i.py", "z.py"}) == ["a.py", "d.py", "i.py"] and leans_on(b"def (:\n", {"a.py"}) == []
        assert leans_on(b"x = __import__('a')\n# import a\n", {"a.py"}) == [] and leans_on(b"\xef\xbb\xbfimport a\n", {"a.py"}) == ["a.py"]
        import warnings
        with warnings.catch_warnings():                      # what the parse warns of is neither printed nor raised
            warnings.simplefilter("error")
            assert leans_on(b"x = '\\d'\nimport a\n", {"a.py"}) == ["a.py"]
        assert beside("user.py", u2, {"slowly.py"}) == "" and beside("user.py", u2, {"helper.py"}) == link and under("user.py", u2, {"slowly.py"}) == ""
        asked_as = 'python -B "$CLAUDE_PROJECT_DIR/.claude/hooks/rule_guard.py" --as guard'
        assert runs(asked_as, "rule_guard.py") and not runs(asked_as, "guard.py") and not runs(asked_as, "rule.py")
        assert runs("python .claude\\hooks\\guard.py", "guard.py") and not runs("python .claude/hooks/rule-guard.py", "guard.py")

        # a copy's own selftest is never told that the workspace is the session's project, nor handed a git command's
        # repository, whoever started the sync; one that does not end is stopped at its limit and has not passed; and
        # the limit after a write grows with the seconds the old copy took, never below WAIT
        probe = Path(tmp) / "names_the_project.py"
        aimed = ("CLAUDE_PROJECT_DIR", *LENT)
        probe.write_text(f"import os, sys\n# --selftest\nsys.exit(1 if any(name in os.environ for name in {aimed!r}) else 0)\n",
                         encoding="utf-8")
        named = {name: os.environ.get(name) for name in aimed}
        try:
            os.environ.update({name: str(ws) for name in aimed})
            assert selftest_of(ws, probe)[0] is True, "a copy's selftest was handed the project or the repository of the one who started the sync"
        finally:
            for name, value in named.items():
                os.environ.pop(name, None)
                if value is not None:
                    os.environ[name] = value
        # nor a pipe for what it prints: on Windows a child of the selftest that still holds one keeps the sync past the limit
        probe.write_text("import os, stat, sys\n# --selftest\nsys.exit(1 if any(stat.S_ISFIFO(os.fstat(n).st_mode) for n in (1, 2)) else 0)\n",
                         encoding="utf-8")
        assert selftest_of(ws, probe)[0] is True, "a copy's selftest was handed a pipe for its output"
        probe.write_bytes(body(*endless))
        assert selftest_of(ws, probe, 0.1) == (False, LATE)
        # and all it started is stopped with it: the sync goes on to the next copy, and a child left running slows that
        # one. So with a hook that gives no answer: under a shell, stopping the shell alone left the hook running
        import physiotherapistGHM as physio
        beat, still = Path(tmp) / "beat", "the {} was stopped at its limit and what it had started ran on"
        told_to_end = f"os.path.exists({str(Path(tmp) / 'hush')!r})"       # hushed(): the selftest failed, end now
        pulse = (f"import os, time\nfor n in range(2400):\n    if {told_to_end}:\n        break\n"       # two minutes
                 f"    open({str(beat)!r}, 'a').write('.')\n    time.sleep(0.05)\n")
        linger = f"for n in range(1800):\n    if {told_to_end}:\n        break\n    time.sleep(0.05)\n"     # 90 s

        def stopped(ask) -> bool:
            """Whether what ASK starts has stopped writing its beat when ASK is back, and ASK was back within 30 s of
            its limit; ASK is given 1, 5 and 25 s until the beat was heard at all, so a slow machine is not a stopped
            child. The time is part of it: on Windows a call that read pipes came back only when the child it had
            missed closed them, and a beat that had ended by itself would pass for one that was stopped."""
            for times in (1, 5, 25):
                beat.unlink(missing_ok=True)
                began = time.monotonic()
                ask(times)
                if time.monotonic() - began > times + 30:
                    return False
                time.sleep(0.3)
                heard = beat.stat().st_size if beat.is_file() else 0
                time.sleep(0.5)
                if heard:
                    return beat.stat().st_size == heard
            return False
        probe.write_text("import os, subprocess, sys, tempfile, time\n# --selftest\n"
                         f"subprocess.Popen([sys.executable, '-c', {pulse!r}], cwd=tempfile.gettempdir())\n{linger}", encoding="utf-8")
        assert stopped(lambda times: selftest_of(ws, probe, times)), still.format("selftest")
        # so with a sync that a signal ends while it waits: the selftest it was running is stopped, and its children
        import signal
        import threading
        for name in ("SIGTERM",) if os.name != "nt" else ():        # SIGHUP takes the same way (heed)
            script = (f"import signal, sys\nsys.path.insert(0, {str(HERE)!r})\nfrom pathlib import Path\nimport upstreamGHM\n"
                      f"signal.signal(signal.{name}, signal.SIG_DFL)\nupstreamGHM.heed()\n"     # whoever started this selftest may ignore it
                      f"upstreamGHM.selftest_of(Path({str(ws)!r}), Path({str(probe)!r}), 90)\n")
            beat.unlink(missing_ok=True)
            job = subprocess.Popen([sys.executable, "-B", "-c", script], stdin=subprocess.DEVNULL)
            try:
                until = time.monotonic() + 60
                while not beat.is_file() and time.monotonic() < until and job.poll() is None:
                    time.sleep(0.05)
                job.send_signal(getattr(signal, name))
                code = job.wait(timeout=60)
            finally:
                job.kill()
                job.wait()
            time.sleep(0.3)
            heard = beat.stat().st_size if beat.is_file() else 0
            time.sleep(0.5)
            assert code == 128 + getattr(signal, name) and heard and beat.stat().st_size == heard, (name, code, heard)
        if threading.current_thread() is threading.main_thread():       # and a sync is what heeds them: main() asks for it
            ends = {name: signal.getsignal(getattr(signal, name)) for name in ("SIGTERM", "SIGHUP") if hasattr(signal, name)}
            real, seen = sync, []

            def watched(*given, **how):
                seen.extend(signal.getsignal(getattr(signal, name)) for name in ends)
                return 0, []
            globals()["sync"] = watched
            try:
                with open(os.devnull, "w", encoding="utf-8") as nowhere, contextlib.redirect_stdout(nowhere):
                    assert main([str(ws), "--write"]) == 0
                # one that was ignored at the start stays so (nohup), and after the first signal every later one is ignored: a
                # second, raised inside the stop the first began, cut it short
                assert len(seen) == len(ends) and all(one == was if was == signal.SIG_IGN else callable(one) and one != was
                                                       for one, was in zip(seen, ends.values())), (seen, ends)
                signal.signal(signal.SIGTERM, signal.SIG_IGN)
                heed()
                assert signal.getsignal(signal.SIGTERM) == signal.SIG_IGN, "heed() took over a signal that was ignored"
                signal.signal(signal.SIGTERM, signal.SIG_DFL)
                heed()
                try:
                    signal.raise_signal(signal.SIGTERM)
                    time.sleep(0.01)
                    ended = None
                except SystemExit as gone:
                    ended = gone.code
                assert ended == 128 + signal.SIGTERM and signal.getsignal(signal.SIGTERM) == signal.SIG_IGN, (ended, signal.getsignal(signal.SIGTERM))
            finally:
                globals()["sync"] = real
                for name, as_it_was in ends.items():
                    signal.signal(getattr(signal, name), as_it_was)
        # and with an Assay call that does not end: it was stopped alone until 2027-01-01, and what it had started ran on
        gate_never = Path(tmp) / "assay" / "never.py"
        gate_never.write_text(f"import os, subprocess, sys, time\nsubprocess.Popen([sys.executable, '-c', {pulse!r}])\n{linger}", encoding="utf-8")
        said_of = []

        def ask_assay(times: int) -> None:
            as_it_was = WAIT
            globals()["WAIT"] = times
            try:
                said_of[:] = [assay_gate(gate_never, ws, hooks / "selfcheck.py", b"x = 1\n")]
            finally:
                globals()["WAIT"] = as_it_was
        assert stopped(ask_assay) and said_of == ["Assay could not be asked (TimeoutExpired)"], (still.format("Assay call"), said_of)
        never = Path(tmp) / "never"
        (never / ".claude" / "hooks").mkdir(parents=True)
        (never / ".claude" / "hooks" / "never.py").write_text(pulse, encoding="utf-8")
        (never / ".claude" / "settings.json").write_text(json.dumps({"hooks": {"UserPromptSubmit": [{"hooks": [
            {"type": "command", "command": f'"{Path(sys.executable).as_posix()}" "$CLAUDE_PROJECT_DIR/.claude/hooks/never.py"; true'}]}]}}),
            encoding="utf-8")
        wait, answers = physio.PROBE_TIMEOUT, []

        def ask_never(times: int) -> None:
            physio.PROBE_TIMEOUT = times / 4                 # harmony waits four of these
            answers[:] = harmony(never).values()
        try:
            assert stopped(ask_never), still.format("hook")
        finally:
            physio.PROBE_TIMEOUT = wait
        assert answers == ["no answer in time"], answers
        probe.write_bytes(failing)                           # one that fails by itself has ended, however near its limit
        passed, seconds = selftest_of(ws, probe)
        assert passed is False and seconds < WAIT, (passed, seconds)
        assert (room(1), room(WAIT / ROOM), room(30.3), room(60), room(WAIT)) == (WAIT, WAIT, 122, ROOM * 60, ROOM * WAIT), room(30.3)

        # small parts
        assert refuses('{"decision": "block"}') and refuses('{"hookSpecificOutput": {"permissionDecision": "deny"}}')
        assert not refuses("plain words") and not refuses('{"hookSpecificOutput": {"additionalContext": "x"}}') and not refuses("[1]")
        assert kept_text("# c\na.py 111 why it is\nb.py 222\n", {"a.py": "999", "b.py": None}) == "# c\na.py 999 why it is\n"
        assert ruling(b"a\nb\nc\n", b"a\nB\nc\nd\n") == (Counter({"B": 1, "d": 1}), Counter({"b": 1}))
        assert three_way(b"a\nb\nc\n", b"a\nb\nc\n", b"a\nb\nc\nd\n") == (b"a\nb\nc\nd\n", 0) and three_way(b"x\n", b"a\n", b"y\n")[1] == 1
        assert mark(b"a\r\nb\r\n") == mark(b"a\nb\n") and uncommitted(ws, hooks / "own.py") is False
        crlf = hooks / "level.py"
        crlf.write_bytes(v2["level"].replace(b"\n", b"\r\n"))
        commit(ws, "a copy with CRLF line ends")
        sync(ws, source_of, src, write=True, assay=None)
        assert crlf.read_bytes() == v3["level"].replace(b"\n", b"\r\n"), "a CRLF copy was written with LF line ends"
        merged = Path(tmp) / "merged"            # a version only a merge wrote (a conflict resolved) is a version too
        (merged / "kit").mkdir(parents=True)
        (merged / "kit" / "m.py").write_bytes(b"a\n")
        commit(merged, "base")
        run = lambda *args: subprocess.run(["git", *calm, *args], cwd=merged, capture_output=True)  # noqa: E731
        base = run("rev-parse", "--abbrev-ref", "HEAD").stdout.decode().strip()
        run("checkout", "-q", "-b", "side")
        (merged / "kit" / "m.py").write_bytes(b"side\n")
        run("commit", "-q", "-am", "side")
        run("checkout", "-q", base)
        (merged / "kit" / "m.py").write_bytes(b"main\n")
        run("commit", "-q", "-am", "main")
        run("merge", "-q", "side")
        (merged / "kit" / "m.py").write_bytes(b"resolved\n")
        run("commit", "-q", "-am", "merged")
        (merged / "kit" / "m.py").write_bytes(b"newest\n")
        run("commit", "-q", "-am", "newest")
        assert b"resolved\n" in versions(merged, "kit/m.py"), versions(merged, "kit/m.py")

        # GithubMaster's own history is not one line of commits as the made-up one above is: a second one with a branch
        # merged in, a rename on the branch, a move that rewrote the file, and a row that two commits print
        up, yard = Path(tmp) / "up", Path(tmp) / "yard" / ".claude" / "hooks"
        hours = iter(range(99))

        def then(*words: str, **files: bytes) -> None:
            """Write the files under up/kit, stage them, and run one git command there, dated an hour after the last:
            the walk goes by date, and what these cases show is which commit it meets first."""
            for name, data in files.items():
                (up / "kit" / f"{name}.py").write_bytes(data)
            when = f"{1767268800 + 3600 * next(hours)} +0000"                      # from 2026-01-01 12:00 UTC
            # git lends names of its own to the hooks it runs, and the gate is one. Under `git merge` that is
            # GIT_REFLOG_ACTION, and with it `checkout -` finds no branch to go back to: this selftest failed in the gate
            # of a merge that had no conflict (2027-01-01). None is passed on, as hookkit.git passes none. `lent` is such
            # an environment on any machine, so the scene below is built only while that holds
            lent = {**os.environ, "GIT_REFLOG_ACTION": "merge side"}
            own = {name: value for name, value in lent.items() if not name.startswith("GIT_")}
            for args in (["add", "-A"], list(words)) if files else (list(words),):
                subprocess.run(["git", *calm, *args], cwd=up, capture_output=True, check=True,
                               env={**own, "GIT_AUTHOR_DATE": when, "GIT_COMMITTER_DATE": when})
        # the branch edits a file's top line and the main line its foot, so git joins the two with no conflict
        side = lambda data: data.replace(b"import sys\n", b"import sys  # side\n")  # noqa: E731
        foot = lambda data: data.replace(b" one\n", b" two\n")                        # noqa: E731
        j1, b1, w1, m1, f1 = (body(f"# {name} one") for name in ("joined", "based", "walked", "moved", "flip"))
        m2 = b"import os\nprint(os.name)\n"                                         # moved.py after its move: rewritten
        for folder in (up / "kit" / "shelf", up / "config", yard):
            folder.mkdir(parents=True)
        (up / "config" / "renames.txt").write_bytes(b"# kit/note.py -> kit/joined.py\nkit/shelf -> kit/rack\n"
                                                    b"kit/flip.py -> kit/rack/moved.py\nkit/rack/old.py -> (deleted)\n")
        (up / "kit" / "shelf" / "moved.py").write_bytes(m1)
        then("init", "-q", "--template=")
        then("commit", "-q", "-m", "one", joined=j1, based=b1, walked=w1, flip=f1)
        then("checkout", "-q", "-b", "side")
        then("mv", "kit/walked.py", "kit/walked_on.py")
        then("commit", "-q", "-m", "the branch: its edit, and walked.py renamed", joined=side(j1), based=side(b1))
        then("commit", "-q", "-m", "the branch: the renamed file edited", walked_on=side(w1))
        then("checkout", "-q", "-")
        then("commit", "-q", "-m", "the main line, later than the rename", joined=foot(j1), based=foot(b1), walked=foot(w1))
        then("merge", "-q", "--no-ff", "-m", "the branch merged in", "side")
        joint = {name: side(foot(data)) for name, data in (("joined", j1), ("based", b1), ("walked_on", w1))}
        assert {name: (up / "kit" / f"{name}.py").read_bytes() for name in joint} == joint, "git merged the two edits another way"
        (up / "kit" / "shelf" / "moved.py").unlink()                               # the move: git sees a delete and an add
        (up / "kit" / "rack").mkdir()
        (up / "kit" / "rack" / "moved.py").write_bytes(m2)
        now = {name: joint[name].replace(b"# side", b"# three") for name in ("joined", "based")}
        then("commit", "-q", "-m", "three, and moved.py moved and rewritten", flip=foot(f1), **now)
        then("commit", "-q", "-m", "flip back", flip=f1)
        then("commit", "-q", "-m", "flip again", flip=foot(f1))
        # a copy that is the version the merge made is behind, not unruled, and a ruling whose base the merge made is
        # merged, its base not lost; so is a copy from before the move behind
        (yard / "joined.py").write_bytes(joint["joined"])
        (yard / "based.py").write_bytes(joint["based"].replace(b"y = 0", b"y = 7  # ruled"))
        (yard / "moved.py").write_bytes(m1)                                        # the version from before the move
        (yard / "kept-local.txt").write_text(f"based.py {mark(joint['based'])} y is seven\n", encoding="utf-8", newline="\n")
        where = lambda path: up / "kit" / ("rack" if path.name == "moved.py" else "") / path.name  # noqa: E731
        found = {row["name"]: (row["kind"], row.get("back")) for row in plan(yard.parents[1], where, up)}
        assert found == {"joined.py": ("behind", 1), "based.py": ("merge", None), "moved.py": ("behind", 1)}, found
        # every name is followed: the merge row tells the rename first, yet the branch's edit of the new name is older
        # than the merge, and the main line's edit of the old name is newer than the branch's rename
        seen = [mark(data) for data in versions(up, "kit/walked_on.py")]
        assert seen == [mark(data) for data in (joint["walked_on"], foot(w1), side(w1), w1)], seen
        # renames.txt gives two old paths for moved.py, by a folder's line and by its own: only the one the commit of the
        # move deletes is its past. flip.py lives on, and its versions are not moved.py's
        assert former(up, "kit/rack/moved.py") == ["kit/shelf/moved.py", "kit/flip.py"], former(up, "kit/rack/moved.py")
        assert [mark(data) for data in versions(up, "kit/rack/moved.py")] == [mark(m2), mark(m1)]
        assert former(up, "kit/joined.py") == [] and former(Path(tmp), "kit/rack/moved.py") == []     # a comment; no list at all
        flips = [row for changes in walk(up) for row in changes if row[1] == "kit/flip.py"]
        assert len(flips) == 4 and flips[0] is flips[2], "a row two commits print is held twice"
        # a git older than 2.31 refuses the word that asks for a merge's changes: the log is read again with -m and
        # the verdicts are the same. The stand-in is such a git: it fails on that word, and is the real git for the rest
        global GIT
        stand_in = Path(tmp) / "git_2_30.py"
        stand_in.write_text("import subprocess, sys\nif any(word.startswith('--diff-merges') for word in sys.argv):\n"
                            "    sys.exit(128)\nrun = subprocess.run(['git', *sys.argv[1:]], capture_output=True)\n"
                            "sys.stdout.buffer.write(run.stdout)\nsys.exit(run.returncode)\n", encoding="utf-8")
        newer, GIT = GIT, (sys.executable, "-B", str(stand_in), *GIT[1:])
        WALKS.clear()
        try:
            older = {row["name"]: (row["kind"], row.get("back")) for row in plan(yard.parents[1], where, up)}
            assert older == found, older
            assert [mark(data) for data in versions(up, "kit/walked_on.py")] == seen, "an older git's log gave other versions"
        finally:
            GIT = newer
            WALKS.clear()
    import doctorGHM as doctor
    assert mark(Path(__file__).read_bytes()) == doctor.fingerprint(Path(__file__)), "not the doctor's fingerprint"
    assert shipped(Path("nothing_ships_this.py")) is None and shipped(Path("graph_fresh.py")) == doctor.SHIPPED["graph_fresh.py"]
    assert all(shipped(Path(name)) == doctor.G / rel and (doctor.G / rel).is_file() for name, rel in SHARED.items())
    print("upstreamGHM selftest OK")
    return 0


def heed() -> None:
    """From here on, a signal that ends this program (SIGTERM, and SIGHUP where there is one) ends it as Ctrl+C does,
    by an exception: warmrun.limited then stops the selftest, hook or Assay call that is running, with its group.
    Each of those runs in a process group of its own (2027-01-01), so a signal sent to the sync's group (a terminal
    closed, a `timeout` around it) does not reach it, and by default such a signal ends the sync at once with nothing
    stopped: the selftest then ran on with nobody waiting for it.
    A signal that is ignored when the sync starts stays ignored: under `nohup` a hangup is there to be lived through.
    And the first signal is the only one heeded: a closed terminal sends its hangup twice within a millisecond
    (measured on Linux, 2027-01-01), and the second, raised inside the stop the first had begun, cut that stop short
    before its kill.
    Left as it was: Windows, which has no SIGHUP and where no other program can send a SIGTERM a handler sees.
    Not mended: a signal that arrives while a selftest is being stopped at its limit cuts that stop short the same
    way (warmrun.stop_tree sends its kill after a wait). The sync then ends when that selftest does, and since later
    signals are ignored, only Ctrl+C or SIGKILL ends it sooner."""
    import signal
    names = [name for name in ("SIGTERM", "SIGHUP") if hasattr(signal, name)]

    def end(number, frame):
        for name in names:
            signal.signal(getattr(signal, name), signal.SIG_IGN)
        raise SystemExit(128 + number)
    for name in names:
        try:
            if signal.getsignal(getattr(signal, name)) != signal.SIG_IGN:
                signal.signal(getattr(signal, name), end)
        except (ValueError, OSError):                       # not the main thread: as it was
            pass


def main(argv: list[str]) -> int:
    if argv[:1] == ["--selftest"]:
        return selftest()
    flags = [a for a in argv if a.startswith("-")]
    places = [a for a in argv if not a.startswith("-")]
    if len(places) != 1 or set(flags) - {"--write", "--all"}:
        print(__doc__.split("\n\n")[1])
        return 2
    ws = Path(places[0]).resolve()
    if not (ws / ".claude" / "hooks").is_dir():
        print(f"REFUSED: {ws.as_posix()} has no .claude/hooks folder")
        return 2
    heed()
    code, lines = sync(ws, shipped, GM, write="--write" in flags, every="--all" in flags)
    print("\n".join(lines))
    return code


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
