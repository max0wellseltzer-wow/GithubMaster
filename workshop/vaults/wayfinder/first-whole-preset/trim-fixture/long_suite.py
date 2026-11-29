"""trim-exam's failing suite: 200 passing tests, then one failure whose cause is in pytest's last 20 lines.

    python -m pytest -v -p no:cacheprovider workshop/vaults/wayfinder/first-whole-preset/trim-fixture/long_suite.py

With -v, run from the top of the repository, it prints about 21,000 bytes and exits 1: over lean-long's
BASH_MAX_OUTPUT_LENGTH (12000) and over bashOutputMaxChars 6000, so every arm of trim-exam.toml meets a cut, but
under the CLI's default cap (30,000), which the pair needs. A failing command keeps only the head under its cap,
so at 300 tests (30,898 bytes, measured 2026-11-28) the default arm lost its end too. Kept outside trim-task/,
which the exam hides.
"""

import pytest


@pytest.mark.parametrize("i", range(200))
def test_ok(i):
    assert i >= 0


def share(n):
    return round(1 / n, 4)


def test_share():
    assert share(3) == 0.25
