"""marker_gate - refuse a commit whose staged files still hold merge-conflict markers.

Flags a line that starts with "<<<<<<<", "|||||||" or ">>>>>>>" (followed by a space or the line end), and a
bare "=======" only when it sits between a start and an end marker (so Markdown/RST setext underlines pass).
--staged reads the STAGED blobs (`git show :path`), which is what the commit will contain - not the work tree.
Binary files (a NUL byte in the first 8 KB) are skipped. --allow GLOB exempts fixtures that hold markers on purpose.

    python marker_gate.py --staged [--repo R] [--allow "tests/fixtures/*"]
    python marker_gate.py FILE [FILE...]              # check work-tree files
    python marker_gate.py --print-hook                # a pre-commit hook body that runs this gate
    python marker_gate.py --install-hook R            # write it to R's hooks dir (refuses if a hook exists)
    python marker_gate.py --selftest
Exit: 0 clean, 1 markers found, 2 bad arguments / git error.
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


def _git(repo: Path, *args: str, check: bool = True) -> bytes:
    r = subprocess.run(["git", "-C", str(repo), *args], capture_output=True)
    if check and r.returncode != 0:
        raise RuntimeError(f"git {' '.join(args)}: {r.stderr.decode('utf-8', 'replace').strip()}")
    return r.stdout


def _kind(body: str) -> str | None:
    for tok, k in (("<<<<<<<", "start"), ("|||||||", "base"), (">>>>>>>", "end")):
        if body.startswith(tok) and (len(body) == 7 or body[7] in " \t"):
            return k
    return "mid" if body == "=======" else None


def scan_text(text: str) -> list:
    """-> [(line_no, line)] of marker lines."""
    hits, inside = [], False
    for n, ln in enumerate(text.splitlines(), 1):
        k = _kind(ln.rstrip("\r"))
        if k == "start":
            inside = True
        if k in ("start", "base", "end") or (k == "mid" and inside):
            hits.append((n, ln.rstrip("\r")))
        if k == "end":
            inside = False
    return hits


def scan_blob(data: bytes) -> list:
    if b"\0" in data[:8192]:
        return []
    return scan_text(data.decode("utf-8", "replace"))


def staged_files(repo: Path) -> list:
    out = _git(repo, "diff", "--cached", "--name-only", "-z", "--diff-filter=ACMR")
    return [p for p in out.decode("utf-8").split("\0") if p]


def gate(repo: Path | None, files: list, staged: bool, allow: list) -> dict:
    found = {}
    if staged:
        top = Path(_git(repo, "rev-parse", "--show-toplevel").decode("utf-8").strip())
        for p in staged_files(top):
            if any(fnmatch.fnmatch(p, g) for g in allow):
                continue
            hits = scan_blob(_git(top, "show", f":{p}"))
            if hits:
                found[p] = hits
    for f in files:
        if any(fnmatch.fnmatch(Path(f).as_posix(), g) for g in allow):
            continue
        hits = scan_blob(Path(f).read_bytes())
        if hits:
            found[str(f)] = hits
    return found


def hook_text() -> str:
    me = Path(__file__).resolve().as_posix()
    return ("#!/bin/sh\n# precommit-bundle: refuse a commit that still holds merge-conflict markers\n"
            f'exec "{Path(sys.executable).as_posix()}" "{me}" --staged\n')


def install_hook(repo: Path) -> Path:
    hooks = Path(_git(repo, "rev-parse", "--git-path", "hooks").decode("utf-8").strip())
    if not hooks.is_absolute():
        hooks = repo / hooks
    dest = hooks / "pre-commit"
    if dest.exists():
        raise RuntimeError(f"{dest} exists; add this line to it instead:\n{hook_text().splitlines()[-1]}")
    hooks.mkdir(parents=True, exist_ok=True)
    dest.write_bytes(hook_text().encode("utf-8"))
    dest.chmod(dest.stat().st_mode | stat.S_IEXEC)    # git skips a non-executable hook off Windows (pre_commit.py same)
    return dest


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
    tmp = Path(tempfile.mkdtemp(prefix="marker_selftest_"))
    cfg = tmp / "gitconfig"
    cfg.write_text("[user]\n\tname = selftest\n\temail = \n[core]\n\tautocrlf = false\n[init]\n\tdefaultBranch = main\n",
                   encoding="utf-8")
    os.environ["GIT_CONFIG_GLOBAL"] = str(cfg)
    os.environ["GIT_CONFIG_NOSYSTEM"] = "1"
    return tmp


def _selftest() -> bool:
    ok = {}
    conflicted = "a\r\n<<<<<<< HEAD\r\nx\r\n=======\r\ny\r\n>>>>>>> br\r\n"
    ok["CRLF conflict hunk: start, mid, end all flagged"] = [n for n, _ in scan_text(conflicted)] == [2, 4, 6]
    ok["setext '=======' heading alone is not flagged"] = scan_text("Title\n=======\ntext\n") == []
    ok["'<<<<<<<<' (8 chars) or inline text is not a marker"] = scan_text("<<<<<<<< x\nsee <<<<<<< here\n") == []
    ok["a lone end marker (half-resolved file) is flagged"] = len(scan_text("ok\n>>>>>>> claude/x\n")) == 1
    ok["diff3 base marker flagged"] = len(scan_text("|||||||\n")) == 1
    ok["binary blob skipped"] = scan_blob(b"<<<<<<< x\n\0\1") == [] and scan_blob(b"<<<<<<< x\n") != []
    tmp = _sandbox()
    try:
        r = tmp / "repo"
        r.mkdir()
        _git(r, "init", "-q")
        (r / "errata.md").write_text("- E1 fine\n", encoding="utf-8")
        _git(r, "add", "errata.md")
        _git(r, "commit", "-qm", "base")
        (r / "errata.md").write_text(conflicted, encoding="utf-8")
        _git(r, "add", "errata.md")
        ok["staged markers found (the 10-15 tv-blend errata.md commit)"] = "errata.md" in gate(r, [], True, [])
        (r / "errata.md").write_text("- E1 fine\n- E2 fixed\n", encoding="utf-8")
        ok["staged blob, not work tree, is what counts"] = "errata.md" in gate(r, [], True, [])
        _git(r, "add", "errata.md")
        ok["clean after the fix is staged"] = gate(r, [], True, []) == {}
        (r / "fx").mkdir()
        (r / "fx" / "case.txt").write_text(conflicted, encoding="utf-8")
        _git(r, "add", "fx/case.txt")
        ok["--allow exempts a fixture"] = gate(r, [], True, ["fx/*"]) == {} and gate(r, [], True, []) != {}
        hook = install_hook(r)
        ok["hook installed and refuses to overwrite"] = hook.exists()
        try:
            install_hook(r)
            ok["hook installed and refuses to overwrite"] = False
        except RuntimeError:
            pass
        rc = subprocess.run([sys.executable, "-B", str(Path(__file__).resolve()), "--staged", "--repo", str(r)],
                            capture_output=True).returncode
        ok["CLI exits 1 on staged markers"] = rc == 1
        blocked = subprocess.run(["git", "-C", str(r), "commit", "-qm", "with markers"], capture_output=True)
        ok["git commit is blocked by the installed hook"] = (blocked.returncode != 0 and
                                                             b"MARKER" in blocked.stdout + blocked.stderr)
        (r / "fx" / "case.txt").write_text("resolved\n", encoding="utf-8")
        _git(r, "add", "fx/case.txt")
        ok["git commit goes through once clean"] = subprocess.run(
            ["git", "-C", str(r), "commit", "-qm", "clean"], capture_output=True).returncode == 0
    finally:
        _rmtree(tmp)
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    return all(ok.values())


def main(argv: list) -> int:
    if argv[:1] == ["--selftest"]:
        return 0 if _selftest() else 1
    if argv[:1] == ["--print-hook"]:
        print(hook_text(), end="")
        return 0
    repo, allow, files, staged, i = Path.cwd(), [], [], False, 0
    try:
        while i < len(argv):
            a = argv[i]
            if a == "--install-hook":
                print("installed", install_hook(Path(argv[i + 1])))
                return 0
            if a in ("--repo", "--allow"):
                if a == "--repo":
                    repo = Path(argv[i + 1])
                else:
                    allow.append(argv[i + 1])
                i += 2
                continue
            if a == "--staged":
                staged = True
            elif a.startswith("--"):
                print(f"unknown option {a}")
                return 2
            else:
                files.append(a)
            i += 1
        if not staged and not files:
            print(__doc__)
            return 2
        found = gate(repo, files, staged, allow)
    except (RuntimeError, IndexError, OSError) as e:
        print(f"ERROR {e}")
        return 2
    for p, hits in found.items():
        for n, ln in hits:
            print(f"MARKER {p}:{n}: {ln}")
    print(f"VERDICT: {'BLOCK' if found else 'CLEAN'} ({len(found)} file(s) with markers)")
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
