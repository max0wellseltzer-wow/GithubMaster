---
type: finding
source: theo-hill-climbing-long-runs.txt
sha256: 7131ca0b247549b09b678790b2a55373abf1d9869f418c0d4df60376cec69fb3
characters: 49163
generated: { by: claude/haiku, at: 2026-11-17T04:24Z }
verified:
---

- Make verification programmatic so the agent can check its own work without a person judging each step. "Ideally, they shouldn't need human intervention though cuz if it requires a human to look at the thing and say that's good or bad and here's why, it's not going to make a lot of progress."

- Use a pinned reference implementation's outputs as the ground truth the agent must match. "take this set of realworld projects, run with a pinned version of TypeScript, figure out exactly what the outputs are, and then chase that."

- After the first goal passes, set a measurable stretch target and tell the agent not to stop until it's met. "Do not stop until you're two times faster."

- An LLM judge panel comparing screenshots can serve as a feedback signal for subjective goals, but it only works if the judged thing matches your goal. "have a panel of judges compare the original game with my game and give feedback as to whether or not mine looks good enough."

- A wrong reference can send the agent off course, so check which target it is optimizing against. "It also kept trying to make the game brighter because I was comparing it to Skate 3 originally"

- Pick tasks that are large and tedious, since agents handle that work without fatigue. "The more tedious a task I can come up with, the more likely it is that the models can take advantage of that and do crazy things."

- Treat the setup as a continuing loop of improving the environment, not a one-time configuration. "This is a loop. Once you have set up the environment with the task that you want to have solved and a way that the agent can verify, you still have work to do."

- Ask the agent directly what is blocking it, then fix the named bottleneck. "hey, what is currently bottlenecking the work being done? What are the biggest problems?"

- Have one agent build a shared environment once and snapshot it so other agents can start from it. "Allows my agent to one time clone the repo, pull everything down, build it once, get everything like hot reloaded and set up pretty good, snapshot it"

- When parallel heavy jobs crash the machine, add a queue that controls which job may run. "Claude had to build a queue to determine which run has permission to run the Rust stuff before it crashes."

- Agents need the right tools, such as a GPU, a GUI, or the ability to run Blender, to finish tasks that need them. "it would fail because it doesn't have the tools it needs."

- The built-in /goal command is risky for long-running work and can cause harm if used carelessly. "It is a foot gun that doesn't work when you point it up."
