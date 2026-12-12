# Harness stacking experiments (2026-11-25)

Max asked: GithubMaster still costs too many tokens at its best settings; stack more and run many experiments.
About 520 real headless sessions (`claude -p`) over haiku, sonnet and opus. Every number below is a real run's usage.

## What was built from it

| change | file | what it does |
|---|---|---|
| rtk pytest fix | `loadout/kits/rtk/rtk.base/rtk_guard.py` (`pytest_raw`) | at every session start, rtk's own config is told to leave `python -m pytest` raw, then proven by one probe |
| `tools.core` | `loadout/kits/tools/tools.core/install.py` | denies every built-in tool except Bash, Read, Edit, Write, Glob, Grep, ToolSearch, Agent/Task and a few that cost ~0; honors `config/tools-kept.txt` |
| fractal resume line | `loadout/kits/fractal/fractal.base/fractal.py` (`hook`, `TOLD`) | a resumed session already shown the root card gets one line, not the card again: -6 to -9% tokens, -8 to -12% $ |
| `graphify.nomcp` | `loadout/kits/graphify/graphify.nomcp/` | takes graphify's MCP server out, keeps the graph and its hooks: -22% $ on a big repo |
| `tests.autotest` | `loadout/kits/tests/tests.autotest/` | runs the tests after each .py edit and hands back the short result (opt-in: in no preset, see below) |
| `tests.prefetch` | `loadout/kits/tests/tests.prefetch/` | a session that starts with failing tests gets them and the files they import (one-shot bug fixes); not in a preset |
| `lean-long` | `loadout/presets/lean-long.json` | gains `tools.core` after `tools.lean` |

## The proof: GithubMaster's own installer, old vs new `lean-long`

A 6-step session in ONE conversation (fix 2 bugs, add a method + its test, add a unit, answer a question, add a
method, rename a function everywhere), each step graded by a hidden check. Old = this repo at 3c365e7.
Each run had an empty rtk config folder, as on a fresh PC. Every run passed 6/6.

| model (runs) | old tokens / $ | new tokens / $ | tokens | $ |
|---|---|---|---|---|
| haiku (3) | 729k / 0.019 | 330k / 0.010 | -55% | -47% |
| sonnet (2) | 640k / 0.197 | 263k / 0.109 | -59% | -45% |
| opus (2) | 568k / 0.416 | 253k / 0.219 | -55% | -47% |

Tokens = every input token read across the session (fresh + cache write + cache read), median. $ = the last step's
`total_cost_usd`: in a resumed conversation it is the running total, so it must not be summed over steps (an
earlier version of this table did, and showed $ about 4x too high; tokens were right). Raw: `runs/w5-real-*.jsonl`.
One old-build opus run passed every step's check but left the test suite failing.

## The findings, in order of size

1. **rtk breaks pytest.** rtk 0.49 rewrites `python -m pytest` to `rtk pytest`, which runs without the repo on the
   import path: every test fails to import. The model chases that fake ImportError for 6+ turns (one even wrote a
   `pytest.ini`). With GithubMaster's settings a session cost MORE than plain Claude because of it. 35 commands probed
   raw against rewritten (`kit/rtkcheck.py`): only the `python -m pytest` forms break. Fix alone: -46% (short task).
   Trap: rtk ignores its whole config file if one section in it is incomplete (`[display]` with one key).
2. **Tool definitions are re-sent every turn.** "say hi" in an empty folder: 39,537 tokens. Core tools only: 6,485.
   Per kept tool, every turn: Workflow 8.4k, Skill 8.3k, Monitor 2.9k, SendMessage 2.0k, SendUserFile 1.1k,
   WebSearch 0.6k, ListAgents 0.5k, WebFetch 0.4k; ToolSearch, TaskStop, TodoWrite, AskUserQuestion ~0.
   Agent kept costs about +20% on a 6-step session; kept anyway (Max runs many-agent work).
3. **Skills still work with the Skill tool denied**: a typed `/probe` and "use the probe skill" both ran it.
4. **`skillListingBudgetFraction`**: 0.03 cut nothing here; 0.003 saved 4.4k; **0 loads every skill (34.6k)**.

5. **Where a lean-long session's tokens go** (`kit/anat.py`: each piece of context weighed by its size times the
   requests made after it, i.e. how often it is read again; 19 sonnet/opus sessions). Largest: Bash results 14.4k,
   start-hook text on resume 14.1k, trim.pointer's replaced Bash output 11.0k, start-hook text at startup 10.4k.
   Code the model wrote is small. The resume text was fractal's root card again at every resume, while the first
   copy was still in the conversation (checked: a code only a startup hook printed was quoted after `--resume`,
   3/3). Fixed in fractal.py. With the Skill tool kept (old build) the skill listing alone was 30k.

## Tried and not adopted

| idea | result |
|---|---|
| sutra reply style (appended) | +18% |
| `--exclude-dynamic-system-prompt-sections` | +14% |
| "do it all in at most 2 Bash calls" | passed 1 of 3 with rtk: unsafe |
| tiny system prompt | -2k only: the tools, not the prompt, are the weight |
| `--strict-mcp-config`, `--disable-slash-commands` | ~0 |
| CLAUDE.md file map, deny reads of big folders, output caps | small, inside noise |
| effort low | mixed: -15% haiku, +13% $ sonnet, -12% $ opus; risky on hard work |
| terse instruction | mixed: fewer tokens, sometimes more $ |
| prefetch hook (failing tests + files they import, at start) | -40% more on one-shot bug fixes, ~0 on long sessions; kept in `kit/hooks/`, not a piece yet |
| `--autocompact` below 100k | refused by the CLI |
| autotest hook (run the tests after each .py edit, hand the result back) | sonnet 6 runs: fewer turns (17 vs 22.5), same tokens, $ -17% inside the spread; haiku +4%: not a piece; `kit/hooks/autotest.py` |
| `promptCacheTtl` 5m instead of 1h | cheaper in a bench whose steps come seconds apart; kept at 1h: Max's pauses run longer than 5 minutes |

## Open (next experiments)

- graphify on a big repo (`kit/run_big.py`: 6 graded steps on a copy of GithubMaster itself, ~640 files, lean-long
  applied; sonnet 5 runs each, `runs/b-bigrepo.jsonl`): full lean-long 29/30 steps, 606k tokens, $0.214, 101 s;
  without graphify's MCP server and graph hook 30/30, 572k (-6%), $0.185 (-14%), 72 s (-29%); without the card
  index too 28/30, 559k, $0.190. So the code graph did not pay for itself here either. Not cut: the card index is
  built from graph.json, which the graph hook keeps fresh. Then only the MCP server off, graph hook kept
  (`runs/b3-nomcp.jsonl`, sonnet 5 runs, haiku 3): sonnet 30/30 vs 29/30, 589k vs 597k tokens, $0.169 vs $0.217
  (-22%); haiku 18/18 both, -5% tokens. Cut, on Max's word ("cut graphify's mcp server if it does not serve us"):
  `graphify.nomcp`, in lean-long after graphify.base, and applied to GithubMaster itself.
- Trap seen on the big repo: a repo with GithubMaster applied to itself holds each hook twice (the source under
  `loadout/` and the installed copy in `.claude/hooks/`). Asked to change "the rtk guard", 3 of 15 sessions edited
  only the copy.
- Long sessions past 100k context, where compact/cache pieces fire: none of these tasks reached them.

## The two test projects (`fixtures/`)

`fixtures/task1-cart` (a 3-file cart library with 1 planted bug) and `fixtures/task2-inventory` (a 12-module
inventory library with 2). Their filler modules are deliberate twins: Max allowed the folder in
`config/twins-allowed.txt` (2026-11-27), and the dupes check now honors a folder line there as its header says.
The runners copy them; never edit them in place.

## Folder map

| path | what |
|---|---|
| `fixtures/` | the two test projects the runners copy |
| `kit/run.py` | one-shot runner: arms are stacks of layers (CLI flags, env, settings, CLAUDE.md, hooks dropped) |
| `kit/run_long.py` | 6-step one-conversation runner with hidden graders |
| `kit/run_big.py` | 6 graded steps on a copy of GithubMaster itself (big repo) |
| `kit/run_real.py` | the same 6 steps on a folder a preset was really applied to |
| `kit/anat.py` | token anatomy of saved transcripts: `python3 kit/anat.py ~/.claude/projects/<run dir>/*.jsonl` |
| `kit/score.py` | median table: `python3 kit/score.py runs/*.jsonl` |
| `kit/rtkcheck.py`, `kit/rtkcases.txt` | rtk rewrite audit (no model) |
| `kit/deny*.json`, `kit/sk0003.json` | the tool-cut settings tested; `kit/alltools.json` = a cloud session's tool list |
| `kit/hooks/prefetch.py`, `kit/hooks/autotest.py` | the prefetch SessionStart hook; the autotest PostToolUse hook |
| `kit/xdg/rtk/config.toml` | the rtk fix as a config file (arm `rtkfix` points XDG_CONFIG_HOME here) |
| `runs/*.jsonl` | raw results, one line per session |

Run (cloud container; `GHM_CLAUDE` = a `.claude` folder lean-long was applied to):
`RUNS_DIR=/tmp/ghm-runs python3 kit/run.py out.jsonl 3 haiku ghm ghm+tools3` then `python3 kit/score.py out.jsonl`.
