"""escape_check on the real command shapes that broke (2026-10-12/13) and on safe ones that must pass.
What breaks was measured on 2026-10-13: a doubled backslash is halved on the way to Python, a single escape is not.
Run: python -m pytest test_escape_check.py -q -p no:cacheprovider"""
import io
import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent))
import escape_check as E  # noqa: E402

BS = "\\"
BROKE = [
    # the momentum edit: code meant to write the two characters backslash-n wrote a real newline
    f"cd x && python - <<'EOF'\ns = s.replace('a', 'return head + (\"{BS}{BS}n\" + after)')\nEOF",
    # the reg2 script: replace('{BS}{BS}', '/') lost a backslash
    f"python - <<'EOF'\nt = t.replace('{BS}{BS}', '/')\nEOF",
    # a Windows path in a heredoc-written Python file: Python reads the escapes in it
    f"cat > t.py <<'EOF'\nopen('C:{BS}Data{BS}file.csv')\nEOF",
    # the test edit that meant to write "{BS}n" into a .bat file text
    f"python - <<EOF\ns.replace('x', 'write_text(\"@echo CHECK PASSED{BS}{BS}n\")')\nEOF",
    # python -c carrying a doubled backslash
    f"python -c \"print('a{BS}{BS}tb')\"",
]
SAFE = [
    "python - <<'EOF'\nprint('no backslashes here')\nEOF",
    f"python - <<'EOF'\nprint('a{BS}nb')\nEOF",                 # a single escape reaches Python intact (measured)
    "git log --oneline -5 | cut -c1-60",
    "cat > note.md <<'EOF'\nplain text, a path like /c/Autotrade/x is fine\nEOF",
    "python -c \"import sys; print(sys.version)\"",
    f"grep -n '{BS}{BS}bdef ' file.py",                    # outside any heredoc or python -c: not our business
    "python script.py --arg 'C:/Autotrade'",
]


@pytest.mark.parametrize("command", BROKE)
def test_the_commands_that_broke_are_refused(command):
    assert E.problems(command)


@pytest.mark.parametrize("command", SAFE)
def test_safe_commands_pass(command):
    assert E.problems(command) == []


def run_hook(payload, monkeypatch, capsys):
    monkeypatch.setattr(sys, "stdin", io.StringIO(payload))
    code = E.main([])
    return code, capsys.readouterr().err


def test_hook_mode_blocks_with_exit_2_and_a_reason_and_passes_other_tools(monkeypatch, capsys):
    code, err = run_hook(json.dumps({"tool_name": "Bash", "tool_input": {"command": BROKE[1]}}), monkeypatch, capsys)
    assert code == 2 and "Write tool" in err
    assert run_hook(json.dumps({"tool_name": "Bash", "tool_input": {"command": SAFE[0]}}), monkeypatch, capsys)[0] == 0
    assert run_hook(json.dumps({"tool_name": "Write", "tool_input": {"content": BROKE[1]}}), monkeypatch, capsys)[0] == 0
    # PowerShell does not treat a backslash as an escape, so its commands are not this checker's business
    assert run_hook(json.dumps({"tool_name": "PowerShell", "tool_input": {"command": BROKE[1]}}), monkeypatch, capsys)[0] == 0
    assert run_hook("not json", monkeypatch, capsys)[0] == 0


def test_check_mode_prints_ok_or_the_reasons(capsys):
    assert E.main(["--check", SAFE[2]]) == 0 and "ok" in capsys.readouterr().out
    assert E.main(["--check", BROKE[4]]) == 1 and "python -c" in capsys.readouterr().out
