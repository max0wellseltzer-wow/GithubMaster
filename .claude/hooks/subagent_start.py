"""SubagentStart hook: tell a subagent what the session that started it was told. Installed by
subagents.base as .claude/hooks/subagent_start.py. Standard library only.

A subagent starts with none of it: not the house rules, not what already exists, not what the vault is
for, not what is waiting on Max. It is the unaware instance, inside the session. This hook runs the
workspace's own SessionStart hooks and hands their output to the subagent as context. So a subagent is
told what the session was, by the same hooks: no rule is written a second time here, and a piece added
later reaches subagents without this file changing. Each hook's output is cut at EACH bytes and the whole
at CAP, because every subagent pays for it.

Told once, in order of worth, with no side effects: a script registered twice (its loadout copy and its
.claude/hooks copy) runs once, keyed on its file name and arguments; a block two hooks print alike is told
once; the preset's rules come first, then the card index, then the state packet, then the rest, so a cut at
CAP takes the least of it; lines meant for the session that started (RTK savings, the doctor's report) are
left out, and the doctor, all of whose lines are such, is not run at all (16.9 s a helper against 0.7 s, same text,
2026-12-24); a group whose matcher names another source (compact) is not run. Hooks run with GHM_SUBAGENT=1,
so the ones that write state (the doctor's told stamp, a graph rebuild) can leave it alone. A lean-reader or
Explore agent gets the card index only. Any other part (kind "other": notices, fault lists, reminders) is
given as its first line only, at most HEADLINE bytes: the subagent learns it exists, the owner's detail stays
with the owner (idea #11, 2026-12-18: 4,058 B fed '{}' before, measured after in build-A.md). What the hooks said is kept TTL seconds (GHM_SUBAGENT_CACHE,
default 60, 0 for none) per settings file and mtime, so a fan-out runs them once.

    --selftest
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import shlex
import subprocess
import sys
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve()
ROOT = next((p for p in HERE.parents if (p / ".git").exists() or (p / ".claude").is_dir()), HERE.parent)   # copied, or where it lives
CAP = 4_000
EACH = 1_600
HEADLINE = 300   # an "other" part is told as its first line, cut here


def ttl() -> float:
    """GHM_SUBAGENT_CACHE in seconds (default 60, 0 for none); a value that is not a number keeps the default."""
    try:
        return float(os.environ.get("GHM_SUBAGENT_CACHE", "60") or 0)
    except ValueError:
        return 60.0


TTL = ttl()   # seconds the heard parts are kept; 0 runs the hooks every time
ORDER = ["preset", "cards", "memory", "packet", "other"]   # in order of worth: what is cut at CAP is the least of it
# Agent types that look things up get the card index only; apex agents carry their own rules in their body, so the
# preset's again is paid twice. Agents that never work in the repo get nothing: claude-code-guide reads Claude Code's
# docs on the web, statusline-setup edits ~/.claude settings. Every subagent pays CAP (about 1,000 tokens), and the
# one quality signal for the hook (cost per right, 0.42 with vs 0.54 without, workshop/research lace-1) is from the
# repo work those agents do not do.
FOR_TYPE = {"lean-reader": {"cards", "memory"}, "Explore": {"cards"}, "apex-reader": {"cards", "memory"},
            "apex-worker": {"cards", "memory"},        # memory: Max 2026-12-18, quality and recall with the savings
            "claude-code-guide": set(), "statusline-setup": set()}
MAIN_ONLY = ("RTK is on:", "doctorGHM:", "readyGHM:", "The code graph was rebuilt", "The code graph is rebuilding",
             "This worktree's code graph is being built", "[compact.rejected:")   # lines for the session that started, not a subagent (readyGHM: "tell Max", which a subagent cannot; -245 B, 2026-12-18)
NOT_RUN = ("subagent_start.py", "doctorGHM.py", "readyGHM.py")   # this hook itself; and those whose every line is MAIN_ONLY,
# run only to be thrown away (the doctor held each helper's start for 11 s in GithubMaster itself, 2026-12-26)
HEAD = ("What the session that started this subagent was told about the workspace at its own start "
        "(a subagent is not shown it otherwise):\n")


def clip(text: str, limit: int, more: str = "") -> str:
    """At most `limit` bytes, cut after a whole line, the note saying where the rest is counted inside the limit
    (as OpenAI Codex budgets its "Full hook output saved to" footer first: hooks/src/output_spill.rs)."""
    raw = text.encode()
    if len(raw) <= limit:
        return text
    tail = f"\n(cut; the whole of it: {more})" if more else "\n(cut)"
    kept = raw[:max(0, limit - len(tail.encode()))].decode(errors="ignore")
    return (kept.rsplit("\n", 1)[0] if "\n" in kept else kept) + tail


def sub_key(command: str) -> tuple:
    """What makes two hook commands the same hook: the script's file name and its arguments, wherever the copy
    lives (.claude/hooks/x.py and loadout/kits/.../x.py are one hook, x.py --start and x.py hook are not)."""
    try:
        words = shlex.split(command.replace("$CLAUDE_PROJECT_DIR", ROOT.as_posix()))
    except ValueError:
        return (command,)
    at = next((i for i, word in enumerate(words) if word.endswith(".py")), None)
    if at is None:
        return tuple(words)
    return (Path(words[at]).name, *(Path(w).name if w.replace("\\", "/").startswith(ROOT.as_posix()) else w for w in words[at + 1:]))


def matches(group: dict, source: str = "startup") -> bool:
    """A SessionStart group whose matcher names another source (compact, resume) is not run for a subagent."""
    matcher = str(group.get("matcher") or "")
    if matcher in ("", "*"):
        return True
    try:
        return re.fullmatch(f"(?:{matcher})", source) is not None
    except re.error:
        return False


def part_kind(text: str, script: str) -> str:
    if text.startswith("PRESET "):
        return "preset"
    if text.startswith("@ ") or text.startswith("This repo has a card index"):
        return "cards"
    if script == "memory.py":
        return "memory"
    if script == "state_packet.py":
        return "packet"
    return "other"


def split(text: str) -> list[str]:
    """One hook may print more than one thing (fractal.py prints the root card and then the preset's rules):
    each starts its own part, so each is cut and ordered on its own and a long card never cuts the rules."""
    out, block = [], []
    for line in text.splitlines():
        if line.startswith("PRESET ") and block:
            out.append("\n".join(block).strip())
            block = []
        block.append(line)
    out.append("\n".join(block).strip())
    return [part for part in out if part]


LISTS = ("settings.json", "settings.local.json", "switchboard.json", "startpack.txt")   # where start hooks are listed


def start_commands(settings: dict) -> list[dict]:
    """[{matcher, command}] for each SessionStart hook the workspace runs, from hookkit.hooks_in_force: the settings,
    the switchboard's slots that are not off and the start list, less the lines that only run those two. Read alone,
    the settings name one runner and a subagent was told almost nothing (2026-12-18). hookkit.py is beside this
    file where a kit put it and in kits/ where this lives; where it is in neither, the settings alone are read."""
    place = next((p for p in (HERE.parent, *HERE.parents[1:4]) if (p / "hookkit.py").is_file()), None)
    if place is None:
        return [{"matcher": group.get("matcher"), "command": hook.get("command")}
                for group in settings.get("hooks", {}).get("SessionStart", []) for hook in group.get("hooks", [])]
    if str(place) not in sys.path:
        sys.path.insert(0, str(place))
    import hookkit
    return [row for row in hookkit.hooks_in_force(ROOT, "SessionStart") if not row["runner"]]


def heard(settings: dict, event: dict) -> list[tuple[str, str, str]]:
    """(kind, text, command) for each thing the workspace's SessionStart hooks say, each hook run once."""
    payload = json.dumps(dict(event, hook_event_name="SessionStart", source="startup"))
    env = dict(os.environ, CLAUDE_PROJECT_DIR=ROOT.as_posix(), GHM_SUBAGENT="1")
    ran, jobs = set(), []
    for row in start_commands(settings):
        command = str(row.get("command") or "").strip()
        key = sub_key(command)
        if not matches(row) or not command or not key or any(name in command for name in NOT_RUN) or key in ran:
            continue                              # a hook registered twice (two copies of one script) runs once
        ran.add(key)
        jobs.append((command, key))

    def one(job: tuple[str, tuple]) -> list[tuple[str, str, str]]:
        command, key = job
        try:
            done = subprocess.run(shlex.split(command.replace("$CLAUDE_PROJECT_DIR", ROOT.as_posix())),
                                  input=payload, capture_output=True, text=True, cwd=ROOT, env=env, timeout=20,
                                  encoding="utf-8", errors="replace")
        except (OSError, ValueError, subprocess.TimeoutExpired):
            return []                             # a hook that cannot run tells the subagent nothing; it never stops it
        text = done.stdout.strip()
        if text.startswith("{"):                  # a hook may answer in JSON instead of plain text
            try:
                text = json.loads(text).get("hookSpecificOutput", {}).get("additionalContext") or ""
                # a JSON answer with only a systemMessage was for the owner, never for a model (brain, 2026-12-06)
            except ValueError:
                pass                              # not JSON after all: plain text that starts with {
            except AttributeError:
                text = ""                         # JSON not in the hook answer's shape: told to no subagent, owner lines and all
        text = "\n".join(line for line in text.splitlines() if not line.startswith(MAIN_ONLY)).strip()
        return [(part_kind(part, key[0]), part, command) for part in split(text)]

    # Side by side, as Claude Code runs one event's hooks: the wait is the slowest hook, not their sum (12 hooks
    # one after another took 4.4 s, and 42 s while a graph rebuilt, 2026-12-05). The parts keep settings order.
    with ThreadPoolExecutor(max(1, min(8, len(jobs)))) as pool:
        parts = [part for found in pool.map(one, jobs) for part in found]
    return parts


def cached(settings_file: Path, settings: dict, event: dict) -> list:
    """The parts, heard at most once per TTL seconds for one settings file: a fan-out of ten subagents runs the
    workspace's hooks once, not ten times. The cache is keyed on the workspace and the mtime of each file that
    lists start hooks (LISTS)."""
    if TTL <= 0:
        return heard(settings, event)
    stamp = " ".join(str(f.stat().st_mtime_ns) if f.is_file() else "-" for f in map(settings_file.with_name, LISTS))
    where = ROOT.as_posix() + "\n" + str(event.get("cwd") or "")   # a subagent in a worktree hears that worktree's card
    spot = Path(tempfile.gettempdir()) / ("ghm-subagent-" + hashlib.sha1(where.encode()).hexdigest()[:12] + ".json")
    try:
        kept = json.loads(spot.read_text(encoding="utf-8"))
        if kept.get("mtime") == stamp and time.time() - float(kept.get("at", 0)) < TTL:
            return [tuple(part) for part in kept["parts"]]
    except (OSError, ValueError, KeyError, TypeError):
        pass
    parts = heard(settings, event)
    try:
        spot.write_text(json.dumps({"mtime": stamp, "at": time.time(), "parts": parts}), encoding="utf-8")
    except OSError:
        pass
    return parts


RECALL = ("MEMORY (what earlier sessions learned; the titles below are the newest): before you conclude, "
          "`python .claude/hooks/memory.py search <words>` prints the notes that match. Saving a note is the main session's.")


def for_subagent(kind: str, text: str) -> str:
    """A part as a subagent needs it. memory: how to search, and the titles of what was learned; how to add a note
    and the [working] lines (the main session's own open tasks) are left out. other: its first line only."""
    if kind == "memory":
        return "\n".join([RECALL] + [line for line in text.splitlines()[1:] if not line.startswith(("[working]", "(cut"))])
    return clip(text.splitlines()[0], HEADLINE) if kind == "other" else text


def told(event: dict) -> str:
    settings_file = ROOT / ".claude" / "settings.json"
    try:
        settings = json.loads(settings_file.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return ""
    wanted = FOR_TYPE.get(str(event.get("agent_type") or ""))
    seen, kept = set(), []
    for kind, text, command in sorted(cached(settings_file, settings, event), key=lambda part: ORDER.index(part[0])):
        if text in seen or (wanted is not None and kind not in wanted):
            continue                              # the same block printed by two hooks is told once
        seen.add(text)
        text = for_subagent(kind, text)
        kept.append(clip(text, EACH, "echo '{}' | " + command.replace("$CLAUDE_PROJECT_DIR", ROOT.as_posix())))
    return clip("\n\n".join(kept), CAP)


def selftest() -> int:
    global ROOT
    global TTL
    problems, TTL = [], 0
    mem = for_subagent("memory", "MEMORY: add `x`\n[working] mine\n[facts] a fact\n(cut; run list)")
    problems += ["memory for a subagent is not search + learned titles"] * (mem != RECALL + "\n[facts] a fact")
    problems += ["an other part is not its first line"] * (for_subagent("other", "a\nb") != "a")
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        ROOT = Path(tmp).resolve()
        say = lambda text: {"hooks": [{"type": "command", "command": f'python -S -B -c "print({text!r})"'}]}
        (ROOT / ".claude").mkdir()
        (ROOT / "owner.py").write_text("import json\nprint(json.dumps({'systemMessage': 'FOR THE OWNER ONLY'}))\n", encoding="utf-8")
        (ROOT / "odd.py").write_text("import json\nprint(json.dumps({'systemMessage': 'FOR THE OWNER ONLY', 'hookSpecificOutput': 'x'}))\n",
                                     encoding="utf-8")
        (ROOT / ".claude/settings.json").write_text(json.dumps({"hooks": {"SessionStart": [
            {"hooks": [{"type": "command", "command": 'python -S -B "$CLAUDE_PROJECT_DIR/owner.py"'}]},
            {"hooks": [{"type": "command", "command": 'python -S -B "$CLAUDE_PROJECT_DIR/odd.py"'}]},
            say("RULE ONE"), say("RULE TWO"), say("x" * 5000), {"hooks": [{"type": "command", "command": "no-such-program-here"}]},
            {"hooks": [{"type": "command", "command": 'python -S -B "$CLAUDE_PROJECT_DIR/.claude/hooks/subagent_start.py"'}]},
            {"hooks": [{"type": "command", "command": "   "}]},
        ]}}), encoding="utf-8")
        text = told({"agent_type": "lean-worker"})
        if not 0 <= text.find("RULE ONE") < text.find("RULE TWO"):
            problems.append("the parts are not in the settings' order")
        if "FOR THE OWNER ONLY" in text:
            problems.append("a JSON answer with only a systemMessage (for the owner) reached the subagent")
        if "RULE ONE" not in text:
            problems.append("a SessionStart hook's output did not reach the subagent")
        if len(text.encode()) > CAP or "x" * (EACH + 50) in text:
            problems.append("the output was not cut, or went over CAP")
        lines = "\n".join(f"line {i} " + "y" * 40 for i in range(200))
        cut = clip(lines, EACH, "python hook.py")
        if len(cut.encode()) > EACH or "(cut; the whole of it: python hook.py)" not in cut:
            problems.append("a cut part went over its limit or does not say where the rest is")
        if any(not row.startswith("line ") or len(row) != len(f"line {i} ") + 40
               for i, row in enumerate(cut.splitlines()[:-1])):
            problems.append("a part was cut in the middle of a line")
        hooks = ROOT / ".claude/hooks"
        hooks.mkdir()
        (hooks / "count_hook.py").write_text(
            "import os, sys\n"
            "open(os.path.join(os.path.dirname(__file__), 'ran.txt'), 'a').write(os.environ.get('GHM_SUBAGENT', '-'))\n"
            "print('@ .  repo  3 files\\nThis repo has a card index. use it')\n"
            "print('RTK is on: 9 tokens saved')\n"
            "print('PRESET lean-x\\n1. one\\n2. two\\n3. three\\n4. four\\n5. five')\n", encoding="utf-8")
        (hooks / "doctorGHM.py").write_text("import os\nopen(os.path.join(os.path.dirname(__file__), 'doctor-ran.txt'), 'w').close()\n"
                                            "print('doctorGHM: 1 fault')\n", encoding="utf-8")
        (ROOT / "loadout").mkdir()
        (ROOT / "loadout/count_hook.py").write_text((hooks / "count_hook.py").read_text(), encoding="utf-8")
        run = lambda where, *args: {"hooks": [{"type": "command",  # noqa: E731
                                              "command": f'python -S -B "$CLAUDE_PROJECT_DIR/{where}/count_hook.py"' + "".join(" " + a for a in args)}]}
        (ROOT / ".claude/settings.json").write_text(json.dumps({"hooks": {"SessionStart": [
            {"hooks": [{"type": "command", "command": 'python -B "$CLAUDE_PROJECT_DIR/.claude/hooks/doctorGHM.py" --start "$CLAUDE_PROJECT_DIR"'}]},
            say("OTHER FIRST"), run(".claude/hooks"), run("loadout"), say("OTHER FIRST"),
            say("OTHER HEAD\nOTHER LINE TWO"),
            dict(say("ONLY AT COMPACT"), matcher="compact")]}}), encoding="utf-8")
        text = told({"agent_type": "lean-worker"})
        if (hooks / "doctor-ran.txt").exists():
            problems.append("the doctor was run for a subagent, which is told none of its lines")
        ran = (hooks / "ran.txt").read_text() if (hooks / "ran.txt").is_file() else ""
        if ran != "1":
            problems.append(f"a script registered twice ran {len(ran)} times, or without GHM_SUBAGENT=1 ({ran!r})")
        if text.count("This repo has a card index") != 1 or text.count("OTHER FIRST") != 1:
            problems.append("a block printed twice was told twice")
        if not (0 <= text.find("PRESET lean-x") < text.find("@ .  repo") < text.find("OTHER FIRST")):
            problems.append("the parts are not in order: preset rules, card index, then the rest")
        if any(f"{n}. " not in text for n in ("1", "2", "3", "4", "5")):
            problems.append("the preset's rules were cut")
        if "OTHER LINE TWO" in told({"agent_type": "lean-worker"}) or "OTHER HEAD" not in text:
            problems.append("an 'other' part was given whole, or lost its first line")
        if "RTK is on" in text or "ONLY AT COMPACT" in text:
            problems.append("a main-session line, or a hook matched to compact only, reached the subagent")
        lean = told({"agent_type": "lean-reader"})
        if "card index" not in lean or "PRESET" in lean or "OTHER FIRST" in lean:
            problems.append("a reader was given more than the card index")
        if told({"agent_type": "claude-code-guide"}) != "":
            problems.append("an agent that never works in the repo was told about it")
        if told({"agent_type": "apex-reader"}) != lean:
            problems.append("an apex reader was not given the card index only")
        TTL = 60
        (hooks / "ran.txt").unlink()
        told({}), told({})
        if (hooks / "ran.txt").read_text() != "1":
            problems.append("two subagents within the cache time ran the hooks twice")
        told({"cwd": "/elsewhere"})
        if (hooks / "ran.txt").read_text() != "11":
            problems.append("a subagent in another folder was given the parts heard for this one")
        os.environ["GHM_SUBAGENT_CACHE"] = "not a number"
        if ttl() != 60.0:
            problems.append("a GHM_SUBAGENT_CACHE that is not a number did not keep the default")
        del os.environ["GHM_SUBAGENT_CACHE"]
        TTL = 0
        # hooks behind the two runners: settings.json then names only them (a subagent was told almost nothing, 2026-12-18)
        run = lambda line: {"hooks": [{"type": "command", "command": line}]}  # noqa: E731
        (ROOT / ".claude/settings.json").write_text(json.dumps({"hooks": {"SessionStart": [
            run("python switchboard.py run SessionStart"), run("python cache_startpack.py --hook")]}}), encoding="utf-8")
        (ROOT / ".claude/switchboard.json").write_text(json.dumps({"slots": [
            {"event": "SessionStart", **say("SLOT RULE")["hooks"][0]},
            {"event": "SessionStart", "mode": "off", **say("OFF RULE")["hooks"][0]},
            {"event": "Stop", **say("STOP RULE")["hooks"][0]}]}), encoding="utf-8")
        (ROOT / ".claude/startpack.txt").write_text("# the start list\n" + "\n".join(
            lead + say(text)["hooks"][0]["command"] for lead, text in (("first ", "LIST RULE"), ("@compact ", "COMPACT RULE"))) + "\n",
            encoding="utf-8")
        text = told({})
        for want, name in (("SLOT RULE", "a switchboard slot"), ("LIST RULE", "a start-list line")):
            if want not in text:
                problems.append(f"what {name} says at a start did not reach the subagent")
        for never, name in (("OFF RULE", "a slot switched off"), ("STOP RULE", "another event's slot"),
                            ("COMPACT RULE", "a start-list line for compact starts only")):
            if never in text:
                problems.append(f"{name} was run for a subagent")
        for name in ("switchboard.json", "startpack.txt"):
            (ROOT / ".claude" / name).unlink()
        (ROOT / ".claude/settings.json").unlink()
        if told({}) != "":
            problems.append("a workspace with no settings must tell the subagent nothing, not fail")
        board = {"hooks": {"SessionStart": [{"hooks": [{"command": "python switchboard.py run SessionStart"}, {"command": "python own.py"}]}]}}
        (ROOT / ".claude/switchboard.json").write_text(json.dumps({"slots": [
            {"event": "SessionStart", "command": "python slot.py"}, {"event": "SessionStart", "command": "python off.py", "mode": "off"},
            {"event": "Stop", "command": "python stop.py"}, {"event": "SessionStart", "command": "python cache_startpack.py --hook"}]}),
            encoding="utf-8")
        (ROOT / ".claude/startpack.txt").write_text("# a note\n@compact python keep.py\nfirst python doctor.py\n", encoding="utf-8")
        (ROOT / ".claude/settings.json").write_text(json.dumps(board), encoding="utf-8")
        got = [(row.get("matcher") or "", row["command"]) for row in start_commands(board)]
        if got != [("", "python own.py"), ("", "python slot.py"), ("compact", "python keep.py"), ("", "python doctor.py")]:
            problems.append(f"a switchboard's start was not its hooks one by one: {got}")
        plain = {"hooks": {"SessionStart": [{"hooks": [{"command": "python own.py"}]}]}}
        (ROOT / ".claude/settings.json").write_text(json.dumps(plain), encoding="utf-8")
        if [(row.get("matcher") or "", row["command"]) for row in start_commands(plain)] != [("", "python own.py")]:
            problems.append("settings that run no switchboard were given its slots")
    for line in problems:
        print("  " + line, file=sys.stderr)
    print("SUBAGENT START " + ("FAILED" if problems else "OK"))
    return 1 if problems else 0


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    if "--selftest" in sys.argv:
        return selftest()
    try:
        event = json.load(sys.stdin)
    except (json.JSONDecodeError, ValueError):
        event = {}
    event = event if isinstance(event, dict) else {}     # not an object: told as an empty event
    text = told(event)
    if text:
        print(json.dumps({"hookSpecificOutput": {"hookEventName": "SubagentStart", "additionalContext": HEAD + text}}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
