"""graphify.base, plus one graph across repos: a session is told when another repo already has what it is about to build.

    python "<GithubMaster>/loadout/kits/find/graphify/graphify.base+repos/install.py" <repo> [--repo <path> ...]

Needs graphify.base installed first (this repo's own graph, kept fresh). --repo adds another repo to
config/repos.txt; each must have its own graph (graphify.base there too). graph_repos.py merges them into
one file under ~/.graphify/merged/, outside every repo, again whenever one of the graphs is newer, tells
every session how to ask it, and names, when a new code file is written, what another repo already
defines. Sessions cannot edit the list. Merging existing repos into one starts here: this is the piece that
shows what two repos both hold.
"""

import argparse
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
G = next(p for p in HERE.parents if p.name == "loadout")   # loadout/, at any depth
sys.path.insert(0, str(G))
import settings_merge  # noqa: E402

FILE = "config/repos.txt"
HOOK = 'python -S -B "$CLAUDE_PROJECT_DIR/.claude/hooks/graph_repos.py"'


def install(repo: Path, others: list) -> None:
    repo = Path(repo).resolve()
    if not (repo / ".claude" / "hooks" / "graph_fresh.py").is_file():
        raise SystemExit("REFUSED: graphify.base+repos needs graphify.base installed first.")
    shutil.copyfile(HERE / "graph_repos.py", repo / ".claude" / "hooks" / "graph_repos.py")
    settings_merge.append_lines(repo / FILE, ["# One repo path per line. Their graphs and this repo's are kept as one.",
                                              f"# {settings_merge.owner()} adds a line; a stack adds one with --repo. Sessions cannot edit this file."])
    settings_merge.append_lines(repo / FILE, [Path(other).resolve().as_posix() for other in others])
    settings_merge.append_lines(repo / "config" / "do-not-edit.txt", [FILE])
    settings_merge.allow_new(repo, [FILE], "graphify.base+repos")
    settings_merge.merge(repo, {
        "SessionStart": [{"hooks": [{"type": "command", "command": HOOK + " --start"}]}],
        "PreToolUse": [{"matcher": "Write", "hooks": [{"type": "command", "command": HOOK}]}],
    }, [f"Edit({FILE})", f"Write({FILE})"])


def selftest() -> int:
    """Refused without graphify.base; with it, the script, the list, the do-not-edit line and both hooks, once however often run."""
    import json
    import tempfile
    bad, repo = [], Path(tempfile.mkdtemp())
    try:
        install(repo, [])
        bad.append("installed without graphify.base")
    except SystemExit as stop:
        bad += ["the refusal does not name graphify.base"] * ("needs graphify.base" not in str(stop))
    bad += ["the refusal wrote something"] * any(repo.iterdir())
    (repo / ".claude" / "hooks").mkdir(parents=True)
    (repo / ".claude" / "hooks" / "graph_fresh.py").write_text("", encoding="utf-8")
    other = Path(tempfile.mkdtemp())
    install(repo, [str(other)])
    install(repo, [str(other)])
    bad += ["graph_repos.py was not copied"] * (not (repo / ".claude" / "hooks" / "graph_repos.py").is_file())
    listed = (repo / FILE).read_text(encoding="utf-8").splitlines()
    bad += [f"the other repo is not listed once: {listed}"] * (listed.count(other.resolve().as_posix()) != 1)
    bad += ["config/repos.txt is not in do-not-edit.txt once"] * ((repo / "config" / "do-not-edit.txt").read_text(encoding="utf-8").splitlines().count(FILE) != 1)
    hooks = json.loads((repo / ".claude" / "settings.json").read_text(encoding="utf-8"))
    bad += ["the SessionStart hook is not wired once"] * (sum("graph_repos.py" in h["command"] and "--start" in h["command"]
                                                              for e in hooks["hooks"].get("SessionStart", []) for h in e["hooks"]) != 1)
    bad += ["the Write hook is not wired once"] * (sum("graph_repos.py" in h["command"] and "--start" not in h["command"]
                                                       for e in hooks["hooks"].get("PreToolUse", []) if e.get("matcher") == "Write" for h in e["hooks"]) != 1)
    bad += ["sessions are not denied Edit and Write on the list"] * any(
        rule not in hooks.get("permissions", {}).get("deny", []) for rule in (f"Edit({FILE})", f"Write({FILE})"))
    for item in bad:
        print("  " + item)
    print("GRAPHIFY BASE+REPOS FAILED" if bad else "GRAPHIFY BASE+REPOS OK")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    ap = argparse.ArgumentParser()
    ap.add_argument("repo", type=Path)
    ap.add_argument("--repo", dest="others", action="append", default=[], help="another repo whose code this one must know about")
    a = ap.parse_args()
    install(a.repo, a.others)
    print("graphify.base+repos installed")
