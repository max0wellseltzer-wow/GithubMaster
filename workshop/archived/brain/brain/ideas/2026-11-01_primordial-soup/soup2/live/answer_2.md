=== digest-verdicts-without-evidence
C: c134641498664767
D: Use this whenever a lean-study digest verdict is about to justify a new startup rule. It counts USE verdicts whose EVIDENCE line says none, so those stay proposals.
1. Run `awk '/^EVIDENCE: none/{e=1} /^USE:/{u=$2; sub(/[;.,]$/,"",u); t[u]++; if(e)n[u]++; e=0} END{for(k in t)print k, t[k], n[k]+0}' brain/library/lean-study/digests/d16.md` to print each verdict, its total and its no-evidence count.
2. For each verdict resting on EVIDENCE none, note the item id; it is a judgment, not a measured finding.
3. Report only. Any rule change that leans on those verdicts is written as a proposal marked unsupported.

=== repair-dates-in-components
C: c134641626094255
D: Use this whenever CLAUDE_COMPONENTS.md is cited as the record of what was repaired. It lists each fix line and flags the ones carrying no date of their own.
1. Run `grep -n -i -E 'fixed|was split|new 2026|none existed|delete them' CLAUDE_COMPONENTS.md | awk '{print ($0 ~ /2026-/ ? "DATED" : "UNDATED"), substr($0,1,60)}'`.
2. Quote each UNDATED line and say what was broken, when, and why, or write "not stated".
3. Count the not-stated ones against the total and report the ratio. Edit nothing.

=== prereg-facts-with-no-expiry
C: c134641714814935
D: Use this whenever the prediction-market pre-registration is reused for a later run. It lists each statement assumed to stay true and asks what observation would end it.
1. Run `grep -n -i -E 'currently|as of|today|honest prior|most replicated|later run' plans/PREREG_prediction_market_calibration_2026-10-12.md | cut -c1-90`.
2. For the fee line (currently 0% maker/taker) and the prior drawn from 3 equity looks, name the window it covers.
3. Write the one observation at harvest that would end each assumption, or "none stated".

=== absent-answer-clauses
C: c134641805841237
D: Use this whenever a rule file tells a session to look something up. It finds lookup rules that never say what to do when nothing is found, the class of the NO_DATA scored as 0 error.
1. Run `grep -n -i -E 'look for|compare|if |unless|disagrees' brain/_archive/2026-10-31_1233_global-CLAUDE.md | cut -c1-90`.
2. For each hit, read the line and write what happens when the lookup returns nothing.
3. Mark rules with no stated empty case. Report them, never rewrite them.

=== own-lines-versus-generated
C: c134641904600797
D: Use this whenever a project CLAUDE.md is summarised for routing. It splits author-written lines from generated ones, so the summary is built from what the author actually wrote.
1. Run `awk '/shared:begin/{s=1} {if(s)g++; else a++} /shared:end/{s=0} END{print "own",a,"generated",g}' brain/_me/projects/tv-lab-CLAUDE.md`.
2. Write "Reasons from X through Y while treating Z as failure modes" using the generated block for Y and Z.
3. Compare with "Experiments on how well Claude decides. Paper only." and say whether both route to the same use.
4. State the one removal, the generated block or the title line, that changes routing least.

=== open-threads-by-content-id
C: c134641987033653
D: Use this whenever a handoff checklist is closed and unfinished rows must be carried forward. It gives each open row an ID from its own words and counts rows that share one.
1. Run `python -c "import re,hashlib as H;r=[re.sub(r'\W','',' '.join(re.sub(r'^\d+\. \[ \] ','',l).lower().split()[:6])) for l in open('brain/ideas/2026-11-01_remaining.md',encoding='utf-8') if re.match(r'\d+\. \[ \]',l)];i=[H.sha1(x.encode()).hexdigest()[:8] for x in r];print(len(i),'open',len(set(i)),'distinct',i[:3])"`.
2. Report open rows against distinct IDs; the gap is duplicates.
3. For each open row, check the line for a RESULT clause saying it was dropped.

=== assumed-bytes-over-budget
C: c134642209783186
D: Use this whenever a work-plan JSON carries a byte budget. It sums the assumed context bytes per item against the budget and counts items forced to wait on others.
1. Run `python -c "import json;d=json.load(open('fleet/work/dreamy_rubin_remaining.json'));i=d['items'];print(sum(x['context_bytes'] for x in i),'of',d['budget_bytes'],'bytes;',sum(1 for x in i if x['needs']),'of',len(i),'wait')"`.
2. The note says the bytes are ASSUMED, so call the ratio an estimate, not a measurement.
3. Price luck in picking the best of 20 items with `python skill-library/dsr-after-trials/scripts/dsr.py 0.1 1000 20 0.001` and report its expected best Sharpe from luck.

=== failure-lines-without-fix
C: c134642302800489
D: Use this whenever the equation catalogue is used as a record of failures. It counts lines that say failed or false and how many have a correction within three lines.
1. Run `awk '/failed|false/{f=NR;n++} /correct|rewritten|recorded as/{if(f&&NR-f<=3)c++} END{print n, c+0}' research/slopog_uploads_2026-10-29/THE_EQUATION_CATALOGUE_6.md`.
2. Open the failure lines with no nearby correction.
3. For each, look in brain/_archive/2026-10-31_1233_global-CLAUDE.md for a rule that would stop it, and list the ones with none.

=== merge-needs-a-shared-term
C: c13464249579992
D: Use this whenever two files are proposed as one unit. It removes each in turn by counting the other's key terms inside it, and merges only if both fail alone.
1. Run `grep -c -i -E 'massive|snapshot|ticker' brain/ideas/2026-11-01_payback-audit.md; grep -c -i -E 'payback|hook|cost_truth|audit' plans/data_sources/docs/massive/03_all-tickers-full-market-snapshot-endpoint.txt`.
2. Open any matching line. A hit that is only a passing mention means that file reads fine without the other; report no merged unit.
3. Run `head -2 plans/data_sources/docs/massive/03_all-tickers-full-market-snapshot-endpoint.txt` and note the retrieval date.

=== winner-gate-refusal
C: c134642581356128
D: Use this whenever a ban on a winning trait is proposed from a script. It counts winners recorded in the file, refuses under three, and lists the filters every kept row shares.
1. Run `grep -c -i -E 'winner|best|survivor' brain/library/lean-study/pipeline/lean_extract.py; grep -c 'continue' brain/library/lean-study/pipeline/lean_extract.py`.
2. A winner count under 3 means refuse to name a ban candidate.
3. Run `grep -n 'continue' brain/library/lean-study/pipeline/lean_extract.py | cut -c1-110` and list the filters that every kept row passed.

=== chain-break-lab-in-memory
C: c134642665656640
D: Use this whenever a hash-chained playbook is trusted. It applies three breaks in memory and reports which a link check misses and a rehash catches.
1. Run `python -c "import json,hashlib as H;L=[json.loads(l) for l in open('shared/playbooks/monthly-honesty-cycle.chain.jsonl')];h=lambda r:H.sha256(json.dumps({k:v for k,v in r.items() if k!='hash'},sort_keys=True,separators=(',',':')).encode()).hexdigest();L[2]['body']['intent']='x';print('edit caught by rehash',h(L[2])!=L[2]['hash'],'by prev link',L[3]['prev']!=L[2]['hash']);print('drop caught',L[3]['prev']!=L[1]['hash'],'swap caught',L[2]['prev']!=L[0]['hash'])"`.
2. Write nothing to disk.
3. Report any break only rehash catches.

=== verifier-check-ledger
C: c134642751639923
D: Use this whenever verify_questions.py survivors are trusted. It tabulates each check against the reject reasons in code and marks checks without a proof or with dead code.
1. Run `grep -c 'why.append' brain/library/ablation/verify_questions.py; grep -n -A1 'for part in' brain/library/ablation/verify_questions.py`.
2. Build a table with one row per docstring check numbered 1 to 4: how it was chosen, what counts as done, what proof shows it.
3. Mark blank cells, including any loop that does nothing.
