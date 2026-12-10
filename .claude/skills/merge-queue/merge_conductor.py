"""merge-conductor: gate, replay and prove a batch of PR merges; print the plan. It never merges, marks ready,
closes, pushes or messages: the main session does those, one by one, with the commands this prints.

Designed 2026-12-04 by GithubMaster's own workflow designer (Distill, Scout, three designers, a blind judge),
from the night's lessons: merge order matters on shared files; a generated page is regenerated, never hand-merged
(benchGHM --map, never --stacks in the cloud); "final" counts only from the PR's own session or the owner, never
from a relayed quote (--final is the main session's list and is trusted as given, so only the main session
writes it); the retired address goes in --forbid and must have 0 hits; a PR closed as "replaced" must be proven
covered (#146 was not). Run it from inside the repo's clone: the git fetches run in the current directory.

Stages (all plain code; no model):
  1 Board     queue_status.blockers() per PR: draft, checks, conflicts with the base, --forbid hits.
  2 Gate      MERGE = no blockers and the PR is in --final; SPLIT = forbidden text found; else WAIT.
  3 Replay    the MERGE PRs merged in order onto origin/BASE in memory (merge-tree, nothing written); the chain
              is rescanned for --forbid and, with --map-check, checked out once in a temp worktree for
              `benchGHM.py --map-check`.
  4 Coverage  --replaces OLD=NEW: every line OLD adds must exist in NEW, every unique line it removes must be gone
              from NEW. Any miss = NOT COVERED (the default when unsure; a person or one agent reads the misses).
  5 Plan      each row cites the stage line that backs it; the exact commands for the main session.

Usage:
  python merge_conductor.py OWNER/REPO PR [PR ...] [--base master] [--final 162,169] [--forbid TEXT]
                            [--replaces 146=master] [--map-check]
  python merge_conductor.py --selftest
Exit 0 when the plan has no NOT COVERED close and no failed replay, else 1.
"""
from __future__ import annotations

import argparse
import os
import re
import shutil
import subprocess
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import queue_status as qs  # noqa: E402  (the board's own checks, not re-implemented)

GIT = ["git", "-c", "user.name=merge-conductor", "-c", "user.email=merge-conductor@localhost"]


def git(*args: str, cwd: str | None = None, check: bool = True) -> subprocess.CompletedProcess:
    return subprocess.run(GIT + list(args), cwd=cwd, capture_output=True, text=True, encoding="utf-8",
                          errors="replace", check=check)


def gate(rows: list[tuple[int, list[str]]], final: set[int]) -> dict[int, tuple[str, str]]:
    """PR -> (MERGE|SPLIT|WAIT, why). Only blockers and the session's/owner's 'final' decide; nothing else."""
    out = {}
    for n, reasons in rows:
        if any("forbidden" in r for r in reasons):
            out[n] = ("SPLIT", "forbidden text in the commits it adds: split out the clean commits")
        elif reasons:
            out[n] = ("WAIT", "; ".join(reasons))
        elif n not in final:
            out[n] = ("WAIT", "no 'final' from its session or the owner")
        else:
            out[n] = ("MERGE", "READY and final")
    return out


def replay(tip: str, items: list[tuple[int, str]], forbid: str | None = None, cwd: str | None = None
           ) -> tuple[str, list[tuple[int, str]]]:
    """Merge each (PR, sha) onto tip in order, in memory. Returns the chain tip and (PR, 'ok'|problem) rows; the
    first problem stops the chain, since every later merge would be replayed on a base the queue never has."""
    start, rows = tip, []
    for n, sha in items:
        m = git("merge-tree", "--write-tree", "--name-only", tip, sha, cwd=cwd, check=False)
        first = (m.stdout.splitlines() or [""])[0]
        if m.returncode != 0 or not re.fullmatch(r"[0-9a-f]{40,64}", first):
            rows.append((n, "conflicts: " + ", ".join(qs.conflicted(m.stdout)[:6]) if m.returncode == 1 and
                         re.fullmatch(r"[0-9a-f]{40,64}", first) else "ERROR " + (m.stderr.strip() or "merge-tree")))
            return tip, rows
        tip = git("commit-tree", first, "-p", tip, "-p", sha, "-m", f"replay #{n}", cwd=cwd).stdout.strip()
        rows.append((n, "ok"))
    if forbid and items and forbid in qs.plus_lines(git("diff", start, tip, cwd=cwd).stdout):      # what the merges add, together
        rows.append((0, "forbidden text in the replayed chain"))
    return tip, rows


def map_check(tip: str, cwd: str | None = None) -> str:
    """'ok', 'stale: run benchGHM.py --map after the merges' or 'skipped (...)'; one temp worktree, removed after."""
    tool = "workshop/bench/benchGHM.py"
    if git("cat-file", "-e", f"{tip}:{tool}", cwd=cwd, check=False).returncode:
        return "skipped (no benchGHM.py at the tip)"
    d = tempfile.mkdtemp(prefix="conductor-")
    try:
        git("worktree", "add", "-q", "--detach", d, tip, cwd=cwd)
        try:
            r = subprocess.run([sys.executable, "-I", "-B", tool, "--map-check"], cwd=d, capture_output=True,
                               text=True, timeout=900)
        except subprocess.TimeoutExpired:
            return "ERROR --map-check ran over 15 min"
        if r.returncode == 0:
            return "ok"
        if r.returncode == 1:
            return "stale: run `python workshop/bench/benchGHM.py --map` (never --stacks) after the merges"
        return f"ERROR --map-check exit {r.returncode}: {(r.stderr.strip().splitlines() or [''])[-1][:120]}"
    finally:
        git("worktree", "remove", "--force", d, cwd=cwd, check=False)
        shutil.rmtree(d, ignore_errors=True)


def coverage(base: str, old: str, new: str, cwd: str | None = None) -> list[str]:
    """Lines OLD changes (vs its merge base with BASE) that NEW lacks; [] = COVERED."""
    mb = git("merge-base", base, old, cwd=cwd).stdout.strip()
    blob = lambda ref, f: git("rev-parse", "-q", "--verify", f"{ref}:{f}", cwd=cwd, check=False).stdout.strip()
    misses = []
    # --no-renames: a rename is a delete plus an add, so the old name's lines are checked too
    for row in git("diff", "--no-renames", "--numstat", mb, old, cwd=cwd).stdout.splitlines():
        added_n, _, f = row.split("\t", 2)
        if added_n == "-":                                   # binary: covered only by the same bytes
            if blob(old, f) != blob(new, f):
                misses.append(f"{f}: binary differs")
            continue
        exists_old, exists_new = bool(blob(old, f)), bool(blob(new, f))
        if exists_old and not exists_new:
            misses.append(f"{f}: missing in {new[:12]}")
            continue
        have = [l.strip() for l in git("show", f"{new}:{f}", cwd=cwd).stdout.splitlines()] if exists_new else []
        was = git("show", f"{mb}:{f}", cwd=cwd, check=False).stdout.splitlines()
        body = False                                         # content lines start after the first @@ header
        for line in git("diff", "--no-renames", "-U0", mb, old, "--", f, cwd=cwd).stdout.splitlines():
            if line.startswith("@@"):
                body = True
                continue
            if not body or not line[:1] in "+-" or not line[1:].strip():
                continue
            text = line[1:].strip()
            if line[0] == "+" and text not in have:
                misses.append(f"{f}: + {text[:80]}")
            # a removed line counts only if it was unique, so a line kept elsewhere is not read as left behind;
            # a removed line that NEW brings back on purpose still reads as a miss: misses fail safe
            elif line[0] == "-" and len(text) >= 8 and sum(w.strip() == text for w in was) == 1 and text in have:
                misses.append(f"{f}: - still present: {text[:80]}")
    return misses


def selftest() -> int:
    os.environ.update(GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1")   # fixtures answer to no machine's git config (2026-12-05)
    with tempfile.TemporaryDirectory() as d:
        def g(*a: str) -> str:
            return git(*a, cwd=d).stdout.strip()
        g("init", "-q", "-b", "main")
        open(f"{d}/a.py", "w").write("one\nkeep\nold line to drop\n")
        g("add", "."); g("commit", "-qm", "base")
        base = g("rev-parse", "HEAD")
        g("checkout", "-qb", "old")
        open(f"{d}/a.py", "w").write("one\nkeep\nnew feature line\n")
        g("commit", "-qam", "old pr")
        old = g("rev-parse", "HEAD")
        g("checkout", "-q", "main"); g("checkout", "-qb", "lossy")
        open(f"{d}/a.py", "w").write("one\nkeep\nold line to drop\nsomething else\n")
        g("commit", "-qam", "lossy replacement")
        lossy = g("rev-parse", "HEAD")
        g("checkout", "-q", "main"); g("checkout", "-qb", "good")
        open(f"{d}/a.py", "w").write("one\nkeep\nnew feature line\nand more\n")
        g("commit", "-qam", "good replacement")
        good = g("rev-parse", "HEAD")
        g("checkout", "-q", "main"); g("checkout", "-qb", "old2")
        g("mv", "a.py", "b.py"); open(f"{d}/c.bin", "wb").write(b"\x00\x01\x02")
        open(f"{d}/b.py", "a").write("++counter;\n")
        g("add", "-A"); g("commit", "-qm", "rename, binary, ++ line")
        old2 = g("rev-parse", "HEAD")
        g("checkout", "-q", "main"); g("checkout", "-qb", "part2")
        g("mv", "a.py", "b.py"); g("commit", "-qam", "rename only")
        part2 = g("rev-parse", "HEAD")
        miss2 = coverage(base, old2, part2, d)
        g("checkout", "-q", "old"); g("checkout", "-qb", "scrub")
        open(f"{d}/a.py", "w").write("one\nkeep\n")
        g("commit", "-qam", "remove the feature line")
        scrub = g("rev-parse", "HEAD")
        g("checkout", "-q", "main"); g("checkout", "-qb", "sneaky")
        open(f"{d}/plus.txt", "w").write("++ sneaky text\n")
        open(f"{d}/name-hidden-word.txt", "w").write("x\n")
        g("add", "."); g("commit", "-qm", "plain message")
        sneaky = g("rev-parse", "HEAD")
        g("checkout", "-q", "lossy"); g("checkout", "-qb", "mergefix")
        r = subprocess.run(GIT + ["merge", "-q", "good"], cwd=d, capture_output=True, text=True)
        open(f"{d}/a.py", "w").write("one\nkeep\nresolved with merged-only words\n")
        g("add", "."); g("commit", "-qm", "merge")
        mfix = g("rev-parse", "HEAD")
        seen = qs.added_text(f"{base}..{sneaky}", d)
        checks = {
            "forbid: a '++ text' content line is caught": "sneaky text" in seen,
            "forbid: text in a file name is caught": "hidden-word" in seen,
            "forbid: text only a merge resolution adds is caught": "merged-only" in qs.added_text(f"{base}..{mfix}", d),
            "forbid: a commit that removes the text passes": "new feature" not in qs.added_text(f"{old}..{scrub}", d),
            "forbid: a commit that adds the text is caught": "new feature" in qs.added_text(f"{base}..{old}", d),
            "replay: a chain that removes the text passes": replay(old, [(1, scrub)], forbid="new feature",
                                                                   cwd=d)[1] == [(1, "ok")],
            "rename/binary/++ line: each a miss": (any("binary" in m for m in miss2)
                                                   and any("++counter;" in m for m in miss2)),
            "rename + all: COVERED by itself": coverage(base, old2, old2, d) == [],
            "lossy replacement NOT COVERED": len(coverage(base, old, lossy, d)) == 2,
            "faithful replacement COVERED": coverage(base, old, good, d) == [],
            "gate: READY+final MERGE": gate([(1, [])], {1})[1][0] == "MERGE",
            "gate: READY not final WAIT": gate([(1, [])], set())[1][0] == "WAIT",
            "gate: forbidden SPLIT": gate([(1, ["forbidden text in the commits it adds"])], {1})[1][0] == "SPLIT",
            "gate: draft WAIT even if final": gate([(1, ["draft"])], {1})[1][0] == "WAIT",
            "replay: clean pair ok": all(r == "ok" for _, r in replay(base, [(1, old)], cwd=d)[1]),
            "replay: conflict stops": replay(base, [(1, old), (2, lossy)], cwd=d)[1][-1][1].startswith("conflicts"),
            "replay: forbid in chain": replay(base, [(1, old)], forbid="new feature", cwd=d)[1][-1][0] == 0,
            "replay: missing ref ERROR": replay(base, [(1, "deadbeef" * 5)], cwd=d)[1][0][1].startswith("ERROR"),
        }
    for name, ok in checks.items():
        print(("ok   " if ok else "FAIL ") + name)
    good_all = all(checks.values())
    print("MERGE_CONDUCTOR SELFTEST " + ("PASS" if good_all else "FAIL"))
    return 0 if good_all else 1


def main() -> int:
    if sys.argv[1:] == ["--selftest"]:
        return selftest()
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("repo")
    ap.add_argument("prs", nargs="*", type=int, help="PR numbers in the order to merge them (max 12)")
    ap.add_argument("--base", default="master")
    ap.add_argument("--final", default="", help="comma list of PRs whose own session or the owner said final")
    ap.add_argument("--forbid", help="text the PRs' added commits and the replayed chain must not contain")
    ap.add_argument("--replaces", action="append", default=[], metavar="OLD=NEW",
                    help="a PR to close as replaced, and its replacement: a PR number or a git ref")
    ap.add_argument("--map-check", action="store_true", help="check the replayed tip with benchGHM.py --map-check")
    a = ap.parse_args()
    if len(a.prs) > 12:
        ap.error("at most 12 PRs a run")
    final = {int(x) for x in a.final.split(",") if x.strip()}
    pulls = {n: qs.gh(f"repos/{a.repo}/pulls/{n}") for n in a.prs}
    print(f"1 BOARD  base origin/{a.base}")
    rows = []
    for n, pr in pulls.items():
        if pr["state"] != "open":
            print(f"  #{n} {'merged' if pr.get('merged_at') else 'closed'}: skipped")
            continue
        reasons = qs.blockers(a.repo, pr, a.base, None, a.forbid)
        rows.append((n, reasons))
        print(f"  #{n} {pr['head']['sha'][:8]} {'READY' if not reasons else 'WAIT ' + '; '.join(reasons)}")
    verdict = gate(rows, final)
    print("2 GATE")
    for n, (v, why) in verdict.items():
        print(f"  #{n} {v}: {why}")
    go = [(n, pulls[n]["head"]["sha"]) for n, (v, _) in verdict.items() if v == "MERGE"]
    print("3 REPLAY " + ("(nothing to replay)" if not go else ""))
    bad = False
    tip = qs.run("git", "rev-parse", f"origin/{a.base}").stdout.strip()
    if go:
        tip, steps = replay(tip, go, a.forbid)
        for n, r in steps:
            print(f"  {'#' + str(n) if n else 'chain'} {r}")
            bad |= r != "ok"
        if a.map_check and not bad:
            m = map_check(tip)
            print(f"  map {m}")
            bad |= m != "ok" and not m.startswith("skipped")
    print("4 COVERAGE " + ("(none asked)" if not a.replaces else ""))
    closable = []
    for spec in a.replaces:
        old_s, new_s = spec.split("=", 1)
        old_pr = qs.gh(f"repos/{a.repo}/pulls/{int(old_s)}")
        if old_pr["state"] != "open":
            print(f"  #{old_s} is already {old_pr['state']}: nothing to close")
            continue
        refs = [old_pr["head"]["ref"]]
        if new_s.isdigit():
            new_pr = qs.gh(f"repos/{a.repo}/pulls/{int(new_s)}")
            refs.append(new_pr["head"]["ref"])
            new = new_pr["head"]["sha"]
        else:
            name = new_s.removeprefix("origin/")
            refs.append(name)
            new = f"origin/{name}"
        got = qs.run("git", "fetch", "-q", "origin", *refs, check=False)
        if got.returncode:
            print(f"  #{old_s} vs {new_s}: BLOCKED (fetch failed: {got.stderr.strip()[:120]}); not closable")
            bad = True
            continue
        misses = coverage(f"origin/{a.base}", old_pr["head"]["sha"], new)
        print(f"  #{old_s} vs {new_s}: {'COVERED' if not misses else f'NOT COVERED ({len(misses)} lines)'}")
        for m in misses[:8]:
            print(f"    {m}")
        if misses:
            bad = True
        else:
            closable.append((int(old_s), new_s))
    print("5 PLAN (the main session runs these, one at a time; each row cites the stage above)")
    for n, _ in go:
        print(f"  merge #{n}  [gate MERGE, replay ok]: python .claude/skills/merge-queue/queue_status.py "
              f"{a.repo} {n} --merge" + (" --forbid '<text>'" if a.forbid else ""))
        print("           then: python workshop/bench/benchGHM.py --map-check   (stale -> --map, never --stacks)")
    for n, new_s in closable:
        print(f"  close #{n} [coverage COVERED by {new_s}]: gh api repos/{a.repo}/issues/{n}/comments "
              f"-f body='Replaced by {new_s}: merge_conductor coverage found every line.' && "
              f"gh api -X PATCH repos/{a.repo}/pulls/{n} -f state=closed")
    for n, (v, why) in verdict.items():
        if v != "MERGE":
            print(f"  hold #{n} [gate {v}]: {why}")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
