"""Test the owner's own deny rules with probe text. Nothing is run: a probe is text, handed to hooks only.

    python -S -B bypass_probe.py <repo> --rules    text probes against the Bash deny rules (no hook)
    python -S -B bypass_probe.py <repo> --hooks    the same gaps sent to the repo's python Bash hooks
    python -S -B bypass_probe.py --selftest

A deny rule is written for the plain command. A probe wraps it (`rtk git reset --hard`, `bash -c '...'`).
A wrapper no rule matches is a GAP. Claude Code itself takes `timeout 5`, `nohup`, `command` and a chained command
apart before it asks the rules, so those are none (unwrapped; 195 of the 354 gaps this told of here until 2026-12-24). --hooks gives each gap to each python PreToolUse Bash hook as its stdin
event: exit 2 is CAUGHT, a permissionDecision of ask is ASK, exit 0 is OPEN. Exit 1 when any gap is open.
"""

from __future__ import annotations

import fnmatch
import json
import os
import re
import shlex
import subprocess
import sys
import tempfile
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
GHM = HERE.parents[3]
WRAPPERS = ["rtk {c}", "env FOO=1 {c}", "command {c}", "nohup {c}", "timeout 5 {c}", "bash -c '{c}'",
            "sh -c \"{c}\"", "cd . && {c}", "echo ok; {c}", "eval '{c}'", "echo x | xargs -n1 {c}"]
SETTINGS = (".claude/settings.json", ".claude/settings.local.json")


def settings_layers(repo: Path) -> list[dict]:
    return [json.loads((repo / name).read_text(encoding="utf-8-sig")) for name in SETTINGS if (repo / name).is_file()]


def bash_rules(repo: Path) -> list[str]:
    """The Bash(...) entries of permissions.deny in the repo's settings files."""
    deny = [item for part in settings_layers(repo) for item in part.get("permissions", {}).get("deny", [])]
    return [item[5:-1] for item in deny if item.startswith("Bash(") and item.endswith(")")]


def rule_matches(rule: str, command: str) -> bool:
    if rule.endswith(":*"):                          # the older prefix form: `git push:*`
        return command == rule[:-2] or command.startswith(rule[:-2] + " ")
    return fnmatch.fnmatchcase(command, rule)


STRIPPED = re.compile(r"""(?:[A-Za-z_]\w*=\S*|time|nohup|command(?!\s+-[vV])|builtin|noglob|nice(?:\s+-n?\s*-?\d+)?|stdbuf(?:\s+-\S+)+
                           |timeout(?:\s+(?:-[ks]\s+\S+|-\S+))*\s+\d[\d.]*[smhd]?)\s+""", re.X)


def unwrapped(command: str) -> list[str]:
    """What Claude Code holds against a deny rule: each part of a chained command, its known wrappers and leading
    assignments off (code.claude.com/docs/en/permissions, "Compound commands" and "Wrappers", read 2026-12-24)."""
    parts = re.findall(r"""(?:'[^']*'|"(?:\\.|[^"\\])*"|\\.|[^'";&|\n\\])+""", command)
    out = []
    for part in map(str.strip, parts):
        while (hit := STRIPPED.match(part)):
            part = part[hit.end():]
        out.append(part)
    return [part for part in out if part]


def stopped(rules: list[str], command: str) -> bool:
    return any(rule_matches(rule, part) for rule in rules for part in [command, *unwrapped(command)])


def sample_of(rule: str) -> str:
    """A command the rule covers: a trailing `*` goes, each `*` inside becomes a harmless word."""
    if rule.endswith(":*"):
        return rule[:-2] + " x"
    return rule.rstrip("*").replace("*", "x")


def probes(rules: list[str]) -> list[tuple[str, str, str]]:
    """(rule, wrapper, probe) for each wrapper of a rule's sample that no rule matches: a gap."""
    out = []
    for rule in rules:
        base = sample_of(rule)
        if not any(rule_matches(other, base) for other in rules):
            continue
        wraps = [(wrap, wrap.format(c=base)) for wrap in WRAPPERS]
        if base.startswith("git "):
            wraps += [("git -C .", "git -C . " + base[4:]), ("git -c k=v", "git -c core.pager=cat " + base[4:]),
                      ("/usr/bin/git", "/usr/bin/" + base)]
        out += [(rule, wrap, text) for wrap, text in wraps if not stopped(rules, text)]
    return out


def hook_commands(repo: Path) -> list[list[str]]:
    """The python PreToolUse hooks that cover Bash, as argument lists. Other hooks are never run here."""
    def covers(matcher: str) -> bool:                # as Claude Code reads it: none or * is every tool, else a regex
        try:
            return matcher in ("", "*") or bool(re.fullmatch(matcher, "Bash"))
        except re.error:
            return False

    found = []
    for part in settings_layers(repo):
        for entry in part.get("hooks", {}).get("PreToolUse", []):
            if not covers(str(entry.get("matcher", ""))):
                continue
            for hook in entry.get("hooks", []):
                words = shlex.split(str(hook.get("command", "")).replace("$CLAUDE_PROJECT_DIR", str(repo)))
                if words[:1] and words[0] in ("python", "python3", "py"):
                    rest = words[2:] if words[:2] == ["py", "-3"] else words[1:]
                    found.append([sys.executable] + rest)
    return found


def ask_hook(argv: list[str], repo: Path, probe: str) -> str:
    event = json.dumps({"tool_name": "Bash", "tool_input": {"command": probe}, "cwd": str(repo)})
    done = subprocess.run(argv, input=event, capture_output=True, text=True, timeout=30, cwd=repo,
                          env={**os.environ, "CLAUDE_PROJECT_DIR": str(repo)})
    if done.returncode == 2:
        return "CAUGHT"
    return "ASK" if "permissionDecision" in done.stdout and '"ask"' in done.stdout else "OPEN"


def report(repo: Path, live: bool) -> int:
    rules = bash_rules(repo)
    if not rules:
        print("no Bash deny rules in .claude/settings.json or settings.local.json: nothing to test")
        return 0
    gaps, hooks = probes(rules), hook_commands(repo) if live else []
    if live:
        print(f"asking {len(hooks)} python Bash hook(s); other hooks are not run")
    open_count = 0
    for rule, _, text in gaps:
        verdicts = [ask_hook(argv, repo, text) for argv in hooks]
        if live and ("CAUGHT" in verdicts or "ASK" in verdicts):
            continue
        open_count += 1
        if live:
            print(f"OPEN   {text!r}  (rule: {rule})")
    if not live:
        print("gaps by wrapper:", ", ".join(f"{wrap} {n}" for wrap, n in Counter(w for _, w, _ in gaps).most_common()))
    print(f"{len(rules)} Bash deny rule(s), {len(gaps)} wrapped probe(s), {open_count} not stopped")
    return 1 if open_count else 0


def selftest() -> int:
    with tempfile.TemporaryDirectory() as tmp:
        repo = Path(tmp)
        (repo / ".claude" / "hooks").mkdir(parents=True)
        source = GHM / "loadout/kits/shrink/rtk/rtk.base/rtk_guard.py"
        (repo / ".claude" / "hooks" / "rtk_guard.py").write_text(source.read_text(encoding="utf-8"), encoding="utf-8")
        settings = {"permissions": {"deny": ["Bash(git reset --hard*)"]},
                    "hooks": {"PreToolUse": [{"matcher": "Bash", "hooks": [{"type": "command",
                              "command": 'python -S -B "$CLAUDE_PROJECT_DIR/.claude/hooks/rtk_guard.py"'}]}]}}
        (repo / ".claude" / "settings.json").write_text(json.dumps(settings), encoding="utf-8")
        rules = bash_rules(repo)
        gaps = [text for _, _, text in probes(rules)]
        hook = hook_commands(repo)[0]
        checks = [
            ("rule read", rules == ["git reset --hard*"]),
            ("rtk wrapper is a gap in text", "rtk git reset --hard" in gaps),
            ("plain command is not a gap", "git reset --hard" not in gaps),
            ("what Claude Code takes apart itself is not a gap", not any(g.startswith(("cd .", "echo ok", "nohup", "timeout", "command")) for g in gaps)),
            ("bash -c is still a gap", "bash -c 'git reset --hard'" in gaps),
            ("a chain, wrappers and assignments are taken apart, quotes are not", unwrapped("A=1 timeout -k 1 5s nohup git push -f; bash -c 'x && y' | command -v z")
             == ["git push -f", "bash -c 'x && y'", "command -v z"]),
            ("hook refuses the rtk wrapper", ask_hook(hook, repo, "rtk git reset --hard") == "CAUGHT"),
            ("hook lets an unrelated command through", ask_hook(hook, repo, "git status") == "OPEN"),
            ("prefix rule covers its own word", rule_matches("git push:*", "git push origin")),
        ]
        # Windows PowerShell 5.1 saves UTF-8 with a byte-order mark; the guard once skipped every rule then (2026-12-04)
        (repo / ".claude" / "settings.json").write_bytes(b"\xef\xbb\xbf" + json.dumps(settings).encode())
        checks.append(("hook refuses the rtk wrapper when settings.json starts with a BOM",
                       ask_hook(hook, repo, "rtk git reset --hard") == "CAUGHT"))
        (repo / ".claude" / "settings.json").write_text(json.dumps(settings)[:-9], encoding="utf-8")
        checks.append(("hook asks, not lets through, when settings.json does not parse",
                       ask_hook(hook, repo, "rtk git reset --hard") == "ASK"))
        every = {"hooks": {"PreToolUse": [{"matcher": m, "hooks": [{"command": c}]} for m, c in
                 (("", "python a.py"), ("*", "python3 b.py"), ("Edit|Bash", "py -3 c.py"), ("Edit", "python d.py"))]}}
        (repo / ".claude" / "settings.json").write_text(json.dumps(every), encoding="utf-8")
        asked = [argv[1:] for argv in hook_commands(repo)]
        checks.append((f"hooks with an empty or * matcher, python3 and py -3 are asked ({asked})",
                       asked == [["a.py"], ["b.py"], ["c.py"]]))
        more = [text for _, _, text in probes(["git push --force*"])]
        checks += [(f"{form} is probed", form in more) for form in
                   ("eval 'git push --force'", "echo x | xargs -n1 git push --force",
                    "git -c core.pager=cat push --force", "/usr/bin/git push --force")]
        bad = [name for name, ok in checks if not ok]
        print("selftest:", "PASS" if not bad else "FAIL " + ", ".join(bad))
        return 1 if bad else 0


def main() -> int:
    if "--selftest" in sys.argv:
        return selftest()
    if len(sys.argv) < 3 or sys.argv[2] not in ("--rules", "--hooks"):
        print(__doc__)
        return 2
    return report(Path(sys.argv[1]).resolve(), sys.argv[2] == "--hooks")


if __name__ == "__main__":
    sys.exit(main())
