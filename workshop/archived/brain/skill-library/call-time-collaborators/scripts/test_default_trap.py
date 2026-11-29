"""default_trap on the E52 shape and on defaults that are fine.
Run: python -m pytest test_default_trap.py -q -p no:cacheprovider"""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent))
import default_trap as D  # noqa: E402

TRAPS = [
    ("def fetch(day, key, get=http_get): pass", ("fetch", "get", "http_get")),            # massive.fetch_day, E52
    ("def acquire(lock, alive=pid_alive): pass", ("acquire", "alive", "pid_alive")),      # nightly.acquire, E52
    ("def stream(ws, clock=time.time): pass", ("stream", "clock", "time.time")),
    ("async def pull(*, opener=urllib.request.urlopen): pass", ("pull", "opener", "urllib.request.urlopen")),
    ("def f(a, /, b=helper): pass", ("f", "b", "helper")),
    ("def g(a=helper, /, b=2): pass", ("g", "a", "helper")),                         # a positional-only default
]
FINE = [
    "def f(get=None): get = get or http_get",
    "def f(n=3, s='x', t=(1, 2)): pass",
    "def f(limit=MAX_PAGES, tol=FACTOR_TOL): pass",                      # constants
    "def f(x=config.BATCH): pass",
    "def f(flag=True, other=False): pass",
    "def f(cb=lambda x: x): pass",
    "def f(items=list()): pass",                                         # a call: another issue, not this one
    "def f(a, b): pass",
    "def f(item=item): pass",                                            # capturing a loop variable on purpose
]


@pytest.mark.parametrize("src,expected", TRAPS)
def test_load_time_defaults_are_found(src, expected):
    assert [h[1:] for h in D.scan_source(src)] == [expected]


@pytest.mark.parametrize("src", FINE)
def test_fine_defaults_are_quiet(src):
    assert D.scan_source(src) == []


def test_allow_list_and_the_command(tmp_path, capsys):
    assert D.scan_source("def f(clock=time.time): pass", {"time.time"}) == []
    (tmp_path / "mod.py").write_text("def a(get=http_get):\n    pass\n", encoding="utf-8")
    (tmp_path / "test_mod.py").write_text("def b(get=http_get):\n    pass\n", encoding="utf-8")   # tests are skipped
    assert D.main([str(tmp_path)]) == 1
    out = capsys.readouterr().out
    assert "mod.py:1 a(get=http_get)" in out and "test_mod.py" not in out and "1 file(s): 1 load-time" in out
    assert D.main([str(tmp_path), "--allow", "http_get"]) == 0
    assert D.main([]) == 2
