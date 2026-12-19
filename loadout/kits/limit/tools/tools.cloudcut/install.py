"""Deny the four tools a cloud session loads that a coding job never calls: 8,473 characters of tool text at every start.

    python <GithubMaster>/loadout/kits/limit/tools/tools.cloudcut/install.py <repo> [--keep <Tool> ...]
    python install.py --selftest

Denied: SendUserFile (3,288 characters of definition), ReadNotifications (2,140), ListAgents (2,020) and
ShowOnboardingRolePicker (1,025): sizes from a start request captured by a logging proxy (ticket 22 wave 8,
2026-11-29). A denied tool is not sent to the model at all.
Why (ticket 22 wave 9, 2026-12-03/04; workshop/bench/jobs/tally: one real 8-message job as one chat, haiku, run i
of each arm in the same round, 4 v 4, all 12/12 on the hidden tests): GithubMaster as it is $0.0183 a job (median);
with these four denied $0.0140, -21% paired (each pair -9% to -27%). Fewer model calls too (message 6: 3 calls,
not 6). The same with a 3-line custom output style on top was -7% with pairs from -27% to +26%: not kept.
What it costs: a session cannot send the owner a file card (SendUserFile), read PR or session notices
(ReadNotifications: a cloud session that watches a pull request needs it) or list other sessions to message
(ListAgents; SendMessage itself stays). A repo that needs one keeps it: --keep ReadNotifications writes it to
config/tools-kept.txt (the list tools.lean reads too), and no later run puts its rule back.
Stacks on tools.lean and tools.noskill (each denies other tools). Safe to run again.
"""

import json
import sys
from pathlib import Path

G = next(p for p in Path(__file__).resolve().parents if p.name == "loadout")   # loadout/, at any depth
sys.path.insert(0, str(G))
import settings_merge  # noqa: E402

LEAN = settings_merge.piece(G / "kits" / "limit" / "tools" / "tools.lean" / "install.py")
OFF = ["SendUserFile", "ReadNotifications", "ListAgents", "ShowOnboardingRolePicker"]


def install(repo: Path, keep: tuple = ()) -> list:
    """tools.lean's install with this list: deny OFF less config/tools-kept.txt; returns the kept ones of OFF."""
    return sorted(set(LEAN.install(repo, keep, OFF)) & set(OFF))


def selftest() -> int:
    import tempfile
    repo = Path(tempfile.mkdtemp())
    (repo / ".claude").mkdir()
    (repo / ".claude" / "settings.json").write_text(json.dumps({"permissions": {"deny": ["Bash(rm -rf*)"]}}))
    install(repo)
    install(repo)
    deny = lambda: json.loads((repo / ".claude" / "settings.json").read_text(encoding="utf-8"))["permissions"]["deny"]  # noqa: E731
    bad = ["the repo's own rule was lost"] * ("Bash(rm -rf*)" not in deny())
    bad += ["a tool is not denied exactly once"] * any(deny().count(name) != 1 for name in OFF)
    install(repo, keep=("ReadNotifications",))
    install(repo)
    bad += ["a kept tool is still denied, or came back"] * ("ReadNotifications" in deny())
    bad += ["keeping one let another back"] * (set(OFF) - {"ReadNotifications"} - set(deny()) != set())
    bad += settings_merge.unmade_repo(Path(__file__))    # no repo, a flag or no folder: refused, nothing written
    for item in bad:
        print("  " + item)
    print("TOOLS CLOUDCUT FAILED" if bad else f"TOOLS CLOUDCUT OK ({len(OFF)} tools out)")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    kept = install(settings_merge.repo_arg(sys.argv[1:], __doc__, flags=("--keep",)), tuple(arg for arg in sys.argv[2:] if arg != "--keep"))
    print("tools.cloudcut installed" + (f" (kept: {', '.join(kept)})" if kept else ""))
