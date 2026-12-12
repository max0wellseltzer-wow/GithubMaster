"""scars.py on two small errata files: entry parsing (multi-line, class, date), mechanism detection, cross-project themes.
Run: python -m pytest test_scars.py -q -p no:cacheprovider"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import scars as S  # noqa: E402

A = """# Errata
- E1 (2026-10-05) [TRUST]: checklog accepted any pass; it now runs the checks itself.
A note line that is not part of any entry.
- E2 [CONCURRENCY] 2026-10-09: two sessions wrote progress at once and one write was lost;
  everyone was told to be careful.
- E3 [TIME] 2026-10-11: the deadline was checked only when a frame came; fixed in 0a5b89d; progress again.

## Older
- E4 [DOC] 2026-09-30: a heredoc halved a backslash in the guide after lunch.
"""
B = """- E1 [CONCURRENCY] 2026-10-10: a peer session wrote while my check ran; nothing records it.
- E2 [TEST-GAP] 2026-10-12: a session wrote the cache without a test_cache_complete proof.
- E3 2026-10-12: heredoc trouble again after lunch, no class tag.
"""


def tree(tmp_path):
    for name, text in (("tv-a", A), ("tv-b", B)):
        (tmp_path / name).mkdir()
        (tmp_path / name / "errata.md").write_text(text, encoding="utf-8")
    return tmp_path


def test_entries_are_parsed_with_their_continuation_lines_class_and_date(tmp_path):
    scars = S.gather(tree(tmp_path))
    assert [(s.project, s.eid, s.klass, s.date) for s in scars] == [
        ("tv-a", "E1", "TRUST", "2026-10-05"), ("tv-a", "E2", "CONCURRENCY", "2026-10-09"),
        ("tv-a", "E3", "TIME", "2026-10-11"), ("tv-a", "E4", "DOC", "2026-09-30"),
        ("tv-b", "E1", "CONCURRENCY", "2026-10-10"), ("tv-b", "E2", "TEST-GAP", "2026-10-12"),
        ("tv-b", "E3", "UNCLASSED", "2026-10-12")]
    assert "everyone was told to be careful" in scars[1].text and "Older" not in scars[2].text
    assert "A note line" not in scars[0].text                         # an unindented line ends the entry


def test_a_mechanism_is_a_named_test_check_guard_or_commit_and_words_are_not(tmp_path):
    got = {(s.project, s.eid): s.has_mechanism for s in S.gather(tree(tmp_path))}
    # B E1 says "my check ran" and counts as a mechanism: the lens reads words, a human reads the entry
    assert got == {("tv-a", "E1"): True, ("tv-a", "E2"): False, ("tv-a", "E3"): True, ("tv-a", "E4"): False,
                   ("tv-b", "E1"): True, ("tv-b", "E2"): True, ("tv-b", "E3"): False}


def test_themes_need_the_minimum_count_and_two_projects(tmp_path):
    found = {w: (n, p) for w, n, p in S.themes(S.gather(tree(tmp_path)), 2)}
    assert found["heredoc"] == (2, ["tv-a", "tv-b"])
    assert found["wrote"] == (3, ["tv-a", "tv-b"])
    assert "frame" not in found                                          # one entry only
    assert "careful" not in found                                        # one project only
    assert "progress" not in found                                       # 2 entries, but one project
    assert "lunch" in found and "after" not in found                     # stop words never make a theme


def test_the_report_counts_classes_and_lists_words_only_fixes(tmp_path, capsys):
    root = tree(tmp_path)
    assert S.main([str(root), "--min", "2"]) == 0
    out = capsys.readouterr().out
    assert "7 errata entries from 2 project(s)" in out and "| CONCURRENCY | 2 | 1 | 1 |" in out
    words_only = out.split("words only (no test")[1]
    assert "- tv-a E2 [CONCURRENCY] 2026-10-09:" in words_only and "- tv-b E3 [UNCLASSED]" in words_only
    assert "tv-a E1 [TRUST]" not in words_only
    assert S.main([str(root), "--since", "2027-01-01"]) == 1
    assert S.main([]) == 2
