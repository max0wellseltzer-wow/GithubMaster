# GithubMaster Jr for free Claude accounts (ghm-free)

GithubMaster's usage savers for the Claude chat app, in one plugin a free account can install. Every message
re-sends the whole chat, so long replies, extra rounds and long chats use up a plan's limit fastest. These ten
skills cut all three and keep answers exact. Claude loads each one when a chat fits its description.

## Install (free account, web or desktop app)

From GitHub (stays up to date):

1. Open https://claude.ai/customize/plugins/yours and click **Add**, then **Add marketplace**.
2. Enter `max0wellseltzer-wow/GithubMaster` (or https://github.com/max0wellseltzer-wow/GithubMaster) and add it.
3. Find **ghm-free** in that marketplace and click **Add**.

From a file: download [ghm-free.zip](https://github.com/max0wellseltzer-wow/GithubMaster/raw/master/apps/free-plugin/dist/ghm-free.zip),
then at https://claude.ai/customize/plugins/yours click **Add**, **Upload plugin**, and pick the zip.

Then switch on **Code execution and file creation** (Settings, Capabilities) if it is off: skills need it.
Check: open a chat and ask "which skills do you have from plugins?"

## Skills

| Skill | Does |
|---|---|
| `lean-reply` | answer first, length fits the need, exact words, never cuts code, errors or numbers, only the changed lines of code |
| `explain` | a full plain explanation when you are new to something or confused |
| `handoff-packet` | says when a fresh chat costs less, and writes the packet to paste into it |
| `one-message-asks` | all questions in one round, all parts of a message answered at once |
| `cheapest-slice` | a too-big ask gets a size quote and a slice or split, not a reply cut off halfway |
| `batch-changes` | every change listed, then all given in one reply |
| `token-count-estimate` | token estimate for a paste or the chat, with its error bar |
| `steps` | full click-by-click steps when you must act, with a warning before any step that cannot be undone |
| `goal-anchor` | keeps a long chat on its goal, flags side work |
| `assumption-ledger` | lists the premises a plan rests on, marked checked or guessed |

## Data

The plugin is only instructions (Markdown). It sends nothing anywhere and stores nothing; it runs no code.

## Measured (2026-12-16)

Six everyday prompts (center a div, explain a decorator, write and test a function, "I want to build an app", a
VLOOKUP error, "rewrite my whole website"), two runs each, one message per chat, Claude Sonnet through Claude
Code's headless mode with and without the plugin (`claude -p --plugin-dir`), not the claude.ai chat app itself:

| | output tokens | reply characters |
|---|---|---|
| without the plugin | 7,115 | 15,461 |
| with ghm-free | 6,194 (-13%) | 13,196 (-15%) |

Simple questions got the biggest cut (center a div: 333 to 178 tokens on average). "Explain..." got longer on
purpose (the `explain` skill), and "I want to build an app" got one list of questions instead of a guess. The
first version, whose `lean-reply` waited for Claude to choose it, saved 2%; its description now asks to be
loaded before every reply. Not measured: a long chat, where shorter replies are also re-sent less, and the chat
app's own usage meter. Everything else in GithubMaster needs Claude Code (hooks, scripts, `ghm`) and does not
run in the chat app.

## Build the zip

`python -B apps/free-plugin/pack.py` rebuilds `dist/ghm-free.zip` from this folder; `--check` exits 1 when it is
out of date.
