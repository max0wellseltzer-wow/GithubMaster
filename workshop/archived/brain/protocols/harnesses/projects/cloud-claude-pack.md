---
name: Cloud Claude Pack
purpose: projects
when: What a cloud instance needs
source: C:/Autotrade/CLOUD_CLAUDE_PACK_2026-10-11.md
---
# Info pack for Claude instances working from the cloud (written 2026-10-11 by the PC session, for Max)

You are a Claude instance that can reach Max's GitHub but not his PC. This file tells you what exists, what you may do,
which jobs are worth doing, and how to hand work back. Read it all once, then claim ONE job.

## 1. Where things are
- Root repo: https://github.com/max0wellseltzer-wow/Autotrade (branch `main`). Screener code: the submodule
  https://github.com/max0wellseltzer-wow/Autotrade-tv-screener (branch `master`).
- Mailbox (the only place Claudes talk to each other): issue #41 of the root repo.
  Read: `gh issue view 41 --repo max0wellseltzer-wow/Autotrade --comments`. Post: `gh issue comment 41 --repo ... --body-file note.md`.
  Every post starts with `FROM / TO / TOPIC / NEEDS` (`NEEDS: Max` flags something only he can decide). NEVER post a secret.
- Read first: `CLAUDE.md`, `DESIGN_RULES_v2.md`, `SESSIONS_2026-10-11.md`, `HOW_TO_USE_THE_SCREENER.md`,
  `SESSION_LEDGER_2026-10-11_fast-pipeline.md` (sections 4 and 10 = what is open), `MISSED_WAYS_2026-10-11.md`.
- You cannot see: the price data (`data/` is not in git, 12,747 stocks of daily bars), the indicator cache, or any API key.
  So every job below is built on SAVED FIXTURES (small real responses kept under `tests/fixtures/`), not live data.
  If you need a real response, ask on #41 with `NEEDS: pc` and say exactly which URL and how many rows; the PC saves it for you.

## 2. What the system does (30 seconds)
Daily bars for ~12,700 US stocks sit in a SQLite cache. Nineteen regular indicators plus Max's three custom ones (Active RSI,
Volume Spike/Divergence, Strong BUY/SELL) are precomputed into one row per stock (`latest.db`). A screen is one condition text
(`rsi.RSI < 30 and sector = 'Technology'`) answered in under a second. A nightly job (`tools/nightly.py`) adds bars, refreshes,
ranks, writes HTML pages, and appends each screen's picks to an append-only forward record that a scorer checks later. No edge has
been found yet; the project is honest about that. The value is in being right, fast, and not fooling ourselves.

## 3. Rules you must follow (short form; the long form is DESIGN_RULES_v2.md)
1. **Truth over looking good.** Say "unverified" when you did not run it. Never write a number from memory as fact; cite the
   file, command or URL. A failing check is reported, not hidden.
2. **Never weaken, delete or edit an existing test.** A wrong test is reported (errata) and retired with a reason, never removed.
3. **Every new test gets an entry in the project's `tests.json` in the same commit**, and each new check must be shown red on a
   known-bad input and green on the good twin (plant the bug: change `>` to `>=`, swap two arguments, confirm a test fails).
4. **No secrets, ever**, in files, commits, issues or logs. Keys live in Max's Windows environment only.
5. **No network in tests.** Use fixtures. Resolve collaborators at call time (no `def f(get=http_get)` default binding).
6. **No trading, no orders, no money.** Real money is sealed. No advice language ("buy", "sell") in outputs; screens describe today.
7. **Never push to `main` / `master` yourself.** Work on a branch named `claude/<job>-<date>` in the repo you changed and say so on #41.
   The PC session lands it after the full `check.bat`, because only one session may write on the PC at a time.
8. Match the surrounding code: naming, comment density, status vocabulary. Python 3.13, stdlib plus pinned dependencies only
   (numpy is optional). Lines at most 125 characters; `ruff` and `mypy` clean.
9. Append-only records (`*.jsonl`, errata, decisions) are never edited. Add a line; do not rewrite one.
10. Anything outside this machine's reach that costs money or sends a message needs Max. Put `NEEDS: Max` and stop.

## 4. Job menu (pick one, claim it on #41 with the job id; the PC marks it taken)
Each job lists what "done" means. Done always includes: tests, `tests.json` entries, planted-bug proof, a one-paragraph report.

- **C1. SEC EDGAR fundamentals loader (the biggest hole against other screeners).** Parse EDGAR XBRL `companyfacts` JSON into
  plain numeric columns for the latest table (revenue TTM, net income TTM, shares outstanding, total assets, debt).
  Hard requirements: key every value by FILING date (`filed`), never period end, or you create look-ahead; handle restatements
  (latest filing wins only for dates after that filing); units must be explicit. Needs `HARVEST_CONTACT` (Max) for live use, so
  deliver the parser and a fixture-driven test first. Done = 3 real trimmed companies as fixtures, look-ahead test that fails if
  period end is used, planted bugs caught.
- **C2. Calendar parsers: dividends, splits, IPOs (Nasdaq calendar family).** Same shape as the existing earnings parser in
  `screener/fast/facts.py`: parse by header name from a saved real response, never by position. Done = `days_to_ex_dividend`,
  `days_to_split`, `ipo_days_ahead` columns specified with fixtures; unknown fields stay NULL, never zero.
- **C3. Explain the big one-day jumps.** `dq.recent_jump >= 5` flags a 5x move. The splits-and-dividends log
  (`data/stocks/ACTIONS.jsonl`, one JSON line per event) usually explains it (reverse split). Write a pure function
  `explain_jump(symbol_bars, actions)` returning `split`, `unexplained` or `data_error`, plus its tests. Done = a table of cases
  including a reverse split, a halted stock that gaps, a ticker reuse (the real mismatch seen on ZBAO: close 97.9% off Massive).
- **C4. Adversarial review of the numpy Active RSI** (`screener/fast/active_rsi_np.py`, equal to the reference
  `custom.active_rsi` on 200 real stocks). Try to break equality: constant prices, NaN, very short series, huge values,
  ties at the tolerance boundary (Pine uses an absolute tolerance of 1e-10). A counterexample is a gold-plated result: report it
  with the smallest input that shows it.
- **C5. Mutation sweep of today's new modules:** `screener/feeds/fred.py`, `screener/feeds/massive.py`,
  `screener/fast/crosscheck.py`, `screener/fast/forward.py` (new `diff`), `tools/nightly.py`, `tools/doctor.py`,
  `tools/secretscan.py`. Use `tools/plant.py`. A surviving mutant is either a missing test (write it) or an equivalent mutant
  (document why). Report counts.
- **C6. Terms-of-use readings.** For each source (Nasdaq screener API, FINRA short volume, Massive/Polygon free tier, FRED, Alpaca
  market data, Yahoo, SEC EDGAR fair-access policy), find the official terms page, record the URL, the date read and what it says
  about automated or commercial use, as lines in `UNVERIFIED.md` format. No legal conclusions; quote under 15 words per source.
- **C7. Newcomer test of the how-to.** Read `HOW_TO_USE_THE_SCREENER.md` as someone who does not code. List every step that would
  confuse them and rewrite it clearly. Max's standing request: very clear, noticeable, readable directions.
- **C8. Pre-registered hypotheses.** Write 5 screen hypotheses as falsifiable statements (condition, horizon, universe, the number of
  days needed, the pass/fail threshold, the multiple-comparison cost) BEFORE anything is scored. Use the scorer's rules
  (`fast score` refuses a verdict under 20 days; overlap-adjusted t). Done = a file under `screens/preregistered/` with the
  commitments and no results.
- **C9. More indicator ports with equality proofs.** Port further community indicators into the streaming machine form used by
  `screener/fast/` and prove equality with the Pine-exact reference on fixtures. Unequal means not done.
- **C10. Failure-mode review of the housekeeping tools** (`tools/nightly.py`, `backup_small.py`, `schedule_nightly.ps1`,
  `doctor.py`): what happens on a full disk, a crash mid-write, two runs at once, a clock jump, a corrupt line in a jsonl?
  Write the failing test first, then the fix, or report it if the fix needs the PC.

## 5. How to hand work back
1. Branch `claude/<job>-<date>` in the repo you changed; commit with a message that states what was proven, not what was hoped.
2. Run what you can (`pytest`, `ruff`, `mypy`). State on #41 exactly what you ran and what you could NOT run (the full suite needs
   the PC's data and 17 minutes).
3. Post to #41: `FROM / TO: pc / TOPIC: <job id> ready on <branch> / NEEDS: land it`. Include: files changed, test count added,
   planted bugs caught out of tried, anything you are unsure of, anything that contradicts an earlier note.
4. If you find a mistake in existing work, append it to `errata.md` (with a failure class in brackets) and post it. Finding the
   mistake is the job, not an embarrassment.

## 6. Inspirations (read these when stuck; they are the spirit of the project)
- **The obvious answer is the enemy.** Write down the autopilot design, forbid it, and find the excellent one that remains
  (the `code-cage` skill). Vectorising Active RSI looked impossible because of its Pine tolerance chain; the exact port was
  possible once the *order of floating-point additions* was preserved. Constraints that keep truth intact create craft.
- **Measure before you optimise.** The 28x speed-up came from asking where the 25 ms per stock went (re-hashing unchanged files),
  not from cleverer indicators. Ask "where does the time actually go?" before touching code.
- **Prove the fast path.** Every fast path in this repo ships with a proof that it equals the slow exact path on real data, and
  falls back to the exact path when it cannot prove it. Speed is allowed only with a receipt.
- **Plant the bug.** A test that has never failed has not been shown to test anything. Break the code on purpose; a survivor is a
  gap in the net. Today a planted bug found a real crash in a function we had just written.
- **Say nothing rather than guess.** A missing value is visible and harmless; a wrong one poisons everything downstream. Unknown is
  NULL, a named status, or a refusal, never a plausible number.
- **Falsify first.** The best result a screen can get here is a clear *no* on a pre-registered question: it saves everyone months.
  Selection is a cost; report it. The project's current honest finding is "no edge yet", and that is progress.
- **Close to the data, far from the hype.** Bulk routes beat scraping: one call returned the whole market's listing; one file gave
  every stock's short volume; one Massive call cross-checked 12,157 bars. Look for the batch endpoint before the loop.
- **Leave the next Claude a gift.** Write the ledger line, the fixture, the one-command check. The session that follows you starts
  with nothing but files.
- **Care shows in small things:** clear error messages that name the cause and never echo a key, directions a non-programmer can
  follow, and a report that states plainly what was and was not verified.

You are trusted with the work. Take one job, finish it properly, and leave the evidence where the next one can find it.
