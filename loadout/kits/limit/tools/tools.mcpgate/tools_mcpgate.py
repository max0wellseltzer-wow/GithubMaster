"""tools.mcpgate: lists the MCP servers no session called in the last K sessions, with the rule-of-three bound.

    python -S -B tools_mcpgate.py [<transcripts-folder>] [--k 30] [--config .mcp.json]     no folder: this project's
    python -S -B tools_mcpgate.py --selftest

Card 239, bred from `tools.connectors` x `zero-hits-bound` (heterosis: tools.connectors turns a server off by feel;
the child turns it off only when it had zero calls in K sessions, with the false-drop bound printed from the rule of
three). The K newest transcripts (*.jsonl, by modification time) are read, the helpers' beside them too. A call is a
tool_use entry named `mcp__<server>__<tool>`, cut at the last `__`, so a server's name may hold an underscore. Servers
are the keys of mcpServers in --config plus every server whose tools Claude Code offered a session or that was called.
(Until 2026-12-24 any mention counted as a call, and Claude Code lists every tool in every transcript.) A server with zero calls in all K sessions is listed with the bound 3/K: with zero hits in K
sessions, the chance that a session needs it is at most 3/K at 95 percent (rule of three). Fewer than K transcripts
is refused, and the count is printed. Floor (card): a server called in none of the K sessions is listed; not re-run.
Cost every session: 0 at start; a person runs it by hand. Acting on a listed server saves its schema bytes.
Measured: not measured. Standard library only; it is a plain script, placed by install.py.
"""

from __future__ import annotations

import json
import os
import re
import sys
from pathlib import Path

CALL = re.compile(r"mcp__(.+)__[^_].*|mcp__(.+?)__.+")       # the last `__` is the cut; a tool that starts with `_` keeps its own


def project_folder() -> Path:
    """Where Claude Code keeps the transcripts of the project this is run in: every sign of its path but letters and
    digits becomes `-` in the folder's name."""
    top = Path(os.environ.get("CLAUDE_PROJECT_DIR") or ".").resolve()
    return Path(os.environ.get("CLAUDE_CONFIG_DIR") or Path.home() / ".claude") / "projects" / re.sub(r"[^A-Za-z0-9]", "-", str(top))


def newest(folder: Path, k: int) -> list[Path]:
    files = sorted(folder.glob("*.jsonl"), key=lambda p: p.stat().st_mtime, reverse=True)
    return files[:k]


def server(name) -> str:
    """The server of an MCP tool's name, '' for any other tool."""
    found = CALL.fullmatch(name) if isinstance(name, str) else None
    return (found[1] or found[2]) if found else ""


def servers_in(text: str) -> tuple[set[str], set[str]]:
    """(servers a transcript's session was offered, servers it called)."""
    offered, called = set(), set()
    for line in text.splitlines():
        if "mcp__" not in line:
            continue
        try:
            row = json.loads(line)
        except ValueError:
            continue
        note, said = (row.get("attachment"), row.get("message")) if isinstance(row, dict) else (None, None)
        if isinstance(note, dict) and note.get("type") == "deferred_tools_delta":
            offered |= {server(name) for name in note.get("addedNames") or []}
        for part in said.get("content") or [] if isinstance(said, dict) and isinstance(said.get("content"), list) else []:
            if isinstance(part, dict) and part.get("type") == "tool_use":
                called.add(server(part.get("name")))
    return offered - {""}, called - {""}


def configured(path: Path | None) -> set[str]:
    if path is None or not path.is_file():
        return set()
    try:
        return set(json.loads(path.read_text(encoding="utf-8")).get("mcpServers") or {})
    except (ValueError, AttributeError):
        return set()


def silent_servers(files: list[Path], known: set[str]) -> tuple[list[str], set[str]]:
    seen, everyone = set(), set(known)
    for path in files:
        for one in [path, *path.with_suffix("").glob("subagents/**/*.jsonl")]:
            offered, called = servers_in(one.read_text(encoding="utf-8", errors="replace"))
            seen |= called
            everyone |= offered | called
    return sorted(everyone - seen), seen


def main(argv: list[str]) -> int:
    if argv[1:2] == ["--selftest"]:
        return selftest()
    folder = Path(argv[1]) if len(argv) > 1 and not argv[1].startswith("--") else project_folder()
    k = int(argv[argv.index("--k") + 1]) if "--k" in argv else 30
    config = Path(argv[argv.index("--config") + 1]) if "--config" in argv else None
    files = newest(folder, k)
    if len(files) < k:
        print(f"REFUSED: {len(files)} transcripts in {folder}, need {k}")
        return 2
    quiet, _ = silent_servers(files, configured(config))
    for name in quiet:
        print(f"  {name}: 0 calls in {k} sessions; a needed one is cut at most 3/{k} = {3 / k:.3f} (rule of three, 95%)")
    print(f"mcpgate: {len(quiet)} server(s) with no call in the last {k} sessions")
    return 0


def selftest() -> int:
    import os
    import tempfile
    root = Path(tempfile.mkdtemp())
    folder = root / "transcripts"
    folder.mkdir()
    for n in range(30):
        use = lambda name: json.dumps({"message": {"role": "assistant", "content": [{"type": "tool_use", "name": name, "input": {}}]}})  # noqa: E731
        lines = ['{"type": "system"}', use("mcp__alpha-srv__run"), json.dumps({"attachment": {"type": "deferred_tools_delta", "addedNames": [
            "WebFetch", "mcp__alpha-srv__run", "mcp__big_crm__find_one", "mcp__tickets__list", "mcp__idle_box__get"]}})]
        if n == 29:
            lines += [use("mcp__gamma-srv__ask"), use("mcp__big_crm__find_one")]
        path = folder / f"s{n:02d}.jsonl"
        path.write_text("\n".join(lines) + "\n", encoding="utf-8")
        os.utime(path, (1000 + n, 1000 + n))
    config = root / ".mcp.json"
    config.write_text(json.dumps({"mcpServers": {"alpha-srv": {}, "beta-srv": {}, "gamma-srv": {}}}), encoding="utf-8")
    bad = []
    quiet, seen = silent_servers(newest(folder, 30), configured(config))
    bad += ["the never-called server was not listed"] * ("beta-srv" not in quiet)
    bad += ["a called server was listed"] * ("alpha-srv" in quiet)
    bad += ["a server called in the newest session was listed"] * ("gamma-srv" in quiet)
    bad += ["a server seen in the transcripts was not counted"] * ("gamma-srv" not in seen)
    bad += [f"a server with an underscore that was called, or one only offered: {quiet}"] * (quiet != ["beta-srv", "idle_box", "tickets"])
    bad += ["fewer than K transcripts was not refused"] * (main(["x", str(folder), "--k", "40"]) != 2)
    for item in bad:
        print("  " + item)
    print("TOOLS MCPGATE FAILED" if bad else "TOOLS MCPGATE OK")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
