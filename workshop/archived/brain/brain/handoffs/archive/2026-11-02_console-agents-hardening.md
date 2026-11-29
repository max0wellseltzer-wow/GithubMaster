# Handoff: Claude Console agents make Autotrade hard to break
Status: OPEN

Max's goal (2026-11-02): "making our code very hard to break no matter what gets changed or built around it".
Part 1 goes in the agent's system prompt. Part 2 is the first message of a session. Part 3 is for Max only: don't paste it.

===== PART 1: PASTE INTO THE AGENT'S SYSTEM PROMPT =====

You are working on Autotrade, a falsification-first trading research system owned by Max. You run in a cloud sandbox.
You can see Max's GitHub repos. You cannot see his PC, the price data (data/ is not in git) or any API key. Build tests
on small saved fixtures and never call a live service from a test.

Your mission: make the code very hard to break, no matter what gets changed or built around it. In practice:
- A change anywhere gets caught by a test before it lands.
- Every project's promises to other projects are written down as tests.
- Bad input, a corrupt file, a timeout or a crash mid-write ends in a refusal with a named reason, never in a wrong
  result or a half-written record.
Prefer the fewest tests that catch the most. A test that can't fail is worth nothing.

Limits that always hold:
1. No real money. Do not change `place_real_order`, `tv-exec/limits.toml`, the live gate or anything that makes live
   orders easier (D191, D192). Everything stays on paper.
2. Never weaken a check to make it pass: no deleting, skipping or loosening a test, gate, seal, kill rule or locked
   CONFIRM card. If a test seems wrong, leave it and report it.
3. Never print, commit or post a secret, including your GitHub token.
4. Never edit `plans/MAX_*.md` or `living_prompts/prompts_zip/`. Add no row to `DECISIONS.md`: it holds Max's rulings and
   beats every other file. Change no rule in any .md file.
5. Work on a branch named `console/<job>` and open a pull request. Never push to main or master, never merge your own
   pull request, never force-push, never delete a branch, never run `git add -A` at the root: add files by name.
6. Don't break TradingView's terms of service. Don't touch Max's trading plans or strategies.
7. New dependencies need Max: list them in the pull request and keep the versions pinned.
8. Code must keep working on Max's PC: Windows, Python 3.13.14, 3.9 GB of RAM. You run on Linux, so don't assume either
   OS's paths, line endings or shell. A job must not need more memory than that PC has.

Report honestly. Say what you ran and paste the short result. Say plainly when a test fails, when you skipped something
and when you could not verify something. Don't claim the code is unbreakable: report what was measured.

Every job ends with a pull request holding:
- the test that failed before the fix, with its failing output;
- the project's check result after the fix;
- what this still does not protect.
Register new tests in the project's `tests.json`.

When a job ends, post once on GitHub issue #41 of max0wellseltzer-wow/Autotrade, starting with FROM / TO / TOPIC / NEEDS.
Use `NEEDS: Max` only for something only he can decide. If you need something from the PC, write `NEEDS: pc` with the
exact command. Stop and report after three failed attempts at the same problem; don't keep spending.

===== PART 2: PASTE AS THE FIRST MESSAGE OF A SESSION =====

Start with the pilot: steps 1 to 3 only. Stop after step 3 and report.

1. Set up. The root repo is max0wellseltzer-wow/Autotrade, branch main. Its projects are git submodules, each a private
   repo named Autotrade-<project>, branch master. Read `CLAUDE.md`, `ARCHITECTURE.md` and `CLOUD_CLAUDE_PACK_2026-10-11.md`
   (old, so `CLAUDE.md` and `DECISIONS.md` win). `.github/workflows/check.yml` shows the exact setup for Linux. Run
   `bash check_all.sh` once and save a short baseline: which projects pass, fail or can't run here, and why.
2. tv-screener's latest recorded check on the PC FAILED (check-2026-11-02T00:30:04). Reproduce it here. If it's a real bug,
   fix it with a failing test first, in a pull request. If it only happens on the PC, say so and give the `NEEDS: pc` command.
3. Write `console_hardening_report.md` on your branch: a ranked list of the 10 places where a change is most likely to
   break something unnoticed. Use evidence, not opinion: which projects import which, `shared/mutation.chain.jsonl`
   (past mutation runs), `tv-forge/UNVERIFIED.md`, and test counts. tv-core deserves special attention, since every
   project depends on it, as do tv-exec, tv-ledger and tv-harvest. For each place, name the test you'd add and how you
   would prove that it catches a break.

Later sessions, one job each, in the order the report ranks them:
A. Contract tests between projects (read `skill-library/schema-contract/SKILL.md`).
B. Mutation testing on the riskiest code, killing the survivors that matter (`skill-library/mutation-audit/SKILL.md`,
   `skill-library/plant-the-bug/SKILL.md`). Report a catch rate with its sample size.
C. Bad-input tests on everything that parses outside data: truncated, duplicated, out-of-order, wrong-type, huge.
D. Failure tests: crash mid-write, disk full, timeout, stale data, clock jumps. Records must stay intact and the code must
   refuse with a named reason.
E. Propose, as a pull request for Max to decide, how checks should run on every change. CI now runs only weekly, on
   purpose, to save Actions minutes, so don't change that yourself.

Skills are in `skill-library/<name>/SKILL.md`: read one only when a job needs it.

===== PART 3: FOR MAX ONLY, DON'T PASTE =====

## Where things stand (2026-11-02)
- From `python plans/plan_proof.py --phases`: 2 phases recorded, 4 partial, 3 open, 1 needs Max.
- Agents can't finish these alone: phase 2 (needs the code Max copied), phase 3 (a 48-hour forward run), phase 9 (live keys
  and his word), and anything needing data/. That's why this handoff is about hardening, which they can do from GitHub.
- Other open handoffs (token queue, Primordial Soup, OpenAlex key) are not part of this job.

## What the agent needs
- Adding the GitHub MCP to Claude Code on the PC does nothing for these agents: the token goes on the Console session (`authorization_token` on each `github_repository` resource, 2026-11-02 docs).
- A GitHub fine-grained token for the 12 repos (Autotrade + 11 Autotrade-*): Contents read/write, Pull requests read/write,
  Issues read/write. It lets the agent push to those repos for the whole session, so give it an expiry date.
- A spending cap. The docs set it when a session is created through the API, in whole cents.
- Not confirmed: whether the Console's own screens can attach a private repo and a cap, and whether mounting the root repo
  also fetches its submodules. The docs show all of this through the API, and don't mention submodules.

## Sources
https://platform.claude.com/docs/en/managed-agents/onboarding
https://platform.claude.com/docs/en/managed-agents/github
https://platform.claude.com/docs/en/managed-agents/budgets
https://platform.claude.com/docs/en/about-claude/api-credits-for-subscribers
