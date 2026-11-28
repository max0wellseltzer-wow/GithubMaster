# Handoff packet: EVO Run 3 (idea backlog) and the SLOP corpus mining run (2026-11-02)

Written by the Run 3 session (started from session `local_4f31984d-8552-4e8d-aaa9-a4b6b53e5b1a`, "Context efficiency in long conversations"). Everything a fresh session needs to finish or audit this work is below. Scripts are in `scripts/`, intermediate data in `data/`. The scratchpad folder named below is temporary; this packet is the durable copy.

## 0. Read first: limits that apply to everything here
- Root `CLAUDE.md` and `DECISIONS.md` limits. `🛑` marks any dropped task (D200). Never post secrets. Never open `C:\Users\Max\Private`. Never edit Max's originals (`plans/MAX_*.md`, `C:\SLOPOG\...Mathphysicsprotocallsinprogress`, everything under `C:\SLOPOG` and `C:\SLOPprotocols` is read only).
- One heavy job at a time on the 3.9 GB machine, via `python tools/heavy_lock.py run --name X --poll 10 -- <cmd>`. The lock waits for 500 MB free RAM; on 2026-11-02 the Claude app held the memory (about 260 MB free) and jobs queued for a long time.
- Weekly plan, all models, was 70% used at 2026-11-02 midday (resets 2026-11-05 14:00 UTC); extra usage is off. Stop and report before passing the plan's cap (runs 1, 3, 4 together at most $40 list per the starting session; Run 3's own cap was $15 list; actual spend was never measured, only estimated).
- Judging on Sonnet (D199). Subagents: `lean-worker` with `model: sonnet`.
- Commit by name only; no `git add -A`; no branch switches; no force push. One post on GitHub issue #41 per job (D197).
- Do not create or remove the soup's `STOP` file (`brain/ideas/2026-11-01_primordial-soup/STOP`) and do not start any soup generator (the soup's own commits "Soup batch 4..7" in git log are not from this session).

## 1. What Max asked, in order (his words in quotes where verbatim)
1. (Via the starting session, Run 3 brief) Decide the idea backlog and generate nothing: the 39 kept soup ideas, the 308 `python plans/plans_in_use.py next` reports as not taken in, and the 9 items in `FOR_MAX_corpus_findings.md`. Judge blind on Sonnet through the soup's `gate2/` method. Top 10 become cards in `plans/PLAN.md` from the next free id. Every other idea gets one decision and a reason; drops marked 🛑; delete nothing; corpus findings only reported to Max.
2. "there are more fascinating ideas in the SLOP folders and in AUTOTRADE in C:/ Make you sure you grabbed every idea that has the potential to fascinate you" -> second pool from the 16 memory-vein reports and the id-less `brain/ideas/` notes.
3. "Yes, propose it" / "Do this task here: Mine the unread SLOP corpus for ideas" -> the mining run.
4. "use /skill-maestro and other /skill based meta skills" -> `skill-maestro` score run (picks: skill-finder, stigmergy, information-retrieval-scientist, defocus, erase-the-center, dream-recombination); `information-retrieval-scientist` was read and used as the lens ("unjudged is not non-relevant": records seen only by name say so).
5. "get rid of this judgment phase, we do that later" -> mining run lists ideas only (no scores/decisions/cards).
6. "keep going on what you did not cover" / "oh ok then keep extracting" / "ok keep mining" / "just mine all of it actually, literally" -> passes 2 and 3, then the full-text scan (see section 5).
7. "Yes, densest files" -> after the scan, send Sonnet extractors to the files with the most marker lines.
8. "Yes, judge it" -> judge the 1,304-idea mined list (see section 6, in progress).
9. "then create off a mega huge incredible massive and extensive handoff packet" -> this file.

## 2. Run 3 results (done, pushed)
- Pool 1 = 356: 39 soup ideas (ledger rows with `fate: kept`), 308 register rows from `brain/ideas/2026-11-01_primordial-soup/REACTOR_REGISTER.md` not cited by the plan, 9 corpus findings. Pool 2 = 377 listed from the reports and notes. Total 733.
- Method: two blind Sonnet passes per pool; each idea scored info (0-3) and cost (0-3); score = mean over passes of info/(1+cost); verdict DO / LATER / DROP. Pool 2's brief added "ideas that change how something is seen rate higher than housekeeping", so pool 2 scores run higher and cross-pool ranks are approximate. Two first-pass judge groups returned bulk "no checkable step" reasons and were redone with a per-idea brief. Several judges ignored "one batch at a time".
- Decisions file: `brain/ideas/2026-11-02_idea-decisions.md` (733 rows: CARD 10 incl. one merged row, REPORT 19, HOLD 101, LATER 440, 🛑 DROP 162). Reasons are the first judge's wording.
- Cards: `plans/PLAN.md` section 46, GT516-GT525. GT516-GT519 harvest log coverage, nightly bus absences and overlaps, errata introduced dates, `tv-forward/progress.txt` line sizes. GT520-GT525 THE_METHOD twelve-slot miss, Import Loop 24 vs 23.97, UNPURSUED top-40 ties, sphere-ruler counts 24/24 / 35/35 / 40/40 (merged with the COMP row), `wager.py`/`derrick.py` existence, `curate.py`. The first sweep's other cards (MT21, RM15, chain tail, usage atlas, colosseum, INDEX counts) became HOLD; GT520-GT525 ids were reused after a first push (a9e0d1aa -> 9008be0e). `python plans/card_audit.py` reported 0 inconsistencies. The peer session reports GT516-GT525 as executed: `brain/library/2026-11-02_gt516-525-results.md`.
- Commits: a9e0d1aa (first 10 cards), 9008be0e (rework with pool 2), db3cf5f5 (381 mined ideas), c2e447c1 (second mining pass), 7e3233da (third pass, 1,304 ideas). #41 comments posted after each of the four main ones.
- The 9 corpus findings are Max's to read: `brain/ideas/2026-11-01_primordial-soup/FOR_MAX_corpus_findings.md` (Efimov constant circularity; Grok 31 vectors = 2^5-1 subsets; dimension 21 vs 27; typed-in checks in `pursuit_checks 129.py`; true-by-definition ratio; unbuilt RECURRENCE edges; seed-587 label; empty `C:\SLOPtrading\miscfiles`; unsent letters). Pool 2 rows restating them were marked REPORT. None was carded, none of Max's originals was edited.

## 3. Mining run: what exists
- Output: `brain/ideas/2026-11-02_slop-mining/README.md` (coverage and gaps, table) and `ideas.jsonl` (id M001..., src, idea, from-pass). 1,304 ideas after dedupe, from 17 extractor outputs (labels in `scripts/combine3.py`).
- How it was made: digests of every text file under `C:\SLOPOG` except `Mathphysicsprotocallsinprogress` (first pass): `scripts/digest.py` (path, size, 500 chars, headings; zips by member names). `scripts/digest2.py`: THE_MATHEMATICS_ONE_FILE71.md in two halves, 24 even samples of 2,200 chars per big dump, 2,128 unique text members of 116 zips read in memory. `scripts/digest3.py`: unread ONE_FILE71 ranges, a second set of 30 dump samples, Phonelegacy (312 records) and Filemail.com1 (45) first 2,400 chars, family versions capped at 3. Extractors used `scripts/EXTRACT2.md`.
- Known coverage gaps (also in the README): zip members past 450 chars or over 30 MB; non-text members; most of the merged dumps (`Merged8-27-26/merged.txt` 109 MB, `merged (2.txt` 68 MB, `merged7MDfiles.md` 44 MB, `merged 7.txt` 50 MB); the rest of Phonelegacy/Filemail past 2,400 chars; Laptopwork loose file bodies past 500 chars (fourth digest queued, see section 4); lines 579-1100 of the ONE_FILE71 second half are concept names only; extractor skips were mostly version families (pursuit_checks 113 versions, contraction_framework 81, SESSION_BUNDLE zips ~105).
- Unverified extractor remarks: Phonelegacy notes quote an interaction coefficient 2/(45 pi^2) where the formula gives 1/(90 pi^2), and a Jacobi gap 3.75 where the formula gives 40/7. A merged-dump table (`merged 7.txt`) looks like a Gaia wide-binary pair table (a guess).

## 4. Background jobs when this packet was written (check, do not assume)
Scratchpad: `C:\Users\Max\AppData\Local\Temp\claude\C--Autotrade\495bd2a5-905f-42ad-b9d7-834d53c135ef\scratchpad\` (temporary).
- Full-text scan: `scripts/sweep.py` run as `heavy_lock run --name slop-sweep` writing `scratchpad\sweep\hits.jsonl` and `stats.jsonl` (marker lines, up to 40 per file, globally deduped, zip members streamed in memory; costs no tokens). Check whether `sweep\stats.jsonl` ends and the job printed "done". If it died, re-run it.
- Fourth digest: `scripts/digest4.py` -> `scratchpad\dig4\lap_*.txt` (Laptopwork bodies, first 2,000 chars, families capped at 2). Queued behind the lock; check `dig4`.
- Judging of the mined list: see section 6.

## 5. Next steps for the mining run
1. When the sweep is done: rank files by marker-line density from `stats.jsonl` (hits per MB, minus files already well covered); take the top slice (budget: a few Sonnet extractors, not hundreds); build windows of marker lines plus their neighbouring lines for those files; run `lean-worker` Sonnet extractors with `scripts/EXTRACT2.md`; append new ideas to `ideas.jsonl` via `scripts/combine3.py` (add new labels; it renumbers ids from M001 in file order, so append new passes after the existing ones and keep numbering stable by re-running with the same file order).
2. Fourth digest extractors (Laptopwork bodies) if the budget allows.
3. Commit `brain/ideas/2026-11-02_slop-mining/*` by name, push, one #41 post.
4. New ideas from steps 1-2 are not yet judged; judge them with the same method (section 6) when Max asks.

## 6. Judging of the mined list (Max said "Yes, judge it")
- Status at writing: pass 1 launched on the 1,304 ideas (`scripts/pool3.py` made `scratchpad\r1\b000..b108.jsonl`, blind: idea text only, 12 per batch, shuffled seed 31; pass 2 batches `r2\` shuffled seed 32). Fourteen Sonnet judges write `scratchpad\outr1_00.jsonl` ... `outr1_13.jsonl` (about 8 batches each). Pass 2 is NOT launched yet: launch 14 judges on `r2\` writing `outr2_00..13.jsonl`.
- Brief: `scripts/BRIEF.md` plus the line "an idea that tests a surprising or possibly wrong claim deserves a higher info score than routine housekeeping; an idea resting only on a file name or one sample, with no checkable step, is a DROP" and "per-idea specific why".
- Check each output file for 12 distinct ids per batch and distinct `why` text (bulk reasons mean redo, as happened before). Dedupe duplicate ids by keeping the last.
- Then: merge like `scripts/merge2.py` (adapt to `outr1_*`/`outr2_*` and `pool3.json`), write `brain/ideas/2026-11-02_slop-mining-decisions.md` with one decision per idea (HOLD / LATER / 🛑 DROP; no cards unless Max says; the peer session said new cards from this need Max's words or the plan's top-10 rule), commit by name, push, post once on #41.
- The 9 corpus-finding rows and any row restating one stay REPORT.

## 7. Cross-session thread
- The starting session asked first for a critique of `brain/savings/2026-11-02_permanent-setup.md` (answered: helper outputs need a spot-check; MT21 and nightly-absence show a check existing is not a check firing; "no new token tests" would wrongly kill zero-cost recomputations from existing logs such as `limit_fit.py` on `limit_log.jsonl`). That reply failed to deliver the first time and was relayed in chat.
- The starting session then asked me to judge the mined list, then withdrew it ("Max's direct word stands"). Max later said "Yes, judge it", so judging was started.

## 8. Lessons recorded while doing this (for the savings notes if wanted)
- Judge groups that finish in ~70 seconds on 60 ideas often return one generic reason; the fix is a brief that demands a specific `why` per id and a check of distinct reasons.
- Pool 2 style scores are inflated by the extra instruction; do not compare pools directly.
- Extractor outputs over de-duplicated digests fold version families into one line; the family's `src` names the versions, so counts of lines undercount files.
- `heavy_lock` waits forever when the Claude app holds RAM; start such jobs with `run_in_background` and no `timeout` wrapper.
- Digest scripts must stream; the machine has 3.9 GB RAM and 260 MB free at times.

## 9. File map
- `PACKET.md` (this file); `scripts/` (all scripts and briefs used); `data/` (`pool.json` + `merged.json` = pool 1, `pool2.json` + `merged2.json` = pool 2, with scores and reasons).
- Durable results: `brain/ideas/2026-11-02_idea-decisions.md`, `brain/ideas/2026-11-02_slop-mining/`, `plans/PLAN.md` section 46.
- Not in the repo (scratchpad only): `ex_*.jsonl`, `mine_*.jsonl`, `out*_*.jsonl`, `dig*/`, `sweep/`, `r1/`, `r2/`.
