"""term_sweep - where an old TERM (not a numbered row) still lives, per repo, at the pushed default branch.

When Max renames or retires a concept ("design rules" -> "design hints", D180, 2026-10-21) the job is Max's own rule
(L8213): "just the parts that still effect the future need to be rewritten". So the count that matters is LIVE text -
CLAUDE files, skills, code, current plans - not history. This reads every repo at origin/<default branch> (the root
and each submodule listed in .gitmodules), counts the old term per file and sorts each hit:

  HISTORY  plans/archive/ or any archive/ / SESSION_DUMPS/ / rescued/ folder, MAX_PROMPTS*, *.jsonl, errata*,
           progress*.txt, and DECISIONS*.md table rows (lines starting "| D") - never rewritten
  LIVE     everything else - the parts that still affect the future; these are the ones to rewrite

    python term_sweep.py OLD NEW [--root C:\\Autotrade] [--case] [--list] [--json] [--check] [--history REGEX]
    python term_sweep.py --selftest

Reads only: never fetches, never edits (run `git fetch` in each repo first if you want today's origin; the ref's sha
and date are printed). Matching is a fixed string, case-insensitive unless --case. NEW is counted too, so a rerun shows
progress (OLD LIVE falls, NEW rises). Exit 0 for a listing; with --check, 1 while any LIVE hit remains; 2 bad args.
"""
from __future__ import annotations

import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

HISTORY_PATH = re.compile(
    r"(^|/)(plans/archive|archive|SESSION_DUMPS|rescued)/|(^|/)MAX_PROMPTS[^/]*$|\.jsonl$|(^|/)errata[^/]*$"
    r"|(^|/)progress[^/]*\.txt$|\.(bak|orig)$", re.I)
DECISIONS = re.compile(r"(^|/)DECISIONS[^/]*\.md$", re.I)


def _git(repo: Path, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True, encoding="utf-8",
                          errors="replace")


def default_ref(repo: Path) -> str | None:
    r = _git(repo, "symbolic-ref", "-q", "refs/remotes/origin/HEAD")
    if r.returncode == 0 and r.stdout.strip():
        return r.stdout.strip().replace("refs/remotes/", "")
    for b in ("origin/main", "origin/master"):
        if _git(repo, "rev-parse", "-q", "--verify", b).returncode == 0:
            return b
    return None


def repos(root: Path) -> list:
    out = [(".", root)]
    gm = root / ".gitmodules"
    if gm.is_file():
        for m in re.finditer(r"^\s*path\s*=\s*(.+?)\s*$", gm.read_text(encoding="utf-8-sig"), re.M):
            p = root / m.group(1)
            if (p / ".git").exists():
                out.append((m.group(1), p))
    return out


def bucket(path: str, line: str, extra: re.Pattern | None) -> str:
    if HISTORY_PATH.search(path) or (extra and extra.search(path)):
        return "HISTORY"
    if DECISIONS.search(path) and line.lstrip().startswith("| D"):
        return "HISTORY"
    return "LIVE"


def grep(repo: Path, ref: str, term: str, case: bool) -> list:
    """(path, lineno, text) for every line of `ref` holding `term` (fixed string)."""
    args = ["grep", "-n", "-I", "-F", "--full-name"] + ([] if case else ["-i"]) + ["-e", term, ref, "--"]
    r = _git(repo, *args)
    if r.returncode not in (0, 1):
        raise RuntimeError(f"git grep failed in {repo}: {r.stderr.strip()[:200]}")
    hits = []
    pre = ref + ":"
    for ln in r.stdout.splitlines():
        if not ln.startswith(pre):
            continue
        path, _, rest = ln[len(pre):].partition(":")
        num, _, text = rest.partition(":")
        if num.isdigit():
            hits.append((path, int(num), text))
    return hits


def sweep(root: Path, old: str, new: str, case: bool = False, extra: str | None = None) -> list:
    xr = re.compile(extra, re.I) if extra else None
    rows = []
    for name, path in repos(root):
        ref = default_ref(path)
        if not ref:
            rows.append({"repo": name, "ref": None, "error": "no origin/main or origin/master"})
            continue
        info = _git(path, "log", "-1", "--format=%h %cI", ref).stdout.strip()
        files: dict = {}
        live = hist = bridge = 0
        for p, n, t in grep(path, ref, old, case):
            b = bucket(p, t, xr)
            k = len(re.findall(re.escape(old), t, 0 if case else re.I)) or 1
            if b == "LIVE" and new and re.search(re.escape(new), t, 0 if case else re.I):
                bridge += k            # a live line that already names the replacement ("X are now Y")
            elif b == "LIVE":
                live += k
                files.setdefault(p, []).append(n)
            else:
                hist += k
        new_n = sum(len(re.findall(re.escape(new), t, 0 if case else re.I)) or 1
                    for _, _, t in grep(path, ref, new, case)) if new else 0
        rows.append({"repo": name, "ref": ref, "at": info, "live": live, "bridge": bridge, "history": hist,
                     "new": new_n,
                     "live_files": {p: ls for p, ls in sorted(files.items(), key=lambda kv: -len(kv[1]))}})
    return rows


def report(rows: list, old: str, new: str, show_lines: bool) -> str:
    out = []
    for r in rows:
        if r.get("error"):
            out.append(f"{r['repo']:<14} SKIP {r['error']}")
            continue
        out.append(f"{r['repo']:<14} {r['ref']} {r['at'][:18]}  LIVE={r['live']:<4} (files {len(r['live_files'])}) "
                   f"BRIDGE={r['bridge']:<3} HISTORY={r['history']:<4} NEW={r['new']}")
        for p, ls in list(r["live_files"].items())[: (None if show_lines else 3)]:
            out.append(f"    LIVE {p}:{','.join(map(str, ls[:12]))}" + (" ..." if len(ls) > 12 else ""))
    ok = [r for r in rows if not r.get("error")]
    out.append(f"SUMMARY {old!r} -> {new!r}: repos={len(ok)} LIVE={sum(r['live'] for r in ok)} in "
               f"{sum(len(r['live_files']) for r in ok)} files, BRIDGE={sum(r['bridge'] for r in ok)} (live lines "
               f"that already name NEW), HISTORY={sum(r['history'] for r in ok)} (leave), "
               f"NEW={sum(r['new'] for r in ok)}; read at origin, nothing fetched or edited")
    return "\n".join(out)


def main(argv: list) -> int:
    if argv[:1] == ["--selftest"]:
        return _selftest()
    a = list(argv)

    def opt(n, d=None):
        if n in a:
            i = a.index(n)
            v = a[i + 1]
            del a[i:i + 2]
            return v
        return d

    def flag(n):
        if n in a:
            a.remove(n)
            return True
        return False
    try:
        root = Path(opt("--root", ".")).resolve()
        extra = opt("--history")
        case, lst, js, chk = flag("--case"), flag("--list"), flag("--json"), flag("--check")
        if len(a) != 2 or not a[0].strip():
            print(__doc__)
            return 2
        rows = sweep(root, a[0], a[1], case, extra)
    except (IndexError, RuntimeError, OSError, re.error) as e:
        print(f"bad args: {e}", file=sys.stderr)
        return 2
    print(json.dumps(rows, indent=1) if js else report(rows, a[0], a[1], lst))
    return 1 if chk and any(r.get("live") for r in rows) else 0


def _selftest() -> int:
    import shutil
    ok = {}
    tmp = Path(tempfile.mkdtemp(prefix="term_sweep_st_"))
    try:
        def g(repo, *args):
            subprocess.run(["git", "-C", str(repo), *args], check=True, capture_output=True)

        def mk(path: Path, files: dict, branch: str):
            bare = tmp / (path.name + "_origin.git")
            subprocess.run(["git", "init", "-q", "--bare", "-b", branch, str(bare)], check=True, capture_output=True)
            path.mkdir(parents=True, exist_ok=True)
            g(path, "init", "-q", "-b", branch)
            g(path, "config", "user.email", "t@example.invalid")
            g(path, "config", "user.name", "t")
            for rel, txt in files.items():
                (path / rel).parent.mkdir(parents=True, exist_ok=True)
                (path / rel).write_text(txt, encoding="utf-8")
            g(path, "add", "-A")
            g(path, "commit", "-q", "-m", "init")
            g(path, "remote", "add", "origin", str(bare))
            g(path, "push", "-q", "origin", branch)
            g(path, "remote", "set-head", "origin", branch)

        root = tmp / "ws"
        mk(root, {"CLAUDE.md": "Follow the design rules.\nDesign Rules again\n",
                  "DECISIONS.md": "| D180 | the design rules become hints |\nNote: design rules text\n",
                  "plans/archive/old.md": "design rules\n", "MAX_PROMPTS_2026-10-21.md": "get rid of design rules\n",
                  "shared/x.chain.jsonl": "{\"t\": \"design rules\"}\n", "tv-a/.keep": "",
                  ".gitmodules": "[submodule \"tv-a\"]\n\tpath = tv-a\n\turl = x\n",
                  "errata.md": "- E1 design rules\n", "notes.md": "design hints are hints\n",
                  "README.md": "The design rules are now design hints.\n", "state/MEMORY.md.bak": "design rules\n"},
           "main")
        (root / "tv-a" / ".keep").unlink()
        mk(root / "tv-a", {"CLAUDE.md": "the design rules apply\n", "tools/x.py": "# design rules\n"}, "master")
        (root / "CLAUDE.md").write_text("Follow the design rules. design rules. design rules.\n", encoding="utf-8")
        rows = {r["repo"]: r for r in sweep(root, "design rules", "design hints")}
        r0, ra = rows["."], rows.get("tv-a", {})
        ok["root read at origin/main; submodule at origin/master"] = r0["ref"] == "origin/main" and \
            ra.get("ref") == "origin/master"
        ok["LIVE = CLAUDE.md x2 (case-insensitive) + DECISIONS prose line = 3"] = r0["live"] == 3 and \
            set(r0["live_files"]) == {"CLAUDE.md", "DECISIONS.md"}
        ok["HISTORY = archive, MAX_PROMPTS, jsonl, errata, the D row, a .bak = 6"] = r0["history"] == 6
        ok["BRIDGE = a live line that already names NEW, kept out of LIVE"] = r0["bridge"] == 1 and \
            "README.md" not in r0["live_files"]
        ok["planted: an unpushed worktree edit is NOT counted (origin, not disk)"] = r0["live_files"]["CLAUDE.md"] \
            == [1, 2]
        ok["submodule LIVE counted, code comment included"] = ra.get("live") == 2
        ok["NEW counted for progress"] = r0["new"] == 2
        ok["--case drops 'Design Rules'"] = {r["repo"]: r for r in sweep(root, "design rules", "x", True)}["."][
            "live"] == 2
        import contextlib
        import io
        with contextlib.redirect_stdout(io.StringIO()):
            c1 = main(["design rules", "zz", "--root", str(root), "--check"])
            c0 = main(["design rules", "zz", "--root", str(root)])
        ok["--check exits 1 while LIVE remains; listing exits 0"] = c1 == 1 and c0 == 0
        ok["--history pattern moves a path to HISTORY"] = sweep(root, "design rules", "x", False, r"^tools/")[1][
            "live"] == 1
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    print("SELFTEST " + ("OK" if all(ok.values()) else "FAILED"))
    return 0 if all(ok.values()) else 1


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.exit(main(sys.argv[1:]))
