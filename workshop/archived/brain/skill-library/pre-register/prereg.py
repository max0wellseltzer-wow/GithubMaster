"""prereg - scaffold a pre-registration and PROVE it predates its result (backs the pre-register skill).

Pure stdlib + git. A pre-registration is only worth anything if the hypothesis and bars were fixed BEFORE
the number existed. This tool makes that checkable: `freeze` hashes the frozen scoring code, and `check`
uses git history to refuse a result that is not strictly younger than its committed pre-reg (the anti-
backdating gate). `new` writes the template so the artifact exists before the run.

    python prereg.py new longhold_reversion --dir plans
    python prereg.py freeze experiments/longhold_reversion.py        # -> sha256 to paste into the pre-reg
    python prereg.py check plans/PREREG_longhold_reversion_2026-10-13.md experiments/longhold_reversion_result.json
    python prereg.py --selftest                                       # temp git repos; every FAIL case can fail

`check` exits 0 only when ALL of these hold, else exits 1:
  - the pre-reg is committed, and its commit is no later than the result (commit date; mtime if uncommitted)
  - ANCESTRY: the pre-reg's freeze commit is an ancestor of the result's commit (dates can be forged
    with GIT_COMMITTER_DATE; commit parents cannot) - harvested from K-Dense science-superpowers prereg.sh
  - INTEGRITY: everything above "## RUN STATUS" is byte-identical to the freeze commit (no moved bars)
"""
from __future__ import annotations

import hashlib
import subprocess
import sys
from datetime import date
from pathlib import Path

TEMPLATE = """# Pre-registration: {name} ({today}, EXPLORE)

Committed BEFORE scoring. Paper only.

## Hypotheses and pre-registered bars (family bar |NW t| > 2.50)
- **H1 (primary).** <statement ending in the exact statistic and threshold that decides it>.
  FAILURE CONTROL: <the null/shuffle that must kill it if it is an artifact>.
- **H2.** <mechanism check>.
- **H3.** <contrast / sanity check>.

## What would make me WRONG (stated before the run)
<the concrete outcome that closes this lane>. Honest prior: <what you expect>.

## Multiplicity
<how many cells are scanned; the Bonferroni-adjusted bar for the single best cell>.

## Frozen scoring code
`<path>` sha256: <paste `prereg.py freeze <path>` here>

## If it clears
Register the winning config with the forward-scorer to begin a forward OOS track record. No live orders (D22).

## RUN STATUS
NOT YET RUN. To run: `<command>` -> writes `<result path>`.
"""


def cmd_new(name: str, out_dir: str) -> int:
    d = Path(out_dir)
    d.mkdir(parents=True, exist_ok=True)
    p = d / f"PREREG_{name}_{date.today().isoformat()}.md"
    if p.exists():
        print(f"refusing to overwrite existing {p}")
        return 1
    p.write_text(TEMPLATE.format(name=name, today=date.today().isoformat()), encoding="utf-8")
    print(str(p))
    return 0


def freeze(paths: list[str]) -> str:
    h = hashlib.sha256()
    for pth in paths:
        h.update(Path(pth).read_bytes())
    return h.hexdigest()


def _git(repo: Path, *args: str) -> str | None:
    try:
        r = subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True, timeout=30)
        return r.stdout.strip() if r.returncode == 0 else None
    except Exception:
        return None


def _commit_epoch(path: Path) -> int | None:
    """Epoch seconds of the LAST commit that touched `path`, or None if path is untracked / outside git."""
    repo = path.resolve().parent
    top = _git(repo, "rev-parse", "--show-toplevel")
    if not top:
        return None
    out = _git(Path(top), "log", "-1", "--format=%ct", "--", str(path.resolve()))
    return int(out) if out and out.isdigit() else None


def _toplevel(path: Path) -> Path | None:
    top = _git(path.resolve().parent, "rev-parse", "--show-toplevel")
    return Path(top) if top else None


def _first_commit(path: Path) -> str | None:
    """Sha of the FIRST commit that added `path` (the freeze commit), or None if untracked."""
    top = _toplevel(path)
    if not top:
        return None
    out = _git(top, "log", "--diff-filter=A", "--format=%H", "--", str(path.resolve()))
    return out.splitlines()[-1] if out else None


def _last_commit(path: Path) -> str | None:
    top = _toplevel(path)
    if not top:
        return None
    return _git(top, "log", "-1", "--format=%H", "--", str(path.resolve())) or None


def _is_ancestor(top: Path, older: str, newer: str) -> bool:
    """True when `older` is reachable from `newer` (commit ancestry; dates can be forged, parents cannot)."""
    try:
        r = subprocess.run(["git", "-C", str(top), "merge-base", "--is-ancestor", older, newer],
                           capture_output=True, text=True, timeout=30)
        return r.returncode == 0
    except Exception:
        return False


RUN_STATUS_MARKER = "## RUN STATUS"


def registered_part(text: str) -> str:
    """The part of a pre-reg that must never change after the freeze: everything before RUN STATUS."""
    i = text.find(RUN_STATUS_MARKER)
    return (text if i < 0 else text[:i]).replace("\r\n", "\n")


def _blob_at(top: Path, sha: str, path: Path) -> str | None:
    rel = path.resolve().relative_to(top.resolve()).as_posix()
    return _git(top, "show", f"{sha}:{rel}")


def check(prereg_path: str, result_path: str) -> int:
    pre = Path(prereg_path)
    res = Path(result_path)
    pre_epoch = _commit_epoch(pre)
    if pre_epoch is None:
        print(f"FAIL: pre-reg {pre} is not committed to git - cannot prove it predates the result. "
              f"Commit the pre-reg BEFORE the run.")
        return 1
    res_epoch = _commit_epoch(res)
    basis = "commit"
    if res_epoch is None:                       # not committed -> fall back to file mtime
        if not res.exists():
            print(f"FAIL: result {res} does not exist.")
            return 1
        res_epoch = int(res.stat().st_mtime)
        basis = "mtime"
    if pre_epoch > res_epoch:
        print(f"FAIL: result {basis} {res_epoch} is EARLIER than pre-reg commit {pre_epoch} "
              f"by {pre_epoch - res_epoch}s - this looks backdated.")
        return 1
    # INTEGRITY: the registered part (everything above RUN STATUS) is byte-identical to the freeze commit.
    top = _toplevel(pre)
    freeze_sha = _first_commit(pre)
    if top and freeze_sha:
        frozen = _blob_at(top, freeze_sha, pre)
        now = pre.read_text(encoding="utf-8") if pre.exists() else ""
        if frozen is not None and registered_part(frozen) != registered_part(now):
            print(f"FAIL: pre-reg {pre.name} was EDITED after its freeze commit {freeze_sha[:10]} "
                  f"(only the '{RUN_STATUS_MARKER}' section may change). Write a new pre-reg instead.")
            return 1
    # ANCESTRY: when both are committed, the freeze commit must be an ancestor of the result's commit.
    res_sha = _last_commit(res) if basis == "commit" else None
    if top and freeze_sha and res_sha and freeze_sha != res_sha and not _is_ancestor(top, freeze_sha, res_sha):
        print(f"FAIL: result commit {res_sha[:10]} does not DESCEND from the pre-reg freeze commit "
              f"{freeze_sha[:10]} - commit dates say pre-reg first, commit ancestry says otherwise. "
              f"Dates can be forged; parents cannot.")
        return 1
    print(f"PASS: pre-reg committed at {pre_epoch} <= result {basis} {res_epoch} "
          f"(hypothesis predates result by {res_epoch - pre_epoch}s)"
          + (f"; freeze {freeze_sha[:10]} is an ancestor of result commit {res_sha[:10]}" if res_sha else "")
          + "; registered part unchanged since freeze.")
    return 0


def _selftest() -> bool:
    import os
    import tempfile
    ok = {}
    with tempfile.TemporaryDirectory() as tmp:
        repo = Path(tmp)
        env = dict(os.environ, GIT_AUTHOR_NAME="t", GIT_AUTHOR_EMAIL="t@t",
                   GIT_COMMITTER_NAME="t", GIT_COMMITTER_EMAIL="t@t")

        def git(*a, when=None):
            e = dict(env)
            if when:
                e["GIT_AUTHOR_DATE"] = e["GIT_COMMITTER_DATE"] = f"{when} +0000"
            subprocess.run(["git", "-C", str(repo), *a], capture_output=True, text=True, env=e, check=True)

        git("init", "-q")
        # Case 1 (honest): pre-reg committed EARLY; result committed LATER -> PASS
        (repo / "PRE.md").write_text("hypo", encoding="utf-8")
        git("add", "PRE.md"); git("commit", "-q", "-m", "prereg", when=1000000000)
        (repo / "res.json").write_text("{}", encoding="utf-8")
        git("add", "res.json"); git("commit", "-q", "-m", "result", when=1000001000)
        ok["honest ordering (pre-reg before result) PASSES"] = (
            check(str(repo / "PRE.md"), str(repo / "res.json")) == 0)

        # Case 2 (backdated): result committed EARLY; pre-reg committed LATER -> FAIL (must be able to fail)
        r2 = Path(tempfile.mkdtemp())
        env2 = dict(env)

        def git2(*a, when=None):
            e = dict(env2)
            if when:
                e["GIT_AUTHOR_DATE"] = e["GIT_COMMITTER_DATE"] = f"{when} +0000"
            subprocess.run(["git", "-C", str(r2), *a], capture_output=True, text=True, env=e, check=True)
        git2("init", "-q")
        (r2 / "res.json").write_text("{}", encoding="utf-8")
        git2("add", "res.json"); git2("commit", "-q", "-m", "result", when=1000000000)
        (r2 / "PRE.md").write_text("hypo", encoding="utf-8")
        git2("add", "PRE.md"); git2("commit", "-q", "-m", "prereg", when=1000002000)
        ok["backdated ordering (result before pre-reg) FAILS"] = (
            check(str(r2 / "PRE.md"), str(r2 / "res.json")) == 1)

        # Case 3: an UNCOMMITTED pre-reg cannot be trusted -> FAIL
        (repo / "loose.md").write_text("hypo", encoding="utf-8")
        ok["uncommitted pre-reg FAILS (cannot prove ordering)"] = (
            check(str(repo / "loose.md"), str(repo / "res.json")) == 1)

        # Case 3b: an UNCOMMITTED result whose mtime is older than the pre-reg commit -> FAIL (mtime path)
        (repo / "old_res.json").write_text("{}", encoding="utf-8")
        os.utime(repo / "old_res.json", (999999000, 999999000))
        ok["uncommitted result older (mtime) than the pre-reg commit FAILS"] = (
            check(str(repo / "PRE.md"), str(repo / "old_res.json")) == 1)

        # Case 4 (forged dates): result committed FIRST, pre-reg committed AFTER it but with its commit
        # date forged to look earlier. The epoch check alone PASSES this; ancestry must FAIL it.
        r4 = Path(tempfile.mkdtemp())

        def git4(*a, when=None):
            e = dict(env)
            if when:
                e["GIT_AUTHOR_DATE"] = e["GIT_COMMITTER_DATE"] = f"{when} +0000"
            subprocess.run(["git", "-C", str(r4), *a], capture_output=True, text=True, env=e, check=True)
        git4("init", "-q")
        (r4 / "res.json").write_text("{}", encoding="utf-8")
        git4("add", "res.json"); git4("commit", "-q", "-m", "result", when=1000001000)
        (r4 / "PRE.md").write_text("hypo", encoding="utf-8")
        git4("add", "PRE.md"); git4("commit", "-q", "-m", "prereg (date forged)", when=1000000000)
        ok["forged-date pre-reg (younger by ancestry, older by date) FAILS"] = (
            check(str(r4 / "PRE.md"), str(r4 / "res.json")) == 1)

        # Case 5 (edited after freeze): the registered part changes after the freeze commit -> FAIL;
        # changing only the RUN STATUS section -> still PASS.
        r5 = Path(tempfile.mkdtemp())

        def git5(*a, when=None):
            e = dict(env)
            if when:
                e["GIT_AUTHOR_DATE"] = e["GIT_COMMITTER_DATE"] = f"{when} +0000"
            subprocess.run(["git", "-C", str(r5), *a], capture_output=True, text=True, env=e, check=True)
        git5("init", "-q")
        body = "# PRE\n- H1: t > 2.5\n\n## RUN STATUS\nNOT YET RUN.\n"
        (r5 / "PRE.md").write_text(body, encoding="utf-8")
        git5("add", "PRE.md"); git5("commit", "-q", "-m", "prereg", when=1000000000)
        (r5 / "res.json").write_text("{}", encoding="utf-8")
        (r5 / "PRE.md").write_text(body.replace("NOT YET RUN.", "RUN 2026-10-23 -> res.json"), encoding="utf-8")
        git5("add", "."); git5("commit", "-q", "-m", "result + status", when=1000001000)
        ok["RUN STATUS-only edit after freeze still PASSES"] = (
            check(str(r5 / "PRE.md"), str(r5 / "res.json")) == 0)
        # the forger moves the bar AND re-runs, so the result is committed after the edit: dates and
        # ancestry both look honest; only integrity against the freeze commit can catch it
        (r5 / "PRE.md").write_text(body.replace("t > 2.5", "t > 1.5"), encoding="utf-8")
        git5("add", "."); git5("commit", "-q", "-m", "moved the bar", when=1000002000)
        (r5 / "res.json").write_text('{"t": 1.7}', encoding="utf-8")
        git5("add", "."); git5("commit", "-q", "-m", "re-run", when=1000003000)
        ok["bar moved after freeze FAILS (integrity)"] = (
            check(str(r5 / "PRE.md"), str(r5 / "res.json")) == 1)

        # freeze is stable and content-sensitive
        (repo / "code.py").write_text("print(1)\n", encoding="utf-8")
        h1 = freeze([str(repo / "code.py")])
        (repo / "code.py").write_text("print(2)\n", encoding="utf-8")
        h2 = freeze([str(repo / "code.py")])
        ok["freeze hash changes when the code changes"] = (len(h1) == 64 and h1 != h2)
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    return all(ok.values())


def main(argv: list[str]) -> int:
    if not argv or argv[0] == "--selftest":
        return 0 if _selftest() else 1
    sub = argv[0]
    if sub == "new":
        name = argv[1] if len(argv) > 1 else "experiment"
        out_dir = "plans"
        if "--dir" in argv:
            out_dir = argv[argv.index("--dir") + 1]
        return cmd_new(name, out_dir)
    if sub == "freeze":
        if len(argv) < 2:
            print("usage: prereg.py freeze <file> [<file> ...]"); return 2
        print(freeze(argv[1:]))
        return 0
    if sub == "check":
        if len(argv) < 3:
            print("usage: prereg.py check <prereg.md> <result.json>"); return 2
        return check(argv[1], argv[2])
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
