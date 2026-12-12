"""exact_patch - apply exact (old -> new) text replacements across files, all or nothing (safe-bulk-edit skill).

PATCH.json is a list of {"file": "...", "old": "exact text", "new": "replacement"} objects (an optional "note" is
printed). Rules, checked for EVERY edit before ANY file is written:
  * each `old` must occur exactly once in its file (counted in the text as it stands after the earlier edits to the
    same file, in list order); zero or two-plus matches refuse the whole run;
  * `old` must be non-empty and differ from `new`; the file must exist, be UTF-8, and not mix CRLF and LF;
  * line endings are compared and written per file: a CRLF file stays CRLF, an LF file stays LF (JSON text may use
    either); a UTF-8 BOM is kept.
Every site is printed as file:line with the first line of old and new. --dry-run stops there. Otherwise each file is
written to a temp sibling and moved into place; if any write fails, the files already written are restored.

    python exact_patch.py PATCH.json [--root DIR] [--dry-run]
    python exact_patch.py --selftest

Exit codes: 0 applied (or dry run clean), 1 refused (nothing written), 2 bad patch file or arguments.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import tempfile
from pathlib import Path


class Refused(Exception):
    pass


def load_patch(path: Path) -> list[dict]:
    data = json.loads(path.read_text(encoding="utf-8"))
    if isinstance(data, dict) and "edits" in data:
        data = data["edits"]
    if not isinstance(data, list) or not data:
        raise ValueError("the patch file must be a non-empty JSON list of {file, old, new}")
    for i, e in enumerate(data, 1):
        if not isinstance(e, dict) or not all(isinstance(e.get(k), str) for k in ("file", "old", "new")):
            raise ValueError(f"edit #{i}: needs string fields file, old, new")
    return data


def _first(s: str, width: int = 90) -> str:
    line = s.split("\n", 1)[0]
    more = " ..." if "\n" in s else ""
    return (line[:width] + ("..." if len(line) > width else "")) + more


def plan(edits: list[dict], root: Path) -> tuple[dict, list[str], list[str]]:
    """Return ({path: (original_bytes, new_bytes)}, site_lines, problems). Reads only; writes nothing."""
    by_file: dict[str, list[tuple[int, dict]]] = {}
    for i, e in enumerate(edits, 1):
        by_file.setdefault(e["file"], []).append((i, e))
    out, sites, problems = {}, [], []
    for name, items in by_file.items():
        p = Path(name)
        p = p if p.is_absolute() or p.anchor else root / p
        if not p.is_file():
            problems.append(f"{name}: file not found ({p})")
            continue
        raw = p.read_bytes()
        try:
            text = raw.decode("utf-8")
        except UnicodeDecodeError as exc:
            problems.append(f"{name}: not UTF-8 ({exc.reason} at byte {exc.start})")
            continue
        crlf = text.count("\r\n")
        lf_only = text.count("\n") - crlf
        if crlf and lf_only:
            problems.append(f"{name}: mixed line endings ({crlf} CRLF, {lf_only} LF); normalise it first")
            continue
        text = text.replace("\r\n", "\n")
        ok = True
        for i, e in items:
            old, new = e["old"].replace("\r\n", "\n"), e["new"].replace("\r\n", "\n")
            if not old:
                problems.append(f"{name}: edit #{i}: empty old")
                ok = False
                continue
            if old == new:
                problems.append(f"{name}: edit #{i}: old == new (a no-op edit is a mistake)")
                ok = False
                continue
            n = text.count(old)
            if n != 1:
                problems.append(f"{name}: edit #{i}: old matches {n} times, need exactly 1: {_first(old)!r}")
                ok = False
                continue
            at = text.index(old)
            line = text.count("\n", 0, at) + 1
            note = f"  ({e['note']})" if isinstance(e.get("note"), str) else ""
            sites.append(f"{name}:{line}: edit #{i}{note}\n    - {_first(old)}\n    + {_first(new)}")
            text = text[:at] + new + text[at + len(old):]
        if ok:
            final = text.replace("\n", "\r\n") if crlf else text
            out[str(p)] = (raw, final.encode("utf-8"))
    return out, sites, problems


def write_all(changes: dict) -> None:
    """Write every file via temp sibling + os.replace; on any failure restore the ones already written."""
    done: list[tuple[str, bytes]] = []
    try:
        for path, (orig, new) in changes.items():
            fd, tmp = tempfile.mkstemp(prefix=".exact_patch_", dir=os.path.dirname(path) or ".")
            with os.fdopen(fd, "wb") as f:
                f.write(new)
            os.replace(tmp, path)
            done.append((path, orig))
            if Path(path).read_bytes() != new:
                raise OSError(f"{path}: read-back differs from what was written")
    except BaseException:
        for path, orig in reversed(done):
            Path(path).write_bytes(orig)
        raise


def run(patch_file: Path, root: Path, dry_run: bool) -> int:
    try:
        edits = load_patch(patch_file)
    except (OSError, ValueError) as exc:
        print(f"BAD PATCH: {exc}")
        return 2
    changes, sites, problems = plan(edits, root)
    for s in sites:
        print(s)
    if problems:
        for p in problems:
            print("PROBLEM " + p)
        print(f"REFUSED: {len(problems)} problem(s); nothing written")
        return 1
    files = len(changes)
    if dry_run:
        print(f"DRY RUN: {len(edits)} edit(s) in {files} file(s) would apply; nothing written")
        return 0
    write_all(changes)
    print(f"APPLIED: {len(edits)} edit(s) in {files} file(s)")
    return 0


def _selftest() -> bool:
    import contextlib
    import io
    import shutil
    ok: dict[str, bool] = {}
    tmp = Path(tempfile.mkdtemp(prefix="exact_patch_selftest_"))

    def go(edits, dry=False):
        pf = tmp / "patch.json"
        pf.write_bytes(json.dumps(edits).encode("utf-8"))
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            rc = run(pf, tmp, dry)
        return rc, buf.getvalue()

    try:
        a, b, c = tmp / "a.md", tmp / "b.md", tmp / "c.md"
        a.write_bytes(b"alpha one\nbeta two\ngamma three\n")
        b.write_bytes(b"line one\r\nline two\r\nline three\r\n")
        rc, out = go([{"file": "a.md", "old": "beta two", "new": "BETA"},
                      {"file": "a.md", "old": "BETA\ngamma", "new": "B\nG"},
                      {"file": "b.md", "old": "line two\nline three", "new": "two\nthree\nfour"}])
        ok["LF and CRLF files patched, sequential edits see earlier ones"] = (
            rc == 0 and a.read_bytes() == b"alpha one\nB\nG three\n"
            and b.read_bytes() == b"line one\r\ntwo\r\nthree\r\nfour\r\n")
        ok["sites printed as file:line"] = "a.md:2: edit #1" in out and "b.md:2: edit #3" in out
        before_a = a.read_bytes()
        c.write_bytes(b"x\nx\n")
        rc, out = go([{"file": "a.md", "old": "alpha", "new": "ALPHA"},
                      {"file": "c.md", "old": "x", "new": "y"}])
        ok["two matches in one file refuses the whole run, other file untouched"] = (
            rc == 1 and a.read_bytes() == before_a and c.read_bytes() == b"x\nx\n"
            and "matches 2 times" in out and "REFUSED" in out)
        rc, out = go([{"file": "a.md", "old": "not there", "new": "z"}])
        ok["zero matches refuses"] = rc == 1 and "matches 0 times" in out and a.read_bytes() == before_a
        rc, out = go([{"file": "a.md", "old": "alpha", "new": "ALPHA"}], dry=True)
        ok["dry run prints the site and writes nothing"] = (
            rc == 0 and "a.md:1" in out and "DRY RUN" in out and a.read_bytes() == before_a)
        m = tmp / "m.md"
        m.write_bytes(b"one\r\ntwo\nthree\n")
        rc, out = go([{"file": "m.md", "old": "one", "new": "1"}])
        ok["mixed line endings refused"] = rc == 1 and "mixed line endings" in out and m.read_bytes() == b"one\r\ntwo\nthree\n"
        rc, out = go([{"file": "nope.md", "old": "a", "new": "b"}])
        ok["missing file refused"] = rc == 1 and "file not found" in out
        rc, out = go([{"file": "a.md", "old": "", "new": "b"}, {"file": "a.md", "old": "B", "new": "B"}])
        ok["empty old and no-op edit refused"] = rc == 1 and "empty old" in out and "old == new" in out
        bom = tmp / "bom.md"
        bom.write_bytes(b"\xef\xbb\xbfhead\r\nbody\r\n")
        rc, _ = go([{"file": "bom.md", "old": "body", "new": "BODY"}])
        ok["BOM and CRLF kept"] = rc == 0 and bom.read_bytes() == b"\xef\xbb\xbfhead\r\nBODY\r\n"
        (tmp / "bad.json").write_text("{}", encoding="utf-8")
        with contextlib.redirect_stdout(io.StringIO()):
            ok["malformed patch file exits 2"] = run(tmp / "bad.json", tmp, False) == 2
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    return all(ok.values())


def main(argv: list[str] | None = None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    for stream in (sys.stdout, sys.stderr):
        reconf = getattr(stream, "reconfigure", None)
        if reconf is not None:
            reconf(errors="backslashreplace")
    if argv and argv[0] == "--selftest":
        return 0 if _selftest() else 1
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("patch")
    ap.add_argument("--root", default=".", help="folder that relative file names resolve against (default: cwd)")
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args(argv)
    return run(Path(a.patch), Path(a.root), a.dry_run)


if __name__ == "__main__":
    sys.exit(main())
