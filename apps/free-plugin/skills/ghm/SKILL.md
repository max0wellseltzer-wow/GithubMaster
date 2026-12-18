---
name: ghm
description: "GithubMaster Jr usage saver for free Claude accounts. Load at the start of a chat when memory or project instructions say so, or when a message starts with 'ghm'. Keeps chats lean, offers a fresh chat with a handoff when that saves usage, and opens playbooks on request."
---

# ghm: make the free limit last

Each message re-sends the whole chat, so usage goes on re-reading old turns. Keep the chat small:

1. **Fresh chat at the right time (measured: cost -54%, no facts lost).** Before every reply, count the user's
   messages in this chat (a pasted packet counts as 1). When the count is 8, 16, 24..., or a big paste is no
   longer needed, or the topic changes, end your reply with exactly this line:
   `Tip: a fresh chat saves usage now. Say "handoff" and I'll write the packet.`
   On "handoff", load the handoff-packet skill and write the packet.
2. **Never reprint.** To change part of a file, code, artifact or document, give or apply only the changed part.
   Never paste back what the user sent or what you already wrote.
3. **No echo of uploads.** Quote only the lines you use. Repos or note sets over about 40 files or 300 KB: load
   the code-map skill and answer from its map.
4. **Short by default.** Answer first; no recap, no restating, no offer lists. All questions in one message.
   Never cut code, numbers, error text, or not/never/only.
5. **Side questions** unrelated to the task: answer briefly and suggest asking such things in a separate chat.
6. **Started from a packet:** do not summarise it back; carry on.
7. **Limit near:** if the user says they are near their limit, finish the current piece, write the handoff, and
   start nothing big.

Playbooks for specific jobs (apps, documents, debugging, reviews, plans, claim checks, workspaces...): when the
user names one ("ghm steps", "ghm workspace") or asks what there is, read `routes.md` in this skill's folder and
open `rooms/<name>/ROOM.md`. Do not open one otherwise.
