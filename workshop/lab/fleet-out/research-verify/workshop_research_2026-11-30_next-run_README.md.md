The note's method and design claims all match the code they cite. None of its measured results could be checked: they come from running `nextGHM.py` over `usage.txt`. I can't run commands, and `usage.txt` is about 6 MB, too large to read here.

## Sources the note names
`workshop/bench/nextGHM.py` (its docstring is named as the method), `workshop/bench/usage.txt`, `armsGHM.py`, `benchGHM.py`, `evolveGHM.py`, and `CONSTITUTION.md`.

## Claims and verdicts

### Method and tooling (§1, §3, header)

| # | Claim (README line) | Verdict | What the source says |
|---|---|---|---|
| 1 | It uses graded rows only, RIGHT or WRONG (README.md:4) | SUPPORTED | `GRADED = ("RIGHT", "WRONG")` (nextGHM.py:61). Rows are kept only `if row.get("verdict") in GRADED` (nextGHM.py:76) |
| 2 | The draws are seeded, so the same rows give the same lines (README.md:5-6) | SUPPORTED | "the draws are seeded, so the same rows always give the same lines" (nextGHM.py:38-39). `SEED = 1763` (nextGHM.py:62) |
| 3 | `armsGHM.py` ranks arms by mean cost (README.md:10) | SUPPORTED | "rank bench arms by cost" (armsGHM.py:1). "`vs bare` is the arm's mean cost against bare's mean cost" (armsGHM.py:9) |
| 4 | `benchGHM.py --odds` asks whether a saving could be chance (README.md:10) | SUPPORTED | "`--odds` # usage.txt's savings, each with the chance it is nothing" (benchGHM.py:19) |
| 5 | `evolveGHM.py` settles a bet on a change (README.md:10-11) | SUPPORTED | "every edit to a piece is a bet written down before the bench runs, and the next bench run settles it" (evolveGHM.py:1) |
| 6 | None of those three says where the next dollar should go (README.md:11) | SUPPORTED, as the docstring's own claim | "None of them says what the next dollar of bench money should buy" (nextGHM.py:8-9). I did not read the other tools in full to confirm it independently |
| 7 | Question 1 is the expected loss of Bayesian decision theory (README.md:14-15) | SUPPORTED | "the expected overpayment of picking the leader now (the "expected loss" of Bayesian decision theory, Raiffa and Schlaifer 1961)" (nextGHM.py:22-23) |
| 8 | Question 2 is the value of sample information, or knowledge gradient, per dollar (README.md:16-17) | SUPPORTED | "(the value of sample information, Raiffa and Schlaifer; the "knowledge gradient" of Frazier, Powell and Dayanik, 2008). Divided by what the run costs, it ranks the next runs" (nextGHM.py:25-27) |
| 9 | It judges arms only on the questions a sheet asks (README.md:46) | SUPPORTED | "it ranks arms on the questions a sheet asks, not on work nobody wrote a question for" (nextGHM.py:37) |
| 10 | It assumes one arm's runs on one question are alike, and compares one model at a time (README.md:47) | SUPPORTED | "it assumes the runs of one arm on one question are alike (a model update breaks that: it compares one model at a time)" (nextGHM.py:37-38) |
| 11 | An arm that did not answer every question is left out and listed (README.md:48) | SUPPORTED | `racing = {... if questions and all(q in v["cells"] for q in questions)}` (nextGHM.py:200). The printed line is "Left out, did not answer every question: {left}" (nextGHM.py:284) |
| 12 | A worth under about 0.1% is draw noise (README.md:49) | SUPPORTED | "a worth under 0.1% is noise" (nextGHM.py:39) |

### Findings from the 2026-11-30 run (§2)

These numbers come from actually running the script on today's rows, so I could not reproduce them.

| # | Claim | Verdict |
|---|---|---|
| 13 | 18 sheets, and $112.15 of bench runs on them (README.md:21) | NOT CHECKED. The script does print this line shape: "{len(found)} sheets, {settled} settled; usage.txt spent ${spent:.2f}" (nextGHM.py:287). The values need a run. |
| 14 | 5 SETTLED, 7 OPEN, 1 NOTHING RIGHT, 5 ALONE, and the per-sheet details: x-apex at 97-100%, lean-long at 95-96%, read-exam 42.7%, long-exam 8.0% (README.md:25-28) | NOT CHECKED. The rules match the code: SETTLED at P(best) ≥ 0.95 or risk < 1% (nextGHM.py:63, 217); ALONE when fewer than two arms qualify (nextGHM.py:205-206). The counts and percentages need a run. |
| 15 | On wide-resume (haiku), five arms got 0 of 6 right each (README.md:27, 39) | NOT CHECKED (usage.txt too large to read) |
| 16 | All five SETTLED leaders predate their pieces' last change; 46 arm-sheet pairs are in that state; refresh x-apex on headroom/haiku for $0.082 (README.md:32-35) | NOT CHECKED. The code does mark stale arms "(its pieces_sha now differs)" (nextGHM.py:32) and counts `changed` (nextGHM.py:283, 288). The values need a run. |
| 17 | On read-exam (sonnet) the best run per dollar is bare's, and every arm has one run per question (README.md:36-38) | NOT CHECKED |

### NOTHING RIGHT state and selftest (§2 point 3)

| # | Claim | Verdict | What the source says |
|---|---|---|---|
| 18 | nextGHM marks such a sheet NOTHING RIGHT and recommends no run on it (README.md:40-41) | SUPPORTED | "A sheet where no arm got any question RIGHT is NOTHING RIGHT: it has no price per RIGHT answer, so it is never ranked and no run on it is recommended" (nextGHM.py:29-30). Code: nextGHM.py:208-210, 262-266 |
| 19 | The selftest now covers this state (README.md:42) | SUPPORTED | `"a sheet nobody answers is not priced": one("nobody")["state"] == "NOTHING RIGHT" and not any("on nobody" in x for x in lines)` (nextGHM.py:343) |
| 20 | The state was added after the first real run ranked those arms (README.md:41-42) | NOT CHECKED. This is history; the code doesn't show it and I did not look at git. |

### Constitution (§4)

| # | Claim | Verdict | What the source says |
|---|---|---|---|
| 21 | Article 4 is "a cheap wrong answer is a loss", held by nextGHM (README.md:53) | SUPPORTED | "### 4. A cheap wrong answer is a loss, never a saving." with holder "built `workshop/bench/nextGHM.py` `prices`" (CONSTITUTION.md:67, 73) |
| 22 | Article 8 is "evidence expires when the thing it measured changes" (README.md:54) | SUPPORTED | "### 8. Evidence expires when the thing it measured changes." with holder "checked `workshop/bench/nextGHM.py` `judge`" (CONSTITUTION.md:100, 106) |
| 23 | Article 9 is "the bench spends where knowing is cheapest" (README.md:54) | SUPPORTED | "### 9. The bench spends where knowing is cheapest." with holder "built `workshop/bench/nextGHM.py` `worth`" (CONSTITUTION.md:109, 114) |
| 24 | Its selftest runs with `benchGHM.py --selftests` (README.md:54-55) | NOT CHECKED. benchGHM.py:6 describes `--selftests` as "only every piece's own --selftest". I did not find code showing that this includes `nextGHM.py`, which is a bench tool rather than a piece (I read only lines 1-259 of benchGHM.py). |

## Points to note
- **The note claims more than the constitution backs.** It says nextGHM is "held by" articles 4, 8 and 9 (README.md:53). The constitution itself says article 8 has a gap: "promised: a verdict printed in a research page does not yet say which pieces_sha it was about" (CONSTITUTION.md:107). This note is such a page, and none of its verdicts cites a pieces_sha.
- **One rule is left out.** README.md:25 describes SETTLED only by P(best). The code also settles a sheet when the risk is under 1% of the leader's price (nextGHM.py:30, 217).
