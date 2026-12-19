type: spec
status: closed 2026-12-04
blocked-by: none

## Question

Can a table learned from past transcripts name the files a new prompt will touch, before the model's first tool call?

Answered by a number: `synapse.py replay` on real transcripts prints hit@3 (share of episodes where one of the top 3
named files was really touched), learned only from EARLIER episodes. Made 2026-12-04 by makeGHM.py.

## Spec (the piece to build: `loadout/kits/find/index/index.synapse`, script `synapse.py`, standard library only)

Make it with `python -B workshop/build/makeGHM.py piece kits/find/index/index.synapse "<one sentence>"` and copy
moves from `loadout/kits/find/index/index.sessions/` (a CLI piece that reads transcripts; no hook).

What it is: the lace's memory of what fires together. One sparse table, learned from Claude Code transcripts with no
model: prompt words -> the files and commands that sessions then used.

- Transcript: a `.jsonl` under `~/.claude/projects/<folder>/` (also `subagents/**`). Lines with `type` user carry
  `message.content` (a string, or blocks; a `tool_result` block is not a prompt). Lines with `type` assistant carry
  `message.content` blocks; a `tool_use` block has `name` and `input` (`file_path` for Read/Edit/Write/MultiEdit,
  `path` for Grep/Glob, `command` for Bash). Skip lines that are not JSON.
- Episode: one real user prompt and every tool call up to the next real user prompt.
- Targets of an episode: each file path used (made repo-relative when under the cwd; else kept absolute), weight 1
  when only read or searched, 3 when edited or written; each Bash command's head (first two words), weight 1.
- Terms of a prompt: lowercase words of 3+ letters and path-like tokens, minus a small stop list; at most 40.
- Learning (Hebbian, by count): `w[term][target] += weight`; `df[term] += 1`; `n += 1` per episode. Score of a target
  for a new prompt = sum over its terms of `idf(term) * w[term][target]`, `idf = log((n + 1) / (df + 1))`, divided
  by `sqrt(1 + total weight of the target)` so a file every prompt touches does not always win.
- A target is offered only when it was seen in at least LAW_AT = 3 episodes (assay's threshold: a habit, not a one-off)
  and the file still exists.
- Store: one JSON file `synapse.json` in the git COMMON folder (`git rev-parse --git-common-dir`), never tracked.
- Commands: `learn [paths...]` (default: this repo's folder under `~/.claude/projects`; prints episodes, terms,
  targets), `ask "<prompt>" [-k 3] [--json]` (targets with scores; exit 1 and no output when nothing clears the
  floor), `replay [paths...] [-k 3]` (episodes in time order; predict each from the table learned on the earlier
  ones only; print episodes scored, hit@k, the share with no offer, and search calls (Grep, Glob, `ls`, `find`,
  `rg`, `grep`) made before the first hit file was touched: the turns a right card could remove), `reflexes`
  (prompts whose whole episode was the same single read-only command head at least 3 times: candidates for
  ticket 02, printed, never switched on), `--selftest`.
- Selftest (must be able to FAIL): a made-up transcript folder where prompts with the word "invoice" always edit
  `billing.py` and prompts with "login" always edit `auth.py`; after `learn`, `ask "fix the invoice total"` must put
  `billing.py` first and must NOT offer `auth.py`; a prompt of unseen words must offer nothing; a file seen twice
  only must not be offered; `replay` on it must report hit@1 above 0.8; a planted decoy file touched by every
  episode must not rank first.
- Docstring says honestly: learned on this machine's transcripts only; "not measured on the bench".

## Resolution

Yes, on this machine's transcripts, with the limits below. `index.synapse` is built
(`loadout/kits/find/index/index.synapse/synapse.py`, standard library only, no hook, no model).

- The number the Question asks for: `python -I -B synapse.py replay ~/.claude/projects/-home-user`, 2026-12-04, cloud
  container: 90 episodes scored of 125 with a prompt; hit@3 0.867 (78/90); not counting targets that over half the
  earlier episodes touched, 0.656 (59/90, resting on only 4 such targets); no offer 0.044 (4/90); 170 search calls
  were made before the first hit target in the 78 hit episodes. It cost 0 tokens.
- What that number is NOT: it is one machine and mostly one long session and its helpers, so the episodes are not
  independent, and the helpers were often told which files to open. It is a replay, not a bench row: no token
  saving is claimed. The 0.656 line is the one to quote.
- A trained scorer did not beat this table (ticket 08: best trained 0.456 to 0.526 against the table's 0.351 to
  0.439 over four orders, the table's own spread 0.088), so the table stays the scorer.
- Differences from the Spec, each on purpose: `ask` and `replay` offer a file only when it exists now and is a file;
  a Grep/Glob path counts only when it ends in an extension; a target name must be printable; `reflexes` calls a
  command read-only by an allow list down to the grammar (one plain command, each option on that command's own
  list; a ban list was beaten in three rounds); a path is read the way its own system wrote it (drives, shares);
  a session folder over 4,096 characters or with no root is no place; the store is read up to 64 MB.
- Proof: `python -I -B loadout/kits/find/index/index.synapse/synapse.py --selftest` prints SYNAPSE OK. Planted
  bugs (120 drawn by `mutantsGHM.py`, seed 8): 117 made the selftest fail; of the 3 left, 2 cannot change an answer
  and 1 showed a real gap (a session folder with no root), now a rule with cases.
- Attack rounds by fresh agents on frozen copies, each finding fixed as a family with a case that fails without the
  fix: round 7 found one blocking defect here (a 480,000-character folder name was normalised again for each call:
  31 s for 1 MB), round 8 held under both lenses with no blocking finding. Round 8's
  lesser findings are closed too (7 planted bugs, all caught): the path pattern runs in one pass, a `..` target in
  a damaged store is never offered, and the read-only lists are pinned whole with 24 refused commands. Two were
  left on purpose: one file can get two target names depending on the session's folder (as the Spec says), and a
  read-only command that prints secrets is still a candidate (`reflexes` only lists; the owner writes the table).
