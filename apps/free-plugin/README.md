# GithubMaster Jr for free Claude accounts (ghm-free) 3.3

**Made for the free plan only.** Every rule assumes what a free account has: Sonnet, a usage limit that re-reading
old turns eats, chat Memory, a few Projects, uploaded skills and Code execution. Paid plans have bigger limits
and their own tools (Claude Code, the full GithubMaster); this plugin is not tuned or tested for them.

**On demand: it does nothing until you start a chat with `ghm`.** Ordinary chats cost the same as without it
(measured; details below). Start a chat with `ghm` for a project: something over about 8 messages, design work, or work you
will continue another day. Then it notes your taste, the exact design details of what you make together and
every version, and every 8 messages ends a reply with a short block you paste into a new chat. Each message
re-sends the whole chat, so moving to a fresh chat is where the free limit is saved. 39 playbooks cost nothing
until opened.

**Measured (Sonnet in Claude Code, not the chat app):** a 24-turn project cost 61% less (31% fewer tokens) with
every fact kept, when the block was pasted into a new chat. Not pasted, it saves nothing (+1 to 3%); in a 1 to 3
message chat with ghm on it costs about 20% more, which is why it is on demand.

## Install (free account, web or desktop app)

1. Open https://claude.ai/customize/plugins/yours, click **Add**, then **Add marketplace**, and enter
   `max0wellseltzer-wow/GithubMaster`. Find **ghm-free** and click **Add**.
   Or download [ghm-free.zip](https://github.com/max0wellseltzer-wow/GithubMaster/raw/master/apps/free-plugin/dist/ghm-free.zip)
   and use **Add**, then **Upload plugin**.
2. Check **Code execution and file creation** is on (Settings, Capabilities). It is on by default; skills need it.

Quick questions: chat as usual, no `ghm`. A project: start the first message with `ghm`, e.g.
`ghm poster for my band's gig, black and lime green`. Every 8 messages, or after big pastes, Claude answers and
then adds a short block headed **ghm continue**. To save usage: click the block's copy button, open a **New chat**, paste, and add your next
question under it. That is the whole handoff. If you would rather keep going, ignore the block: after that, reminders shrink to one line until you say `handoff`.

In Claude Code instead: `/plugin install ghm-free --marketplace max0wellseltzer-wow/GithubMaster`.

When you say something about your taste that holds for all your work ("I always hate exclamation marks"), ghm
saves it to memory, or gives you a one-line `Remember:` to send, so every future chat knows it.

## First five minutes

Send these, one per message, in a new chat:
1. `ghm doctor`: one line per check (loaded, code on, on demand, when the next block is due).
   `ghm help` lists everything.
2. Start real work: "ghm I'm making a logo for my tea shop, jade #2E7D5B and ivory #FFF8EC, I hate emoji."
   Claude works as usual, and offers one `Remember:` line for the emoji rule so every future chat knows it.
3. `ghm canon` once the work will run over more than one chat: the colours, fonts and every version are kept.
4. Keep going. When the **ghm continue** block appears, copy it into a new chat, or ignore it.
5. Later, in any chat: `ghm tree` (every version as branches), `ghm why logo/lantern#2`, `ghm back to logo/lantern#1`.

## If something is off

| What you see | Do this |
|---|---|
| Not sure it works | Send `ghm doctor`: each line says ok or the one thing to fix |
| No block after 8+ messages, `ghm help` gets a normal answer | ghm is not loaded: start the message with `ghm` |
| "I can't run code" or scripts fail | Settings, Capabilities: turn on **Code execution and file creation** |
| Upload refused | Upload the `.zip` itself; do not unzip it first |
| On a phone, no upload button | Add it once from claude.ai in a browser or the desktop app |
| A new chat recaps everything | Paste the whole block, starting at the `ghm continue` line, as the first thing in the chat |

**Update:** `ghm version` says which you have. Remove ghm-free (Customize, Plugins) and add the new zip. **Remove:** the same page; then delete the memory line that loads it.
**Privacy:** the scripts use only Python's standard library (plus Pillow for image colours), run inside Claude's
own sandbox and make no network calls. Nothing is sent anywhere but your chat.

## What it does

| Piece | What it does |
|---|---|
| `ghm` (on demand, 3.3 KB; loads only in chats you start with `ghm`) | Counts your messages. At 8, 16, 24, after about 30,000 characters of pastes or drafts, when you say "handoff", or when you are near your limit, it ends the reply with the handoff packet (under 250 words, 400 for creative work): goal and why, your rules and taste, the work's canon (exact design details), every piece made with its status and why any was dropped, the running flow and its step, active modules, current values only, settled decisions, every open task with its status, ideas still alive, open questions, the next step and files to re-attach. It scans the chat for "remind me", "need to", "maybe", "idea", "later" first, so none are lost. A chat that starts with `ghm continue` carries on without recapping. Never reprints whole files or artifacts to change one part, never echoes uploads, short answers by default. |
| Flows and modules | `ghm flow build <goal>` runs a job as named steps (goal > split > plan > work > check > decide > save), looping where needed. Ready flows: build, decide, write, learn, fix, create, or compose your own (`ghm flow compose plan > work > check x3 > save`). `ghm stack artifact-build + stress-test` keeps up to 3 rooms active for the whole job. The flow step and modules ride in the packet, so a new chat resumes at the same step with the same rooms. |
| Tools from main GHM | Six checks ported from the Claude Code version, run in the chat sandbox: `tiers.py` (every claim tagged proved / estimated / guess, with its backing), `instr_lines.py` (which Project-instruction lines to cut, and the tokens saved per message), `flip.py` (which logic your tests miss), `same_tests.py` (duplicate tests), `provenance.py` (notes that say their source and expiry), `repeats.py` (upload your claude.ai export: what you keep pasting into new chats, to move into one Project file). |
| Creative memory | `ghm canon` keeps a CANON.md for a project that runs over many chats, in any medium: your taste in your words, palette hex, type, characters' looks and voices, key and BPM, POV and tense, world rules, every piece made, and what was rejected and why. A script merges changes (old values kept as superseded, never silently lost), flags vague values ("warm" with no hex) and conflicts, and writes the CANON line for the packet. `ghm flow create <goal>` runs a creative job piece by piece against the canon. |
| 39 rooms | Playbooks opened only when you name one, so they cost nothing otherwise: `ghm code-map` (big uploads, 40+ files or 300 KB+), `ghm workspace` (a Project that keeps a STATE.md across chats), `ghm canon`, `ghm artifact-build`, `ghm doc-build`, `ghm debug-root-cause`, `ghm steps`… Say `ghm rooms` for the list (a 2.7 KB index; the long descriptions are read only on a tie). |

## Your habits that save the most (no plugin needed)

1. One task per chat. Start a fresh chat when the task changes.
2. Made a mistake in your message? Edit it (the pencil) instead of replying "no, I meant…". The edit replaces
   the wrong turn; a reply adds to it.
3. Don't paste whole files or logs; paste the part that matters. Reference files go in a Project, where they
   are cached and count less.
4. Turn off web search and connectors you don't need for the task. Tools are token-heavy (Anthropic help).
5. Ask for text in the reply unless you need a file. Files use more of the limit (Anthropic help).
6. Use Haiku (model menu) for quick simple questions; Sonnet for real work.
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

**Tasks and ideas across handoffs** (24 turns with 14 planted to-dos, reminders and "maybe later" ideas, 3 runs):
one long chat 707k / $7.65 / 42/42 kept; ghm-free 481k / $2.31 (−70%) / 40/42 (both misses were grader wording:
"Talisker tour" for "distillery", "Portree x3" for "3 nights").

**Flows and modules across handoffs** (a 24-turn build run as `ghm flow build` with 2 stacked rooms, 3 runs, 8 handoffs): 24/24 items kept; the flow step and active modules were in all 8 packets, and each new chat resumed at the same step with the same rooms.

"Cost" counts cached tokens at their discount, as Claude Code bills them; "tokens in" counts every token equally.
How the claude.ai free limit weighs cached tokens is not published, so both are shown.

**Standing cost** (sent with every message, used or not): one skill description of about 40 tokens (estimated
from its length; 3.2 had 2 descriptions, about +200 tokens; v2 +338, v1 +2,633). The door (3.3 KB, about 850
tokens) is read only in a chat that starts with `ghm`; `packet.md` (3.2 KB) only when a packet is due,
`help.md` and `index.md` only for a command. 3.2's door was 7.2 KB and loaded in every chat.

**Why on demand** (`bench_cost.py`, 3 runs each, cost with the 3.3 door loaded vs no plugin): one question +24%,
a 3-message email +20%, a 3-message code fix +23%, a 9-message project +1%. Loading the skill is an extra round
trip that only a handoff pays back, so 3.3 loads it only in chats you start with `ghm`. Measured (3 runs each,
2026-12-23): with 3.3 installed, ordinary chats cost the same as no plugin (one question $0.048 vs $0.048, email
$0.152 vs $0.158, code $0.151 vs $0.153) and the skill loaded in 0 of 9; started with `ghm`, it loaded in 9 of 9.

**A creative project, four kinds of user** (`bench_study.py`: a 20-message candle-brand project with labels,
copy, a changed burn time, a dropped idea and a reminder, then a new day; 14 checks by code; 5 runs each, 3.2):

| user | cost | checks passed |
|---|---|---|
| no plugin, one long chat | $4.24 ±0.26 | 66/70 |
| no plugin, asks for a summary and starts a new chat twice | $2.60 ±0.11 | 67/70 |
| ghm-free, ignores every block (memory and recall only) | $4.37 ±0.22 | 69/70 |
| ghm-free, copies the block to a new chat | **$2.48 ±0.29 (−42%)** | **70/70** |

Without the plugin, the misses were a dropped idea listed as a to-do, a hated word back on the new day and a stale
burn time. Ignoring the block costs about what one long chat does (+3%, inside the noise) and still keeps more.

**Answer quality elsewhere:** on everyday 8-turn chats, 16 single-message domains, 20 exact-answer tasks,
handoffs, secret masking and 9 apps clicked through in Chromium (45/45 both arms), current Sonnet already matched
the playbooks and ghm-free neither raised nor lowered quality. Designs: 24/24 with it, 22/24 without.

## Build

`python -B apps/free-plugin/pack.py` rebuilds `dist/ghm-free.zip`. `--check` exits 1 when the zip is stale.
`--selftest` fails if a room is missing from `index.md` or `routes.md`, either names a room that is not shipped,
a script a room names is missing, a room script's own `--selftest` fails, a description is over 330 characters,
or a number these docs state (room count, door size, version, headline saving) no longer matches the plugin.

Eval cases are in `evals/` (each prompt starts with `ghm`, as a user would type it). Run them with
`python -B apps/free-plugin/bench_eval.py 21 05 ...` (or `all`), not `claude plugin eval` directly: that takes one
`--case` glob only, and its default Haiku judge failed replies a Sonnet judge passes.
`python -B apps/free-plugin/bench_count.py` runs a 9-message chat headless and checks the packet comes at reply 8
only, with every planted fact. `python -B apps/free-plugin/bench_design.py` makes real designs over three fresh
chats (gig poster, two directions, story, 15 s reel, A3 print) with and without the plugin, checks every SVG by code
(brand colours and fonts, size, no shadow, no dropped motif, text inside the canvas, no overlaps) and renders them;
3 runs: plugin 24/24, no plugin 22/24. `bench_study.py` is the four-user study above. `bench_freestyle.py` is free
play: simulated people (a novelist, a shop owner, a YouTuber, a student, a game dev, or your own `--personas-file`)
chat unscripted, for any plugin (`--plugin`); `personas/` holds more people (`--personas-file`). Nothing is
scored: `--scan DIR` lists blocks, reminders, closing offers, lead-ins and lost work per person (no usage), then
the transcripts are read. Findings per round: [FINDINGS.md](FINDINGS.md). The
`discover` flow in loadout/skills/flow/flow-blocks loops it: play, read, fix the top finding, play again. Rooms taken out in 3.2 (unmeasured or overlapping) are in `shelf/`, not shipped.
Design notes: [ARCHITECTURE.md](ARCHITECTURE.md).
