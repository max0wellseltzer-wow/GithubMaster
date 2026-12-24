"""Past a mark of context, tell the owner in one line to /clear: the handbrief is written and comes back, no summary paid.

    python <GithubMaster>/loadout/kits/remember/compact/compact.seal/install.py <repo> [--at <tokens>]
    python install.py --selftest

Goes on top of packet.handbrief and refuses without it (packet.state writes the handbrief at every reply's end and
gives it back after a /clear). Installs budget.bill (bill.py reads the sizes), copies compact_seal.py and budget.cap's
budget_cap.py (its once-a-session file; not wired) to .claude/hooks/, adds a Stop hook, and sets GHM_SEAL_AT.
The mark is --at, or else autoCompactWindow in the repo's .claude/settings.json (only that file) less 50,000: compact.window saw compaction fire 28,920 under
its window (271,080 at 300,000) and small experiment 22 saw one turn add up to 18,042, so the line comes before the
compaction would. With neither it refuses: no mark is made up. It speaks once a session (compact_seal.py).
Why: a compaction rereads the whole context to write a summary that loses what was read early; a /clear pays nothing,
and what the handbrief does not hold is read again from the files it names.
Cost every session: one Stop hook run (bill.py reads the transcript: 0.039 s on a real 3,217,993-byte one); one line to the owner, once, past the mark;
nothing into the model's context.
Quality floor: long task, recall of early facts not below compaction. Kill test: billed total not lower.
Seen on real data, 2026-11-24, with compact.probe (one haiku reading of 20 real files of this repo, 66,877 to
67,347 tokens, a code planted in each): asked from memory, compaction recalled 5 of 20 (the last 5 read, so 0 of
the first 15), compaction with compact.base the same 5, the /clear with packet.handbrief installed 0 of 20 (that arm
was given packet.state's packet, not the handbrief: compact.probe's ended() then dropped GHM_PACKET=brief; fixed
there, not measured again): early facts, 0 of 15 both ways, so not below. With the ask allowed to read the files again: both 20 of 20; after the reading, the
compaction cost $0.0603 (the summary $0.0222, the ask $0.0380), that /clear $0.0136; billed totals with the reading
($0.0139) $0.0742 against $0.0275. One run an arm, a short task, haiku: not the long task three runs a side the card
asks, so floor and kill test are not settled. Replayed reply by reply on this work's own orchestrator transcript
(259,983 tokens at most when read): with the mark at 250,000 it speaks once, at 252,341; at 200,000, once, at
227,201 (the first reply's end past the mark). Live, haiku, once: a Stop hook's systemMessage was not seen by the
model on the next turn (asked to quote it: "NONE"). Not measured on the bench. Safe to run again.
"""

import json
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
G = next(p for p in HERE.parents if p.name == "loadout")   # loadout/, at any depth
sys.path.insert(0, str(G))
import settings_merge  # noqa: E402

HOOK = 'python -S -B "$CLAUDE_PROJECT_DIR/.claude/hooks/compact_seal.py"'
BEFORE = 50_000                                                  # 28,920 seen + 18,042 one turn, rounded up


def install(repo: Path, at: int = 0) -> int:
    repo = settings_merge.repo_folder(Path(repo).resolve())
    wired = repo / ".claude" / "settings.json"
    settings = json.loads(wired.read_text(encoding="utf-8-sig")) if wired.is_file() else {}
    if settings.get("env", {}).get("GHM_PACKET") != "brief":
        raise SystemExit("REFUSED: compact.seal needs packet.handbrief installed first. Nothing was written.")
    at = at or max(0, int(settings.get("autoCompactWindow") or 0) - BEFORE)
    if at <= 0:
        raise SystemExit("REFUSED: no mark. Give --at <tokens>, or set autoCompactWindow in .claude/settings.json. Nothing was written.")
    settings_merge.piece(settings_merge.find_piece("budget.bill") / "install.py").install(repo)
    shutil.copyfile(settings_merge.find_piece("budget.cap") / "budget_cap.py", repo / ".claude" / "hooks" / "budget_cap.py")
    shutil.copyfile(HERE / "compact_seal.py", repo / ".claude" / "hooks" / "compact_seal.py")
    settings_merge.merge(repo, {"Stop": [{"hooks": [{"type": "command", "command": HOOK}]}]})
    settings_merge.env(repo, {"GHM_SEAL_AT": str(at)}, replace=True)
    return at


def selftest() -> int:
    import subprocess
    import tempfile
    bad, repo = [], Path(tempfile.mkdtemp())
    try:
        install(repo, 100_000)
        bad.append("it went on a repo that has no packet.handbrief")
    except SystemExit:
        pass
    bad += ["its refusal wrote something"] * any(repo.iterdir())
    for name in ("packet.state", "packet.handbrief"):
        settings_merge.piece(settings_merge.find_piece(name) / "install.py").install(repo)
    try:
        install(repo)
        bad.append("it made up a mark")
    except SystemExit:
        pass
    settings = json.loads((repo / ".claude" / "settings.json").read_text(encoding="utf-8"))
    settings_merge.save(repo / ".claude" / "settings.json", {**settings, "autoCompactWindow": 300_000})
    bad += ["the mark is not the window less 50,000"] * (install(repo) != 250_000)
    install(repo, 180_000)
    after = json.loads((repo / ".claude" / "settings.json").read_text(encoding="utf-8"))
    commands = [h["command"] for group in after["hooks"]["Stop"] for h in group["hooks"]]
    bad += ["the hook is not there once, beside packet.state's"] * (commands.count(HOOK) != 1 or len(commands) != 2)
    bad += ["--at did not set the mark"] * (after["env"].get("GHM_SEAL_AT") != "180000")
    for name in ("bill.py", "budget_cap.py"):
        bad += [f"{name} is not beside the hook"] * (not (repo / ".claude" / "hooks" / name).is_file())
    bad += ["the hook script's own test fails"] * subprocess.run(
        [sys.executable, "-S", "-B", str(repo / ".claude" / "hooks" / "compact_seal.py"), "--selftest"], capture_output=True).returncode
    for item in bad:
        print("  " + item)
    print("COMPACT SEAL INSTALL FAILED" if bad else "COMPACT SEAL INSTALL OK (refuses alone and with no mark; window less 50,000; --at)")
    return 1 if bad else 0


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("repo", nargs="?", type=Path)
    ap.add_argument("--at", type=int, default=0, help="tokens of context past which the line is said")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        sys.exit(selftest())
    if a.repo is None:
        ap.error("a repo is required (or --selftest)")
    print(f"compact.seal installed (the line past {install(a.repo, a.at):,} tokens)")
