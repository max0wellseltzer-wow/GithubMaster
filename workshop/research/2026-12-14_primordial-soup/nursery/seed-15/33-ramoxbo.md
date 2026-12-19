<!-- rank 33; operator polyploidy (L2); generation 1; parents: preset:spark-noether x piece:claims.answers x deck:lace/supervisor.py; roots: deck:lace/supervisor.py, piece:claims.answers, preset:spark-noether; fitness 0.2644 = novelty 0.488 x heredity 0.451 x (0.6 + density 0.445) x (1 + outcross 0.15) -->
# spams
PRESET spark-noether (rules are conserved quantities)
Install the answer check (claims_answers.py): a question the owner asked this turn is not left unanswered.
"""supervisor: a session that hits the same failure again and again without touching a new file is told to stop.
1. Rules are invariants: a rule holds for every change, past ones too.
python <GithubMaster>/loadout/checks/claims/claims.answers/install.py <repo>
What it removes: the loop of retries a model falls into (run, same error, small tweak, run, same error...), each one a
2. Turn 1: copy every rule and every planned item VERBATIM into $TMPDIR/RULES.md, outside the repo (numbered, one line each). Before each change and after any compaction, read RULES.md first; never trust memory of it.
python install.py --selftest
full turn. After `max_repeats` (default 3) of one error fingerprint with no new file edited since its first time, the
3. A message that changes a rule: edit RULES.md, then sweep EVERY earlier change for the old form and fix it (grep, one batch) before the new item.
Copies claims_answers.py and kits/hookkit.py to .claude/hooks/ and adds it as a Stop hook. Questions sent while
model is told the approach is not working and Max gets a one-line note that the session is looping.
4. Batch independent calls in one reply. Read line ranges, not whole files. No recap.
the session worked count too. One process per stop; no tokens unless it blocks, and then once. Stacks on
Source: Erlang/OTP supervisors, "let it crash" with restart intensity: a child that crashes more than MaxR times in
5. Newest correction wins. End: RESULT / FILES / OPEN.
anything. Safe to run again.
MaxT seconds is not restarted again; the failure is escalated
(https://www.erlang.org/doc/system/sup_princ.md). Here the escalation is to a step back, or to Max.
Escape: editing a file not edited before resets the count (it is a new approach); the text is advice, nothing is
