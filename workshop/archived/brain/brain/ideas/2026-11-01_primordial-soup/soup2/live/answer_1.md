=== forge-yield-vs-source-sentences
C: c132923268174289
D: Use this whenever forge.py's made skills must be traced back to the sentences of LEARNING_LIMITS_2026-10-22.md, to see which source sentences yielded no skill and which made skills cite no source.
1. Number each table row and bullet of `skill-library/skill-maestro/references/LEARNING_LIMITS_2026-10-22.md` as one source sentence.
2. Run `python -c "import json,os;m=json.load(open('brain/ideas/2026-11-01_protocol-skills/made.json'));p=[n for n in m if os.path.exists('skill-library/%s/SKILL.md'%n)];q=[n for n in p if 'LEARNING_LIMITS' in open('skill-library/%s/SKILL.md'%n,encoding='utf8',errors='replace').read()];print(len(m),len(p),len(q))"` to print skills made, skills on disk, and skills citing this file.
3. Grep each sentence's key number in the made SKILL.md files and list sentences with no hit.
4. Report made skills with no source sentence as unsourced.

=== arms-empty-slot-queue
C: c132923379068281
D: Use this whenever arms.json is about to be bred from and you need to see which arm lists are empty or thin, so the owed work is queued before any breeding.
1. Run `python -c "import json;d=json.load(open('brain/ideas/2026-11-01_ladder/breed/arms.json'));[print(k,len(v),sum(len(s.split()) for s in v)) for k,v in d.items()]"` to print each arm with its step count and word count.
2. Today control has 0 steps while the three playoff arms have 6, 7 and 7, so no playoff arm has a control to be compared with.
3. For each empty arm, name its owed operations in order, starting with read, then check, then test.
4. Print the empty arm as the single top next action, then thin arms by word count.

=== thintail-other-side-ledger
C: c13292364562617
D: Use this whenever a thin-market result like experiments/thintail_score.py is read as an edge and you must name who pays each price and what record shows that party was forced to act.
1. Run `grep -n "half_spread\|net_after_spread\|tradable\|base_rate_yes" experiments/thintail_score.py` to list each field that prices a party on the other side.
2. For each field, name the counterparty, for example the quoting side for the half-spread.
3. Write "forced shown" only if a saved row shows that party had to act, otherwise "price only"; the script reads price history, not fills.
4. Run `grep -i "market-fire" AGENT_WAVES.md | wc -l` and report the count as whether the wave file asks this question at all.

=== waiting-on-max-attempt-split
C: c132923748001447
D: Use this whenever BUILD_LOG_2026-10-07_opus-2.md ends with items waiting on Max and you need to know which were handed back without trying a still-possible version.
1. Run `sed -n '/^## Waiting on Max/,$p' BUILD_LOG_2026-10-07_opus-2.md | grep '^- '` to list the handed-back items (8 today).
2. For each, search the log body above it for an attempt and mark ATTEMPTED or UNATTEMPTED.
3. For each unattempted item, name a version that needs no one, for example saving a first slice of Kraken data now, since the log says only a rolling year of funding history is kept.
4. Report the count of UNATTEMPTED items.

=== read-log-defects-decoded-first
C: c13292384676047
D: Use this whenever plans/REQUIRED_CONTEXT_READ_session.md is cited as proof of a full read and you want its recorded defects decoded to a cause before any pass is counted.
1. Run `grep -o "VERIFIED [^;|]*" plans/REQUIRED_CONTEXT_READ_session.md` to list the defect notes in the log.
2. Decode each cause by naming the file and line it points at, such as plant.py:43-45, and what that line does wrong.
3. Run `grep -o "VERIFIED [^;|]*" plans/REQUIRED_CONTEXT_READ_session.md | grep -v "[a-z_.]*\.py:[0-9]" | wc -l` to count notes with no file and line.
4. Report that count as undecoded before mentioning any chunk read.

=== librarian-name-synonym-count
C: c132923928919569
D: Use this whenever librarian/find.py is edited or documented and you need to know whether one thing carries several names in it, since the file keeps no synonym list.
1. Run `grep -o -i "\bdocs\?\b\|\bskills\?\b\|\bentry\b\|\bhits\?\b" .claude/skills/librarian/find.py | tr A-Z a-z | sort | uniq -c | sort -rn` to count the names near the skill record (docs 23, skill 15, hits 13, entry 1 today).
2. Run `grep -i "synonym" .claude/skills/librarian/find.py | wc -l` to confirm no list exists.
3. Write the one-line synonym list, marking docs and entry as the record and hits as the match.

=== unverified-elo-order
C: c132924044458981
D: Use this whenever tv-desk/UNVERIFIED.md has more open lines than can be resolved at once and you need the order that survives pairwise duels instead of file order.
1. Run `grep -o "^- [A-Z]*" tv-desk/UNVERIFIED.md | sort | uniq -c | sort -rn` to count lines by tag.
2. Duel every pair of lines on one question, which line if wrong would change more results, starting each at 1000 with K 32.
3. Report where the Elo order differs from file order.
4. Write a PROMOTED IF line for the top item, naming the check that would resolve it.

=== docstring-asks-vs-sibling-file
C: c132924292392151
D: Use this whenever a test file's docstring lists numbered asks and you need to know which have tests and whether a named sibling file shows any of them done.
1. Run `grep "^def test_" tv-forge/tests/test_proposal_door_repairs.py | awk '/new_evidence/{a++} /scoring_failure|unscored/{b++} /never_traded/{c++} END{print "item9",a+0,"item10",b+0,"item11",c+0}'` to count tests per item.
2. List the asks in the first ten lines, items 9, 10 and 11, as the user's words.
3. Read `receipts/2026-10-11_build-advanced-stock-screener/tour/typo.toml`, which holds one where rule, and check whether it shows any item done.
4. List the asks it leaves unanswered.

=== decisions-table-recount
C: c132924382935855
D: Use this whenever brain/ideas/2026-11-02_idea-decisions.md is quoted for its decision counts and you need to know the table still adds up to what decide2.py printed.
1. Run `grep -o '| \(CARD\|HOLD\|LATER\|REPORT\|🛑 DROP\)' brain/ideas/2026-11-02_idea-decisions.md | sort | uniq -c` to recount the rows by decision.
2. Compare with the Counts line at line 8 of that file (CARD 11, REPORT 19, HOLD 101, LATER 440, DROP 162, total 733).
3. The script reads merged.json and merged2.json from a Windows scratchpad path, so rerunning it as written finds nothing; the copies sit in the archive data folder next to the script.
4. Report empty, stale or mismatched.

=== short-ledger-series-gap
C: c132924467805719
D: Use this whenever the eight-step law finder is pointed at shared/drift.chain.jsonl and you must report none quickly and name which sibling ledgers are too short to hold a series.
1. Run `wc -l shared/*.chain.jsonl | sort -n | awk '$1<8'` to list ledgers too short for restrict, difference, detrend and reindex.
2. Report "none" for drift.chain.jsonl, which has 0 rows.
3. Run `ls -l --time-style=long-iso shared/drift.chain.jsonl` and report its date as the last time anything touched it.
4. Check any ledger over 8 rows for a numeric field before spending steps.

=== agent-desc-line-traced-prompt
C: c132924552123587
D: Use this whenever you must write a paste-ready next prompt from the Agent tool description at brain/_me/mods/max-buttons/trim/desc/Agent.txt and mark each sentence by the line it came from.
1. Run `grep -n -o "^[^.]*\." brain/_me/mods/max-buttons/trim/desc/Agent.txt | cut -c1-80` to list the first sentence of each line with its number.
2. Draft the prompt from those sentences only, quoting the line number after each.
3. Mark UNTRACED on any prompt sentence with no quoted line.
4. The prompt goes to an agent with no context, so state only what the file established.

=== closed-status-vs-open-asks
C: c132924644919520
D: Use this whenever a handoff header says CLOSED and you must check its ask list agrees, since a finder ranking on the status line misses open, declined and uncommitted items.
1. Run `sed -n '/^## Max.s asks/,/^## Current/p' brain/handoffs/archive/2026-10-28_0047_2f93a15a.md | grep -o 'DONE\|OPEN\|DECLINED' | sort | uniq -c` to tally the asks.
2. Compare with the Status line, which says CLOSED.
3. Count the blind spots a status-line finder cannot surface, which are the OPEN ask, the DECLINED ask and the files listed as uncommitted.
4. Write each as a one-line skill brief, or report zero.
