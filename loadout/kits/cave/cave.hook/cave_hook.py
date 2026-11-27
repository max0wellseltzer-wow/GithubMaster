"""Caveman by hook, not by memory or by a plugin's whole ruleset at every start. Installed by cave.hook as
.claude/hooks/cave_hook.py, with its choices in .claude/cave.json. Standard library only. No model is called.

Why (ticket 22-cave, workshop/vaults/wayfinder/first-whole-preset/22-cave.md): the caveman plugin puts a 2.5-4.7 KB
ruleset in context at every start and a reminder on every prompt. On short sessions that load costs more than the
output it cuts (21-e3: cave +36%, ultra +10% a question), and terse replies drop facts Max needs (21-e3: ultra kept
the must-say fact 7/12 against plain 10/12). This hook gives the cut where it pays and the floor where it hurts.

Modes (any mix, in .claude/cave.json `"modes"`):
  micro   SessionStart (start, /clear, compaction): one short terse rule (MICRO, about 90 tokens) with the
          floor that keeps facts: every number, path and command verbatim, every id glossed on first use.
  late    UserPromptSubmit: nothing until the session's prompt number `after` (default 4); then the rules once
          (`rules`: "micro", or "ultracave" = the caveman plugin's own SKILL.md when installed). A one-off
          question never pays the load. After a compaction of a session past `after`: the rules again, once.
  gate    UserPromptSubmit: a prompt that asks for an explanation (a question, not a work order) gets one line:
          this reply is read by the owner; gloss every id, numbered steps for a how-to. Nothing on work orders.

State: <git dir>/ghm-cave/<session>.txt, the prompt count. Never tracked; one per worktree.

    --start | --prompt     what Claude Code runs (install.py wires both)
    --selftest
"""

from __future__ import annotations

import json
import os
import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve()
ROOT = next((p for p in HERE.parents if (p / ".claude").is_dir() or (p / ".git").exists()), HERE.parent)
MODES = {"micro", "late", "gate"}
MICRO = ("Reply style (cave.hook micro), every reply: terse. No filler, pleasantries, hedges, preamble, restating "
         "the question or closing recap. Fragments fine; grammar may be cut. Keep every fact, number, path, command "
         "and error verbatim; keep not/never/only. First use of any id, code or coined term: gloss it in a few words. "
         "How-to: numbered steps. Code, commits, files and docs you write: normal prose.")
GATE = ("This reply is read by the owner (cave.hook gate): short, but answer the question in its first line, gloss "
        "every id, code or coined term in a few words, and give a how-to as numbered steps. Keep every fact.")
LEAD = r"^\W*((ok|okay|now|so|then|and|please|alright|great|good|brilliant[\w ]*?)[\s,.!]+)*"
WORK = re.compile(LEAD + r"(fix|add|write|run|build|make|commit|push|delete|remove|rename|install|create|update|"
                  r"change|edit|refactor|test|implement|move|merge|apply|set|put|deploy|start|stop|design|execute|"
                  r"proceed|finish|save|read|consider|address|use|do all|do the|go|continue|keep|try|give me the code)\b"
                  r"|\b(i need you to|you have to|you need to|go ahead)\b", re.I)
ASK = re.compile(LEAD + r"(what|whats|what's|why|how|hows|which|who|when|where|is|are|was|were|did|should|can|could|would|will|"
                 r"explain|tell me|define|meaning of|(do|does) (you|we|i|they|it|this|that))\b"
                 r"|\b(answer me|what do you mean|i don'?t (get|understand)|confused|huh|meaning)\b", re.I)
END_ASK = re.compile(r"(\?|\bright|\bcorrect)\s*\W*$", re.I)
CAVE_SKILL = Path.home() / ".claude" / "plugins" / "cache" / "caveman" / "caveman"


def config(root: Path = ROOT) -> dict:
    try:
        got = json.loads((root / ".claude" / "cave.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        got = {}
    modes = [m for m in got.get("modes", []) if m in MODES]
    return {"modes": modes, "after": max(1, int(got.get("after", 4))), "rules": got.get("rules", "micro")}


def rules(name: str) -> str:
    """micro, or the caveman plugin's own ultracave SKILL.md (front matter cut) when this machine has it."""
    if name == "ultracave":
        pages = sorted(CAVE_SKILL.glob("*/skills/ultracave/SKILL.md"))
        if pages:
            body = re.sub(r"\A---\n.*?\n---\n+", "", pages[-1].read_text(encoding="utf-8"), flags=re.S)
            return "Reply style from now on (cave.hook late, caveman ultracave):\n" + body
    return MICRO


def asks(prompt: str) -> bool:
    """A question for the owner to read, not a work order. Long pastes and code are work."""
    text = prompt.strip()
    if not text or len(text) > 600 or "```" in text or "~~~" in text or WORK.search(text):
        return False
    last = re.split(r"[.!?]\s+", text)[-1]                # "two sessions on one project. what do i do"
    return bool(ASK.search(text) or ASK.search(last) or END_ASK.search(text))


def state(event: dict, root: Path = ROOT) -> Path | None:
    session = re.sub(r"[^\w-]", "", str(event.get("session_id") or ""))
    if not session:
        return None
    try:
        done = subprocess.run(["git", "rev-parse", "--absolute-git-dir"], cwd=root, capture_output=True, text=True,
                              timeout=20)
        folder = Path(done.stdout.strip()) if done.returncode == 0 and done.stdout.strip() else root / ".claude"
    except (OSError, subprocess.TimeoutExpired):
        folder = root / ".claude"
    return folder / "ghm-cave" / f"{session}.txt"


def count(path: Path | None, bump: bool) -> int:
    try:
        n = int(path.read_text(encoding="utf-8")) if path and path.exists() else 0
    except (OSError, ValueError):
        n = 0
    if bump and path:
        n += 1
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(str(n), encoding="utf-8")
    return n


def cave_start(event: dict, cfg: dict, root: Path = ROOT) -> str:
    source = event.get("source", "startup")
    if source == "resume":
        return ""                                         # the rules are in the history already
    said = [MICRO] if "micro" in cfg["modes"] else []
    if "late" in cfg["modes"] and source == "compact" and count(state(event, root), False) >= cfg["after"]:
        said.append(rules(cfg["rules"]))
    return "\n\n".join(dict.fromkeys(said))


def cave_prompt(event: dict, cfg: dict, root: Path = ROOT) -> str:
    said = []
    if "late" in cfg["modes"]:
        if count(state(event, root), True) == cfg["after"] and not ("micro" in cfg["modes"] and cfg["rules"] == "micro"):
            said.append(rules(cfg["rules"]))
    if "gate" in cfg["modes"] and asks(str(event.get("prompt") or "")):
        said.append(GATE)
    return "\n\n".join(said)


def emit(event_name: str, text: str) -> None:
    if text:
        print(json.dumps({"hookSpecificOutput": {"hookEventName": event_name, "additionalContext": text}}))


def selftest() -> int:
    import tempfile
    bad = []
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        (root / ".claude").mkdir()
        bad += ["no config gave something"] * bool(cave_start({"session_id": "s"}, config(root), root))
        (root / ".claude" / "cave.json").write_text('{"modes": ["late", "gate", "bogus"], "after": 3}', encoding="utf-8")
        cfg = config(root)
        bad += [f"modes read as {cfg['modes']}"] * (cfg["modes"] != ["late", "gate"])
        said = [cave_prompt({"session_id": "s", "prompt": "fix the test"}, cfg, root) for _ in range(4)]
        bad += [f"late fired at prompts {[i + 1 for i, s in enumerate(said) if s]}, not 3"] * (
            [bool(s) for s in said] != [False, False, True, False])
        bad += ["gate fired on a work order"] * any(GATE in s for s in said)
        bad += ["gate missed a question"] * (GATE not in cave_prompt({"session_id": "t", "prompt": "what is a twin?"}, cfg, root))
        bad += ["late came back after a compaction of a short session"] * bool(cave_start({"session_id": "t", "source": "compact"}, cfg, root))
        bad += ["late did not come back after a compaction"] * (MICRO not in cave_start({"session_id": "s", "source": "compact"}, cfg, root))
        (root / ".claude" / "cave.json").write_text('{"modes": ["micro"]}', encoding="utf-8")
        cfg = config(root)
        bad += ["micro missing at start"] * (cave_start({"session_id": "u"}, cfg, root) != MICRO)
        bad += ["micro repeated on resume"] * bool(cave_start({"session_id": "u", "source": "resume"}, cfg, root))
        bad += ["micro said something on a prompt"] * bool(cave_prompt({"session_id": "u", "prompt": "why?"}, cfg, root))
    for q, want in [("so did caveman save money or not", True), ("Write the commit message", False),
                    ("how do I install it", True), ("```py\nx=1\n``` why?", False), ("ok", False),
                    ("answer me", True), ("WHAT IS §50", True), ("ok I need you to design code for it", False),
                    ("do all the work I assigned you", False), ("Proceed", False), ("two sessions. what do i do", True)]:   # Max's own, 2026-11-07
        bad += [f"asks({q!r}) is not {want}"] * (asks(q) != want)
    for item in bad:
        print("  " + item)
    print("CAVE HOOK FAILED" if bad else f"CAVE HOOK OK (micro {len(MICRO)} bytes, gate {len(GATE)} bytes)")
    return 1 if bad else 0


if __name__ == "__main__":
    arg = sys.argv[1:2]
    if arg == ["--selftest"]:
        sys.exit(selftest())
    try:
        event = json.loads(sys.stdin.read() or "{}")
    except ValueError:
        event = {}
    event = event if isinstance(event, dict) else {}
    # In a git worktree Claude Code runs the main checkout's hooks and names the worktree only in the event (cwd):
    # the worktree's own .claude/cave.json and git folder are the ones used, never this file's checkout.
    at = Path(os.path.abspath(str(event.get("cwd") or ROOT)))
    root = next((tree for tree in (Path(os.path.abspath(note.parent / note.read_text(encoding="utf-8", errors="replace").strip())).parent
                                   for note in (ROOT / ".git" / "worktrees").glob("*/gitdir")) if tree == at or tree in at.parents), ROOT)
    root = root if (root / ".claude" / "cave.json").is_file() else ROOT
    cfg = config(root)
    if arg == ["--start"]:
        emit("SessionStart", cave_start(event, cfg, root))
    elif arg == ["--prompt"]:
        emit("UserPromptSubmit", cave_prompt(event, cfg, root))
