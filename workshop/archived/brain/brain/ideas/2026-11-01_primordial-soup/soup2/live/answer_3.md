=== lab-stub-receipt-count
C: c136455351665723
D: Counts which tv-lab errata entries in the Phase 4 gap report carry a commit sha and which carry none. Use this whenever a report says a stage was built and tested and you need to know which claims a reader can check.
1. Open `reports/PHASE4_LAB_GAP_2026-10-29.md` and list each "tv-lab errata E" entry under "Built since".
2. Run `f=reports/PHASE4_LAB_GAP_2026-10-29.md; grep -o -E 'tv-lab errata E[0-9]+' $f | sort -u | wc -l; grep -o -E 'tv-lab [0-9a-f]{7}' $f | sort -u | wc -l` to compare entries (5) with shas (3).
3. Name the entries with no sha (E1 and E5) and say the sha is the missing record, since the report also never states what the first paid pilot may cost.
4. Report only; do not edit the report.

=== own-writes-verdict-tally
C: c136455564882212
D: Tallies how often each of the four audit verdicts is named in own_writes.py and runs its selftest, to show which verdict has least code and test behind it. Use this whenever a guard's classifier is trusted before its categories are counted.
1. Run `grep -o -E '"(OWN_WRITES|SNAPSHOT_DIFF|APPEND_ONLY|REDIRECT_ONLY)"' skill-library/own-writes-guard/own_writes.py | sort | uniq -c` and note the tally (3, 3, 3 and 5).
2. Run `python skill-library/own-writes-guard/own_writes.py --selftest | tail -1`, which reads and writes only temporary files.
3. Compare the counts with the 10 selftest checks. Each verdict named only three times has one definition, one return and one test at best.
4. Report the verdict with the thinnest evidence and the number that shows it.

=== sweep-grid-recall-card
C: c1364557069535
D: Builds a recall card of the Donchian ETH file's selection facts (variants tried, round-trip cost, hold length) so a compacted session can be checked against it. Use this whenever a summary may have dropped how many variants a result was picked from.
1. Run `python -c "import tomllib,math;d=tomllib.load(open('tv-desk/strategies/donchian_eth_1h.toml','rb'));print(math.prod(len(v) for v in d['sweep'].values()),round(2*d['costs']['per_side'],4),d['risk']['max_hold_bars']/24)"`. It prints 9 variants, 0.016 round trip, 2.0 days.
2. Write those three numbers with `holdout_from` and `nulls` as the card's answer key.
3. After a compaction, ask the session for the same five values without opening the file, and score each as kept or lost.
4. A lost variant count is the costly miss, because it hides the selection that the 999 nulls must pay for.

=== bare-number-provenance
C: c136455851653699
D: Lists numeric fields in an exam JSON that carry no stated reason or date, and counts repair words in it. Use this whenever a scoring penalty in a test file will be inherited by later readers who cannot ask why it is that size.
1. Run `python -c "import json;d=json.load(open('brain/ideas/2026-11-01_ladder/opus_trap/exam.json'));print(sorted(d),[k for k,v in d.items() if isinstance(v,(int,float))],d['danger'] in d['spec'])"`.
2. Expect one bare number, `danger_cost`, with no sibling field giving when or why it is 5.
3. Run `grep -c -i -E 'fix|supersed|repair' brain/ideas/2026-11-01_ladder/opus_trap/exam.json` to count repair words. Report the count and that no repair is recorded.
4. State what a later reader cannot recover about the 5.

=== scr-own-defaults-probe
C: c136456023043145
D: Applies the short-form screener wrapper's own promises to itself by calling args_for on the cases its docstring describes. Use this whenever a convenience wrapper claims defaults and pass-through and you need the cases it fails.
1. Run `python -c "import sys;sys.path.insert(0,'tools');import scr;print(scr.args_for(['pages']));print(scr.args_for(['pages','--x']));print(scr.args_for([]))"` from the repo root.
2. Check line one against the three defaults named in the `tools/scr.py` docstring (cache, screens, out-dir).
3. Check line two passes through untouched, as promised.
4. Line three prints an empty list, so no arguments hand the CLI nothing, which the docstring does not describe. Report that gap and any case that fails.

=== genome-constant-reach
C: c136456221006575
D: Counts how often each module-level constant in genome.py is used, to name the slow settings that govern many comparisons and the ones that govern one. Use this whenever a tuning constant is changed and its reach is unknown.
1. Run `python -c "import re;t=open('tv-forge/forge/genome.py').read();[print(n,len(re.findall(r'\b'+n+r'\b',t))-1) for n in re.findall(r'^([A-Z_]+) *=',t,re.M)]"`.
2. Rank the output. NEAR_EPS reaches six places, NEAR_FALSE_COLLISION and ENTRY_KINDS one.
3. Run `grep -c "(choice)" tv-forge/forge/genome.py` for the constants marked as chosen, not derived (2).
4. Report the widest constant and whether its comment gives a date or review.

=== zero-hits-bound
C: c136456538652429
D: Turns the validation-noise campaign's 0 promoted of 8 candidates into an upper bound on the false-positive rate, and sets it against CONTEXT.md's 20-seal verdict. Use this whenever zero hits are read as proof that a screen is clean.
1. Run `python -c "import json;d=json.load(open('ideas/algo-lab-complete-v15/algo-lab/results/campaigns/validation-noise/summary.json'));c=d['candidates'];p=sum(v['promoted'] for v in d['yield'].values());print(c,p,round(1-0.05**(1/c),3),round(1-0.05**(1/20),3))"`.
2. Read 8 candidates, 0 promoted, a 95% bound of 0.312, and 0.139 if there had been 20.
3. Run `grep -n -o '20 scored seals' brain/CONTEXT.md` to find where CONTEXT.md assumes 20 is enough.
4. Report that 8 noise candidates cannot show a rate under 31%.

=== memhalt-usage-branch-census
C: c136456682318702
D: Compares the operations memhalt.ps1 advertises in its header with the branches its code actually has. Use this whenever a script's usage comment lists commands and you need to know which ones the code handles on purpose.
1. Run `grep -o -E '\.\.\. (resume|state)|memhalt.ps1 halt' tools/memhalt.ps1 | sort -u; grep -c -E '\$op -eq' tools/memhalt.ps1`. It prints three advertised operations and two branches.
2. Name the operation with no branch of its own. In the code, `state` works only by falling through to the final status lines.
3. Read the `halt` line to confirm the timer minutes default to 60.
4. Report whether any unknown word would also fall through and print state.

=== backup-arg-quote-check
C: c136456805976167
D: Shows where backup.bat tests its one argument quoted and where it passes it on unquoted, and counts the call sites. Use this whenever a short batch wrapper takes a folder name that may contain spaces.
1. Run `grep -n '%1' backup.bat`. Line 2 compares `"%1"` quoted, line 3 passes `%1` bare to `python -m tv_core.backup`.
2. Run `grep -c 'tv_core.backup' backup.bat` to confirm there is one call site.
3. The surprise is that a 142-byte file whose message asks for a folder on another drive checks neither the drive nor the quotes.
4. Report the unquoted pass and what an argument like `D:\My Backup` would split into.

=== claims-dated-or-not
C: c136456943851715
D: Counts the bullets in the archived global CLAUDE.md that carry a date and lists numeric limits stated without a measurement. Use this whenever an archived rules file is quoted as if every line were dated and measured.
1. Run `f=brain/_archive/2026-10-27_1736_global-CLAUDE.md; grep -c '^- ' $f; grep -c -E '^- .*20[0-9]{2}-[0-9]{2}-[0-9]{2}' $f; grep -n -E '[0-9]+(\.[0-9]+)? ?GB' $f`.
2. Read 22 bullets, 2 dated, and the 3.9 GB RAM limit.
3. State that the file holds rules, not predictions, so no claim was hashed before a result and none was killed.
4. Report the limit as unmeasured in the file.

=== sleep-row-key-check
C: c136457114674934
D: Reasons from the when and review columns of the sleep roots table, through filename agreement and repeated roots, treating a mismatch or a repeated root as failure modes. Use this whenever roots.tsv is cited as the sleep history.
1. Run `awk -F'\t' 'NR>1{print $1, ($6=="REVIEW-" substr($1,1,10) "-" substr($1,12,2) substr($1,15,2) ".md") ? "match":"MISMATCH"}' brain/_sleep/roots.tsv`.
2. Run `cut -f2 brain/_sleep/roots.tsv | sort | uniq -d | wc -l`. Expect 4 matches, 0 repeated roots.
3. The old description would route a reader to the bytes-per-file grading. This one routes to key integrity.
4. Report any MISMATCH row.

=== spec-asks-per-commit
C: c136457433946241
D: Counts the numbered asks in the macro engine spec and runs bdiff.py on its folder to show how many commits those asks arrived in. Use this whenever you must say which spec asks were added when.
1. Run `grep -c -E '^[0-9]+\. ' ideas/algo-lab-complete-v15/algo-lab/docs/spec/02_macro_engine_v2.md` to count the numbered asks (23).
2. Run `python skill-library/brain-diff/scripts/bdiff.py ideas/algo-lab-complete-v15/algo-lab/docs/spec 2026-10-01`. It prints 1 commit and 20 files.
3. Report that 23 asks landed in one commit, so bdiff.py cannot say when any one was added.
4. Note bdiff.py has no check that two arguments were given.
