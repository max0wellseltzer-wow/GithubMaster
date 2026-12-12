I found no test for `claims_answers.py`, but I couldn't confirm that none exists anywhere. I don't have a Grep or directory-listing tool, so I couldn't search `test_*.py` files for imports of it. I read these likely paths and none of them exist:

- `loadout/checks/claims/claims.answers/test_claims_answers.py`
- `loadout/checks/claims/claims.files/test_claims_files.py`
- `loadout/checks/claims/test_claims.py`
- `loadout/tests/test_claims_answers.py`
- `tests/test_claims_answers.py`

A full Grep of the repo is NOT CHECKED. The only check I can show is the built-in `--selftest` (`claims_answers.py:92-117`). It covers 7 transcripts, the `stop_hook_active` case, quoting the question, and the case with no transcript path. It doesn't cover the 5-letter prefix match (`:73`), the common-word filter (`:26-28`, `:72`), `isMeta` and `<…>` prompts (`:38`, `:44`), queued messages not from a human (`:36`), prompts given as a list of parts (`:41-42`), bad JSON lines (`:51-56`), removing repeated questions (`:71`), or the cap of 4 quoted questions and the 120-character cut (`:88`).

I also couldn't find any test files next to it to copy their style. So the file below follows the module's own selftest: the same `user`/`queued`/`says`/`tool` transcript builders, and `reply()` called on a temp transcript.

**Facts the tests rely on (from lines I read):**
- The folder name `claims.answers` has a dot in it, so a normal import won't work. The test loads the module with `importlib` by file path.
- When the module loads, it finds `hookkit` itself by adding `loadout/kits` to the path (`claims_answers.py:22-24`). That file exists at `loadout/kits/hookkit.py`.
- `kit.block(text)` returns `{"decision": "block", "reason": text}` (`loadout/kits/hookkit.py:143-144`).
- `reply()` only reads the transcript file (`claims_answers.py:78-89`): no network, no git, no tokens.
- `kit.sandbox()`, which `selftest()` uses, only runs local `git` and `mkdtemp` (`hookkit.py:292-300`).

**Proposed file:** `loadout/checks/claims/claims.answers/test_claims_answers.py`

```python
"""pytest for claims_answers.py: the Stop hook that sends back an owner's question no reply touched.
No network, no tokens: every case writes a small transcript to tmp_path and calls reply() on it."""

from __future__ import annotations

import importlib.util
import json
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
_spec = importlib.util.spec_from_file_location("claims_answers", HERE / "claims_answers.py")
ca = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(ca)


# --- transcript lines, as in the module's own selftest -------------------------------------------------------
def user(t):
    return json.dumps({"type": "user", "message": {"role": "user", "content": t}})


def user_parts(*texts):
    return json.dumps({"type": "user", "message": {"role": "user",
                                                    "content": [{"type": "text", "text": t} for t in texts]}})


def meta(t):
    return json.dumps({"type": "user", "isMeta": True, "message": {"role": "user", "content": t}})


def queued(t, kind="human"):
    origin = {"kind": kind} if kind is not None else None
    att = {"type": "queued_command", "prompt": t}
    if origin is not None:
        att["origin"] = origin
    return json.dumps({"type": "attachment", "attachment": att})


def says(t):
    return json.dumps({"type": "assistant", "message": {"role": "assistant",
                                                         "content": [{"type": "text", "text": t}]}})


TOOL = json.dumps({"type": "user", "message": {"role": "user", "content": [{"type": "tool_result"}]}})


@pytest.fixture
def run(tmp_path):
    def _run(lines, **extra):
        path = tmp_path / "t.jsonl"
        path.write_text("\n".join(lines), encoding="utf-8")
        return ca.reply({"transcript_path": str(path), **extra})
    return _run


# --- reply(): blocks or stays silent ----------------------------------------------------------------------
@pytest.mark.parametrize("lines, blocked", [
    ([user("Do I merge PR 87 now?"), says("Yes, merge it.")], False),
    ([user("build it"), queued("do I merge PR 87?"), TOOL, says("Built the plugins.")], True),
    ([user("build it"), queued("do I merge PR 87?"), says("Built. Merge: yes.")], False),
    ([user("hello?"), says("Hi.")], False),
    ([user("hello?"), TOOL], True),
    ([user("what about graphs?"), says("x"), user("fix the bug"), says("Fixed.")], False),
    ([user("fix the bug"), says("Done.")], False),
], ids=["answered", "mid-turn missed", "mid-turn answered", "greeting with text", "greeting no text",
        "old turn ignored", "no question"])
def test_selftest_cases(run, lines, blocked):
    assert (run(lines) is not None) is blocked


def test_block_shape_and_quote(run):
    got = run([user("go"), queued("do I merge PR 87?"), says("Built.")])
    assert got["decision"] == "block"
    assert got["reason"].startswith("[claims.answers]")
    assert '"do I merge PR 87?"' in got["reason"]


def test_first_five_letters_count_as_said(run):
    assert run([user("Should I refactor the parser?"), says("Refactoring is done.")]) is None


def test_common_words_are_not_a_subject(run):
    # should, have, that are all COMMON: the question has no subject, so any text answers it
    assert run([user("Should we have that?"), says("Ok.")]) is None
    assert run([user("Should we have that?"), TOOL]) is not None


def test_only_the_untouched_question_is_sent_back(run):
    got = run([user("Is the parser fixed? And the cache?"), says("The parser is fixed.")])
    assert '"And the cache?"' in got["reason"]
    assert "parser is fixed?" not in got["reason"]


def test_stop_hook_active_never_blocks(run):
    assert run([user("do I merge?"), TOOL], stop_hook_active=True) is None


def test_missing_transcript_is_silent(tmp_path):
    assert ca.reply({"transcript_path": str(tmp_path / "none.jsonl")}) is None


# --- what counts as the owner's words ---------------------------------------------------------------------
def test_meta_and_tagged_prompts_are_not_the_owner(run):
    assert run([user("fix it"), meta("why the cache?"), says("Fixed.")]) is None
    assert run([user("<command-name>why the cache?</command-name>"), says("Fixed.")]) is None


def test_queued_from_non_human_is_ignored(run):
    assert run([user("fix it"), queued("why the cache?", kind="task-notification"), says("Fixed.")]) is None


def test_queued_without_origin_counts_as_human(run):
    assert run([user("fix it"), queued("why the cache?", kind=None), says("Fixed.")]) is not None


def test_queued_before_any_typed_prompt_is_ignored(run):
    assert run([queued("why the cache?"), says("x")]) is None


def test_list_content_prompt_is_read(run):
    assert run([user_parts("fix it.", "Why the cache?"), says("Fixed.")]) is not None


def test_bad_lines_are_skipped(run):
    assert run(["not json", "[1, 2]", user("do I merge PR 87?"), says("Merge it.")]) is None


# --- the message ------------------------------------------------------------------------------------------
def test_repeated_question_is_quoted_once(run):
    got = run([user("why the cache?"), queued("why the cache?"), says("Fixed.")])
    assert got["reason"].count('"why the cache?"') == 1


def test_at_most_four_questions_each_cut_at_120(run):
    got = run([user("alpha? bravo? charlie? delta? echoes?"), says("Working.")])
    for q in ("alpha?", "bravo?", "charlie?", "delta?"):
        assert f'"{q}"' in got["reason"]
    assert "echoes?" not in got["reason"]

    long_q = "why " + "zebra " * 40 + "?"
    got = run([user(long_q), says("Working.")])
    assert f'"{long_q[:120]}"' in got["reason"]
    assert long_q.strip() not in got["reason"]


# --- unanswered() directly ----------------------------------------------------------------------------------
def test_unanswered_nothing_said_returns_every_question():
    assert ca.unanswered(["Fixed it. Can you deploy? Now?"], "") == ["Can you deploy?", "Now?"]


# --- the module's own selftest ----------------------------------------------------------------------------
def test_module_selftest_passes():
    assert ca.selftest() == 0
```

**Notes on the expected values** (worked out from the regex and the word filter, not from running anything):
- `"Refactoring is done."` counts as answering "refactor the parser" because the first 5 letters, `refac`, appear in the reply (`:73`).
- `"why the cache?"`: `QUESTION` captures the whole sentence, and `cache` (5 letters, not a common word) is its subject. `"Fixed."` doesn't contain `cache`, so it's sent back.
- For `"Fixed it. Can you deploy? Now?"` with no reply text, `QUESTION` (`[^?.!\n]*\?`, `:29`) yields `" Can you deploy?"` and `" Now?"`. After `.strip()` (`:71`), both are returned because the reply text is empty (`:73`).
- The long question has 4 + 6×40 + 1 = 245 characters. Only the first 120 are quoted (`:88`).

**This test was NOT RUN.** I can only read files, so I couldn't run pytest, the module's `--selftest`, or a search for existing tests. `test_module_selftest_passes` runs local `git` through `kit.sandbox()`. If git is missing, those calls quietly return `""` (`hookkit.py:90-91`), so that test should still pass, but that is NOT CHECKED.
