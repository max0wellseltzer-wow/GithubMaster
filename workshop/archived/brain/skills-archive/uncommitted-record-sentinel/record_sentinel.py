"""record_sentinel.py - are the append-only records on disk safely in git?

For every file in REPO matching the patterns (default *.jsonl), compare the lines on DISK with the lines at a ref
(default HEAD), CRLF-insensitive:
  SAME         disk == ref
  AHEAD +N     disk = ref + N appended lines        (uncommitted records: they exist only on this machine)
  BEHIND -N    disk is a cut-off copy of the ref    (lines lost on disk, or the ref moved on)
  DIVERGED @L  disk is not a prefix-extension of the ref; first differing line L (an append-only rule was broken)
  NEW          tracked in the index / present on disk but not in the ref
  UNTRACKED    on disk, matched, not tracked by git at all (no copy anywhere else)
  MISSING      tracked at the ref but gone from disk

    python record_sentinel.py REPO [--ref HEAD] [--pattern "*.jsonl" ...] [--json]
    python record_sentinel.py --selftest      (needs git on PATH; builds a throwaway repo)

Read-only (git ls-files / git show only). Exit 0 all SAME, 1 any AHEAD/BEHIND/NEW/UNTRACKED/MISSING, 3 any DIVERGED,
2 bad input.
"""
from __future__ import annotations

import argparse
import fnmatch
import json
import subprocess
import sys
from pathlib import Path


def git(repo: Path, *args, check=True) -> bytes:
    r = subprocess.run(["git", "-C", str(repo), *args], capture_output=True)
    if check and r.returncode != 0:
        raise ValueError(f"git {' '.join(args)}: {r.stderr.decode('utf-8', 'replace').strip()}")
    return r.stdout


def lines(data: bytes):
    out = data.split(b"\n")
    if out and out[-1] == b"":
        out.pop()
    return [l[:-1] if l.endswith(b"\r") else l for l in out]


def classify(disk, ref):
    """(state, n) for two line lists."""
    m = min(len(disk), len(ref))
    for i in range(m):
        if disk[i] != ref[i]:
            return "DIVERGED", i + 1
    if len(disk) == len(ref):
        return "SAME", 0
    return ("AHEAD", len(disk) - len(ref)) if len(disk) > len(ref) else ("BEHIND", len(ref) - len(disk))


def _match(path: str, patterns) -> bool:
    name = path.rsplit("/", 1)[-1]
    return any(fnmatch.fnmatch(path, p) or fnmatch.fnmatch(name, p) for p in patterns)


def sentinel(repo: Path, ref="HEAD", patterns=("*.jsonl",)):
    repo = Path(repo)
    git(repo, "rev-parse", "--verify", ref + "^{commit}")
    at_ref = {p for p in git(repo, "ls-tree", "-r", "--name-only", "-z", ref).decode("utf-8").split("\0") if p}
    tracked = {p for p in git(repo, "ls-files", "-z").decode("utf-8").split("\0") if p}
    untracked = {p for p in git(repo, "ls-files", "-o", "--exclude-standard", "-z").decode("utf-8").split("\0") if p}
    rows = []
    for p in sorted((at_ref | tracked | untracked)):
        if not _match(p, patterns):
            continue
        f = repo / p
        disk = lines(f.read_bytes()) if f.is_file() else None
        row = {"path": p, "disk_lines": None if disk is None else len(disk)}
        if p in untracked:
            row.update(state="UNTRACKED", n=len(disk), ref_lines=0)
        elif p not in at_ref:
            row.update(state="NEW" if disk is not None else "MISSING", n=len(disk or []), ref_lines=0)
        else:
            ref_lines = lines(git(repo, "show", f"{ref}:{p}"))
            row["ref_lines"] = len(ref_lines)
            if disk is None:
                row.update(state="MISSING", n=len(ref_lines))
            else:
                row["state"], row["n"] = classify(disk, ref_lines)
        rows.append(row)
    return rows


def render(rows, ref):
    out = []
    for r in rows:
        s = r["state"]
        tail = {"AHEAD": f"+{r['n']} lines not in {ref}", "BEHIND": f"-{r['n']} lines vs {ref}",
                "DIVERGED": f"first differing line {r['n']}", "UNTRACKED": f"{r['n']} lines, no git copy",
                "NEW": f"{r['n']} lines, not in {ref}", "MISSING": "gone from disk", "SAME": ""}[s]
        out.append(f"{s:<9} {r['path']}  disk {r['disk_lines']} / {ref} {r['ref_lines']}  {tail}".rstrip())
    out.append(f"{len(rows)} record files; " + ", ".join(
        f"{k} {sum(r['state'] == k for r in rows)}" for k in
        ("SAME", "AHEAD", "BEHIND", "DIVERGED", "NEW", "UNTRACKED", "MISSING") if any(r["state"] == k for r in rows)))
    return "\n".join(out)


def _selftest() -> int:
    import tempfile
    ok = True

    def check(name, cond):
        nonlocal ok
        ok &= bool(cond)
        print(("PASS " if cond else "FAIL ") + name)

    check("classify ahead", classify([b"a", b"b", b"c"], [b"a", b"b"]) == ("AHEAD", 1))
    check("classify behind", classify([b"a"], [b"a", b"b"]) == ("BEHIND", 1))
    check("classify diverged line number", classify([b"a", b"X", b"c"], [b"a", b"b"]) == ("DIVERGED", 2))
    check("crlf-insensitive lines", lines(b"a\r\nb\r\n") == lines(b"a\nb") == [b"a", b"b"])
    with tempfile.TemporaryDirectory() as td:
        repo = Path(td)
        git(repo, "init", "-q")
        for k, v in (("user.email", "selftest@example.invalid"), ("user.name", "selftest"),
                     ("core.autocrlf", "false")):
            git(repo, "config", k, v)
        (repo / "s").mkdir()
        for name, body in (("s/writer.chain.jsonl", b"1\n2\n"), ("s/reg.jsonl", b"1\n2\n3\n"),
                           ("s/edit.jsonl", b"a\nb\n"), ("s/same.jsonl", b"x\n"), ("s/gone.jsonl", b"g\n"),
                           ("notes.txt", b"t\n")):
            (repo / name).write_bytes(body)
        git(repo, "add", "-A")
        git(repo, "commit", "-q", "-m", "base")
        (repo / "s/writer.chain.jsonl").write_bytes(b"1\r\n2\r\n3\r\n4\r\n")      # CRLF on disk, 2 appended
        (repo / "s/reg.jsonl").write_bytes(b"1\n")
        (repo / "s/edit.jsonl").write_bytes(b"a\nB\nc\n")
        (repo / "s/gone.jsonl").unlink()
        (repo / "s/bus.chain.jsonl").write_bytes(b"u\nv\n")
        (repo / "s/staged.jsonl").write_bytes(b"n\n")
        (repo / "notes.txt").write_bytes(b"changed\n")
        git(repo, "add", "s/staged.jsonl")
        rows = {r["path"]: r for r in sentinel(repo)}
        check("AHEAD +2 through CRLF", (rows["s/writer.chain.jsonl"]["state"], rows["s/writer.chain.jsonl"]["n"])
              == ("AHEAD", 2))
        check("BEHIND -2", (rows["s/reg.jsonl"]["state"], rows["s/reg.jsonl"]["n"]) == ("BEHIND", 2))
        check("DIVERGED at line 2", (rows["s/edit.jsonl"]["state"], rows["s/edit.jsonl"]["n"]) == ("DIVERGED", 2))
        check("SAME", rows["s/same.jsonl"]["state"] == "SAME")
        check("MISSING", rows["s/gone.jsonl"]["state"] == "MISSING")
        check("UNTRACKED", rows["s/bus.chain.jsonl"]["state"] == "UNTRACKED" and rows["s/bus.chain.jsonl"]["n"] == 2)
        check("NEW (in index, not in ref)", rows["s/staged.jsonl"]["state"] == "NEW")
        check("pattern filter skips notes.txt", "notes.txt" not in rows)
        check("pattern widens", "notes.txt" in {r["path"] for r in sentinel(repo, patterns=["*.txt"])})
        check("exit 3 when diverged", main([str(repo)]) == 3)
        try:
            sentinel(repo, ref="no-such-ref")
            check("bad ref refused", False)
        except ValueError:
            check("bad ref refused", True)
    print("SELFTEST", "OK" if ok else "FAILED")
    return 0 if ok else 1


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("repo", nargs="?")
    ap.add_argument("--ref", default="HEAD")
    ap.add_argument("--pattern", action="append")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args(argv)
    if a.selftest:
        return _selftest()
    if not a.repo:
        ap.error("REPO required")
    try:
        rows = sentinel(Path(a.repo), a.ref, a.pattern or ["*.jsonl"])
    except (ValueError, OSError) as e:
        print(f"REFUSED: {e}", file=sys.stderr)
        return 2
    print(json.dumps(rows, indent=1) if a.json else render(rows, a.ref))
    states = {r["state"] for r in rows}
    return 3 if "DIVERGED" in states else 1 if states - {"SAME"} else 0


if __name__ == "__main__":
    sys.exit(main())
