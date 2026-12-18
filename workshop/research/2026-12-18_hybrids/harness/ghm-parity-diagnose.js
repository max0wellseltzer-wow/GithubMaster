export const meta = {
  name: 'ghm-parity-diagnose',
  description: 'GithubMaster: find why the native parity check shows 2 mismatches on master here (bigwrite_cap, again), verify the cause, fix if it is a real fault',
  phases: [
    { title: 'Diagnose', detail: 'two independent diagnosers, one per mismatch' },
    { title: 'Verify', detail: 'a skeptic tries to refute each cause' },
    { title: 'Fix', detail: 'only if a cause is a real fault in the repo' },
  ],
}
const COMMON = `
Repo: /home/user/GithubMaster, branch claude/admiring-thompson-fcq9kv (checked out; draft PR #409 open for an unrelated change in workshop/vaults/sessions/). Read CLAUDE.md rules: never read workshop/archived/, do not edit config/checks.txt or twins-allowed.txt, graphify-out/ is generated.
The check: GithubMaster's CI job "native" builds the C++ ports and compares each with its Python script:
  c++ -O2 -std=c++17 -Wall -Wextra -Werror -o /tmp/claude-0/s/384849942045/scratchpad/localci/tmp/ghm-x loadout/plugins/native/*.cpp
  uv run -q --no-project --python 3.12 python -B loadout/plugins/native/parity.py --exe /tmp/claude-0/s/384849942045/scratchpad/localci/tmp/ghm-x
GitHub starts no hosted job on this account (billing), so nobody has seen this job run for a while. Run here (Linux cloud container, user root, a Claude Code session with its own environment variables set) it prints 2 BAD lines, the same on this branch and on origin/master (a clean worktree of origin/master is at /tmp/claude-0/s/384849942045/scratchpad/localci/tmp/master; logs: /tmp/claude-0/s/384849942045/scratchpad/localci/parity-master.log). The branch does not touch loadout/plugins/native.
Put scratch files only under /tmp/claude-0/s/384849942045/scratchpad/localci/diag/. Another heavy job may be running; be patient with timings.
`
const CAUSE = { type: 'object', properties: {
  mismatch: { type: 'string' }, cause: { type: 'string' },
  kind: { type: 'string', enum: ['repo-fault-python', 'repo-fault-native', 'repo-fault-parity-harness', 'machine-only', 'unknown'] },
  minimal_repro: { type: 'string' }, evidence: { type: 'string' },
  would_fail_on_github_runner: { type: 'string' }, proposed_fix: { type: 'string' },
}, required: ['mismatch', 'cause', 'kind', 'minimal_repro', 'evidence', 'would_fail_on_github_runner', 'proposed_fix'] }

const items = [
  { key: 'bigwrite_cap', detail: 'bigwrite_cap: for one Edit event whose new content is over 1,000,000 bytes, the Python script answers deny ("[bigwrite.cap] Content over 1,000,000 bytes is not written into the repo\'s files...") and the native port answers nothing.' },
  { key: 'again', detail: 'again (recall.again): for UserPromptSubmit events that repeat an earlier session\'s prompt, the Python script answers nothing and writes no state, while the native port answers "[recall.again: an earlier session here was asked much the same..." and writes a state file. So here it is the Python side that is silent.' },
]

const results = await pipeline(items,
  (it) => agent(`${COMMON}
Diagnose this one mismatch to its root cause: ${it.detail}
Method: build a feedback loop first (run only this piece's parity cases, or call the Python script and the native exe by hand with the same event on stdin and the same environment parity.py gives them; read parity.py to see exactly how it runs each side). Then bisect the difference: environment variables (this session sets many CLAUDE_* and other variables; try env -i with only PATH and HOME), the user (root), the Python version (3.11, 3.12, 3.13 are all here via uv run --no-project --python X.Y), HOME contents (~/.claude), the temp folder, the size of stdin, time and dates. State a hypothesis, test it, and do not stop at the first story that fits: show the one change that flips the result. Decide the kind: a real fault in the Python script, in the native port, in the parity harness, or something only this machine does. Say whether a fresh GitHub ubuntu runner would also fail, and why you think so. Do not change repo files.`, { label: `diagnose:${it.key}`, phase: 'Diagnose', schema: CAUSE }),
  (cause, it) => agent(`${COMMON}
A diagnoser says this about the mismatch "${it.key}": ${JSON.stringify(cause)}
Try to REFUTE it. Run its minimal repro yourself. Find a case where its stated cause is present and the mismatch is not, or absent and the mismatch still is. Check its claim about a fresh GitHub runner against what you can test here (env -i, a non-root user if one can be made cheaply with a scratch HOME, other Python versions). Default to refuted when you cannot reproduce. Do not change repo files. Report: holds (true/false), what you ran and saw, and the corrected cause if it was wrong.`, { label: `verify:${it.key}`, phase: 'Verify', schema: { type: 'object', properties: {
    holds: { type: 'boolean' }, ran: { type: 'string' }, corrected_cause: { type: 'string' },
    kind: { type: 'string', enum: ['repo-fault-python', 'repo-fault-native', 'repo-fault-parity-harness', 'machine-only', 'unknown'] }, fix_to_make: { type: 'string' },
  }, required: ['holds', 'ran', 'kind'] } }).then(v => ({ key: it.key, cause, verdict: v }))
)

const real = results.filter(Boolean).filter(r => r.verdict && r.verdict.kind && r.verdict.kind.startsWith('repo-fault'))
log(`parity: ${results.filter(Boolean).length} diagnosed, ${real.length} real repo fault(s)`)
if (!real.length) return { results, fix: null }

phase('Fix')
const fix = await agent(`${COMMON}
These parity mismatches were diagnosed and independently verified as real faults in the repo: ${JSON.stringify(real)}
Fix each at its cause, smallest change that holds, so that the Python script and the native port agree and the piece does what its README says. If the piece has a selftest, add the failing case to it first (red, then green). Keep both sides in step (a piece's Python script and its C++ port must answer alike).
Then run, and report the exact last lines of each:
  the parity command above (must print no BAD line)
  python -B workshop/bench/benchGHM.py --selftests
  python -B workshop/bench/verifyGHM.py   (must print VERIFY OK; about 1.5 minutes)
If verifyGHM or a commit hook says a generated file (workshop/maps/PIECES.md, a surface case) is stale, regenerate it the way the repo's README says, never by hand.
Commit on this branch as one commit whose message says what was reproduced and why it was wrong. Trailers must be exactly:
Co-Authored-By: Claude Fable 5.2 <noreply@anthropic.com>
Claude-Session: https://claude.ai/code/session_012R3CnbMoi1FH8EK8b8wX51
No model name anywhere. Plain words, no em dashes. Do not push. If a fix is larger than about 40 lines or changes what a guard refuses, do not make it: report it as left, with the reason.`, { label: 'fix:ghm-parity', phase: 'Fix', schema: { type: 'object', properties: {
  fixed: { type: 'array', items: { type: 'string' } }, left: { type: 'array', items: { type: 'string' } },
  parity_result: { type: 'string' }, selftests_result: { type: 'string' }, verify_result: { type: 'string' }, commits: { type: 'array', items: { type: 'string' } },
}, required: ['fixed', 'left', 'parity_result', 'verify_result', 'commits'] } })
return { results, fix }
