"""Before merging BRANCH into TARGET: find append-only files that BOTH sides extended since their merge base, and
files a side rewrote instead of appending. Reads git objects only; writes nothing unless --archive is given, and even
then never touches a chain: it writes the branch's extra entries to a NEW side file for the record.

    python fork_check.py --repo <repo> --target origin/main --branch origin/claude/x [--archive plans/forks]
    python fork_check.py --repo <repo> --target HEAD --branch origin/main --live <live checkout>   (can it pull?)
    python fork_check.py --selftest     (hermetic: temp git repo only)

Kinds per file (append-only = *.chain.jsonl, DECISIONS.md, errata.md, ERRATA*.md, progress.txt, MAX_PROMPTS_*.md):
  CHAIN_FORK   a hash chain extended on both sides: unmergeable. Main's chain stays; the branch's extra entries go to
               an archive file (--archive), never into the chain (2026-10-13: shared/packets.chain.jsonl, 6 entries)
  REWRITE      a side changed or removed lines that existed at the base: append-only was broken; stop and ask
  TEXT_FORK    a text record appended on both sides: union by order only (decision-renumber for DECISIONS.md)
  ONE_SIDED    only one side appended: a normal fast-forward of that file
Exit 1 if any CHAIN_FORK or REWRITE, else 0; 2 on a git error.
"""
from __future__ import annotations

import argparse
import fnmatch
import re
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path, PurePosixPath

APPEND_ONLY = ("*.chain.jsonl", "DECISIONS.md", "errata.md", "ERRATA*.md", "progress.txt", "MAX_PROMPTS_*.md")


@dataclass(frozen=True)
class Finding:
    path: str
    kind: str
    target_added: int
    branch_added: int
    detail: str = ""

    def __str__(self) -> str:
        return f"{self.kind:<10} {self.path}  (target +{self.target_added}, branch +{self.branch_added}){self.detail}"


def git(repo: Path, *args: str) -> str:
    out = subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True, encoding="utf-8", check=False)
    if out.returncode != 0:
        raise SystemExit(f"GIT_ERROR: git {' '.join(args)}: {out.stderr.strip()}")
    return out.stdout


def lines_at(repo: Path, ref: str, path: str) -> list[str] | None:
    out = subprocess.run(["git", "-C", str(repo), "show", f"{ref}:{path}"], capture_output=True, text=True,
                         encoding="utf-8", check=False)
    return out.stdout.replace("\r\n", "\n").splitlines() if out.returncode == 0 else None


def is_append_only(path: str) -> bool:
    name = PurePosixPath(path).name
    return any(fnmatch.fnmatchcase(name, pat) for pat in APPEND_ONLY)


def added_lines(base: list[str], side: list[str], chain: bool) -> list[str] | None:
    """The lines a side added, or None if it changed or removed a base line. A chain may only grow at its end; a text
    record (DECISIONS.md rows are placed in number order) may gain lines anywhere, as long as every base line is still
    there, in order (2026-10-14: D79-D88 inserted mid-file read as a REWRITE)."""
    if chain:
        return side[len(base):] if side[:len(base)] == base else None
    extra, i = [], 0
    for ln in side:
        if i < len(base) and ln == base[i]:
            i += 1
        else:
            extra.append(ln)
    return extra if i == len(base) else None


def classify(path: str, base: list[str], target: list[str], branch: list[str]) -> Finding | None:
    chain = path.endswith(".chain.jsonl")
    t_add, b_add = added_lines(base, target, chain), added_lines(base, branch, chain)
    t_new, b_new = t_add or [], b_add or []
    broken = [side for side, add in (("target", t_add), ("branch", b_add)) if add is None]
    if broken:
        return Finding(path, "REWRITE", len(t_new), len(b_new), f"  base lines changed on: {', '.join(broken)}")
    if not t_new and not b_new:
        return None
    if t_new and b_new:
        if t_new == b_new:
            return None                                   # the same entries landed on both sides already
        return Finding(path, "CHAIN_FORK" if path.endswith(".chain.jsonl") else "TEXT_FORK", len(t_new), len(b_new))
    return Finding(path, "ONE_SIDED", len(t_new), len(b_new))


def on_disk(live: Path, path: str) -> list[str] | None:
    p = live / path
    return p.read_text(encoding="utf-8").replace("\r\n", "\n").splitlines() if p.is_file() else None


def check(repo: Path, target: str, branch: str, live: Path | None = None) -> tuple[list[Finding], dict[str, list[str]]]:
    """With `live`, the target side is that checkout's files ON DISK (committed or not): tools append chain entries
    locally without committing, so the real fork of 2026-10-13 (30 local entries vs 6 cloud ones) was invisible
    between commits."""
    base = git(repo, "merge-base", target, branch).strip()
    changed = set(git(live or repo, "diff", "--name-only", base, *([] if live else [target])).split()) | \
        set(git(repo, "diff", "--name-only", base, branch).split())
    findings, extras = [], {}
    for path in sorted(p for p in changed if is_append_only(p)):
        b, br = lines_at(repo, base, path), lines_at(repo, branch, path)
        t = on_disk(live, path) if live else lines_at(repo, target, path)
        f = classify(path, b or [], t or [], br or [])
        if f:
            findings.append(f)
            if f.kind == "CHAIN_FORK":
                extras[path] = (br or [])[len(b or []):]
    return findings, extras


def archive_name(path: str, branch: str) -> str:
    stem = PurePosixPath(path).name.removesuffix(".chain.jsonl")
    return f"{stem}.fork-{re.sub(r'[^A-Za-z0-9._-]+', '_', branch)}.jsonl"   # never *.chain.jsonl: not a chain


def _rmtree(path: Path) -> None:
    """shutil.rmtree that also removes git's read-only object files on Windows."""
    import os
    import shutil
    import stat

    def _retry(func, p, _exc):
        os.chmod(p, stat.S_IWRITE)
        func(p)
    if sys.version_info >= (3, 12):
        shutil.rmtree(path, onexc=_retry)
    else:
        shutil.rmtree(path, onerror=_retry)


def _selftest() -> bool:
    """Hermetic: pure checks plus one throwaway git repo in a temp dir. Prints PASS/FAIL per check."""
    import io
    import shutil
    import tempfile
    from contextlib import redirect_stdout

    ok: dict[str, bool] = {}
    ok["append-only names recognised, code is not"] = (
        is_append_only("shared/packets.chain.jsonl") and is_append_only("DECISIONS.md")
        and is_append_only("MAX_PROMPTS_2026-10-13.md") and not is_append_only("tools/x.py"))
    ok["a chain may only grow at its end"] = (added_lines(["a", "b"], ["a", "b", "c"], True) == ["c"]
                                             and added_lines(["a", "b"], ["a", "x", "b"], True) is None)
    ok["a text record may gain lines mid-file"] = added_lines(["a", "b"], ["a", "x", "b"], False) == ["x"]
    f = classify("p.chain.jsonl", ["1"], ["1", "t"], ["1", "b"])
    ok["planted: both sides extend a chain -> CHAIN_FORK"] = f is not None and f.kind == "CHAIN_FORK"
    f = classify("DECISIONS.md", ["1", "2"], ["1", "EDITED"], ["1", "2", "3"])
    ok["planted: an edited base line -> REWRITE"] = f is not None and f.kind == "REWRITE"
    ok["identical appends on both sides are not a fork"] = classify("p.chain.jsonl", ["1"], ["1", "z"], ["1", "z"]) is None
    ok["archive file is never named *.chain.jsonl"] = not archive_name("x.chain.jsonl", "origin/claude/a b").endswith(
        ".chain.jsonl")

    tmp = Path(tempfile.mkdtemp(prefix="fork_check_selftest_"))
    try:
        repo = tmp / "r"
        repo.mkdir()

        def g(*args: str) -> None:
            subprocess.run(["git", "-C", str(repo), "-c", "user.name=selftest", "-c", "user.email=selftest@invalid",
                            *args], check=True, capture_output=True)

        def write(name: str, lines: list[str]) -> None:
            (repo / name).write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")

        g("init", "-q")
        write("c.chain.jsonl", ["{\"n\":1}"])
        write("DECISIONS.md", ["| D1 | a |"])
        g("add", "-A"); g("commit", "-q", "-m", "base")
        base = git(repo, "rev-parse", "HEAD").strip()
        g("checkout", "-q", "-b", "side")
        write("c.chain.jsonl", ["{\"n\":1}", "{\"n\":\"side\"}"])
        g("commit", "-q", "-am", "side")
        g("checkout", "-q", base)
        g("checkout", "-q", "-b", "trunk")
        write("c.chain.jsonl", ["{\"n\":1}", "{\"n\":\"trunk\"}"])
        write("DECISIONS.md", ["| D1 | a |", "| D2 | b |"])
        g("commit", "-q", "-am", "trunk")
        findings, extras = check(repo, "trunk", "side")
        kinds = {x.path: x.kind for x in findings}
        ok["temp repo: forked chain found, one-sided record is ONE_SIDED"] = (
            kinds == {"c.chain.jsonl": "CHAIN_FORK", "DECISIONS.md": "ONE_SIDED"}
            and extras == {"c.chain.jsonl": ["{\"n\":\"side\"}"]})
        buf = io.StringIO()
        with redirect_stdout(buf):
            code = main(["--repo", str(repo), "--target", "trunk", "--branch", "side", "--archive", "forks"])
        arch = repo / "forks" / archive_name("c.chain.jsonl", "side")
        ok["temp repo: exit 1 on a fork and --archive writes the side file only"] = (
            code == 1 and arch.is_file() and "trunk" in (repo / "c.chain.jsonl").read_text(encoding="utf-8")
            and "side" in arch.read_text(encoding="utf-8"))
        with redirect_stdout(io.StringIO()):
            ok["a bad ref is a git error (exit 2), not a crash"] = main(
                ["--repo", str(repo), "--target", "nope", "--branch", "side"]) == 2
    except (Exception, SystemExit) as e:  # a crash is a FAIL line, not a traceback
        ok[f"temp-repo checks ran ({type(e).__name__}: {e})"] = False
    finally:
        _rmtree(tmp)
    for name, passed in ok.items():
        print(f"{'PASS' if passed else 'FAIL'} {name}")
    return all(ok.values())


def main(argv: list[str]) -> int:
    if argv and argv[0] == "--selftest":
        return 0 if _selftest() else 1
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--repo", default=".")
    ap.add_argument("--target", required=True)
    ap.add_argument("--branch", required=True)
    ap.add_argument("--archive", help="folder (inside the repo) for the branch's extra chain entries")
    ap.add_argument("--live", help="compare against this checkout's files on disk (uncommitted appends count); "
                                   "--target is then its HEAD")
    a = ap.parse_args(argv)
    repo = Path(a.repo)
    try:
        findings, extras = check(repo, a.target, a.branch, Path(a.live) if a.live else None)
    except SystemExit as e:
        print(e)
        return 2
    for f in findings:
        print(f)
    for path, lines in extras.items():
        if a.archive:
            out = repo / a.archive / archive_name(path, a.branch)
            out.parent.mkdir(parents=True, exist_ok=True)
            out.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
            print(f"ARCHIVED   {len(lines)} branch entries of {path} -> {out.relative_to(repo).as_posix()}")
        else:
            print(f"TODO       keep target's {path}; pass --archive <folder> to save the branch's {len(lines)} entries")
    print(f"SUMMARY: {len(findings)} append-only file(s) touched; " +
          (", ".join(sorted({f.kind for f in findings})) or "nothing to reconcile"))
    return 1 if any(f.kind in ("CHAIN_FORK", "REWRITE") for f in findings) else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
