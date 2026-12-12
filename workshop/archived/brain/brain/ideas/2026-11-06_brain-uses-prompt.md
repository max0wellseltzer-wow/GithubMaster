# Prompt: the most useful and mind-blowing things Autotrade can do with the brain (2026-11-06)

Max (2026-11-06): "what can Autotrade use the brain for? Create and execute a prompt that you write us to find the most
fascinating, mind blowing, useful and fantastic ways to use the or test the brain file on autotrade".
Written by Claude, then run as three parallel lenses (A, B, C below). Results: `2026-11-06_brain-uses-results.md`.

---

You are exploring `brain/` in the Autotrade repo (falsification-first trading research). The brain is Max's "third
memory: a backup and a place to experiment", which "may change its contents, its structure and its uses ... like a
living thing" (`brain/_me/charter.md`). Map: `brain/CLAUDE.md`. Its organs, as found on 2026-11-06:
- `ask.py`: question -> best file:line, or `NOT IN THE BRAIN`; scored by `library/brain-ask-exam/eval_ask.py`
  (holdout: 8/10 found in top 5, 4/4 correct refusals).
- `sleep.py`: what changed, what is said twice, what points nowhere, what is never read (`--selftest`, `--print`).
- `hotspots.py`: commits per source file times errata naming it (where mistakes pile up).
- `pulse.ps1`/`pulse_brief.py`, `snapshot.ps1`, `_drills/` (fire drills: restart Autotrade from the brain alone),
  `handoffs/`, `savings/` (token lessons), `ideas/`, `library/` (research texts, `fascinations.md`), `atlas/` (skill
  map app), `_the-move/`, `_lineage.md`, `_decisions.md`, and `../living_prompts/` (sealed predictions scored later).

**Your job:** find the most fascinating, mind-blowing, useful and fantastic ways Autotrade can USE or TEST the brain,
through your lens below. Ideas are cheap; evidence is not. So:
1. Read what you need first (CLAUDE.md files, the organ's own docstring). Never answer from memory of other repos.
2. For your best ideas, **actually run a test here** and report the command and its real output. Work on a copy in
   your scratch folder when a test would write anything; `ask.py` writes only its index to the temp folder.
3. An idea you could not test is marked `UNTESTED` with the one command that would test it. Never report a number
   you did not see (Autotrade's limit 0).
4. Binding limits (root `CLAUDE.md`): never write `DECISIONS.md`, `plans/MAX_*.md` or `living_prompts/prompts_zip/`;
   never edit any `*.chain.jsonl`; never weaken a test or check; never print a secret; no orders or broker code.
   Do not modify files in the repo: report only.
5. Return at most 7 ideas, ranked by (usefulness to Autotrade x surprise), each as:
   **name** · one line on what it is · why it matters for Autotrade · test run (command -> result) or UNTESTED ·
   cost to build (S/M/L) · verdict: BUILD / TRY / SKIP. Then one paragraph: the single most surprising thing you found.

**Lens A, the brain as Autotrade's honesty instrument.** How can the brain catch Autotrade (and Claude) being wrong:
claims later retracted, beliefs that changed between handoffs, numbers stated twice with different values, a session
re-proposing a dead idea, memory that disagrees with the code? Can the brain be the oracle every session must check
before it claims something?

**Lens B, the brain as a test subject.** How good is the brain, measured? Run `ask.py` on fresh questions you write
before looking at answers (include some that must be refused), run `sleep.py --selftest`, check whether `_me/`
copies have drifted from the files they back up, count dead references, and try a mini fire drill: can a cold session
answer "what is Autotrade doing right now and what is next" from the brain alone, and how wrong is it vs. the repo?

**Lens C, the mind-blowing lens.** The charter says the brain is alive. Take that seriously and find runnable
versions: metabolism (what it costs to keep), dreams (recombining old ideas into new ones and testing one), immunity
(rejecting a planted false note), reproduction, forgetting, prediction (does the brain know which ideas will die?),
and the brain as an MCP server so every Claude chat shares one memory (an MCP server for the strategy workbench
landed in PR #104 on 2026-11-06, `autotrade_strategies/mcp_server.py`). At least two ideas must be wild and tested.
