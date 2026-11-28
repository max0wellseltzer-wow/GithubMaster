"""Run: python -m pytest -q .claude/skills/running-guard/scripts/test_check_guard.py"""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent))
import check_guard as G

UNGUARDED = [
    "Register-ScheduledTask -Force -TaskName $name -Action $a",     # the 2026-10-12 22:30 kill
    "Unregister-ScheduledTask -TaskName $name -Confirm:$false",
    "Stop-ScheduledTask -TaskName AutotradeNightly",
    "schtasks /delete /tn AutotradeNightly /f",
    "schtasks /create /tn X /tr y.bat /sc daily /f",
    "Restart-Service -Name Spooler",
    "sc.exe stop MyService",
    "subprocess.run(['schtasks', '/end', '/tn', 'X'])".replace("', '", " "),
]


@pytest.mark.parametrize("line", UNGUARDED)
def test_destructive_line_without_a_check_is_flagged(line):
    assert G.scan_text(line), line


@pytest.mark.parametrize("guard", [
    "Stop-IfRunning 'changing'",
    "$t = Get-ScheduledTask -TaskName $name; if ($t.State -eq 'Running') { exit 1 }",
    "$running = Get-ScheduledTask -TaskName $name | Where-Object State -eq 'Running'",   # fc0ecfc's form
    "schtasks /query /tn AutotradeNightly /fo LIST",
])
def test_a_running_check_above_guards_it(guard):
    assert G.scan_text(f"{guard}\nRegister-ScheduledTask -Force -TaskName $name\n") == []


def test_guard_too_far_above_does_not_count():
    text = "Stop-IfRunning 'x'\n" + "\n" * G.GUARD_WINDOW + "Unregister-ScheduledTask -TaskName n\n"
    assert G.scan_text(text)


def test_create_without_force_comments_and_waivers_are_quiet():
    assert G.scan_text("Register-ScheduledTask -TaskName new -Action $a\n") == []       # creating, not replacing
    assert G.scan_text("# Unregister-ScheduledTask -TaskName n  (docs)\n") == []
    assert G.scan_text("Stop-Process -Id $pid  # guard-ok: our own child, started two lines up\n") == []
    assert G.scan_text("function Stop-IfRunning([string]$what) {\n") == []


def test_cli(tmp_path, capsys):
    bad = tmp_path / "s.ps1"
    bad.write_text("﻿Unregister-ScheduledTask -TaskName n\n", encoding="utf-8")
    assert G.main([str(bad)]) == 1 and "UNGUARDED" in capsys.readouterr().out
    assert G.main([]) == 2
