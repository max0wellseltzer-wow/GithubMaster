"""Print what the guards refused, from the ledger the guards write. Reads only; it marks nothing as shown.

    python -S -B refusal_digest.py <repo> --since-message   refusals since the owner's last message (what he has not seen)
    python -S -B refusal_digest.py <repo> --last N          the last N refusals, seen or not
    python -S -B refusal_digest.py --selftest

The ledger is <git folder>/notice-ledger.jsonl. Its lines come from dupes_guard, gate's check_gate and herdr_guard.
Reading the unseen lines goes through rebuild_notice.unseen(), so the count matches what the owner is shown.
Standard library only.
"""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
from collections import Counter
from pathlib import Path

LOADOUT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(LOADOUT / "guards" / "rebuild" / "rebuild.notice"))
import rebuild_notice  # noqa: E402


def digest(repo: Path, entries: list[dict], total: int) -> str:
    counted = Counter((str(e.get("by")), str(e.get("what"))) for e in entries)
    if not entries:
        return f"no refusals in {repo}"
    rows = [f"  {by}: {what}" + (f"  (x{times})" if times > 1 else "") for (by, what), times in counted.most_common()]
    return "\n".join([f"{len(entries)} refusal(s) of {total} in the ledger, grouped:"] + rows[:rebuild_notice.MOST])


def ledger_lines(folder: Path) -> list[dict]:
    try:
        raw = (folder / "notice-ledger.jsonl").read_text(encoding="utf-8").splitlines()
    except OSError:
        return []
    out = []
    for line in raw:
        try:
            out.append(json.loads(line))
        except ValueError:
            continue
    return out


def report(repo: Path, mode: str, number: int) -> int:
    rebuild_notice.ROOT = repo.resolve()
    folder = rebuild_notice.home()
    if folder is None:
        print(f"{repo} is not a git repo: no ledger")
        return 0
    if mode == "--since-message":
        entries, total = rebuild_notice.unseen(folder)
    else:
        every = ledger_lines(folder)
        entries, total = every[-number:] if number else [], len(every)
    print(digest(repo, entries, total))
    return 0


def selftest() -> int:
    with tempfile.TemporaryDirectory() as tmp:
        repo = Path(tmp)
        subprocess.run(["git", "init", "-q", str(repo)], capture_output=True)
        book = repo / ".git" / "notice-ledger.jsonl"
        rows = [{"by": "dupes.graph", "what": "a copy of x"}] * 3 + [{"by": "gate.base", "what": "check failed"}]
        book.write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")
        (repo / ".git" / "notice-shown").write_text("3", encoding="utf-8")
        rebuild_notice.ROOT = repo
        unseen, total = rebuild_notice.unseen(repo / ".git")
        checks = [
            ("since-message shows only the unseen line", len(unseen) == 1 and unseen[0]["by"] == "gate.base"),
            ("since-message counts the whole ledger", total == 4),
            ("last 2 shows two lines", len(ledger_lines(repo / ".git")[-2:]) == 2),
            ("digest names the repeated refusal", "(x3)" in digest(repo, rows[:3], 4)),
            ("nothing marked shown", (repo / ".git" / "notice-shown").read_text(encoding="utf-8") == "3"),
        ]
        bad = [name for name, ok in checks if not ok]
        print("selftest:", "PASS" if not bad else "FAIL " + ", ".join(bad))
        return 1 if bad else 0


def main() -> int:
    if "--selftest" in sys.argv:
        return selftest()
    if len(sys.argv) < 3 or sys.argv[2] not in ("--since-message", "--last"):
        print(__doc__)
        return 2
    number = int(sys.argv[3]) if sys.argv[2] == "--last" and len(sys.argv) > 3 else 10
    return report(Path(sys.argv[1]), sys.argv[2], number)


if __name__ == "__main__":
    sys.exit(main())
