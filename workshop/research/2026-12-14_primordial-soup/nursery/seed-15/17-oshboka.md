<!-- rank 17; operator polyploidy (L2); generation 1; parents: preset:cross-small-proven x piece:assay.order x skill:entropy-meter; roots: piece:assay.order, preset:cross-small-proven, skill:entropy-meter; fitness 0.3058 = novelty 0.533 x heredity 0.486 x (0.6 + density 0.427) x (1 + outcross 0.15) -->
# proven
PRESET cross-small-proven (a contest entry: follow these steps exactly)
Install the assay.order hook (assay_order.py): reruns changed tests in reverse order after a green run.
## The tool (ships with this skill)
1. Fewer turns: batch independent reads and commands into one message.
python <GithubMaster>/loadout/checks/assay/assay.order/install.py <repo>
`entropy_meter.py` - pure stdlib, deterministic, selftest 6/6:
2. Wide reading goes to a subagent (haiku) that returns a summary, not the files.
Copies assay_order.py and hookkit.py to <repo>/.claude/hooks/ and wires it to Stop. Never blocks the session.
entropy([50, 30, 20])            # Shannon bits
3. A cut output names a file: grep it, do not rerun.
Its selftest is the proof: python -S -B assay_order.py --selftest. Safe to run again.
normalized_entropy([50, 30, 20]) # 0..1 (1 = perfectly uniform)
4. Task changes: /clear. The state packet brings the work back.
diagnose(counts)                 # -> {entropy_bits, normalized, buckets, state}
5. End: three lines (RESULT / FILES / OPEN).
python entropy_meter.py --selftest
- **entropy** is in bits; **normalized_entropy** scales to 0..1 by the max for that many buckets, so you can compare distributions with different bucket counts.
- **diagnose** labels the distribution `concentrated`, `structured`, or `heat-death` by thresholds you can tune.
