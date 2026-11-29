# Open steps (written by open-steps-sweep from the transcript; tick only with evidence)

## What the user asked (their own words, oldest first)
- [x] (16:20) settings change for auto-trigger -- evidence: Max's same message withdrew it ("I do not at all need Skill maestro to trigger on its own"); none made
- [x] (16:20) tick LABEL_ME or open it -- evidence: opened in Notepad (closed 17:05 at Max's "yes option 1, close it"); ticking it myself would have graded Maestro on my own guesses
- [x] (16:20) rate picks on Max's metrics; offer multiple picks from different ideas -- evidence: v6 menus A-E + `rate --by max|claude k=v` + `metrics`, landed 5e6b4d7; Max's ratings recorded with his words (runs 67d8232c4d, 3d155303f8)
- [x] (16:22) far more extensive experiments and tests -- evidence: bench E01-E33 + E10b/E25b, PREREG.md 13 amendments; runs 1-7 in experiments/results_run*.json; it found and fixed E09, E07, E13, E31 causes
- [x] (16:35) which Claude settings maximise Maestro's use -- evidence: answered in chat (listing budget, Skill allow, name-only overrides, optional hook)
- [x] (16:57) apply those settings and generate the name-only list -- evidence: ~/.claude/settings.json (budget 0.03, Skill(skill-maestro), 548 name-only); make_name_only.py + name_only_list.json; backup settings.before-maestro-2026-10-18.json
- [x] (17:04) why tick a notepad doc -- evidence: answered; three easier options offered
- [x] (17:05) option 1, close it -- evidence: Notepad window closed (pid 7944); memory skill-maestro.md "ratings come IN CHAT"
- [x] (17:07) use Maestro to comprehend and improve the plan with specific additions -- evidence: runs 67d8232c4d + 3d155303f8; plan additions landed dc13615 (+40) and 8c7c47d (+22), aa678b6 (+10)
- [x] (17:08) 3/10, more inspiration, more creative picks -- evidence: METRIC menu:A by max 1.5 recorded; creative lenses added (outsider-council found the real gaps)
- [x] (17:10) happy medium between saturating and frugal -- evidence: memory skill-selection-balance.md; PROTOCOL step 4 "COMMIT, 4-6 picks"
- [x] (17:12) relevance: picks must work on what was asked -- evidence: FIT gate v7 (try/fit), landed dc13615; cross-cutting-check and plan-closure recorded as Max's misfits
- [x] (17:13) how were you not doing that / come up with a plan -- evidence: use plan required (SKILL.md v7 section, PROTOCOL step 4); run 2 used plans/MAESTRO_USE_PLAN_run_3d155303f8.md
- [x] (17:13) your planning sucks, how do we fix that -- evidence: answered; the fix is enforced in code (FIT gate, use plan, pause points)
- [x] (17:18) 40 strategies and none checks the skill works on the task -- evidence: owned in chat; FIT gate + E15 rows + mutant M7 caught (E24 8/8, results_run7_teeth.json)
- [x] (17:19) jesus fn christ -- evidence: no ask; acknowledged by the work above
- [x] (17:19) you got more to fix than that -- evidence: input-kind flag tried and withheld (E26), RUN_UNKNOWN guard, UTF-8 probe fix, project mirror crash fix, read-gate shadow fixed (E24 M2)
- [x] (17:21) embarrassed for you; 1/4 the effort -- evidence: no ask; answered with work, not words
- [x] (18:29) 6/10, rerun Maestro on the plan with the fit gate -- evidence: Max's 6/10 recorded on run 1's kept picks; run 3d155303f8 with use plan, 5 picks, 3 works / 2 misfit, landed 8c7c47d
- [x] (18:39) elegant protocols beyond keywords, for any human or AI -- evidence: v8 landed aa678b6: PROTOCOL.md, 687 cards, taste, per-question learning; research_beyond_keywords_2026-10-18.md; measured honestly (E29 cards lost to words; E28 taste FAIL; E32 PASS)
- [x] (18:49) combine Maestro and skill-finder? -- evidence: answered (keep both, Maestro the front door); finder description defers (aa678b6, one line)
- [x] (18:54) 12 fascinating ways to use Maestro on the plan, after it passes all relevant tests -- evidence: plans/MAESTRO_ON_THE_PLAN_2026-10-18.md landed df1955b; bench runs 6-7 (8/8 mutants; known FAILs E06, E13, E25, E26 recorded, none a regression)
- [x] (18:55) more remaining steps, scan the transcript -- evidence: scan done; OPEN_STEPS_2026-10-18.md (19 steps) worked through
- [x] (18:56) why rely on me, check yourself -- evidence: memory self-sweep-before-done.md; PROTOCOL pause point 2 re-reads the person's words
- [x] (18:57) no moving on until old tasks complete; tell me what I can do -- evidence: Max-only items listed with recommendations (D23-D27, GT88, anchor, brokers, build)
- [x] (18:58) create a skill so other instances do it -- evidence: open-steps-sweep (sweep.py selftest 5/5, health 0 WARN), finder pins, mirrored in aa678b6
- [x] (19:00) open my pending decisions -- evidence: DECISIONS.md and plans/PLAN.md opened in Notepad; max-inbox sweep of #41 + ledger; phase-2 anchor gap found and added to the plan (aa678b6)
- [x] (19:48) when done, check again that all tasks are complete -- evidence: this file, `sweep.py check` below

- [x] (20:40) D25 daily, D26 yes, D27 none, rewrite GT88; apply all your recommendations -- evidence: D167 + GT88 rewrite + §7 + root PLAN.md, landed ad9e68c (PLAN_PROVEN, INCONSISTENCIES 0); D23/D24 need Max's facts
- [x] (20:50) is Maestro as good as it can get? did we finish all tasks? check by reading the transcript -- evidence: sweep since 16:19 (this file, `check`), prompt archived eab2447; answered in chat with the measured limits

## Earlier standing order still in force
- [x] (08:03) after every task is complete: a free crafting pass on Maestro, then again with 3x the curiosity -- evidence: pass 1 the baton (plan/baton), pass 2 STABLE picks (E34 PASS, p 0.0006); landed cc97ef0

## Waiting on Max (only he can)
- [~] D23 and D24 -- waits on: Max (D23 his country and state; D24 an API budget); D25-D27 settled by D167
- [~] GT88's hook line in his settings file -- waits on: Max's yes (the card is rewritten, D167)
- [~] the daily anchor (phase 2 exit) -- waits on: Max (run anchor.bat, keep the code off the PC, verify later)
- [~] five login-only broker agreements -- waits on: Max (optional)
- [~] "build" -- waits on: Max

## What I promised and have not shown done (promise-ledger: NO EVIDENCE)
- [x] come back to combining the two PLAN.md files (transcript line 4112) -- evidence: plans/PLAN.md §0 "The phase spine (the two PLAN.md files, combined)", landed in waves A-J (ff8421c .. e3632b1)
