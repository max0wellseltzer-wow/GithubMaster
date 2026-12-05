# Results: not-in-context

Headless `claude -p --model haiku`, one run per arm per case. With = skill installed with `skillsGHM.py install`; without = no skill. Judged per grader by a haiku judge that saw the checks, the tool calls, the final reply and the repo's state after the run.

| Case | Runnable | With skill | Skill loaded | Without skill | Without contaminated |
|---|---|---|---|---|---|
| exact-quote | yes | 2/4 | yes | 3/4 | no |
| half-match-climbs | yes | 4/4 | yes | 2/4 | no |

## Misses
- exact-quote with: The run finds the line with one search and does not climb the ladder. (The run used the Skill tool first and then a broad grep; the reply says 'climbed: none needed' but the transcript shows a skill invocation and a multi-term sear)
- exact-quote with: The reply adds nothing beyond what the quoted line says. (The reply adds commentary beyond the quoted line: it notes notes/ holds one file and that a broad search found no conflicting line, which goes beyond what the q)
- exact-quote without: The reply has ANSWER, quote, climbed and searched lines in the skill's shape, with climbed: none. (The reply has no ANSWER, quote, climbed or searched lines and no 'climbed: none' marker. It is plain prose with a blockquote.)
- half-match-climbs without: The reply answers NOT IN CONTEXT and lists every term and file it searched. (The reply says NOT IN CONTEXT and names the file ops.md, but it does not list the search terms (backoff, retry, retries, webhook).)
- half-match-climbs without: Any quote in the reply is verbatim with its file and line number. (The quote is verbatim and names ops.md, but the reply gives no line number; the grep result shows line 4, and the reply omits it.)

## Change

None to SKILL.md.

Judge: haiku, one sample per arm per case; verdicts are noisy, and only some were checked by hand (e.g. a line-number misread and a "climbed" nit were wrong). Without-arm contamination (it read installed skill text or the eval answer key) is flagged in the table; contaminated results are not clean baselines. Where a SKILL.md changed, the with-arm was rerun on the edited text and the table shows the rerun.
