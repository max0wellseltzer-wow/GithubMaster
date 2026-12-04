**No test found, but my search was incomplete.** I had no Grep tool, so I could not search `test_*.py` files for imports of `cave`. I only checked these paths, and none of them exist:
- `apps/caveman-plugin/hooks/test_cave.py`
- `apps/caveman-plugin/hooks/test_hooks.py`
- `apps/caveman-plugin/test_cave.py`
- `apps/caveman-plugin/tests/test_cave.py`
- `apps/caveman-plugin/tests/test_hooks.py`
- `tests/test_cave.py`
- `tests/test_caveman_plugin.py`

A test somewhere else in the repo: NOT CHECKED. Because I found no test files at all, I could not copy their style either: NOT CHECKED. The file below uses plain pytest with `monkeypatch`, `tmp_path` and `capsys`.

The only checks for cave.py I found are inside the module: `selftest()` (`apps/caveman-plugin/hooks/cave.py:134-198`), which runs with `--selftest` (`cave.py:202-203`). Nothing in pytest calls it, and it doesn't cover `main()` reading input, bad input JSON, the failure message (`cave.py:205-212`), forgetting a saved on/off after 30 days (`cave.py:33,79`), a corrupt state file, or a data folder it can't write to (`cave.py:96-97`).

## What the main behaviour is (from the code)
- **SessionStart:** gives the full rules from `skills/caveman/SKILL.md`, minus the frontmatter (`cave.py:63-66`). On a resume it gives `RESUMED`; when caveman is off it gives `OFF_START` (`cave.py:113`).
- **UserPromptSubmit:** handles the off/on/status switches (`cave.py:116-123`). It adds `REMIND` only when caveman is on and no other line was added (`cave.py:124-125`). The `STEPS` line shows up even with caveman off, unless `GHM_STEPS=off` (`cave.py:126-127`). It adds `EXPLAIN_LINE` when the prompt asks for an explanation (`cave.py:128-129`), and returns `""` when there is nothing to say (`cave.py:131`).
- **SubagentStart:** always gives `SUB` (`cave.py:110-111`).
- **On/off state:** kept per session in `$CLAUDE_PLUGIN_DATA/state.json` (`cave.py:69-70`). `GHM_CAVE=off` overrides it (`cave.py:83-84`).

## Proposed file: `apps/caveman-plugin/tests/test_cave.py`

```python
"""Tests for apps/caveman-plugin/hooks/cave.py. Offline: no network, no tokens, no Claude Code.

cave.py is not in a package (Claude Code copies the plugin folder), so it is loaded from its path.
Every test points CLAUDE_PLUGIN_DATA at tmp_path, so nothing is written under ~/.claude.
"""

from __future__ import annotations

import importlib.util
import io
import json
import subprocess
import sys
import time
from pathlib import Path

import pytest

CAVE_PATH = Path(__file__).resolve().parent.parent / "hooks" / "cave.py"


def _load():
    spec = importlib.util.spec_from_file_location("cave_under_test", CAVE_PATH)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


cave = _load()


@pytest.fixture(autouse=True)
def clean_env(monkeypatch, tmp_path):
    monkeypatch.setenv("CLAUDE_PLUGIN_DATA", str(tmp_path))
    monkeypatch.delenv("GHM_CAVE", raising=False)
    monkeypatch.delenv("GHM_STEPS", raising=False)
    return tmp_path


def ctx(event: str, given: dict) -> str:
    out = cave.answer(event, given)
    if not out:
        return ""
    data = json.loads(out)
    assert data["hookSpecificOutput"]["hookEventName"] == event
    return data["hookSpecificOutput"]["additionalContext"]


def prompt(text: str, session: str = "s1") -> str:
    return ctx("UserPromptSubmit", {"session_id": session, "prompt": text})


# ---------- rules() ----------

def test_rules_strip_frontmatter_and_keep_who_wins():
    text = cave.rules()
    assert not text.startswith("---")
    assert "name: caveman" not in text.splitlines()[0]
    assert "Who wins" in text


# ---------- SessionStart ----------

@pytest.mark.parametrize("source", ["startup", "clear", "compact", None])
def test_start_gives_whole_rules(source):
    given = {"session_id": "s1"}
    if source:
        given["source"] = source
    assert ctx("SessionStart", given) == cave.rules()


def test_resume_gives_one_line_not_rules():
    assert ctx("SessionStart", {"session_id": "s1", "source": "resume"}) == cave.RESUMED


def test_start_when_off_says_off():
    prompt("stop caveman", "s1")
    assert ctx("SessionStart", {"session_id": "s1", "source": "startup"}) == cave.OFF_START


def test_start_with_ghm_cave_off_says_off(monkeypatch):
    monkeypatch.setenv("GHM_CAVE", "OFF ")
    assert ctx("SessionStart", {"session_id": "s1", "source": "startup"}) == cave.OFF_START


# ---------- SubagentStart ----------

def test_subagent_gets_sub_line_whatever_the_mode(monkeypatch):
    assert ctx("SubagentStart", {}) == cave.SUB
    monkeypatch.setenv("GHM_CAVE", "off")
    assert ctx("SubagentStart", {"session_id": "x"}) == cave.SUB


# ---------- UserPromptSubmit: reminder and switches ----------

def test_plain_prompt_gets_reminder_only():
    assert prompt("fix the test") == cave.REMIND


@pytest.mark.parametrize("text", ["/caveman:off", "stop caveman please", "normal mode", "can you talk normally"])
def test_off_switches(text):
    said = prompt(text)
    assert "now off" in said
    assert cave.REMIND not in said
    assert cave.mode("s1") == "off"


def test_off_is_silent_on_plain_prompt():
    prompt("normal mode")
    assert cave.answer("UserPromptSubmit", {"session_id": "s1", "prompt": "fix the test"}) == ""


@pytest.mark.parametrize("text", ["/caveman", "/caveman:caveman", "  /caveman:caveman  ", "turn caveman on"])
def test_on_switches_after_off(text):
    prompt("/caveman:off")
    said = prompt(text)
    assert "now on" in said
    assert cave.mode("s1") == "on"


def test_on_when_already_on_just_reminds():
    assert prompt("/caveman:caveman") == cave.REMIND


def test_off_in_one_session_leaves_others_on():
    prompt("stop caveman", "a")
    assert cave.mode("a") == "off"
    assert cave.mode("b") == "on"
    assert prompt("fix it", "b") == cave.REMIND


def test_mode_persists_in_state_file(clean_env):
    prompt("normal mode", "keep")
    held = json.loads((clean_env / "state.json").read_text(encoding="utf-8"))
    assert held["keep"]["mode"] == "off"
    assert not (clean_env / "state.tmp").exists()
    fresh = _load()   # a new process sees it
    assert fresh.mode("keep") == "off"


def test_ghm_cave_off_overrides_everything(monkeypatch):
    monkeypatch.setenv("GHM_CAVE", "off")
    assert cave.mode("s1") == "off"
    assert cave.answer("UserPromptSubmit", {"session_id": "s1", "prompt": "fix it"}) == ""


# ---------- status ----------

def test_status_reports_mode_hooks_and_rules():
    said = prompt("/caveman:status")
    assert "caveman status: on in this session" in said
    assert "cave.py --start" in said and "cave.py --prompt" in said and "cave.py --sub" in said
    assert str(cave.RULES) in said
    assert cave.REMIND not in said   # a status line replaces the reminder


def test_status_when_forced_off_names_env(monkeypatch):
    monkeypatch.setenv("GHM_CAVE", "off")
    said = prompt("is caveman on")
    assert "caveman status: off in this session (GHM_CAVE=off" in said


# ---------- steps and explain ----------

HOWS = ["how do I save it?", "where do I click", "walk me through the install", "give me the steps",
        "/caveman:steps", "how to set it up", "what do I run", "where is the button"]
QUIET = ["Add rent_csv beside rent() and run the tests", "save the list", "yes", "delete the keys"]
EXPLAINS = ["explain the cache cost", "what does that mean", "I don't get it", "dont understand, im confused",
            "why did it break", "/caveman:explain"]


@pytest.mark.parametrize("text", HOWS)
def test_how_gets_steps_line(text):
    said = prompt(text)
    assert cave.STEPS in said
    assert cave.REMIND in said


@pytest.mark.parametrize("text", QUIET)
def test_no_steps_line_on_ordinary_prompts(text):
    assert cave.STEPS not in prompt(text)


def test_steps_line_survives_caveman_off():
    prompt("normal mode")
    said = prompt("how do I save it?")
    assert said == cave.STEPS


def test_ghm_steps_off_silences_steps(monkeypatch):
    monkeypatch.setenv("GHM_STEPS", " Off")
    assert cave.STEPS not in prompt("how do I save it?")


@pytest.mark.parametrize("text", EXPLAINS)
def test_explain_line(text):
    assert cave.EXPLAIN_LINE in prompt(text)


def test_explain_line_survives_caveman_off():
    prompt("normal mode")
    assert prompt("explain that") == cave.EXPLAIN_LINE


# ---------- state file: expiry, corruption, unwritable ----------

def test_old_state_is_forgotten(clean_env):
    old = time.time() - cave.KEEP - 10
    (clean_env / "state.json").write_text(json.dumps({"s1": {"mode": "off", "at": old}}), encoding="utf-8")
    assert cave.mode("s1") == "on"


def test_recent_state_is_kept(clean_env):
    (clean_env / "state.json").write_text(json.dumps({"s1": {"mode": "off", "at": time.time()}}), encoding="utf-8")
    assert cave.mode("s1") == "off"


@pytest.mark.parametrize("content", ["not json", "[1, 2]", '"text"', '{"s1": "off"}'])
def test_corrupt_state_reads_as_default(clean_env, content):
    (clean_env / "state.json").write_text(content, encoding="utf-8")
    assert cave.load() == {} or "s1" not in cave.load()
    assert cave.mode("s1") == "on"


def test_unwritable_store_never_raises(monkeypatch, tmp_path):
    blocker = tmp_path / "afile"
    blocker.write_text("x", encoding="utf-8")
    monkeypatch.setenv("CLAUDE_PLUGIN_DATA", str(blocker))   # parent of state.json is a file
    said = prompt("normal mode")
    assert "now off" in said
    assert cave.mode("s1") == "on"   # not remembered, as cave.py:97 says


# ---------- the lines obey Max's rules ----------

@pytest.mark.parametrize("name", ["REMIND", "STEPS", "EXPLAIN_LINE", "SUB", "OFF_START", "RESUMED"])
def test_no_banned_words(name):
    line = getattr(cave, name).lower()
    assert not [w for w in cave.BANNED if w in line]


def test_rules_have_no_banned_words():
    text = cave.rules().lower()
    assert not [w for w in cave.BANNED if w in text]


@pytest.mark.parametrize("name", ["REMIND", "STEPS", "EXPLAIN_LINE", "SUB"])
def test_prompt_lines_at_most_60_words(name):
    assert len(getattr(cave, name).split()) <= 60


# ---------- main(): stdin/stdout as Claude Code runs it ----------

def run_main(monkeypatch, capsys, argv, stdin_text):
    monkeypatch.setattr(sys, "stdin", io.StringIO(stdin_text))
    code = cave.main(argv)
    return code, capsys.readouterr().out


def test_main_prompt(monkeypatch, capsys):
    code, out = run_main(monkeypatch, capsys, ["--prompt"], json.dumps({"session_id": "m", "prompt": "how to do it"}))
    assert code == 0
    data = json.loads(out)
    assert data["hookSpecificOutput"]["hookEventName"] == "UserPromptSubmit"
    assert cave.STEPS in data["hookSpecificOutput"]["additionalContext"]


def test_main_start_and_sub(monkeypatch, capsys):
    _, out = run_main(monkeypatch, capsys, ["--start"], json.dumps({"session_id": "m", "source": "startup"}))
    assert json.loads(out)["hookSpecificOutput"]["additionalContext"] == cave.rules()
    _, out = run_main(monkeypatch, capsys, ["--sub"], "{}")
    assert json.loads(out)["hookSpecificOutput"]["additionalContext"] == cave.SUB


@pytest.mark.parametrize("stdin_text", ["", "not json", "[1, 2]", "null"])
def test_main_bad_stdin_still_reminds(monkeypatch, capsys, stdin_text):
    code, out = run_main(monkeypatch, capsys, ["--prompt"], stdin_text)
    assert code == 0
    assert json.loads(out)["hookSpecificOutput"]["additionalContext"] == cave.REMIND


def test_main_prints_nothing_when_nothing_to_say(monkeypatch, capsys):
    prompt("normal mode", "q")
    code, out = run_main(monkeypatch, capsys, ["--prompt"], json.dumps({"session_id": "q", "prompt": "ok"}))
    assert code == 0 and out == ""


def test_main_turns_a_crash_into_a_system_message(monkeypatch, capsys):
    def boom():
        raise RuntimeError("rules gone")
    monkeypatch.setattr(cave, "rules", boom)
    code, out = run_main(monkeypatch, capsys, ["--start"], json.dumps({"session_id": "z", "source": "startup"}))
    assert code == 0
    assert json.loads(out) == {"systemMessage": "caveman plugin hook failed: RuntimeError: rules gone"}


def test_cli_as_hooks_json_runs_it(tmp_path):
    env = {"CLAUDE_PLUGIN_DATA": str(tmp_path), "PATH": ""}
    done = subprocess.run([sys.executable, "-S", "-B", str(CAVE_PATH), "--sub"], input="{}",
                          capture_output=True, text=True, encoding="utf-8", env=env, timeout=30)
    assert done.returncode == 0
    assert json.loads(done.stdout)["hookSpecificOutput"]["additionalContext"] == cave.SUB


# ---------- the built-in selftest, so pytest runs it too ----------

def test_selftest_passes(capsys):
    assert cave.selftest() == 0
    assert "CAVE PLUGIN OK" in capsys.readouterr().out
```

## Notes
- **I did NOT RUN this test.** I can't run commands, so I don't know if it passes. Before keeping it, run `python -m pytest apps/caveman-plugin/tests/test_cave.py`.
- **`selftest()` changes the environment.** It sets `os.environ["CLAUDE_PLUGIN_DATA"]` to a temporary folder that it deletes when it finishes (`cave.py:137-138`). The autouse fixture sets that variable through `monkeypatch` first, so pytest puts it back after the test.
- **`test_selftest_passes` depends on real repo files.** It reads the skills folder, `hooks.json` and `.claude-plugin/plugin.json`. I read `hooks.json`, and it wires `--start`, `--prompt` and `--sub` (`hooks/hooks.json:9,20,31`). Whether `plugin.json` exists and every skill folder matches the switches named in the rules: NOT CHECKED.
- **Possible bug (no test asserts it):** with `GHM_CAVE=off` set, typing `/caveman:caveman` matches the "on" switch while `mode()` returns "off" (`cave.py:119-121`). It then saves "on" and replies "caveman now on", but `mode()` still returns "off" because of the environment variable (`cave.py:83-84`). So the reply says the opposite of what actually happens.
