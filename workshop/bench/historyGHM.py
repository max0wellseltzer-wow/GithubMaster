"""historyGHM: counterfactual history. Which kind of fix is each commit, and which piece we have today would have prevented it?
No session, no tokens.

Every non-merge commit subject of `git log` is put in the first kind whose words it holds (RULES, in order). Each kind
names the piece that now stands against that mistake (a guard, a check or a kit) and a word that must appear in
workshop/maps/PIECES.md or in the repo's checks for the claim to count. A kind whose piece is present counts as
"unneeded today": its commits would not have had to be made. Kinds with no piece are the open work: commits a
new piece could remove. The classification is by words in the subject, so it is a count to argue with, not a proof.

    python -B workshop/bench/historyGHM.py                 per kind: commits, the piece, present or not; then the totals
    python -B workshop/bench/historyGHM.py --list <kind>   the subjects of one kind
    python -B workshop/bench/historyGHM.py --selftest

Reads: git log (non-merge subjects), workshop/maps/PIECES.md. Writes: nothing.
"""

from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
RULES = [   # (kind, regex on the subject, piece that stands against it, proof word that must be in PIECES.md or the repo)
    ("windows", r"windows|\bwin\b|\\x85|usercprofile|userprofile|crlf|drive path|powershell|macos|ci \d", "checkup win order + native parity", "checkup"),
    ("stale copy", r"stale|out of date|drift|twin|copy|mirror|resync|rebuild|regenerat", "doctor.base + rebuild guard", "doctor.base"),
    ("long lines", r"2000|line over|wide|tall|keep lines|line breaks?|splitlines", "clinic `wide`/`tall` + layout guard", "layout"),
    ("start-load growth", r"start[- ]load|session start|trim|carry|context|tokens?\b|bytes|too big|growth|slim|lean", "trim.pointer + sleep.brief + clinic `shallow`", "trim.pointer"),
    ("duplicate name", r"dupe|duplicate|twin|already used|same name|slug_of", "dupes guard", "dupes"),
    ("selftest", r"selftest|self-test|test fail|flaky|pin home|etxtbsy|timeout|oversleep", "checkup + gate.still", "gate.still"),
    ("port/salvage", r"salvage|port |ported|\bpr \d+|closed pr|#\d+", "mergeGHM + review of closed PRs", "mergeGHM"),
    ("secret/guard", r"secret|guard|refuse|deny|permission|leak", "secrets.write + guards", "secrets.write"),
    ("proof/bench", r"bench|proof|exam|verify|usage\.txt|sheet|surface", "verifyGHM + benchGHM", "verifyGHM"),
    ("docs/handoff", r"handoff|readme|docs?\b|map|note", "deck handoff + readmeGHM", "handoff"),
]
OTHER = "other"


def classify(subject: str) -> str:
    low = subject.lower()
    for kind, pat, _, _ in RULES:
        if re.search(pat, low):
            return kind
    return OTHER


def present(proof: str, pieces_text: str, repo: Path) -> bool:
    """The proof word is a piece name in PIECES.md, or a tool file name in the repo (loadout/, workshop/bench/)."""
    if proof in pieces_text:
        return True
    return any(repo.glob(f"loadout/**/{proof}*")) or any(repo.glob(f"workshop/bench/{proof}*"))


def tally(subjects: list, pieces_text: str, repo: Path) -> list:
    """[(kind, count, piece, present)] biggest first, with `other` last."""
    counts, rows = {}, []
    for s in subjects:
        counts[classify(s)] = counts.get(classify(s), 0) + 1
    for kind, _, piece, proof in RULES:
        if counts.get(kind):
            rows.append((kind, counts[kind], piece, present(proof, pieces_text, repo)))
    rows.sort(key=lambda r: -r[1])
    if counts.get(OTHER):
        rows.append((OTHER, counts[OTHER], "none named", False))
    return rows


def subjects_of(repo: Path) -> list:
    got = subprocess.run(["git", "log", "--no-merges", "--format=%s"], cwd=repo, capture_output=True, text=True)
    return [x for x in got.stdout.splitlines() if x.strip()]


def selftest() -> int:
    assert classify("Pieces work on Windows: nap.lock") == "windows" and classify("Stale copy of the hook") == "stale copy"
    assert classify("Writers keep lines under 2000 characters") == "long lines" and classify("zzz qqq") == OTHER
    assert classify("Trim what a session carries at start") == "start-load growth"
    rows = tally(["Windows path", "Windows CI", "zzz"], "| `x/trim.pointer` |", ROOT)
    assert rows[0][:2] == ("windows", 2) and rows[-1][:3] == (OTHER, 1, "none named"), rows
    assert present("trim.pointer", "a trim.pointer b", ROOT) and not present("nonexistent-xyz", "", ROOT)
    print("historyGHM selftest ok")
    return 0


def main(argv: list) -> int:
    if "--selftest" in argv:
        return selftest()
    subjects = subjects_of(ROOT)
    if "--list" in argv:
        want = " ".join(argv[argv.index("--list") + 1:])
        print("\n".join(s for s in subjects if classify(s) == want) or f"no commits of kind {want!r}")
        return 0
    pieces = (ROOT / "workshop" / "maps" / "PIECES.md").read_text(encoding="utf-8")
    rows = tally(subjects, pieces, ROOT)
    for kind, n, piece, ok in rows:
        print(f"{kind:18} {n:4} commits  {'STANDS' if ok else 'OPEN  '}  {piece}")
    unneeded = sum(n for _, n, _, ok in rows if ok)
    print(f"{unneeded} of {len(subjects)} non-merge commits are of a kind a piece we have today stands against; "
          f"{sum(n for k, n, _, ok in rows if not ok and k != OTHER)} more are of a kind with no piece; {dict((k, n) for k, n, _, _ in rows).get(OTHER, 0)} are unclassified")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
