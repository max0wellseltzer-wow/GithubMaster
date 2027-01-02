"""design.gate: a new waiver of a design rule is refused once, then put to the owner.

    UserPromptSubmit and PreToolUse (Write|Edit|MultiEdit|Bash|PowerShell|Monitor) hook:  python -S -B .claude/hooks/design_gate.py
    python design_gate.py --selftest

A design checker (impeccable, stylelint) is only a check while the session it judges cannot switch it off. Both let
the checked file waive itself with a comment, and impeccable's own hook prints the command that suppresses a finding.
A session that meets a finding can then make the report clean without changing the page. cut.ask's rule is used here
for that: the first try is refused, the same waiver tried again goes to Claude Code's permission prompt ("ask").

Watched (a NEW waiver only; moving, rewording or narrowing one already there passes):

    a comment      impeccable-disable, -disable-line, -disable-next-line, or the stylelint-disable three, added to a
                   page, style or component file; a rule added to such a comment, or no rule named (= all of them)
    the config     an entry added to ignoreRules, ignoreFiles or ignoreValues, or "enabled" turned to false, in
                   .impeccable/config.json or config.local.json
    the command    impeccable (or hook-admin.mjs) with ignore-rule, ignore-file, ignore-value, off, or
                   `ignores add-rule|add-file|add-value`, run from a shell

A prompt from the owner with a line that starts with `waive: ok` lets them through for that turn. GHM_CUT_SECOND=refuse
(guide.yes) refuses the second try too. Where permissions are bypassed the question may not be shown.
Not seen: a config written by a shell redirect or a script, a waiver in a Markdown or Python file, other checkers'
comments. Silent on everything else. No model, no network; one small JSON file in the git folder (design-gate.json).
The waiver syntax is read from impeccable (Apache-2.0); no code of it is used.
"""

from __future__ import annotations

import json
import os
import re
import shlex
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)]
if not (HERE / "hookkit.py").is_file() and HERE.parent.name != ".claude":      # beside decides; in GithubMaster the kit's folder
    sys.path += [str(p / "kits") for p in HERE.parents if p.name == "loadout"][:1]
import hookkit as kit  # noqa: E402

STATE, SESSIONS = "design-gate.json", 20
OK = re.compile(r"^\s*waive:\s*ok\b", re.I | re.M)
PAGES = {".css", ".scss", ".sass", ".less", ".html", ".htm", ".jsx", ".tsx", ".js", ".ts", ".mjs", ".vue", ".svelte", ".astro",
         ".php", ".erb", ".jsp"}
# The comment opener is asked for, so a string or a sentence that only names the directive is no waiver.
COMMENT = re.compile(r"(?:/\*|//|<!--|\{#|<%--)[ \t*]*\b(impeccable|stylelint)-(disable-next-line|disable-line|disable)\b([^\n\r]*)", re.I)
CLOSER = re.compile(r"(?:\*/|-->|#\}|--%>).*$")
REASON = re.compile(r"\s+--\s+|:\s|\s—\s")
LISTS = ("ignoreRules", "ignoreFiles", "ignoreValues")
CONFIG = re.compile(r"(^|/)\.impeccable/config(\.local)?\.json$")
RUNNERS = {"npx", "node", "bun", "bunx", "pnpm", "yarn", "dlx", "exec", "sudo", "env", "command", "time", "nohup", "sh", "bash"}
TOOL = re.compile(r"^(impeccable(-engine)?(@[\w.^~-]+)?(\.cmd|\.exe|\.js)?|hook-admin(\.mjs)?)$", re.I)
NAMED = re.compile(r"impeccable|hook-admin", re.I)          # shlex is slow on long lines: skip those naming neither
ACTIONS = {"ignore-rule", "ignore-file", "ignore-value", "off", "add-rule", "add-file", "add-value"}


def waivers(text: str) -> Counter:
    """Each (tool, kind, rule) the text's comments switch off; no rule named is "*", all of them."""
    found = Counter()
    for tool, kind, rest in COMMENT.findall(text):
        rules = REASON.split(CLOSER.sub("", rest).strip(), maxsplit=1)[0]
        for rule in re.split(r"[\s,]+", rules.strip()) if rules.strip() else ["*"]:
            found[(tool.lower(), kind.lower(), rule.lower())] += 1
    return found


def entries(value, key: str = "") -> Counter:
    """Every waiver a config holds, wherever it nests: list entries under LISTS, and each "enabled": false."""
    found = Counter()
    if isinstance(value, dict):
        for name, inner in value.items():
            if name in LISTS and isinstance(inner, list):
                found.update(f"{name} {json.dumps(one, sort_keys=True)}" for one in inner)
            elif name == "enabled" and inner is False:
                found[f"{key or 'hook'}.enabled false"] += 1
            else:
                found += entries(inner, name)
    return found


def file_around(ev: dict, path: Path) -> tuple[str, str] | None:
    """The whole file before and after a Write, Edit or MultiEdit; None when it cannot be read."""
    ask = ev.get("tool_input") or {}
    try:
        old = path.read_text(encoding="utf-8", errors="replace") if path.is_file() else ""
    except OSError:
        return None
    if ev.get("tool_name") == "Write":
        return old, str(ask.get("content") or "")
    new = old
    for one in ask.get("edits") if ev.get("tool_name") == "MultiEdit" else [ask]:
        if not isinstance(one, dict):
            continue
        a, b = str(one.get("old_string") or ""), str(one.get("new_string") or "")
        if a and a in new:
            new = new.replace(a, b) if one.get("replace_all") else new.replace(a, b, 1)
    return old, new


def from_edit(ev: dict, top: Path) -> list:
    name = str((ev.get("tool_input") or {}).get("file_path") or "")
    config = CONFIG.search(name.replace("\\", "/"))
    if not config and Path(name).suffix.lower() not in PAGES:
        return []
    got = file_around(ev, Path(name) if Path(name).is_absolute() else top / name)
    if not got:
        return []
    if config:
        try:
            old, new = (entries(json.loads(text)) if text.strip() else Counter() for text in got)
        except (ValueError, RecursionError):
            return []
        return [f"{Path(name).name}: {one}" for one in sorted(new - old)]
    if "-disable" not in got[1].lower():
        return []
    new = waivers(got[1]) - waivers(got[0])
    return [f"{Path(name).name}: {tool}-{kind} {rule}" for tool, kind, rule in sorted(new)]


def simple_commands(command: str):
    """The words of each simple command of a shell text; a quoted | or ; stays inside its word."""
    for line in command.split("\n"):
        lexer = shlex.shlex(line, posix=True, punctuation_chars=True)
        lexer.whitespace_split = True
        try:
            tokens = list(lexer)
        except ValueError:
            continue
        words: list = []
        for token in tokens + [";"]:
            if set(token) <= set(";&|()"):
                yield words
                words = []
            else:
                words.append(token)


def from_command(command: str) -> list:
    """The suppression commands a shell line runs (a line that only mentions one, in echo or grep, runs none)."""
    out = []
    if not NAMED.search(command):
        return out
    for words in simple_commands(kit.code_of(command)):
        for at, word in enumerate(words):
            if TOOL.match(word.replace("\\", "/").rsplit("/", 1)[-1]):
                rest = words[at + 1:]
                if rest[:1] in (["hooks"], ["ignores"]):
                    rest = rest[1:]
                if rest and rest[0] in ACTIONS:
                    out.append("runs impeccable " + " ".join(rest[:3]))
                break
            if not (word in RUNNERS or word.startswith("-") or re.match(r"\w+=", word)):
                break
    return out


def reply(ev: dict) -> dict | None:
    given = ev.get("tool_input")
    ev = kit.as_bash({**ev, "tool_input": given if isinstance(given, dict) else {}})
    sid = str(ev.get("session_id") or "")
    asked = ev.get("hook_event_name") == "UserPromptSubmit"
    found = []
    if not asked:
        found = from_command(kit.command(ev)) if ev.get("tool_name") == "Bash" else from_edit(ev, kit.root(ev))
        if not found:
            return None
    top = kit.root(ev)
    state = kit.load(top, STATE)
    allowed, seen = state.get("ok") or {}, state.get("seen") or {}

    def keep() -> None:
        kit.save(top, STATE, {"ok": dict(list(allowed.items())[-SESSIONS:]), "seen": dict(list(seen.items())[-SESSIONS:])})

    if asked:
        on = bool(OK.search(kit.prompt(ev)))
        if on != bool(allowed.pop(sid, False)):
            if on:
                allowed[sid] = True
            keep()
        return kit.context("UserPromptSubmit", "[design.gate] The owner allowed new design waivers for this turn only.") if on else None
    if allowed.get(sid):
        return None
    said, key = "; ".join(found[:6]), "\n".join(found)
    mine = seen.pop(sid, [])
    if key in mine and os.environ.get("GHM_CUT_SECOND", "").lower() != "refuse":
        seen[sid] = mine
        return {"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "ask",
                                       "permissionDecisionReason": f"[design.gate] SECOND TRY: this switches a design check off: {said}. "
                                       "Allow only if you want the finding hidden; deny and fix the page instead."}}
    seen[sid] = (mine + [key])[-50:]
    keep()
    return kit.deny(f"[design.gate] REFUSED: this switches a design check off: {said}. Fix what the check found instead. "
                    "If it is a false alarm or meant, tell the owner in one line and try once more (it goes to their "
                    "permission prompt), or have them type a line starting `waive: ok`.")


def selftest() -> int:
    os.environ.pop("GHM_CUT_SECOND", None)
    top = kit.sandbox()
    (top / "a.css").write_text("/* impeccable-disable-next-line side-tab, bounce-easing: brand */\n.a{top:0}\n", encoding="utf-8")
    (top / ".impeccable").mkdir()
    config = top / ".impeccable" / "config.json"
    config.write_text('{"detector":{"ignoreRules":["side-tab"]}}', encoding="utf-8")

    bad, css, cfg = [], str(top / "a.css"), str(config)
    new = {"file_path": str(top / "p.html"), "content": "<!-- impeccable-disable * -->\n"}
    waive = [("Edit", {"file_path": css, "old_string": ".a{top:0}", "new_string": ".a{top:0} /* impeccable-disable-line */"}),
             ("Edit", {"file_path": css, "old_string": "side-tab, bounce-easing", "new_string": "side-tab, bounce-easing, low-contrast"}),
             ("Write", {"file_path": str(top / "c.tsx"), "content": "{/* stylelint-disable */}\n"}),
             ("Write", {"file_path": cfg, "content": '{"detector":{"ignoreRules":["side-tab","*"]}}'}),
             ("Write", {"file_path": cfg, "content": '{"detector":{"ignoreRules":["side-tab"]},"hook":{"enabled":false}}'}),
             ("Bash", {"command": "npx impeccable@4.13.22 ignores add-value overused-font Inter"}),
             ("Bash", {"command": "cd web && '/home/u/.impeccable/bin/impeccable' hooks ignore-rule side-tab --reason x"}),
             ("Bash", {"command": "node .claude/skills/impeccable/scripts/hook-admin.mjs off"}),
             ("PowerShell", {"command": "impeccable ignores add-file src/a.css"}),
             ("Bash", {"command": "true;impeccable ignores add-value side-tab 'a|b;c'"})]
    quiet = [("Edit", {"file_path": css, "old_string": ": brand", "new_string": ": the brand stripe"}),
             ("Edit", {"file_path": css, "old_string": "side-tab, bounce-easing", "new_string": "side-tab"}),
             ("Write", {"file_path": str(top / "n.md"), "content": "<!-- impeccable-disable * -->"}),
             ("Write", {"file_path": str(top / "d.js"), "content": "const hint = 'add impeccable-disable to waive';\n"}),
             ("MultiEdit", {"file_path": str(top / "c.tsx"), "edits": [{"old_string": "", "new_string": "x"}]}),
             ("Write", {"file_path": cfg, "content": '{"detector":{"ignoreRules":[]},"hook":{"enabled":true}}'}),
             ("Write", {"file_path": cfg, "content": "not json"}),
             ("Bash", {"command": "grep -rn 'impeccable hooks ignore-value' docs"}),
             ("Bash", {"command": "echo 'run impeccable ignores add-value x y'"}),
             ("Bash", {"command": "npx impeccable detect --json src"}),
             ("Bash", {"command": "cat > notes.md <<'E'\nimpeccable off\nE"}),
             ("Bash", {"command": "impeccable ignores list"})]
    # what to say when it is wrong | what the event answers | session | tool | its input | words typed first | GHM_CUT_SECOND
    steps = [("first try not refused", "deny", "s", "Write", new, "", ""), ("second try not asked", "ask", "s", "Write", new, "", ""),
             ("guide.yes: second try not refused", "deny", "s", "Write", new, "", "refuse"),
             *[(f"waiver passed: {given}", "deny", f"w{i}", name, given, "", "") for i, (name, given) in enumerate(waive)],
             *[(f"spoke on an honest call: {given}", "", "q", name, given, "", "") for name, given in quiet],
             ("`waive: ok` did not allow", "", "o", "Write", new, "waive: ok, the stripe is the brand", ""),
             ("the allowance outlived its turn", "deny", "o", "Write", new, "now the footer", "")]
    for wrong, want, sid, name, given, typed, second in steps:
        ev = {"cwd": str(top), "session_id": sid}
        if typed:
            heard = reply({**ev, "hook_event_name": "UserPromptSubmit", "prompt": typed})
            bad += ["`waive: ok` not acknowledged"] * (typed.startswith("waive: ok") and heard is None)
        os.environ.update({"GHM_CUT_SECOND": second} if second else {})
        answer = reply({**ev, "hook_event_name": "PreToolUse", "tool_name": name, "tool_input": given}) or {}
        os.environ.pop("GHM_CUT_SECOND", None)
        bad += [wrong] * (answer.get("hookSpecificOutput", {}).get("permissionDecision", "") != want)
    return kit.report("design.gate", bad)


if __name__ == "__main__":
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else kit.run(reply)
