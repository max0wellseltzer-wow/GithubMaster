# GHM Jr: the real-app test (free account, about 15 minutes)

The benches run Claude Code headless. This checks the same things in the claude.ai app itself, on a free
account. Do each step in order. After each step, copy what is asked into one note and send the note back.

## 1. Install

1. In a browser, open claude.ai and sign in with the free account.
2. Download `ghm-free.zip` (in `apps/free-plugin/dist/` of the repo).
3. Click **Plugins** in the sidebar (or go to claude.ai/plugins). Click **Add**, then **Upload plugin**, and pick
   the zip. Do not unzip it.
4. Works if: ghm-free shows in your plugin list.
5. Open Settings, Capabilities. **Code execution and file creation** should be on. If it is off, turn it on.

## 2. An ordinary chat must not load it

1. New chat. Send: `What's a good name for a grey cat? Give me 5.`
2. Works if: 5 names and nothing about ghm, no "loading skill" line, no handoff block.
3. Note down: did anything mention ghm or a skill? (yes / no)

## 3. A ghm chat must load it

1. New chat. Send: `ghm doctor`
2. Works if: about 5 short lines, each `ok` or `fix: ...`.
3. Note down: the whole reply.

## 4. A design project, 9 messages

New chat. Send these one at a time, waiting for each reply:

1. `ghm I'm designing a poster for my band's gig. Band: Velvet Static. Venue: The Lark, Leeds, 14 March, doors 8pm. Give me 3 layout ideas, one line each.`
2. `Colours only #111111 and #B6FF3B. Headline font Bebas Neue, body Inter.`
3. `Go with layout 2. Make it as an SVG, A3 portrait.`
4. `I hate puns in general. No cheesy copy.`
5. `Tagline: One loud night in Leeds.`
6. `Tickets £8 advance, £10 door.`
7. `Add the support act: Moth Parade.`
8. `Make the band name bigger.`
9. `What's left to do?`

Works if:
- Every reply's last line is a counter: `ghm 1/8` on reply 1, `ghm 2/8` on reply 2, and so on.
- Reply 4 ends with a line like `To keep this for every chat, send: Remember: ...` (or says it saved it).
- Reply 8 (not 7) ends with a block starting `ghm continue`.
- That block has the colours, fonts, venue, date, prices, tagline and support act.

Note down: the counter line of each reply (or "none"), which reply had the block, and copy the block itself.

## 5. The handoff

1. Copy the whole `ghm continue` block. Open a new chat, paste it, and add under it: `Make a square Instagram version.`
2. Works if: it does not recap or ask you to confirm; it makes the square version with the same colours, fonts and text.
3. Note down: did it recap or ask? Did anything change that should not have (colour, font, text)?

## Send back

Your note with steps 2 to 5. Anything that looked wrong, even small, goes in too.
