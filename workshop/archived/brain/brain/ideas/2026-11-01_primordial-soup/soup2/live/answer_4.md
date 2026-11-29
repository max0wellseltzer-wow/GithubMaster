=== verdict-header-vs-rows
C: c13835504255396
D: Recounts the verdict column of the G rule-verdict addendum against its own header claim and its 42-rule total. Use this whenever a plan addendum states DELETE and KEEP counts that a person will rely on.
1. Quote the claim from plans/TV_BLEND_PLAN_v3_ADDENDUM_2026-10-13_G_rule_verdicts.md, "32 DELETE / 9 KEEP-TRANSFORMED / 1 KEEP (42 rules)".
2. Run `awk -F'|' '/^\| R[0-9]+ /{n[$4]++} END{for(v in n)print n[v],v}' plans/TV_BLEND_PLAN_v3_ADDENDUM_2026-10-13_G_rule_verdicts.md | sort -rn`.
3. Keep the claim if the three counts match, restrict it if only the total matches, discard it otherwise. Grade S1 for a match, S0 for a count that cannot be rechecked. A null result is a full success.
4. Quote real_runner.py's last line, "sys.exit(99 if bad and code == 0 else int(code))", as the second claim, and note it was not run here.

=== novelty-join-census
C: c138355237600625
D: Shows where novelty.py joins its sibling modules and its default skills folder, and lists the defects at each join. Use this whenever a script borrows code through sys.path inserts instead of a package import.
1. Run `grep -n -E 'sys.path.insert|^from (collisions|find_skill)|Path.home' skill-library/novelty-meter/novelty.py`.
2. List each join. Two inserted folders, two imported names, and the default root `~/.claude/skills` at line 220.
3. For each join, count the constraints it adds that neither side states alone, such as the folder names that must exist and the `load` row keys `name` and `desc` that `library_texts` reads.
4. Compare the written conclusion with the raw lines. Record a defect when the default root points at an installed folder rather than the repository library.

=== plan-test-duel-order
C: c138355396041247
D: Ranks the tests in brace/tests/test_plan.py by pairwise duels on hand-computed assertions and reports where the order differs from file order. Use this whenever a small test file needs its strongest test named.
1. Run `awk '/^def test_/{n=$2} /^    assert/{c[n]++} END{for(k in c)print c[k],k}' brace/tests/test_plan.py | sort -rn`.
2. Duel every pair of the four tests. The winner has more assertions, then the one that checks a weight sum written in a comment such as 17 against 10.
3. Seed Elo at 1000 for each, apply the duel results, and compare the order with file order.
4. Write the line PROMOTED IF, naming the top test and the planted change in `critical_path` that it must fail on.

=== unevidenced-claims-expiry
C: c138355536602925
D: Lists bullet and numbered claims in the soup-evolution review with no link or MEASURED label, and dates each for quarantine. Use this whenever a research note mixes sourced numbers with the writer's own inference.
1. Run `python3 -c "import re,datetime as d;L=[l for l in open('brain/library/research-2026-11-02/soup-evolution.md',encoding='utf-8') if re.match(r'\s*(- |\d+\. )',l)];e=[l for l in L if 'http' in l or 'MEASURED' in l];print(len(L),'claims',len(e),'with evidence',len(L)-len(e),'expire on',d.date.today()+d.timedelta(30))"`.
2. Print the unevidenced lines separately from the evidenced ones.
3. Mark the numbered plan steps in the last two sections as proposals, not claims, and subtract them from the expiry count.

=== hook-wait-ceiling
C: c138355842181381
D: Adds up the hook timeouts per matcher in the archived project settings to give the longest wait one tool call can hit. Use this whenever hooks are added to a settings file without anyone summing their timeouts.
1. Banned skill, a settings linter that lists every hook. The cage is to read the JSON only for numbers, never to print hook commands.
2. Run `python3 -c "import json;d=json.load(open('brain/_me/archive/startup_2026-11-03/project-settings.json'));[print(e,m['matcher'] or '*',sum(h.get('timeout',0) for h in m['hooks']),'s') for e,v in d['hooks'].items() for m in v]"`.
3. Report the largest ceiling per matcher and flag any hook with no timeout key.
4. Note that blocks/tests/mutate_blocks.py applies mutants to a temporary copy, so its mutants never meet these hooks.

=== handoff-timing-dials
C: c138355978581783
D: Lists the timing and status settings written in a handoff note and counts which sit at a default or change nothing. Use this whenever a handoff note describes an automated paste with fixed waits.
1. Run `grep -o -E '(-Delay [0-9]+|waits? [0-9]+ s|waits -Delay seconds|Status: [A-Z]+)' brain/handoffs/archive/2026-10-30_1305_8b63673c.md`.
2. Count the dials. The start delay, the 4 s wait, the 1 s wait, and two Status words.
3. Count dials left at default, such as the desktop link with no delay, and dials whose change leaves the pasted output unchanged.
4. List which documented requirement the note leaves unmet, namely that the clear and paste was not yet seen working live.

=== plant-token-collisions
C: c138356178182819
D: Counts all cross-plant token comparisons in a planted-import spec and compares the equal pairs with what chance gives. Use this whenever two planted changes look suspiciously alike.
1. Open tv-exec/tests/plants/order_path_imports_gt255_2026-10-29.json. It holds two plants, one for exec/brokers.py and one for exec/stepmath.py.
2. Run `python3 -c "import json;d=json.load(open('tv-exec/tests/plants/order_path_imports_gt255_2026-10-29.json'));ta=[w for x in d[0].values() for w in x.split()];tb=[w for x in d[1].values() for w in x.split()];v=len(set(ta+tb));p=len(ta)*len(tb);print(p,'comparisons',sum(x==y for x in ta for y in tb),'equal',round(p/v,1),'expected by chance at',v,'distinct tokens')"`.
3. Report the comparisons, the equal pairs, and the chance expectation.

=== market-calibration-loadout
C: c138356327023383
D: Lists what the calibration experiment loads, splits it into fetch and score needs, and names the smallest set that covers scoring. Use this whenever an experiment must run with no network.
1. Run `grep -n -E '^(import|from) |https://|\.json"|subprocess\.run' experiments/prediction_market_calibration.py`.
2. List the loads. numpy, curl through subprocess, two API addresses, markets.json and prices.json.
3. Check that at most three go together. The two endpoints duplicate each other's job, and curl conflicts with a no-network run.
4. Name the smallest set for the score mode at lines 302-303, which is numpy plus the two cached files.

=== gt30-column-evidence
C: c138356467724607
D: Tests whether the G4 math addendum holds anything for GT30, a read-only screener column, by counting rows that name a column against rows that name trading state. Use this whenever a build card cites an addendum.
1. Quote the card, "GT30 ... A blend as a read-only tv-screener column", depends on GT23.
2. Run `grep '^| MX' plans/TV_BLEND_PLAN_v3_ADDENDUM_2026-10-13_E4_math_x6_g4.md | awk '{l=tolower($0)} l~/screener|column/{a++} l~/rebalanc|turnover|pre-trade|position/{b++} END{print NR,"rows",a+0,"name screener or column",b+0,"name trading state"}'`.
3. Read the few column rows. The card still needs GT23, which the file never names, so report which rows would fail a read-only check.

=== unsettled-prompt-questions
C: c138356598669205
D: Writes five exam questions from Max's 2026-10-16 prompts and lists which the text alone cannot settle. Use this whenever a prompt log must be followed without the earlier conversation.
1. Run `awk '/^### P/{p=$2} /other instance|the download|Buildable|we good/{print p, $0}' MAX_PROMPTS_2026-10-16.md`.
2. Write five questions. Which instance is "the other instance" in P7, what "the download" is in P9, which skills are "Buildable" in P5, what P6 asks, and which P-number says to clean up.
3. Answer from the text only and score each. Only the P-number question is settled.
4. List the four unsettled ones. Format the exam files as skill-library/prompt-exam/scripts/exam.py expects, without running a model.

=== done-word-negation
C: c138356727264538
D: Tries to destroy the done-word rule that attention_residue.py inherits, by planting a negated done word in a transcript. Use this whenever a topic is marked closed because a done word sits in the same line.
1. Read the DONE pattern in skill-library/attention-residue/attention_residue.py. The parent rule is that any done word in a line closes every topic in it.
2. Run `python3 -c "import sys;sys.dont_write_bytecode=True;sys.path.insert(0,'skill-library/attention-residue');import attention_residue as a;t='login bug appears\ndeploy\nchatter\nlogin bug is not fixed yet\nlunch\ntalk\nlogin bug again\ncache\nchatter\nlogin bug\nmore\nchatter';print(a.apply(t)['summary']);print(a.apply(t.replace('not fixed yet','x'))['summary'])"`.
3. The parent fails when the first line reports closed topics that the second leaves open. Report that it did not survive.

=== share-sum-gap
C: c138356851624178
D: Sums every percentage share in a cost breakdown line and reports how far it sits from 100. Use this whenever a lessons note splits a bill into parts.
1. Surprise to name. The bill line splits cost into four shares, then adds a fifth figure, prose at 6%, that belongs to a different base.
2. Run `grep 'Most of the bill' brain/savings/2026-10-31_cost-truth.md | grep -o -E '(writes|reads|output|thinking) [0-9.]+%' | awk '{s+=$2} END{print NR,"shares sum to",s}'`.
3. Report the gap from 100, here 0.5, and say whether rounding explains it.
4. Keep the 6% out of the sum because its base is characters, not dollars.
