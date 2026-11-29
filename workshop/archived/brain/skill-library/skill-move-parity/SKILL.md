---
name: skill-move-parity
description: Before moving, renaming, trimming, folding or hiding anything in the skill library, snapshot what skill-finder and SKILL Maestro answer on a fixed probe set, make the change, and prove the answers are identical (or list exactly which probes changed) - then, if a core tool broke, revert the whole change first and fix the smallest cause second. Use this whenever Max says streamline / detox / slim / reorganize the skills, shorten descriptions, cut tokens, move, merge or rename a skill, before landing a wave of new skills, or asks "did that break Maestro?". Ships parity.py. Pairs with skill-health, skill-retire, route-audit, library-vitals and skill-maestro.
---

# skill-move-parity

On 2026-10-20 a library layout (23 skills loaded, 648 parked; reverted the same day) looked clean: skill-health 23/23,
its own selftest 7/7. It had still broken SKILL Maestro twice. The move left Maestro without `core_pin.py` beside
skill-finder (`NO_FINDER`), and shortened descriptions changed its top six for an overfitting task (`deflated-sharpe`
fell out, `heritability` came in). Both checks in place checked files, not answers. Eight probes run before and after
saw it: 8/8 identical only once the original descriptions were back.

route-audit, library-vitals and `core_pin.py probe` grade how GOOD the routing is (top-1/top-3, hit@5). This answers a
different question: did the change move ANY answer, probe by probe. A fold (skill-retire), a description trim, a
rename or a wave of new skills that should not change routing outside its own topic gets a receipt instead of a hope.

## The procedure
1. **Write probes before touching anything.** 8 to 20 tasks in Max's own words (`skill-finder/probes_real.tsv`,
   `MAX_PROMPTS_*.md`), one per line, covering the families the change touches plus a few it should NOT touch. A probe
   set written after the change tests the change's story.
2. **Snapshot every ranker that reads the library** (user-library paths; in a repo copy use its `.claude/skills`):
   ```
   python ~/.claude/skills/skill-move-parity/parity.py snapshot before_pinned.json --probes probes.txt -- python ~/.claude/skills/skill-finder/core_pin.py find {probe} --root ~/.claude/skills --top 6
   python ~/.claude/skills/skill-move-parity/parity.py snapshot before_maestro.json --probes probes.txt -- python ~/.claude/skills/skill-maestro/maestro.py score {probe} --quick --no-ledger --state <scratch>/st_before
   ```
   `core_pin.py find --root` is skill-finder plus its core pins, on the library you name. `find_skill.py` itself always
   reads `~/.claude/skills`; to point it at a copy, run it with HOME (USERPROFILE on Windows) set to a folder whose
   `.claude/skills` is that copy. Maestro gets `--no-ledger` and a throwaway `--state`, so probe runs never enter Max's
   real ledger.
3. **Control first.** Run step 2 again into other files (a fresh state folder) and `compare`. Two runs of the same code
   on the same library must compare SAME before a before/after comparison means anything. Maestro with `--quick` and
   no meaning model did: 14/14 on 2026-10-29.
4. **Make the change.**
5. **Snapshot again with the same commands (a fresh state folder) and compare:**
   ```
   python ~/.claude/skills/skill-move-parity/parity.py compare before_maestro.json after_maestro.json
   ```
   `SAME on N probes` is the receipt to quote. Any `DIFF` is a behaviour change: explain it per probe as intended (a
   new skill now answers the probe it was written for) or undo the cause. "Mostly the same" is not a grade.
6. **If a core tool stopped running (not merely ranked differently): revert the whole change, then fix the smallest
   cause.** The 2026-10-20 repair was one missing file, found only after the two library commits were reverted.
   Repairing inside a half-working restructure hides which half is broken.

## What the tool does and does not do
- Reads ranked lines from any ranker's stdout: lines that start with a rank or a score (`  1. name`, `14.25  name`,
  `0.9 name [T]`); only when no line is ranked, lines that start with a bare name. Plugin skills (`plugin:name`) stay
  whole. Keeps the top N (default 6), stores `{probe: [names]}`; `compare` exits 1 on any difference, so it can gate
  a landing.
- Ranked lines win since 2026-10-29. Maestro's sheet (v20.1.0+) prints indented lane labels (`  precise  reach ...`),
  and the first parser read them as skills: on a real sheet it returned `precise, guard, proof, craft, alien, memory`
  for every probe, so every before/after compared SAME without reading one pick. Open one snapshot before trusting a
  SAME: names that are not skills mean the snapshot is broken.
- It judges nothing about quality: a before and an after that are both wrong compare SAME. For "is the new ranking
  better", use route-audit, `core_pin.py probe` or Maestro's `eval` (its held-out prompts live on Max's PC).

```
python ~/.claude/skills/skill-move-parity/parity.py --selftest   # 7/7: both output styles, SAME, a changed second
                                                                  # place, a missing probe, --top, Maestro lane labels
                                                                  # refused, bare names when nothing is ranked
```
