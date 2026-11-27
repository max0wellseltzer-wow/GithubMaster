"""trim-exam's failing suite: 300 passing tests, then one failure whose cause is in pytest's last 20 lines.

    python -m pytest -v -p no:cacheprovider workshop/vaults/wayfinder/first-whole-preset/trim-fixture/long_suite.py

With -v it prints about 25,000 bytes and exits 1: over lean-long's BASH_MAX_OUTPUT_LENGTH (12000) and over
bashOutputMaxChars 6000, so every arm of trim-exam.toml meets a cut. Kept outside trim-task/, which the exam hides.
"""

import pytest


@pytest.mark.parametrize("i", range(300))
def test_ok(i):
    assert i >= 0


def share(n):
    return round(1 / n, 4)


def test_share():
    assert share(3) == 0.25
