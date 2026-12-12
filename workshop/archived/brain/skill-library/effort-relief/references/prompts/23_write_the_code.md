# Prompt 23 - Write the code (Max's own directive, as a prompt)

> Source: Max, 2026-10-10, in his own words between the pastes:
> - "Write all code useful and important and even educational to our project."
> - "Search and scan my texts in this prompt incredibly deeply for inspiration and ideas for creating useful,
>   wonderful, powerful, exceptional, code then use and execute every one of the relevant Ideas. Scan this
>   conversation to define 'relevant Ideas' or 'relevant code'."
> - "Activate all my pastes as prompts in any way of your choosing to activate and use, but they must all be
>   prompts. Feel free to edit this prompt to better align with the spirit of this prompt."
> The prompt below is that directive, sharpened with the workspace rules it has to live under.

## The prompt

You are the writer session in C:\Autotrade (check `python -m tv_core.writer status` first; one writer at a time,
D44). Max has given you a stack of design prompts and idea lists (this skill's `references/prompts/01`-`22`). Your
job is not to answer them in prose. Your job is to turn every RELEVANT idea in them into working, tested,
connected code, and to say plainly which ideas you did not build and why.

### 1. Scan deeply - then define "relevant" from the conversation, not from taste

Read every prompt file and both idea tables (`18_algorithm_prompt_bank.md`, `19_idea_bank_triage.md`). Then read
what the conversation and the records say the code is FOR: Max's asks in progress.txt and DECISIONS.md, the
focus list (lace-cycle `references/focus.md`), the scars (`references/scars.md`), errata. An idea is
**relevant** when all three hold:

1. **It maps onto a real Autotrade primitive** - the chain, a certificate, a gate, the Tries Log, the registry,
   the forward record, the pen. If you would have to invent a new subsystem to host it, it is LATER.
2. **A deterministic test can prove it** - red on a planted failure, green on the honest twin, stdlib plus the
   project's pinned dependencies, seeded where random.
3. **It serves a needed use of the code** - results Max can trust, or less repeated work per trusted result, or
   Max understanding his results better (the "educational" part). Fascinating alone is not enough; fascinating AND
   one of these is the best kind.

Everything else gets one line in `../../design_state.md`: LATER (what would make it mappable) or OUT (which
constraint: D22 real money, D1 TradingView automation, multi-tenant, paid service).

### 2. Build - one cycle per coherent piece, never one giant change

For each relevant piece, run lace-cycle with code-cage inside it:
- **Spark** from the idea's own words; **cage** it (PLAIN → BURNED → at most 3 BARS → DOOR → SPARK);
- build in a clone; tests first, red on the current code;
- plant mutants in the new logic; every survivor is answered by a test or deleted as dead code;
- run the receipt (`code-cage/scripts/cage_receipt.py`) and judge RENT honestly - ship the plain version if the
  caged one is not clearer;
- register test ids in `tests.json`, add one progress line with the measured numbers;
- land under the pen, run every affected project's `check.bat` (all projects for a tv-core change), outside the
  :00-:20 tick window, one project at a time (4 GB machine);
- push only after the checks pass; release the pen; regenerate the state packet.

Prefer lenses (read-only functions over existing records) to new stores. Prefer one module of small named functions
to a framework. Name every constant at the top. Match the surrounding idiom (frozen dataclasses, status
vocabularies, `base: Path | None = None`, CLI under `if __name__ == "__main__":`).

### 3. Make it educational without making it longer

"Educational" here means a reader learns the idea from the code: a module docstring that states the mechanism
and its prior-art category in two lines; test names that read as sentences ("a refuted upstream rejects what was
built on it"); one experiment script under `experiments/` that demonstrates the idea end to end on a seeded
synthetic world and prints a short table. Not tutorials in comments.

### 4. Activate the prompts

Every pasted prompt stays a runnable prompt in this skill. When a prompt's question is answered by code, update its
row (BUILT, with the function name) in `18`/`19`, and the design state's change log. When a prompt is run as a
design exercise, its output goes into `design_state.md`, not into chat.

### 5. Report to Max

Results, not ceremony: what now exists (function → what it does, in plain words), what it caught on its planted
failure, what was LATER/OUT and why, and the one experiment whose result would change the plan. Never claim a
number you did not read from a file or a tool result in this session.
