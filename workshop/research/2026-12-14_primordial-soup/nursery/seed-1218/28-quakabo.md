<!-- rank 28; operator polyploidy (L2); generation 1; parents: piece:claims.answers x piece:sweep.pycache x skill:resonance; roots: piece:claims.answers, piece:sweep.pycache, skill:resonance; fitness 0.2916 = novelty 0.55 x heredity 0.419 x (0.6 + density 0.5) x (1 + outcross 0.15) -->
# resonanance
Install the answer check (claims_answers.py): a question the owner asked this turn is not left unanswered.
Install the pycache sweep (sweep_pycache.py): after a command runs Python, the __pycache__ it left is removed.
## The tool (ships with this skill)
python <GithubMaster>/loadout/checks/claims/claims.answers/install.py <repo>
python <GithubMaster>/loadout/checks/sweep/sweep.pycache/install.py <repo>
`resonance.py` - pure stdlib, deterministic, selftest 6/6:
python install.py --selftest
python install.py --selftest
r = dominant_period(series)   # -> {period, strength, has_rhythm, n}
Copies claims_answers.py and kits/hookkit.py to .claude/hooks/ and adds it as a Stop hook. Questions sent while
Copies sweep_pycache.py and kits/hookkit.py to .claude/hooks/ and adds it as a PostToolUse hook on Bash. Only
python resonance.py --selftest   # recovers a period-12 wave and a noisy period-7 wave; noise -> no rhythm
the session worked count too. One process per stop; no tokens unless it blocks, and then once. Stacks on
folders holding nothing but .pyc files go; virtual environments and .git are never walked. Says nothing. Stacks
- **period** is the lag at which the pattern repeats; **strength** is the autocorrelation at that lag; **has_rhythm** is True when the strength clears a floor (so pure noise reports no rhythm).
anything. Safe to run again.
on anything. Safe to run again.
## Next high / low (merged from next-extreme)
A tide table forecasts the next high and low water from the rhythm, not a model of the ocean. Same for any roughly-periodic series: find the peaks, measure their spacing, project the next crest and trough.
next_extremes(series)   # -> {period, last_peak, next_peak, next_trough, n_peaks}
