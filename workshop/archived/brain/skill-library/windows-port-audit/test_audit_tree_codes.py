"""The tree-based codes (W-OPENDEL, W-GLOBCASE, W-RENAME): each red on its incident's shape, quiet on the landed fix.
Run: python -m pytest -q .claude/skills/windows-port-audit/test_audit_tree_codes.py"""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent))
import audit as A

CASES = {
    "W-OPENDEL": ("f = open(p, 'rb')\nrows = f.read()\np.unlink()\n",
                  "with open(p, 'rb') as f:\n    rows = f.read()\np.unlink()\n"),
    "W-GLOBCASE": ("hits = list(d.glob('f*'))\n",
                   "hits = list(d.glob('f*', case_sensitive=True))\n"),
    "W-RENAME": ("os.rename(tmp, dst)\n",
                 "os.replace(tmp, dst)\n"),
}


def codes(src):
    return {x[2] for x in A.scan_text("x.py", src)}


@pytest.mark.parametrize("code", sorted(CASES))
def test_red_on_trap(code):
    assert code in codes(CASES[code][0])


@pytest.mark.parametrize("code", sorted(CASES))
def test_quiet_on_fix(code):
    assert code not in codes(CASES[code][1])


def test_delete_inside_with_open():
    assert "W-OPENDEL" in codes("with open(p) as f:\n    f.read()\n    os.remove(p)\n")


def test_case_twins_double_count():
    # the live incident: tv-lens/lens/hub/memory.py:26
    found = [x for x in A.scan_text("m.py", "x = [*r.glob('*/errata.md'), *r.glob('*/ERRATA.md')]\n")
             if x[2] == "W-GLOBCASE"]
    assert len(found) == 1 and "twice" in found[0][3]


def test_suffix_and_exact_name_globs_are_quiet():
    assert "W-GLOBCASE" not in codes("a = d.glob('*.csv')\nb = r.glob('*/progress.txt')\n")


def test_win_ok_and_bom_and_bad_syntax():
    assert "W-RENAME" not in codes("os.rename(a, b)  # win-ok: must fail when the name is taken\n")
    assert "W-RENAME" in codes("\ufeffos.rename(a, b)\n")
    assert A._tree_suspects("x.py", "def (:\n") == []


def test_opendel_ignores_other_files_and_closed_handles():
    # the two false-alarm shapes found in tv-harvest 7626e1b (columnar.pack_pool, mirror.write_plan)
    other = "with manifest.open('a') as man:\n    for s in sources:\n        s.unlink()\n"
    closed = "fh = gzip.open(tmp)\nfh.write(x)\nfh.close()\ntmp.replace(d)\n"
    assert "W-OPENDEL" not in codes(other) and "W-OPENDEL" not in codes(closed)


def test_opendel_same_path_method_style():
    assert "W-OPENDEL" in codes("with p.open() as f:\n    data = f.read()\n    p.unlink()\n")


def test_opendel_other_path_in_loose_scope_is_quiet():
    assert "W-OPENDEL" not in codes("f = open(a)\nb.unlink()\n")
    assert "W-OPENDEL" in codes("f = gzip.open(a)\nos.remove(a)\n")


def test_rename_covers_path_rename_but_not_dataframe_rename():
    assert "W-RENAME" in codes("tmp.rename(dst)\n")
    assert "W-RENAME" not in codes("df = df.rename(columns={'a': 'b'})\ntmp.replace(dst)\n")
