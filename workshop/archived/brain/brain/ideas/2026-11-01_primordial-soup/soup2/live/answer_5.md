=== llms-reader-scenario-table
C: c140390272122113
D: Turns the reader kinds in llms.txt into input and expected-output test cases and counts the ones with no expected output. Use this whenever llms.txt is edited or cited as the way in.
1. Count the reader kinds named in lines 12-20 of llms.txt with `sed -n 12,20p llms.txt | grep -c '^- '`; it should print 3.
2. Write one case per kind, with the reader as input and the first file or call they should reach as expected output.
3. Only the MCP reader names a first call (forge_session, then lens_brief). Mark the software and code-reader cases as lacking an expected output and report that count.

=== claim-sample-input-presence
C: c14039061088854
D: Checks whether claim_sample.py's silent assumptions hold, namely that verses.json sits beside it and that its checkable-claim pattern means something on a real spec file. Use this whenever claimcheck/sample.md is cited.
1. Run `find plans/what_survives_2026-10-30/receipts/scripts -name verses.json | wc -l`; the script reads that file at line 5 without a guard, so 0 means it cannot run here.
2. Apply the script's number test to the other object with `grep -cE '\b[0-9]{2,}\b' brain/ideas/2026-11-01_protocol-skills/refill/trading.txt` and compare with its 1119 lines.
3. Report the share of lines that would count as checkable, and note the hard-coded "of 222" in line 11 as unverified.

=== fire-drill-ratchet-vector
C: c140390747610790
D: Reads the gap lines of fire-drill-2.md as one rung vector and says what GT05's LEDGER ratchet would need from it. Use this whenever a drill is cited as proof a gap count only goes down.
1. Compute the vector with `grep -E '^- (BLOCKS|SLOWS|MINOR):' brain/_drills/2026-10-27_fire-drill-2.md | cut -d: -f1 | sort | uniq -c`; it gives BLOCKS 2, MINOR 4, SLOWS 3.
2. Count lines that cite a closing date with `grep -c 'Closed 2026' brain/_drills/2026-10-27_fire-drill-2.md`; the BLOCKS lines say only "Done".
3. State what GT05 still needs: a LEDGER.chain.jsonl row per run, and an erratum id the drop can cite.

=== kickoff-surface-id-coverage
C: c140390879721727
D: Tests GT162's check against the v9 kickoff by counting whether the R001-R020 description surfaces appear in it at all. Use this whenever the kickoff is cited as the source of surface ids.
1. Run `grep -c -E 'R0[0-9][0-9]' living_prompts/prompts_zip/2_earlier_prompts/claude-code-MASTER-kickoff-v9.md`; a 0 means none of the card's ten ids is defined here.
2. Read section A (line 62) and the milestone table (line 141) for a place that says what a single-asset description must contain.
3. Report which ids the card needs from elsewhere, and what would make the check fail, namely an id with no defining line.
4. Do not edit the kickoff.

=== hold-check-claim-collisions
C: c14039105631840
D: Finds ideas in batch_01.jsonl whose own text carries two values or an already stated result, and counts the ones no clause settles. Use this whenever a batch is queued for a hold check.
1. List candidates with `python -c "import json;[print(r['id']) for r in map(json.loads,open('brain/library/hold-checks/batch_01.jsonl')) if 'Result' in r['idea'] or ' or ' in r['idea']]"`; it prints M246 and M292.
2. For M292, set the 3.75 against the 43/7 value, and r^-1/2 against r^-3/2 and 1/r.
3. For M246, set its stated "Result" against its instruction to re-run.
4. For each pair, say whether a clause in the idea resolves it and print the unresolved count.

=== session-dollars-per-commit-spread
C: c140391203955692
D: Tests the model that session cost scales with commit count using mine2.txt, whose header fixes one dollars-per-commit ratio. Use this whenever commits are used to price a session.
1. Read the header (total $1,117, commit commands 308); the one-parameter ratio is about $3.63 per commit.
2. Compute each row's own ratio with `awk '/^\$/ && $7>0 {printf "%s %.1f\n",$5,$2/$7}' brain/library/lean-study/evidence/mine2.txt | sort -k2 -n | sed -n '1p;$p'`; it prints the lowest and highest.
3. Report that the model disagrees if the spread is far wider than the header ratio.

=== kickoff-section-length-map
C: c140391357712156
D: Maps where the v9 kickoff's 245 lines sit by section before a dream-style paraphrase is written, then checks a cold reader could name the pattern. Use this whenever the kickoff is compressed.
1. Run `awk '/^## /{if(n)print c,n;n=$0;c=0}{c++}END{print c,n}' living_prompts/prompts_zip/2_earlier_prompts/claude-code-MASTER-kickoff-v9.md | sort -rn | head -3`; the build-order section is longest at 58 lines.
2. Pick the pattern, stop and wait at each milestone, from line 143.
3. Write the message with no names and no digits.
4. Report that the file records no cycle times, so no variance is available.
5. Give the message alone to a cold reader and score whether they name the pattern.

=== render-export-exit-paths
C: c140391496096470
D: Audits the trashed render_export.py by listing each exit path and file write with its line, then counts defects. Use this whenever an archived google-workspace script is considered for reuse.
1. Run `grep -n 'sys.exit\|os.replace\|makedirs' brain/_me/archive/startup_2026-11-03/global-skills/.trash/1793346898977-10616-896804b415ba871f88527af0cd7cb3c5-zyriZ5/google-workspace/scripts/render_export.py | cut -c1-80`; it has 10 exit calls.
2. Check line 82, where a "content" field holding an object is rejected, and line 118, where a --pages value like "-3" gives an empty first page.
3. Note that os.replace at line 131 overwrites same-named pages.
4. List each defect with its line and the count; if zero, list what was checked.

=== ladder-calls-sum-check
C: c14039163195982
D: Bills each checkable rule in the ladder real results table RECEIPTED or DORMANT by planting a one-cell change and asking what would notice. Use this whenever results.md numbers are quoted.
1. Sum the n column with `awk -F'|' '/^\| [a-z_0-9]+ \|/ && $4+0>0 {s+=$4} END{print s}' brain/ideas/2026-11-01_ladder/real/results.md`; it prints 21, matching "Calls 21".
2. Plant a change by copying the file elsewhere and setting one n to 8, then rerun step 1.
3. Plant right above n, and a p of 0.496 changed to 0.2.
4. A rule is RECEIPTED only if a named test fails; otherwise bill DORMANT. Print one line per rule.

=== tv-blend-claude-audit
C: c140391767994131
D: Audits the eight-line tv-blend CLAUDE.md by listing each defect with its line and what the file never says about checks or limits. Use this whenever this project file is copied into a session.
1. Run `grep -n -i -E 'test|check|paper|real order|live' brain/_me/projects/tv-blend-CLAUDE.md`; only line 6 matches, and it names no command.
2. List defects with location, such as the Windows-style paths on lines 2 and 7 and no check command.
3. State the blind region, meaning the test, paper-only and sealed-file rules, so it is on record.
4. Count the findings; if zero, list what was checked.

=== library-entry-has-no-date
C: c14039190073822
D: Shows that library.py's entry schema holds no write date, so its claim of being written before any result cannot be shown. Use this whenever a library strategy is cited as pre-registered.
1. Print the schema with `grep -n 'KEYS = \|written BEFORE' tv-forge/forge/library.py`; seven keys, none a date or hash.
2. Test file times as a stand-in with `ls -l --time-style=+%F tv-forge/library | awk 'NR>1{print $6}' | sort | uniq -c`; one date for all 23 files means mtimes cannot show order.
3. Report the hole, and which entries could be dated from another record.
4. Draft the missing fields as a proposal.

=== forge-kit-toml-independence
C: c140392270535548
D: Removes forge_kit.py and the venture-card toml in turn and reports whether either fails, then judges whether a merged unit is justified. Use this whenever the two are proposed as one tool.
1. Run `grep -c -E 'tomllib|\.toml|^import toml' skill-library/fascination-forge/scripts/forge_kit.py ideas/algo-lab-complete-v15/algo-lab/experiments/ideas/2_completely_different.toml`; both give 0.
2. Run `grep -c '^facts = \[\]' ideas/algo-lab-complete-v15/algo-lab/experiments/ideas/2_completely_different.toml`; 8 of the 11 cards have no facts.
3. Report that neither fails alone, so no merged unit is warranted yet.
4. Name the one possible join, a card's kill line fed to KillLog.
