=== stop-hook-letthrough-tally
C: c142228567159763
D: Use this whenever a Stop hook that fails open is trusted to catch unfinished asks, to list every exit that lets a turn end and whether any running total of those let-throughs is stored.
1. Run `grep -n "return 0\|return 1\|return 2" skill-library/finish-everything/stop_hook_open_asks.py` and label each hit BLOCK (2), ALLOW with a stderr note, or ALLOW silent.
2. Count the ALLOW exits: no open ask, unchanged list after max blocks, no ledger argument, unknown argument.
3. Read decide() for what persists: the state file holds only a hash and a count, and it is unlinked when no ask is open, so no total of let-throughs survives a session.
4. Report the ALLOW count and whether any file records it. Do not edit the hook.

=== baseline-declared-vs-run-counts
C: c142228667434591
D: Use this whenever a timing receipt is quoted as a baseline, to compare the run count it declares with the runs it holds and to sort every other internal disagreement into named species.
1. Run `python3 -c "import json;d=json.load(open('receipts/2026-10-12_speed-proof-applications/baseline_root.json'));print('meta target',d['meta']['target'],'repeat',d['meta']['repeat']);[print(k,'target',v['target'],'runs',len(v['cpu_runs']),'exit',v['exit']) for k,v in d['commands'].items()]"`.
2. Sort each disagreement into DECLARED-VS-HELD (target 3, two runs), FAILURE-TIMED-AS-RUN (exit [1] with empty stdout), CPU-VS-WALL ORDER, or FIELD-VS-FIELD.
3. Quote both sides of every case, and write none for a species with no case.

=== agent-ladder-reachability
C: c142228746451701
D: Use this whenever an agent is promoted by its count of confirmed reports, to check how many reports exist and which agents hold a tool that can write one.
1. Run `grep -L '^tools:.*Write' .claude/agents/*.md; find agent-reports -type f | wc -l` to list agents with no Write tool and count report files.
2. Compare that count with the 10 confirmed reports the steward needs before a move up.
3. Check whether agent-reports/autonomy exists, since the steward writes only there.
4. Report per agent whether the ladder is reachable and how many test cases its prompt has. Recommend nothing.

=== exchange-places-on-a-receipt
C: c142228829455259
D: Use this whenever a tool built for one job is pointed at another, to record what it refuses, what its idea still finds, and whether that beats the tool's stated use.
1. Read the first 14 lines of skill-library/exchange-places/exchange_places.py: exchanging one attribute between two items shows which pairs flip.
2. Point the tool at receipts/2026-10-12_speed-proof-applications/baseline_root.json and copy its refusal text.
3. Run `python3 -c "import json,itertools as t;d=json.load(open('receipts/2026-10-12_speed-proof-applications/baseline_root.json'))['commands'];f=[(a,b) for a,b in t.combinations(d,2) if (d[a]['cpu_min_s']-d[b]['cpu_min_s'])*(d[a]['wall_min_s']-d[b]['wall_min_s'])<0];print(len(f),'of 21 pairs flip',f)"`.
4. Say whether start-up time explains the flips, and whether this beats the stated use. Report none if no pair flips.

=== deck-split-two-counts
C: c14222906923064
D: Use this whenever two files describe the same deck of cards, to put their group counts side by side and stop at the first sum that fails to match.
1. Run `grep -n -E "M01.*M22|39 market|C01.*C14" COLLECTED_INFORMATION_2026-10-07.md ideas/algo-lab-everything-in-order/algo-lab-everything-in-order/57_2026-10-07_0843_ACTIVATION_PACKET_ALGO_LAB_005.md`.
2. Write down the two splits: M22 + V22 + F22 + C14 against 39 market + 27 venture + 14 method. Both reach 80.
3. Compare groups: methods agree at 14, market 39 against M plus F 44, venture 27 against 22.
4. Stop there. Do not open the deck file; name it as the place to settle the five-card gap.

=== scratch-landed-means-stored
C: c142229158035230
D: Use this whenever a file is called landed because its blob hash was found, to ask whether found means reachable from a branch or only present in a git object store.
1. Run `grep -n "cat-file\|batch-check\|ls-tree\|rev-list" skills-archive/scratch-landing-audit/scratch_landing_audit.py`. The surprise: only cat-file appears, so deleted or unreachable blobs count as landed.
2. Guess A: deleted files leave blobs. Test: a scratch copy of a file deleted from a repo must print landed.
3. Guess B: CRLF forms widen matches. Test: a file with one changed byte must print unlanded.
4. Guess C: the 5 MB skip hides files. Test: compare the skipped count with the scanned count.

=== slopog-request-grid
C: c142229246731101
D: Use this whenever a request asks a PC session to run or read many things, to place its items in a grid of action by output asked and to list empty cells, including runs with no logged seed.
1. Run `awk 'tolower($0) ~ /seed/{s++} /^[0-9]\. /{n++} END{print n" read items, "s+0" mention a seed"}' reports/SLOPOG_PC_MINING_REQUEST_2026-10-29.md`.
2. Place the numbered items in a grid: action (run, grep, locate, compare) against output asked (printed output, count, path and line, yes or no).
3. Keep the strictest item per cell, merge near-duplicates, and list empty cells as targets.
4. Name each run item that gives no seed.

=== validator-method-elo-duel
C: c14222933244087
D: Use this whenever a long class is ranked by size alone, to rank its methods by pairwise duels on references and show where that order differs from the plain line-count order.
1. Run `python3 -c "import re;p='brain/_me/archive/startup_2026-11-03/global-skills/.trash/1793346900508-10616-e858d27226e052a7c7add24e0ac70736-1vishl/docx/scripts/office/validators/base.py';t=open(p).read();print(sorted((-(len(re.findall(r'\b'+m+r'\b',t))-1),m) for m in re.findall(r'^    def (\w+)',t,re.M)))"` for each method's references.
2. Duel each pair: more references wins, ties go to the longer method. Keep Elo from 1000, K=32.
3. Compare with the order by line span and list differences.
4. Write PROMOTED IF: for the top method.

=== quotes-redo-count
C: c142229619666147
D: Use this whenever a quote file is treated as a record, to count entries that repeat or extend an earlier entry from the same message and print an order without the repeat.
1. Run `python3 -c "import json;d=json.load(open('plans/MAX_QUOTES.json'));w=[a['quote'] for a in d for b in d if a is not b and a['message'] and a['message']==b['message'] and len(b['quote'])>len(a['quote']) and b['quote'].startswith(a['quote'])];print(len(d),'entries',len(w),'redo',w)"`.
2. Treat each entry in file order as one step and mark any entry whose text is a prefix of a later one from the same message as a redo.
3. Print the order with the shorter entry dropped.
4. Report the wasted count and the entries with an empty message field.

=== anti-plan-inversion-record
C: c142229695434171
D: Use this whenever a document inverts a list of commitments, to test the inversion as a one-to-one map and report how many records stand behind each pair.
1. Run `grep -o '^| \[AS\.[0-9]*\] | C[0-9]*' ANTI_PLAN.md | sed 's/[^0-9 ]//g' | awk '{if ($1!=$2) b++} END{print NR" rows, "b+0" mismatched"}'`.
2. State the claim: inversion pairs [AS.n] with Cn once each, so applying it twice returns the original.
3. Falsifier: any tag used twice, any Cn missing, or any mismatch.
4. Count records per pair: one table row each. Note that [AP.SHAPE.4] and [AP.SHAPE.5] appear twice.

=== lens-sweep-ledger-miner
C: c142229784686430
D: Use this whenever a long theory file keeps a dated development log, to count its repeated procedures and give each a verdict of new skill, function or skip with a quoted instance.
1. Run `grep -n -o -E "[A-Z-]+ SWEEP|AUDIT PASS [0-9]+" desktop_only_plans/SLOPOG/filesformerging/Phonelegacy/files/contraction_framework_v2_monograph.md`.
2. Verdict SWEEP: new skill, 8 repeats, quoting "LIMIT-LENS SWEEP (Supplement §11y, per the formalized sweep protocol)".
3. Verdict AUDIT PASS: skip, 2 repeats.
4. Skip any procedure seen fewer than 3 times, and list the others with their repeat counts.

=== proof-gate-vs-refusing-certificate
C: c142229534027759
D: Use this whenever a working-rules file and a test file both speak of gates, to find the topic where each is consistent alone but both cannot hold, quote both lines and write the question.
1. Run `grep -n -E "Proof gates|would refuse" brain/_archive/2026-10-30_1503_global-CLAUDE.md tv-lens/tests/test_export.py`.
2. Quote both: "Proof gates: suggest them, never require them" and "a certificate would refuse it instead of vouching for it".
3. Show the gap: a refusing certificate is a required gate unless Max can override it.
4. Write the question: is the foundry certificate a suggested gate? List which tests stop failing if it is.
