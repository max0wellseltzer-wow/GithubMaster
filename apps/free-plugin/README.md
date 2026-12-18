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

## Switch it on (important)

With many skills installed, Claude seldom picks one by itself. Tested: with no switch, 1 of 80 replies loaded a
skill. Use one of these:

- **Automatic:** say once, in any chat: `Remember: at the start of every chat, load the ghm skill from ghm-free`
  (Memory is on by default on free accounts.)
- **Per message:** start a message with `ghm`, for example `ghm review this code: ...`

`ghm` sets short, exact replies for the chat and opens the matching skill or room. Ask for one by name: `ghm steps`, or `ghm rooms` to list them.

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

## Measured (Sonnet, Claude Code headless with `--plugin-dir`, not the chat app itself)

- **Switch:** with no switch, 1/80 replies loaded a skill. Starting with `ghm`, 79/80.
- **Routing:** 72 realistic requests, one per skill. With `ghm`, the right task skill loaded 36/72 at first. After
  the load-first rule, 58/72. Most misses loaded a close neighbour, such as idea-sweep for evolve-ideas.
- **Single-message quality:** 16 domains × 5 runs, judged blind. No gain over plain Sonnet (69 vs 69 passes of
  80). Sonnet already answers one-shot questions well.
- **Multi-turn chats:** 4 everyday 8-turn chats × 3 runs. All pass with and without the plugin. The plugin cut
  output tokens on the trip chat (9.0k to 6.1k) and the student chat (3.0k to 1.9k), but cost about 4.7k more
  context per chat. That run used the old long descriptions; they are now about 3.7k tokens shorter.
- **Uploaded repo questions (code-map):** on a mid-size repo (networkx), plain Sonnet answered 3/3 correctly, as did the
  plugin, at about twice the cost. code-map pays off only on repos too big to read, so it now targets those.

Honest summary: the plugin's value is in long chats, uploads, checks and habits, not in one-shot answers.

## Data

The plugin sends nothing anywhere. Scripts run only in your chat's sandbox.

## Build the zip

`python -B apps/free-plugin/pack.py` rebuilds `dist/ghm-free.zip`. `--check` exits 1 when the zip is out of date.
`--selftest` fails if a skill is missing from ghm's routing table or has a description over 330 characters.
