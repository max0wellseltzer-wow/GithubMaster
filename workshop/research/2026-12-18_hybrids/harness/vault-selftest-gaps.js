export const meta = {
  name: 'vault-selftest-gaps',
  description: 'Close the selftest gaps a skeptic reproduced in the sessions vault tools (asks.py, collect.py)',
  phases: [{ title: 'Close', detail: 'one case per gap, each shown red with the bug planted' }],
}
phase('Close')
const r = await agent(`Work ONLY in the git worktree /home/user/ghm-bridge (branch bridge-wip, HEAD 58a70ca74, tree clean). Do not touch /home/user/GithubMaster or /home/user/deck.
A skeptic planted bugs by hand in workshop/vaults/sessions/asks.py and collect.py (an older state of them; line numbers have moved, find the code by its words) and showed the two selftests stay green for these. For each, add the selftest case in the style already used (numbered cases in asks.py; the asserts in collect.py's selftest). For each new case, show it is real: plant the named bug in a scratch copy, see the selftest fail, restore.
1. asks.py find_menu: "min(99, ...)" changed to 100 lets "answer" file a reply whose menu name no menu ever printed. Where 107 bullets already wait in the selftest, assert that the name of places 1 to 100 with ": 1 later" is refused (exit 2, the words "no longer") and files nothing.
2. collect.py: the re-confirm note in UNDONE.md when only the BULLET names an act that cannot be undone and the answer is a plain "yes" (the line "if NO_UNDO.search(word) or NO_UNDO.search(text)" cut to its first half stays green). Assert the UNDONE.md line carries "re-confirm with Max before the act" for such a bullet.
3. The word lists at module level (teeth plants only inside def bodies, so they are outside its number): collect.py HELD, HELD_IF, MAX_PC, FREED and NO_UNDO, and asks.py FIXED, SAYS, WORD, MORE, NAMED. Add one table-driven case in collect.py's selftest: rows of (bullet text, unpushed flag, expected origin_only result truthy or not) with at least one row per alternative of HELD, HELD_IF, MAX_PC and FREED, and one answer per NO_UNDO stem (discard, delete, remove, drop, wipe, erase, purge, overwrite, force: use the stems the regex really has) checked for the re-confirm note. In asks.py: "forget" and "done" on a held bullet are written; one reply_words line each for "tell the session", curly quotes, single quotes, "and", and the named-session form. Read each regex first and write rows that the CURRENT code passes; if a row shows the current code is wrong against what the README promises, do not bend the test: report it and fix the code only if the fix is one small obvious change.
4. asks.py take_answer: the equal-time side of "a row with the same or a newer time is already filed". Hand the same reply line in twice at the same time: second call adds 0 rows, the row count stays.
5. collect.py: the order of "answers that match no bullet" (sorted(...) changed to list(...) stays green). Give the selftest a second and third orphan key and assert the lines come in a-z order.
6. Two asserts lean on private shapes: the case that swaps globals()["HERE"] for brain_lint (give brain_lint a folder argument the way main() got "here", and pass it), and the tuple compare in collect.py's lessons selftest ("got[0][2][0] == (lines[0], cards[0])": compare the two values, not the tuple type).
7. Small, from another review: an OSError while READING the vault in "asks.py deck push" or "deck pull" (for example ANSWERS.tsv or a card that cannot be read) ends in a traceback. Make it one plain line and exit 2, nothing written, with a case.
Also add to workshop/vaults/sessions/README.md, next to where the selftests are described (or in one short line where it fits): the two selftests must be judged by their last printed line ("asks selftest ok", "collect selftest ok"), not by the exit code alone, and never run with python -O (it switches the asserts off).
Then run: python -B workshop/vaults/sessions/asks.py --selftest ; python -B workshop/vaults/sessions/collect.py --selftest ; python -B workshop/vaults/sessions/collect.py (must change no tracked page: git status shows only your files). Commit as ONE new commit on bridge-wip (the commit gate takes about 2 minutes; if its dupes check flags a new name, rename yours). Do not push, do not amend.
Rules: standard-library Python only; plain words, no em dashes in repo text; never skip, disable or loosen a test; every open() in text mode names encoding; never set DECK_HUMAN or answer a Deck ask (the stand-in deck program in the selftest is the only way the answered path is exercised). Commit trailers exactly:
Co-Authored-By: Claude Fable 5.2 <noreply@anthropic.com>
Claude-Session: https://claude.ai/code/session_012R3CnbMoi1FH8EK8b8wX51
No model name anywhere. Scratch files only under /tmp/claude-0/s/384849942045/scratchpad/bridge/gaps/. Leave no process running.`, { label: 'close:vault-gaps', phase: 'Close', schema: { type: 'object', properties: {
  commit: { type: 'string' },
  per_item: { type: 'array', items: { type: 'object', properties: { item: { type: 'string' }, case_added: { type: 'string' }, red_with_bug: { type: 'boolean' }, note: { type: 'string' } }, required: ['item', 'case_added', 'red_with_bug'] } },
  code_wrong_found: { type: 'array', items: { type: 'string' } },
  checks_run: { type: 'array', items: { type: 'string' } }, open: { type: 'array', items: { type: 'string' } } },
  required: ['commit', 'per_item', 'code_wrong_found', 'checks_run', 'open'] } })
return r
