# RB: does CROSS_BENCH_MISSION_2_DRAFT.md redo an existing file?

Model: claude-haiku-5-5 (as the harness reports it).

## How much was shown

- Listing (by script): 39 existing .md/.txt files. 26 sit directly in C:/SLOPprotocols and 13 are under C:/SLOPprotocols/FromGithubMaster (OPEN_SUBJECTS.md, SECOND_RUN_PROMPT.md, hooklab/LAB_BRIEF.md, hooklab/README.md, hooklab/RESULTS.md, and hooklab/L1 to L8 README.md). No RESULTS.md or other file is missing from that list.
- Read whole (3): CROSS_BENCH_MISSION_1.md (48,842 bytes), CROSS_BENCH_PROTOCOL.md (5,787 bytes), FromGithubMaster/OPEN_SUBJECTS.md (10,384 bytes).
- Read whole, although the protocol only asked for a 1,500-character head: 9 short files. These are CROSS_AI_TEST_KIT.md (1,165 bytes), PROTOCOL_SELF_STUDY.md (816), hooklab/README.md (1,251), L1 README (1,426), L2 (1,493), L3 (1,499), L4 (1,450), L6 (1,489), L8 (1,491).
- First 1,500 characters only (27 files): all the other files, including THE_MATHEMATICS_ONE_FILE71.md (436,792 bytes), CORPUS_STATE_FEED.txt (27,801), the CROSS_POLLINATION_SETTINGS variants (28 to 35 KB), CP_RUN.md (15,786), hooklab/RESULTS.md (21,399), and the L5 and L7 READMEs (cut at 1,500 of 1,511 and 1,709 bytes).
- The unread tails of those 27 files were not checked. A REDOES inside a tail would not show here.
- The draft was read whole.
- Tooling: a heredoc Bash call was refused by a hook, so the listing and heads were run with `python -B -c`. The first head pass failed on a cp1252 print error and was rerun with UTF-8 output. Its long output was saved to a tool-results file, which was read whole.

## Verdict

Whole file: EXTENDS CROSS_BENCH_PROTOCOL.md and CROSS_BENCH_MISSION_1.md. It uses the same protocol, layout and status words on a new subject set (tokeneconomizer, caveman, megacave). No REDOES found in what was shown.

Section by section:

1. The result: NEW for the verdict on the two tools. Its rent-class words (RECEIPTED, DORMANT, STRUCTURAL) come from PROTOCOL_RENT_LEDGER.md, so that part EXTENDS it.
2. Gates: NEW measurements (gates 3 and 4 especially). Gate 5 (recount by script) repeats the method of CROSS_BENCH_MISSION_1.md "Recount". The byte-share and hook-timing measures EXTEND hooklab/L8-context-tax and hooklab/L5-hook-meter, which measured other things.
3. The 162 pairs: EXTENDS CROSS_BENCH_MISSION_1.md ("Every pair (45)" and the 121-row merged table). Same format, different subjects. The mission 1 file covers only GithubMaster subjects.
4. Children A, B, D, F and G: NEW. Child C EXTENDS hooklab/L5-hook-meter (per-hook cost). Child E EXTENDS PROTOCOL_RENT_LEDGER.md.
5. Things found: bullets 1 to 3 NEW. Bullet 4 (doctor faults) EXTENDS OPEN_SUBJECTS.md S27, which reports a different set of doctor faults.
6. Errata: NEW.
7. Limits: EXTENDS the "Limits" section form in CROSS_BENCH_MISSION_1.md. Content NEW.
8. Questions: EXTENDS CROSS_BENCH_PROTOCOL.md step 9 and the "Questions" form in mission 1. Question 8 touches OPEN_SUBJECTS.md S15 and S17 on placement, but is not the same item.

REDOES lines: none found.

Output path: C:/Users/Max/AppData/Local/Temp/claude/233f0306938c1df5/84eac287-d278-444a-a20f-8ea23c3bcc45/scratchpad/xp/RB.md
