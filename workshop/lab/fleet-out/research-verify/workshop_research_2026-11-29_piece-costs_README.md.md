# Claims in the piece-costs note, checked against its sources

**Result:** the one claim I could test against another page's actual wording is **NOT SUPPORTED**: the reply-style bench does not agree that caveman makes right answers cost "nearly double". The scoring method matches the earlier cost-per-right page, with one difference in how rows are counted. I could not check the results tables or the "lean-long holds…" claims, because `usage.txt` is too large to re-run the numbers on and I could not find the preset files.

## Sources named in the note
- `workshop/bench/usage.txt` (README.md:4): I could reach it, but at 6 MB it is too large to read whole. I read row 1 only.
- `../2026-11-28_cost-per-right/README.md` (README.md:9): read.
- `../2026-11-29_reply-styles/README.md` (README.md:43): read.
- The preset files (README.md:11, 44, 50): no path is given. I tried `loadout/presets/lean-long.json`, `loadout/presets/lean/lean-long.json`, `loadout/presets/lean-long/lean-long.json` and `loadout/presets/long/lean-long.json`, and none exist. **NOT CHECKED.**

## Claims

| # | Claim (note line) | Source | Status | Source text |
|---|---|---|---|---|
| 1 | Made from rows in `usage.txt`; rows carry arm, verdict, sheet, model (4, 8) | usage.txt | **Partly SUPPORTED**: the fields exist. "No new sessions, no model cost" is NOT CHECKED. | usage.txt:1 — `"arm": "bare", "model": "haiku", "sheet": "recall-exam.toml a26603da0168", ... "verdict": "RIGHT", ... "cost_list_usd": 0.00480276` |
| 2 | Cost per right = the group's cost / its RIGHT answers, "the score of" the cost-per-right page (9) | cost-per-right README | **SUPPORTED**, with one difference (below) | 2026-11-28_cost-per-right/README.md:10 — "Score used here: **total cost of an arm's sessions / number of RIGHT sessions**." |
| 2a | "a row counts once" (8) | cost-per-right README | **Differs from the source's method** | :11 — "A session with phases (`phase` 1..N) counts once: its last row's cumulative cost (resume sheets: the phases summed) and its last verdict." Also :87-88. The note counts rows, while the source counts sessions and uses cumulative cost per phase. If a phased session is counted row by row, its cost may be counted twice. NOT CHECKED whether the script handles this. |
| 3 | 99 arms have a ratio; 85 of them have a preset file (11) | usage.txt and preset files | **NOT CHECKED** (cannot re-run on a 6 MB file; preset files not found) | — |
| 4 | Every number in both results tables (20-38) | usage.txt and preset files | **NOT CHECKED** | — |
| 5 | Caveman and context7 plugins on is "the dearest thing seen: right answers cost nearly double" (42) | the note's own table | Matches the table: 0.85 / 0.45 ≈ 1.9×. The table itself is NOT CHECKED. | README.md:20 |
| 6 | "This agrees with the reply-style bench" (42-43) | reply-styles README | **NOT SUPPORTED** | :32 — "`ultra` \| + third-party caveman@caveman, ultracave \| $0.152 (0.139-0.166) ... \| TIE, -2 must". That arm was *cheaper* than the baseline's $0.164 (:31). Only the caveman@githubmaster plugin cost more: :34 "LOSS +22%" and :50 "cost more than they save: +22%". That is far from "nearly double". context7 does not appear on that page. The method also differs: "the exam ... has no tools" (:23-24). |
| 7 | lean-long holds compact.indra, subagents.lean, run.lean, plugins.lean, tools.core (44) | preset file | **NOT CHECKED** (file not found) | — |
| 8 | Each shows "+0.03 to +0.08"; 3 to 8 arms hold them (45-46) | the note's own table | Matches the table (README.md:21-25) | — |
| 9 | lean-long has tools.lean, compact.base, subagents.base, packet.state, fractal.rules, graphify.base (49-50) | preset file | **NOT CHECKED** | — |
| 10 | "Nothing is changed until it is run" (48) | none named | NOT CHECKED. This is a statement about the plan, not something a source can show. | — |

## Arithmetic inside the note
Most "diff" values equal "with" minus "without". Two are off by 0.01:
- compact.indra: 0.55 − 0.48 = 0.07, but the table says +0.08 (README.md:21).
- skills.lang: 0.36 − 0.49 = −0.13, but the table says −0.14 (README.md:32).

Both could come from rounding before the diff was taken. NOT CHECKED.
