---
name: Merged prompt, version two
purpose: build
when: as step 1 of a big ask, to merge your own additions (reframe, three directions, personalities, executable plan) into Max's previous prompt before executing it
source: ideas/PROMPT_v2_MERGED_2026-11-07.md#A, B, C, D, E
blanks: DATE, PERSONALITY_COUNT, CODE_HOST, PREVIOUS_PROMPT, FINDING_COMMAND, TEST_SETTINGS, POWER_TABLE_HEADER, POWER_TABLE_ROWS, FINDING, PROJECT, NOT_THE_CONSTRAINT, BINDING_CONSTRAINT, REFRAME_DETAIL, ASK_IN_BRIEF, PRACTICAL_DIRECTION, UNCONVENTIONAL_DIRECTION, BOLD_DIRECTION, CHOICE, CHOICE_DETAIL, PERSONALITY_ROWS, EXECUTION_STEPS, LAST_STEP_NUMBER, PR, STANDING_RULES
---
# Merged prompt, version two

Lays out Max's previous prompt verbatim with Claude's marked additions merged in: the question beneath the question, three directions and a choice, a table of personalities each with a stratagem and a checkable deliverable, and the executable plan ending in a push. Fill each {{BLANK}} before sending.

~~~~text
# The {{DATE}} prompt, version 2: Max's words, with Claude's additions merged in (step 1 of Max's last ask)

Max asked: "your own massive fascinating, useful, and spectacular/brilliant additions to the previous prompt will be added
and imbedded and merged into my own previous prompt by you as step 1 before any of this gets executed", then
"Execute fully my previous prompt using {{PERSONALITY_COUNT}} different personalities and stratagems", then "fully update the {{CODE_HOST}}
and see how well ALLLL are new unintegrated code integrates".

Max's text is quoted exactly. Everything marked **[ADDED]** is Claude's, and Max can strike any of it.

---

## A. Max's previous prompt (verbatim)

> {{PREVIOUS_PROMPT}}

---

## B. [ADDED] The question beneath the question

**The finding that reframes the ask.** Measured on {{DATE}} (`{{FINDING_COMMAND}}`), at {{TEST_SETTINGS}}:

{{POWER_TABLE_HEADER}}
{{POWER_TABLE_ROWS}}

{{FINDING}}

**The reframe.** The binding constraint on {{PROJECT}} is not {{NOT_THE_CONSTRAINT}}. It is **{{BINDING_CONSTRAINT}}.** {{REFRAME_DETAIL}}

This is the more interesting idea under "{{ASK_IN_BRIEF}}". It is checkable, and the rest of this prompt is
organised around it.

---

## C. [ADDED] Three directions, then a choice

| | direction | what it makes possible | its risk |
|---|---|---|---|
| **practical** | {{PRACTICAL_DIRECTION}} |
| **unconventional** | {{UNCONVENTIONAL_DIRECTION}} |
| **bold but plausible** | {{BOLD_DIRECTION}} |

**The choice: {{CHOICE}}.** {{CHOICE_DETAIL}}

---

## D. [ADDED] {{PERSONALITY_COUNT}} personalities, each with one stratagem and one checkable deliverable

| # | personality | stratagem | deliverable |
|---|---|---|---|
{{PERSONALITY_ROWS}}

---

## E. [ADDED] The executable plan (what "execute fully" means here)

1. Build items 1-{{PERSONALITY_COUNT}}.
{{EXECUTION_STEPS}}
{{LAST_STEP_NUMBER}}. Update {{CODE_HOST}}:
   - push the branch;
   - update {{PR}};
   - report how well the new code integrates, joint by joint.

**Standing honesty:** a speculative possibility is never written as a result. Experiments that fail are reported as
failures. {{STANDING_RULES}} stay in force.
~~~~

## Blanks
| blank | what goes here | on 2026-11-07 it was |
|---|---|---|
| DATE | the day the prompt and its measurement belong to | 2026-11-07 |
| PERSONALITY_COUNT | how many personalities and stratagems (digits or words; also the last build item number) | 12 / Twelve |
| CODE_HOST | where the work is pushed and integrated | GitHub |
| PREVIOUS_PROMPT | Max's previous prompt, quoted exactly, each line prefixed with `> ` | "Fully apply the crucible protocol harness before reading this ... design code and systems and functions for autotrade that do not have to follow any of the rules ... brain storm about 40 ... Fully apply your favorite harness after reading this" |
| FINDING_COMMAND | the command that produced the reframing measurement | python -m wild power |
| TEST_SETTINGS | the test settings the measurement used | one-sided 5% with 80% power |
| POWER_TABLE_HEADER | header and divider rows of the findings table | data tested today / years of bars / smallest detectable Sharpe, all bars / same, out-of-sample part only |
| POWER_TABLE_ROWS | one row per data set measured | hourly series (720 bars) 0.08 / 8.7 / 15.9; Kraken daily 2.0 / 1.8 / 3.2; MetaTrader EURUSD hourly 0.8 / 2.8 / 5.1; BTC weekly 13.0 / 0.69 / 1.26 |
| FINDING | what the measurement shows, in plain words | Every verdict on an hourly series today was decided by noise. No real strategy has a Sharpe of 16, so the gate ... could only pass luck. |
| PROJECT | the project being reframed | Autotrade |
| NOT_THE_CONSTRAINT | what people assume is the limit but is not | rules, and not code |
| BINDING_CONSTRAINT | the real binding constraint | evidence: the statistical power of each test |
| REFRAME_DETAIL | why that matters and what freedom is worth having, with bullets | "Freedom" that produces more tests at no power produces more noise ... freedom to *see*: more independent history; more breadth; the power stated before every verdict; evidence that accumulates forward by itself. |
| ASK_IN_BRIEF | the ask in a few words of Max's | make it less restrictive |
| PRACTICAL_DIRECTION | the practical direction's row: name, what it makes possible, its risk | Integrate: connect `wild/` to tv-tests, tv-core, tv-blend, tv-screener joint by joint / one thing instead of two / glue work |
| UNCONVENTIONAL_DIRECTION | the unconventional direction's row | Power before verdict: minimum detectable effect first, effective breadth / stops undecidable tests / favourite questions may be undecidable |
| BOLD_DIRECTION | the bold-but-plausible direction's row | The edge observatory: EVO, Apex, Market Fire over hundreds of markets, null-calibrated, forward chain / accumulating honest evidence / heavy, needs Max's PC |
| CHOICE | which direction, or which combination, is chosen | combine |
| CHOICE_DETAIL | how the choice fits together and what is done today versus proposed | The observatory is built out of the practical integrations, with power as its governing law; daily schedule left as a proposal |
| PERSONALITY_ROWS | one table row per personality: number, personality, stratagem, deliverable | 1 The Statistician ... 12 The Teacher (`wild/power.py`, `wild/universe.py`, `wild/integrate.py`, ...) |
| EXECUTION_STEPS | the numbered steps between building and pushing, starting at 2 | 2. run the observatory over Kraken's deep-history USD universe; 3. same pass on a matched null universe; 4. the integration report |
| LAST_STEP_NUMBER | the number of the push step: one more than the last of EXECUTION_STEPS | 5 |
| PR | the pull request to update | PR #110 |
| STANDING_RULES | the earlier rules that still bind | The Crucible's rules from the first half of the day |
