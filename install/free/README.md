# install/free/ — GithubMaster for a free Claude account

A free account gets the Claude chat app (claude.ai on the web, desktop and phone). It does not get Claude Code,
so `ghm`, presets, hooks, plugins and the bench do not run there. What carries over is GithubMaster's saving
levers that are only words: short replies, fewer tools on, fewer rounds, and a fresh chat with a handoff packet
instead of one long chat. They come as texts to paste and as claude.ai skills to upload.

Why it saves: every message re-sends the whole chat (and any files and tool lists) to the model, so long chats,
long replies, and tools you are not using eat the free limit fastest.

Measured: not on the chat app. The short-reply style is the one that won the bench in Claude Code (the Concise
style in `lean-long`; see `apps/caveman-plugin/README.md`, "Measured"); the rest is judged.

## Install (one paste)

1. Open https://github.com/max0wellseltzer-wow/GithubMaster/blob/master/install/free/all-in-one.txt and click
   **Copy raw file** (the two-squares icon at the top right of the file).
2. Open https://claude.ai/settings/profile, click the personal preferences box, paste, click **Save**. Done:
   every chat now follows it.

It carries all nine skills below in short form. Pasting it into one chat instead works for that chat only: a chat
cannot change your settings or upload files.

Same thing with a button: download `install.html` (Download raw file), open it, click **Copy and open Settings**,
paste, Save. The page also has the optional extras with copy and download buttons.

Tested (`node install/free/test_page.js`, Chromium): the button copies the exact text and opens the Settings
page; every copy button and download gives the exact file; ticks survive a reload; it fits a phone screen. Not
tested: claude.ai itself (no account in the test), so whether the free plan's preferences box takes 1,767
characters, and how much the rules save.

## Optional extras (about 3 minutes, also on the page)

1. Personal preferences. In claude.ai click your name (bottom left), then Settings, then Profile. Paste all of
   `preferences.txt` into the personal preferences box. Save.
2. Short-reply style. In any chat, click the style menu (the slider icon under the message box), then
   Create & edit styles, then describe it yourself / write instructions. Paste `style.txt`, name it `Lean`,
   save, and pick `Lean`.
3. Tools off. In the same menu under the message box, switch off web search, extended thinking and any
   connector you are not using right now. Turn one on only for the message that needs it.
4. Projects (if your plan shows Projects in the sidebar). Make one per piece of work, put its files in the
   project's knowledge instead of pasting them into chats, and paste `project-instructions.txt` into the
   project's instructions.
5. Skills (if Settings, Capabilities shows Skills on your plan). Download the zips in `zips/` (on GitHub: open
   the file, then the download button). In Settings, Capabilities, Skills, click Upload skill and pick each zip.
   Switch each on. Claude loads a skill's full text only when a chat needs it, so they cost little until used.
   No Skills on your plan? Steps 1 and 2 already carry `lean-reply`; paste `handoff-prompt.txt` by hand.
6. Keep `handoff-prompt.txt` handy for the habit below.

## Skills in the pack

| Skill | Does | From GithubMaster |
|---|---|---|
| `lean-reply` | short replies, changed lines only, no recap | the Concise style in `lean-long` (the measured winner) |
| `handoff-packet` | says when a fresh chat is cheaper, writes the packet | `state-packet`, `session-brief`, `fresh-or-continue` |
| `one-message-asks` | all questions in one round, all parts answered at once | `drill-mode`'s batching rule, for chat |
| `steps` | full click-by-click steps when you must act | `apps/caveman-plugin` `steps` |
| `goal-anchor` | keeps a long chat on its goal, flags side work | `goal-anchor.watch` |
| `assumption-ledger` | lists the premises a plan rests on, marked checked or guessed | `assumption-ledger.list` |
| `cheapest-slice` | a too-big ask gets a size quote and a slice or split, not a cut-off reply | `budget-quote.fork`, rewritten for chat |
| `batch-changes` | every change listed, then all given in one reply | `plan-then-batch-edit`, `drill-mode`, rewritten for chat |
| `token-count-estimate` | token estimate for a paste or the chat, with error bar | `token-count.estimate`, rewritten without its script |

Changed a skill? `python install/free/pack.py` rebuilds its zip (`--check` says if any is stale).

## Connectors and desktop extensions

GithubMaster has no connector or extension of its own for the chat app. The saving lever is the other way round:
every connector or extension that is on sends its tool list with each message, used or not
(`loadout/skills/cost/prune-connectors` is the Claude Code version of this rule).

1. Keep every connector and desktop extension off by default (Settings, Connectors; desktop app: Settings,
   Extensions). Switch one on in the chat's tools menu only for the chat that needs it.
2. Worth adding if you use the service, since it saves pasting its content in: Google Drive or GitHub (the chat
   reads only the file it needs instead of you pasting whole files). Free plans may limit which connectors and how
   many custom ones you can add; the Connectors page shows what yours allows.
3. Web search: off unless the answer needs current facts.

## What does not work on a free account

Everything that needs Claude Code or hooks: `ghm`, presets, stacks, guards, checks, hooks, Claude Code plugins
(`caveman@githubmaster`, `githubmaster`), graphify, fractal, deck, rtk, the bench and the cloud setup. Claude Code needs a
paid plan or an API key. The skills in `loadout/skills/` are written for Claude Code (they run its scripts and
read its transcripts); the nine above are every one that works in chat.
A sweep of all 255 skill variants (2026-12-16) found no other that works without Claude Code or hooks.

## Habits (the other half of the saving)

1. One topic per chat. New topic: new chat.
2. Chat getting long (about 15-20 back-and-forths, or a big file in it)? Paste `handoff-prompt.txt`, copy the
   packet, open a new chat (or a new chat in the same project), and paste the packet as the first message.
3. Wrong answer? Edit your message (pencil icon) and resend, rather than adding a correction below it: the bad
   answer then does not stay in the chat.
4. Put several questions in one message instead of one per message.
5. Upload a file once (a project's knowledge is best); never paste the same file again later in the chat.
6. Ask for the changed lines, not the whole file again.

## Files

| File | Paste into |
|---|---|
| `install.html` | open in a browser: the one-button installer (built by `pack.py`) |
| `all-in-one.txt` | Settings, Profile, personal preferences (the one-paste install) |
| `preferences.txt` | the same box, short-replies part only (if you upload the skills instead) |
| `style.txt` | a custom style named `Lean` |
| `project-instructions.txt` | each project's instructions |
| `handoff-prompt.txt` | a long chat, before moving to a fresh one |
| `skills/` | the nine skills' sources |
| `zips/` | the same skills zipped for Settings, Capabilities, Skills |
| `pack.py` | rebuilds `zips/` and `install.html`; `page.html` is the page's template |
| `test_page.js` | the browser test of `install.html` |

## Taking it off

Clear the personal preferences box, pick the Normal style, delete the `Lean` style, and switch off or delete the
skills in Settings, Capabilities.
