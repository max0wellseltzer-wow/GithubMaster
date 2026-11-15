"""Give a repo the standard tool setup: Obsidian vault settings + note templates, graphify (code graph, git hooks,
MCP server for Claude sessions), and Claude Code project settings (deny rules for what cannot be taken back, plus a
Stop hook that runs the repo's checks). Safe to re-run: it rewrites its own files and appends only missing lines.

    python C:/GithubMaster/kits/repokit/repokit.base/setup_repo.py <repo> --templates <dir> --new-notes <dir> [--hide <dir> ...]
                                  [--check "<command>" ...] [--no-graph]

Every repo made from the original Autotrade gets this (Max, 2026-11-13). Paths are relative to <repo>.
"""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
from pathlib import Path

KIT = Path(__file__).resolve().parent
GUARDS = KIT.parents[2] / "guards"
GUARD = "session_guard.py"
RULE_GUARD = "rule_guard.py"
sys.path.insert(0, str(GUARDS / "rules" / "rules.base"))
import rule_guard  # noqa: E402  (guards/rules/rules.base)
GRAPHIFY_PY = Path.home() / "AppData/Roaming/uv/tools/graphifyy/Scripts/python.exe"
CORE_PLUGINS = ["file-explorer", "global-search", "switcher", "graph", "backlink", "outgoing-link", "tag-pane",
                "properties", "templates", "page-preview", "outline", "file-recovery", "canvas"]
GITIGNORE = ["# Obsidian: share vault settings, keep per-machine layout and plugin code local",
             ".obsidian/workspace*.json", ".obsidian/plugins/", ".obsidian/cache", ".trash/",
             "# graphify: the graph is rebuilt from the repo, never committed", "graphify-out/"]
README_MARK = "## Tools around the repo"


def write_json(path: Path, data: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")


def obsidian(repo: Path, templates: str, new_notes: str, hide: list[str]) -> None:
    write_json(repo / ".obsidian/app.json", {
        "useMarkdownLinks": True, "newLinkFormat": "relative", "alwaysUpdateLinks": True,
        "newFileLocation": "folder", "newFileFolderPath": new_notes, "showUnsupportedFiles": False,
        "userIgnoreFilters": ["graphify-out/", ".github/", *[h.rstrip("/") + "/" for h in hide]],
    })
    write_json(repo / ".obsidian/templates.json", {"folder": templates, "dateFormat": "YYYY-MM-DD", "timeFormat": "HH:mm"})
    write_json(repo / ".obsidian/core-plugins.json", {p: True for p in CORE_PLUGINS})
    dest = repo / templates
    dest.mkdir(parents=True, exist_ok=True)
    for f in sorted((KIT / "templates").glob("*.md")):
        shutil.copyfile(f, dest / f.name)
    (repo / new_notes).mkdir(parents=True, exist_ok=True)


def gitignore(repo: Path) -> None:
    gi = repo / ".gitignore"
    have = gi.read_text(encoding="utf-8").splitlines() if gi.exists() else []
    missing = [line for line in GITIGNORE if line not in have]
    if missing:
        with gi.open("a", encoding="utf-8") as fh:
            fh.write(("\n" if have and have[-1] else "") + "\n".join(missing) + "\n")


def mcp(repo: Path) -> None:
    graph = (repo / "graphify-out/graph.json").as_posix()
    write_json(repo / ".mcp.json", {"mcpServers": {"graphify": {
        "command": GRAPHIFY_PY.as_posix(), "args": ["-m", "graphify.serve", graph]}}})


# Things that cannot be taken back: reading secrets into the transcript, rewriting or deleting GitHub history,
# throwing away uncommitted work. Deny rules run before auto mode's classifier and cannot be overridden by it.
DENY = [
    "Read(./.env)", "Read(./.env.*)", "Read(**/.env)", "Read(**/.env.*)",
    "Read(**/*.pem)", "Read(**/*.key)", "Read(~/.ssh/**)",
    "Bash(git push --force*)", "Bash(git push -f*)", "Bash(git push * --force*)", "Bash(git push * -f*)",
    "Bash(git push --delete*)", "Bash(git push * --delete*)", "Bash(git push --mirror*)",
    "Bash(git reset --hard*)", "Bash(git clean -f*)", "Bash(git checkout -- .*)", "Bash(git restore .*)",
    "Bash(git stash drop*)", "Bash(git stash clear*)", "Bash(git filter-branch*)", "Bash(git filter-repo*)",
    "Bash(gh repo delete*)",
    "Bash(rm -rf*)", "Bash(rmdir /s*)", "Bash(del /f*)",
    "Bash(git add -A*)", "Bash(git add --all*)",
    # The guard and its list cannot be edited by a session: a protection a session can
    # rewrite is a preference. Both are the owner's to change.
    "Edit(.claude/hooks/session_guard.py)", "Write(.claude/hooks/session_guard.py)",
    "Edit(config/do-not-edit.txt)", "Write(config/do-not-edit.txt)",
    "Edit(data/records/**)", "Write(data/records/**)",
]


def claude_settings(repo: Path, checks: list[str]) -> None:
    settings: dict = {"$schema": "https://json.schemastore.org/claude-code-settings.json",
                      "permissions": {"deny": DENY}}
    hook = repo / ".claude/hooks/stop_check.py"
    if checks:
        src = (GUARDS / "sweep" / "sweep.repokit" / "stop_check.py").read_text(encoding="utf-8")
        src = src.replace("CHECKS: list[str] = []  # filled in by setup_repo.py",
                          f"CHECKS: list[str] = {json.dumps(checks)}  # set by repo-kit/setup_repo.py --check")
        hook.parent.mkdir(parents=True, exist_ok=True)
        hook.write_text(src, encoding="utf-8")
        settings["hooks"] = {"Stop": [{"hooks": [{"type": "command",
                                                  "command": 'python -B "$CLAUDE_PROJECT_DIR/.claude/hooks/stop_check.py"'}]}]}
    elif hook.exists():
        hook.unlink()
    target = repo / ".claude/settings.json"
    old = json.loads(target.read_text(encoding="utf-8")) if target.exists() else {}
    if "model" in old:  # a repo's chosen model survives a re-run
        settings["model"] = old["model"]
    # A repo's own hooks survive a re-run: every event but Stop, and not the kit's own session_guard wiring.
    # rule_guard.py's own entries are dropped here and re-added by rule_guard.install below, so they never count as
    # the repo's own hook (which would stop session_guard from being wired for that event).
    own = {}
    for event, groups in old.get("hooks", {}).items():
        groups = [g for g in groups if RULE_GUARD not in json.dumps(g)]
        if event != "Stop" and groups and GUARD not in json.dumps(groups):
            own[event] = groups
    # Token savers (session_guard.py): forced reading at session start, and no whole read of a big file.
    # A repo with its own hook for one of these events keeps its own.
    guard = f'python -B "$CLAUDE_PROJECT_DIR/.claude/hooks/{GUARD}"'
    kit = {"SessionStart": [{"hooks": [{"type": "command", "command": guard + " --start"}]}],
           "PreToolUse": [{"matcher": "Edit|Write|MultiEdit|NotebookEdit",
                           "hooks": [{"type": "command", "command": guard}]},
                          {"matcher": "Bash", "hooks": [{"type": "command", "command": guard}]},
                          {"matcher": "Read", "hooks": [{"type": "command", "command": guard}]}]}
    wired = {k: v for k, v in kit.items() if k not in own}
    installed = repo / ".claude/hooks" / GUARD
    if wired:
        installed.parent.mkdir(parents=True, exist_ok=True)
        installed.write_text((GUARDS / "layout" / "layout.repokit" / GUARD).read_text(encoding="utf-8"), encoding="utf-8")
    elif installed.exists():
        installed.unlink()
    hooks = {**settings.get("hooks", {}), **wired, **own}
    if hooks:
        settings["hooks"] = hooks
    write_json(target, settings)
    rule_guard.install(repo)   # no rule files, and protected files checked by git at every Stop (Max, 2026-11-14)


def readme(repo: Path, templates: str) -> None:
    rd = repo / "README.md"
    text = rd.read_text(encoding="utf-8") if rd.exists() else f"# {repo.name}\n"
    if README_MARK in text:
        return
    text += (f"\n{README_MARK}\n"
             f"- **Obsidian**: open this folder as a vault (Open folder as vault → `{repo}`). New notes start from\n"
             f"  `{templates}/` (Ctrl+P → \"Templates: Insert template\"). Plugins: Dataview, Obsidian Git.\n"
             "- **graphify**: `graphify update .` rebuilds the code graph (free, no LLM); a git hook does it after every\n"
             "  commit. Claude sessions get the graph as MCP tools (`query_graph`, `get_neighbors`, ...) from `.mcp.json`.\n"
             "  Ask the graph before opening many files. `graphify-out/` is never committed.\n"
             "- Set up by `C:/GithubMaster/kits/repokit/repokit.base/setup_repo.py`; re-run it rather than editing these by hand.\n")
    rd.write_text(text, encoding="utf-8")


def graph(repo: Path) -> None:
    subprocess.run(["graphify", "update", "."], cwd=repo, check=True)
    subprocess.run(["graphify", "hook", "install"], cwd=repo, check=True)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("repo", type=Path)
    ap.add_argument("--templates", required=True)
    ap.add_argument("--new-notes", required=True)
    ap.add_argument("--hide", action="append", default=[])
    ap.add_argument("--check", action="append", default=[],
                    help="a command that must pass before a session may finish (repeatable)")
    ap.add_argument("--no-graph", action="store_true")
    a = ap.parse_args()
    repo = a.repo.resolve()
    obsidian(repo, a.templates, a.new_notes, a.hide)
    gitignore(repo)
    mcp(repo)
    claude_settings(repo, a.check)
    readme(repo, a.templates)
    if not a.no_graph:
        graph(repo)
    print(f"SETUP OK {repo}")


if __name__ == "__main__":
    main()
