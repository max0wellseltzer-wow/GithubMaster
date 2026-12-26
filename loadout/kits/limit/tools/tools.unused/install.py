"""Deny the tools this repo's own sessions are offered and never call: the list comes from its transcripts, not from
a fixed list.

    python <GithubMaster>/loadout/kits/limit/tools/tools.unused/install.py <repo> [--start <model>] [--plan]
    python install.py --selftest

Offered: every tool a session in <repo> was handed, as its transcripts record it (the names of deferred tools), and
with --start one real one-turn headless start in <repo> (`benchGHM.start_session`, the list `benchGHM.py --unused`
reads; it also names the tools loaded whole, which no transcript does). Called: every tool_use in the last WINDOW
sessions of <repo> (~/.claude/projects/<repo as Claude Code names it>, its worktrees too; a session is its own
transcript and its subagents'). Cut: offered, never called in that window, not in tools.lean's NEVER (ToolSearch,
Bash, Read, Edit, Write, Glob, Grep, Task, Skill), no `mcp__` tool (tools.connectors cuts servers), and never a tool
of plan mode, tasks, messages or files sent (KEEP: EnterPlanMode, ExitPlanMode, Task*, SendMessage, SendUserFile,
ReportFindings and the like): a session that never used them yet cannot do without them when it does. A transcript
line cut short is skipped; a settings.json whose "permissions" is not an object is refused, nothing written. Each cut is a
bare-name deny rule merged into <repo>/.claude/settings.json (settings_merge.merge), which takes the tool and its
definition out of every request. --plan prints the list and writes nothing. No transcript of <repo>: nothing is cut or written.
nearest: tools.lean and deny.tools deny a fixed list made on Max's PC; delta: this list is the repo's own, so it
cuts tools neither names and never cuts one the repo's sessions used. It runs once; it does not watch.
Cost every session: none at start (it only removes); no hook. --start costs one small call ($0.0024 on haiku here).
Quality floor (card 71 of ticket 19): ToolSearch is never cut; a tool called in the last 20 sessions is never cut
(both by construction, and the selftest plants each). Kill test: a refusal for a cut tool appears in 10 sessions:
every run prints how many of the window's sessions called a tool the repo already denies by bare name, and says so at KILL.
Seen on real data, 2026-11-24, the one repo on this machine with transcripts (/home/user: 1 session, its main
transcript and its subagents') and a real haiku start there: 42 tools offered and never called, 31 of them loaded at
start; kept Bash, Edit, Read, Skill, Task, ToolSearch, Write (NEVER) and ReadNotifications (called); a recheck the
same day gave 41 (Workflow had been called since). A headless haiku start in an empty folder: 39 tools and 39,782
tokens; with the 42 rules 8 tools and 18,472 tokens (-21,310, 54%); rechecked 39,791 and 18,485 with the 41. Those
rules were made before KEEP and cut plan mode, tasks and messages. With KEEP, from the transcripts alone (no start):
33 offered and never called, 11 kept by KEEP, 22 cut; the tokens with those 22 are not measured.
Refusals of a cut tool: not measured (no session has run under the rules). One session is not the year: a tool used
once a month can be cut; delete its rule to bring it back.
Carries the schema bytes of each cut tool, costliest first, where a transcript carries the schema (the print says "schema bytes"), from deny.priced (folded 2026-12-18). Cost: the same.
Safe to run again.
"""
from __future__ import annotations

import json
import os
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
G = next(p for p in HERE.parents if p.name == "loadout")   # loadout/, at any depth
sys.path[:0] = [str(G), str(G.parent / "workshop" / "bench")]
import settings_merge  # noqa: E402
from benchGHM import calls_made, start_session  # noqa: E402

NEVER = settings_merge.piece(settings_merge.find_piece("tools.lean") / "install.py").NEVER | {"Agent"}   # Task, as transcripts name it
WINDOW = 20
PROJECTS = Path(os.environ.get("CLAUDE_CONFIG_DIR") or Path.home() / ".claude") / "projects"
KILL = 10                   # sessions refused a cut tool: this piece's own kill test
KEEP = re.compile(r"PlanMode|Task|Message|^Send|File|Handback|Findings|AskUser")   # plan mode, tasks, messages, files sent


def sessions(repo: Path, projects: Path) -> list[list[Path]]:
    """The newest WINDOW sessions of `repo`, each as its transcript and its subagents' transcripts."""
    slug = re.sub(r"[^A-Za-z0-9]", "-", str(Path(repo).resolve()))
    folders = [p for p in projects.glob(slug + "*") if p.name == slug or p.name.startswith(slug + "--claude-worktrees-")]
    mains = sorted((p for folder in folders for p in folder.glob("*.jsonl")), key=lambda p: p.stat().st_mtime)
    return [[main, *sorted(main.with_suffix("").glob("subagents/*.jsonl"))] for main in mains[-WINDOW:]]


def offered(paths: list[Path]) -> set:
    names = set()
    for path in paths:
        for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
            try:
                if '"deferred_tools_delta"' in line:
                    names |= set((json.loads(line).get("attachment") or {}).get("addedNames") or [])
            except (ValueError, AttributeError):             # a line cut short or not an object: skipped
                pass
    return names


def schema_bytes(paths: list[Path]) -> dict:
    """Bytes of each tool's schema where a transcript carries one (a row with "name" and "input_schema"). A floor of
    nothing: a tool no transcript carries a schema for is not listed. Carried from deny.priced."""
    sizes = {}
    for path in paths:
        for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
            if '"input_schema"' not in line:
                continue
            try:
                row = json.loads(line)
            except ValueError:
                continue
            if isinstance(row, dict) and isinstance(row.get("input_schema"), dict) and row.get("name"):
                sizes[str(row["name"])] = len(json.dumps(row, separators=(",", ":")).encode())
    return sizes


def plan(repo: Path, projects: Path, start: str | None = None) -> dict:
    window = sessions(repo, projects)
    if not window:                                           # nothing says which tools it uses: cut nothing
        return {"sessions": 0, "cut": [], "bytes": {}, "kept": [], "refused_in": 0, "permissions": {}}
    called = [set(calls_made(files)["tools"]) for files in window]
    loaded = offered([f for files in window for f in files]) | set(start_session(repo, start, [])["loaded"]["tools"] if start else [])
    used = set().union(*called)
    target = Path(repo) / ".claude" / "settings.json"
    perms = (json.loads(target.read_text(encoding="utf-8-sig")) if target.is_file() else {}).get("permissions", {})
    denied = set(perms.get("deny") or []) if isinstance(perms, dict) else set()
    kept = {n for n in loaded if n in used | NEVER or KEEP.search(n)}
    cut = sorted(n for n in loaded - kept if not n.startswith("mcp__"))
    sizes = schema_bytes([f for files in window for f in files])
    return {"sessions": len(window), "cut": cut, "bytes": dict(sorted(((n, sizes[n]) for n in cut if n in sizes), key=lambda kv: -kv[1])),
            "kept": sorted(kept), "refused_in": sum(bool(c & denied) for c in called), "permissions": perms}


def refusals(count: int) -> str:
    """The kill test's reading. A call made before the rule was written counts too, so a trip is a thing to check."""
    return f"sessions that called a tool already denied: {count}" + (
        f" (KILL TEST TRIPPED at {KILL}, unless those calls are older than the rules)" if count >= KILL else "")


def install(repo: Path, projects: Path = PROJECTS, start: str | None = None, write: bool = True) -> dict:
    got = plan(Path(repo).resolve(), projects, start)
    if write and got["cut"] and not isinstance(got["permissions"], dict):
        raise SystemExit("REFUSED: \"permissions\" in .claude/settings.json is not an object. Nothing was written.")
    if write and got["cut"]:
        settings_merge.merge(Path(repo).resolve(), deny=got["cut"])
    return got


def selftest() -> int:
    import tempfile
    bad, home = [], Path(tempfile.mkdtemp())
    repo = home / "my repo"
    repo.mkdir()
    folder = home / "projects" / re.sub(r"[^A-Za-z0-9]", "-", str(repo.resolve()))
    use = lambda name: json.dumps({"message": {"content": [{"type": "tool_use", "name": name, "input": {}}]}})  # noqa: E731
    hand = json.dumps({"type": "attachment", "attachment": {"type": "deferred_tools_delta", "addedNames": [
        "ToolSearch", "WebSearch", "Monitor", "CronCreate", "Agent", "mcp__github__get_me", "NotebookEdit",
        "EnterPlanMode", "ExitPlanMode", "TaskCreate", "TaskUpdate", "SendMessage", "SendUserFile", "ReportFindings"]}})
    (folder / "s1" / "subagents").mkdir(parents=True)
    (folder / "s1.jsonl").write_text("\n".join([hand, use("Read"), hand[:-9]]), encoding="utf-8")   # its last line cut short
    (folder / "s1" / "subagents" / "agent-a.jsonl").write_text(use("Monitor"), encoding="utf-8")
    (home / "other").mkdir()
    bad += ["a repo with no transcript was given rules"] * (install(home / "other", home / "projects")["cut"] or (home / "other" / ".claude").exists())
    got = install(repo, home / "projects")
    deny = json.loads((repo / ".claude" / "settings.json").read_text(encoding="utf-8"))["permissions"]["deny"]
    bad += [f"cut {got['cut']}, not CronCreate, NotebookEdit and WebSearch"] * (got["cut"] != ["CronCreate", "NotebookEdit", "WebSearch"])
    bad += ["ToolSearch was cut"] * ("ToolSearch" in deny)
    bad += ["a tool a subagent called was cut"] * ("Monitor" in deny)
    bad += ["an MCP tool was cut"] * any(r.startswith("mcp__") for r in deny)
    bad += ["a plan-mode, task, message or file-sending tool was cut"] * any(KEEP.search(r) for r in deny)
    nulled = home / "nulled"
    (nulled / ".claude").mkdir(parents=True)
    (nulled / ".claude" / "settings.json").write_text('{"permissions": null}', encoding="utf-8")
    __import__("shutil").copytree(folder, home / "projects" / re.sub(r"[^A-Za-z0-9]", "-", str(nulled.resolve())))
    try:
        install(nulled, home / "projects")
        bad.append('"permissions": null was written over')
    except SystemExit:
        bad += ['a refused "permissions": null was changed'] * ((nulled / ".claude" / "settings.json").read_text() != '{"permissions": null}')
    old = folder / "s1.jsonl"
    for i in range(WINDOW):                                  # twenty newer sessions push s1 (and its Monitor call) out
        (folder / f"n{i}.jsonl").write_text(hand + "\n" + use("CronCreate"), encoding="utf-8")
    os.utime(old, (1, 1))
    again = install(repo, home / "projects", write=False)
    bad += ["a session past the window still counted"] * ("Monitor" not in again["cut"])
    bad += ["a call of a denied tool was not counted as a refusal"] * (again["refused_in"] != WINDOW)
    bad += ["the kill test tripped and nothing said so"] * ("TRIPPED" not in refusals(again["refused_in"]) or "TRIPPED" in refusals(KILL - 1))
    # schema bytes per cut tool, folded in from deny.priced (2026-12-18): where a transcript carries a tool's input_schema
    schema = json.dumps({"name": "WebSearch", "description": "d", "input_schema": {"type": "object", "properties": {"cron": {"type": "string"}}}})
    (folder / "n0.jsonl").write_text(hand + "\n" + use("CronCreate") + "\n" + schema, encoding="utf-8")   # CronCreate is called: never cut
    sized = install(repo, home / "projects", write=False)
    bad += [f"schema bytes for WebSearch wrong: {sized.get('bytes')}"] * (sized.get("bytes", {}).get("WebSearch") != len(json.dumps(json.loads(schema), separators=(",", ":")).encode()))
    bad += ["bytes invented for a tool whose schema no transcript carries"] * ("NotebookEdit" in sized.get("bytes", {}))
    bad += ["the ranking is not costliest first"] * (list(sized.get("bytes", {})) != sorted(sized.get("bytes", {}), key=lambda n: -sized["bytes"][n]))
    for item in bad:
        print("  " + item)
    print("TOOLS UNUSED FAILED" if bad else f"TOOLS UNUSED OK (cut {', '.join(got['cut'])}; never ToolSearch or a tool called in the window)")
    return 1 if bad else 0


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("repo", nargs="?", type=Path)
    ap.add_argument("--start", metavar="MODEL", help="also one real headless start in the repo, to see the tools loaded whole")
    ap.add_argument("--plan", action="store_true", help="print the list; write nothing")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        sys.exit(selftest())
    if a.repo is None:
        ap.error("a repo is required (or --selftest)")
    done = install(a.repo, start=a.start, write=not a.plan)
    print(f"tools.unused: {done['sessions']} sessions read; {'would cut' if a.plan else 'cut'} {len(done['cut'])}: "
          f"{', '.join(done['cut']) or 'none'}; kept {', '.join(done['kept'])}; "
          + refusals(done["refused_in"])
          + (f"; schema bytes of the cut tools, costliest first: {', '.join(f'{n} {b}' for n, b in done['bytes'].items())}" if done["bytes"] else ""))
