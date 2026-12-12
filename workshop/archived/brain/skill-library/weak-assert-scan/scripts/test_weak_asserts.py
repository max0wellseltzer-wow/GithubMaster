"""weak_asserts on the real shapes written 2026-10-12/13 and on sound asserts that must stay quiet.
Run: python -m pytest test_weak_asserts.py -q -p no:cacheprovider"""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent))
import weak_asserts as W  # noqa: E402

CASES = [
    ("assert x == 3 or True", "or-constant"),                                 # written twice on 2026-10-11
    ('assert out == "" or "0 days" in out', "bare-in|or-branches"),          # the compare_series draft: both faults
    ("assert True", "always-true"),
    ('assert (x == 1, "x must be one")', "always-true"),
    ("assert [1]", "always-true"),
    ("assert a.b == a.b", "self-compare"),
    ("if False:\n    assert x == 1", "dead-assert"),
    ("if 0:\n    assert y", "dead-assert"),
    ("if False:\n    assert y or True", "dead-assert"),                      # reported once, as the bigger fault
    ('assert (p == 1 if c else q == 2)', "ifexp"),
    ('assert "passed" in out', "bare-in"),                                    # the land.py (land-a-change) "check passed" trap
]
SOUND = [
    "assert x == 3",
    "assert not errors",
    'assert "5 days in both; 3 agree within 0.5%" in out',                    # a long, specific needle
    "assert a == b",
    "assert x is None",
    'assert "passed" in lines[0]',                                            # checked against one line, not all output
    "if debug:\n    assert x",
    "if True:\n    assert x == 1",                                            # reachable
    "assert run(seed=9) == run(seed=9)",                                      # a determinism test can fail: two calls
    "assert (x == 1)",                                                        # parentheses, not a tuple
]


@pytest.mark.parametrize("src,kind", CASES)
def test_each_weak_shape_is_found_with_its_kind_and_line(src, kind):
    hits = W.scan_source(src)
    assert [h[1] for h in hits] == kind.split("|")
    assert hits[0][0] == src.count("\n") + 1


@pytest.mark.parametrize("src", SOUND)
def test_sound_asserts_are_quiet(src):
    assert W.scan_source(src) == []


def test_the_command_exits_one_only_on_errors_and_scans_folders_for_test_files(tmp_path, capsys):
    (tmp_path / "test_bad.py").write_text("def test_x():\n    assert 1 == 1 or True\n", encoding="utf-8")
    (tmp_path / "test_warn.py").write_text("def test_y(a, b):\n    assert a or b\n", encoding="utf-8")
    (tmp_path / "helper.py").write_text("assert True\n", encoding="utf-8")                 # not a test file
    assert W.main([str(tmp_path)]) == 1
    out = capsys.readouterr().out
    assert "test_bad.py:2 or-constant" in out and "test_warn.py:2 or-branches" in out and "helper.py" not in out
    assert "2 file(s): 1 error(s), 1 warning(s)" in out
    assert W.main([str(tmp_path / "test_warn.py")]) == 0
    (tmp_path / "test_broken.py").write_text("def (:\n", encoding="utf-8")
    assert W.main([str(tmp_path / "test_broken.py")]) == 0 and "cannot parse" in capsys.readouterr().out
    assert W.main([]) == 2
