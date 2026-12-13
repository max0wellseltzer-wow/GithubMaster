# Deck admin agent: one orchestrating Claude Code instance, with lean-bone as its "run" mode

Max, 2026-12-06: "I want to create a single orchestrating controlling truly agentic Claude Code instance to mastermind
and literally control all of Deck's application mainframe by working on my computer OR online on a
website/server/cloud version of Deck. I think lean-bone might be a brilliant option users may select. Particularly when
the workflow is done being built and is simply in action and fully or almost fully automated and the Deck admin agent
doesn't have to do anything drastic or do much research. Well it will still be able to deploy subagents in a way if you
think about it, it will just be a more round about less direct way."
Max, same day: "save it in a must do folder for deck AND githubmaster".

## What to build
1. **One admin agent.** A single Claude Code instance that runs Deck: reads the board, works flows, starts and
   holds sessions, hands off. Two homes, same agent:
   - on Max's computer (desktop Deck), and
   - online: a website / server / cloud Deck.
2. **Modes the user picks** (per workflow, from the Deck window or `deck`):
   - **build mode**: the full toolset (subagents, research, web) while a workflow is still being built.
   - **run mode = GithubMaster's `lean-bone` preset** once the workflow is built and runs (almost) on its own.
3. **Subagents in run mode, the roundabout way.** lean-bone denies the Agent/Task tools. The admin agent still fans
   work out, through Deck itself instead of the Agent tool:
   - Deck strings / `deck run NAME` that start `claude -p` workers;
   - Ember's cost ladder (`ember do`: Haiku first, climbs only when tests fail);
   - new sessions started and tracked from Deck's Sessions tab.

## Why lean-bone (measured, not guessed)
Race 2026-12-05/06, Opus at medium effort, 10 presets, 4 exams × 2 runs, hidden-test grading, about $176 spent.
Full results: `max0wellseltzer-wow/ember`, `docs/04-presets.md`.

| preset | right | cost per right vs no preset |
|---|---|---|
| **lean-bone** | 8/8 | **1.25x cheaper** (first on long-context and multi-session) |
| lean-skeleton | 8/8 | 1.20x (best on multi-project: 2.9x) |
| lean-long | 8/8 | 1.19x |
| x-apex (medium) | 4/8 | wrong half the time |
| ship-guarded | 2/8 | blocks new files, very slow |

Limit: 2 runs per cell; lean-bone / lean-skeleton / lean-long are a tie within noise. The solid part: all three beat no
preset and were never wrong.

## Done when
- Deck can set the admin agent's preset per workflow (build mode vs lean-bone run mode), from the window and `deck`.
- The admin agent runs on the PC and on a hosted Deck.
- In run mode it fans work out without the Agent tool (strings, `claude -p` workers, Ember's ladder).
- Measured: one automated workflow run in lean-bone run mode vs build mode, cost per right answer, same grading.
