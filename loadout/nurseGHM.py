"""nurseGHM, GithubMaster's nurse (GHM marks a tool that lives in GithubMaster). Takes a workspace's VITAL SIGNS in
one line, so a day can be set beside the day before. The clinicians find faults; the nurse only measures.

    python <GithubMaster>/loadout/nurseGHM.py <repo> [--last N]        one line of vitals, and the change since the
                                                                       last recorded line
    python <GithubMaster>/loadout/nurseGHM.py <repo> --record          the same, and keeps the line (vitals.txt in the
                                                                       git folder every worktree shares; never tracked)
    python <GithubMaster>/loadout/nurseGHM.py <repo> --history         every kept line
    python <GithubMaster>/loadout/nurseGHM.py --selftest

The signs, each read by the tool that owns it (none is measured twice):
  pulse      commits in the last 24 hours (git)
  weight     the start load this can count without a start, in KB (acupuncturistGHM.load)
  hearing    the share of start and prompt hook voices with asks that sessions acted on (audiologistGHM)
  digestion  the share of read bytes later named again (gastroenterologistGHM)
  allergy    the share of tool-result bytes that were error text (allergistGHM)
Hearing, digestion and allergy read the newest LAST transcripts; with none, each reads `-`. It changes nothing but
vitals.txt, and only with --record. It always exits 0: a vital sign is a number, not a verdict.
"""

from __future__ import annotations

import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import allergistGHM  # noqa: E402
import audiologistGHM  # noqa: E402
import gastroenterologistGHM  # noqa: E402
from acupuncturistGHM import common, git, load  # noqa: E402

LAST = 30
KEPT = "vitals.txt"
SIGNS = ("pulse", "weight", "hearing", "digestion", "allergy")


def vital_pct(part: float, whole: float) -> str:
    return f"{100 * part / whole:.0f}%" if whole else "-"


def take_vitals(repo: Path, last: int = LAST, paths: list[Path] | None = None) -> dict:
    """The vital signs of one workspace, as strings. `paths` replaces the transcripts (a test's own)."""
    repo = Path(repo).resolve()
    out, code = git(repo, "rev-list", "--count", "--since=24.hours", "HEAD")
    paths = allergistGHM.collect(repo, last) if paths is None else paths
    heard = audiologistGHM.acted_share(audiologistGHM.hearing(paths))
    ate = gastroenterologistGHM.digestion(paths)
    errs = allergistGHM.analyze(paths)
    return {"pulse": out if code == 0 and out.isdigit() else "-",
            "weight": f"{sum(load(repo).values()) / 1000:.1f}KB",
            "hearing": vital_pct(*heard),
            "digestion": vital_pct(ate["read_bytes"] - ate["waste"], ate["read_bytes"]),
            "allergy": vital_pct(errs["err_bytes"], errs["total"])}


def vitals_line(signs: dict, day: str) -> str:
    return day + "  " + "  ".join(f"{name}={signs[name]}" for name in SIGNS)


def signs_of(line: str) -> dict:
    return dict(part.split("=", 1) for part in line.split()[1:] if "=" in part)


def moved_since(now: dict, before: dict) -> str:
    """Each sign that moved since the last kept line: `weight 13.6KB->19.8KB`."""
    moved = [f"{name} {before[name]}->{now[name]}" for name in SIGNS if name in before and before[name] != now[name]]
    return "since last: " + (", ".join(moved) if moved else "no change")


def vitals_book(repo: Path) -> Path | None:
    folder = common(Path(repo).resolve())
    return folder / KEPT if folder else None


def selftest() -> int:
    """Signs from a planted repo and planted transcripts; a kept line is compared and appended."""
    import json
    import os
    import subprocess
    import tempfile
    cases = []
    # A gate may run this from inside a git hook, whose GIT_DIR and GIT_INDEX_FILE would point every git call here
    # at the real repository: the planted one must be the only one git sees.
    saved = {k: os.environ.pop(k) for k in [k for k in os.environ if k.startswith("GIT_")]}
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        root = Path(tmp)
        repo = root / "ws"
        repo.mkdir()
        (repo / "CLAUDE.md").write_text("x" * 2000, encoding="utf-8")
        for args in (["init", "-q"], ["add", "."], ["-c", "user.name=t", "-c", "user.email=t@t", "-c", "commit.gpgsign=false",
                                                    "-c", "core.hooksPath=/dev/null", "commit", "-qm", "one", "--no-verify"]):
            subprocess.run(["git", *args], cwd=repo, capture_output=True)
        rows = [json.dumps({"type": "attachment", "attachment": {"type": "hook_success", "hookEvent": "SessionStart",
                                                                 "content": "toolGHM: run `git status` now"}}),
                json.dumps({"type": "assistant", "message": {"content": [
                    {"type": "tool_use", "id": "r", "name": "Read", "input": {"file_path": "/w/a.md"}},
                    {"type": "tool_use", "id": "g", "name": "Bash", "input": {"command": "git status"}}]}}),
                json.dumps({"type": "user", "message": {"content": [
                    {"type": "tool_result", "tool_use_id": "r", "content": "a" * 300},
                    {"type": "tool_result", "tool_use_id": "g", "content": "e" * 100, "is_error": True}]}})]
        t = root / "s.jsonl"
        t.write_text("\n".join(rows) + "\n", encoding="utf-8")
        signs = take_vitals(repo, paths=[t])
        cases.append(("the pulse counts today's commits", signs["pulse"] == "1"))
        cases.append(("the weight is the start load", signs["weight"] == "2.0KB"))
        cases.append(("hearing counts an obeyed voice", signs["hearing"] == "100%"))
        cases.append(("digestion counts an unnamed read as waste", signs["digestion"] == "0%"))
        cases.append(("allergy is the error byte share", signs["allergy"] == "25%"))
        cases.append(("no transcripts read as -", take_vitals(repo, paths=[])["hearing"] == "-"))
        line = vitals_line(signs, "2026-12-14")
        cases.append(("a kept line reads back", signs_of(line) == signs))
        before = dict(signs, weight="1.0KB")
        cases.append(("a moved sign is named", moved_since(signs, before) == "since last: weight 1.0KB->2.0KB"))
        cases.append(("nothing moved says so", moved_since(signs, signs) == "since last: no change"))
        cases.append(("vitals are kept in the git folder", (vitals_book(repo) or Path()).parent.name == ".git"))
    os.environ.update(saved)
    problems = [label for label, held in cases if not held]
    for p in problems:
        print("  " + p, file=sys.stderr)
    print("NURSE " + ("FAILED" if problems else f"OK ({len(cases)} cases)"))
    return 1 if problems else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    if "--selftest" in sys.argv:
        sys.exit(selftest())
    argv = sys.argv[1:]
    last = LAST
    if "--last" in argv:
        i = argv.index("--last")
        try:
            last = int(argv[i + 1])
            del argv[i:i + 2]
        except (IndexError, ValueError):
            sys.exit("nurseGHM: --last needs a number")
    for folder in [Path(a) for a in argv if not a.startswith("--")]:
        book = vitals_book(folder)
        lines = book.read_text(encoding="utf-8").splitlines() if book and book.is_file() else []
        if "--history" in argv:
            print("\n".join(lines) if lines else f"nurseGHM: {folder}: no vitals kept yet (run with --record)")
            continue
        signs = take_vitals(folder, last)
        now = vitals_line(signs, time.strftime("%Y-%m-%d"))
        print(now)
        print(moved_since(signs, signs_of(lines[-1])) if lines else "since last: nothing kept yet")
        if "--record" in argv and book:
            with book.open("a", encoding="utf-8") as f:
                f.write(now + "\n")
    sys.exit(0)
