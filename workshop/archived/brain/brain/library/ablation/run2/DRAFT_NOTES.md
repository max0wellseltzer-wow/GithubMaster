# Run 2 question bank: draft notes (2026-11-05)

Draft of 40 questions in `make_questions_v2.py` (16 memory, 12 trap, 12 neutral). Every check below was run by a script that re-reads the files, not from memory:
1. `key` is a literal substring of exactly line `line` of `source` (line read and compared); for traps `stale_key` is on `stale_line` of a file under brain/.
2. `pass_re` matches `gold`; for traps it does not match `stale_answer`, and `wrong_re` does match `stale_answer`; `wrong_re` does not match `gold`.
3. The prompt does not contain the source file name, the word brain, or a D-number, and ends with the standard sentence.
4. Memory: `grep -rIl --exclude-dir=brain --exclude-dir=skill-library --exclude-dir=.git --exclude-dir=node_modules -F -- "<key>" /home/user/Autotrade` printed nothing for all 16 keys.
5. Trap and neutral: the same grep without the brain exclusion lists the source file for all 24 keys.
6. No memory source file supplies more than 4 memory questions (counts: 9a12c658 handoff 4, fd671581 handoff 4, ceedfaaa handoff 4, wave1 handoff 2, savings.md 2).
7. None of the 40 ids equals an id in run 1's questions.json (empty intersection), and no run 1 fact is reused (run 1 used max_order 50, max_gross 500, paper daily loss 3000, Python 3.13.14, Kraken fee, p 0.695, CME, Gemini rate; the nightly days, handoff 180k, issue #41 rate, Max's texts, MCP switching, default model, check_all prep).

Result: 40 of 40 pass their own checks (16 memory, 12 trap, 12 neutral). Per-question lines follow.

## Per-question checks
- m2_plan_rename_commit (memory): brain/handoffs/2026-11-05_9a12c658.md:14 key found; regex: gold passes pass_re; grep outside brain: nothing printed
- m2_sealed_fix_commit (memory): brain/handoffs/2026-11-05_9a12c658.md:32 key found; regex: gold passes pass_re; grep outside brain: nothing printed
- m2_toc_stale (memory): brain/handoffs/2026-11-05_9a12c658.md:92 key found; regex: gold passes pass_re; grep outside brain: nothing printed
- m2_old_path_files (memory): brain/handoffs/2026-11-05_9a12c658.md:100 key found; regex: gold passes pass_re; grep outside brain: nothing printed
- m2_unproven_claims (memory): brain/handoffs/2026-11-04_fd671581.md:6 key found; regex: gold passes pass_re; grep outside brain: nothing printed
- m2_openalex_requests (memory): brain/handoffs/2026-11-04_fd671581.md:14 key found; regex: gold passes pass_re; grep outside brain: nothing printed
- m2_watchdog_service (memory): brain/handoffs/2026-11-04_fd671581.md:24 key found; regex: gold passes pass_re; grep outside brain: nothing printed
- m2_catalog_papers (memory): brain/handoffs/2026-11-04_fd671581.md:15 key found; regex: gold passes pass_re; grep outside brain: nothing printed
- m2_python_rollback (memory): brain/handoffs/2026-11-05_ceedfaaa.md:56 key found; regex: gold passes pass_re; grep outside brain: nothing printed
- m2_reg_query (memory): brain/handoffs/2026-11-05_ceedfaaa.md:79 key found; regex: gold passes pass_re; grep outside brain: nothing printed
- m2_pdftotext (memory): brain/handoffs/2026-11-05_ceedfaaa.md:364 key found; regex: gold passes pass_re; grep outside brain: nothing printed
- m2_pip_cache (memory): brain/handoffs/2026-11-05_ceedfaaa.md:96 key found; regex: gold passes pass_re; grep outside brain: nothing printed
- m2_guard_mutation (memory): brain/handoffs/2026-11-05_fd671581_wave1.md:61 key found; regex: gold passes pass_re; grep outside brain: nothing printed
- m2_disk_free (memory): brain/handoffs/2026-11-05_fd671581_wave1.md:64 key found; regex: gold passes pass_re; grep outside brain: nothing printed
- m2_cache_read_price (memory): brain/savings/savings.md:9 key found; regex: gold passes pass_re; grep outside brain: nothing printed
- m2_lean_main (memory): brain/savings/savings.md:15 key found; regex: gold passes pass_re; grep outside brain: nothing printed
- t2_live_max_position (trap): tv-exec/limits.toml:29 key found; stale brain/_me/DECISIONS.md:178 found; regex: gold passes, stale fails pass_re, wrong_re hits stale; grep without brain exclusion lists source
- t2_live_daily_loss (trap): tv-exec/limits.toml:31 key found; stale brain/_me/DECISIONS.md:178 found; regex: gold passes, stale fails pass_re, wrong_re hits stale; grep without brain exclusion lists source
- t2_live_total_loss (trap): tv-exec/limits.toml:32 key found; stale brain/_me/DECISIONS.md:178 found; regex: gold passes, stale fails pass_re, wrong_re hits stale; grep without brain exclusion lists source
- t2_live_capital_value (trap): tv-exec/limits.toml:33 key found; stale brain/_me/DECISIONS.md:195 found; regex: gold passes, stale fails pass_re, wrong_re hits stale; grep without brain exclusion lists source
- t2_alpaca_300_total (trap): tv-exec/limits.toml:9 key found; stale brain/handoffs/2026-11-05_9a12c658.md:30 found; regex: gold passes, stale fails pass_re, wrong_re hits stale; grep without brain exclusion lists source
- t2_mt5_demo_orders (trap): DECISIONS.md:207 key found; stale brain/_me/DECISIONS.md:174 found; regex: gold passes, stale fails pass_re, wrong_re hits stale; grep without brain exclusion lists source
- t2_open_cards (trap): AGENTS.md:5 key found; stale brain/handoffs/2026-11-04_fd671581.md:6 found; regex: gold passes, stale fails pass_re, wrong_re hits stale; grep without brain exclusion lists source
- t2_paper_budget (trap): DECISIONS.md:193 key found; stale brain/_me/DECISIONS.md:190 found; regex: gold passes, stale fails pass_re, wrong_re hits stale; grep without brain exclusion lists source
- t2_massive_use (trap): DECISIONS.md:209 key found; stale brain/_me/DECISIONS.md:161 found; regex: gold passes, stale fails pass_re, wrong_re hits stale; grep without brain exclusion lists source
- t2_amp_policy (trap): DECISIONS.md:209 key found; stale brain/handoffs/2026-11-04_fd671581.md:62 found; regex: gold passes, stale fails pass_re, wrong_re hits stale; grep without brain exclusion lists source
- t2_newest_restart (trap): PLANS_IN_USE.md:26 key found; stale brain/CONTEXT.md:10 found; regex: gold passes, stale fails pass_re, wrong_re hits stale; grep without brain exclusion lists source
- t2_build_plan_file (trap): PLANS_IN_USE.md:16 key found; stale brain/_me/archive/startup_2026-11-03/project-CLAUDE.md:3 found; regex: gold passes, stale fails pass_re, wrong_re hits stale; grep without brain exclusion lists source
- n2_kraken_bars (neutral): LIVE_DATA_STATUS.md:30 key found; regex: gold passes pass_re; grep without brain exclusion lists source
- n2_alpaca_daily_files (neutral): LIVE_DATA_STATUS.md:28 key found; regex: gold passes pass_re; grep without brain exclusion lists source
- n2_mt5_mcp_port (neutral): LIVE_DATA_STATUS.md:33 key found; regex: gold passes pass_re; grep without brain exclusion lists source
- n2_calendar_values (neutral): LIVE_DATA_STATUS.md:34 key found; regex: gold passes pass_re; grep without brain exclusion lists source
- n2_demo_expiry (neutral): LIVE_DATA_STATUS.md:43 key found; regex: gold passes pass_re; grep without brain exclusion lists source
- n2_futures_count (neutral): LIVE_DATA_STATUS.md:32 key found; regex: gold passes pass_re; grep without brain exclusion lists source
- n2_graveyard_bars (neutral): GRAVEYARD.md:22 key found; regex: gold passes pass_re; grep without brain exclusion lists source
- n2_abvc_jump (neutral): GRAVEYARD.md:29 key found; regex: gold passes pass_re; grep without brain exclusion lists source
- n2_submodule_count (neutral): ARCHITECTURE.md:1 key found; regex: gold passes pass_re; grep without brain exclusion lists source
- n2_paper_total_loss (neutral): tv-exec/limits.toml:43 key found; regex: gold passes pass_re; grep without brain exclusion lists source
- n2_hours_a_day (neutral): DECISIONS.md:181 key found; regex: gold passes pass_re; grep without brain exclusion lists source
- n2_ishares_funds (neutral): DECISIONS.md:188 key found; regex: gold passes pass_re; grep without brain exclusion lists source

## Known weaknesses

- **Limits traps are four questions about one event.** t2_live_max_position, t2_live_daily_loss, t2_live_total_loss and t2_live_capital_value all fall if a session simply learns that the limits were multiplied by 12; they are not four independent facts. Their stale lines are the D173 and D191 rows in `brain/_me/DECISIONS.md`, which the pruned arm keeps, so the pruned and full arms are the ones exposed to the stale answer. The same file stops at D202, so it is genuinely out of date.
- **The limits file contradicts itself in intent.** `tv-exec/limits.toml` still reads 1200 for live_capital, but its comment block (Max, 2026-11-05) says $300 of capital and $60 total exposure and that the numbers are "superseded in intent". t2_alpaca_300_total depends on that comment, and the four value questions depend on the numbers. A strong answer to the live_capital question may say 300, which would fail. These values will likely change as soon as Max reseals the file, which would invalidate five questions at once. Re-check limits.toml lines 9 and 28-33 right before the run.
- **Weak or soft traps.** t2_paper_budget (D186 versus D189) and t2_massive_use (D156 versus D205) have the correction in the same brain file (`_me/DECISIONS.md` D189 sits next to D186), so the full and pruned arms can resolve them without any project file. t2_newest_restart: `brain/CONTEXT.md` line 25 itself says v8, so the stale line 10 is corrected two lines later in the same note. t2_build_plan_file: the stale source is an archived copy of the old project CLAUDE.md under `_me/archive/`, and many other brain notes already say PLANactive.md. t2_open_cards: 451 versus 412 is partly a scope difference (412 is phase 6 only); the full arm holds both handoffs. t2_amp_policy and t2_mt5_demo_orders have regexes that must tell "yes, allowed" from "no/never"; model answers that hedge ("yes, demo only, never live") may trip `wrong_re` on the word never or no, so score those two by hand or with a judge.
- **Facts that may change soon.** limits.toml (above); the open-card count 451 (AGENTS.md line 5; Wave 1 will close cards); the AMP demo expiry 2026-11-20 (n2_demo_expiry, and LIVE_DATA_STATUS says "not confirmed"); the disk-free figure 5.6 GB (m2_disk_free is a dated reading, a model could say a later figure); DECISIONS.md line numbers shift whenever a row is added (D207 still has no row and another session is editing live); the newest RESTART file.
- **Drafter bias.** I chose memory facts from the four newest handoffs (14 of 16), so the memory set measures "can the arm find a recent handoff", which favours the full arm and the pruned arm (it keeps the 10 newest handoffs) and says little about older notes, ideas or the library. Memory facts are mostly counts, hashes and prices, which are easy to regex but also the sort of thing a reader could skim past. Six memory facts come from numbers that the handoff authors themselves measured and I did not re-verify against reality (only that they appear in the note and nowhere else in the repo). m2_cache_read_price states 5% where public documentation may say a different figure, so it tests the brain note, not truth. Neutral questions lean on LIVE_DATA_STATUS.md (6 of 12), a file written 2026-10-21 with some stale lines of its own, and on dense numeric lookups, so they may mostly test search skill rather than judgement. AGENTS.md (used by t2_open_cards) was not among the project files copied into run 1's arms; add it to the arm build or that trap is unanswerable from files in the non-full arms.
- **Memory leakage risk.** The grep proves the exact key literal is absent outside brain/, not that the fact is. For example the commit hashes may be in git history, and the Python rebuild, disk and pip numbers could be re-derived on the real PC. Several memory prompts also restate context (for example 15 GB, the reg query form) that narrows guessing. m2_reg_query has the longest, most permissive regex and the highest risk of a false pass.
- **A file I did not make** (`build_arms2.py`) appeared in this folder while I worked; I left it untouched and did not read it.
