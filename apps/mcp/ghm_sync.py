"""ghm_sync - one read-only report: every GithubMaster and Deck clone on this machine, its version, branch and
commit, and what to pull, push or commit to bring them level. It never fetches, pulls or writes.

    python -B apps/mcp/ghm_sync.py [<folder> ...]        the report (folders to look in: default the one this clone sits in, ~, the parent of here)
    python -B apps/mcp/ghm_sync.py --json > here.json    this machine's fingerprint, one JSON document
    python -B apps/mcp/ghm_sync.py --compare other.json  what differs from another machine's fingerprint
    python -B apps/mcp/ghm_sync.py --selftest

Idea #63 (2026-12-18): "one command keeps phone, PC, cloud on the same GHM + Deck versions and stacks". Built here:
the report for one machine and the fingerprint/compare that joins machines by a file (paste or commit one
--json from the PC, run --compare in the cloud). DESIGN-ONLY: running it on the PC and phone, and moving the
fingerprint between them, needs those machines (not reachable from a cloud session). Behind/ahead counts are
against the last fetch (`git fetch` is yours to run: this report touches no network).
The ghm MCP server reaches it as `ghm_tool name=sync`.
"""

from __future__ import annotations

import json
import re
import subprocess
import sys
from pathlib import Path


def git(repo: Path, *args: str) -> str:
    try:
        done = subprocess.run(["git", *args], cwd=str(repo), capture_output=True, text=True, timeout=20)
    except (OSError, subprocess.TimeoutExpired):
        return ""
    return done.stdout.strip() if done.returncode == 0 else ""


def version(repo: Path, kind: str) -> str:
    path = repo / ("loadout/ghmGHM.py" if kind == "ghm" else "deck/__init__.py")
    try:
        found = re.search(r'^__version__ = "([^"]+)"', path.read_text(encoding="utf-8", errors="replace"), re.M)
    except OSError:
        return "?"
    return found.group(1) if found else "?"


def clones(roots: list[Path]) -> list[tuple[str, Path]]:
    found = []
    for root in roots:
        for repo in [root] + (sorted(p for p in root.iterdir() if p.is_dir()) if root.is_dir() else []):
            if not (repo / ".git").exists():
                continue
            if (repo / "loadout" / "ghmGHM.py").is_file():
                found.append(("ghm", repo.resolve()))
            elif (repo / "deck" / "__init__.py").is_file():
                found.append(("deck", repo.resolve()))
    return list(dict.fromkeys(found))


def state(kind: str, repo: Path) -> dict:
    counts = git(repo, "rev-list", "--left-right", "--count", "HEAD...@{u}").split()
    dirty = git(repo, "status", "--porcelain", "--untracked-files=no")
    return {"kind": kind, "path": str(repo), "version": version(repo, kind),
            "branch": git(repo, "rev-parse", "--abbrev-ref", "HEAD") or "?",
            "commit": git(repo, "rev-parse", "--short=10", "HEAD") or "?",
            "upstream": git(repo, "rev-parse", "--abbrev-ref", "@{u}"),
            "ahead": int(counts[0]) if len(counts) == 2 else None, "behind": int(counts[1]) if len(counts) == 2 else None,
            "edited": len(dirty.splitlines()) if dirty else 0}


def advice(row: dict) -> str:
    said = []
    if row["edited"]:
        said.append(f"commit or stash {row['edited']} edited files first")
    if row["behind"]:
        said.append(f"pull: git -C {row['path']} pull --ff-only ({row['behind']} behind {row['upstream']})")
    if row["ahead"]:
        said.append(f"push or open a PR ({row['ahead']} ahead)")
    if not row["upstream"]:
        said.append("no upstream: git push -u origin HEAD to share this branch")
    return "; ".join(said) or "level with its upstream (as of the last fetch)"


def report(rows: list[dict]) -> str:
    lines = [f"{r['kind']:4} {r['version']:7} {r['branch'][:34]:34} {r['commit']}  {r['path']}\n       {advice(r)}"
             for r in rows]
    versions = {k: sorted({r["version"] for r in rows if r["kind"] == k}) for k in ("ghm", "deck")}
    split = [f"{k} clones disagree on version: {', '.join(v)}" for k, v in versions.items() if len(v) > 1]
    # the verdict first: the MCP door cuts at 6,000 characters, and on a machine with 29 clones (2026-12-24) a
    # verdict printed last was cut off, so the door answered with rows and no answer (and its selftest failed there)
    verdict = split or [f"SYNC: {len(rows)} clones; versions agree ({', '.join(f'{k} {v[0]}' for k, v in versions.items() if v)})"]
    return "\n".join(verdict + lines)


def compare(mine: list[dict], theirs: list[dict]) -> list[str]:
    """Per kind: version and commit sets that differ between two machines' fingerprints."""
    out = []
    for kind in ("ghm", "deck"):
        a = {(r["version"], r["branch"], r["commit"]) for r in mine if r["kind"] == kind}
        b = {(r["version"], r["branch"], r["commit"]) for r in theirs if r["kind"] == kind}
        if not a or not b:
            out.append(f"{kind}: {'no clone here' if not a else 'no clone there'}")
        elif not a & b:
            out.append(f"{kind}: no common commit: here {sorted(a)}, there {sorted(b)}")
    return out


def roots(args: list[str]) -> list[Path]:
    home = Path.home()
    here = Path(__file__).resolve().parents[2].parent      # the folder this GithubMaster clone sits in
    return [Path(a) for a in args] or [here, home, Path.cwd().parent, Path("C:/")]


def main(argv: list) -> int:
    if "--compare" in argv:
        try:
            theirs = list(json.loads(Path(argv[argv.index("--compare") + 1]).read_text(encoding="utf-8"))["clones"])
        except (IndexError, OSError, ValueError, TypeError, KeyError):
            print("REFUSED: --compare takes the file the other PC wrote with `ghm sync --json > <file>`")
            return 2
        rows = [state(k, p) for k, p in clones(roots([]))]
        diff = compare(rows, theirs)
        print("\n".join(diff) or "SYNC: this machine and that one share a commit for ghm and deck")
        return 1 if diff else 0
    rows = [state(k, p) for k, p in clones(roots([a for a in argv if not a.startswith("--")]))]
    if "--json" in argv:
        print(json.dumps({"clones": rows}))
        return 0
    print(report(rows) if rows else "no GithubMaster or Deck clone found")
    return 0


def selftest() -> int:
    import contextlib
    import io
    import tempfile
    bad = []
    with tempfile.TemporaryDirectory() as tmp:
        top = Path(tmp)
        for name, rel, text in (("GithubMaster", "loadout/ghmGHM.py", '__version__ = "0.1.0"\n'),
                                ("deck", "deck/__init__.py", '__version__ = "0.4.0"\n'),
                                ("ghm2", "loadout/ghmGHM.py", '__version__ = "0.2.0"\n')):
            repo = top / name
            (repo / rel).parent.mkdir(parents=True)
            (repo / rel).write_text(text, encoding="utf-8")
            for args in (["init", "-q", "--template="], ["add", "-A"],
                         ["-c", "user.name=t", "-c", "user.email=t@t", "-c", "commit.gpgsign=false", "commit", "-qm", "one"]):
                subprocess.run(["git", *args], cwd=str(repo), capture_output=True)
        (top / "plain").mkdir()
        found = clones([top])
        bad += [f"clones found: {found}"] * (sorted(k for k, _ in found) != ["deck", "ghm", "ghm"])
        rows = [state(k, p) for k, p in found]
        said = report(rows)
        bad += ["a version split was not told"] * ("ghm clones disagree on version: 0.1.0, 0.2.0" not in said)
        bad += ["no upstream not told"] * ("no upstream" not in said)
        bad += ["the verdict is not the first line (a cut answer lost it)"] * (not said.startswith("ghm clones disagree"))
        (top / "deck" / "deck" / "__init__.py").write_text('__version__ = "0.4.1"\n', encoding="utf-8")
        bad += ["an edited clone not told"] * ("commit or stash 1 edited" not in advice(state("deck", top / "deck")))
        other = [dict(r, commit="0000000000") if r["kind"] == "deck" else r for r in rows]
        diff = compare(rows, other)
        bad += [f"compare: {diff}"] * (len(diff) != 1 or not diff[0].startswith("deck: no common commit"))
        bad += ["a missing kind there not told"] * ("ghm: no clone there" not in compare(rows, [r for r in rows if r["kind"] == "deck"]))
        (top / "empty.json").write_text("{}", encoding="utf-8")
        for given in ([], [str(top / "not-there.json")], [str(top / "empty.json")]):
            with contextlib.redirect_stdout(io.StringIO()) as refused:
                code = main(["--compare", *given])
            bad += [f"--compare {given} not refused: {code}"] * (code != 2 or not refused.getvalue().startswith("REFUSED"))
    for item in bad:
        print("  " + item)
    print("GHM_SYNC FAILED" if bad else "GHM_SYNC OK")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(selftest() if sys.argv[1:2] == ["--selftest"] else main(sys.argv[1:]))
