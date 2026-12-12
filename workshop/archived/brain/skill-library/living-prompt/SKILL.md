---
name: living-prompt
description: Turn a request into a LIVING PROMPT - a file Max can read, edit and restrict before, during and after it runs - then execute it several ways at once, let each run rewrite the prompt (versioned, with the reason) and breed the adjacent prompts it reveals. Carries the spirit of the 2026-10-11 screener session (answer the literal question on real data, run it three ways, restrictions earned by scars and allowed to expire, an oracle that shares no code, a named verdict). Use whenever Max asks for prompts to be written, evolved, combined, hybridized, "restricted", run in many ways, or says "the spirit of the last N prompts", "write the prompt and run it", "evolve the prompt as it runs", "prompts having sex", "make a hybrid of my previous prompt and N prompts of your choosing", "restrict the restrictions"; and for any open-ended ask where the prompt itself should improve while the work happens.
---

# living-prompt

A prompt here is not a message that vanishes. It is a file in `C:\Autotrade\living_prompts\` that holds the prompt's
current text, Max's edits, its restrictions, its dials, every version, every run, and its offspring. The skill
executes it, and the execution writes back into it. Max can open the file at any moment and change anything; his
edits win, and the skill re-reads the file at every step boundary.

Read `references/genome.md` first (the spirit: seven genes, each with the receipt that earned it). The dials are in
`references/dials.md`; the file layout is `templates/living_prompt.md`. Sibling skills: `code-cage` builds inside a
cage, `lace-cycle` keeps the scar ledger (`lace-cycle/references/scars.md`), the hybrid protocol (below) is the short form of
"restrict the restrictions", `doubt-mind` is the thinking style this skill runs on. `command-tour` is how a finished build is tried by hand, and
`screener-ask` is the map of the screening commands a prompt will usually run.

## The run cycle

**0. BIRTH (or re-read).** New request -> copy the template to `living_prompts/LP-<nnn>_<slug>.md` (next free
number). Existing one -> re-read it whole; anything under "Max's edits" overrides everything else in the file.
Record the parents: the prompts (quoted) it was born from.

**1. BEFORE: the comprehension card** (5 lines at the top of the file, rewritten each run):
- ANSWER: the literal question this run must answer, in Max's words, and the real data it will be answered on.
- WAYS: which lenses run this time (at least two that pull apart; `dials.md`).
- BARS: at most three, each with the scar that earned it and the check that would turn it red.
- FAILS IF: what result would show the prompt was wrong (one line). Write it before looking.
- MAX CAN: the one edit that would change this run the most (so he knows where to put his hand).

**2. CROSS (when there are two or more parents).** Offspring are made by crossing, never by averaging: take the
literal goal of one parent, the hardest earned bar of another, the lens of a third. Write the cross as a new
prompt version and say which gene came from which parent. A cross that inherits no bar is refused.

**3. DURING: execute each way.** Build with `code-cage` (in a clone, under the pen, as the workspace requires). Run on
real data, not only on tests. At every step boundary: re-read the file (Max's edits), append one line to the run
log (what ran, its receipt), and when the run TEACHES something, revise the prompt:
- a new scar (the code or the data was wrong in a way no bar foresaw) -> a new bar may be added, citing the scar;
- a bar that caught nothing on this use -> mark it EXPIRING; on its second empty use, drop it;
- the question turned out ill-posed -> rewrite the ANSWER line and say why.
Every revision is a new version: number, the diff in one line, the reason. Never edit an old version.

**4. AFTER: grade, harvest, breed.**
- Grade the answer with `doubt-mind`: TRUSTED or FRAGILE, every failing check named.
- Harvest: each new scar is appended to `lace-cycle/references/scars.md` in its format (date, what broke -> RULE).
- Breed: each adjacent need the run uncovered becomes an offspring line (`LP-<parent>.<k>`: one-sentence prompt,
  which gene it carries). Offspring are queued, not silently run, unless the `offspring` dial says run-one.
- Seal: if the answer predicts anything, the `seal` dial writes the prediction and its scorer BEFORE the outcome
  exists, commits and pushes it (DESIGN_RULES_v2 rule 6), and the next version of the prompt is "score the seal".

**5. REPORT** (receipt-report skill): the answer first, then the verdict, then the ledger, then what Max can edit.

## Hard edges (never bend)
- prompts/ in any project is Max's: never write there. Living prompts live in `C:\Autotrade\living_prompts\`.
- A version, a run-log line and a seal are append-only. A correction is a new line.
- Max's edits are obeyed as written; if one conflicts with a workspace rule, stop and say which rule.
- No number in the file without the command or file that produced it.

## The tool (ships with this skill)
```python
from lp_version import current_version, max_edits, revise, append_run, check_append_only
new = revise(text, "new prompt text", diff="ANSWER narrowed", reason="question ill-posed", date="2026-10-15")
new = append_run(new, ["2026-10-15 14:02", "3", "what ran", "receipt", "TRUSTED"])
assert check_append_only(text, new) == []
```
`python lp_version.py --selftest`; `python lp_version.py --check old.md new.md` compares two copies. It works on the
`templates/living_prompt.md` layout: a revision bumps `vN` to `vN+1` and appends the version row (refused without a diff or
a reason), run rows go to the Run log table, and any edit to earlier lines of Versions / Run log / Seals is reported.

## Hybrid protocol: restrict the restrictions (merged from hybrid-protocol)

The short form, for "make a hybrid of my previous prompt and N prompts of your choosing". Worked example: `HYBRID_PROTOCOL_2026-10-11.md`.
1. **Name the previous prompt (P0)** in one sentence, including its ORDER ("work first, propose after").
2. **Choose the N prompts from Max's own words** this session (quote them), preferring ones that pull apart (speed vs honesty vs plainness vs challenge-the-premise); one line on what each contributes.
3. **Level 0, anchor:** no claim without a receipt; unfinished work is written as unfinished.
4. **Level 1:** at most three bars on the work, each making the lazy answer illegal. **Level 2:** every bar names the check that would turn it red.
5. **Level 3, bars expire:** a bar that caught nothing on its next use is dropped; one that caught something stays with the catch beside it.
6. **Execute immediately** on the real state of the work (the four looks and a ledger) and report which bars did something.

```python
from bar_ledger import validate_bars, apply_use, check_claims
validate_bars(bars)                      # [] when <=3 bars and each names its red-check (Levels 1-2)
bars, report = apply_use(bars, {"bar name": "what it caught"})   # Level 3: KEEP with catch / DROP
check_claims(claims)                     # Level 0: claims with no receipt and not marked UNFINISHED
```
`python bar_ledger.py --selftest`: a fourth bar or a bar with no check is refused; expiry is applied mechanically.
