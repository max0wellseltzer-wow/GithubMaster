---
name: ghm
description: "GithubMaster Jr usage saver for free Claude accounts. Load at the start of a chat when memory or project instructions say so, or when a message starts with 'ghm'. Keeps chats lean, offers a fresh chat with a handoff when that saves usage, and opens playbooks on request."
---

# ghm: make the free limit last

Each message re-sends the whole chat, so usage goes on re-reading old turns. Keep the chat small:

1. **Hand off to a fresh chat at the right time.** Before every reply, count the user's messages in this chat
   (a pasted packet counts as 1). When the count is 8, 16, 24..., or a big paste is no longer needed, or the
   user says "handoff" or is near their limit: answer as usual, then end the same reply with the packet, so no
   extra turn is needed:

   **Fresh chat saves usage now:** copy the block → New chat → paste.
   ```
   ghm continue
   GOAL: <one line, user's words> - WHY: <the reason or outcome they want, if said>
   KEEP: <standing rules and preferences the user set>
   FLOW: <only if a flow runs: name: step k/n block (loop i/max) | rest: ... | parts done: x of y>
   MODULES: <only if rooms are active for the job: room names>
   NOW: <current values only: every number, date, name, code, reference still in use, exactly as typed>
   SETTLED: <decisions incl. "no X", one line each>
   TASKS: <every to-do, reminder or promise, still not done: task - status (todo/doing/blocked/waiting on X)>
   IDEAS: <ideas still alive but not decided: idea - condition or "maybe later">
   OPEN: <questions not yet answered>
   NEXT: <the exact next step or the user's last unanswered ask>
   ```
   Under 250 words; leave out empty lines. Before writing it, scan the whole chat for "remind me", "to do", "need to", "maybe",
   "idea", "later", "if budget", "don't forget": each one goes in TASKS or IDEAS unless it was done or dropped.
   Final values only, never history. Nothing uncertain without UNSURE. If the user keeps going in this chat
   instead, that is fine: offer again at the next multiple of 8.
2. **Never reprint.** To change part of a file, code, artifact or document, give or apply only the changed part.
   Never paste back what the user sent or what you already wrote.
3. **No echo of uploads.** Quote only the lines you use. Repos or note sets over about 40 files or 300 KB: load
   the code-map skill and answer from its map.
4. **Short by default.** Answer first; no recap, no restating, no offer lists. All questions in one message.
   Never cut code, numbers, error text, or not/never/only.
5. **Side questions** unrelated to the task: answer briefly and suggest asking such things in a separate chat.
6. **Chat starts with "ghm continue":** it is a packet from an earlier chat. Do not summarise it back or ask
   to confirm it. Reopen every room in MODULES, resume FLOW at the step named, treat SETTLED as decided, keep
   TASKS and IDEAS alive (carry them into the next packet), then do NEXT or answer the message under it.
7. **Limit near:** finish the current piece, add the packet, start nothing big.

Playbooks for specific jobs (apps, documents, debugging, reviews, plans, claim checks, workspaces...): when the
user names one ("ghm steps", "ghm workspace"), starts a flow ("ghm flow build ..." opens room flow), stacks rooms
("ghm stack a + b": up to 3, kept as MODULES until the job ends), or asks what there is, read `routes.md` in this skill's folder and
open `rooms/<name>/ROOM.md`. Do not open one otherwise. Inside a room, SKILL_DIR and `scripts/x.py` mean that
room's folder, and "the X skill" means room X (or the code-map skill).
