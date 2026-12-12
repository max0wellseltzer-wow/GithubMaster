# Real brains, and what they suggest for this one (2026-11-05)

Asked by Max: "use real brains and similar structures to inspire changes and fascinating improvements to the brain file".
Method: name each structure a real brain (or a brain-like thing: an octopus, an ant colony, a slime mould, the immune
system) has, say what this folder already has that plays its part, then say the one change it suggests. Every change is
marked: BUILT (runs today, reads only, no rule), SEED (worth a try, not built) or RULE (needs Max's yes, so only proposed).
Nothing in `_me/charter.md` changes. The memory-science digest in `library/memory-vein/reports/memory_science.md` was read
first, so this note does not repeat its mechanisms (reconsolidation, spacing, source monitoring, Physarum tubes, jays).

## What the brain already is, in anatomy
| structure | what it does in a head | what plays its part here |
|---|---|---|
| genome | the same in every cell, copied before division | `_me/charter.md`, backed up by `snapshot.ps1`; the pulse's GENOME line |
| brainstem | breathing and heartbeat, no thought needed | `pulse.ps1` and `pulse_brief.py` at every session start |
| hippocampus | takes the day in fast, replays it at night into the cortex | the session transcripts and `handoffs/`; `sleep.py --replay` |
| cortex | slow, lasting knowledge, organized by region | `_me/`, `library/`, `ideas/` |
| sleep and glymphatic clearance | consolidation and taking out the waste | `sleep.py`: what is said twice, what points nowhere, what is never read; compost to `_archive/` |
| blood-brain barrier | lets almost nothing in unread | `Ctx.blocked` in `sleep.py` refuses `~/Private`; "read before it runs" in LP-004 |
| dopamine | a reward prediction error, written into which paths strengthen | Max's praise lines in `_lineage.md` ("brilliant work", "well done") |
| amygdala | one-shot learning of what hurt | `hotspots.py`: where mistakes and churn pile up |
| critical period | plastic for a while, then set | a seed is open for 14 days, then RIPE (pulse) |
| stigmergy (ant trails) | a path used often grows stronger, an unused one evaporates | `note_reads.json` and the 'opened' column in `ideas/INDEX.md` |

## Ten structures it does not have yet, and what each suggests

1. **The connectome (white matter).** A brain is mostly wiring. Its hubs (a few regions most paths run through), its
   islands (a region nothing projects to) and its severed tracts say more than a cell count. BUILT: `connectome.py`
   draws it for the notes here: every backticked or linked path is one synapse. First run (2026-11-05): 328 notes, 759
   synapses, hubs are `snapshot.ps1` (16), `pulse.ps1` (13) and `_lineage.md` (11); 236 islands the map does not name;
   217 projections out into the repo (`PLANS_IN_USE.md` and `DECISIONS.md` most); 213 severed synapses. Its first catch
   was real: `CONTEXT.md` pointed at a handoff that had moved to `handoffs/archive/`, fixed this session. SEED: a
   `WIRING` line in the full pulse (counts only), once Max says the full pulse may grow a line.
   Correction, same day: 213 severed was too high. 31 of them pointed under submodule folders that are empty in a cloud
   checkout, and 22 were PowerShell variables such as `$PSScriptRoot/x.ps1`, which are not paths. The script now calls
   a path under an empty submodule a projection (unchecked here) and ignores `$` names. Honest count: 149 severed,
   216 islands, and both are still cloud numbers; the PC, with the submodules present, will say less.

2. **The default mode network and REM.** A resting brain wanders, and REM loosens the usual links so far-apart memories
   meet. That is where crosses come from, and today crosses only happen when a session is told to. BUILT: `dream.py`
   picks the two seeds that share the fewest words and were never named together in `_lineage.md`, then drafts the
   cross the way `2026-10-27_how-ideas-reproduce.md` prescribes: the goal of one and the hardest limit of the other,
   never an average. It prints by default; `--write` lands a DREAM-marked seed. SEED: the nightly runs it once a week
   with `--write`, so each Monday's pulse shows one dream to bud or compost (that would be a scheduled task, so RULE).

3. **Myelination.** A path used often gets insulated and fires faster; the cost of a thought falls with use. Here the
   most-opened notes (`2026-10-31_open-tasks.md` opened 51 times, `usage-atlas` 27) are still read in full each time.
   SEED: `sleep.py` proposes a two-line "myelin" summary at the top of any note opened more than 20 times in 30 days,
   so a session can stop after two lines. Max approves each summary, so the note's own words are not overwritten.

4. **Synaptic tag and capture.** A weak memory survives if a strong event happens nearby in time: the strong event's
   proteins are captured by the tagged weak synapse. Here, a handoff or seed written within an hour of a praise line
   in `_lineage.md` is the one most worth keeping, and nothing marks it. SEED: sleep's DORMANT list spares (and says
   why it spares) any seed whose mtime is within 2 hours of a lineage line with a reward word.

5. **Pattern separation and pattern completion (dentate gyrus and CA3).** Two similar episodes are stored apart so
   they do not blur; a partial cue recalls the whole. `ask.py` already completes (a few rare words find the passage).
   Separation is sleep's NEAR 0.6 threshold, which merges. SEED: when two seeds are near-duplicates, sleep asks
   "same, or two cases that must stay apart?" and a Max "apart" in `settled.tsv` keeps them from being asked again.

6. **Lateral inhibition.** A firing neuron quiets its neighbours, so the winner stands out. `ask.py` returns up to
   two passages per file, which can be the same passage twice (its windows overlap by half). SEED: drop a hit whose
   lines overlap a better hit by more than half. One `if` in `search()`.

7. **Working memory of about four chunks.** The prefrontal cortex holds a few items; more and the first fall out.
   `CONTEXT.md` is "now and next" and is 20 dated bullets. SEED: the full pulse prints `CONTEXT  N bullets, newest
   YYYY-MM-DD` and nothing else; whether to cap it is Max's (RULE).

8. **Homeostatic plasticity (synaptic scaling).** When everything strengthens, every synapse is scaled down so the
   pattern, not the volume, carries the meaning. The L1 size is already printed by sleep each night (`roots.tsv`
   l1_bytes: 30967 then 31953 in one day). SEED: sleep prints the day-over-day growth and the oldest unchanged
   lines in L1, as candidates to move down to L2. No move without a yes.

9. **The octopus.** Two thirds of its neurons are in its arms, and each arm solves local problems; the central brain
   sets goals and reads results. Here the project CLAUDE.md copies in `_me/projects/` are the arms, and the connectome
   shows every one of them is an island: nothing in the brain points at them. SEED: `_me/autotrade.md` gets one line
   per arm (name and what it owns), so the central brain can find each arm. That is a map line, not a rule.

10. **Quorum sensing (bees and bacteria).** A swarm commits to a site only when enough scouts dance for it; one loud
    scout cannot decide. The brain's `settled.tsv` already stops one "no" from being re-asked. SEED: a promotion from
    seed to rule needs the same fact in two sessions' transcripts (sleep's "said twice" list is that count), so no
    single session can write a rule from one conversation. This is close to what Max does by hand already.

## Round 2 (same day; Max: "keep going with the next most transcendental and experimentally satisfying")

11. **The functional connectome, and structure-function coupling.** A head is mapped twice: by its axons (diffusion
    imaging) and by what lights up together (functional imaging). The two maps disagree most in the higher regions and
    least in the sensory ones (Preti and Van De Ville, Nature Communications 2019; Gu et al. 2021 find coupling
    strongest in visual and subcortical areas). BUILT: `coactivation.py` reads the session transcripts the way sleep
    `--replay` does and counts, per pair of brain notes, how many sessions opened or edited both (the Hebbian weight:
    fire together, wire together). It writes `_sleep/coactivation.tsv` and `_sleep/activation.tsv` with `--write`.
    `connectome.py` then reports UNWIRED (pairs that fire together in 2+ sessions with no synapse either way: a link the
    map could grow), SILENT (a synapse between two notes sessions open, but never in one sitting) and each note's
    decoupling, 1 minus the Jaccard overlap of its structural and functional neighbours. The prediction from the
    papers, testable on Max's PC: `CLAUDE.md` and `CONTEXT.md` will be the most decoupled, and `_me/projects/*` the most
    coupled. Not run here: the transcripts live on the PC. Selftests pass on synthetic transcripts.

12. **The map you can look at.** BUILT: `connectome.py --html` writes one self-contained page (no network, no library):
    grey links are paths written in notes, orange links are sessions that opened both notes, size is how many notes
    point at it, click a note for its afferents and efferents. First render: 211 notes, 400 links. It is in
    `_sleep/connectome.html`; open it in a browser from the PC.

13. **Diffuse projections (neuromodulators).** Dopamine and serotonin neurons do not target one cell; they spray a
    region. The connectome's first run called every `_me/projects/*-CLAUDE.md` an island, but `_me/autotrade.md` names
    them all at once as `_me/projects/<name>-CLAUDE.md`. BUILT: a pattern with `<name>` or `*` is now one diffuse edge
    per match. Islands fell from 236 to 216; the arms were never islands. The first count was wrong and this note says so.

14. **Lateral inhibition.** BUILT in `ask.py`: a passage that overlaps a better one from the same file is silenced, so
    one hit is not shown twice (its windows overlap by half). One `if`, plus a selftest.

15. **Sleep-time compute (Letta, 2025) and the Google "sleep" framework (2026).** Agents that do their thinking before
    the question arrives cut the cost per answer by about 2.5x when the questions are predictable. The brain's questions
    are predictable: the pulse, the open handoff's next step, the ripe seeds. SEED: the nightly runs `connectome.py`,
    `dream.py` and (on the PC) `coactivation.py --write` after sleep, so the morning pulse can print a WIRING line from
    files already there. Printing it is a line in the full pulse (not `-Brief`), so it is Max's call either way.

16. **Engrams prepared before learning (Inokuchi, Nature Communications 2025).** About half the cells that later hold a
    new memory were already active together in sleep before the experience. The brain can do the same: a dream drafted
    tonight is the pre-formed ensemble a tomorrow's session lands in. That is what `dream.py --write` is for; whether
    it runs unasked is seed 15.

17. **Two replay substates (Oliva lab, Nature 2025).** Recent memories replay in one pupil state and old ones in another,
    so the new does not overwrite the old. SEED: sleep alternates `--replay --days 7` nightly and the full replay weekly,
    and the REVIEW says which state it was in. A schedule, so RULE.

18. **Engrams shape sleep, not only the reverse (BAAI and Tsinghua, Science 2026).** Silencing the day's engram cells
    removed the sleep fragmentation they caused. Here: a day with many new seeds should give sleep more to do, and the
    `roots.tsv` row already records items per sleep. SEED: a one-line check in sleep's REVIEW: seeds born since the last
    sleep versus items raised, so a sleep that raised nothing after a busy day is itself a finding.

19. **Rhythms and avalanches (criticality).** The charter asks for room for rhythms and electricity. A cortex's activity
    comes in avalanches whose sizes follow a power law with exponent about 1.5 (Beggs and Plenz 2003), the sign of a
    system poised between order and noise. BUILT: `rhythm.py` reads every commit that touched `brain/` and prints an
    ASCII trace of activity by hour and weekday, the bursts, the longest silence, and a maximum-likelihood fit of
    commit sizes above the median: power law against exponential. First run on the full history (333 commits, 9 days):
    peak hour 13h, peak day Monday, median gap between commits 5 minutes, biggest burst 102 commits in one day
    (2026-11-02, the library harvest), longest silence 18 hours, and the tail is heavy: power law wins by a
    log-likelihood gap of 352, alpha 1.53. That the exponent lands on the cortex's 1.5 is a coincidence to enjoy, not a
    result: the sizes here are lines changed, and the biggest are text harvests, not thoughts. SEED: run it monthly and
    keep the alpha in a tsv; a drift toward exponential would mean the brain has settled into changes of one typical
    size, which is what a filing cabinet does.

## Round 3 (Max: "keep going with the next most fascinating seeds")

20. **Pattern completion (CA3).** A few cue cells re-ignite the whole memory through recurrent synapses; the known danger
    is over-completion, where one hub lights everything. BUILT: `recall.py` takes the passages `ask.py` hits as the cue
    and spreads that activation two hops along the connectome (paths between notes, and notes sessions open together),
    each hop divided by the square root of the sender's degree so a hub cannot flood the field. It prints what the words
    never reached and which note carried the activation. First run, cue "how does a seed reproduce": the words hit
    CONTEXT.md and the two reproduction seeds; the recall surfaced the slop-mining run's PACKET.md (via the slop-mining
    README) and `_decisions.md`, neither of which contains the cue words. Whether that is recall or noise is the
    experiment: ask it ten questions, grade the recalled notes by hand, and keep it if more than half are worth opening.

21. **Myelin, measured (seed 3 built).** BUILT: `myelin.py` prices each note's conduction cost as its tokens times its
    opens in 30 days (`note_reads.json`) and prints what a two-line sheath at its top would save, with a draft sheath
    (title plus first plain sentence) for each. First run: 22 notes qualify, upper bound 1.2 million tokens saved,
    led by `2026-10-29_token-cuts.md` (114 opens, 3,907 tokens) and `2026-10-31_open-tasks.md` (51 opens, 8,068
    tokens). Upper bound because an open is any tool call naming the note. Scripts are excluded: a session that
    edits one needs all of it. The sheath goes into a note only with Max's yes, so this prints and writes nothing.

22. **Synaptic tag and capture, measured (seed 4 built).** BUILT: `capture.py` reads when each `_lineage.md` line was
    committed, keeps the praise lines ("brilliant", "love", "well done", "wonderful", "great"), and lists every seed or
    handoff born within two hours of one. First run on the full history: 6 praise lines, 138 seeds and handoffs born,
    10 born within two hours of praise, 123 with no praise within a day. The two praise moments of 2026-10-27 captured
    the two reproduction seeds; the handoff praise of 2026-10-28 captured the first three handoffs and the nineteen-ways
    prompt; the 2026-11-02 run wrote 20 notes in one evening and none was tagged. The untagged list is where compost
    should look first, or where `_lineage.md` owes a line. Caveat: a lineage line's time is its commit time, so praise
    committed in a batch shares one moment.

## What was built this session, and the receipts
- `brain/recall.py`, `brain/myelin.py`, `brain/capture.py` (selftests pass; first runs quoted in items 20 to 22).
- `brain/rhythm.py` (selftest passes; first run quoted in item 19).
- `brain/connectome.py` (selftest passes; runs quoted above; `--tsv` every synapse, `--html` the map page).
- `brain/coactivation.py` (selftest passes on synthetic transcripts; waits for a run on the PC).
- `brain/dream.py` (selftest passes; `--seed 7` crossed how-ideas-reproduce with next-five-solo-jobs; nothing written).
- `brain/ask.py`: lateral inhibition and a selftest (passes).
- `brain/_sleep/connectome.html`: the first render, 211 notes, 400 links.
- `brain/CONTEXT.md`: one severed path repaired (the 2026-11-02 handoff is in `handoffs/archive/`).
- This seed, lines in `_lineage.md`, and the map line in `brain/CLAUDE.md`.

Sources for round 2: Preti and Van De Ville 2019 (https://www.nature.com/articles/s41467-019-12765-7); Gu et al. 2021
(https://www.nature.com/articles/s41467-021-25184-4); Letta sleep-time compute (https://www.alphaxiv.org/overview/2504.13171);
Google sleep framework (https://research.google/blog/the-sleep-framework-a-new-way-for-llms-to-retain-knowledge-in-continual-learning/);
Inokuchi 2025 (https://ideas.repec.org/a/nat/natcom/v16y2025i1d10.1038_s41467-025-58860-w.html); Oliva 2025
(https://ideas.repec.org/a/nat/nature/v637y2025i8048d10.1038_s41586-024-08340-w.html); Tsinghua 2026
(https://www.tsinghua.edu.cn/en/info/1245/14951.htm). The press summaries were read, not every paper.

## What is not claimed
Biology is an analogy. None of this shows that a note folder benefits from a connectome or a dream; the connectome's
first run found one broken path, which is one data point. The ten seeds are ranked by how cheap they are to try, not by
how true the analogy is.
