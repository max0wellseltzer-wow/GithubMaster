# SKILL Maestro history, v15 and v16 (moved out of SKILL.md on 2026-10-24, word for word)

These sections were the body of SKILL.md from 2026-10-22 to 2026-10-24. They moved here so that SKILL.md opens with the
rules and the commands (prompt-master's primacy zone: the first lines carry the most). Nothing below was changed.

## What v15 added (every line measured on 2026-10-22; `references/LEARNING_LIMITS_2026-10-22.md` holds the numbers)

- **It learns from what Claude really used.** `maestro.py hindsight build` reads your own transcripts and labels each
  prompt with the skills reached for after it (free, honest, already on disk). `hindsight regret` is the blind audition;
  `hindsight probes` turns the labels into a second eval set; `hindsight propose` suggests findability words per skill;
  `hindsight commands --switches` shows which Maestro commands sessions really ran and which globals nothing reads.
- **Honest evaluation.** `eval --null N` shuffles the answer key (today: 12/58 real vs 1.9 +- 1.3 shuffled, z 8);
  `eval --ci` gives the bootstrap interval (6 to 19 of 58: wide); `eval --armed` plants five skills and must find
  them first; `eval --before DATE` cuts the memory for a walk-forward run; `trend --compare` is McNemar on the last two
  evals' per-probe vectors, so a one-hit change is called NOT DISTINGUISHABLE instead of progress.
- **Conducting.** `chain RUN [--write DIR]` orders the picks by phase with handoffs (skill-compose files);
  `rehearse RUN --subject FILE [--dry]` runs every pick's probe on the real file at once and writes TRY rows;
  `brief RUN` is a subagent brief; `play "task" --subject FILE` does suggest -> score -> chain -> rehearse in one go.
- **Self-audit.** `ablate` switches each reading and rule off in turn (EARNS / FREE / HURTS / COSTS); `tune --split
  DATE` fits the fusion weights on real prompts before a date and judges after it, and applies nothing; `why "task"
  SKILL [--plain]` is one skill's whole account; `odds` is the Maestro's own forecast; `grade` is the monthly report card;
  `matrix` prints the kind x phase, stage x source and dial x evidence tables from live data.
- **The opposite function.** `inverse SKILL` (skill -> the prompts it served, should have served, was found blind on;
  ALIVE / DORMANT / NEVER-USED), `repertoire` (what the library can play, per operation and kind), `anti "task"` (the
  skills to avoid: antibodies and misfits).
- **For anyone.** `doctor`, `welcome`, `digest SKILL` (ten lines, never paraphrased), `suggest "task"` (tags for
  `--concepts` by word overlap; Claude's own reading beats it), `whisper "prompt"` (the finder's top 3 in 0.07 s;
  `--hook` prints a prompt hook that stays OFF until pasted in), `score --like RUN` (reuse concepts), `--plain-words`.
- **The learned judge (O1, v16 experiment).** `rerank train --split DATE [--write] | eval | status | off` learns to
  order the 40-pool from the hindsight labels, walk-forward, and refuses to write a model unless every unseen set rises.
  Today it does not (18 to 45 positives: `references/O1_RERANK_2026-10-22.md`); dial M40 stays off. More labels, not
  more code, is the way up.
- **Receipts.** `references/CHARTER_2026-10-22.md` (fifty items, each with its receipt command),
  `CROSS_POLLINATION_2026-10-22.md` (what was borrowed from where), `SELF_SERIES_2026-10-22.md` (the Maestro on its own
  items: right 1 of 5), `MELD_SURVEY_2026-10-22.md` (every skill checked for what it could meld), `leitner_checks.json`
  (the standing claims, re-checked on a schedule by leitner-recheck).

## What v16 added (the ten objectives, same evening; `references/V16_OBJECTIVES_2026-10-22.md` has every number)

- **It reads the conversation, not just the line.** A FULL score ranks the task together with the running session's
  last 2 prompts (dial M41 `context_prompts`; `--context N` overrides; the sheet's CONTEXT line says when it happened).
  On 109 real labelled prompts this lifted the pool from 45 to 57 and top-3 from 16 to 19; the held-out set, which has
  no context, is unchanged. This was the finding: 54% of real prompts never name the skill in their own words.
- **A whisper at every prompt.** `whisper` reads the index files with no Library (0.5 s per prompt, 0.05 s search) and
  runs as a UserPromptSubmit hook on this PC (words only; never a ranking input; `whisper --hook` prints the snippet).
- **One keystroke for the owner.** `thumbs RUN|last up|down [SKILL]` writes an owner rating that counts as evidence.
- **The judge experiment.** `rerank train|eval|status|off` (dial M40, off): not written, see above.
- **Less code.** The lexicon, feedback and intents readings and the eligible rescale are gone (ablation: all four
  COSTS); the held-out numbers are identical (`references/O10_REMOVAL_2026-10-22.md`). `eval --power` prints the
  significance budget (6 clean wins before a change is DIFFERENT). A plugin package sits in
  `C:\Autotrade\plugins\skill-maestro` (MIT, v16.0.0), ready for the owner to publish.

## The lean listing (2026-10-23): descriptions live on disk, Claude's listing carries names

Claude Code treats a skill missing from `skillOverrides` as `"on"` (full description in every session), with no
wildcard and no default. `listing.py` makes the overrides a function of the skill folders: every skill `name-only`
except the core in `listing_core.txt` (10 lines; edit that file, never settings.json by hand). A SessionStart hook
runs `listing.py apply --quiet` (the user file); `skills-land` runs it on the repo's `.claude/settings.json`.
`python listing.py check --project C:\Autotrade` exits 1 on drift and names what it cannot fix: the /skills menu's
`settings.local.json` entries (they win) and plugin skills (skillOverrides cannot touch them; `/plugin`).
