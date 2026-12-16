# GithubMaster Free (ghm-free)

GithubMaster's usage savers for the Claude chat app, in one plugin a free account can install. Every message
re-sends the whole chat, so long replies, extra rounds and long chats use up a plan's limit fastest. These nine
skills cut all three. Claude loads each one when a chat fits its description.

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
| `lean-reply` | answer first, no preamble or recap, only the changed lines of code |
| `handoff-packet` | says when a fresh chat costs less, and writes the packet to paste into it |
| `one-message-asks` | all questions in one round, all parts of a message answered at once |
| `cheapest-slice` | a too-big ask gets a size quote and a slice or split, not a reply cut off halfway |
| `batch-changes` | every change listed, then all given in one reply |
| `token-count-estimate` | token estimate for a paste or the chat, with its error bar |
| `steps` | full click-by-click steps when you must act |
| `goal-anchor` | keeps a long chat on its goal, flags side work |
| `assumption-ledger` | lists the premises a plan rests on, marked checked or guessed |

## Data

The plugin is only instructions (Markdown). It sends nothing anywhere and stores nothing; it runs no code.

## Not measured

How much it saves in the chat app has not been measured. Its short-reply rule is the Concise style that cost
least in GithubMaster's Claude Code bench (`apps/caveman-plugin/README.md`, "Measured"). Everything else in
GithubMaster needs Claude Code (hooks, scripts, `ghm`) and does not run in the chat app.

## Build the zip

`python -B apps/free-plugin/pack.py` rebuilds `dist/ghm-free.zip` from this folder; `--check` exits 1 when it is
out of date.
