"""open_items.py on a small ledger: open sections, open markers elsewhere, closed lines dropped, folder = newest ledger.
Run: python -m pytest test_open_items.py -q -p no:cacheprovider"""
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import open_items as O  # noqa: E402

LEDGER = """# Ledger
## 1. Done
- built the diff command (DONE)
- the alpaca fix is waiting on the full check
## 4. Open queue
- real nightly run (memory)
- index page counts DONE
- HARVEST_CONTACT: BLOCKED on Max, not done
### 4a. Notes inside the queue
- detail that belongs to the open section
## 5. Results
- 137 jumps explained
- [ ] rotate the pasted secret
- the cloud pack is DONE
- the full-universe scan is not yet rerun
## 6. Next steps DONE
- a finished step listed under a closed heading
"""


def write(tmp_path, name="SESSION_LEDGER_2026-10-12_x.md", text=LEDGER):
    p = tmp_path / name
    p.write_text(text, encoding="utf-8")
    return p


def test_open_sections_and_marked_lines_are_listed_and_closed_ones_dropped(tmp_path):
    got = [t for _, t in O.items(write(tmp_path))]
    assert got == ["- the alpaca fix is waiting on the full check", "## 4. Open queue", "- real nightly run (memory)",
                   "- HARVEST_CONTACT: BLOCKED on Max, not done", "- detail that belongs to the open section",
                   "- [ ] rotate the pasted secret", "- the full-universe scan is not yet rerun"]


def test_line_numbers_point_at_the_ledger(tmp_path):
    found = dict((t, n) for n, t in O.items(write(tmp_path)))
    assert found["- real nightly run (memory)"] == 6 and found["- [ ] rotate the pasted secret"] == 13


def test_a_folder_reads_the_newest_ledger_unless_all(tmp_path, capsys):
    old = write(tmp_path, "SESSION_LEDGER_2026-10-30_old.md", "## Open\n- old item\n")
    new = write(tmp_path)
    os.utime(old, (1_000_000, 1_000_000))
    assert [p.name for p in O.targets([str(tmp_path)], False)] == [new.name]
    assert len(O.targets([str(tmp_path)], True)) == 2
    assert O.main([str(tmp_path)]) == 0 and "7 open line(s) in 1 ledger(s)" in capsys.readouterr().out
    assert O.main([str(tmp_path / "missing.md")]) == 2
