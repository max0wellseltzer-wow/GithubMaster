# The genome: the spirit of the 2026-10-11 screener session, as seven genes

Born from seven turns in which Max asked for magnificent screener code, then "three ways", then a hybrid with
restrictions restricted, then a skill of the whole. Each gene names the receipt that earned it (commits in
tv-screener unless noted). A gene without a receipt would be decoration; none is.

1. **ANSWER THE LITERAL QUESTION, ON REAL DATA.** Max asked "5 saved layouts A-E: which order by most gain in volume?"
   The work is not done until that question has a number on real stocks: D 2.35x > B 1.37x > C 1.12x > A 1.04x >
   E 0.88x on 12,115 stocks in 26 s (8e28df0). Tests prove the code; only real data proves the answer.
2. **RUN IT SEVERAL WAYS THAT PULL APART.** "Fascinating", "specific" and "strategic" produced three different tools
   (explain, --ask/centroid, replay) and three different answers to the same question: today's order, the order by
   median, and the order of what actually FOLLOWED (D > C > A > B > E). The disagreement was the insight.
3. **RESTRICTIONS ARE EARNED, AND THEY EXPIRE.** A bar may exist only if it points at a measured event; a bar that
   catches nothing on its next use is dropped (HYBRID_DOUBT_2026-10-11.md, root e4b392e).
4. **EVERY CHECK GOES RED FIRST, FOR THE RIGHT REASON.** 31 planted bugs across the session, every one killed; two
   survivors exposed real test gaps. One red proof was thrown out because it failed for the wrong reason (a stash
   removed the feature, not the fix) and was redone properly (c838291).
5. **THE ORACLE SHARES NO CODE.** The raw-file oracle caught the `python -m` double-import bug that every in-process
   test missed (13 of 200 verdicts wrong). Replay and run had agreed with each other while both were blind to the same
   pre-tail history (a survivor until a direct test).
6. **REAL DATA FINDS WHAT TESTS CANNOT, SO DOUBT THE MAGNITUDE.** An "average" volume gain of 2.4x a week was
   impossible, so the statistic was wrong (log2, not a mean of ratios). Coinbase candles were not the trade tape
   (303 of 716 equal) - a definition seam, documented, never mixed silently (e951471).
7. **NAME THE VERDICT, THEN SHARE THE WORK.** Every ranking ends TRUSTED or FRAGILE with reasons; every landing goes
   through the pen, a green full check and a push; a peer's red head is reported to the peer, never papered over.

8. **THE SKILL EVOLVES WITH THE RUN (added 2026-10-11, second stretch).** A living prompt's passes teach things its first
   draft could not know: the pass-2 rerun added bar NEVER A SET'S OWN PLOTS (found by running LP-001.4); the pass-1 rerun added
   the per-row GATE and then the realisation that Max's real saved screens needed the same engine. When a pass teaches
   something, the prompt file gets a new version AND the lesson goes where the next prompt will find it (scars ledger,
   doubt-mind, this genome). A pass that taught nothing is reported as such, and its bars start to expire.
9. **RE-EXECUTE, DON'T RE-DESCRIBE.** Running a prompt again on the current code (not re-reading its old answer) is what found
   six defects the first pass left: the empty default p, the crashing --doubt, the facts-vs-plots language split. A queue of
   prompts "in strict order" is a queue of fresh executions.

Adjacent progress the genome also carries (from the same day, other sessions): the latest-values table and
`fast refresh --where` (liquid-first builds), the feeds pollers that follow each server's own refresh hint, and the
"restrict the restrictions" short form (living-prompt, merged from hybrid-protocol). A living prompt may draw on them as parents.
