"""graphify.base, plus one graph across repos: a session is told when another repo already has what it is about to build.

    python "<GithubMaster>/loadout/kits/find/graphify/graphify.base+repos/install.py" <repo> [--repo <path> ...]
    python install.py --selftest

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
                                              f"# {settings_merge.owner()} adds a line; a stack adds one with --repo. Sessions cannot edit this file."], repo=repo)
    settings_merge.append_lines(repo / FILE, [Path(other).resolve().as_posix() for other in others], repo=repo)
    settings_merge.append_lines(repo / "config" / "do-not-edit.txt", [FILE], repo=repo)
    settings_merge.allow_new(repo, [FILE], "graphify.base+repos")
    settings_merge.merge(repo, {
        "SessionStart": [{"hooks": [{"type": "command", "command": HOOK + " --start"}]}],
        "PreToolUse": [{"matcher": "Write", "hooks": [{"type": "command", "command": HOOK}]}],
    }, [f"Edit({FILE})", f"Write({FILE})"])



def selftest() -> int:
    """Installed into a throwaway git repo: refused with nothing written without graphify.base; with it,
    graph_repos.py and its two hooks, config/repos.txt naming the other repo and protected, a second install
    changes nothing."""
    import json
    import subprocess
    import tempfile

    bad = []
    tree = lambda repo: {p.relative_to(repo).as_posix(): p.read_bytes() for p in repo.rglob("*")
                         if p.is_file() and ".git" not in p.relative_to(repo).parts}
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        repo = Path(tmp) / "repo"
        subprocess.run(["git", "init", "-q", str(repo)], check=True)
        try:
            install(repo, [])
            bad.append("installed without graphify.base")
        except SystemExit as refusal:
            bad += ["the refusal does not name graphify.base"] * ("graphify.base" not in str(refusal))
        bad += ["a refused install wrote files"] * bool(tree(repo))
        (repo / ".claude" / "hooks").mkdir(parents=True)
        (repo / ".claude" / "hooks" / "graph_fresh.py").write_text("# graphify.base's\n", encoding="utf-8")
        other = Path(tmp) / "other"
        install(repo, [other])
        copied = repo / ".claude" / "hooks" / "graph_repos.py"
        bad += ["graph_repos.py was not copied"] * (not copied.is_file() or copied.read_bytes() != (HERE / "graph_repos.py").read_bytes())
        bad += ["config/repos.txt does not name the other repo"] * (other.resolve().as_posix() not in (repo / FILE).read_text(encoding="utf-8").splitlines())
        bad += ["config/repos.txt is not in config/do-not-edit.txt"] * (FILE not in (repo / "config/do-not-edit.txt").read_text(encoding="utf-8").splitlines())
        settings = json.loads((repo / ".claude/settings.json").read_text(encoding="utf-8"))
        bad += ["sessions may edit config/repos.txt"] * (f"Write({FILE})" not in settings.get("permissions", {}).get("deny", []))
        bad += ["the --start hook is missing"] * (HOOK + " --start" not in [h["command"] for g in settings["hooks"].get("SessionStart", []) for h in g["hooks"]])
        bad += ["the Write hook is missing"] * (HOOK not in [h["command"] for g in settings["hooks"].get("PreToolUse", []) if g.get("matcher") == "Write" for h in g["hooks"]])
        before = tree(repo)
        install(repo, [other])
        bad += ["a second install changed the workspace"] * (tree(repo) != before)
        home = {**__import__("os").environ, "HOME": tmp, "USERPROFILE": tmp}       # the merged graph lives under home
        hook = lambda *flag, event=None: subprocess.run([sys.executable, "-S", "-B", str(copied), *flag], env=home,
                                                        input=json.dumps(event or {}), capture_output=True, text=True,
                                                        encoding="utf-8").stdout
        bad += ["--start does not say the other repo was left out"] * ("other (it has no graph)" not in hook("--start"))
        write = {"tool_name": "Write", "tool_input": {"file_path": str(repo / "new.py"), "content": "def load_all():\n    pass\n"}}
        bad += ["a Write with no merged graph was answered"] * bool(hook(event=write).strip())
        import importlib.util                                                   # where the hook keeps it, under home
        spec = importlib.util.spec_from_file_location("graph_repos", Path(__file__).parent / "graph_repos.py")
        graph_repos = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(graph_repos)
        merged = Path(tmp) / ".graphify" / "merged" / graph_repos.merged_for(repo.resolve()).name
        merged.parent.mkdir(parents=True)
        merged.write_text(json.dumps({"nodes": [{"label": "load_all()", "file_type": "code", "repo": "other",
                                                 "source_file": "src/loader.py"}]}), encoding="utf-8")
        bad += ["a Write defining what another repo defines was not named"] * ("`load_all` is in other/src/loader.py" not in hook(event=write))
    for item in bad:
        print("  " + item)
    print("GRAPHIFY.BASE+REPOS FAILED" if bad else "GRAPHIFY.BASE+REPOS OK")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:] == ["--selftest"]:
        sys.exit(selftest())
    ap = argparse.ArgumentParser()
    ap.add_argument("repo", type=Path)
    ap.add_argument("--repo", dest="others", action="append", default=[], help="another repo whose code this one must know about")
    a = ap.parse_args()
    install(a.repo, a.others)
    print("graphify.base+repos installed")
