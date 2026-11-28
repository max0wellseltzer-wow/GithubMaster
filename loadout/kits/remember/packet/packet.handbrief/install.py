"""packet.state, laid out as ops-lean's handbrief and held under 600 tokens by code: what a /clear gives back.

    python <GithubMaster>/loadout/kits/remember/packet/packet.handbrief/install.py <repo>
    python install.py --selftest

Goes on top of packet.state and refuses without it. It adds one value to the repo's settings (env GHM_PACKET=brief)
and brings packet.state's script up to date; packet.state's own hook then writes the packet in six parts: L0,
Now, Changed, Open, Files, Do not redo. No hook is added and none is taken away. Each part has a byte
allowance, 1,470 bytes together (600 tokens at 2.45 bytes a token), so a long task text cannot push out the last
part. "Do not redo" lists the commits made since the session began, worded "closed, never do again" (Max's
fresh-reader test: those two words read right 14 of 14).
Why: a resuming session that is told what is finished does not do it again, and a packet with a fixed size has a
fixed price at every resume.
Cost every session: nothing more than packet.state (one git call set at each reply's end, plus one `git log`);
at most 1,470 bytes into the context where packet.state gives up to 2,000, and only when it gives a packet.
Quality floor: on the resume task (read-task/wide-resume-exam.toml), right as often as with packet.state alone,
three runs a side. Kill test: session 2 costs more than with packet.state alone. Measured: not measured on the
bench. Not counted with the real token counter: the 600 is bytes divided by 2.45. Safe to run again.
"""

import json
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
G = next(p for p in HERE.parents if p.name == "loadout")   # loadout/, at any depth
sys.path.insert(0, str(G))
import settings_merge  # noqa: E402

SCRIPT = HERE.parent / "packet.state" / "state_packet.py"


def install(repo: Path) -> None:
    repo = Path(repo).resolve()
    wired = repo / ".claude" / "settings.json"
    if not (wired.is_file() and "state_packet.py" in wired.read_text(encoding="utf-8")):
        raise SystemExit("REFUSED: packet.handbrief needs packet.state installed first. Nothing was written.")
    shutil.copyfile(SCRIPT, repo / ".claude" / "hooks" / "state_packet.py")
    settings_merge.env(repo, {"GHM_PACKET": "brief"}, replace=True)


def selftest() -> int:
    import subprocess
    import tempfile
    bad, repo = [], Path(tempfile.mkdtemp())
    try:
        install(repo)
        bad.append("it went on a repo that has no packet.state")
    except SystemExit:
        pass
    bad += ["its refusal wrote something"] * any(repo.iterdir())
    subprocess.run([sys.executable, "-B", str(SCRIPT.parent / "install.py"), str(repo)], capture_output=True, check=True)
    before = json.loads((repo / ".claude" / "settings.json").read_text(encoding="utf-8"))
    install(repo)
    install(repo)
    after = json.loads((repo / ".claude" / "settings.json").read_text(encoding="utf-8"))
    bad += ["a hook was added, changed or dropped"] * (after["hooks"] != before["hooks"])
    bad += ["the brief layout is not switched on"] * (after.get("env", {}).get("GHM_PACKET") != "brief")
    subprocess.run(["git", "init", "-q"], cwd=repo, capture_output=True)
    hook = [sys.executable, "-S", "-B", str(repo / ".claude/hooks/state_packet.py")]
    told = json.dumps({"hook_event_name": "Stop", "cwd": str(repo)})
    for value, head in (("brief", "# Handbrief"), ("", "# State packet")):      # the one script, both layouts
        subprocess.run(hook, input=told, text=True, cwd=repo, env={"GHM_PACKET": value, "PATH": __import__("os").environ["PATH"]})
        found = subprocess.run(hook[:1] + [hook[-1], "now", str(repo)], capture_output=True, text=True).stdout
        packet = next(iter(repo.glob(".git/ghm-packet.md")), None)
        bad += [f"GHM_PACKET={value!r} did not write a packet that starts {head!r}"] * (
            packet is None or not packet.read_text(encoding="utf-8").startswith(head) or not found)
    for item in bad:
        print("  " + item)
    print("PACKET HANDBRIEF FAILED" if bad else "PACKET HANDBRIEF OK (refuses alone; on packet.state: no hook changed, the brief layout on)")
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
    print("packet.handbrief installed")
