"""Workflow memory: a task solved here leaves its recipe; a like prompt later is handed it.

    Stop and UserPromptSubmit hook:  python -S -B .claude/hooks/recipes.py
    python recipes.py list [repo]          the recipes this clone keeps
    python recipes.py --selftest

Agent Workflow Memory (arXiv 2409.07429) and ExpGraph (arXiv 2605.30712) cut an agent's steps by giving it the
route a past success took. Here it is done by code, no model: at each reply's end, when the session edited files and
its last test run passed, the hook writes one recipe (the prompt as typed, the files edited, the commands run, the
test that passed) to ghm-recipes.jsonl in the git folder. A new prompt whose words overlap a recipe's prompt by
MATCH or more is given that recipe (under 900 bytes), so the session goes straight to the files and the test
instead of searching for them. A recipe is a lead, never an order: it says so. One recipe per prompt is kept,
the newest; at most KEEP in all. Standard library only; nothing is written in the tree.
"""

import json
import re
import subprocess
import sys
import time
from pathlib import Path

# The files a tool call writes, shell writes included: kits/hookkit.py, beside this script (the installer copies it)
# or in the source tree. Without it (an install older than 2026-11-30), the editing tools only.
sys.path[:0] = [str(Path(__file__).resolve().parent)] + [str(p / "kits") for p in Path(__file__).resolve().parents
                                                         if p.name == "loadout"][:1]
try:
    from hookkit import block_writes as _writes
except ImportError:
    _writes = lambda block: [str((block.get("input") or {}).get("file_path"))] * bool(  # noqa: E731
        block.get("name") in ("Edit", "Write", "MultiEdit", "NotebookEdit") and (block.get("input") or {}).get("file_path"))

MATCH, KEEP, SIZE = 0.34, 300, 900
TESTS = re.compile(r"\b(pytest|unittest|tox|nox|npm (run )?test|yarn test|pnpm test|go test|cargo test|check\.py|make test)\b")
PASSED, FAILED = re.compile(r"\b\d+ passed\b|\bOK\b|\bPASS\b|ok\s+\S+\s+\d"), re.compile(r"\b\d+ (failed|errors?)\b|\bFAILED\b|\bFAIL\b")
STOP = set("the a an and or to of in on for with this that it is be do add make use from into at by as are was not "
           "all any its their them then than so if when what which how can will should would could my your our".split())


def store(repo: Path) -> Path | None:
    try:
        found = subprocess.run(["git", "rev-parse", "--absolute-git-dir"], cwd=repo, capture_output=True, text=True,
                               timeout=20).stdout.strip()
    except (OSError, subprocess.TimeoutExpired):
        return None
    return Path(found) / "ghm-recipes.jsonl" if found else None


def words(text: str) -> set[str]:
    return {w for w in re.findall(r"[a-z][a-z0-9_]{2,}", text.lower()) if w not in STOP}


def steps_of(path: str | None) -> dict:
    """From a transcript: the last typed prompt, the files edited, the shell commands, and the last test run's verdict."""
    asked, edited, commands, tests, calls = "", [], [], [], {}
    try:
        lines = Path(path).read_text(encoding="utf-8", errors="replace").splitlines() if path else []
    except OSError:
        lines = []
    for line in lines:
        try:
            event = json.loads(line)
        except ValueError:
            continue
        content = (event.get("message") or {}).get("content")
        if event.get("type") == "user" and isinstance(content, str) and not content.startswith("<"):
            asked, edited, commands, tests = content, [], [], []          # a new prompt starts a new recipe
        for block in content if isinstance(content, list) else []:
            if not isinstance(block, dict):
                continue
            if block.get("type") == "text" and event.get("type") == "user" and not block.get("text", "").startswith("<"):
                asked, edited, commands, tests = block["text"], [], [], []
            elif block.get("type") == "tool_use":
                given = block.get("input") or {}
                edited.extend(name for name in _writes(block) if name not in edited)
                if block.get("name") in ("Bash", "PowerShell"):
                    command = str(given.get("command") or "").strip()
                    calls[block.get("id")] = command
                    if command and command not in commands:
                        commands.append(command)
            elif block.get("type") == "tool_result" and TESTS.search(calls.get(block.get("tool_use_id"), "")):
                out = block.get("content")
                out = out if isinstance(out, str) else " ".join(str(p.get("text", "")) for p in out or [] if isinstance(p, dict))
                tests.append((calls[block["tool_use_id"]], bool(PASSED.search(out)) and not FAILED.search(out)))
    return {"asked": asked, "edited": edited, "commands": commands, "tests": tests}


def write(repo: Path, transcript: str | None) -> dict | None:
    got, path = steps_of(transcript), store(repo)
    if path is None or not got["asked"] or not got["edited"] or not got["tests"] or not got["tests"][-1][1]:
        return None
    root = repo.resolve()
    rel = lambda p: Path(p).resolve().relative_to(root).as_posix() if Path(p).resolve().is_relative_to(root) else p  # noqa: E731
    recipe = {"t": time.strftime("%Y-%m-%d"), "asked": got["asked"][:600], "edited": [rel(p) for p in got["edited"]][:20],
              "commands": [c[:160] for c in got["commands"] if not TESTS.search(c)][:10], "test": got["tests"][-1][0][:160]}
    old = read_rows(path)
    kept = [r for r in old if words(r["asked"]) != words(recipe["asked"])][-(KEEP - 1):] + [recipe]
    path.write_text("".join(json.dumps(r) + "\n" for r in kept), encoding="utf-8")
    return recipe


def read_rows(path: Path) -> list[dict]:
    """The recipes that parse; a half-written line after a crash is skipped, not allowed to switch the piece off."""
    rows = []
    for line in (path.read_text(encoding="utf-8").splitlines() if path.is_file() else []):
        try:
            row = json.loads(line)
        except ValueError:
            continue
        if isinstance(row, dict) and "asked" in row:
            rows.append(row)
    return rows


def offer(repo: Path, prompt: str) -> str | None:
    path, mine = store(repo), words(prompt)
    if path is None or not path.is_file() or len(mine) < 3:
        return None
    best, score = None, 0.0
    for recipe in read_rows(path):
        theirs = words(recipe["asked"])
        overlap = len(mine & theirs) / len(mine | theirs) if theirs else 0.0
        if overlap > score:
            best, score = recipe, overlap
    if best is None or score < MATCH:
        return None
    text = (f"[memory.recipes: a like task was solved here on {best['t']} (word overlap {score:.0%}); a lead, not an "
            f"order: check it against this task.]\nit was: {best['asked'][:200]}\nedited: {', '.join(best['edited'])}\n"
            f"commands: {' | '.join(best['commands'][:6]) or 'none'}\ntest that passed: {best['test']}")
    return text[:SIZE]


def reply(told: dict) -> dict | None:
    repo = Path(told.get("cwd") or ".")
    if told.get("hook_event_name") == "Stop":
        write(repo, told.get("transcript_path"))
        return None
    if told.get("hook_event_name") == "UserPromptSubmit":
        text = offer(repo, str(told.get("prompt") or ""))
        return {"hookSpecificOutput": {"hookEventName": "UserPromptSubmit", "additionalContext": text}} if text else None
    return None


def selftest() -> int:
    import tempfile
    bad, repo = [], Path(tempfile.mkdtemp())
    subprocess.run(["git", "init", "-q"], cwd=repo)
    log = repo.parent / (repo.name + ".jsonl")
    def session(prompt: str, verdict: str) -> None:
        events = [{"type": "user", "message": {"content": prompt}},
                  {"type": "assistant", "message": {"content": [
                      {"type": "tool_use", "id": "e1", "name": "Edit", "input": {"file_path": str(repo / "src" / "bars.py")}},
                      {"type": "tool_use", "id": "b1", "name": "Bash", "input": {"command": "grep -n FEATURES src/bars.py"}},
                      {"type": "tool_use", "id": "t1", "name": "Bash", "input": {"command": "python -m pytest -q"}}]}},
                  {"type": "user", "message": {"content": [{"type": "tool_result", "tool_use_id": "t1", "content": verdict}]}}]
        log.write_text("\n".join(json.dumps(e) for e in events), encoding="utf-8")
        reply({"hook_event_name": "Stop", "cwd": str(repo), "transcript_path": str(log)})
    session("Add an RSI feature to the market bars and its condition group", "1 failed, 40 passed")
    bad += ["a failing session left a recipe"] * (store(repo).is_file())
    session("Add an RSI feature to the market bars and its condition group", "41 passed in 2.0s")
    kept = store(repo).read_text(encoding="utf-8").splitlines() if store(repo).is_file() else []
    bad += ["a passing session left no recipe"] * (len(kept) != 1)
    recipe = json.loads(kept[0]) if kept else {}
    bad += ["the recipe lacks the edited file"] * (recipe.get("edited") != ["src/bars.py"])
    bad += ["the recipe lacks the command or the test"] * ("grep -n FEATURES src/bars.py" not in recipe.get("commands", [])
                                                           or recipe.get("test") != "python -m pytest -q")
    session("Add an RSI feature to the market bars and its condition group", "41 passed in 2.0s")
    bad += ["the same prompt was kept twice"] * (len(store(repo).read_text(encoding="utf-8").splitlines()) != 1)
    told = reply({"hook_event_name": "UserPromptSubmit", "cwd": str(repo), "prompt": "add a MACD feature to the market bars and a condition group"})
    given = (told or {}).get("hookSpecificOutput", {}).get("additionalContext", "")
    bad += ["a like prompt was not given the recipe"] * ("src/bars.py" not in given or "a lead, not an order" not in given)
    bad += ["the recipe given is over its size"] * (len(given) > SIZE)
    with open(store(repo), "a", encoding="utf-8") as torn:          # a crash left half a line at the end
        torn.write('{"t": "2026-11-0')
    bad += ["one corrupt line turned the recipes off"] * ("src/bars.py" not in (offer(repo, "add a MACD feature to the market bars and a condition group") or ""))
    bad += ["an unlike prompt was given a recipe"] * (reply({"hook_event_name": "UserPromptSubmit", "cwd": str(repo),
                                                             "prompt": "write the release notes for the docs site"}) is not None)
    bad += ["outside git it did something"] * (reply({"hook_event_name": "UserPromptSubmit", "cwd": tempfile.mkdtemp(),
                                                      "prompt": "add a feature to the market bars"}) is not None)
    for item in bad:
        print("  " + item)
    print("RECIPES FAILED" if bad else f"RECIPES OK ({len(given)} bytes given)")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    if sys.argv[1:2] == ["list"]:
        where = store(Path(sys.argv[2] if len(sys.argv) > 2 else "."))
        print(where.read_text(encoding="utf-8") if where and where.is_file() else "no recipes yet")
        sys.exit(0)
    try:
        answer = reply(json.loads(sys.stdin.read() or "{}"))
        if answer:
            sys.stdout.reconfigure(encoding="utf-8", errors="replace")
            print(json.dumps(answer))
    except Exception:                                        # memory that fails is no reason to stop a session
        pass
    sys.exit(0)
