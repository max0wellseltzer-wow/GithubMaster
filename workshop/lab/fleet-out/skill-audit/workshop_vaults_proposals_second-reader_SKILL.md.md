# Audit: `workshop/vaults/proposals/second-reader/SKILL.md`

## Named files and paths

| Reference | Where | Result |
|---|---|---|
| `workshop/vaults/proposals/` | SKILL.md:6 | Exists. Reading it returned EISDIR, so it is a directory. |
| `.claude/skills/second-reader/` | SKILL.md:7 | Absent. `.claude/skills/second-reader/SKILL.md` does not exist. This matches line 6, "PROPOSAL. Not installed." |
| ticket 19 "Corrections", 2026-11-24 | SKILL.md:9 | No path is given, so I could not find it. **NOT CHECKED.** The claim of 20, 18 and 31 faults is therefore unverified. |
| "the bench" | SKILL.md:61 | It is not named as a file or command. **NOT CHECKED.** |
| "the piece's selftest" | SKILL.md:40 | The skill never says where a piece's selftest lives or how to run it. **NOT CHECKED.** |

## Scores

| Criterion | Score | Reason |
|---|---|---|
| Description matches body | 4 | The description covers the body's four parts: reproduce faults, check numbers, plant bugs, Windows traps. It does say "true or false", while the body adds UNCHECKABLE. |
| Steps a model can follow | 3 | The steps are concrete, but the skill never says what a "piece" is, which files belong to it, how to run its selftest, or where the scratch folder goes. |
| Named files exist | 3 | The proposals directory exists and the install target is correctly absent. The ticket and the bench cannot be located. |
| No step contradicts another | 2 | Three real contradictions: the bug count, the meaning of REAL, and the 40-line limit. |

**Verdict:** It mostly does what its description says. Before it is installed, the REAL/LEAD rule and the bug count need to be made consistent.

## Defects

1. **SKILL.md:37-40: "at least eight" bugs, but "at least these kinds" lists ten.** If every listed kind is required, the minimum is 10, not 8.
   *Fix:* "Make at least eight planted bugs, choosing from these kinds:" or change "eight" to "ten".

2. **SKILL.md:19 vs SKILL.md:62-63 and :51: REAL means two different things.** Line 19 says only an unreproduced fault is a LEAD, which implies a reproduced fault is REAL. Lines 62-63 say a fault is REAL only after a separate skeptic pass. Line 51 then asks the reader itself to mark each fault REAL or LEAD.
   *Fix:* Add a third label. For example, mark faults REPRODUCED or LEAD in step 5, and state that only the skeptic pass may promote one to REAL. Add a report line listing faults not yet checked by the skeptic.

3. **SKILL.md:50 vs :51-55: "at most 40 lines" clashes with the required content.** The report needs one line per fault, every docstring number with its command, and every Windows trap (nine listed at :43-47). That can easily exceed 40 lines.
   *Fix:* Raise the cap, or allow the full number table and Windows table to go in a scratch file with the report pointing to it.

4. **SKILL.md:17-18 vs :50-55: clean areas have no slot in the report.** Line 17 requires a "no fault found here" line for each clean area, but the report sections leave no place for it.
   *Fix:* Add a section "CLEAN: area, how checked" to step 5.

5. **SKILL.md:3 vs :28-29: the description says "true or false", but the body has three outcomes.**
   *Fix:* Change the description to "TRUE, FALSE or UNCHECKABLE".

6. **SKILL.md:26: the input is undefined.** "Read the piece's files" never says how to find which files make up a piece.
   *Fix:* Add a step 0: "The user names the piece's path. List its files, docstring and selftest command before step 1."

7. **SKILL.md:20: no scratch location is given.**
   *Fix:* Name one, for example `tempfile.mkdtemp()` or `$TMPDIR/second-reader/<piece>`, and say to print it in the report.

8. **SKILL.md:40: there is no instruction for running the selftest.**
   *Fix:* "Run the selftest named in the piece's docstring or ticket. If there is none, record NO SELFTEST and rely on the probe alone."

9. **SKILL.md:39-40: two planted-bug kinds overlap.** "Swallowed exception" and "bare `except` around the thing being tested" are nearly the same kind.
   *Fix:* Merge them, or define the difference: a swallowed exception means catching and ignoring inside the code, while a bare `except` means wrapping the call site.

10. **SKILL.md:44-45: the line-ending trap is stated backwards or vaguely.** The real Windows trap is that text mode writes `\r\n`, which breaks byte or line counts done in binary mode.
    *Fix:* "A file written in text mode (`\r\n` on Windows) and read back in binary mode, or counted by bytes or `split('\n')`."

11. **SKILL.md:45: "`python` against `py`" is unclear.**
    *Fix:* "A command or shebang that calls `python`/`python3` where Windows has only the `py` launcher."

12. **SKILL.md:9 and :61: the references cannot be followed.** Ticket 19 and "the bench" have no paths.
    *Fix:* Give the file path of each, or remove the references.

13. **SKILL.md:34: "two writers at once" has no reproduction method.** Every other suspect in step 2 can be reproduced with a single script.
    *Fix:* Add "start two processes on the same file via `subprocess.Popen` and check the result", or mark this one LEAD-only.
