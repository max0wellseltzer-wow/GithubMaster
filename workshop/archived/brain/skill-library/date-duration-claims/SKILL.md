---
name: date-duration-claims
description: Check the calendar arithmetic in a draft before it goes to Max - a weekday written next to a date that falls on another day ("Thursday, October 21" when 2026-10-21 is a Wednesday), a bare weekday ("until Thursday") that disagrees with the text's own date or with "in 48 hours", and derived durations ("your look comes in about 7 months") that must cite the count and the rate they come from and agree with count / rate. date_claims.py runs on a file or on every assistant message of a session transcript. Use this before sending any report, status table, plan line or commit message that names a weekday, a date, an ETA or an expected wait, and whenever Max asks "when will X happen?". Companion to numbers-pass (numbers against their source) and lock-preflight (time to verdict of a card).
---

# date-duration-claims

Where it came from (session beadd1d3, 2026-10-19, a Monday). A status message said the 48-hour run "clears around
October 21" and asked Max to keep the PC awake "until Thursday afternoon". Two hours later: "October 21 is a
Wednesday, not Thursday; my mistake." The same afternoon CF1's prereg promised a look in "about 4 to 8 months";
the card needed 1901 firings at about 296 a year, 6.4 years. numbers-pass checks that a number appears in its
source; it does not do calendar arithmetic. This does.

## Procedure

1. Before a draft goes out: `python date_claims.py DRAFT.md --today <YYYY-MM-DD>` (today defaults to the PC date).
2. WEEKDAY_MISMATCH / WEEKDAY_VS_NEARBY_DATE: write the date with its weekday from `date_claims.py weekday DATE`.
3. DURATION_MISMATCH: recompute from the count that really binds (for a card: `ready`'s need_times, or
   lock-preflight). DURATION_UNCITED: put the count and the rate in the same bullet, e.g. "171 firings at about 296
   a year: about 7 months".
4. After a long session: `python date_claims.py --transcript <session>.jsonl` sweeps every assistant message, each
   checked against its own timestamp's date.

## The tool

```
python date_claims.py DRAFT.md [--today 2026-10-19] [--json]
python date_claims.py --transcript SESSION.jsonl [--line N | --from-line A --to-line B] [--all]
python date_claims.py weekday 2026-10-21              # 2026-10-21 is a Wednesday
python date_claims.py --selftest                      # 12 checks
```

Exit 1 on any FAIL. Pure stdlib, read-only. Dates: ISO `2026-10-21`, `October 21[, 2026]`, `21 Oct [2026]`;
weekdays full or abbreviated (paired) and full only (bare). A correction ("not Thursday") is skipped.

## Receipt (real data, 2026-10-19/20, read-only)

Whole transcript of session beadd1d3 (237 MB): `python date_claims.py --transcript ...beadd1d3-....jsonl`, WARN
lines omitted:
```
L27139 FAIL WEEKDAY_VS_NEARBY_DATE: 'Thursday' but the text's own date October 21 (2026-10-21) is a Wednesday; the next Thursday after 2026-10-19 is 2026-10-22  [s one verify on another day. - **Keeping the PC awake until Thursday afternoon.** A gap of more than 2 hours]
[date-duration-claims] 738 assistant messages; 1 FAIL, 4 WARN
```
The one FAIL is the real mistake. On PREREGISTRATION_CF1_2026-10-19.md:
`OK_DURATION: 'about 4 to 8 months' = 100 / 296 per year = 4.1 months` - which shows the promise was derived from
min_trades (100), not the card's binding required_times (1901); the amendment's `'about 6.4 years' = 1901 / 296 per
year` also checks. CF2: `'about 7 months' = 171 / 296 per year = 6.9 months`.

## Uses and limits

- A duration is only checked against counts and rates written within two lines of it; it cannot know that a
  different count binds (CF1's case). For cards, lock-preflight reads the card's own required_times.
- The bare-weekday check needs a date in the next 7 days in the same text, or "in N hours/days" on the same line;
  otherwise a bare weekday is not judged. US "10/20" dates are not parsed.
- An early version also anchored on any "N hours" in the message and raised a false alarm on 10-20 ("The 16 hours
  was a one-time cost" vs "resumes Wednesday"); offsets now count only on the weekday's own line (selftest pins it).
