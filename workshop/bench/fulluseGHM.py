"""fulluseGHM.py: how much of GithubMaster is in use, as one honest % with every part shown (idea #77, Cycle 0).
Reads only. No session, no tokens. Cost: not measured (one PIECES.md read, generated first by mapGHM when a clone has none, one transcript scan, one `deck` call).

    python -B workshop/bench/fulluseGHM.py [--repo DIR] [--days 30] [--projects DIR]
    python -B workshop/bench/fulluseGHM.py --shelf       the benched pieces no stack names, each with its add command
    python -B workshop/bench/fulluseGHM.py --selftest

Sub-scores, each printed as numerator/denominator:
  stacked   pieces named in any stack / pieces          (workshop/maps/PIECES.md, its "in stacks" column)
  benched   pieces with bench evidence / pieces          (PIECES.md rows without "not benched yet")
  hooks     hook commands in <repo>/.claude/settings.json (a switchboard's slots counted in its place) whose event (and tool matcher) happened in a transcript
            whose cwd is inside <repo> / hook commands   (the harness runs every hook of an event that happens)
  deck      Deck features used / Deck features            (`deck lace uptake --days N --json`: MCP tools, braces, commands)
  skills    skills in <repo>/.claude/skills invoked (Skill tool, /name, or a Read of its SKILL.md) in those transcripts / skills there
A part that cannot be measured here (no transcript from <repo>, no `deck`) prints n/a and stays out of the overall,
which is the plain mean of the measured parts. Re-run it after any change: this is the number "10% -> 100%" is judged by.
"""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

GM = Path(__file__).resolve().parents[2]
EVENT_TOOL = ("PreToolUse", "PostToolUse")
SKILL_READ = re.compile(r"\.claude[\\/]skills[\\/]([^\\/]+)[\\/]SKILL\.md$")


def pieces(text: str) -> tuple[int, int, int]:
    """(pieces, in any stack, benched) from PIECES.md's table rows."""
    total = stacked = benched = 0
    for line in text.splitlines():
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) < 4 or not cells[0].startswith("`") or "/" not in cells[0]:
            continue
        total += 1
        stacked += bool(cells[-1])
        benched += "not benched yet" not in line
    return total, stacked, benched


def shelf(text: str) -> list[str]:
    """The shelf: pieces built AND benched that no stack names, so no workspace gets them by default. Each is for
    occasional use, pulled in when a task wants it: its line, then the one command that adds it (2026-12-19)."""
    out = []
    for line in text.splitlines():
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) < 4 or not cells[0].startswith("`") or "/" not in cells[0]:
            continue
        if "not benched yet" in line or cells[-1]:
            continue
        path = cells[0].strip("`")
        kind, name = path.split("/")[0], path.split("/")[-1]
        add = f'ghm new {path.split("/")[1]} <dir> --purpose "..."' if kind == "starts" else f"ghm apply <ws> --with {name}"
        out += [f"  {path}  {cells[1][:110]}", f"      add: {add}"]
    return out


def settings_hook_rows(settings: Path) -> list[tuple[str, str, str]]:
    """(event, matcher, command) for every hook command in a settings file. For a workspace's own
    .claude/settings.json, the hooks its switchboard and startpack lines run stand in for those two lines: the count
    is of hooks, and the board is none (2026-12-18)."""
    try:
        data = json.loads(settings.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []
    rows = [(ev, g.get("matcher", "") or "", h.get("command", ""))
            for ev, groups in (data.get("hooks") or {}).items() for g in groups for h in g.get("hooks", [])]
    if settings.name == "settings.json" and settings.parent.name == ".claude":
        kits = str(Path(__file__).resolve().parents[2] / "loadout" / "kits")
        sys.path[:0] = [p for p in [kits] if p not in sys.path]
        import hookkit
        force = hookkit.hooks_in_force(settings.parent.parent)
        runners = {row["command"] for row in force if row["runner"]}
        rows = [row for row in rows if row[2] not in runners]
        rows += [(row["event"], row["matcher"], row["command"]) for row in force
                 if row["source"] in ("switchboard.json", "startpack.txt") and not row["runner"]]
    return rows


def scan(projects: Path, repo: Path, days: float) -> dict:
    """Events, tool names and skills seen in transcripts whose cwd is inside repo, within days."""
    seen = {"files": 0, "events": set(), "tools": set(), "skills": set()}
    cutoff = time.time() - days * 86400
    roots = {str(repo.absolute()), str(repo.resolve())}      # a session in a linked folder writes the link's path
    for f in projects.rglob("*.jsonl") if projects.is_dir() else []:
        if f.stat().st_mtime < cutoff:
            continue
        mine, keep = False, seen
        seen = {"files": 0, "events": set(), "tools": set(), "skills": set()}
        with open(f, encoding="utf-8", errors="replace") as fh:
            for line in fh:
                try:
                    d = json.loads(line)
                except ValueError:
                    continue
                if not isinstance(d, dict):
                    continue
                cwd = str(d.get("cwd", ""))
                if any(cwd == root or cwd.startswith(root + os.sep) for root in roots):
                    mine = True
                elif d.get("cwd"):
                    continue
                a = d.get("attachment")
                if isinstance(a, dict) and a.get("hookEvent"):
                    seen["events"].add(a["hookEvent"])
                if d.get("subtype") == "stop_hook_summary":
                    seen["events"].add("Stop")
                msg = d.get("message") if isinstance(d.get("message"), dict) else {}
                content = msg.get("content")
                if d.get("type") == "user":
                    seen["events"].add("UserPromptSubmit")
                    for m in re.findall(r"<command-name>/?([\w:.-]+)</command-name>", json.dumps(content)):
                        seen["skills"].add(m.split(":")[-1])
                for c in content if isinstance(content, list) else []:
                    if isinstance(c, dict) and c.get("type") == "tool_use":
                        seen["tools"].add(c.get("name", ""))
                        seen["events"].update(EVENT_TOOL)
                        if c.get("name") == "Skill":
                            seen["skills"].add(str((c.get("input") or {}).get("skill", "")).split(":")[-1])
                        # With the Skill tool denied (a tool cut), a skill is reached by reading its SKILL.md.
                        hit = SKILL_READ.search(str((c.get("input") or {}).get("file_path", ""))) \
                            if c.get("name") == "Read" else None
                        if hit:
                            seen["skills"].add(hit.group(1))
                        if c.get("name") in ("Task", "Agent"):  # the subagent tool, renamed Task -> Agent
                            seen["events"].add("SubagentStart")
        if mine:
            for k in ("events", "tools", "skills"):
                keep[k] |= seen[k]
            keep["files"] += 1
        seen = keep
    return seen


def hooks_ran(cmds: list, seen: dict) -> int:
    """Hook commands whose event happened (for tool events: a tool the matcher takes was called)."""
    n = 0
    for ev, matcher, _ in cmds:
        if ev not in seen["events"]:
            continue
        if ev in EVENT_TOOL and matcher and not any(re.fullmatch(matcher, t or "") for t in seen["tools"]):
            continue
        n += 1
    return n


def deck_score(days: float) -> tuple[int, int] | None:
    """(used, total) Deck features from `deck lace uptake --json`; None when deck is not here."""
    exe = shutil.which("deck")
    if not exe:
        return None
    try:
        out = subprocess.run([exe, "lace", "uptake", "--days", str(days), "--json"], capture_output=True,
                             text=True, timeout=120).stdout
        r = json.loads(out)
    except (OSError, ValueError, subprocess.TimeoutExpired):
        return None
    return deck_counts(r)


def deck_counts(r: dict) -> tuple[int, int]:
    never = r.get("never", {})
    used_mcp = len({k.split(":")[0] for k in r.get("mcp", {})})
    used_braces = len(r.get("braces", {}))
    never_cmds = set(never.get("cmds", []))
    used_cmds = len({k.split()[0] for k in r.get("cmds", {})} - never_cmds - {"(other)", "passthrough"})
    used = used_mcp + used_braces + used_cmds
    return used, used + len(never.get("mcp", [])) + len(never.get("braces", [])) + len(never_cmds)


def pct(n: int, d: int) -> float:
    return 100.0 * n / d if d else 0.0


def report(repo: Path, days: float, projects: Path, deck: tuple | None | bool = True) -> list[str]:
    parts: list[tuple[str, int | None, int | None, str]] = []
    sys.path[:0] = [p for p in [str(GM / "workshop" / "bench")] if p not in sys.path]
    import mapGHM          # PIECES.md is generated, not committed: a fresh clone writes it first (mapGHM.text)
    total, stacked, benched = pieces(mapGHM.text(GM))
    parts.append(("stacked", stacked, total, "pieces named in any stack"))
    parts.append(("benched", benched, total, "pieces with bench evidence"))
    seen = scan(projects, repo, days)
    cmds = settings_hook_rows(repo / ".claude" / "settings.json")
    if seen["files"] and cmds:
        parts.append(("hooks", hooks_ran(cmds, seen), len(cmds), f"hook commands whose event ran ({seen['files']} transcripts)"))
    else:
        parts.append(("hooks", None, len(cmds), (f"n/a: no hooks in {repo}/.claude/settings.json" if not cmds
                                         else f"n/a: no transcript with cwd in {repo} in {days:g} days")))
    skills = sorted(p.parent.name for p in (repo / ".claude" / "skills").glob("*/SKILL.md"))
    if seen["files"] and skills:
        parts.append(("skills", len(set(skills) & seen["skills"]), len(skills), "installed skills invoked"))
    else:
        parts.append(("skills", None, len(skills), "n/a: no transcript from this repo" if skills else "n/a: no skills"))
    d = deck_score(days) if deck is True else deck
    parts.append(("deck", *(d if d else (None, None)), "Deck MCP tools, braces, commands used" if d else "n/a: no deck"))
    out, measured = [f"full use of GithubMaster, last {days:g} days, repo {repo}"], []
    for name, n, den, what in parts:
        if n is None or not den:
            out.append(f"  {name:8}   n/a          {what}")
        else:
            measured.append(pct(n, den))
            out.append(f"  {name:8} {pct(n, den):5.1f}%  {n:>4}/{den:<5} {what}")
    overall = sum(measured) / len(measured) if measured else 0.0
    out.append(f"OVERALL {overall:.1f}% (mean of {len(measured)} measured parts of {len(parts)})")
    return out


def selftest() -> int:
    import tempfile
    global GM
    t, s, b = pieces("| piece | a | b | in stacks |\n|---|---|---|---|\n| `kits/a/a.base` | x | not benched yet: run |  |\n"
                     "| `kits/b/b.base` | y |  | max |\n")
    assert (t, s, b) == (2, 1, 1), (t, s, b)
    shelved = shelf("| `kits/a/a.base` | x | not benched yet: run |  |\n| `kits/b/b.base` | y |  | max |\n"
                    "| `kits/c/c.once` | Once a day. | a repo |  |\n| `starts/seed/seed.base` | seed - z |  |  |\n")
    assert shelved == ["  kits/c/c.once  Once a day.", "      add: ghm apply <ws> --with c.once",
                       "  starts/seed/seed.base  seed - z", "      add: ghm new seed <dir> --purpose \"...\""], shelved
    assert deck_counts({"mcp": {"deck_brief:1": 1}, "braces": {"twins": 2}, "cmds": {"brief": 3, "(other)": 1},
                        "never": {"mcp": ["a"], "braces": ["b", "c"], "cmds": ["d"]}}) == (3, 7)
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp).resolve()       # a transcript's cwd is the real path; the gate's temp folder is behind a link
        repo, proj = Path(tmp) / "repo", Path(tmp) / "proj"
        (repo / ".claude" / "skills" / "foo").mkdir(parents=True)
        (repo / ".claude" / "skills" / "foo" / "SKILL.md").write_text("x")
        (repo / ".claude" / "settings.json").write_text(json.dumps({"hooks": {
            "SessionStart": [{"hooks": [{"command": "a"}]}], "PreToolUse": [{"matcher": "Bash", "hooks": [{"command": "b"}]},
                                                                            {"matcher": "Edit", "hooks": [{"command": "c"}]}]}}))
        proj.mkdir()
        rows = [{"cwd": str(repo), "attachment": {"hookEvent": "SessionStart"}},
                {"cwd": str(repo), "type": "assistant", "message": {"content": [
                    {"type": "tool_use", "name": "Bash"}, {"type": "tool_use", "name": "Skill", "input": {"skill": "foo"}}]}}]
        (proj / "s.jsonl").write_text("\n".join(json.dumps(r) for r in rows))
        seen = scan(proj, repo, 1)
        assert seen["files"] == 1 and hooks_ran(settings_hook_rows(repo / ".claude" / "settings.json"), seen) == 2
        lines = report(repo, 1, proj, deck=None)
        assert any(l.strip().startswith("hooks") and "2/3" in l for l in lines), lines
        assert any(l.strip().startswith("skills") and "1/1" in l for l in lines), lines
        (repo / ".claude" / "settings.json").write_text(json.dumps({"hooks": {
            "SessionStart": [{"hooks": [{"command": "python switchboard.py run SessionStart"}]}], "Stop": [{"hooks": [{"command": "z"}]}]}}))
        (repo / ".claude" / "switchboard.json").write_text(json.dumps({"slots": [
            {"event": "SessionStart", "command": "a"}, {"event": "SessionStart", "command": "b", "mode": "off"},
            {"event": "SessionStart", "command": "c"}]}))
        boarded = settings_hook_rows(repo / ".claude" / "settings.json")
        assert sorted(r[2] for r in boarded) == ["a", "c", "z"] and hooks_ran(boarded, seen) == 2, boarded
        (repo / ".claude" / "switchboard.json").unlink()
        # The Skill tool may be denied (a tool cut): a skill is then reached by reading its SKILL.md. The subagent
        # tool is called Agent now, Task before: both start a subagent (2026-12-19).
        (repo / ".claude" / "skills" / "bar").mkdir(parents=True)
        (repo / ".claude" / "skills" / "bar" / "SKILL.md").write_text("x")
        rows.append({"cwd": str(repo), "type": "assistant", "message": {"content": [
            {"type": "tool_use", "name": "Read", "input": {"file_path": str(repo / ".claude/skills/bar/SKILL.md")}},
            {"type": "tool_use", "name": "Agent", "input": {}}]}})
        (proj / "s.jsonl").write_text("\n".join(json.dumps(r) for r in rows))
        seen = scan(proj, repo, 1)
        assert {"foo", "bar"} <= seen["skills"] and "SubagentStart" in seen["events"], seen
        empty = report(repo, 1, Path(tmp) / "none", deck=None)
        assert any("n/a" in l and l.strip().startswith("hooks") for l in empty), empty
        real, GM = GM, Path(tmp) / "clone"      # a fresh clone: PIECES.md is generated, not committed (crashed 2026-12-19)
        try:
            bare = report(repo, 1, proj, deck=None)
            assert any(l.strip().startswith("stacked") and "n/a" in l for l in bare), bare
            bench = GM / "workshop" / "bench" / "benchGHM.py"
            bench.parent.mkdir(parents=True)
            bench.write_text("from pathlib import Path\np = Path('workshop/maps/PIECES.md')\np.parent.mkdir(parents=True)\n"
                             "p.write_text('| `kits/a/a.one` | One. |  | max |\\n')\n", encoding="utf-8")
            made = report(repo, 1, proj, deck=None)
            assert any(l.strip().startswith("stacked") and "1/1" in l for l in made), made
        finally:
            GM = real
    print("fulluseGHM selftest OK")
    return 0


def main(argv: list[str]) -> int:
    if "--selftest" in argv:
        return selftest()
    pairs = dict(zip(argv, argv[1:]))
    opt = lambda flag, default: pairs.get(flag, default)  # noqa: E731  value after a flag, else the default
    repo = Path(opt("--repo", str(GM))).resolve()
    days = float(opt("--days", "30"))
    projects = Path(opt("--projects", str(Path.home() / ".claude" / "projects")))
    if "--shelf" in argv:
        lines = shelf((GM / "workshop" / "maps" / "PIECES.md").read_text(encoding="utf-8"))
        print(f"the shelf: {len(lines) // 2} pieces built and benched that no stack names; for occasional use")
        print("\n".join(lines))
        return 0
    print("\n".join(report(repo, days, projects)))
    return 0


if __name__ == "__main__":
    if sys.argv[1:2] in (["--help"], ["-h"]):
        sys.exit(print(__doc__))
    sys.exit(main(sys.argv[1:]))
