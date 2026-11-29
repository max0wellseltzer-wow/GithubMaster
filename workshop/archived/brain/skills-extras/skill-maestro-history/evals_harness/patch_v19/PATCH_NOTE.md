# v19 patch for maestro.py (+ one line in introspect.py), from session max-b0, 2026-10-24 ~15:50

Files in this folder:
- `maestro_v19_evaluate_findable.diff` - unified diff against `maestro_snapshot.py` (your working copy as of ~15:40) and
  against introspect.py; 7 hunks. `git apply --3way` or read the hunks and retype: each is a self-contained exact-string edit.
- `make_patch.py` - regenerates the diff from the CURRENT live maestro.py (it copies the file, never writes it); rerun it
  after you land and the diff is against your final text. It exits 2 and names the hunk if any anchor string moved.
- `maestro_patched.py`, `introspect_patched.py` - the patched copies, if you prefer to diff by eye.

## (a) evaluate() infers the operations the way score() does when think_first = no
`lib.concept_per` was never set in evaluate(): with the user's ruling the real sheet runs the concept reading (weight 2.0) from
`infer_tags`, the eval never did. Every eval number measured a different ranking than the one that runs. The patch adds
`infer: bool = True` to evaluate(), loads vocab + mechanisms once, and per probe sets `lib.concept_per` exactly as score()
does (then clears it). Gated on `WEIGHTS["concept"]` and on `fused`. `eval --no-infer` measures without it, so the
reading's own effect is one `trend --compare` away. The EVAL row carries `"inferred": true|false`.
Hunks: the signature + 2 lines after `rows = ...`; the loop head; the return dict; the `res = evaluate(...)` call; FLAGS.

## (c) findable_v17: the "no negative trigger" hint becomes specific
It fired on 739 of 741 skills (every description over 150 chars): no information. Now it fires only when the skill has
survey look-alikes (`cards/tested.jsonl` overlaps) AND one of them outranks the skill for its own first sentence in the
fused top 12, and it names that neighbour: "add 'Not for <neighbour's job> (use <neighbour>)'".

## introspect.py (one line)
Its "altered really switches the readings off" check zeroes raw/body/network/meaning; with (a) the concept reading
runs in eval too, so the check zeroes `concept` as well. Without this line the check fails (it did, in my test copy).

## Verified
Test copy of the whole skill folder (minus state) in this scratchpad with the two patched files: `maestro.py --selftest`
-> introspect 15/15, hindsight 23/23, rerank 6/6, conduct 15/15, index 7/7, concert 14/14; the only failures are the two
`inverse` checks ("blind: used on a prompt whose words never reach it", "render names the three lists and the verdict")
and the `meaning` check "skill texts: every skill incl. the Maestro and Anthropic's carry purpose", and those three fail
on the UNPATCHED snapshot too (108/110 before the patch, your in-progress work). Not measured yet: the eval with
`infer` on vs off on both keys - that is the first thing to run after you apply it (`eval --misses` on the 58 took
>10 min here because the meaning reading runs the venv once per query from the system python; run evals under
`~/venvs/maestro-meaning/Scripts/python.exe` so the model loads once).

## Also in my lane, landed by hand (only these paths), for your pull
- hindsight.py: `maestro.py hindsight reach [--since D]` - the whisper hook measured in the real transcripts (the
  attachment records with hookEvent UserPromptSubmit): followed 11/32 (any pick), 3/32 (first pick), recall 11/84;
  diversity 194 of 793 skills ever reached for (24%), 64 of 793 since 10-22 (8%); CONTEXT-DRIVEN skills (used >= 3
  times after prompts sharing <= 1 word with their description): skill-health, code-cage, staged-secret-scan,
  open-steps-sweep, lace-cycle, skills-index ... Cache row shape v4 (one full rescan, done).
- rerank.py: `rerank train --split D --dev-heldout [--test FILE]` (the 58 join the training side), and the features now
  include every weighted extra reading (meaning, asks, mode, personal ...) with a constant feature set.
- cards/tested.jsonl: 25 cards re-stamped (24 partial -> works with `retest` evidence + `survey_verdict`); does/asks untouched.
- evals/harness/: the pressure and trigger harnesses, eval_split.py (top-3 split by context-driven vs purpose keys:
  held-out 46% vs 37%; walk-forward 29% vs 21%, and 48 of the 81 walk-forward keys are context-driven).
- references/HISTORY_v19.md.
