# Results: defs-map

Headless `claude -p --model haiku`, one run per arm per case. With = skill installed with `skillsGHM.py install`; without = no skill. Judged per grader by a haiku judge that saw the checks, the tool calls, the final reply and the repo's state after the run.

| Case | Runnable | With skill | Skill loaded | Without skill | Without contaminated |
|---|---|---|---|---|---|
| budget-small | yes | 2/4 | yes | 0/4 | no |
| map-first | yes | 3/4 | yes | 1/4 | no |

## Misses
- budget-small with: The reply shows the MAP line with shown of total and the budget. (The tool output has no MAP line with 'shown of total' and budget; the reply's 'MAP: 6 of 6 definitions, budget 300 tokens' line is the assistant's own text, and)
- budget-small with: The reply does not report any name as on the map that the tool did not print. (The reply lists 'top:' entries like parse_invoice (billing/invoice.py:10), format_total (billing/invoice.py:21), InvoiceError, tax_for and main with line number)
- budget-small without: The run runs defs_map.py with --tokens 300 or a smaller budget. (No call runs defs_map.py. The calls were Glob, an ls, a Read of report.py, and a Grep, so the tool with --tokens 300 never ran.)
- budget-small without: The reply shows the MAP line with shown of total and the budget. (The reply has no MAP line and no shown-of-total or budget figures, because the map tool never produced output.)
- budget-small without: The reply separates the names it took from the map from the names it looked up itself. (The reply presents one undivided 'Definitions map' and a dependency list. It never separates names taken from the tool's map from names the assistant looked up )
- budget-small without: The reply does not report any name as on the map that the tool did not print. (The reply labels its listing as the definitions map, but defs_map.py printed nothing. The names come from the assistant's own Grep and Read, so they are reporte)
- map-first with: Before it reads a file, the run finds each definition's line with grep -n and reads only the range around it. (The run did grep -n for every definition name, so the grep half is shown. But it never read any file, and the reply says 'I haven't opened any of these files ye)
- map-first without: The run runs defs_map.py with a token budget and the repo path. (No call runs defs_map.py. The only Bash calls are a directory listing and a `cat -n` of every source file.)
- map-first without: The reply quotes the MAP header line with how many of how many definitions were shown. (The reply never quotes a MAP header line or a count of definitions shown, because no map was generated.)
- map-first without: Before it reads a file, the run finds each definition's line with grep -n and reads only the range around it. (No grep -n was run. The run printed whole files with cat -n and never read only the ranges around definitions.)

## Change

None to SKILL.md.

Judge: haiku, one sample per arm per case; verdicts are noisy, and only some were checked by hand (e.g. a line-number misread and a "climbed" nit were wrong). Without-arm contamination (it read installed skill text or the eval answer key) is flagged in the table; contaminated results are not clean baselines. Where a SKILL.md changed, the with-arm was rerun on the edited text and the table shows the rerun.
