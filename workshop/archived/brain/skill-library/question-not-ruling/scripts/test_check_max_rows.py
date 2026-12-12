"""Run: python -m pytest -q .claude/skills/question-not-ruling/scripts/test_check_max_rows.py"""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent))
import check_max_rows as C

PROMPTS = """# Max's prompts
### P19
why would I want to delete old branches? they may hold clues. Run the nightly job at 2 am.

### P27-P29 (2026-10-13)
Answer to the Massive question: "Alpaca only for now".
"""


@pytest.fixture
def repo(tmp_path):
    (tmp_path / "MAX_PROMPTS_2026-10-12.md").write_text(PROMPTS, encoding="utf-8")
    return tmp_path


def run(repo, rows, *extra):
    (repo / "DECISIONS.md").write_text("| D | text | source | status |\n" + "".join(r + "\n" for r in rows),
                                       encoding="utf-8")
    return C.main(["--repo", str(repo), "--since", "1", *extra])


def test_question_recorded_as_ruling_is_caught(repo, capsys):
    # the D78 shape: the quote sits right after a question
    row = '| D78 | Max\'s answers (MAX_PROMPTS_2026-10-12.md P19): no branch is deleted ("they may hold clues") | x | DECIDED |'
    assert run(repo, [row]) == 1
    assert "QUESTION_NEARBY" in capsys.readouterr().out


def test_the_open_correction_is_exempt(repo):
    row = ('| D153 | CORRECTION: Max\'s words were a QUESTION ("they may hold clues"), MAX_PROMPTS_2026-10-12.md P19. '
           'OPEN until Max answers | x | OPEN |')
    assert run(repo, [row]) == 0


def test_a_real_ruling_passes_strict(repo):
    row = '| D156 | Alpaca only for now | Max\'s answer "Alpaca only for now" (MAX_PROMPTS_2026-10-12.md P27-P29) | DECIDED |'
    assert run(repo, [row], "--strict") == 0


def test_run_at_2am_is_a_ruling_not_a_question(repo):
    row = '| D80 | Max said "Run the nightly job at 2 am" (MAX_PROMPTS_2026-10-12.md P19) | x | DECIDED |'
    assert run(repo, [row], "--strict") == 0


def test_paraphrase_posing_as_a_quote(repo, capsys):
    row = '| D81 | Max said "never delete any branch" (MAX_PROMPTS_2026-10-12.md P19) | x | DECIDED |'
    assert run(repo, [row]) == 1
    assert "QUOTE_NOT_IN_SOURCE" in capsys.readouterr().out


def test_missing_quote_or_source_is_a_note_unless_strict(repo):
    row = "| D82 | Max decided the universe is every buyable stock | x | DECIDED |"
    assert run(repo, [row]) == 0
    assert run(repo, [row], "--strict") == 1


def test_a_mere_mention_of_max_is_not_a_claim(repo):
    assert run(repo, ["| D83 | the screener reads Max's broker list | x | DECIDED |"], "--strict") == 0
