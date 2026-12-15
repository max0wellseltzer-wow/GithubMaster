type: prototype
status: closed 2026-12-15
blocked-by: none

## Question

Build the learning loop error -> rule: an error seen in 3+ sessions (error-atlas, allergist) becomes a proposed rule that waits for Max's OK

Build on .claude/error-atlas.jsonl (a hook log) and the clinic's allergist (same error in 3+ sessions:
workshop/maps/DEEPER.md, clinic). Answer: each error seen in 3+ sessions becomes one proposed rule line with its
evidence, written to a proposals file and shown to Max. Max's rule (brain CLAUDE.md, 2026-12-02): ask Max before
saving rules; so nothing is applied without his OK.

## Resolution

Built into the allergist, no second error-grouper: `python -B loadout/allergistGHM.py <repo> --propose [--word]`.
Each allergen (the same error signature in 3+ sessions, from the repo's transcripts) becomes ONE proposed rule line,
appended unticked (`- [ ]`) to `<repo>/.claude/rule-proposals.md` with its evidence (sessions, times, bytes of error
text, a sample call, the signature) and printed for Max. The fix in the rule comes from `.claude/error-atlas.jsonl`
(the command that passed after the same error, matched by the allergist's own blur of the atlas's error line) when
the atlas holds it, else from the allergist's needle. Worded by code; `--word` lets `hookkit.ask` word it in one line
(the single judgment point; an empty or multi-line answer keeps the code wording). A signature already in the file,
ticked or not, is never proposed again. Nothing is applied: no CLAUDE.md, settings or memory is touched (Max's rule,
brain CLAUDE.md, 2026-12-02: ask Max before saving rules). Exit 1 when new proposals were written.

Proof: `python -B loadout/allergistGHM.py --selftest` -> `ALLERGIST OK (20 cases)` (9 new: one proposal per
allergen and none for a one-off; the atlas's fix words the rule, case-blind; evidence carried; written unticked; never
twice; a ticked one not again; nothing applied; `--word` via GHM_ASK_STUB; an empty answer keeps code wording).
End to end (3 planted sessions with `fatal: needed a single revision`, this repo's atlas, CLAUDE_CONFIG_DIR at a temp
folder): `proposed  When `Bash git rev-parse` fails with "fatal: needed a single revision", do what fixed it before:
`git log --oneline -1 HEAD; ...`` exit 1; the second run: `no new proposed rules` exit 0.

Open: this cloud box holds one session's transcripts, so no real 3+-session allergen was proposed here; run it on the
PC (`--propose` on the main checkout). No bench row yet (wave 5): its saving is the hunt an allergen costs each later
session, which the allergist's bytes column already counts.
