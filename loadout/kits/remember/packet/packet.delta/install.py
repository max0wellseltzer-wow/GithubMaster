"""Handoffs as a chain of deltas: one block a commit range, appended by code, the last one given at a session start.

    python <GithubMaster>/loadout/kits/remember/packet/packet.delta/install.py <repo> [--backfill]
    python install.py --selftest

Goes on top of packet.state and refuses without it: delta_chain.py imports state_packet.py's own readers of git and
the transcript. Copies delta_chain.py to .claude/hooks/ and adds it as a Stop hook (appends a block when HEAD moved:
the range, the task as the owner last typed it, the commits, every file changed) and a SessionStart hook (not on a
resume: the last block, cut to 900 bytes, and the command that finds older ones). --backfill seeds the chain from
the repo's history, one block a first-parent commit, and only when there is no chain yet (delta_chain.py backfill too). The chain is in the git folder, never in the tree.
Why: packet.state's packet is rewritten at every reply, so what an older session did is gone from it; the chain
keeps every range at the price of the last one (datepacket, ticket 18).
Cost every session: at most 1,030 bytes at a start (900 of the last block, the header and the find line; 1,025
on this repo's largest block, 10,809 bytes); two or three git calls at each reply's end.
Quality floor: a question about an old delta is answered from the chain. Kill test: it is not.
Seen on real data, 2026-11-24, this repo (master at fdd4c4c): --backfill wrote 68 blocks, 61,781 bytes; the last
block is 10,809 bytes, so 900 of it are given. For every file under loadout/ that git says was added on the
first-parent line (187 files), `find <path>`'s oldest hit is the range git names: 187 of 187. Live, haiku, each a
fresh session given only the start text and leave to run find, asked which range first added a file drawn at random
(seed 19): 5 of 5 right ($0.029), and 5 of 5 again with the files drawn only from blocks older than the last
($0.033). The answers are graded by git, not by the chain. Not measured on the bench. Safe to run again.
Fixed after a check, 2026-11-24: in a repo with no commit from before the session, the first block held only the
last commit (now every commit up to HEAD, and every file they touched); with no transcript, the first reply's end
wrote a block though HEAD had not moved (now it notes where HEAD stands, and the next move starts there); the
backfill command wrote over a live chain (now it writes only when there is none). On this repo at e6348de,
--backfill wrote 81 blocks, 69,746 bytes, run again 0, and leaves no __pycache__ in .claude/hooks.
"""

import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
G = next(p for p in HERE.parents if p.name == "loadout")   # loadout/, at any depth
sys.path.insert(0, str(G))
import settings_merge  # noqa: E402

HOOK = 'python -S -B "$CLAUDE_PROJECT_DIR/.claude/hooks/delta_chain.py"'


def install(repo: Path, seed: bool = False) -> None:
    repo = Path(repo).resolve()
    hooks = repo / ".claude" / "hooks"
    if not (hooks / "state_packet.py").is_file():
        raise SystemExit("REFUSED: packet.delta needs packet.state installed first. Nothing was written.")
    shutil.copyfile(HERE / "delta_chain.py", hooks / "delta_chain.py")
    hook = [{"type": "command", "command": HOOK}]
    settings_merge.merge(repo, {"Stop": [{"hooks": hook}], "SessionStart": [{"hooks": hook}]})
    if seed:
        sys.path.insert(0, str(hooks))
        sys.dont_write_bytecode = True                           # no __pycache__ left in the repo's hooks
        import delta_chain
        delta_chain.backfill(repo)                               # never over a chain that is there


def selftest() -> int:
    import json
    import subprocess
    import tempfile
    bad, repo = [], Path(tempfile.mkdtemp())
    try:
        install(repo)
        bad.append("it went on a repo that has no packet.state")
    except SystemExit:
        pass
    bad += ["its refusal wrote something"] * any(repo.iterdir())
    subprocess.run(["git", "init", "-q"], cwd=repo, capture_output=True)
    settings_merge.piece(HERE.parent / "packet.state" / "install.py").install(repo)
    install(repo)
    install(repo)
    hooks = json.loads((repo / ".claude" / "settings.json").read_text(encoding="utf-8"))["hooks"]
    for event in ("Stop", "SessionStart"):
        commands = [h["command"] for group in hooks[event] for h in group["hooks"]]
        bad += [f"{event}: the chain's hook is not there once, beside packet.state's"] * (
            commands.count(HOOK) != 1 or not any("state_packet.py" in c for c in commands))
    bad += ["the hook script's own test fails"] * subprocess.run(
        [sys.executable, "-B", str(repo / ".claude" / "hooks" / "delta_chain.py"), "--selftest"], capture_output=True).returncode
    for item in bad:
        print("  " + item)
    print("PACKET DELTA FAILED" if bad else "PACKET DELTA OK (refuses alone; beside packet.state's hooks, once)")
    return 1 if bad else 0


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("repo", nargs="?", type=Path)
    ap.add_argument("--backfill", action="store_true", help="seed the chain from git, one block a first-parent commit")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        sys.exit(selftest())
    if a.repo is None:
        ap.error("a repo is required (or --selftest)")
    install(a.repo, a.backfill)
    print("packet.delta installed")
