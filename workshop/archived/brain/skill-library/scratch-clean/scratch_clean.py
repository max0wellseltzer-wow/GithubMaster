"""scratch_clean.py - delete files and folders the session itself made, and nothing else: only strictly inside a
scratch root that is itself inside the system temp folder (or $CLAUDE_JOB_DIR), never the root itself, never through
a link (a symlink or junction is unlinked, its target is never entered), read-only files (git objects) included.

    python scratch_clean.py --root <scratchpad> PATH [PATH ...] [--dry-run]
    python scratch_clean.py --selftest

Relative PATHs are taken from the current directory. Prints one line per PATH: removed (files, dirs, links) or
REFUSED with the reason. Exit 0 when nothing was refused, 1 when anything was, 2 bad arguments.
"""
from __future__ import annotations

import argparse
import os
import stat
import subprocess
import sys
import tempfile
from pathlib import Path

_isjunction = getattr(os.path, "isjunction", lambda p: False)


def is_link(p: Path) -> bool:
    return os.path.islink(p) or _isjunction(p)


def inside(child: Path, parent: Path) -> bool:
    try:
        child.relative_to(parent)
        return True
    except ValueError:
        return False


def allowed_roots(roots: list[str]) -> tuple[list[Path], list[str]]:
    bases = [Path(os.path.realpath(tempfile.gettempdir()))]
    if os.environ.get("CLAUDE_JOB_DIR"):
        bases.append(Path(os.path.realpath(os.environ["CLAUDE_JOB_DIR"])))
    good, bad = [], []
    for r in roots:
        rp = Path(os.path.realpath(r))
        if not rp.is_dir():
            bad.append(f"REFUSED root {r}: not a folder")
        elif not any(inside(rp, b) and rp != b for b in bases):
            bad.append(f"REFUSED root {r}: not inside the temp folder or $CLAUDE_JOB_DIR")
        else:
            good.append(rp)
    return good, bad


def _long(p) -> str:
    """Windows: the extended-length form of an absolute path, so paths past the 260-character MAX_PATH limit can be
    listed, tested and deleted (2026-10-16: is_dir() said False on one and unlink raised FileNotFoundError)."""
    s = os.path.abspath(str(p))
    if os.name != "nt" or s.startswith("\\\\?\\"):
        return s
    return "\\\\?\\UNC\\" + s[2:] if s.startswith("\\\\") else "\\\\?\\" + s


def _unlink(p: Path, dry: bool) -> None:
    if dry:
        return
    try:
        os.unlink(p)
    except PermissionError:
        os.chmod(p, stat.S_IWRITE | stat.S_IREAD)
        os.unlink(p)


def _unlink_link(p: Path, dry: bool) -> None:
    if dry:
        return
    try:
        os.unlink(p)
    except (IsADirectoryError, PermissionError, OSError):
        os.rmdir(p)                      # a directory symlink or junction on Windows: removes the link only


def remove(p: Path, dry: bool, n: dict) -> None:
    p = Path(_long(p))                   # long Windows paths: every check and delete below sees the real entry
    if is_link(p):
        _unlink_link(p, dry)
        n["links"] += 1
    elif p.is_dir():
        with os.scandir(p) as it:
            entries = [Path(e.path) for e in it]
        for c in entries:
            remove(c, dry, n)
        if not dry:
            os.rmdir(p)
        n["dirs"] += 1
    else:
        _unlink(p, dry)
        n["files"] += 1


def clean(paths: list[str], roots: list[Path], dry: bool = False) -> tuple[int, list[str]]:
    out, refused = [], 0
    for raw in paths:
        p = Path(os.path.abspath(raw))
        if not os.path.lexists(p):
            out.append(f"absent  {raw}")
            continue
        parent = Path(os.path.realpath(p.parent))          # where the entry really lives
        target = parent / p.name
        root = next((r for r in roots if inside(target, r) and target != r), None)
        why = None
        if root is None:
            why = "not strictly inside a scratch root"
        elif not is_link(p) and Path(os.path.realpath(p)) != target:
            why = "resolves somewhere else"
        if why:
            refused += 1
            out.append(f"REFUSED {raw}: {why}")
            continue
        n = {"files": 0, "dirs": 0, "links": 0}
        remove(target, dry, n)
        out.append(f"{'would remove' if dry else 'removed'} {raw}: {n['files']} files, {n['dirs']} dirs, "
                   f"{n['links']} links (targets untouched)")
    return refused, out


def _mklink_dir(link: Path, target: Path) -> bool:
    try:
        os.symlink(target, link, target_is_directory=True)
        return True
    except (OSError, NotImplementedError):
        pass
    if os.name == "nt":
        r = subprocess.run(["cmd", "/c", "mklink", "/J", str(link), str(target)], capture_output=True)
        return r.returncode == 0
    return False


def _selftest() -> bool:
    ok = {}
    base = Path(tempfile.mkdtemp(prefix="scratchclean_"))
    root, outside = base / "root", base / "outside"
    (root / "tree" / "sub").mkdir(parents=True)
    outside.mkdir()
    (outside / "keep.txt").write_text("precious", encoding="utf-8")
    (root / "a.txt").write_text("x", encoding="utf-8")
    ro = root / "tree" / "sub" / "pack.idx"
    ro.write_text("git object", encoding="utf-8")
    os.chmod(ro, stat.S_IREAD)
    (root / "tree" / "b.pyc").write_text("y", encoding="utf-8")
    roots, bad = allowed_roots([str(root)])
    ok["a temp-folder root is accepted"] = roots == [Path(os.path.realpath(root))] and not bad
    _, bad = allowed_roots([str(Path.home())])
    ok["a root outside temp is refused"] = len(bad) == 1 and "not inside the temp folder" in bad[0]
    _, bad = allowed_roots([tempfile.gettempdir()])
    ok["the temp folder itself is not a root"] = len(bad) == 1
    r, out = clean([str(root / "tree")], roots, dry=True)
    ok["dry run removes nothing"] = r == 0 and (root / "tree" / "sub" / "pack.idx").exists() and "would remove" in out[0]
    r, out = clean([str(root / "a.txt"), str(root / "tree")], roots)
    ok["file and tree (with a read-only file) removed"] = r == 0 and not (root / "a.txt").exists() \
        and not (root / "tree").exists() and out[1].endswith("2 files, 2 dirs, 0 links (targets untouched)")
    r, out = clean([str(outside / "keep.txt")], roots)
    ok["a path outside the root is refused"] = r == 1 and (outside / "keep.txt").exists()
    r, out = clean([str(root)], roots)
    ok["the root itself is refused"] = r == 1 and root.exists()
    r, out = clean([str(root / ".." / "outside")], roots)
    ok["a .. escape is refused"] = r == 1 and (outside / "keep.txt").exists()
    (root / "x").mkdir()
    r, out = clean([str(root / "x" / "..")], roots)
    ok["'root/x/..' (the root in disguise) is refused"] = r == 1 and root.exists()
    link = root / "link_out"
    if _mklink_dir(link, outside):
        (root / "d").mkdir()
        _mklink_dir(root / "d" / "inner_link", outside)
        r, out = clean([str(link), str(root / "d")], roots)
        ok["links unlinked, their target untouched"] = r == 0 and not os.path.lexists(link) \
            and not (root / "d").exists() and (outside / "keep.txt").read_text(encoding="utf-8") == "precious"
        _mklink_dir(link, outside)
        r, out = clean([str(link / "keep.txt")], roots)
        ok["a path through a link out of the root is refused"] = r == 1 and (outside / "keep.txt").exists()
        _mklink_dir(outside / "their_link", base)
        r, out = clean([str(link / "their_link")], roots)
        ok["a link living outside (reached through a link) is refused"] = r == 1 and os.path.lexists(outside / "their_link")
    else:
        print("SKIP links (this machine cannot create a symlink or junction)")
    r, out = clean([str(root / "nothing_here")], roots)
    ok["an absent path is reported, not refused"] = r == 0 and out[0].startswith("absent")
    if os.name == "nt":                                   # 2026-10-16: a 300+ char path inside a library copy
        deep = root / "deep"
        long_dir = _long(deep / ("d" * 60) / ("e" * 60) / ("f" * 60) / ("g" * 60) / ("h" * 60))
        os.makedirs(long_dir)
        with open(os.path.join(long_dir, "x.txt"), "w", encoding="utf-8") as fh:
            fh.write("x")
        r, out = clean([str(deep)], roots)
        ok["a tree deeper than Windows' 260-character limit is removed"] = r == 0 and not deep.exists()
    for k, good in ok.items():
        print(("PASS " if good else "FAIL ") + k)
    return all(ok.values())


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("paths", nargs="*")
    ap.add_argument("--root", action="append", default=[])
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args(argv)
    if a.selftest:
        return 0 if _selftest() else 1
    if not a.root or not a.paths:
        ap.print_usage()
        return 2
    roots, bad = allowed_roots(a.root)
    for b in bad:
        print(b)
    if not roots:
        return 1
    refused, out = clean(a.paths, roots, a.dry_run)
    print("\n".join(out))
    return 1 if refused or bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
