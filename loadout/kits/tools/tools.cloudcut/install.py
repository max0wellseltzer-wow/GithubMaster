"""Deny the four tools a cloud session loads that a coding job never calls: 8,473 characters of tool text at every start.

    python <GithubMaster>/loadout/kits/tools/tools.cloudcut/install.py <repo> [--keep <Tool> ...]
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

G = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(G))
import settings_merge  # noqa: E402

OFF = ["SendUserFile", "ReadNotifications", "ListAgents", "ShowOnboardingRolePicker"]
KEPT = "config/tools-kept.txt"


def install(repo: Path, keep: tuple = ()) -> list:
    repo = Path(repo).resolve()
    listed = repo / KEPT
    kept = set(listed.read_text(encoding="utf-8").split()) if listed.is_file() else set()
    if set(keep) - kept:
        kept |= set(keep)
        listed.parent.mkdir(parents=True, exist_ok=True)
        listed.write_text("".join(name + "\n" for name in sorted(kept)), encoding="utf-8")
    settings_merge.merge(repo, deny=[name for name in OFF if name not in kept])
    target = repo / ".claude" / "settings.json"
    settings = json.loads(target.read_text(encoding="utf-8-sig"))
    rules = settings.get("permissions", {}).get("deny", [])
    if kept & set(rules) & set(OFF):
        settings["permissions"]["deny"] = [rule for rule in rules if rule not in kept or rule not in OFF]
        settings_merge.save(target, settings)
    return sorted(kept & set(OFF))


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
    for item in bad:
        print("  " + item)
    print("TOOLS CLOUDCUT FAILED" if bad else f"TOOLS CLOUDCUT OK ({len(OFF)} tools out)")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    kept = install(Path(sys.argv[1]), tuple(arg for arg in sys.argv[2:] if arg != "--keep"))
    print("tools.cloudcut installed" + (f" (kept: {', '.join(kept)})" if kept else ""))
