# GithubMaster Jr for free Claude accounts (ghm-free)

GithubMaster's chat-app tools for free Claude accounts, which run on Sonnet. It installs only 7 skills, so it adds little to every
message. The front skill, `ghm`, sets the reply rules and opens one of 67 **rooms**: playbooks stored in its folder and
read only when a task needs one. No hooks, no Claude Code. A few rooms run small Python scripts in the chat's own
sandbox. Design: [ARCHITECTURE.md](ARCHITECTURE.md).

## Install (free account, web or desktop app)

From GitHub (stays up to date):

1. Open https://claude.ai/customize/plugins/yours and click **Add**, then **Add marketplace**.
2. Enter `max0wellseltzer-wow/GithubMaster` and add it.
3. Find **ghm-free** in that marketplace and click **Add**.

From a file: download [ghm-free.zip](https://github.com/max0wellseltzer-wow/GithubMaster/raw/master/apps/free-plugin/dist/ghm-free.zip),
then at https://claude.ai/customize/plugins/yours click **Add**, **Upload plugin**, and pick the zip.

Then turn on **Code execution and file creation** (Settings, Capabilities): skills need it.

## How to use it (cheapest first)

Claude seldom picks a skill by itself (tested: 1 of 80 replies), so you call it:

- **Per task (recommended):** start the message with `ghm` and, if you know it, the playbook name:
  `ghm debug this error: ...`, `ghm steps: set up my router`, `ghm workspace`. `ghm rooms` lists them.
- **Every chat:** say once `Remember: at the start of every chat, load the ghm skill from ghm-free`. Measured on
  everyday 8-turn chats, loading ghm in every chat cost 5-23% more than plain Sonnet with no quality gain, so use
  this only if you want ghm's rules all the time.
- **One Project:** the `workspace` room switches ghm on for one Project and keeps a STATE.md across its chats.

Installed but not called, the plugin costs about 338 tokens per message.

## Skills and rooms

Direct skills: code-map, debug-root-cause, code-review, explain, handoff-packet, claim-check. All other names below are rooms.
New in v2: `workspace` sets up a free Project, with ghm switched on and a STATE.md file that carries goal,
decisions and facts across chats.

| Area | Skills and rooms |
|---|---|
| Code | debug-root-cause, stop-loops, code-review, second-reader, test-first, profile-first, powershell-windows, code-map, safe-edits, batch-changes, no-rescue-edit |
| Writing | avoid-ai-writing, writing-clearly-and-concisely, readme-writer, page-check, scrub-before-share, skill-lint, prompt-engineer |
| Thinking and planning | concise-planning, task-brief, decision-menu, option-map, idea-sweep, evolve-ideas, idea-triage, plain-algorithm, stress-test, assumption-ledger, one-gate-at-a-time, effort-triage, cheapest-slice, explain, steps, behavioral-modes, keep-going-when-blocked |
| Checking claims | claim-check, confabulation-check, claim-limits, status-line-honesty, verification-before-completion, verification-theater-scan, receipt-cage, remove-the-hero, stats-sanity, bet-first, is-it-new, test-a-saving, distill-source, braid |
| Long chats, memory, usage | workspace, handoff-packet, long-chat-rescue, goal-anchor, counterweight, ask-ledger, honest-ledger-closeout, do-not-reopen, fact-expiry, indra, indra-corpus, longrun, memory-drill, instructions-diet, notes-lint, big-file-reading, notes-pack, paste-trim, one-message-asks, lean-reply, token-count-estimate, ops-lean, sutra, sutra-glyph |

`code-map` maps an uploaded repo, zip or notes folder with graphify (`pip install graphifyy`, no API key). Claude
can then answer "where is X defined" or "what calls X" from the map instead of reading every file. Scripts use the standard library only, or install
from PyPI, which the free sandbox allows.

## Cost

Every installed skill's description is sent with every message, used or not. Measured on a one-line chat (Sonnet):

| | tokens sent per message |
|---|---|
| no plugin | 13,956 |
| v1, 73 skills with short descriptions | 16,589 (+2,633) |
| v2, 7 skills + 67 rooms | 14,294 (+338) |

v1's original long descriptions cost about 3.7k tokens more per message on top of that. Once loaded, the `ghm` front skill (4.4 KB) stays in the
chat, and so does any room opened. The `longrun` room's section 0 lists where a free plan's limit goes and how to
cut it.

## Measured (Sonnet, Claude Code headless with `--plugin-dir`, not the chat app itself, 2026-12-18)

- **Standing cost:** +338 tokens per message installed (v1 with 73 skills: +2,633).
- **A `ghm` task message:** $0.031 on average over 72 requests (v1: $0.084).
- **Routing:** 72 realistic requests, one per playbook, each starting with `ghm`: the right playbook opened 48/72
  (v1: 57/72). Most misses opened a close neighbour (claim-check for receipt-cage, idea-sweep for evolve-ideas).
- **Everyday multi-turn chats:** 4 scripts × 8 turns × 3 runs, judged against a rubric. Plain Sonnet 12/12, ghm
  in every chat 12/12, at 5-33% more cost in 3 of 4 chats and 9% less in one. Hence: call ghm per task.
- **Single-message quality:** 16 domains × 5 runs: no gain over plain Sonnet (69 vs 69 of 80).
- **Hard exact-answer set:** 20 tasks (sums, loans, dates, counting, a 2,500-line log, bugs, false premises,
  formats) × 3: plain 51/60, ghm 51/60. Both missed the same ones (loan totals with code blocked; a false
  date premise). The front skill now tells Claude to check premises and recheck totals.
- **Uploaded repo (code-map):** on a mid-size repo plain Sonnet was as correct at half the cost, so code-map
  now runs only for big uploads.

Honest summary: Sonnet is already strong on everyday chats, and ghm-free does not beat it there. Its value is in
the playbooks you call for specific jobs (uploads, checks, handoffs, workspaces, scripts), at a standing cost
of about 338 tokens per message.

## Data

The plugin sends nothing anywhere. Scripts run only in your chat's sandbox.

## Build the zip

`python -B apps/free-plugin/pack.py` rebuilds `dist/ghm-free.zip`. `--check` exits 1 when the zip is out of date.
`--selftest` fails if a skill is missing from ghm's routing table or has a description over 330 characters.
