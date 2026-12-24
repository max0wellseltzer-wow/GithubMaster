---
name: free-play
kind: play
does: Simulated people with their own goals and habits use the built thing unscripted; transcripts, no score.
in: goal, last
out: play/
cost: 4
---
Goal: {goal}. Round {round}. Last step: {last}.

Discovery through play: nobody scripts the turns, so you meet the faults and uses no test was written for.
1. Pick 3-5 people who would really use this, each with a goal, firm taste, and one habit that strains the
   thing (changes their mind, ignores a prompt, pastes a huge log, asks what was decided earlier). Round 2 on:
   keep the people whose transcripts found something, swap the rest for new kinds.
2. A plugin: `python -B {{GHM}}/apps/free-plugin/bench_freestyle.py --plugin <dir> --personas-file <people.json>
   --prefix "" --marker "<text that means a handoff>" --turns 14 -j 3 --out {dir}/play/r{round}`
   (`--check` first: it spends nothing). Anything else: play each person yourself, one real session or helper
   each, using only what a user would see, and save each transcript to {dir}/play/r{round}/<name>.md.
3. Do not judge or fix anything in this block.
The note you pass to `done`: the folder, people played, and the usage it cost.
