<!-- ghm room workspace: SKILL_DIR below means this folder, rooms/workspace/ inside the ghm skill -->
# workspace: one Project per long goal, with a state file that survives chats

Free accounts get up to 5 Projects. Project content is cached and "counts less against your limits when reused"
(support.claude.com, usage best practices). Free has no chat search and no project RAG, so every project file is
read whole: keep files few and small. This room turns one Project into a workspace where every chat starts with
ghm on, knows the goal, and does not reopen settled questions.

## Set up (once per goal)

Give the user these steps, filled in with their goal:

1. Claude home, **Projects**, **Create project**. Name it after the goal.
2. **Project instructions**, paste:
   ```
   At the start of every chat, load the ghm skill from ghm-free.
   Read STATE.md before answering. Never contradict its Settled list without new evidence.
   When the user says "save state", write the full new STATE.md as a downloadable file.
   ```
3. Run step "Save state" below once to make the first STATE.md, download it, and add it to the project's files.
4. Put stable reference files there too (specs, a style guide, the code-map bundle from the code-map skill), never
   chat logs. Keep the total under about 30k tokens; ask the token-count-estimate room when unsure.

## STATE.md (keep it under about 1,500 tokens)

```
# STATE: <goal in one line>   updated <date>
## Goal and done-when
## Now: the next 1-3 steps
## Settled (do not reopen without new evidence): decision - why - what would reopen it
## Facts with dates: fact - true as of <date> - recheck <when>
## Open asks: ask - status
## Words: term - meaning
```

## Save state (user says "save state", or before the chat gets long, or at 85% usage)

1. Merge this chat's new decisions, facts, asks and next steps into the current STATE.md. Drop what is done and no
   longer matters; keep Settled entries.
2. Write the whole file to `/mnt/user-data/outputs/STATE.md` and tell the user: download it, delete the old
   STATE.md from the project files, upload the new one, then start a new chat in the project.
3. Never claim the project was updated: only the user can replace project files.

## Starting a chat in the workspace

Read STATE.md, then answer in one line: "Goal: ... Next: ..." and go on with the user's message. When the message
contradicts a Settled entry, say so in one line before acting.

## Limits

- 5 projects at most: one per long goal; short questions go in normal chats.
- Project files are read in full every chat (cached, cheaper, not free). A big repo or notes set belongs in a
  code-map bundle, not as raw files.
- Memory (on by default) is not exact. STATE.md is the reliable copy.
