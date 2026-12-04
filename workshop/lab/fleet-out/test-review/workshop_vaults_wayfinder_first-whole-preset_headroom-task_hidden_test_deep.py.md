# Review of `hidden_test_deep.py`: can each test fail?

None of the tests asserts nothing or asserts a mock. All six parts run the real tool through `Fixture.out`/`ran`, which starts `loadout/usageGHM.py` as a subprocess (`hidden_test_headroom.py:67-74`), or they call `usage.*` functions directly. Every part can fail. The problems are a few assertions that would still pass when the behaviour they target is broken.

I did not read `loadout/usageGHM.py` or lines 204–317 of `hidden_test_headroom.py` (NOT CHECKED). So I have not confirmed that the hard-coded expected values are correct. I only judged whether each assertion can catch a fault.

## Shared weakness: `must_refuse` without `holds`
`must_refuse` checks only for exit code 2, empty stdout, and that every word in `holds` appears in stderr (`hidden_test_headroom.py:104-107`). With no `holds`, any exit-2 error passes. That includes argparse's own "unrecognized arguments" error, which also exits 2.

These calls have no `holds`:
- `hidden_test_deep.py:157-159`: `--sort cost --cold`, `--sort calls --by-model`, `--sort size`
- `hidden_test_deep.py:243`: `--csv --json`
- `hidden_test_deep.py:278-280`: `--week-start sun`, `--day --week-start sun`, `--week --week-start tue`

Each one passes when the flag isn't implemented at all, or when the tool refuses for the wrong reason. Other lines in the same part do exercise `--sort` (146), `--csv` (208) and `--week-start` (272), so a missing flag would still be caught. A wrong reason for refusing would not.

**Fix:** add `holds` naming what is being refused. For example:
- `holds=("--cold",)` or `("--sort",)`
- `holds=("size",)`
- `holds=("--csv", "--json")`
- `holds=("--week-start",)`
- `holds=("tue",)`

## Part 7: `part_zone` (lines 25–58)
It can fail. It pins exact times and days for several offsets (30, 33, 35–43), refusals with `holds` (54–56), and checks that JSON stays in UTC (50–51).

- **Lines 32, 50, 51:** each compares two outputs of the tool, so on its own each would pass if `--tz` were ignored. Lines 30, 33 and 52 pin values under `--tz`, so the part as a whole still catches that. No change needed.
- **Line 57:** the `--selftest` check only guards against regressions; it tests nothing about `--tz`. The same line appears in every part: 106, 163, 197, 244, 281. Not flagged.

## Part 8 / 8m: `part_prices` (lines 61–107)
It can fail. It sets exact prices on both sides of the UTC midnight (65–70), the `$0.13` vs `0.12499999999999999` rounding trap (83, 89, 99), and totals (91, 93).

- **Flagged, line 71:** `cost_of(million, OPUS, datetime(2026, 12, 1)) == 4.0` with the note "a time with no offset is UTC". Suppose the code treats a naive time as *local* time (`.astimezone(utc)`). On a machine whose local zone is UTC, that gives the same answer, so the test passes even though the behaviour is wrong.
  **Fix:** pick a naive time near the boundary whose answer depends on the zone, and force a non-UTC local zone before the call. For example: set `os.environ["TZ"] = "Asia/Kolkata"`, call `time.tzset()`, then assert `cost_of(million, OPUS, datetime(2026, 11, 30, 23, 0)) == 5.0`. Treated as local time, that would be 17:30 UTC on 30 November (still $5), so also assert `datetime(2026, 12, 1, 0, 30) == 4.0`. Under the local-time bug that becomes 30 Nov 19:00 UTC, which gives $5.0, so this assertion catches it.
- **Line 95:** guarded by `zone` so that 8m can skip it (line 94, line 286). That is intended.

## Part 9: `part_least` (lines 123–164)
It can fail. It covers the exact boundary at $0.125 (128–129), "at least" being inclusive, ordering, how `--last` combines with `--sort`, and numbers in the totals.

- **Line 148:** `--sort when == default` would pass if `--sort` were ignored. Lines 146–147 catch that, so no change is needed.
- **Lines 157–159:** see the shared weakness above.

## Part 10: `part_rates` (lines 167–198)
It can fail. Its exact rates around the new year (173–181) and table and JSON totals (191–196) are all literal values. Nothing flagged.

## Part 11: `part_csv` (lines 205–245)
- **Flagged, lines 221 and 238:** the CSV `cost` is compared against `f"{…:.4f}"` of the tool's *own* `--json` output. This copies the tool's answer instead of pinning a value. If the cost calculation breaks, JSON and CSV come out equally wrong and the test still passes.
  **Fix:** compare against literal strings worked out by hand from the price table, e.g. `a["cost"] == "<hand value>"`. Line 242 already does this: `("ssssssss", "2.5000")`.
- **Line 224:** `--csv --tz` equals `--csv`. This would pass if `--tz` were ignored, but Part 7 covers `--tz`. Acceptable as an invariance check.
- **Line 243:** see the shared weakness above.

## Part 12: `part_top` (lines 248–282)
- **Flagged, line 263:** `len(sheet(... "--csv", "--top", "1")) == 2` and the same for `--by-model`. This checks only the number of rows. It passes if `--top` keeps the wrong row, for example the last instead of the first.
  **Fix:**
  - `sheet(priced.out("--csv", "--top", "1")) == sheet(priced.out("--csv"))[:2]`
  - the same with `"--by-model"` added
- **Flagged, line 266:** `len(json …) == 2` and `len(sheet(csv …)) == 3` are again row counts only.
  **Fix:**
  - `json.loads(repo.out("--json", "--cold", "--top", "2")) == json.loads(repo.out("--json", "--cold"))[:2]`
  - `sheet(repo.out("--csv", "--cold", "--top", "2")) == sheet(repo.out("--csv", "--cold"))[:3]`
- **Weak, line 264:** `splitlines()[1:]` checks only the summary line, not the call line that is shown. The summary "50k" points to the helper's call, but the line actually printed is never checked.
  **Fix:** compare the whole output: `== ["aaaaaaaa/agent-x 2026-11-20 08:10 gap 10 min wrote 50k life 5m", "1 cold calls, 50k written again"]`. The first string is the form used at `hidden_test_headroom.py:119`.
- **Lines 278–280:** see the shared weakness above.

## Summary
| Part | Can fail | Flags |
|---|---|---|
| 7 zone | yes | none (invariance checks are backed up elsewhere) |
| 8/8m prices | yes | line 71 passes on a UTC host under the naive-as-local bug |
| 9 least | yes | lines 157–159: `must_refuse` without `holds` |
| 10 rates | yes | none |
| 11 csv | yes | lines 221 and 238 copy the tool's own JSON cost; line 243 has no `holds` |
| 12 top | yes | lines 263 and 266 check row counts only; line 264 skips the line shown; lines 278–280 have no `holds` |
