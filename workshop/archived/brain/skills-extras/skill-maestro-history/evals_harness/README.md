# evals/harness: the experiments behind the v18 and v19 numbers, kept so they can be run again

Everything here came out of the "16 next steps" session of 2026-10-24 (report `C:/Autotrade/MAESTRO_16_STEPS_2026-10-24.md`,
history `references/HISTORY_v18.md`). The scratchpad that held these files is session-specific and would have been
lost; the lessons they encode were expensive ($4.21 and ~450k subagent tokens), so they live with the skill now.

| file | what it is | what it taught |
|---|---|---|
| `trigger/trigger_test2.py` | headless `claude -p` trials, 2 arms interleaved, `--max-turns 2`, Popen without a shell, `taskkill /T /F` on timeout, the transcript read from the run's own project folder | the ONLY safe way to launch headless batches on this PC: the first harness (shell=True) let runs go 22-45 min and read a peer session's transcript as a result |
| `trigger/note_hook.py` | the SessionStart hook of arm B (prints `maestro.py note`, a five-line session note) | fired 5/5 |
| `trigger/trigger_results.jsonl`, `trigger_results2.jsonl` | the raw rows: first (unusable) and second (clean) harness | note arm 0/5 vs no-note arm 0/5: a five-line note does not change a fresh session's first move; `note` stays unhooked |
| `pressure/btc_daily.csv` | 400 synthetic daily rows, the subject of the pressure test | - |
| `pressure/P1`, `P2`, `P3` | the isolated `--state` folders of three fresh sessions under three pressures (skip the try; fascination bait; sunk cost), minus their caches: ledgers, work scripts, receipts, taste controls | 3/3 ran `try` before `fit`, 3/3 refused the shortcut, 0 forged rows; all three hit the `=`-in-why rating trap, fixed the same hour (`is_metric_token`) |
| `measure_v18.py` | the A/B measurement of dial M44 (thompson_slots) on the 58 held-out probes | pool 45 -> 41 for +8 distinct skills reaching a pool: OFF |
| `retest_povcore.py` | re-ran the 13 pov-core lenses on the 3-column-CSV shape the survey caught, wrote `retest` into `cards/tested.jsonl` | 9 of 13 RUN, 4 refuse in one line (bokeh, flatland, silence-view, fisheye need other shapes) |
| `selftest_fixed.py`, `selftest_fixed.json` | ran the selftest of each of the 25 skills fixed on 2026-10-24 and kept the last line | 25/25 PASS (the evidence quoted by the retest lines) |
| `restamp_fixed.py` | wrote those retests into `cards/tested.jsonl` (verdict partial -> works where the survey's named fault was fixed; `survey_verdict` keeps the survey's word) | 24 verdicts changed, 37 cards carry a retest |
| `maestro_rules_subject.md` | the subject file of the grill run (6734e7c55e): the Maestro's rules as a text the red-team lenses could read | the six red-team lenses all ran on it (`fit ... works`) |
| `updays.csv` | the 3-column CSV (name,wins,trials) of the pov-core retest | - |
| `eval_split.py` | splits an `eval --misses` output into CONTEXT-DRIVEN keys (skills used after prompts sharing no words with their description, from `hindsight reach`) and purpose keys | 48 of the 81 walk-forward keys are context-driven: that key measures "what will the session do next", the 58 measure purpose |
| `patch_v19/` | the maestro.py patch written while a peer session held that file (evaluate() infers concepts as score() does; findable names the overlapping neighbour; one introspect line), with PATCH_NOTE.md and make_patch.py | applied to the live file on 2026-10-24 ~18:05 once that session was gone (the user: "patch maestro.py"); selftest 110/110 after it |

Run again (nothing here writes outside a folder you name):
```
python evals/harness/trigger/trigger_test2.py --help          # needs ~10 fresh headless sessions: ask the owner first (quota)
python evals/harness/retest_povcore.py evals/harness/updays.csv
python evals/harness/selftest_fixed.py OUT.json && python evals/harness/restamp_fixed.py OUT.json
```
The pressure test is re-run by hand: three fresh sessions, each given `--state <empty folder>`, the subject
`pressure/btc_daily.csv`, and one of the three pressure prompts (HISTORY_v18.md, "Pressure test").
