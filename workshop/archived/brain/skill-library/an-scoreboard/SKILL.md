---
name: an-scoreboard
description: Turn competitor or vendor claims into an honest scoreboard - each row labelled MEASURED, STATED_ONLY or NOT_MEASURABLE with its source, refusing a STATED_ONLY claim written as measured, a MEASURED row with no measured value or receipt, a numeric claim with no timing method and a number on an unmeasurable claim, and setting a target 1.8x better than the claim (divided for lower-is-better metrics, from our own measurement when we have one) with BEAT or MISS against our number. Use this whenever Max collects competitor numbers (AI-networking, data vendors, brokers, tools), compares our build to someone's published figure, or a claim from a website is about to be quoted as a fact.
---
# an-scoreboard

## The problem
The eager-cray plan's §HO.2 AN row (2026-10-13) wanted every competitor claim turned into a target row: quote the
claim and its URL, label it MEASURED / STATED_ONLY / NOT_MEASURABLE, set the target at 1.8x and say how it is timed;
red when a STATED_ONLY claim is written as measured. The AN agents were stopped with 72-334 characters of output
(`agents_partial/`), so no scoreboard exists. The failure it guards against is general: a vendor's blog number gets
copied into a plan as if someone had measured it.

## Procedure
1. One row per claim in a CSV or JSONL (fields in the tool docstring). Quote the claim; give the source.
2. Label honestly: MEASURED only with our measured_value and a receipt file; otherwise STATED_ONLY.
3. Say how each number is timed (tool, duration, repeats, statistic).
4. Run the board; fix every finding; `--strict` in any gate. Add `ours` when we have our number.

## Tool
```
python an_scoreboard.py claims.csv [--factor 1.8] [--root DIR] [--strict]
  | # | competitor | metric | label | their value | target (1.8x) | ours | verdict | findings |
  | 3 | C | throughput | MEASURED | 800 req/s | >= 1440 req/s | 1500 | BEAT |  |
  N claim(s), N finding(s), N BEAT, N MISS
python an_scoreboard.py --selftest      # 10 PASS lines
```
No real claims file exists yet (§AN is NOT STARTED), so the tool has run on its selftest rows only.
Exit 0 board printed, 1 findings under --strict, 2 bad arguments.

## Proof
Selftest 10/10. Planted 6, caught 6 (`_work/p_an.json`: lower-is-better targets, measured wording, measured base,
receipt existence, timing, BEAT direction).

## Provenance
skill-foundry dry run 2026-10-16: `an-scoreboard: PASSES ALL GATES (dry run - nothing created)` (top finder hit
signal-nulls norm 0.18). Source [REAL: C:\Autotrade\plans\tv_blend_v3_raw\skills\an-scoreboard\SKILL.md, §HO.2 AN row].

Pairs with source-labels (the label vocabulary), second-source, numbers-pass and terms-reader.
