# What the neural lace should be: the day's six studies in one page (2026-12-04)

The neural lace is the setup around a Claude Code session that should make each session cheaper and more focused.
Six studies tested pieces of it today (`../2026-12-04_lace-0` to `lace-5`).

An adversarial check then recomputed 186 of their claims from the data, with three skeptics per claim. 41 failed and
were corrected on the pages; the list is `audit-refuted.txt`. Three more skeptics then checked this page. The numbers
below are the corrected ones.

**Scope of everything here:** bounded bug fixes, where a failing test names the problem, on small Python fixtures
(4 to 14 KB), mostly with haiku. No arm was tested on open exploration. lace-0 and lace-5 show that open exploration
is most of real cost.

## For a bounded fix, by project size

1. **A few files: send the whole project in one call with no tools.** The driver runs pytest, sends every non-test
   file and the failure text, and retries once.
   - haiku was right 11 of 12, at $0.0008 to $0.0029 (lace-4 `rows-wide.jsonl`).
   - That is 0.20 to 0.52 of a default session's cost.
   - It was cheaper than a lean session on three of four fixtures. On fx-twostage it cost $0.0029 against $0.0027.
2. **Anything bigger: start a lean session.** That is a session with six tools:
   `--tools "Read,Edit,Write,Bash,Grep,Glob" --strict-mcp-config --disable-slash-commands --setting-sources ""`,
   plus `--disallowedTools "WebFetch,WebSearch,Agent,Task"` as in `drive.py`.
   - It was right 18 of 18 (lace-3 and lace-4), at about 0.42 to 0.58 of a default session's cost.
   - Nothing about the task has to be guessed.
   - Most of the saving is the built-in tool list: a first call holds 26,120 tokens without the cut, 7,785 with it
     (lace-3).
   - This lever is not new. `workshop/vaults/wayfinder/first-whole-preset/15-what-the-prefix-costs.md` found that
     `tools.lean` cut a bare start from 32,998 to 16,027 tokens and carried most of lean-long's saving. What is new is
     the size of the effect on short fixes.
3. **Driver that sends only what the tests import: not by default.**
   - When it saw the cause it was right 6 of 6, at 3.8 to 7.9 times cheaper than a default session. Against a lean
     session that is only 1.6 to 3.6 times cheaper (lace-3).
   - When the cause was out of view it was right 0 of 9 (lace-4).
   - Nothing tells in advance which case a task is in. Without such a predictor, the lean session is the safer choice.
   - Break-even, from mean costs over the four lace-4 fixtures: the driver must succeed in more than about 36% of
     fixes to beat a default session, and about 78% to beat a lean session.
4. **A bigger model does not fix a blind driver.** sonnet sent only the imports was right 0 of 5 when the cause was
   out of view. Sent everything, it was right 8 of 8, at 8 to 22 times haiku's price (lace-4 `rows-sonnet.jsonl`).
   Choose what to send before choosing the model.

## What did not hold (do not build)

- **Map cards before the first call:** no saving on lookups or open questions over 90 sessions (lace-2).
- **Prefetching what a script could know:** at most about a tenth of real finding could have been handed over first,
  about 4 to 5% of all cost. Most finding is open search, chained reads and one-off analysis (lace-5, one
  research-heavy session family).
- **Cutting our own start pieces:** none of the hooks, rules or cards measured in lace-1 were both safe and worth
  cutting. The large piece is the built-in tool list. `--tools` cuts it for one run. Whether a repo setting cuts it
  for every session was not tested here.
- **The read-only Bash allowlist (lace-2 v2):** refusals did not drop (46 of 150 against 47 of 160). Compound commands
  and variables that can't be checked before they run still trigger the refusal.

## Not measured

- [IMAGINED] The project size where sending everything stops beating a lean session. This is the next experiment.
- [IMAGINED] Lean sessions on open exploration, with no failing test. The default for that work is untested here.
- [IMAGINED] Max's own day-to-day sessions. None in this container is known to be Max's.
