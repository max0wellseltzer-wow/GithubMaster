"""worktree.keepsake: before a git worktree is removed, copies what the removal would destroy, then refuses once.

    PreToolUse hook (Bash, PowerShell, Monitor):  python -S -B .claude/hooks/worktree_keepsake.py --hook
    python worktree_keepsake.py --selftest

Why: guard.worktree refuses and saves nothing, so a removal made anyway (by a person, or a tool that hooks do not see)
loses the files. This one first copies them into <git folder>/ghm-keepsake/<worktree>-<id>/, which outlives the
worktree and is never tracked: changed and new files, edits behind assume-unchanged or skip-worktree, ignored files the
main checkout has no identical copy of, a staged version (staged.patch); a commit only a detached HEAD holds gets the
ref refs/keepsake/<worktree>-<id>. The first removal is refused and names the folder. The same removal again passes
this piece, since every file is kept; a file changed since, or one too big to copy, refuses it again.
Read: `git worktree remove`, `rm -r` of a worktree or a folder above worktrees, `orca worktree rm|remove|delete`.
Not kept: dependency and cache folders, build output beside the file that builds it, links, files outside a worktree. The copies are in the repository's git folder and go with the repository.
The list of rebuildable names and the compare with the main checkout are adapted from Orca (MIT, Lovecast Inc.); the
command reading is guard.worktree's.
Cost every session: 0 at start; one parse per shell command, copies only when a worktree is being removed.
Measured: 2027-01-01, 23 made-up cases (15 lose files): refused 15, every file still there after a forced removal
15, refused a harmless removal 0 of 8; guard.worktree as it was refused 3 and kept 0. Not measured in a real session.
"""

from __future__ import annotations

import filecmp
import hashlib
import os
import re
import shutil
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)] + [str(p / rest) for p in HERE.parents if p.name == "loadout" for rest in ("kits", "guards/guard/guard.worktree")]
import hookkit as kit  # noqa: E402
import guard_worktree as guard  # noqa: E402

ALWAYS = frozenset("node_modules bower_components .pnpm-store __pycache__ .pytest_cache .mypy_cache .ruff_cache .tox "
                   ".venv venv .next .nuxt .svelte-kit .turbo .parcel-cache .gradle .dart_tool .nyc_output".split())
BUILT = frozenset("build out dist target vendor coverage".split())       # rebuildable only beside what builds them
BUILDERS = ("package.json", "Cargo.toml", "go.mod", "composer.json", "pyproject.toml", "setup.py", "pom.xml",
            "build.gradle", "build.gradle.kts", "Makefile", "CMakeLists.txt", "Gemfile")
JUNK = (".DS_Store", "Thumbs.db", "desktop.ini", ".eslintcache")
PRECIOUS = re.compile(r"^\.env(?!.*\.(example|sample|template)$)|\.(pem|key|p12|pfx|jks|keystore|db|sqlite3?)$")
MAX_FILE, MAX_TOTAL, MAX_FILES = 50_000_000, 200_000_000, 2000


def rebuildable(folder: Path, rel: str) -> bool:
    parts = rel.split("/")
    if ALWAYS.intersection(parts[:-1]) or parts[-1] in JUNK or parts[-1].endswith((".pyc", ".pyo", ".tsbuildinfo")):
        return True
    if PRECIOUS.search(parts[-1]):
        return False
    return any(part in BUILT and any(folder.joinpath(*parts[:i], name).is_file() for name in BUILDERS)
               for i, part in enumerate(parts[:-1]))


def listed(folder: Path, *args: str) -> list[str]:
    return [name for name in kit.git(folder, *args, "-z").split("\0") if name]


def under(folder: Path, rel: str) -> list[str]:
    """The files at a path git listed. A listed folder is walked; links are never followed, nor dependency folders."""
    path = folder / rel
    if "\ufffd" in rel:                  # a name that is not utf-8: kept so that stat() fails and the removal is refused
        return [rel]
    if path.is_symlink():
        return []
    if not path.is_dir():
        return [rel] if path.is_file() else []
    found = []
    for at, dirs, files in os.walk(path):
        dirs[:] = [d for d in dirs if d not in ALWAYS]
        found += [(Path(at) / f).relative_to(folder).as_posix() for f in files if not (Path(at) / f).is_symlink()]
        if len(found) > MAX_FILES:
            break
    return found


def would_lose(folder: Path, main: Path) -> list[str]:
    """The files in this worktree whose current bytes exist nowhere a removal leaves them."""
    changed = listed(folder, "diff", "HEAD", "--name-only", "--no-renames", "--no-ext-diff", "--diff-filter=d")
    for row in listed(folder, "ls-files", "-v", "-s"):             # edits git status is told to hide
        meta, _, name = row.partition("\t")
        tag, mode, sha = meta.split()[:3]
        if (tag.islower() or tag == "S") and mode.startswith("100") and (folder / name).is_file():
            if kit.git(folder, "hash-object", "--", name).strip() != sha:
                changed.append(name)
    loose = (listed(folder, "ls-files", "--others", "--exclude-standard")
             + listed(folder, "ls-files", "--others", "--ignored", "--exclude-standard", "--directory", "--no-empty-directory"))

    def copied(rel: str) -> bool:
        try:
            return main != folder and filecmp.cmp(folder / rel, main / rel, shallow=False)
        except OSError:
            return False
    new = [f for entry in loose for f in under(folder, entry) if not rebuildable(folder, f) and not copied(f)]
    return sorted({f for name in changed for f in under(folder, name)} | set(new))


def keep(folder: Path) -> tuple[str, bool]:
    """Copies what removing `folder` would destroy. Returns (what to tell the session, True when all of it was already
    kept by an earlier call). ("", True) when nothing is at risk."""
    if not (folder / ".git").exists():
        return "", True
    main = Path(kit.git(folder, "worktree", "list", "--porcelain").partition("\n")[0].removeprefix("worktree ")).resolve()
    files = would_lose(folder, main)
    staged = kit.git(folder, "diff", "--cached", "--raw", "--no-abbrev")        # names the staged blobs
    head = ""
    if not kit.git(folder, "symbolic-ref", "-q", "HEAD").strip():
        if kit.git(folder, "rev-list", "-1", "HEAD", "--not", "--branches", "--remotes", "--tags").strip():
            head = kit.git(folder, "rev-parse", "HEAD").strip()
    if not (files or staged or head):
        return "", True
    copy, left, total, seen = [], [], 0, hashlib.sha1((staged + head).encode("utf-8", "replace"))
    for rel in files:
        info = (folder / rel).stat()
        if len(copy) >= MAX_FILES or info.st_size > MAX_FILE or total + info.st_size > MAX_TOTAL:
            left.append(rel)
            continue
        copy.append(rel)
        total += info.st_size
        seen.update(f"{rel}\0{info.st_size}\0{info.st_mtime_ns}\0".encode("utf-8", "surrogateescape"))
    mark = f"{folder.name}-{seen.hexdigest()[:10]}"
    common = (folder / kit.git(folder, "rev-parse", "--git-common-dir").strip()).resolve()
    dest = common / "ghm-keepsake" / mark
    had = dest.is_dir()
    if head:
        kit.git(folder, "update-ref", f"refs/keepsake/{mark}", head)
    if not had:
        dest.parent.mkdir(mode=0o700, exist_ok=True)
        part = Path(tempfile.mkdtemp(dir=dest.parent, prefix="part-"))     # renamed when whole: half a copy is no copy
        for rel in copy:
            (part / "files" / rel).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(folder / rel, part / "files" / rel)
        if staged:               # git writes the file itself: the patch keeps bytes that are not text
            kit.git(folder, "diff", "--cached", "--binary", "--no-ext-diff", "--no-textconv", f"--output={part / 'staged.patch'}")
        (part / "kept.txt").write_text("".join(f"{rel}\n" for rel in copy) + "".join(f"NOT KEPT {rel}\n" for rel in left),
                                       encoding="utf-8", errors="replace", newline="\n")
        part.rename(dest)
    shown = sorted(files, key=lambda name: "/.git/" in name)        # a nested repository's own files last
    names = ", ".join((shown or ["a staged change or a detached commit"])[:5])
    told = f"{folder.name} holds {len(files)} file(s) a removal would destroy ({names}). Copies are in {dest}."
    if left:
        told += f" NOT copied, too big: {', '.join(left[:5])}. Move them out first."
    else:
        told += " Commit or move what you still need, or run the same removal again."
    return told, had and not left


def targets(command: str, cwd: Path) -> list[Path]:
    """The worktrees the command would remove. An Orca selector that names no folder or branch means any linked one."""
    found = [folder for _, folder in guard.removals(command, cwd) if folder]
    for words in kit.commands(command, slashes=os.name == "nt"):
        if words[:1] == ["cd"] and len(words) > 1:
            cwd = (cwd / os.path.expanduser(words[1])).resolve()
        if words[:2] != ["orca", "worktree"] or words[2:3] not in (["rm"], ["remove"], ["delete"]):
            continue
        given = [w.partition("=")[2] if "=" in w else words[i + 1] if i + 1 < len(words) else ""
                 for i, w in enumerate(words) if w.partition("=")[0] == "--worktree"]
        kind, _, value = (given[-1] if given else "").partition(":")
        if kind == "path" or (kind == "id" and "::" in value):
            found.append((cwd / value.split("::", 1)[-1]).resolve())
            continue
        trees = [dict(line.partition(" ")[::2] for line in block.split("\n"))
                 for block in kit.git(cwd, "worktree", "list", "--porcelain").split("\n\n")[1:] if block.strip()]
        named = [t for t in trees if kind == "branch" and t.get("branch", "").removeprefix("refs/heads/") == value.removeprefix("refs/heads/")]
        found += [Path(t["worktree"]) for t in named or trees if "worktree" in t]
    return found


def verdict(command: str, cwd: Path) -> str:
    """Why to stop this command now, or "" when it removes nothing that is not already kept."""
    told = []
    for folder in dict.fromkeys(targets(command, cwd)):
        try:
            why, kept = keep(folder)
        except OSError as err:
            why, kept = f"{folder.name} could not be copied ({err.strerror or err}); nothing was removed.", False
        if why and not kept:
            told.append(why)
    return " ".join(told)


def reply(ev: dict) -> dict | None:
    ev = kit.as_bash(ev)
    if ev.get("tool_name") != "Bash":
        return None
    why = verdict(kit.command(ev), Path(ev.get("cwd") or os.getcwd()))
    return kit.deny(f"worktree.keepsake: {why}") if why else None


def selftest() -> int:
    import subprocess
    bad = []
    with tempfile.TemporaryDirectory() as tmp:
        top = Path(tmp).resolve() / "repo"
        env = {**{k: v for k, v in os.environ.items() if not k.startswith("GIT_")}, "GIT_AUTHOR_NAME": "t",
               "GIT_AUTHOR_EMAIL": "t@t", "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@t"}

        def run(*a, at=top):
            return subprocess.run(["git", *a], cwd=at, capture_output=True, env=env).stdout.decode("utf-8", "replace")

        def put(rel, text, root=None):
            path = (root or top / "wt") / rel
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text, encoding="utf-8")

        def copies(rel):
            return [p.read_text(encoding="utf-8") for p in (top / ".git" / "ghm-keepsake").glob(f"*/files/{rel}")]

        top.mkdir()
        run("init", "-q", "-b", "main")
        put("a.txt", "a", top)
        put(".gitignore", ".env\n*.log\nout/\ndist/\nnode_modules/\nshared\nbig/\n", top)
        run("add", ".")
        run("commit", "-qm", "a")
        run("worktree", "add", "-q", "wt", "-b", "w")
        wt, gone = top / "wt", "git worktree remove wt"
        bad += ["a clean worktree was refused"] * bool(verdict(gone, top))
        put("node_modules/x/i.js", "dep")
        put(".env", "same", top)
        put(".env", "same")
        bad += ["dependencies or a file the main checkout also holds were refused"] * bool(verdict(gone, top))

        wanted = {".env": "mine", "research/run.log": "results", "deploy/out/prod.keystore": "store", "a.txt": "edit", "new.py": "work"}
        for rel, text in wanted.items():
            put(rel, text)
        run("update-index", "--assume-unchanged", "a.txt", at=wt)
        first = verdict(gone, top)
        bad += ["a removal that loses files was not refused"] * ("5 file(s)" not in first)
        bad += [f"not copied: {rel}" for rel, text in wanted.items() if copies(rel) != [text]]
        bad += ["the same removal, all of it kept, was refused again"] * bool(verdict(gone, top))
        put("new.py", "work, changed since")
        bad += ["a file changed after the copy did not refuse again"] * (not verdict(gone, top))

        (Path(tmp) / "outside.txt").write_text("not ours", encoding="utf-8")
        if os.name != "nt":
            os.symlink(Path(tmp) / "outside.txt", wt / "shared")
            verdict(gone, top)
            bad += ["a link was followed out of the worktree"] * bool(copies("shared"))

        run("worktree", "add", "-q", "two", "-b", "t")
        two = top / "two"
        put(".env", "orca's", two)
        for line in ("orca worktree rm --worktree path:two", "orca worktree remove --worktree=branch:t --force",
                     f"orca worktree delete --worktree id:r::{two.as_posix()}", "orca worktree rm --worktree name:x"):
            shutil.rmtree(top / ".git" / "ghm-keepsake")
            bad += [f"not refused: {line}"] * ("two holds" not in verdict(line, top))
        bad += ["orca listing was taken for a removal"] * bool(verdict("orca worktree list", top))
        (two / ".env").unlink()

        run("checkout", "-q", "--detach", at=two)
        put("d.txt", "only here", two)
        run("add", "d.txt", at=two)
        run("commit", "-qm", "d", at=two)
        bad += ["a detached commit was not refused"] * (not verdict("git worktree remove two", top))
        bad += ["a detached commit was not given a ref"] * ("only here" not in run("log", "--all", "-p"))

        put("b.txt", "staged version", two)
        run("add", "b.txt", at=two)
        put("b.txt", "later version", two)
        verdict("git worktree remove --force two", top)
        patches = "".join(p.read_text(encoding="utf-8") for p in (top / ".git" / "ghm-keepsake").glob("*/staged.patch"))
        bad += ["a staged version was not kept"] * ("staged version" not in patches)
        (two / "c.bin").write_bytes(b"caf\xe9\n")
        run("add", "c.bin", at=two)
        verdict("git worktree remove --force two", top)
        raw = b"".join(p.read_bytes() for p in (top / ".git" / "ghm-keepsake").glob("*/staged.patch"))
        bad += ["a staged file that is not utf-8 was not kept byte for byte"] * (b"+caf\xe9" not in raw)

        put("dist/app.js", "built", two)
        put("package.json", "{}", two)
        put("big/blob", "x" * 100, two)
        global MAX_FILE
        was, MAX_FILE = MAX_FILE, 50
        told = [verdict("git worktree remove two", top) for _ in range(2)]
        MAX_FILE = was
        bad += ["a file too big to copy let the second removal through"] * ("too big: big/blob" not in told[1])
        bad += ["build output beside its package.json was copied"] * bool(copies("dist/app.js"))
        ev = {"hook_event_name": "PreToolUse", "tool_name": "Bash", "cwd": str(top), "tool_input": {"command": "rm -rf wt"}}
        put("new.py", "again")
        bad += ["rm -r through the hook was not refused"] * (reply(ev) is None)
    return kit.report("worktree.keepsake", bad)


if __name__ == "__main__":
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else kit.run(reply)
