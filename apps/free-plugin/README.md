# GithubMaster Jr for free Claude accounts (ghm-free) 3.0

A usage saver for the free Claude plan, which runs on Sonnet. Each message re-sends the whole chat, so most of a
free limit goes on re-reading old turns. GHM Jr keeps chats short. It also offers a fresh chat with a short
handoff at the right moments, and keeps 73 job playbooks on hand that cost nothing until opened.

**Measured:** a 24-turn project cost 61% less (31% fewer tokens) with every fact kept (details below).

## Install (free account, web or desktop app)

1. Open https://claude.ai/customize/plugins/yours, click **Add**, then **Add marketplace**, and enter
   `max0wellseltzer-wow/GithubMaster`. Find **ghm-free** and click **Add**.
   Or download [ghm-free.zip](https://github.com/max0wellseltzer-wow/GithubMaster/raw/master/apps/free-plugin/dist/ghm-free.zip)
   and use **Add**, then **Upload plugin**.
2. Turn on **Code execution and file creation** (Settings, Capabilities). Skills need it.
3. Switch it on for every chat by sending this once, in any chat:
   `Remember: at the start of every chat, load the ghm skill from ghm-free`

Then just chat. Every 8 messages, Claude answers and then adds a short block headed **ghm continue**. To save
usage: click the block's copy button, open a **New chat**, paste, and add your next question under it. That is the
whole handoff. If you would rather keep going, ignore the block.

## What it does

| Piece | What it does |
|---|---|
| `ghm` (always on, 2.6 KB) | Counts your messages. At 8, 16, 24, when you say "handoff", or when you are near your limit, it ends the reply with the handoff packet: under 180 words, holding the goal, your rules, current values only, settled decisions, what's open, and the next step. A chat that starts with `ghm continue` carries on without recapping. Never reprints whole files or artifacts to change one part, never echoes uploads, short answers by default. |
| `code-map` | Big uploaded repos or note sets (40+ files or 300 KB+) mapped with graphify, so Claude reads only the lines it needs. |
| 73 rooms | Playbooks opened only when you name one, so they cost nothing otherwise: `ghm workspace` (a Project that keeps a STATE.md across chats), `ghm artifact-build`, `ghm doc-build`, `ghm debug-root-cause`, `ghm steps`… Say `ghm rooms` for the list. |

## Your habits that save the most (no plugin needed)

1. One task per chat. Start a fresh chat when the task changes.
2. Made a mistake in your message? Edit it (the pencil) instead of replying "no, I meant…". The edit replaces
   the wrong turn; a reply adds to it.
3. Don't paste whole files or logs; paste the part that matters. Reference files go in a Project, where they
   are cached and count less.
4. Turn off web search and connectors you don't need for the task. Tools are token-heavy (Anthropic help).
5. Ask for text in the reply unless you need a file. Files use more of the limit (Anthropic help).
6. Use Haiku for quick simple questions.
7. Near your limit, say so. ghm finishes the current piece and adds the packet.

## Measured (Sonnet through Claude Code headless with `--plugin-dir`, not the chat app, 2026-12-18)

**Usage, a 24-turn trip-planning project, 3 runs each, 9 facts checked by code at the end:**

| how the project was run | tokens in | cost | facts kept | handoff size |
|---|---|---|---|---|
| one long chat, no plugin | 669k | $6.43 | 27/27 | none |
| fresh chat every 8 turns, no-plugin handoffs | 510k | $3.44 (−47%) | 26/27 | 3.3–5.9k chars |
| fresh chat every 8 turns, ghm-free handoffs | 558k | $2.94 (−54%) | 27/27 | 1.1–1.7k chars |
| ghm-free always on, you say "handoff" when offered (3.0 beta) | 576k | $2.68 (−58%) | 27/27 | 1.1–1.8k chars |
| **ghm-free always on, packet comes in the reply, you copy it to a new chat (3.0)** | **459k (−31%)** | **$2.52 (−61%)** | **27/27** | 0.8–1.4k chars |

"Cost" counts cached tokens at their discount, as Claude Code bills them; "tokens in" counts every token equally.
How the claude.ai free limit weighs cached tokens is not published, so both are shown.

**Standing cost** (sent with every message, used or not): about +200 tokens (2 skills). Earlier versions: v2 +338, v1 +2,633.

**Answer quality:** on everything tested, current Sonnet already matched the playbooks, and ghm-free neither
raised nor lowered quality:
- everyday 8-turn chats
- 16 single-message domains
- 20 exact-answer tasks
- handoffs, report-vs-log checks and secret masking
- 9 apps built and clicked through in Chromium (45/45 checks in both arms)

GHM Jr is for usage, not for smarter answers.

## Build

`python -B apps/free-plugin/pack.py` rebuilds `dist/ghm-free.zip`. `--check` exits 1 when the zip is stale.
`--selftest` fails if a room is missing from `routes.md`, a script a room names is missing, or a description is
over 330 characters. Design notes: [ARCHITECTURE.md](ARCHITECTURE.md).
