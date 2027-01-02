"""A prompt `scope: <path>` limits this session's edits to that path; `scope: off` lifts it.

    UserPromptSubmit and PreToolUse (Write|Edit|MultiEdit) hook:  python -S -B .claude/hooks/scope_path.py
    python scope_path.py --selftest

The path is relative to the checkout (a folder or a file, there already: a path that is not there is said to be so and
changes nothing). It holds over /compact and resume; /clear starts a new session with no scope. It is kept per
session_id in the checkout's git folder (scope-path.json, never tracked). An edit of a file outside it is refused,
with the scope named and the way to lift it. Silent while no scope is set. Not seen: files written by a shell command.
"""

from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)]   # installed, then in GithubMaster
if not (HERE / "hookkit.py").is_file() and HERE.parent.name != ".claude":      # beside decides; in GithubMaster the kit's folder, after the standard library
    sys.path += [str(p) for p in HERE.parents if p.name == "kits"][:1]
import hookkit as kit  # noqa: E402

STATE = "scope-path.json"


def reply(ev: dict) -> dict | None:
    top, sid = kit.root(ev), str(ev.get("session_id") or "")
    scopes = kit.load(top, STATE)
    if ev.get("hook_event_name") == "UserPromptSubmit":
        got = re.match(r"\s*scope:\s*(\S+)", kit.prompt(ev), re.I)
        if not got:
            return None
        word = got.group(1).strip("`'\"")
        word = word if (top / word).exists() else word.rstrip(".,;")
        if word.lower() != "off" and not (word and (top / word).exists()):
            return kit.context("UserPromptSubmit", f"[scope.path] No such path here: {word}. Tell the owner: " + (
                f"edits stay limited to {scopes[sid]}." if sid in scopes else "nothing is limited yet."))
        scopes = {k: v for k, v in scopes.items() if k != sid} | ({} if word.lower() == "off" else {sid: word})
        kit.save(top, STATE, scopes)
        return kit.context("UserPromptSubmit", "[scope.path] " + (
            f"Edits are limited to {scopes[sid]}. `scope: off` lifts it." if sid in scopes else "Scope lifted: edits are not limited."))
    ask, scope = ev.get("tool_input"), scopes.get(sid)
    path = str(ask.get("file_path") or ask.get("notebook_path") or "") if isinstance(ask, dict) else ""
    if not scope or not path:
        return None
    base = (top / scope).resolve()
    target = (Path(path) if Path(path).is_absolute() else top / path).resolve()
    if target == base or base in target.parents:
        return None
    return kit.deny(f"[scope.path] This session is scoped to {scope}; {path} is outside it. Edit inside the scope, or "
                    "the owner lifts it with the prompt `scope: off`.")


def selftest() -> int:
    top, bad = kit.sandbox(), []

    def say(text: str, sid: str = "s1") -> dict | None:
        return reply({"cwd": str(top), "session_id": sid, "hook_event_name": "UserPromptSubmit", "prompt": text})

    def edit(name: str, sid: str = "s1") -> dict | None:
        return reply({"cwd": str(top), "session_id": sid, "hook_event_name": "PreToolUse",
                      "tool_input": {"file_path": str(top / name)}})

    (top / "src" / "app").mkdir(parents=True)
    bad += ["spoke with no scope"] * (edit("a.py") is not None or say("fix the bug") is not None)
    said = say("scope: src/app please")
    bad += ["scope not confirmed"] * ("src/app" not in str(said))
    bad += ["inside refused"] * (edit("src/app/x.py") is not None)
    bad += ["outside passed"] * (edit("src/other.py") is None or edit("README.md") is None)
    bad += ["lookalike passed"] * (edit("src/app2/x.py") is None)
    bad += ["other session scoped"] * (edit("README.md", "s2") is not None)
    bad += ["refusal lacks scope"] * ("src/app" not in str(edit("a.py")) or "scope: off" not in str(edit("a.py")))
    rel = lambda name: reply({"cwd": str(top), "session_id": "s1", "hook_event_name": "PreToolUse", "tool_input": {"file_path": name}})  # noqa: E731
    bad += ["a relative path inside the scope refused, or outside passed"] * (rel("src/app/y.py") is not None or rel("README.md") is None)
    book = lambda name: reply({"cwd": str(top), "session_id": "s1", "hook_event_name": "PreToolUse",   # noqa: E731
                               "tool_name": "NotebookEdit", "tool_input": {"notebook_path": str(top / name)}})
    bad += ["a notebook outside the scope passed, or one inside refused"] * (book("x.ipynb") is None or book("src/app/x.ipynb") is not None)
    bad += ["off not confirmed"] * ("lifted" not in str(say("scope: off")))
    bad += ["spoke after off"] * (edit("README.md") is not None)
    # 2026-12-24: `scope: Off` and `scope: the store only` limited the session to a folder of that name and locked it out
    say("scope: src/app")
    bad += ["`scope: Off` did not lift it"] * ("lifted" not in str(say("scope: Off")) or edit("README.md") is not None)
    said = str(say("scope: the store only"))
    bad += [f"a path that is not there was taken: {said}"] * ("nothing is limited yet" not in said or edit("README.md") is not None)
    say("scope: src/app")
    said = str(say("scope: src/ap"))
    bad += [f"a mistyped path lost the scope in force: {said}"] * ("src/app" not in said or edit("README.md") is None)
    bad += ["a quoted path, or one with a full stop, was not read"] * ("limited to src/app" not in str(say("scope: `src/app`.")))
    say("scope: off")
    inst = HERE / "install.py"                      # in GithubMaster only: an installed copy has no installer
    if inst.is_file():
        repo = kit.sandbox()
        done = subprocess.run([sys.executable, "-B", str(inst), str(repo)], capture_output=True, text=True)
        cfg = repo / ".claude" / "settings.json"
        bad += [f"install.py did not wire the hook: {(done.stdout + done.stderr)[-120:]}"] * (
            "scope_path.py" not in (cfg.read_text(encoding="utf-8") if cfg.is_file() else "")
            or not (repo / ".claude" / "hooks" / "scope_path.py").is_file())
    return kit.report("SCOPE.PATH", bad)


if __name__ == "__main__":
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else kit.run(reply)
