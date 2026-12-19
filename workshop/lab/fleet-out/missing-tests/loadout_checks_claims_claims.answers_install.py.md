I couldn't find a test for `loadout/checks/claims/claims.answers/install.py`, though I couldn't search for one properly. I wrote a pytest file for it below. **It was NOT RUN.**

## Is there a test?

I only had a file-read tool, so I could not Grep the repo for test files that import it. **The Grep is NOT CHECKED.** Instead I tried these likely paths, and none of them exist:
- `loadout/checks/claims/claims.answers/test_install.py`
- `loadout/checks/claims/claims.answers/test_claims_answers.py`
- `loadout/checks/claims/claims.files/test_install.py`
- `loadout/checks/claims/test_install.py`
- `loadout/test_settings_merge.py`, `loadout/test_installers.py`
- `loadout/tests/test_install.py`, `tests/test_install.py`

A test elsewhere in the repo could still import it.

There are no pytest files beside it to copy the style from. The tests next to it are built into the scripts: `claims_answers.py` runs its own checks with `--selftest` (`claims_answers.py:92-121`), and so does `settings_merge.py` (`settings_merge.py:35`). Neither one tests `install()`. `claims_answers.py`'s selftest only covers the hook's `reply()`. Whether `settings_merge --selftest` covers `kit()` is **NOT CHECKED**, because I only read lines 1–288 of 511.

## What it does

- `install(repo)` makes one call: `settings_merge.kit(HERE, repo, "claims_answers.py", {"Stop": ""})` (`install.py:18-19`). Run as a script, it then prints `claims.answers installed` (`install.py:22-24`).
- `kit()` copies the script and `kits/hookkit.py` into `<repo>/.claude/hooks/`. It then adds a Stop hook with no matcher that runs `python -S -B "$CLAUDE_PROJECT_DIR/.claude/hooks/claims_answers.py"` (`settings_merge.py:244-253`).
- `place()` refuses a repo path that is not a folder before it writes anything (`settings_merge.py:233-236`).
- `merge()` gives each hook a 1800-second timeout (`settings_merge.py:56`, `:146-147`). It skips anything already there (`:139-157`). A hook for the same script with different python flags is replaced where it stands, and its old timeout is kept (`:151-155`). It writes `GHM_OWNER` to the settings only when an owner name is set (`:158-159`).

## Test file — `loadout/checks/claims/claims.answers/test_install.py` (NOT RUN)

It uses only `tmp_path` and local files: no network and no tokens. It also blocks the owner-name lookup so the PC's real `~/.claude/ghm-owner.txt` is never read.

```python
"""Tests for claims.answers/install.py: it copies claims_answers.py and hookkit.py into
<repo>/.claude/hooks/ and wires one Stop hook. Local files only: no network, no tokens."""

import importlib.util
import json
import runpy
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
INSTALL = HERE / "install.py"
LOADOUT = next(p for p in HERE.parents if p.name == "loadout")
COMMAND = 'python -S -B "$CLAUDE_PROJECT_DIR/.claude/hooks/claims_answers.py"'


def load():
    spec = importlib.util.spec_from_file_location("claims_answers_install", INSTALL)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture
def installer(monkeypatch, tmp_path):
    """The installer, with no owner name set: the PC's real ~/.claude/ghm-owner.txt is never read."""
    module = load()
    monkeypatch.delenv("GHM_OWNER", raising=False)
    monkeypatch.setattr(module.settings_merge, "OWNER_FILE", tmp_path / "no-owner.txt")
    return module


@pytest.fixture
def repo(tmp_path):
    path = tmp_path / "repo"
    path.mkdir()
    return path


def settings(repo):
    return json.loads((repo / ".claude" / "settings.json").read_text(encoding="utf-8"))


def ours(repo):
    return [g for g in settings(repo)["hooks"]["Stop"]
            if any("claims_answers.py" in h["command"] for h in g["hooks"])]


def test_copies_script_and_hookkit_byte_for_byte(installer, repo):
    installer.install(repo)
    hooks = repo / ".claude" / "hooks"
    assert (hooks / "claims_answers.py").read_bytes() == (HERE / "claims_answers.py").read_bytes()
    assert (hooks / "hookkit.py").read_bytes() == (LOADOUT / "kits" / "hookkit.py").read_bytes()


def test_wires_one_stop_hook_without_matcher(installer, repo):
    installer.install(repo)
    data = settings(repo)
    assert data["$schema"] == "https://json.schemastore.org/claude-code-settings.json"
    assert list(data["hooks"]) == ["Stop"]
    assert data["hooks"]["Stop"] == [{"hooks": [{"type": "command", "command": COMMAND, "timeout": 1800}]}]
    assert "env" not in data          # no owner name set: GHM_OWNER is not written


def test_safe_to_run_again(installer, repo):
    installer.install(repo)
    first = (repo / ".claude" / "settings.json").read_text(encoding="utf-8")
    installer.install(repo)
    assert (repo / ".claude" / "settings.json").read_text(encoding="utf-8") == first
    assert len(ours(repo)) == 1


def test_stacks_on_existing_settings(installer, repo):
    other = {"hooks": [{"type": "command", "command": "python -B other.py", "timeout": 5}]}
    (repo / ".claude").mkdir()
    (repo / ".claude" / "settings.json").write_text(json.dumps({
        "permissions": {"deny": ["Bash(rm -rf *)"]},
        "hooks": {"Stop": [other], "PreToolUse": [{"matcher": "Bash", "hooks": []}]},
    }), encoding="utf-8")
    installer.install(repo)
    data = settings(repo)
    assert data["permissions"]["deny"] == ["Bash(rm -rf *)"]
    assert data["hooks"]["PreToolUse"] == [{"matcher": "Bash", "hooks": []}]
    assert data["hooks"]["Stop"][0] == other                       # kept, and first
    assert data["hooks"]["Stop"][1]["hooks"][0]["command"] == COMMAND


def test_old_flags_replaced_in_place_and_timeout_kept(installer, repo):
    old = {"hooks": [{"type": "command",
                      "command": 'python -B "$CLAUDE_PROJECT_DIR/.claude/hooks/claims_answers.py"',
                      "timeout": 42}]}
    after = {"hooks": [{"type": "command", "command": "python -B after.py", "timeout": 7}]}
    (repo / ".claude").mkdir()
    (repo / ".claude" / "settings.json").write_text(
        json.dumps({"hooks": {"Stop": [old, after]}}), encoding="utf-8")
    installer.install(repo)
    stop = settings(repo)["hooks"]["Stop"]
    assert len(stop) == 2                                          # replaced, not doubled
    assert stop[0]["hooks"][0] == {"type": "command", "command": COMMAND, "timeout": 42}
    assert stop[1] == after                                        # order unchanged


def test_refuses_a_repo_that_is_not_a_folder(installer, tmp_path):
    missing = tmp_path / "typo"
    with pytest.raises(SystemExit, match="REFUSED"):
        installer.install(missing)
    assert not missing.exists()


def test_command_line(monkeypatch, repo, tmp_path, capsys):
    import settings_merge  # on sys.path once load() has run

    load()
    monkeypatch.delenv("GHM_OWNER", raising=False)
    monkeypatch.setattr(settings_merge, "OWNER_FILE", tmp_path / "no-owner.txt")
    monkeypatch.setattr(sys, "argv", [str(INSTALL), str(repo)])
    runpy.run_path(str(INSTALL), run_name="__main__")
    assert "claims.answers installed" in capsys.readouterr().out
    assert len(ours(repo)) == 1
```

Notes:
- `test_command_line` assumes that when `runpy` runs `install.py`, its `import settings_merge` returns the same module already loaded in `sys.modules`. That way the `OWNER_FILE` patch still applies. Not verified, since nothing was run.
- The test only checks `install()`. What the hook does at runtime (`reply()`) is already covered by `python claims_answers.py --selftest` (`claims_answers.py:92-117`).

**This test was NOT RUN.**
