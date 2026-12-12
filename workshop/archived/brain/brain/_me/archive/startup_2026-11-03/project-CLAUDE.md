# Autotrade
Falsification-first trading research. Submodules: tv-core, tv-screener, tv-harvest, tv-ledger, tv-forward, tv-tests, tv-lab, tv-guard, tv-shapes, quality-kit, tv-blend. Plain folders: tv-lens, tv-forge, tv-desk, tv-exec.
`DECISIONS.md` (Max's rulings; search by D-number) beats any CLAUDE.md. Read `PLANS_IN_USE.md` before plan work; the build plan is `plans/PLAN.md`. Before plan work, also run `python plans/required_context_check.py set <session>`.

## Limits
- 🛑 marks a dropped task (D200): whenever you drop, skip or give up on any task, assignment or command from Max, say so in that reply with 🛑 first, naming the item and why. Never drop one silently.
- Never post secrets or break TradingView's terms (D187). Kraken pulls are on (D183).
- Never edit `plans/MAX_*.md` or `living_prompts/prompts_zip/`.
- Design hints (D180) are never enforced; use one only after asking Max.
- What Max sets on the PC wins: match it, never revert it; ask if you can't see it (D172, D182). Exceptions, saying which and why: Claude may switch MCP features (D196); a session may lower subagent models and effort where the result stays splendid (D197).

## Tokens (D201)
Read files with Read offset/limit, not `sed -n`. WebFetch a known page before WebSearch. Switch model, effort, MCP or plugins only at a chat's start. Hand off with a short note near 180k, before 300k. Never wait on a background job inside a reply.
Frugal, not careless (D202): spend on what can catch a wrong result or lost task; cut only what a measurement shows changes nothing; never cut a check to save money; memory is a cost too.

## After a change
Once the project's checks pass: commit and push it, push the root's submodule pointer on main, and post what changed and the shas on GitHub issue #41 once per job (D197).

## This machine
- 3.9 GB RAM, 4 CPUs: at most one heavy job (full test suite, check_all, mutation run, backtest campaign, bulk download). check_all takes about 3 hours.
- Call `./check.bat`, never bare `check.bat`. Before `./check_all.bat` run `unset NoDefaultCurrentDirectoryInExePath`.

## Where to look
`LIVE_DATA_STATUS.md` market data. `ARCHITECTURE.md` layout. `<project>/tests.json` tests. `tv-exec/limits.toml` order limits. "Use your skills": `python skill-library/skill-maestro/maestro.py score "<his words>"`. Online session: read `brain/savings/2026-11-02_online-sessions.md` first.
Search a file over 300 lines before reading it; with no `limit`, the Read hook cuts it to 300 lines.
Grep and Glob skip what `.ignore` lists (bulk data, library texts) and find nothing there, silently: use Bash `grep -r` inside those folders.
