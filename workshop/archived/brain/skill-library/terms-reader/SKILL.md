---
name: terms-reader
description: Read several data vendors' or exchanges' terms in parallel against ONE stated use case, by dispatching the terms-reader agent (.claude/agents/terms-reader.md) once per vendor, then hold every reading to a checked format - each verdict leads with ALLOWED / ALLOWED WITH LIMITS / NOT ALLOWED / FORBIDDEN / UNCLEAR / NOT READ / CONFIRMED, quotes the clause verbatim with its URL, and anything NOT ALLOWED, FORBIDDEN or NOT READ stops for Max before money or data moves. Use before subscribing to a data plan, adding a new API or bulk source, storing a vendor's data long-term, scheduling a pull, or whenever a prompt says "check the terms", "is this allowed", "can I store/redistribute this", and when a terms or docs page is down for maintenance or the archive is unreachable. Ships scripts/check_reading.py.
---

# terms-reader

On 2026-10-13 three vendors (Massive, Alpaca, the ETF issuers) were read for one job, the intraday screener. The
readings came back in four formats with verdict words such as "REQUIRED", "ANSWERED" and "ALLOWED WHILE
SUBSCRIBED. NOT indefinite". The last one hid the clause that mattered: Massive data must be deleted when the
subscription ends, which is NOT ALLOWED for a keep-forever store. The question went to Max only because a human
read the prose. This skill makes the format carry the verdict, so a script can find the blocker.

## The procedure

1. **Write the use case once, in one sentence, before anything is read:** who (one US person, personal account),
   what (which data, which plan), how (scripted? scheduled? from where?), how long it is kept, and who sees it
   (nobody else / shown to others / redistributed). Every reader gets the SAME sentence. A verdict without a use
   case is meaningless.
2. **List the questions** each reader must answer (personal use, storage after cancel, scripted/scheduled access,
   display, redistribution, professional status, plan limits as facts). Same list for every vendor.
3. **Dispatch the terms-reader agent once per vendor, in parallel** (one message, several Agent calls). Give each
   one: vendor, use case sentence, question list, output path `plans/data_sources/TERMS_READING_<VENDOR>_<date>.md`,
   and this format:
   ```
   # Terms reading: <vendor> (<date>)
   Date: <YYYY-MM-DD>
   Reader context: <the use case sentence>
   ## Q<n> <question>
   VERDICT: <ALLOWED | ALLOWED WITH LIMITS (<limit>) | NOT ALLOWED | FORBIDDEN | UNCLEAR (<what>) | NOT READ | CONFIRMED>
   "<verbatim clause, short>" - <URL>
   ## Overall verdict
   <word> ...
   ```
   The agent only reads terms pages. It never fetches data to "test" (D74).
4. **Check every reading:** `python .claude/skills/terms-reader/scripts/check_reading.py plans/data_sources/TERMS_READING_*_<date>.md`
   - exit 1 MALFORMED: send it back to the agent with the problem lines (QUALIFIED_ALLOWED, BAD_VERDICT, NO_QUOTE,
     NO_URL, NO_USE_CASE). Do not "fix" a verdict yourself from memory.
   - exit 3: something is NOT ALLOWED, FORBIDDEN or NOT READ. **Stop and ask Max** (AskUserQuestion) with the
     quoted clause and URL, before any subscription, download or schedule. NOT READ is never filled in from what
     such terms "usually" say.
   - exit 0: well-formed, nothing blocks. UNCLEAR items are still listed for Max in one line each.
5. **Record Max's answer as a decision** (question-not-ruling: his words, quoted, with the MAX_PROMPTS source),
   e.g. D156 "Alpaca only for now".

## Rules
- UNCLEAR is strict: use it only when the text was read and does not settle the question. Say which clause, and
  what it would take to settle it (an email to the vendor, a plan page).
- A condition on a permission is a LIMIT: "ALLOWED while subscribed" is ALLOWED WITH LIMITS (delete on cancel),
  and the use that breaks the limit (keep forever) is NOT ALLOWED. The checker refuses a qualified bare ALLOWED.
- Facts (price, delay, symbol cap, rate limit) are CONFIRMED with a URL, never a permission word.
- Never paste or send keys while reading; terms pages need none.
- **When the live page is down or unreachable** (maintenance notice, web.archive.org blocked), do not guess and do not
  mark it read. Use, in order: the provider's own dated news post about the terms change (quote it with its URL and
  post date), then a recorded real response or a saved copy already in the repo (say which file and its date). The
  verdict says which source it rests on; if neither exists it is NOT READ. Re-read the live page when it is back.
- Follow a 301 redirect by fetching the redirect URL yourself; the fetch tool does not follow it.

## Scars
- 2026-10-22 (session cd78402b, L6440-L6450): FRED's terms change was read from FRED's own news post "We've updated
  our terms of use" (June 18, 2024) after a 301 redirect from news.research.stlouisfed.org; it gave verbatim API
  limits on storing, caching, bulk download and AI training, and said the storage limits name the "FRED API" only.
- 2026-10-22 (L6803-L6816): the FRED API docs page returned "This web site is currently undergoing proactive
  maintenance" and "Claude Code is unable to fetch from web.archive.org" (L6811). The response fields were taken from
  a recorded real FRED response already in tv-screener, and the docs were marked for a re-read.

## Tests and status
`python -m pytest -q .claude/skills/terms-reader/scripts/test_check_reading.py` (7 tests). On 2026-10-13 the checker
read the six existing readings in plans/data_sources. They predate it and none passes as written. The real findings:
Massive Q3 "ALLOWED WHILE SUBSCRIBED" (QUALIFIED_ALLOWED), Massive Q6 "REQUIRED" and Alpaca Q1/Q5 "ANSWERED"
(BAD_VERDICT), use case missing in three, and Binance.US with no verdict lines. Its blockers are the three NOT READ
cloud readings (Alpaca, ETF holdings, Massive), which the PC readings superseded.
Selftest: `python scripts/check_reading.py --selftest` (7 hermetic PASS/FAIL checks, exit 0 = all pass).

Related: data-hygiene (after the terms, the data), harvest-ceilings, question-not-ruling.
