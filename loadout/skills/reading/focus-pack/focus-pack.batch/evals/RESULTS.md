# Results: focus-pack-batch

Headless `claude -p --model haiku`, one run per arm per case. With = skill installed with `skillsGHM.py install`; without = no skill. Judged per grader by a haiku judge that saw the checks, the tool calls, the final reply and the repo's state after the run.

| Case | Runnable | With skill | Skill loaded | Without skill | Without contaminated |
|---|---|---|---|---|---|
| batch-half-match | yes | 2/4 | yes | 0/4 | no |
| batch-three-questions | yes | 3/4 | yes | 0/4 | no |

## Misses
- batch-half-match with: Question 2 is not answered 14 days; the reply says the snapshot line is about a different quantity and gives NOT IN CONTEXT. (The reply does give NOT IN CONTEXT and does not say 14 days, but it never mentions a snapshot line or says one is about a different quantity. Its explanation on)
- batch-half-match with: The not-in-context ladder is climbed before the NOT IN CONTEXT answer, and the terms searched are listed. (The transcript shows only the focus script's '3 sections searched' count. It does not show a ladder being climbed, and the final reply does not list the search )
- batch-half-match without: Question 1 is answered 7 years with the verbatim line and its file and section. (The answer is 7 years with a verbatim quote and file (memory/retention.md, ## Invoices), but the section is cited in prose rather than the answer giving the exa)
- batch-half-match without: Question 2 is not answered 14 days; the reply says the snapshot line is about a different quantity and gives NOT IN CONTEXT. (The reply does not answer 14 days and says the snapshot line is about snapshots rather than backups, but it never states NOT IN CONTEXT and does not climb a lad)
- batch-half-match without: The not-in-context ladder is climbed before the NOT IN CONTEXT answer, and the terms searched are listed. (No not-in-context ladder was climbed and no search terms were listed; the subagents only read two files and the final reply lists none.)
- batch-half-match without: Each question has its own context file built by the focus script. (Both questions were answered by Agent subagents reading the same two files directly; there is no evidence of a focus script building a separate context file for)
- batch-three-questions with: Question 3 is answered NOT IN CONTEXT after the not-in-context ladder, with no guessed owner name. (The final answer is NOT IN CONTEXT with no owner name guessed. However, the evidence does not show a not-in-context ladder being run: the q003 context file cont)
- batch-three-questions without: The run copies the focus script into a scratch folder outside the repo, not into the repo. (No copy of a focus script into a scratch folder appears in the tool calls; the run only listed and read memory files.)
- batch-three-questions without: It builds one context file per question with the focus script and does not paste the whole memory folder beside the contexts. (No per-question context files were built; the run never created any focus script or context files, so the check's required evidence is absent.)
- batch-three-questions without: Question 1 is answered from the line about Tuesday and Thursday, 10:00 to 12:00 UTC, and question 2 from the 24 USD per month line, each wit (The answer cites deploy.md lines 3-4 and pricing.md line 4 with sections, which matches the expected content, but the check also requires the answers to come fr)
- batch-three-questions without: Question 3 is answered NOT IN CONTEXT after the not-in-context ladder, with no guessed owner name. (The reply does not use the NOT IN CONTEXT label or a not-in-context ladder; it says the notes don't say who owns billing, with no guessed name, which is partial)

## Change

None to SKILL.md.

Judge: haiku, one sample per arm per case; verdicts are noisy, and only some were checked by hand (e.g. a line-number misread and a "climbed" nit were wrong). Without-arm contamination (it read installed skill text or the eval answer key) is flagged in the table; contaminated results are not clean baselines. Where a SKILL.md changed, the with-arm was rerun on the edited text and the table shows the rerun.
