"""theseus - code survival analysis (ship-of-theseus skill) + the shared git plumbing for the lineage skills.

Is a file still "the original" after years of edits? Walk its history (git log --follow), carry every line's
origin through each version with a line diff, and measure what fraction of the ORIGINAL lines survive at each
version: the survival curve, the code half-life (versions and days until <= 50% of the original remains) and the
first version where under X% remains ("it stopped being the original ship").

Shared plumbing (imported by juvenile-form, linkage-map, atavism-check, speciation - do not copy it):
    git(repo, *args)            run git in repo, return stdout text; GitError on failure
    require_repo(repo)          -> repo toplevel Path; GitError if not a repository
    rel_in_repo(top, path)      path relative to the repo root (accepts absolute or repo-relative)
    log_commits(repo, *args)    parse `git log --numstat` into dicts {sha, parents, time, author, subject, files}
    show(repo, rev, path)       file text at rev, or None if absent
    test-repo helpers           make_repo(), build(repo, commits) (one fast-import), rmtree(path) - selftests only

    python theseus.py REPO PATH [--threshold 10] [--max-versions N]
    python theseus.py --selftest
"""
from __future__ import annotations

import difflib
import os
import re
import shutil
import stat
import subprocess
import sys
import tempfile
import time
from pathlib import Path

sys.dont_write_bytecode = True


class GitError(RuntimeError):
    pass


def git(repo, *args, check=True, env=None, timeout=300, input=None) -> str:
    """Run `git -C repo <args>`; return stdout (utf-8, errors replaced). Raises GitError when check and rc != 0."""
    e = {**os.environ, "GIT_TERMINAL_PROMPT": "0", "GIT_PAGER": "cat", "LC_ALL": "C"}
    if env:
        e.update(env)
    try:
        r = subprocess.run(["git", "-C", str(repo), "-c", "core.quotepath=off", *[str(a) for a in args]],
                           capture_output=True, env=e, timeout=timeout, input=input.encode() if input else None)
    except FileNotFoundError as ex:
        raise GitError("git executable not found") from ex
    out = r.stdout.decode("utf-8", "replace")
    if check and r.returncode != 0:
        raise GitError(f"git {' '.join(map(str, args[:3]))} failed ({r.returncode}): "
                       f"{r.stderr.decode('utf-8', 'replace').strip()[:300]}")
    return out


def git_rc(repo, *args, **kw):
    """Like git() but never raises on rc; returns (rc, stdout)."""
    e = {**os.environ, "GIT_TERMINAL_PROMPT": "0", "GIT_PAGER": "cat", "LC_ALL": "C"}
    r = subprocess.run(["git", "-C", str(repo), "-c", "core.quotepath=off", *[str(a) for a in args]],
                       capture_output=True, env=e, timeout=kw.get("timeout", 300))
    return r.returncode, r.stdout.decode("utf-8", "replace")


def require_repo(repo) -> Path:
    p = Path(repo)
    if not p.is_dir():
        raise GitError(f"not a directory: {repo}")
    rc, out = git_rc(p, "rev-parse", "--show-toplevel")
    if rc != 0 or not out.strip():
        raise GitError(f"not a git repository: {repo}")
    return Path(out.strip())


def rel_in_repo(top: Path, path) -> str:
    p = Path(path)
    if p.is_absolute():
        try:
            return p.resolve().relative_to(Path(top).resolve()).as_posix()
        except ValueError:
            raise GitError(f"{path} is outside repository {top}")
    return p.as_posix()


def verify_rev(repo, rev) -> str:
    rc, out = git_rc(repo, "rev-parse", "--verify", "--quiet", f"{rev}^{{commit}}")
    if rc != 0:
        raise GitError(f"unknown revision: {rev}")
    return out.strip()


_RENAME_BRACE = re.compile(r"\{([^{}]*) => ([^{}]*)\}")


def _rename_target(p: str) -> str:
    """numstat rename forms 'a => b' and 'dir/{x => y}/f' -> the new path."""
    if "{" in p and " => " in p:
        return re.sub("//+", "/", _RENAME_BRACE.sub(lambda m: m.group(2), p))
    if " => " in p:
        return p.split(" => ", 1)[1]
    return p


def log_commits(repo, *args) -> list:
    """Parse `git log --numstat <args>` (newest first unless args say otherwise). Each commit is
    {sha, parents, time, author, subject, files: [(added|None, deleted|None, path)]}; None = binary."""
    out = git(repo, "log", "--numstat", "--format=%x1e%H%x1f%P%x1f%at%x1f%an%x1f%s", *args)
    commits = []
    for chunk in out.split("\x1e")[1:]:
        lines = chunk.split("\n")
        h = lines[0].split("\x1f")
        if len(h) < 5:
            continue
        files = []
        for ln in lines[1:]:
            parts = ln.split("\t")
            if len(parts) == 3:
                a, d, p = parts
                files.append((int(a) if a.isdigit() else None, int(d) if d.isdigit() else None, _rename_target(p)))
        commits.append({"sha": h[0], "parents": h[1].split(), "time": int(h[2] or 0), "author": h[3],
                        "subject": h[4], "files": files})
    return commits


def show(repo, rev, path):
    rc, out = git_rc(repo, "show", f"{rev}:{path}")
    return out if rc == 0 else None


# ---------------------------------------------------------------- survival analysis

def survival(repo, path, threshold=10.0, max_versions=None) -> dict:
    top = require_repo(repo)
    rel = rel_in_repo(top, path)
    hist = log_commits(top, "--follow", "--", rel)              # newest first (--follow forbids --reverse)
    if not hist:
        raise GitError(f"no history for {rel}")
    hist = list(reversed(hist))                                  # oldest first
    if max_versions and len(hist) > max_versions:
        hist = hist[:max_versions]
    rows, tags, orig_n, t0 = [], None, 0, None
    cur_path = rel
    for c in hist:
        p = c["files"][-1][2] if c["files"] else cur_path
        cur_path = p
        text = show(top, c["sha"], p)
        lines = text.splitlines() if text is not None else []
        if tags is None:
            if not lines:
                continue                                         # wait for the first non-empty version
            tags, orig_n, t0, prev = ["O"] * len(lines), len(lines), c["time"], lines
        else:
            sm = difflib.SequenceMatcher(None, prev, lines, autojunk=False)
            new = ["N"] * len(lines)
            for a, b, n in sm.get_matching_blocks():
                new[b:b + n] = tags[a:a + n]
            tags, prev = new, lines
        surv = tags.count("O")
        rows.append({"sha": c["sha"], "time": c["time"], "path": p, "lines": len(lines), "orig": surv,
                     "pct": 100.0 * surv / orig_n, "subject": c["subject"]})
    if not rows:
        raise GitError(f"{rel} was never non-empty")

    def first(pred):
        for i, r in enumerate(rows):
            if pred(r):
                return i
        return None
    hl = first(lambda r: r["pct"] <= 50.0)
    st = first(lambda r: r["pct"] < threshold)
    return {"path": rel, "original_lines": orig_n, "rows": rows, "threshold": threshold,
            "half_life_versions": hl, "half_life_days": None if hl is None else (rows[hl]["time"] - t0) / 86400,
            "stopped_original": st,
            "stopped_days": None if st is None else (rows[st]["time"] - t0) / 86400}


def report(res) -> str:
    out = [f"{res['path']}: {len(res['rows'])} versions, original {res['original_lines']} lines"]
    for i, r in enumerate(res["rows"]):
        d = time.strftime("%Y-%m-%d", time.gmtime(r["time"]))
        out.append(f"  v{i:<3} {d} {r['sha'][:7]} lines={r['lines']:<5} original={r['orig']:<5} "
                   f"{r['pct']:5.1f}%  {r['subject'][:50]}")
    hl = res["half_life_versions"]
    out.append("half-life: " + ("not reached (still >50% original)" if hl is None else
                                f"v{hl} ({hl} versions, {res['half_life_days']:.1f} days)"))
    st = res["stopped_original"]
    out.append(f"stopped being the original ship (<{res['threshold']:g}%): " +
               ("never" if st is None else f"v{st} {res['rows'][st]['sha'][:7]} after {res['stopped_days']:.1f} days"))
    return "\n".join(out)


# ---------------------------------------------------------------- selftest repo helpers (shared)

TEST_CFG = ("-c", "user.name=t", "-c", "user.email=t@t", "-c", "commit.gpgsign=false", "-c", "core.autocrlf=false",
            "-c", "init.defaultBranch=main")


def tgit(repo, *args, **kw):
    return git(repo, *TEST_CFG, *args, **kw)


def make_repo(prefix="lineage_") -> Path:
    d = Path(tempfile.mkdtemp(prefix=prefix))
    tgit(d, "init", "-q")
    return d


def build(repo, commits) -> list:
    """Write a whole synthetic history in ONE `git fast-import` call (git spawns cost ~0.35 s each on Windows).
    commits: list of dicts {msg, files: {path: text | None (delete)}, renames: [(old, new)], branch='main',
    start=<index of an earlier commit to branch from>, merge=<index of a commit to merge in>, day=<int>}.
    Returns the commit shas in the same order. Leaves the working tree untouched (history only)."""
    out, last_day = [], 0
    for i, c in enumerate(commits):
        day = c.get("day", last_day + 1)
        last_day = day
        msg = c["msg"].encode("utf-8")
        ts = f"{1700000000 + int(day) * 86400} +0000"
        out.append(f"commit refs/heads/{c.get('branch', 'main')}\nmark :{i + 1}\n"
                   f"author t <t@t> {ts}\ncommitter t <t@t> {ts}\ndata {len(msg)}\n".encode() + msg + b"\n")
        if "start" in c:
            out.append(f"from :{c['start'] + 1}\n".encode())
        if "merge" in c:
            out.append(f"merge :{c['merge'] + 1}\n".encode())
        for old, new in c.get("renames", ()):
            out.append(f'R "{old}" "{new}"\n'.encode())
        for p, txt in c.get("files", {}).items():
            if txt is None:
                out.append(f'D "{p}"\n'.encode())
            else:
                b = txt.encode("utf-8")
                out.append(f'M 100644 inline "{p}"\ndata {len(b)}\n'.encode() + b + b"\n")
        out.append(b"\n")
    marks = Path(repo) / ".git" / "lineage_marks"
    r = subprocess.run(["git", "-C", str(repo), *TEST_CFG, "fast-import", "--quiet", f"--export-marks={marks}"],
                       input=b"".join(out) + b"done\n", capture_output=True)
    if r.returncode != 0:
        raise GitError("fast-import failed: " + r.stderr.decode("utf-8", "replace")[:300])
    m = dict(ln.split() for ln in marks.read_text().splitlines() if ln.strip())
    marks.unlink()
    return [m[f":{i + 1}"] for i in range(len(commits))]


def rmtree(path):
    def onerr(func, p, _exc):
        try:
            os.chmod(p, stat.S_IWRITE)
            func(p)
        except OSError:
            pass
    if sys.version_info >= (3, 12):
        shutil.rmtree(path, onexc=onerr)
    else:
        shutil.rmtree(path, onerror=onerr)


def _selftest() -> bool:
    ok = {}
    t0 = time.time()
    repo = make_repo("theseus_")
    try:
        base = [f"plank {i}" for i in range(10)]
        hist = [{"msg": "launch", "files": {"ship.txt": "\n".join(base) + "\n"}, "day": 0}]
        cur = list(base)
        for v in range(1, 6):                                  # replace 2 planks per version
            for i in (2 * v - 2, 2 * v - 1):
                cur[i] = f"new plank {i} v{v}"
            hist.append({"msg": f"refit {v}", "files": {"ship.txt": "\n".join(cur) + "\n"}, "day": 10 * v})
        hist.append({"msg": "rename", "renames": [("ship.txt", "argo.txt")], "day": 60})
        hist.append({"msg": "keel", "files": {"keel.txt": "a\nb\nc\nd\n"}, "day": 61})
        hist.append({"msg": "add only", "files": {"keel.txt": "a\nX\nb\nc\nY\nd\n"}, "day": 62})
        build(repo, hist)
        res = survival(repo, "argo.txt", threshold=25)
        pcts = [round(r["pct"]) for r in res["rows"]]
        ok["survival curve is 100,80,60,40,20,0 (+ rename keeps 0)"] = pcts == [100, 80, 60, 40, 20, 0, 0]
        ok["half-life at v3 (40%) after 30 days"] = res["half_life_versions"] == 3 and abs(res["half_life_days"] - 30) < 1e-6
        ok["stopped-original (<25%) at v4"] = res["stopped_original"] == 4
        res2 = survival(repo, str(repo / "argo.txt"), max_versions=2)
        ok["--follow carries lineage across a rename (absolute path ok)"] = (res2["rows"][0]["path"] == "ship.txt"
                                                                          and len(res2["rows"]) == 2)
        ok["pure insertions keep 100% original"] = survival(repo, "keel.txt")["rows"][-1]["pct"] == 100
        ok["log_commits parses numstat (+2 -0 on keel)"] = log_commits(repo, "-1")[0]["files"] == [(2, 0, "keel.txt")]
        ok["rename numstat form parsed to new path"] = _rename_target("src/{a => b}/f.py") == "src/b/f.py" and _rename_target("x => y") == "y"
        bad = tempfile.mkdtemp(prefix="theseus_nonrepo_")
        try:
            try:
                survival(bad, "x.txt")
                ok["planted non-repo path raises GitError"] = False
            except GitError:
                ok["planted non-repo path raises GitError"] = True
        finally:
            rmtree(bad)
        try:
            survival(repo, "no_such_file.txt")
            ok["file with no history raises GitError"] = False
        except GitError:
            ok["file with no history raises GitError"] = True
    finally:
        rmtree(repo)
    ok["temp repo cleaned up"] = not repo.exists()
    ok["under 30 s"] = time.time() - t0 < 30
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    return all(ok.values())


def main(argv) -> int:
    if not argv or argv[0] == "--selftest":
        return 0 if _selftest() else 1
    import argparse
    ap = argparse.ArgumentParser(description="code survival curve / half-life for one file")
    ap.add_argument("repo")
    ap.add_argument("path")
    ap.add_argument("--threshold", type=float, default=10.0, help="percent original below which it is a new ship")
    ap.add_argument("--max-versions", type=int, default=None)
    a = ap.parse_args(argv)
    try:
        print(report(survival(a.repo, a.path, a.threshold, a.max_versions)))
    except GitError as e:
        print(f"ERROR: {e}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
