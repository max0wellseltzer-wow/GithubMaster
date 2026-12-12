"""branch_copy - land PART of a branch: copy named files from a commit byte for byte, refuse to overwrite, prove it.

For each PATH (a file, or a directory expanded with `git ls-tree -r`) at REV, minus --exclude globs:
  * the raw blob is read (`git cat-file blob`, no smudge filters, no CRLF conversion) and written to DEST/PATH;
  * nothing is written unless EVERY target is free: a target that exists with different bytes refuses the whole run
    (exit 1, nothing written); one that already holds the identical bytes is reported SAME and skipped;
  * after writing, `git hash-object --no-filters` of each written file must equal `git rev-parse REV:PATH`
    (BLOB_MATCH); a mismatch exits 3.
This is what to use when the guard blocks `git checkout <rev> -- paths`, when a merge would fork chains or pull a huge
history into main, or when only some files of a cloud branch may land.

    python branch_copy.py --repo R REV PATH [PATH...] [--exclude GLOB]... [--dest DIR] [--dry-run]
    python branch_copy.py --selftest
Exit: 0 copied (or all SAME / dry run clean), 1 refused (a target differs, or PATH not in REV), 2 bad args, 3 blob mismatch.
"""
from __future__ import annotations

import fnmatch
import os
import shutil
import stat
import subprocess
import sys
import tempfile
from pathlib import Path


class Refuse(Exception):
    pass


def _git(repo: Path, *args: str, binary: bool = False, check: bool = True):
    r = subprocess.run(["git", "-C", str(repo), *args], capture_output=True)
    if check and r.returncode != 0:
        raise Refuse(f"git {' '.join(args)}: {r.stderr.decode('utf-8', 'replace').strip()}")
    return r.stdout if binary else r.stdout.decode("utf-8").strip()


def expand(repo: Path, rev: str, paths: list, excludes: list) -> list:
    out = []
    for p in paths:
        p = p.replace("\\", "/").strip("/")
        kind = _git(repo, "cat-file", "-t", f"{rev}:{p}", check=False)
        if kind == "blob":
            found = [p]
        elif kind == "tree":
            found = [x for x in _git(repo, "ls-tree", "-r", "--name-only", "-z", rev, "--", p + "/")
                     .split("\0") if x]
        else:
            raise Refuse(f"{p} is not in {rev}")
        out += [f for f in found if not any(fnmatch.fnmatch(f, g) for g in excludes) and f not in out]
    return out


def plan(repo: Path, rev: str, files: list, dest: Path) -> list:
    rows = []
    for f in files:
        blob = _git(repo, "rev-parse", f"{rev}:{f}")
        target = dest / f
        if target.exists():
            got = _git(repo, "hash-object", "--no-filters", "--", str(target.resolve()))
            rows.append((f, blob, "SAME" if got == blob else "DIFFERS"))
        else:
            rows.append((f, blob, "NEW"))
    return rows


def copy(repo: Path, rev: str, paths: list, dest: Path | None = None, excludes: list = (), dry: bool = False) -> dict:
    dest = Path(dest) if dest else Path(_git(repo, "rev-parse", "--show-toplevel"))
    rows = plan(repo, rev, expand(repo, rev, paths, list(excludes)), dest)
    clash = [f for f, _, s in rows if s == "DIFFERS"]
    if clash:
        raise Refuse("refusing to overwrite (nothing written): " + ", ".join(clash))
    result = {"rows": [], "mismatch": []}
    for f, blob, state in rows:
        if state == "SAME" or dry:
            result["rows"].append((f, blob, state if state == "SAME" else "WOULD_COPY"))
            continue
        data = _git(repo, "cat-file", "blob", blob, binary=True)
        target = dest / f
        target.parent.mkdir(parents=True, exist_ok=True)
        with open(target, "xb") as fh:          # exclusive create: never overwrite, even in a race
            fh.write(data)
        got = _git(repo, "hash-object", "--no-filters", "--", str(target.resolve()))
        state = "BLOB_MATCH" if got == blob else "MISMATCH"
        if state == "MISMATCH":
            result["mismatch"].append(f)
        result["rows"].append((f, blob, f"{state} {len(data)} bytes"))
    return result


# ---------------------------------------------------------------- selftest ----------------------------------------

def _rmtree(p: Path) -> None:
    def onerr(func, path, _exc):
        os.chmod(path, stat.S_IWRITE)
        func(path)
    if sys.version_info >= (3, 12):
        shutil.rmtree(p, onexc=onerr)
    else:
        shutil.rmtree(p, onerror=onerr)


def _sandbox() -> Path:
    tmp = Path(tempfile.mkdtemp(prefix="bcopy_selftest_"))
    cfg = tmp / "gitconfig"
    cfg.write_text("[user]\n\tname = selftest\n\temail = \n[core]\n\tautocrlf = false\n[init]\n\tdefaultBranch = main\n",
                   encoding="utf-8")
    os.environ["GIT_CONFIG_GLOBAL"] = str(cfg)
    os.environ["GIT_CONFIG_NOSYSTEM"] = "1"
    return tmp


def _selftest() -> bool:
    ok = {}
    tmp = _sandbox()
    try:
        r = tmp / "repo"
        r.mkdir()
        _git(r, "init", "-q")
        (r / "keep.txt").write_text("main\n", encoding="utf-8")
        _git(r, "add", ".")
        _git(r, "commit", "-qm", "base")
        _git(r, "checkout", "-qb", "cloud")
        (r / "plans").mkdir()
        (r / "plans" / "a.md").write_bytes(b"crlf line\r\nnext\r\n")
        (r / "plans" / "big.bin").write_bytes(bytes(range(256)) * 4)
        (r / "plans" / "skip.log").write_text("noise\n", encoding="utf-8")
        (r / "tool.py").write_text("print('x')\n", encoding="utf-8")
        (r / "keep.txt").write_text("cloud edit\n", encoding="utf-8")
        _git(r, "add", ".")
        _git(r, "commit", "-qm", "cloud work")
        rev = _git(r, "rev-parse", "HEAD")
        _git(r, "checkout", "-q", "main")
        res = copy(r, rev, ["plans", "tool.py"], excludes=["*.log"], dry=True)
        ok["dry run writes nothing"] = not (r / "plans").exists() and all(s == "WOULD_COPY" for *_, s in res["rows"])
        res = copy(r, rev, ["plans", "tool.py"], excludes=["*.log"])
        ok["directory expanded, exclude honoured"] = [x[0] for x in res["rows"]] == ["plans/a.md", "plans/big.bin",
                                                                                   "tool.py"]
        ok["every copy is BLOB_MATCH"] = all(s.startswith("BLOB_MATCH") for *_, s in res["rows"]) and not res["mismatch"]
        ok["CRLF and binary bytes kept exactly"] = ((r / "plans" / "a.md").read_bytes() == b"crlf line\r\nnext\r\n"
                                                    and (r / "plans" / "big.bin").read_bytes() == bytes(range(256)) * 4)
        res2 = copy(r, rev, ["plans/a.md"])
        ok["second run: identical file is SAME, not rewritten"] = res2["rows"][0][2] == "SAME"
        before = (r / "keep.txt").read_bytes()
        try:
            copy(r, rev, ["keep.txt", "tool.py"])
            ok["a differing target refuses the WHOLE run"] = False
        except Refuse as e:
            ok["a differing target refuses the WHOLE run"] = "keep.txt" in str(e) and (r / "keep.txt").read_bytes() == before
        (r / "tool.py").unlink()
        try:
            copy(r, rev, ["tool.py", "keep.txt"])
        except Refuse:
            pass
        ok["refusal wrote nothing (tool.py not recreated)"] = not (r / "tool.py").exists()
        try:
            copy(r, rev, ["nope.md"])
            ok["a path missing from REV refuses"] = False
        except Refuse:
            ok["a path missing from REV refuses"] = True
        out = tmp / "elsewhere"
        res3 = copy(r, rev, ["tool.py"], dest=out)
        ok["--dest writes outside the repo"] = (out / "tool.py").exists() and res3["rows"][0][2].startswith("BLOB_MATCH")
        ok["main's history untouched (no merge)"] = _git(r, "rev-list", "--count", "HEAD") == "1"
    finally:
        _rmtree(tmp)
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    return all(ok.values())


def main(argv: list) -> int:
    if argv[:1] == ["--selftest"]:
        return 0 if _selftest() else 1
    repo, dest, excludes, pos, dry, i = None, None, [], [], False, 0
    while i < len(argv):
        a = argv[i]
        if a in ("--repo", "--dest", "--exclude"):
            if i + 1 >= len(argv):
                print(f"{a} needs a value")
                return 2
            v = argv[i + 1]
            if a == "--repo":
                repo = Path(v)
            elif a == "--dest":
                dest = Path(v)
            else:
                excludes.append(v)
            i += 2
            continue
        if a == "--dry-run":
            dry = True
        elif a.startswith("--"):
            print(f"unknown option {a}")
            return 2
        else:
            pos.append(a)
        i += 1
    if len(pos) < 2:
        print(__doc__)
        return 2
    repo = repo or Path.cwd()
    try:
        res = copy(repo, pos[0], pos[1:], dest, excludes, dry)
    except Refuse as e:
        print(f"REFUSED {e}")
        return 1
    for f, blob, state in res["rows"]:
        print(f"{state:12s} {blob[:10]} {f}")
    print(f"{len(res['rows'])} file(s) from {pos[0]}" + (" (dry run)" if dry else ""))
    return 3 if res["mismatch"] else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
