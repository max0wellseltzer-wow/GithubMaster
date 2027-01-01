"""upstreamGHM - bring a workspace's hook copies level with GithubMaster's in one checked sync, its rulings kept.

    ghm upstream <ws>                  what a sync would do to each hook copy; changes nothing; exit 1 if any is not level
    ghm upstream <ws> --write          do it: every new copy is checked before it is kept, or all of them are taken back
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

A copy with uncommitted changes is never written: a sync has to be something `git checkout` can take back.

`--write` checks, in order. The first three refuse one file; the last two take the whole sync back:
    compiles   the new copy parses
    assay      `assay.py keep --gate` in a throwaway store: the copy's last versions from the workspace's history,
               then the new one. Assay is found by ASSAY_SRC, else a folder `assay` beside GithubMaster; without
               it the line says `not gated by Assay` and the sync goes on
    written    the new copies and kept-local.txt
    selftests  each written copy that has a --selftest: one that passed before and fails now
    harmony    every hook the settings run on PreToolUse, PostToolUse, UserPromptSubmit, Notification and
               SubagentStart (--all: every event) gets its harmless synthetic event before and after the write:
               one that exits non-zero or refuses now, and did not before
"""
from __future__ import annotations

import ast
import difflib
import hashlib
import json
import os
import subprocess
import sys
import tempfile
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
GM = HERE.parent
sys.path[:0] = [str(HERE)]
LAST = 12              # versions of a copy handed to Assay before the new one (it rules at 3)
WAIT = 120             # seconds one selftest or one Assay call may take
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


def git(root: Path, *words: str) -> tuple[int, bytes]:
    try:
        run = subprocess.run(["git", "-c", "core.quotepath=off", "-c", "color.ui=never", "-c", "log.showSignature=false",
                              *words], cwd=root, capture_output=True)      # a machine's config reshapes what log prints
    except OSError:
        return 127, b""
    return run.returncode, run.stdout


WALKS: dict = {}       # (checkout, its HEAD) -> every commit's changes, newest first: one walk serves every copy


def walk(root: Path) -> list[list[tuple]]:
    """Each commit's file changes as (old path, new path, new blob), newest commit first, renames told as such. A merge's
    own result counts too (--cc: where it is neither parent's, as a resolved conflict is): brain's cut_ask.py was such a
    version of GithubMaster's, byte for byte, and was called `unruled` because no single-parent commit wrote it (2026-12-31).
    The merges are a second walk with no rename search: one `log --cc -M` over the whole history took 12 s of CPU
    here against 0.3 s before it; the two walks take 0.4 s (3,973 commits, 1,593 merges, 2027-01-01)."""
    head = git(root, "rev-parse", "HEAD")[1].strip()
    if (str(root), head) not in WALKS:
        code, raw = git(root, "log", "--raw", "-M", "--no-abbrev", "--format=%x01%H")
        failed, both = git(root, "log", "--merges", "--cc", "--raw", "--no-renames", "--no-abbrev", "--format=%x01%H")
        merges = {}
        for block in both.decode("utf-8", "replace").split("\x01") if not failed else []:
            name, _, body = block.partition("\n")
            merges[name.strip()] = [(path, path, meta.split()[-2]) for meta, _, path in (line.partition("\t") for line in body.splitlines())
                                    if meta.startswith("::") and len(meta.split()) >= 7 and path]   # n+1 modes, n+1 blobs, status
        commits = []
        for block in raw.decode("utf-8", "replace").split("\x01") if not code else []:
            name, _, body = block.partition("\n")
            changes = list(merges.get(name.strip(), ()))
            for line in body.splitlines():
                meta, _, names = line.partition("\t")
                parts = meta.split()
                if line.startswith(":") and len(parts) == 5 and names:
                    old, _, new = names.partition("\t")
                    changes.append((old, new or old, parts[3]))
            commits.append(changes)
        WALKS[(str(root), head)] = commits
    return WALKS[(str(root), head)]


def version_ids(root: Path, rel: str) -> list[str]:
    """git's blob id of every version of root/rel it holds, newest first, through its renames; each once."""
    blobs: list[str] = []
    for changes in walk(root):
        for old, new, blob in changes:
            if new == rel:
                if set(blob) != {"0"} and blob not in blobs:
                    blobs.append(blob)
                rel = old
                break
    return blobs


def versions(root: Path, rel: str) -> list[bytes]:
    """Every version of root/rel that git holds, newest first, through its renames; each once."""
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
                row.update(kind="no ruling", note=gone.format(why, "as it is now"))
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


def assay_home() -> Path | None:
    """Assay's command, in the checkout ASSAY_SRC names, else in a folder `assay` beside GithubMaster. None: not there."""
    named = os.environ.get("ASSAY_SRC")
    tool = (Path(named) if named else GM.parent / "assay") / "assay" / "assay.py"
    return tool if tool.is_file() else None


def assay_gate(tool: Path, ws: Path, path: Path, new: bytes) -> str:
    """'' when Assay keeps the new copy after the copy's own last versions; else its REFUSED lines, joined."""
    rel = below(ws, path)
    past = list(reversed(versions(ws, rel)[:LAST])) if rel else []
    if not past or mark(past[-1]) != mark(path.read_bytes()):
        past.append(path.read_bytes())
    with tempfile.TemporaryDirectory(prefix="ghm-upstream-assay-") as tmp:
        def keep(data: bytes, *more: str):
            return subprocess.run([sys.executable, "-I", "-B", str(tool), "keep", path.name, "-", "--repo", tmp, "--out",
                                   str(Path(tmp) / "store"), *more], input=lf(data), capture_output=True, timeout=WAIT)
        try:
            for old in past:
                keep(old)
            run = keep(new, "--gate")
        except (OSError, subprocess.TimeoutExpired) as error:
            return f"Assay could not be asked ({type(error).__name__})"
    said = run.stdout.decode("utf-8", "replace").strip().splitlines()
    return "" if run.returncode == 0 else "; ".join(line.strip() for line in said if line.strip()) or f"Assay exit {run.returncode}"


def selftest_of(ws: Path, path: Path) -> bool | None:
    """Whether the copy's own --selftest passes; None when it has none to run."""
    if b"--selftest" not in path.read_bytes():
        return None
    try:
        return subprocess.run([sys.executable, "-B", str(path), "--selftest"], cwd=ws, capture_output=True, stdin=subprocess.DEVNULL,
                              timeout=WAIT, env={**os.environ, "CLAUDE_PROJECT_DIR": str(ws)}).returncode == 0
    except (OSError, subprocess.TimeoutExpired):
        return False


def harmony(ws: Path, every: bool = False) -> dict:
    """{(event, tool, command): '' or what went wrong} for each hook the settings run, asked once with the
    physiotherapist's harmless event for it, as Claude Code would run it."""
    import physiotherapistGHM as physio
    events = physio.PROBE_EVENTS + (EVERY if every else ())
    env, said = {**os.environ, "CLAUDE_PROJECT_DIR": str(ws)}, {}
    for hook in physio.hooks_of(ws):
        if hook["event"] not in events or (hook["async"] and not every):
            continue
        for tool in physio.tools_for(hook):
            call = physio.hook_call(hook["command"], ws)
            try:
                run = subprocess.run(call["args"], shell=call["shell"], cwd=ws, env=env, capture_output=True, text=True,
                                     input=physio.event_json(hook["event"], tool, ws), encoding="utf-8", errors="replace",
                                     timeout=physio.PROBE_TIMEOUT * 4)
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
                     + (f". `ghm upstream {ws.as_posix()} --write` brings {len(todo)} level, each checked first" if todo else ""))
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
    if todo and not tool:
        lines.append("not gated by Assay: no checkout (set ASSAY_SRC, or put `assay` beside GithubMaster)")
    place = ws / ".claude" / "hooks" / "kept-local.txt"
    old_kept = place.read_bytes() if place.is_file() else None
    before = {row["name"]: (row["path"].read_bytes(), selftest_of(ws, row["path"])) for row in todo}
    asked = harmony(ws, every) if todo else {}
    for row in todo:
        crlf = b"\r\n" in before[row["name"]][0]
        row["path"].write_bytes(row["new"].replace(b"\n", b"\r\n") if crlf else row["new"])
    moved = {row["name"]: row["mark"] for row in todo if row["named"]}
    if moved:
        place.write_bytes(kept_text(old_kept.decode("utf-8", "replace"), moved).encode("utf-8"))
    broke = [f"{row['name']}'s own selftest passed before and fails now" for row in todo
             if before[row["name"]][1] and not selftest_of(ws, row["path"])]
    if todo and not broke:
        broke = [f"{event} {tool + ' ' if tool else ''}hook `{command[-70:]}` now {wrong}"
                 for (event, tool, command), wrong in harmony(ws, every).items() if wrong and not asked.get((event, tool, command))]
    if broke:
        for row in todo:
            row["path"].write_bytes(before[row["name"]][0])
        if moved:
            place.write_bytes(old_kept)
        lines += [f"BROKE      {line}" for line in broke]
        lines.append(f"UPSTREAM {ws.name}: TAKEN BACK. {len(todo)} copies were written, {len(broke)} thing(s) that worked "
                     "before did not after, and every file is as it was")
        return 1, lines
    marks = sum(1 for name in moved if moved[name])
    lines.append(f"UPSTREAM {ws.name}: wrote {len(todo)} of {len(rows)} copies"
                 + (f", {marks} new fingerprint(s) and {len(moved) - marks} line(s) out of kept-local.txt" if moved else "")
                 + (f"; {len(refused)} refused" if refused else "") + (f"; {left} left for a person" if left else "")
                 + (f". Checked: each parses, {'Assay kept each' if tool else 'no Assay'}, "
                    f"{sum(1 for _, passed in before.values() if passed)} selftest(s) still pass, {len(asked)} hook call(s) in harmony"
                    if todo else ": nothing to write") + (". Look with `git diff`, then commit" if todo else ""))
    return (1 if refused or left else 0), lines


def shipped(path: Path) -> Path | None:
    """GithubMaster's source of a workspace's hook copy, by the doctor's own rules; None when the file is the workspace's."""
    import doctorGHM as doctor
    if path.name in SHARED:
        return doctor.G / SHARED[path.name]
    source = doctor.G / doctor.RENAMED[path.name] if path.name in doctor.RENAMED else doctor.SHIPPED.get(path.name)
    return None if source and path.name in doctor.RENAMED and not doctor.ours(path, source) else source


def selftest() -> int:
    """A made-up GithubMaster with three versions of each hook and a workspace holding every kind of copy."""
    # The made-up repos answer to no machine config (the bench's hostile machine signs, turns line ends, runs its hooks).
    calm = ["-c", "user.name=t", "-c", "user.email=t@t", "-c", "commit.gpgsign=false", "-c", "core.autocrlf=false",
            "-c", "core.safecrlf=false", "-c", f"core.hooksPath={os.devnull}"]
    body = lambda *extra: "".join(f"{line}\n" for line in ("import sys", "def answer():", "    return 1", "x = 0",  # noqa: E731
                                                            "y = 0", "z = 0", *extra, "sys.exit(0)")).encode()
    with tempfile.TemporaryDirectory(prefix="ghm-upstream-test-") as tmp:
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

        # a copy whose selftest passed and now fails takes the whole sync back; so does a hook that starts to fail
        (hooks / "stale_line.py").write_bytes(v1["stale_line"])
        commit(ws, "behind again")
        for bad, told in ((body("if '--selftest' in sys.argv: sys.exit(3)"), "selfcheck.py's own selftest passed before and fails now"),
                          (None, "UserPromptSubmit hook `")):
            if bad:
                (hooks / "selfcheck.py").write_bytes(body("# --selftest passes"))
                commit(ws, "a selftest")
                (src / "kit" / "selfcheck.py").write_bytes(body("# --selftest passes"))
                commit(src, "the selftest upstream")
                (src / "kit" / "selfcheck.py").write_bytes(bad)
            else:
                (src / "kit" / "selfcheck.py").write_bytes(body("# --selftest passes"))
                (hooks / "behind.py").write_bytes(v2["behind"])
                commit(ws, "behind.py behind again")
                (src / "kit" / "behind.py").write_bytes(body("# behind four").replace(b"sys.exit(0)", b"sys.exit(3)"))
            was = {path.name: path.read_bytes() for path in hooks.iterdir()}
            code, lines = sync(ws, source_of, src, write=True, assay=None)
            said = "\n".join(lines)
            assert code == 1 and told in said and "TAKEN BACK" in lines[-1], said
            assert {path.name: path.read_bytes() for path in hooks.iterdir()} == was, "a sync taken back left a file changed"
        assert "now exit 3" in said, said
        (src / "kit" / "behind.py").write_bytes(v3["behind"] + b"# five\n")
        (src / "kit" / "selfcheck.py").write_bytes(body("# --selftest passes", "# and still does"))
        code, lines = sync(ws, source_of, src, write=True, assay=None)
        assert "1 selftest(s) still pass, 1 hook call(s) in harmony" in lines[-1] and (hooks / "behind.py").read_bytes().endswith(b"# five\n"), lines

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
    import doctorGHM as doctor
    assert mark(Path(__file__).read_bytes()) == doctor.fingerprint(Path(__file__)), "not the doctor's fingerprint"
    assert shipped(Path("nothing_ships_this.py")) is None and shipped(Path("graph_fresh.py")) == doctor.SHIPPED["graph_fresh.py"]
    assert all(shipped(Path(name)) == doctor.G / rel and (doctor.G / rel).is_file() for name, rel in SHARED.items())
    print("upstreamGHM selftest OK")
    return 0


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
    code, lines = sync(ws, shipped, GM, write="--write" in flags, every="--all" in flags)
    print("\n".join(lines))
    return code


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
