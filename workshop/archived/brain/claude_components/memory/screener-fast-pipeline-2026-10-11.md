---
name: screener-fast-pipeline-2026-10-11
description: "State of the fast screener pipeline at the end of 2026-10-11 (cache, latest table with completeness proof, ranks, quality, facts, pages, forward record, nightly chain, Alpaca), commands, ownership, open items"
metadata:
  node_type: memory
  type: project
  originSessionId: f562dc10-7c7b-4c98-974e-28ac25ac02e7
  modified: 2026-10-14T01:23:52.537Z
---

**Superseded by the 2026-10-13 close-out, which is PARKED, NOT LANDED:** branch `wip/fast-pipeline-closeout-2026-10-13`
in BOTH tv-screener (a237c42: alpaca hang fix E75, index "since previous day", fast jumps, fast alcheck, fred fix, E76;
full check not run) and root (fc483b4: nightly --picks + snapshot before pages, DESIGN_RULES_v3 PROPOSED, ledger
section 11 = the open queue). Read that ledger section on the root branch first; land both with race-lander (re-runs
the full check). Also open: real nightly run, live root checkout 168 behind GitHub. See [[session-skills-2026-10-13]].

End of day 2026-10-11, everything committed and pushed (tv-screener full check 440 passed, tv-harvest 50). Read `SESSION_LEDGER_2026-10-11_fast-pipeline.md` (top: RESUME HERE), `MISSED_WAYS_2026-10-11.md`, `MAX_PROMPTS_2026-10-11.md`.

- Data: 12,747 stocks in `data/stocks/yahoo/1d`; cache `data/stocks/cache` = one SQLite DB per indicator (19 regular indicators for all stocks; Max's 3 custom indicators for the 6,075 liquid stocks: close >= 5 and dv20 >= 1,000,000) + `latest.db`. ACTIONS.jsonl (splits/dividends) covers 9,978 stocks.
- Speed (measured): up-to-date check 0.9 ms/stock/indicator via size+mtime (was 25 ms; `refresh --verify` re-checks bytes); custom-indicator screens 0.14-0.71 s from the table, exact path 2-5 s, 0 differences on 6 screens; a 3-condition SQL screen 47 ms.
- Correctness guard: every latest row carries `<ind>.__has` (date of its bar); `screen_fast` falls back to the exact path unless the table is complete and current (`cache.fast_note` says which). A peer found it missing 2,482 hits before this existed. Skill `fast-path-proof`.
- latest columns: price/volume/dv20, plot values, `dq.*` quality, `<col>@rank` percentiles, sector/industry/mcap/country/ipoyear (Nasdaq one call), is_etf/test_issue/fin_status (symbol directory), short_vol_pct (FINRA, fetched via curl.exe because Python's TLS rejects their chain; checking stays on), days_to_earnings (Nasdaq calendar), div_ttm / div_yield_pct / last_split_days (from tv-harvest ACTIONS.jsonl, no network; KO 2.4%, XOM 2.4%, T 6.3% sanity; 28 stocks read >100% from special dividends).
- Commands (`python -m screener.fast ...`): dividends, refresh [--indicator fast|custom|all|ids] [--where] [--verify], page, pages (screens/*.where -> data/pages + index.html), ranks, context, profile, facts, snapshot (forward record), score (forward outcomes; refuses a verdict under 20 days), screen. Root: tools/nightly.py [--after-build], jobs.py, status.py, precheck.py.
- Feeds (`python -m screener.feeds`): halts, mempool, fear/greed, Kalshi (off; its data terms bar profit use per a cloud design session), Treasury, Frankfurter, Alpaca IEX stream (built, NOT run; needs ALPACA_KEY_ID / ALPACA_SECRET).
- Ownership: I own screener/fast/* (not market.py), screener/feeds/*, tools/*; the other session owns layouts/live/replay/explain/doubt, living_prompts, its skills.
- State after Max's setup (2026-10-11 late): numpy 2.5.4 INSTALLED (use it where it helps; measure first); user env vars set: ALPACA_KEY_ID, ALPACA_SECRET (paper), POLYGON_API_KEY (Massive, free Stocks Basic), FRED_API_KEY (values only in the chat transcript, never in files; rotate when convenient); `C:\c` deleted. After a Claude Code restart run `python -m screener.feeds alpaca-check`.
- Open (Max, older list; keys/numpy/C:\c are now done): Alpaca key, free Polygon.io key (one call/night for all stocks; unverified), FRED key, HARVEST_CONTACT, numpy decision (not installed; pure-Python indicators), delete `C:\c` (guard blocks me). SC branch (cloud's 17 commits) LANDED on tv-screener master 3853f64 (check.bat 615 passed); the results-page .html is no longer registered as a screen output (58b1b0c; tv-forward's is_screen_run is CSV-only). Unbuilt: Polygon/Alpaca updater with equality proof vs Yahoo, resumable Active RSI, SEC fundamentals.
- Findings to remember: 137 stocks have a >=5x one-day move in the last year, only 17 coincide with a logged split (Yahoo is split-adjusted; unexplained = unknown, not bad); dormant symbols are not a problem (4 of 11,220 stale).

**Why:** Max wants all his indicators screening in seconds on liquid US stocks, honest ledgers, and unbiased forward evidence (no edge found yet; see [[finders-discipline]]).

**How to apply:** start with `python tools/status.py`; land with the land-a-change skill; heredocs halve backslashes (use Write/Edit); run tests/test_tests_json.py before pushing. See [[claude-mailbox]], [[machine-memory-limit]], [[keep-working-chain-the-queue]].
