export const meta = {
  name: 'origin-only-second-read',
  description: 'Two blind readers label the 158 bullets that wait on Max as origin-session-only or anywhere, to measure the code rule against them',
  phases: [{ title: 'Label', detail: 'two independent readers, different lenses, no sight of the code rule or its marks' }],
}
const SCHEMA = { type: 'object', properties: { labels: { type: 'array', items: { type: 'object', properties: {
  n: { type: 'integer' }, origin_only: { type: 'boolean' }, unsure: { type: 'boolean' }, why: { type: 'string' } }, required: ['n', 'origin_only'] } } }, required: ['labels'] }
const BASE = `
Read /tmp/claude-0/s/384849942045/scratchpad/waits.json with Python (json.load). It is a list of 158 items. Each is one thing a past Claude session left waiting on its owner, Max: fields n, text, card, session_status, unpushed (whether that session's cloud machine was recorded as holding unpushed work).
IGNORE the field code_says_origin_only: do not read it, print it, or let it inform you. Delete it from each item right after loading (for it in data: it.pop("code_says_origin_only", None)) before you look at anything.
Do not open any file in /home/user/GithubMaster/workshop/vaults/sessions/ other than a card under cards/ when you truly need the card's context for one item (cards/<card>). Do not read collect.py or asks.py.

For EACH of the 158 items decide one thing: once Max answers it, can ANY later session on a fresh machine carry out the act (label origin_only=false), or does the act need something that exists only on the machine of the session that asked, such as uncommitted or unpushed files, a git stash, a worktree, a temp folder, a process or approval prompt that session is blocked on (label origin_only=true)?
Things on Max's own PC, on GitHub (branches, pull requests, pushed commits), in a repo's committed files, or decisions that only need his words are NOT origin-only.
Return all 158, each with n, origin_only, unsure (true when you could argue either way), and a why of at most 12 words. Work through them in order; do not skip any; count your labels before returning (must be 158).`
const lenses = [
  { key: 'strict', extra: 'Lens: be strict about evidence. Label origin_only=true only when the text itself names the thing that lives on that session\'s machine. When the text is silent, it is false.' },
  { key: 'cautious', extra: 'Lens: think as the later session that must act. If you would have to ask "where is that file or state?" and the honest answer is "only on the old session\'s machine", label origin_only=true, even when the text does not use a telltale word. Use the unpushed field as a hint, not as proof.' },
]
phase('Label')
const out = await parallel(lenses.map(l => () => agent(`${BASE}\n${l.extra}`, { label: `label:${l.key}`, phase: 'Label', schema: SCHEMA }).then(r => ({ lens: l.key, labels: r ? r.labels : null }))))
return out
