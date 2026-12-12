"""mcp_launcher - checks, and on --write sets, the graphify entry of a repo's .mcp.json so it starts on any PC.

    python -B <GithubMaster>/loadout/skills/setup/portable-mcp-launcher/mcp_launcher.py <repo>            # check only
    python -B <GithubMaster>/loadout/skills/setup/portable-mcp-launcher/mcp_launcher.py <repo> --write    # writes
    python -B <GithubMaster>/loadout/skills/setup/portable-mcp-launcher/mcp_launcher.py --selftest

The portable entry names python and the hook file by a path relative to the project, so it holds on any PC, user
and OS. An entry with a drive letter, a home folder or a user's name in it does not. The entry is the one
graphify.base's installer writes (SERVER there). --write needs the hook file .claude/hooks/graph_serve.py in the
repo: without it, it refuses, because the graph piece's installer is what copies that file.
Exit 0 when portable, 1 when not, 2 on a refusal. Standard library only; settings_merge.mcp_server does the write.
"""

from __future__ import annotations

import json
import sys
import tempfile
from pathlib import Path

LOADOUT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(LOADOUT))
import settings_merge  # noqa: E402

NAME = "graphify"
PORTABLE = {"command": "python", "args": ["-B", "${CLAUDE_PROJECT_DIR:-.}/.claude/hooks/graph_serve.py"]}
HOOK = Path(".claude") / "hooks" / "graph_serve.py"


def read_entry(repo: Path) -> dict | None:
    target = repo / ".mcp.json"
    if not target.is_file():
        return None
    return json.loads(target.read_text(encoding="utf-8-sig")).get("mcpServers", {}).get(NAME)


def fixed_parts(entry: dict) -> list[str]:
    """Parts of the entry that name a fixed place on one PC: a drive letter, a home folder or an absolute path."""
    parts = [entry.get("command", "")] + list(entry.get("args", []))
    return [part for part in parts if part and "${CLAUDE_PROJECT_DIR" not in part and
            (part.startswith(("/", "~", "\\")) or (len(part) > 1 and part[1] == ":"))]


def verdict(repo: Path) -> tuple[int, str]:
    entry = read_entry(repo)
    if entry is None:
        return 1, f"MISSING: no {NAME} entry in .mcp.json"
    if entry == PORTABLE:
        if (repo / HOOK).is_file():
            return 0, f"PORTABLE: the {NAME} entry is the portable one and its hook file is there"
        return 1, f"PORTABLE, BUT the hook file {HOOK} is missing: the graph piece must be installed again"
    fixed = fixed_parts(entry)
    return 1, f"NOT PORTABLE: names {', '.join(fixed) or 'a path that differs from the portable entry'}"


def main(argv: list[str]) -> int:
    if argv[:1] == ["--selftest"]:
        return selftest()
    if not argv or argv[0].startswith("-"):
        print(__doc__)
        return 2
    repo = Path(argv[0])
    if not repo.is_dir():
        print(f"REFUSED: {repo} is not a folder")
        return 2
    code, line = verdict(repo)
    if "--write" not in argv:
        print(line)
        return code
    if code == 0:
        print("NOTHING TO DO: " + line)
        return 0
    if not (repo / HOOK).is_file():
        print(f"REFUSED: {repo / HOOK} is missing. Install the graph piece first, then run this again.")
        return 2
    old = read_entry(repo)
    settings_merge.mcp_server(repo, NAME, PORTABLE)
    print(f"WRITTEN: the {NAME} entry in {repo / '.mcp.json'} is now the portable one")
    print(f"old entry (to restore by hand): {json.dumps(old)}")
    return 0


def selftest() -> int:
    bad = []
    with tempfile.TemporaryDirectory() as tmp:
        repo = Path(tmp)
        if verdict(repo)[0] == 0:
            bad.append("a repo with no .mcp.json was called portable")
        (repo / ".mcp.json").write_text(json.dumps({"mcpServers": {
            NAME: {"command": "C:/Users/someone/graphify/python.exe", "args": ["-B", "x.py"]}}}), encoding="utf-8")
        code, line = verdict(repo)
        if code == 0 or "C:/Users/someone" not in line:
            bad.append("a drive-letter path was not called not portable")
        (repo / ".claude" / "hooks").mkdir(parents=True)
        (repo / HOOK).write_text("# hook\n", encoding="utf-8")
        if main([str(repo), "--write"]) != 0 or read_entry(repo) != PORTABLE:
            bad.append("--write did not set the portable entry")
        if verdict(repo)[0] != 0:
            bad.append("the written entry is not called portable")
    print("\n".join(bad) or "selftest: ok (missing and fixed paths told, --write sets the portable entry)")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
