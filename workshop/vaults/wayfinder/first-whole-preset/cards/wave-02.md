# Wave 2: a small start, and a prefix that stays cached

Index and legend: `../19-the-hundred-cards.md`.

### 011 `budget.startgate`
- asks: did this commit make a preset's start bigger than its budget?
- runs: a check line: `benchGHM.py --startload` against a budget written in the preset's json; fails over it.
- costs: 0 at start. Seconds at commit.
- rests on: ticket 16, item 6; round 1's lead (the ten cheapest entries had the smallest starts).
- floor: a preset under budget never fails.
- dies if: start size stops predicting cost once long tasks are run.

### 012 `tools.connectors`
- asks: which claude.ai connectors does this repo never call?
- runs: `install.py <repo> --deny <name>...` writes `deniedMcpServers`; `--from-transcripts` proposes the list from `benchGHM.py --unused`.
- costs: 0 hooks. It shrinks the start.
- rests on: ticket 16, item 4 (6 loaded at start, 0 calls in 1,660 transcripts, measured on the PC).
- floor: a connector with one call in the transcripts is never proposed.
- dies if: `--startload` shows no fewer tokens with it.

### 013 `cache.startfile`
- asks: is this edit about to rewrite the cached prefix?
- runs: PreToolUse on Edit and Write, and on Bash commands that write: if the target is a file loaded at start (CLAUDE.md, rules, a start hook's text), it says so once, with the cost from `.claude/price.json`.
- costs: one hook run a write, under 30 ms. No tokens unless it speaks.
- rests on: S2; ticket 16, item 10; F1 (so it hooks the shell too).
- floor: it warns, it never refuses; one warning a file a session.
- dies if: no kept transcript holds one such edit.

### 014 `cache.price`
- asks: what does it cost to break the warm cache now?
- runs: before `/compact`, `/model` and a tool-list change: dollars to rebuild, from the meter's file. Extends `cache.keep`; it does not copy it.
- costs: 0 at start. Runs only at those actions.
- rests on: bred child `cachekeet` (left over: a price at the decision point); S1.
- floor: its price is within 10% of the cache write the next request is billed.
- dies if: Claude Code's own warning already carries the dollar price.

### 015 `cache.tail`
- asks: can what changes every turn sit last, where it breaks nothing?
- runs: a UserPromptSubmit hook that is the one place other pieces hand their changing text (the recall bundle, the meter's line), best item first and last.
- costs: one hook run a prompt. What it adds is capped at 1,500 tokens.
- rests on: system 1; S1 (a strict prefix); S6.
- floor: recall on `recall-exam.toml` no worse than the same text loaded at start.
- dies if: cache writes are not lower than loading the same text at start.

### 016 `cache.headless`
- asks: do one-shot runs pay for prompt sections only a person needs?
- runs: sets the flag that leaves the per-machine sections out of the system prompt on the bench's and the helpers' `claude -p` calls.
- costs: none.
- rests on: ticket 16, item 5 (1,234 tokens fewer, a probe on the PC).
- floor: no helper answer changes on the 29-installer question.
- dies if: the flag is gone from the current Claude Code, or the saving is under 500 tokens a call.

### 017 `memory.tiers`
- asks: which memory is always loaded, and how big may each tier grow?
- runs: a SessionStart hook loads tier 0 and tier 1 in a fixed order from `config/tiers.txt`; a checker fails a tier over its byte budget.
- costs: what the tiers hold (a budget a tier, in the file). One hook run a start.
- rests on: S10; system 1 (stable tiers first).
- floor: the loaded bytes are identical across two starts (card 009 passes).
- dies if: the blind recall of card 005 is worse than the same memory in one block.

### 018 `memory.indra`
- asks: is this memory file in a form a session can load in parts?
- runs: `indra_check.py`: L0 present, L1 lines with ids, one current value a fact, `was ... until DATE because WHY`. A hook loads L0 and L1; an L2 section is paged in by id on request.
- costs: L0 and L1 only at start.
- rests on: language assignment 1; the indra page in `workshop/vaults/languages/`.
- floor: every fact answerable from the whole file is answerable after paging, on 20 questions.
- dies if: sessions page L2 so often that the total read is larger than loading the file once.

### 019 `skills.cap`
- asks: is a skill's body small enough, and free of tool names another model does not use?
- runs: a checker over a repo's skills: body at most 8 KB, longer reference moved to `references/`, and a flag on "use the Read tool" wording.
- costs: 0 at start. A check line.
- rests on: harness `code-rules/020-agent-skill-authoring.md` (its 8 KB cap and action-verb rule are its own, for other programs); F1.
- floor: the eight language skills pass or are named.
- dies if: no skill here is over the cap and none names a tool.

### 020 `skills.harness`
- asks: can one of Max's harnesses be on a workspace and cost nothing until it is needed?
- runs: `install.py <repo> --harness <file> [--paths <glob>]`: copies a harness from the brain repo as a path-scoped rule (loaded when a matching file is touched) or as a skill (loaded by name). A code-rule harness's own `globs:` line is the default scope.
- costs: 0 bytes at start; the harness's size when it loads.
- rests on: ticket 16, item 7; `brain/protocols/harnesses/README.md` (a harness is standing orders).
- floor: a harness that shows a permissions-skipping command is refused (that README names two).
- dies if: the rule loads at start anyway (`--startload` shows its bytes).
