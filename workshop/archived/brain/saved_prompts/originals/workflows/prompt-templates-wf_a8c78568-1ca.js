export const meta = {
  name: 'prompt-templates',
  description: 'Turn this session\'s prompts into reusable templates with the specifics blanked, each checked by a second agent',
  phases: [
    { title: 'Write', detail: 'one agent per template file' },
    { title: 'Check', detail: 'one checker per template: every specific blanked, wording otherwise kept' },
  ],
}
const O = '/home/user/Autotrade/saved_prompts/originals/2026-11-07_cloud-012R3CnZ_max.md'
const A = '/home/user/Autotrade/saved_prompts/originals/2026-11-07_cloud-012R3CnZ_agent-briefs.md'
const W = '/home/user/Autotrade/saved_prompts/originals/workflows/'
const T = '/home/user/Autotrade/saved_prompts/templates/'
const RULES = `
TEMPLATE RULES (Max's ask, verbatim: "edit our prompts slightly so the specifics are blank and we can reuse them").
- Keep the prompt's wording EXACTLY as written, typos and capitals included: they are Max's words. Change only the
  specifics: names of files, folders, cards (GTnnn), sections (§nn), PRs/issues, repos, branches, sessions, dates,
  numbers that belong to one occasion (counts like "44 brainstorm results", "12 personalities", "50 skills",
  Sharpe 16, 38 markets), services/brokers (Kraken, Alpaca), tools and harness names when they are the occasion's
  choice. Replace each with a blank written {{UPPER_SNAKE_NAME}}; reuse one name where the same specific recurs.
  A general phrase that would read the same on any day stays. Where the source is several messages that were sent
  one after another to make one request (corrections, "*differently", follow-ups), join them in order into one
  template, each on its own line, still verbatim apart from the blanks.
- No secret, key, token or link may appear. Never put any other person's or session's link in.
- Write exactly one file at the path given, in this shape:
---
name: <2-5 words>
purpose: <one of: start, stay-on-goal, discover, audit, create, build, trade, keep, revive>
when: <one line: when to reach for it>
source: <the saved original(s), as path#P-or-A-number(s)>
blanks: <comma-separated blank names>
---
# <name>

<one or two plain sentences: what it does, and that each {{BLANK}} is filled before sending>

~~~~text
<the template>
~~~~

## Blanks
| blank | what goes here | on 2026-11-07 it was |
|---|---|---|
<one row per blank; the third column gives the original specific, shortened if long>
- Do not edit any other file. Do not commit.`

const JOBS = [
  ['01_whole-team-brainstorm.md', `${O} P01`],
  ['02_apply-it-to-the-plan.md', `${O} P02 and P03 (one request)`],
  ['03_simplify-without-losing-function.md', `${O} P04, P05, P06 and P10 (one request and its follow-ups)`],
  ['04_finish-my-tasks.md', `${O} P11`],
  ['05_rule-free-design-with-harnesses.md', `${O} P12, P17, P18, P19, P20 and P21: one prompt Max rewrote five times. Build the template from the fullest version (P21), and fold in any line from the earlier ones that P21 lacks`],
  ['06_fuller-freedom-three-directions.md', `${O} P22`],
  ['07_execute-with-many-skills.md', `${O} P23. It wraps a long pasted prompt: keep Max's own wrapper lines verbatim and replace the whole pasted prompt with {{PROMPT_TO_EXECUTE}}`],
  ['08_save-to-brain-and-unblock.md', `${O} P24`],
  ['09_apply-and-build-the-plan-now.md', `${O} P25`],
  ['10_finish-and-a-little-further.md', `${O} P26`],
  ['11_address-these-claims.md', `${O} P27. The quoted claims are the specifics: replace the block of quoted claims with {{CLAIMS_TO_ADDRESS}}`],
  ['12_access-check.md', `${O} P28 (the leading "/btw" was a slash-command typo; keep the words after it)`],
  ['13_continue-from-a-handoff.md', `${O} P29 (a handoff path sent alone) and P16 (a whole handoff pasted as the prompt). One template: "{{HANDOFF_PATH_OR_TEXT}}" plus, as a second variant in the same file, a short line asking to read it and do its exact next step. Do NOT copy P16's handoff body`],
  ['14_make-prompts-reusable-and-save-them.md', `${O} P30`],
  ['15_close-what-is-open.md', `${O} P31. Most of P31 is another session's report that Max pasted; inside it is Max's own one-line ask "work towards productively and professionally closing what is open". Template = a paste slot {{OTHER_SESSION_REPORT}} plus that line verbatim`],
  ['16_quick-checks.md', `${O} P07, P08, P09, P10, P13, P14, P15: short follow-ups. One file with one template line per distinct follow-up (repeats once), each with its blanks`],
  ['17_merged-prompt-v2.md', `/home/user/Autotrade/ideas/PROMPT_v2_MERGED_2026-11-07.md (the merged prompt: Max's text plus additions, sections A-E). Blank the occasion's specifics (findings, numbers, file names, the three directions' contents), keep the structure and every instruction`],
  ['18_harness-reader-brief.md', `${A} the briefs titled "Read harness group ..." and "Read persona harness shortlist ..." (A-numbers in the file). One template for the family, with the file list, group name and goals blanked`],
  ['19_skill-digester-brief.md', `${A} the briefs titled "Digest skills group ...". One template for the family`],
  ['20_check-build-verify-cards.md', `${W}phase3-close-wf_dfad1cac-a61.js: a workflow whose agent prompts are built in code (CTX, checkPrompt, buildPrompt, verifyPrompt, fixPrompt). Template = those four prompts and the shared context as plain text, with card ids, repo paths, branch names and session lines blanked; add one line saying they were run as check (parallel) -> build (sequential per repo) -> adversarial verify -> one fix round`],
  ['21_adversarial-pr-review.md', `${W}review-pr110-wf_2c3c4e23-07f.js: the same treatment (its prompts as plain text, specifics blanked, one line on how they were run)`],
]
const VERDICT = { type: 'object', properties: {
  file: { type: 'string' }, ok: { type: 'boolean' },
  problems: { type: 'array', items: { type: 'string' } },
}, required: ['file', 'ok', 'problems'] }

const results = await pipeline(JOBS,
  ([file, src]) => agent(`${RULES}\nSOURCE: ${src}\nWRITE: ${T}${file}\nRead the source text yourself (Read the file; find the numbered heading). Then write the template file. Return one line: the path written and the blanks used.`, { label: `write:${file.slice(0, 2)}`, phase: 'Write' }),
  (_, [file, src]) => agent(`${RULES}\nCHECK (read-only; do not edit): ${T}${file}, made from ${src}. Read both. Report problems: a specific left unblanked; a general phrase blanked needlessly; ANY wording change other than a blank (compare line by line); a blank missing from the table or the frontmatter; a secret or link; the shape not followed; an original value wrong in the table. ok=true only if there are none.`, { label: `check:${file.slice(0, 2)}`, phase: 'Check', schema: VERDICT }),
  (v, [file, src]) => (v && !v.ok) ? agent(`${RULES}\nFix ${T}${file} (made from ${src}) for these checker findings, editing only that file; ignore a finding that is wrong and say why:\n${JSON.stringify(v.problems, null, 1)}\nReturn one line on what changed.`, { label: `fix:${file.slice(0, 2)}`, phase: 'Check' }).then(f => ({ file, fixed: f, problems: v.problems })) : { file, ok: v ? v.ok : null },
)
return { results }
