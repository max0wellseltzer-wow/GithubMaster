"""Check packet.state's packet against its sources before a new session trusts it: a line its source does not give again is refused.

    python <GithubMaster>/loadout/kits/remember/packet/packet.receipts/install.py <repo>
    python install.py --selftest

Goes on top of packet.state and refuses without it: packet_receipts.py runs state_packet.py's own maker again.
Copies it to .claude/hooks/ and adds it as a Stop hook (notes the transcript the packet is made from) and a
SessionStart hook (whenever packet.state gives the packet: every saved line is made again from git and that transcript and compared whole;
a line that differs is refused, with the source that shows the truth). Either layout, packet.handbrief's included.
Why: a packet in the git folder can be edited by anyone, or be stale when the tree moved after it was written; a
receipt that is a command run again catches a turned meaning, where a receipt matched by its words does not
(small experiment 12: receipt-cage's checker marked a false claim QUOTED because its words were all in the log).
Cost every session: one script run at a start, 0.026 s here; about 100 bytes into the context when every line
stands (98 bytes on the real packet below). Nothing when no packet was saved.
Quality floor: 10 of 10 planted false lines refused. Kill test: one passes.
Seen on real data, 2026-11-24: this worktree and this session's own transcript (a 1,007,960-byte snapshot): both
layouts made, 0 of 6 and 0 of 7 true lines refused; in each layout 10 planted false lines, one a copy (an older
commit, another branch, a swapped pair of words, a number, a diff that is not there, a status flipped, a count, a
file renamed, a commit that is not this session's or a reply changed, a line no code writes): 10 of 10 refused,
each alone. After a compaction the transcript's lines are checked too (state_packet skips the summary): on the 10
real transcripts here with a /compact, packets made at the Stop before it in both layouts and checked against the
transcript as it stood at the next start, 0 of 130 true lines refused and 20 of 20 planted task lines refused (the
maker before it skipped the summary refused 20 true lines). What it cannot see: a line packet.state itself got wrong
is made again just as wrong. Not measured on the bench. Safe to run again.
Fixed after a check, 2026-11-24: the header line was not compared and lines were checked as a set, so an order
added to line 1, a true line copied twice or the lines reversed all passed. Now the header (all but its time), the
order and the count are checked: on this worktree and a real 3,217,993-byte transcript, 0 of 7 (brief) and 0 of 8
(packet) true lines refused; an edited header, a copied line and a dropped line each refused 1, reversed lines 10
and 12. Install now also installs packet.state again, so a state_packet.py from before brief existed is replaced
(beside one, the hook used to exit 1 at every Stop; now it says so and exits 0). The receipt note is still written at
every Stop, packet or not: Stop hooks run side by side, so the packet may not exist yet when it is written.
"""

import os
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
G = next(p for p in HERE.parents if p.name == "loadout")   # loadout/, at any depth
sys.path.insert(0, str(G))
import settings_merge  # noqa: E402

HOOK = 'python -S -B "$CLAUDE_PROJECT_DIR/.claude/hooks/packet_receipts.py"'


def install(repo: Path) -> None:
    repo = Path(repo).resolve()
    hooks = repo / ".claude" / "hooks"
    if not (hooks / "state_packet.py").is_file():
        raise SystemExit("REFUSED: packet.receipts needs packet.state installed first. Nothing was written.")
    settings_merge.piece(HERE.parent / "packet.state" / "install.py").install(repo)   # its maker, as new as this check
    shutil.copyfile(HERE / "packet_receipts.py", hooks / "packet_receipts.py")
    hook = [{"type": "command", "command": HOOK}]
    settings_merge.merge(repo, {event: [{"hooks": hook}] for event in ("Stop", "SessionEnd", "SessionStart")})


def selftest() -> int:
    # a hook's CLAUDE_PROJECT_DIR (the Stop gate runs this from one) points the hooks below at the real repo, not
    # the test folder: every session was sent back by the gate for it (2026-11-25)
    os.environ.pop("CLAUDE_PROJECT_DIR", None)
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
    (repo / ".claude" / "hooks" / "state_packet.py").write_text("def packet(repo, path=None):\n    return ''\n", encoding="utf-8")
    shutil.copyfile(HERE / "packet_receipts.py", repo / ".claude" / "hooks" / "packet_receipts.py")
    old = subprocess.run([sys.executable, "-S", "-B", str(repo / ".claude" / "hooks" / "packet_receipts.py")],
                         input='{"hook_event_name": "Stop"}', text=True, capture_output=True, cwd=repo)
    bad += [f"beside an old state_packet.py the hook exits {old.returncode}"] * bool(old.returncode)
    install(repo)                                               # a state_packet.py from before brief existed
    install(repo)
    bad += ["install left an old state_packet.py beside the check"] * (
        (repo / ".claude" / "hooks" / "state_packet.py").read_bytes() != (HERE.parent / "packet.state" / "state_packet.py").read_bytes())
    hooks = json.loads((repo / ".claude" / "settings.json").read_text(encoding="utf-8"))["hooks"]
    for event in ("Stop", "SessionEnd", "SessionStart"):
        commands = [h["command"] for group in hooks[event] for h in group["hooks"]]
        bad += [f"{event}: the check's hook is not there once, beside packet.state's"] * (
            commands.count(HOOK) != 1 or not any("state_packet.py" in c for c in commands))
    script = [sys.executable, "-S", "-B", str(repo / ".claude" / "hooks" / "packet_receipts.py")]
    bad += ["the hook script's own test fails"] * subprocess.run(script + ["--selftest"], capture_output=True).returncode
    packet = [sys.executable, "-S", "-B", str(repo / ".claude" / "hooks" / "state_packet.py")]
    stop = json.dumps({"hook_event_name": "Stop", "cwd": str(repo)})
    # Claude Code sets CLAUDE_PROJECT_DIR to the workspace. Run inside a session's gate, the hooks would otherwise
    # inherit that session's own folder and look for the packet there (2026-11-25: failed only at the gate).
    env = dict(os.environ, CLAUDE_PROJECT_DIR=str(repo))
    for hook in (packet, script):                                # both Stop hooks, as a reply's end runs them
        subprocess.run(hook, input=stop, text=True, cwd=repo, env=env)
    start = subprocess.run(script, input=json.dumps({"hook_event_name": "SessionStart", "cwd": str(repo), "source": "clear"}),
                           text=True, capture_output=True, cwd=repo, env=env).stdout
    bad += [f"a packet just written did not stand: {start[:200]}"] * ("match" not in start)
    for item in bad:
        print("  " + item)
    print("PACKET RECEIPTS INSTALL FAILED" if bad else "PACKET RECEIPTS INSTALL OK (refuses alone; a packet its hooks just wrote stands)")
    return 1 if bad else 0


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("repo", nargs="?", type=Path)
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        sys.exit(selftest())
    if a.repo is None:
        ap.error("a repo is required (or --selftest)")
    install(a.repo)
    print("packet.receipts installed")
