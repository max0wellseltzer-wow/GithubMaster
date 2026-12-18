export const meta = {
  name: 'forge-teeth-skeptic-fixes',
  description: 'Close the five small findings a skeptic reproduced on Forge teeth and its tests',
  phases: [{ title: 'Fix', detail: 'reproduce each, smallest fix, test red before and green after' }],
}
phase('Fix')
const r = await agent(`Work in /home/user/forge on branch claude/admiring-thompson-fcq9kv (already checked out, HEAD 1a465ea, tree clean). A skeptic ran the last commit and reproduced these five things. For each: reproduce first, then make the smallest change. Add or change a test so it fails before and passes after where a behaviour changes.
1. forge/teeth.py run_check cuts the check's output to its last 1200 bytes and only then replaces the temp copy's path with <copy>, so when the cut lands inside the path a refusal shows the tail of the temp path. Replace both path forms (as written and the real path) first, then cut. Test: a red check whose last line starts with the copy's path and is longer than 1200.
2. python3 -B -m forge teeth DIR/ws --check true, where DIR cannot be looked into (mode 000 and no right to override, for example under capsh --drop=cap_dac_override,cap_dac_read_search, or simulate by patching Path.is_dir to raise PermissionError in a test), ends in a traceback from folder.is_dir(). Make it the same plain error and exit 2 as a folder that is not there, with the reason.
3. tests/test_teeth.py test_on_windows_only_a_check_that_has_not_ended_is_stopped_by_its_pid pins the order of taskkill's flags and the private keyword name "ended" (so does the lambda in test_a_check_past_its_time_is_stopped_even_when_its_tree_cannot_be). Assert the set of flags and the pid, and let the stand-ins take *args and **kwargs, so a harmless rename or reorder does not break them. The rule they hold (a pid that has ended is not stopped) must still be held: check by planting that bug in a scratch copy.
4. test_a_splice_that_is_not_the_bug_apply_plants_is_not_planted patches teeth.Apply by its import name. Make it robust to an import rename if that is simple (patch where Apply is defined, or go through the module), else leave it and add one line in the test saying the seam is the import name.
5. docs/05-proofs.md, in the dated note about teeth on its own tests: add one plain sentence that 5 of the 60 catches are pins (three exact cut lengths: 90, 300, 1200, and two error shapes copytree does not raise today), so the 1.00 is not read as 60 user-visible behaviours.
Then run: python3 -m unittest discover -s tests -q ; python3 -m forge prove ; python3 -m forge catalog --check. Then, once, the teeth measure on itself: python3 -m forge teeth /home/user/forge --check "python3 -B -m unittest tests.test_teeth -q -f" --files forge/teeth.py --cap 60 --timeout 180 --json (about 8 minutes; other jobs run on this 4 CPU machine, run nothing else beside it) and report planted and killed.
Rules: standard-library Python only; plain words, no em dashes in repo text; never skip, disable or loosen a test (item 3 and 4 make tests less brittle while holding the same rule: show that with a planted bug). Commit as ONE new commit; do not push, do not amend. Commit trailers exactly:
Co-Authored-By: Claude Fable 5.2 <noreply@anthropic.com>
Claude-Session: https://claude.ai/code/session_012R3CnbMoi1FH8EK8b8wX51
No model name anywhere. Scratch files only under /tmp/claude-0/s/384849942045/scratchpad/dogfood/forge-fix/. Leave no process running and nothing in /usr/local/bin or ~/.local/bin.`, { label: 'fix:forge-teeth', phase: 'Fix', schema: { type: 'object', properties: {
  commit: { type: 'string' },
  per_item: { type: 'array', items: { type: 'string' } },
  suite: { type: 'string' }, teeth_after: { type: 'string' }, open: { type: 'array', items: { type: 'string' } } },
  required: ['commit', 'per_item', 'suite', 'teeth_after', 'open'] } })
return r
