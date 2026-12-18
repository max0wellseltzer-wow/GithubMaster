"""allowmine.py: a read-only permission allowlist mined from the Claude Code transcripts on this machine.

    python -B allowmine.py [--projects <dir>] [--min N] [--json]     report (default ~/.claude/projects, N=3)
    python -B allowmine.py --selftest

Idea #46 (2026-12-18): the built-in /fewer-permission-prompts scans one session's transcripts interactively; this
reads every transcript (main sessions and subagents) and ranks each read-only Bash prefix and read-style MCP tool by
how often it was called. A shell command counts only when every part (split at |, &&, ||, ;) starts with a
read-only program (READ, or git with a read-only subcommand) and nothing is written by a redirect; its rule is
`Bash(<program>:*)` (git: `Bash(git <sub>:*)`). An MCP tool counts when its last word starts with a read verb
(get, list, read, query, search, find, show, describe, view). It writes nothing: --json prints
{"permissions": {"allow": [...]}} for the owner to put in a preset (settings go only through settings_merge).
"""

from __future__ import annotations

import json
import re
import sys
from collections import Counter
from pathlib import Path

READ = {"ls", "cat", "head", "tail", "grep", "rg", "find", "wc", "pwd", "echo", "which", "file", "stat", "du", "df",
        "tree", "sort", "uniq", "cut", "diff", "jq", "date", "env", "printenv", "basename", "dirname", "realpath"}
GIT_READ = {"status", "log", "diff", "show", "branch", "rev-parse", "remote", "ls-files", "blame", "describe", "tag"}
VERBS = ("get", "list", "read", "query", "search", "find", "show", "describe", "view")
SPLIT = re.compile(r"\|\||&&|;|\|")


def rule(command: str) -> str | None:
    """The allow rule a read-only command earns, else None."""
    if re.search(r"(?<![0-9&])>|>>|\$\(|`", command):      # a redirect or a substitution may write or run anything
        return None
    rules = set()
    for part in SPLIT.split(command):
        words = part.strip().split()
        while words and re.match(r"^\w+=", words[0]):         # VAR=value before the program
            words.pop(0)
        if not words:
            continue
        program = words[0].rsplit("/", 1)[-1]
        if program == "git" and len(words) > 1 and words[1] in GIT_READ:
            rules.add(f"Bash(git {words[1]}:*)")
        elif program in READ and not (program == "find" and re.search(r"-(delete|exec|ok)\b", part)):
            rules.add(f"Bash({program}:*)")
        else:
            return None
    return " ".join(sorted(rules)) if rules else None


def calls(projects: Path):
    for path in sorted(projects.rglob("*.jsonl")) if projects.is_dir() else []:
        try:
            handle = open(path, encoding="utf-8", errors="replace")
        except OSError:
            continue
        with handle:
            for text in handle:
                if '"tool_use"' not in text:
                    continue
                try:
                    row = json.loads(text)
                except ValueError:
                    continue
                message = row.get("message") if isinstance(row, dict) else None
                for part in message.get("content") or [] if isinstance(message, dict) and isinstance(message.get("content"), list) else []:
                    if isinstance(part, dict) and part.get("type") == "tool_use":
                        yield str(part.get("name", "")), part.get("input") or {}


def mine(projects: Path) -> Counter:
    counts = Counter()
    for name, given in calls(projects):
        if name == "Bash" and isinstance(given, dict):
            found = rule(str(given.get("command", "")))
            for one in (found or "").split(" Bash("):
                if one:
                    counts[one if one.startswith("Bash(") else "Bash(" + one] += 1
        elif name.startswith("mcp__") and name.rsplit("__", 1)[-1].split("_")[0] in VERBS:
            counts[name] += 1
    return counts


def main(argv: list) -> int:
    projects = Path(argv[argv.index("--projects") + 1]) if "--projects" in argv[:-1] else Path.home() / ".claude" / "projects"
    least = int(argv[argv.index("--min") + 1]) if "--min" in argv[:-1] else 3
    ranked = [(r, n) for r, n in mine(projects).most_common() if n >= least]
    if "--json" in argv:
        print(json.dumps({"permissions": {"allow": [r for r, _ in ranked]}}, indent=1))
        return 0
    print("".join(f"  {n:5}  {r}\n" for r, n in ranked), end="")
    print(f"ALLOWMINE: {len(ranked)} read-only rules asked {least}+ times in {projects}")
    return 0


def selftest() -> int:
    import tempfile
    bad = []
    cases = {"git status": "Bash(git status:*)", "ls -la | head -5": "Bash(head:*) Bash(ls:*)",
             "cat a > b": None, "rm -rf x": None, "git push": None, "find . -delete": None,
             "grep x $(rm y)": None, "LC_ALL=C sort f": "Bash(sort:*)", "ls 2>/dev/null": "Bash(ls:*)",
             "wc -l f && git log -3": "Bash(git log:*) Bash(wc:*)"}
    for command, want in cases.items():
        bad += [f"{command!r}: wanted {want}, got {rule(command)}"] * (rule(command) != want)
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp) / "proj" / "s1" / "subagents"
        folder.mkdir(parents=True)
        use = lambda name, given: {"type": "assistant", "message": {"content": [  # noqa: E731
            {"type": "tool_use", "name": name, "input": given}]}}
        rows = [use("Bash", {"command": "git status"})] * 4 + [use("Bash", {"command": "rm x"})] * 5 + \
               [use("mcp__graph__get_node", {})] * 3 + [use("mcp__docs__write_page", {})] * 3 + [use("Bash", {"command": "ls"})]
        (folder / "a.jsonl").write_text("\n".join(json.dumps(r) for r in rows) + "\nnot json\n", encoding="utf-8")
        got = mine(Path(tmp))
        bad += [f"mined {dict(got)}"] * (dict(got) != {"Bash(git status:*)": 4, "mcp__graph__get_node": 3, "Bash(ls:*)": 1})
        bad += ["an empty folder mined something"] * bool(mine(Path(tmp) / "none"))
    for item in bad:
        print("  " + item)
    print("allowmine FAILED" if bad else "allowmine OK")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(selftest() if sys.argv[1:2] == ["--selftest"] else main(sys.argv[1:]))
