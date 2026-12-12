"""mailbox_post: header checks, secret and e-mail refusal, size, and that nothing is sent without --send.
Run: python -m pytest test_mailbox_post.py -q -p no:cacheprovider"""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent))
import mailbox_post as M  # noqa: E402

GOOD = "```\nFROM: pc/fast-pipeline\nTO: cloud\nTOPIC: C3 taken by the PC\nNEEDS: nothing\n```\nbody text\n"


def test_a_good_post_has_no_problems():
    assert M.problems(GOOD) == []
    assert M.problems(GOOD.replace("NEEDS: nothing", "NEEDS: Max - rotate the key")) == []


@pytest.mark.parametrize("change,expected", [
    (("FROM: pc/fast-pipeline\n", ""), "header line 'FROM:' missing"),
    (("TOPIC: C3 taken by the PC", "TOPIC:   "), "header line 'TOPIC:' is empty"),
    (("NEEDS: nothing", "NEEDS: whatever"), "NEEDS must start with"),
    (("body text", "key " + "PK" + "Q7" * 9), "key-like string"),
    (("body text", "api_" + "key" + "=" + "ab" * 5), "assigned to a key"),
    (("body text", "write to max" + "@" + "example.com"), "e-mail address"),
])
def test_each_problem_is_named(change, expected):
    found = M.problems(GOOD.replace(*change))
    assert len(found) == 1 and expected in found[0]


def test_a_header_below_line_twelve_does_not_count_and_size_is_limited():
    late = "\n" * 12 + GOOD
    assert len(M.problems(late)) == 4
    assert any("characters" in p for p in M.problems(GOOD + "x" * M.LIMIT))


def test_the_command_checks_and_sends_only_with_send(tmp_path, monkeypatch, capsys):
    sent = []
    monkeypatch.setattr(M.subprocess, "run", lambda cmd, **k: sent.append(cmd) or type("R", (), {
        "returncode": 0, "stdout": "https://github.com/x/y/issues/41#c1", "stderr": ""})())
    (tmp_path / "ok.md").write_text(GOOD, encoding="utf-8")
    assert M.main([str(tmp_path / "ok.md")]) == 0 and sent == []
    assert "checks passed; to send: gh issue comment 41" in capsys.readouterr().out
    assert M.main([str(tmp_path / "ok.md"), "--send", "--issue", "7"]) == 0
    assert sent == [["gh", "issue", "comment", "7", "--repo", M.REPO, "--body-file", str(tmp_path / "ok.md")]]
    (tmp_path / "bad.md").write_text(GOOD.replace("NEEDS: nothing", ""), encoding="utf-8")
    assert M.main([str(tmp_path / "bad.md"), "--send"]) == 1 and len(sent) == 1
    assert "NOT sent" in capsys.readouterr().out
    assert M.main([]) == 2 and M.main([str(tmp_path / "missing.md")]) == 2
