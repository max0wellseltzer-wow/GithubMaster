"""prereg_gate - refuse to RUN any scoring command without a committed, clean pre-registration whose frozen code
hashes match the code on disk, and audit result files for runs that skipped it (backs prereg-everywhere).

pre-register's prereg.py proves AFTER the fact that a pre-reg predates a result. This wrapper sits IN FRONT of the
run, in any lane (backtest, condition test, scan): no committed pre-reg, no run.

    python prereg_gate.py run --prereg plans/PREREG_x.md --receipts runs.jsonl --watch results -- python scan.py --x 1
    python prereg_gate.py audit --receipts runs.jsonl results/*.json
    python prereg_gate.py --selftest

`run` requires: the pre-reg is tracked in git and identical to HEAD (no uncommitted edit), it lists at least one
frozen code line in pre-register's format  `path` sha256: <64 hex>  (path relative to the repo root), and every
listed file's sha256 on disk equals the frozen value. Then it runs the command (no shell), and appends a receipt
row: time, pre-reg path and commit, code hashes, command, exit code, and the sha256 of every file created or changed
under --watch. Refusal exit 2; otherwise the command's own exit code.
`audit` labels each result file REGISTERED (its current sha256 is in a receipt), CHANGED-SINCE (its path is in a
receipt but the bytes differ) or UNREGISTERED. Exit 1 if any is not REGISTERED.
"""
from __future__ import annotations

import argparse
import glob
import hashlib
import json
import re
import subprocess
import sys
import tempfile
import time
from pathlib import Path

FROZEN = re.compile(r"`([^`]+)`\s*sha256:\s*([0-9a-fA-F]{64})")


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def _git(repo: Path, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True)


def vet(prereg: Path) -> tuple[list[str], dict, str | None, Path | None]:
    """Return (problems, {path: sha}, commit, repo_root)."""
    prereg = prereg.resolve()
    if not prereg.is_file():
        return [f"pre-reg {prereg} does not exist"], {}, None, None
    top = _git(prereg.parent, "rev-parse", "--show-toplevel")
    if top.returncode:
        return [f"pre-reg {prereg} is not inside a git repo"], {}, None, None
    repo = Path(top.stdout.strip())
    rel = prereg.relative_to(repo.resolve()).as_posix()
    probs = []
    if _git(repo, "ls-files", "--error-unmatch", rel).returncode:
        probs.append(f"pre-reg {rel} is not committed")
    elif _git(repo, "diff", "--quiet", "HEAD", "--", rel).returncode:
        probs.append(f"pre-reg {rel} has uncommitted edits (the committed version is what counts)")
    commit = _git(repo, "log", "-1", "--format=%H", "--", rel).stdout.strip() or None
    frozen = {m.group(1): m.group(2).lower() for m in FROZEN.finditer(prereg.read_text(encoding="utf-8"))}
    if not frozen:
        probs.append("pre-reg lists no frozen code (`path` sha256: <64 hex>)")
    for path, want in frozen.items():
        p = repo / path
        if not p.is_file():
            probs.append(f"frozen file {path} is missing")
        elif sha(p) != want:
            probs.append(f"frozen file {path} changed since the pre-reg (sha256 {sha(p)[:12]} != {want[:12]})")
    return probs, frozen, commit, repo


def _snapshot(d: Path | None) -> dict:
    if not d or not d.exists():
        return {}
    return {str(p.resolve()): (p.stat().st_mtime_ns, p.stat().st_size) for p in d.rglob("*") if p.is_file()}


def run(prereg: str, receipts: str, cmd: list[str], watch: str | None = None) -> int:
    probs, frozen, commit, _ = vet(Path(prereg))
    if probs:
        for p in probs:
            print("REFUSED:", p)
        return 2
    wd = Path(watch) if watch else None
    before = _snapshot(wd)
    rc = subprocess.run(cmd).returncode
    after = _snapshot(wd)
    outputs = {p: sha(Path(p)) for p, st in after.items() if before.get(p) != st}
    row = {"ts": time.strftime("%Y-%m-%dT%H:%M:%S"), "prereg": str(Path(prereg).resolve()), "prereg_commit": commit,
           "code": frozen, "cmd": cmd, "rc": rc, "outputs": outputs}
    with open(receipts, "a", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(row, ensure_ascii=False) + "\n")
    print(f"RAN under pre-reg {commit and commit[:10]}: rc={rc}, {len(outputs)} output file(s) receipted")
    return rc


def audit(receipts: str, results: list[str]) -> dict:
    by_sha, by_path = set(), set()
    rp = Path(receipts)
    if rp.exists():
        for ln in rp.read_text(encoding="utf-8").splitlines():
            if ln.strip():
                for p, h in json.loads(ln).get("outputs", {}).items():
                    by_sha.add(h)
                    by_path.add(str(Path(p).resolve()))
    out = {}
    for pat in results:
        for f in sorted(glob.glob(pat)) or [pat]:
            p = Path(f)
            if not p.is_file():
                continue
            if sha(p) in by_sha:
                out[f] = "REGISTERED"
            elif str(p.resolve()) in by_path:
                out[f] = "CHANGED-SINCE"
            else:
                out[f] = "UNREGISTERED"
    return out


def _selftest() -> bool:
    ok = True

    def t(name, cond):
        nonlocal ok
        ok &= bool(cond)
        print(("PASS " if cond else "FAIL ") + name)

    with tempfile.TemporaryDirectory() as td:
        repo = Path(td) / "repo"
        repo.mkdir()
        g = ["-c", "user.name=t", "-c", "user.email=t@example.invalid"]

        def git(*a):
            return subprocess.run(["git", "-C", str(repo), *g, *a], capture_output=True, text=True)

        git("init", "-q")
        (repo / "results").mkdir()
        scan = repo / "scan.py"
        scan.write_text("import sys\nopen(sys.argv[1], 'w').write('edge 0.1')\n", encoding="utf-8")
        pre = repo / "PREREG.md"
        pre.write_text(f"# prereg\n`scan.py` sha256: {sha(scan)}\n", encoding="utf-8")
        rec = str(Path(td) / "runs.jsonl")
        out1 = str(repo / "results" / "r1.txt")
        cmd = [sys.executable, str(scan), out1]
        t("uncommitted pre-reg is refused", run(str(pre), rec, cmd, str(repo / "results")) == 2)
        git("add", "PREREG.md", "scan.py")
        git("commit", "-qm", "prereg")
        t("committed, matching pre-reg runs", run(str(pre), rec, cmd, str(repo / "results")) == 0)
        t("receipt records the output", audit(rec, [out1]) == {out1: "REGISTERED"})
        scan.write_text(scan.read_text(encoding="utf-8") + "# tweak after seeing results\n", encoding="utf-8")
        t("code edited after pre-reg is refused", run(str(pre), rec, cmd, str(repo / "results")) == 2)
        git("checkout", "--", "scan.py")
        pre.write_text(pre.read_text(encoding="utf-8") + "H1 changed\n", encoding="utf-8")
        t("pre-reg with uncommitted edits is refused", run(str(pre), rec, cmd, str(repo / "results")) == 2)
        git("checkout", "--", "PREREG.md")
        empty = repo / "EMPTY.md"
        empty.write_text("no frozen code\n", encoding="utf-8")
        git("add", "EMPTY.md")
        git("commit", "-qm", "e")
        t("pre-reg without frozen code is refused", run(str(empty), rec, cmd, None) == 2)
        stray = repo / "results" / "stray.txt"
        stray.write_text("edge 0.9", encoding="utf-8")
        Path(out1).write_text("edge 0.2", encoding="utf-8")
        a = audit(rec, [str(repo / "results" / "*.txt")])
        t("result never receipted -> UNREGISTERED", a.get(str(stray)) == "UNREGISTERED")
        t("receipted result edited later -> CHANGED-SINCE", a.get(out1) == "CHANGED-SINCE")
    print("SELFTEST", "PASS" if ok else "FAIL")
    return ok


def main(argv) -> int:
    if argv and argv[0] == "--selftest":
        return 0 if _selftest() else 1
    cmd = []
    if "--" in argv:
        i = argv.index("--")
        argv, cmd = argv[:i], argv[i + 1:]
    ap = argparse.ArgumentParser(prog="prereg_gate.py")
    sub = ap.add_subparsers(dest="op", required=True)
    p = sub.add_parser("run")
    p.add_argument("--prereg", required=True); p.add_argument("--receipts", required=True)
    p.add_argument("--watch")
    p = sub.add_parser("audit")
    p.add_argument("--receipts", required=True); p.add_argument("results", nargs="+")
    a = ap.parse_args(argv)
    if a.op == "run":
        if not cmd:
            print("usage: run ... -- <command>")
            return 2
        return run(a.prereg, a.receipts, cmd, a.watch)
    res = audit(a.receipts, a.results)
    for f, v in res.items():
        print(f"{v:<14} {f}")
    return 0 if all(v == "REGISTERED" for v in res.values()) else 1


if __name__ == "__main__":
    sys.stdout.reconfigure(errors="replace")
    sys.exit(main(sys.argv[1:]))
