# Precision of stale_law.py, by readers who did not write it

Each version drew a seeded random sample of 20 hits (`sample_vN.jsonl`); a fresh Sonnet reader who had not seen the script or the
earlier labels judged every row FINDING (a session reading it today would be misled), NOISE or NOT-HERE (`sample_labels_vN.jsonl`),
with one sentence of reason each. `python -I precision.py sample_v1.jsonl sample_labels_v1.jsonl ...` recomputes this table.
Kill rule, written before the first sample: fewer than 5 FINDING in 20 means the detector is noise and its report is not for sessions.

| version | hits it reported | sample | FINDING | NOISE | precision (exact 95% interval) | verdict |
|---|---|---|---|---|---|---|
| 1 | 311 (all) | seed 1 | 4 | 16 | 0.20 (0.06 to 0.44) | KILLED |
| 2 | 59 live in 42 files | seed 2 | 10 | 10 | 0.50 (0.27 to 0.73) | survives |
| 3 | 41 live in 33 files | seed 3 | 9 | 11 | 0.45 (0.23 to 0.68) | survives; no better than 2 |

By reach (FINDING / judged), versions 2 and 3 pooled: rule files 6/7, skills 9/15, harnesses 4/12, brain notes 0/3, plan cards 0/3.
So the detector is worth reading for rule files and skills, and its harness and brain-note hits need a human eye more often than not.

## What each reader taught, and what version 2 and 3 built in
- Reader 1: nine of sixteen noise rows were dated dumps older than the ruling; OPEN rows that a later ruling answered are not reversals;
  "replaced by Dn" inside a row's text is not about that row; an old-literal hit named the wrong line; a cited id in a sentence that is
  still true is a stale id, not a stale claim. Built in: a live/history split by reach and date, answered questions counted apart, the
  passive form read only in the status cell, the right line, a rule cue plus a topic word required on the citing line.
- Reader 2: partial rulings matched too broadly (D154, D189, D131); incidental quoted examples matched as literals; mirrors of the
  decisions ledger and text under a SUPERSEDED banner are history; the same stale rule repeats across files. Built in: a distinctive-word
  test for partial rulings, generic literals dropped, ledger mirrors and banners skipped, the report grouped by file.
- Reader 3 (version 3): an id inside an example list or an "id collision" sentence is not a citation (D1 in downstream-view and
  rule-conflict); partial rulings D69 to D161, D106 to D108 and D101 to D111 still match text about the part that stands; a verbatim Max
  quote under "Before that:" and a brainstorm transcript are archival; "D1 terms" points at the limit D187 kept. **Not built in**; left for
  a version 4 if Max wants one, because two readers in a row put the precision near one half and a fourth pass risks tuning to the readers.

## The findings three readers agreed on
Rule files and skills that still state, as current, a rule Max lifted:
- "never automate TradingView (D1)": D187 (2026-10-24) allows automation within TradingView's terms. `MASTERFILE.md`, `LIVE_PATHS.md`,
  `harnesses/projects/pc-instance-brief.md`, `harnesses/projects/pc-feed.md`, `skill-library/effort-relief/SKILL.md`.
- "Kraken is never contacted (D74)", "no scripted pulls from Kraken (D74(c))": D183 (2026-10-22) switched Kraken pulls on and retired the
  ban's tests. `LIVE_PATHS.md`, `MASTERFILE.md`, `CLAUDE_COMPONENTS.md`, `harnesses/projects/pc-instance-brief.md`, `skill-library/screener-ask/SKILL.md`,
  `skill-library/terms-gate/SKILL.md`, `skill-library/running-guard/SKILL.md`, `skill-library/data-hygiene/SKILL.md`, `skill-library/feed-poller-add/SKILL.md`,
  `skill-library/feed-revision-rate/SKILL.md`.
- "sessions never switch MCP features off (D172)": D196 (2026-10-30) lets a session switch MCP features at will, saying which and why.
  `LIVE_DATA_STATUS.md`.
- "no ETF-holdings scripts (D159)": D184 overrode D159 for daily ETF downloads. `skill-library/terms-gate/SKILL.md` (written 2026-10-30, after both rulings).
Nothing was edited. These are Max's files and rules; this page only points. A session that follows one of them will refuse work he has allowed.
