---
name: epoch-literal-dater
description: Decode every Unix-time integer in code, a run script, a chain body or a diff (a cutoff, END, seal, last_bar or embargo constant, in seconds, ms, us or ns, including sums like `1791504000 + 31 * 60`) and check it against the date written next to it (the same line's comment, a date in the variable name, a JSON sibling *_utc key, nearby strings, the enclosing docstring), reporting MATCH, MISMATCH with a signed day gap (OFF_BY_ONE_YEAR, OFF_BY_TZ, UNIT), UNDATED (the decoded date printed for a human, never a pass) or NOT_ALIGNED (labelled 00:00 UTC or a weekly bar but off the grid). Use whenever code or a record holds an epoch integer with a human date near it, before any sealed score, cutoff or forward window is computed from such a constant, and as a `--diff` step in pre-commit or review (on 2026-11-07 a cutoff commented "2026-11-07 00:00 UTC" was 1762473600, which is 2025-11-07, and two chain scores of H-TREND-1R lost every week after 2025-11-07, 33 of 380, before anyone noticed). Pairs with time-semantics-contract, epoch-date-gap-probe, date-duration-claims and sealed-forward-census.
---

# epoch-literal-dater

**Why.** Nobody reads `1762473600`. Its comment says what the writer meant, and every reader trusts the comment.
On 2026-11-07 the sealed score of H-TREND-1R was run with

    cutoff = 1762473600  # 2026-11-07 00:00 UTC: weeks whose bar opened before the sealing day

in `wild/runs/2026-11-07/address_four_limits.py:37`, and again, after the PR #110 review's fixes, in
`address_four_limits_v2.py:67`. 1762473600 is **2025**-11-07. Chain seqs 4 and 5 (`hypotheses.chain.jsonl`) scored
347 weeks: every week after 2025-11-07 that the sealed test includes was dropped. The data end with the week opened
2026-06-22, so that was about 7.5 months (33 weeks, net of seq 6's other rule changes), not a year: the cutoff was a
year early, the loss was what the data held past it. No reviewer and no test caught it; it was
found by hand while checking timestamps (ledger part 3: "One more defect was found by hand while checking
timestamps"). Seq 6 corrected both through `htrend1r_cutoff_fix.py` with `END = 1794009600` (380 weeks, commit
4fc8cd79). The verdict stayed FAIL, but a sealed score is only worth its cutoff. One line of `datetime` would have
caught it, and this tool is that line run on every literal.

**How.** A literal is any integer (or a constant sum or product of integers, one of them 9+ digits) that decodes to
2000-2100 as s, ms, us or ns. It is paired with labels, strongest first:

| source | what | rule |
|---|---|---|
| comment | the same line's comment | its dates are alternatives: the literal must fit one (`# window 2025-11-07 to 2026-11-07`); when it lists one date per literal on the line, paired by position; a counted offset is resolved (`# one year before 2026-11-07` labels 2025-11-07) |
| name | `END_2026_11_07`, `cutoff_20261107` | |
| sibling | JSON key with the same stem holding an ISO date (`cutoff_ts` / `cutoff_utc`) | an unrelated `sealed_utc` is not a label |
| line | prose, markdown, a string in a chain body | the nearest date within 80 characters, not inside a path or URL, not before the literal's own key |
| near | strings and whole-line comments within 2 lines | weak |
| docstring | the enclosing def/class docstring | weak |

Dates read: ISO `YYYY-MM-DD` (with an optional time and zone), `YYYY/MM/DD`, `Nov 7, 2026`, `7 November 2026`.
`07.11.2026` and `11/07/2026` are ambiguous (day.month or month.day) and are NOT read: such a literal is UNDATED
with a note naming the date, and exits 0. Write YYYY-MM-DD.

Every strong label must match, with one exception: a label more than a year off (not the same month-day, no time
of day) counts only when the name or comment names a time (`ts`, `utc`, `cutoff`, `end`, `start`, `bar`, `seal`,
`epoch`, `window`, ... ; for prose, any such word on the line). Otherwise the number is taken to be a count or limit
beside a dated note (`MAX_DOWNLOAD_BYTES = 2_000_000_000  # raised 2026-11-05 (Max, D183)`, `seed = 1234567890  #
chosen on 2026-11-07`) and is UNDATED with a note, so dated notes do not block a commit. A weak label only fails a literal on the classic slip (OFF_BY_ONE_YEAR); any other
disagreement leaves it UNDATED with a note, because a date two lines away is often about something else.

Statuses: MATCH; MISMATCH with a signed gap in days (OFF_BY_ONE_YEAR: 365/366 days or same month-day in another
year; OFF_BY_TZ: under a day; UNIT: the name or comment says seconds and the value is ms); UNDATED; NOT_ALIGNED
(labelled 00:00 UTC but not divisible by 86400, or named/commented as a weekly bar/open but off the week grid; the
claim needs a noun form, `weekly bar`, `week open`, `WEEK_OPEN_TS`, and is about the literal unless a different date
follows it, so `# 2026-11-07; the week opened 2026-11-05` is no claim:
epoch-aligned Thursday 00:00 UTC, which Kraken's interval 10080 uses; `--week-anchor mon` for Monday-open weeks).
Exit 1 on any MISMATCH or NOT_ALIGNED.

## The tool (ships with this skill): `epoch_literal_dater.py`, pure stdlib, selftest 42/42

```
python epoch_literal_dater.py PATH [PATH ...] [--fail-only] [--json] [--week-anchor thu|mon]   # .py .json .jsonl .md
git diff --cached -U3 | python epoch_literal_dater.py --diff - --fail-only     # pre-commit: ADDED lines only
gh pr diff 110 | python epoch_literal_dater.py --diff -                         # review
python epoch_literal_dater.py --selftest
from epoch_literal_dater import lint_source    # ("TC-EPOCHLABEL", path, line, msg): timecontract.py's tuple shape
```

The selftest replays the record: both verbatim cutoff lines give MISMATCH/OFF_BY_ONE_YEAR with gap -365; the
corrected `END = 1794009600` gives MATCH on the day grid; `last_bar_utc_before_seal: 1793232000` labelled 2026-10-29
gives MATCH on the Thursday week grid (and UNDATED as it really sits in chain seq 0, the seal on line 1, next to an
unrelated `sealed_utc`); `tv-lens/lens/synth.py:19`'s `1791504000 + 31 * 60` gives MATCH; `1794009600000` decodes as ms; a bare
`1700000000` is UNDATED; a range comment's end bound MATCHes while a literal fitting neither end still fails;
`one year before 2026-11-07` labels 2025-11-07; `2026/11/07`, `Nov 7, 2026` and `7 November 2026` each catch the
year-early cutoff; `07.11.2026` is UNDATED with a note; `the week opened 2026-11-05` is not a weekly-open claim; `--diff` reports an added bad line and ignores the same line as context, and reads
`1_762_473_600`; a byte limit, INT32_MAX, a seed and a row count beside unrelated dated notes are UNDATED (in a file
and in `--diff`) while `cutoff = 1700000000  # 2026-11-07` still fails; `-1762473600` is not read as 2025-11-07; a
planted no-op rule leaves the bad line unreported (the checks can fail: with it, the selftest scores 18/42 and exits
1); the CLI exits 1 on the planted file; and the real `address_four_limits.py:37` and `_v2.py:67` are still caught.
Those last two run only in place (the files at `../../wild/runs/2026-11-07/`); a copy run elsewhere prints them as
`SKIP` and scores 40/40.

Measured 2026-11-07: a sweep of all four project checkouts, `wild`, `brain`, `ideas`, `plans`, `tools`, `tv-lens`,
`tv-forge`, `tv-desk`, `tv-exec` and `saved_prompts` (about 20,900 literals; 32-42 s on this machine) reports exactly
the two real defects and nothing else (re-run after the time-word, underscore and negative-literal changes:
MATCH=53 UNDATED=20892 MISMATCH=2; before them UNDATED=20848). `git show c2b6c9c0 | ... --diff -` catches the v2 line in the commit that added it.

**Proposed hook (not wired):** rule TC-EPOCHLABEL in `time-semantics-contract/timecontract.py lint`, by importing
`lint_source` and adding its tuples. Until that lands, run it standalone or as the `--diff` pre-commit step.

## What it does NOT do

- It does not know what a constant SHOULD be. A cutoff with a correct label and the wrong meaning (a week kept
  when it opened before the day, rather than when it ended by it: the second half of the seq 6 fix) passes. Read
  the sealed text for that; `sealed-forward-census` checks forward windows against seals.
- UNDATED is not a pass. 20,892 literals in the sweep are UNDATED: chain fields like `last_week_utc` with no label.
  Use `--json` to list them when a score depends on one, and write the date beside the constant.
- It reads literals, not computed values: `datetime(2025, 11, 7).timestamp()` or a value loaded from a file is
  out of scope (`epoch-date-gap-probe` tests conversion code; `date-duration-claims` checks dates in prose).
- Numbers inside Python strings are not scanned in `.py` files (prose in `.md`, `.json` and `.jsonl` strings is).
- Float literals are not scanned at all, not even as UNDATED: `b = 1762473600.0  # 2026-11-07 00:00 UTC` is silent.
  Write the integer. Negative literals are skipped (`-1762473600` is 1914, outside 2000-2100).
- A number more than a year off its dated comment, with no time word in its name or comment, is UNDATED, not
  MISMATCH: `x = 1700000000  # 2026-11-07` passes the exit code. Name the constant (`cutoff`, `END`, `*_ts`) or put
  `UTC` in its comment and it is held to the date. The same-month-day year slip is caught either way.
- Weekdays, bare durations ("12 months"), uncounted relative words ("yesterday", "the week before X") and ambiguous
  D.M.YYYY / M/D/YYYY dates are not labels. Only a counted offset written right before a date is resolved.
- A comment's dates are alternatives, so a literal fitting ANY of them passes: `# 2026-11-07, dropping weeks after
  2025-11-07` would let the year-early cutoff through. One date per constant's comment keeps the check sharp.
