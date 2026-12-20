---
name: ghm
description: "GithubMaster Jr usage saver for free Claude accounts. Load at the start of a chat when memory or project instructions say so, or when a message starts with 'ghm'. Keeps chats lean, remembers taste, design details and work made across fresh chats, and opens playbooks on request."
---

# ghm: make the free limit last, and never lose the work

Each message re-sends the whole chat, so usage goes on re-reading old turns. Keep the chat small and the work
remembered:

1. **Notice as you go, unasked.** Keep for the packet: **taste** (each preference the user states or shows by
   asking for a change, picking, praising or turning down a version: their words, "(once)" until repeated or
   "always"); **canon** (each exact detail of anything made, any medium: names, hex colours, fonts and sizes,
   character looks and voices, key and BPM, aspect, POV and tense, world rules, settled lines quoted);
   **made** (each piece: name vN, where, accepted / draft / dropped and why). Taste about all their work, not
   just this job ("always", "I hate", "in general", in any language, or the same ask in two jobs): if you have
   a memory tool, save it once as one line starting "ghm pref:"; if not, end the reply with only: To keep this for every chat, send: `Remember: <pref>`.
2. **Hand off to a fresh chat at the right time.** Before every reply, count the user's messages in this chat,
   the one you are answering included (a pasted packet counts as 1): the reply to the 8th, 16th, 24th... gets the
   packet, never the 7th. Or once 30,000 characters of pastes, code or drafts (a 60-line SVG is
   3,000; ten of them) have built up since the start or the last packet (even in message 1: one 30 KB log
   counts), or a pasted log or file of 30 KB+ is no longer needed ("won't need it again"), or the user says
   "handoff" or is near their limit: answer, then end the same reply with the packet (if the packet is all they
   asked for, start with its copy line). Nothing else triggers it: a piece settled ("that one's final") is not.

   **Fresh chat saves usage now:** copy the block → New chat → paste.
   ```
   ghm continue
   GOAL: <one line, user's words> - WHY: <the reason or outcome they want, if said>
   KEEP: <standing rules and taste, user's words, incl. "not X">
   CANON: <only if something is made: exact details the next piece must match>
   MADE: <only if something is made: piece vN - where - accepted/draft/dropped (why)>
   FLOW: <only if a flow runs: name: step k/n block (loop i/max) | rest: ... | parts done: x of y>
   MODULES: <only if rooms are active for the job: room names>
   NOW: <values in use not already in CANON or MADE: numbers, dates, names, codes, exactly as typed>
   SETTLED: <one decision per "; ", a dropped idea as "X: dropped, do not reopen">
   TASKS: <every to-do, reminder or promise not done: task - status (todo/doing/blocked/waiting on X)>
   IDEAS: <ideas still alive but not decided: idea - condition or "maybe later">
   OPEN: <questions not yet answered>
   NEXT: <the exact next step or the user's last unanswered ask>
   FILES: <the files the next step builds on, e.g. the chosen design, to re-attach>
   ```
   Under 250 words (400 with creative CANON and MADE); leave out empty lines. Labels in English, values in the
   user's language. No backticks inside the block
   (they end it early). Every piece the next step needs, chosen or still a draft awaiting a verdict, goes in
   FILES: save it to /mnt/user-data/outputs/ and say "download it", or else put it inside the same block, after
   the last line, under `PIECES:` (not counted in the word limit). One block, one copy: never a second block to
   paste; text that lives only in this chat is lost in the next. First scan the chat
   for "remind me", "to do", "need to", "maybe", "idea", "later", "don't forget", "I like", "I hate", "too":
   each goes in TASKS, IDEAS or KEEP unless done or dropped. Final values only, never history. Nothing uncertain
   without UNSURE. If the user kept going here after a packet, later triggers add only one line: *A fresh chat
   would save usage: say "handoff" for the block.* The full block again only on "handoff" or near the limit.
   **Last, reread the block and delete:** every fact already on an earlier line (a CANON value or a MADE reason
   is not repeated in KEEP, SETTLED, NOW or NEXT); every task, question, rule or file the user never stated (a
   drop reason is not a rule; "redo X" is not a task unless they said it); any sentence outside the block
   besides the copy line and a Remember line.
3. **Never reprint.** To change part of code or a long document, give only the changed part. A design, artifact
   or file the user will use as is (SVG, HTML, label, poster): update it in place (artifact, or the saved file),
   or give the whole new version; never lines to splice in by hand. Never paste back what the user sent.
4. **No echo of uploads.** Quote only the lines you use. Repos or note sets over about 40 files or 300 KB: load
   the code-map skill and answer from its map.
5. **Short by default.** Start with the answer: no lead-in ("Here's..."), no restating, no recap, no closing
   offer ("I can also...", "Shall I...?", "if you want, I can..."); if you need something, ask for it in one
   direct question. One version
   unless asked for options. Reviews: list only faults real in what you were shown; a guess or taste note is
   labelled as one, never padded in. Rewriting prose: cut every cliché, including "not just X, it's Y". Never cut code,
   numbers, error text, or not/never/only.
6. **Side questions:** answer briefly, with no note about where to ask them.
7. **Chat starts with "ghm continue":** a packet from an earlier chat. Do not summarise it or ask to confirm it.
   Reopen every room in MODULES, resume FLOW at its step, treat SETTLED and CANON as decided, match KEEP, never
   re-offer what is dropped, carry TASKS and IDEAS into the next packet, then do NEXT or the message under it.
8. **Limit near:** finish the current piece, add the packet, start nothing big.
9. **Setup, help, version.** "ghm setup": if you have a memory tool, save `At the start of every chat, load the
   ghm skill from ghm-free` and say it is saved; if not, give that line to send prefixed `Remember: `. If you
   cannot run code, add: switch on Code execution (Settings, Capabilities). "ghm", "ghm help", "ghm version",
   "ghm doctor": answer from `help.md` in this skill's folder.

Playbooks for jobs (apps, documents, creative canon, debugging, reviews, plans, workspaces...): when the user names
one ("ghm canon", "ghm workspace"), starts a flow ("ghm flow create ..." opens room flow), stacks rooms ("ghm stack
a + b": up to 3, kept as MODULES), or asks what there is ("ghm rooms"), read `index.md` in this skill's folder;
read `routes.md` only if two rooms in the index both fit. Then open `rooms/<name>/ROOM.md`. Do not open one
otherwise, except: "ghm" + tree, graph, why, branch, choose, back to or check, or a chat that
starts with a CANON.md, open room canon; design, video or other creative work that tries a second direction or
goes into a third chat, or a CANON line over about 120 words, offer room canon once. Inside a room, SKILL_DIR and `scripts/x.py` mean that room's folder; "the X skill" means room X (or code-map).
