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
4. Put stable reference files there too (specs, CANON.md from the canon room for creative work, the code-map bundle from the code-map skill), never
   chat logs. Keep the total under about 30k tokens; ask the token-count-estimate room when unsure.

## STATE.md (keep it under about 1,500 tokens)

```
# STATE: <goal in one line>   updated <date>
GOAL: <goal> - WHY: <reason>          DONE WHEN: <test>
KEEP: <standing rules and preferences>
CANON: <for made things: exact design details, or "see CANON.md" (room canon) once it is big>
MADE: piece vN - what and where - accepted / draft / dropped (why)
FLOW: <name: step k/n block (loop i/max) | rest | parts done>     MODULES: <active rooms>
NOW: <current values: numbers, dates, names, references>
SETTLED: decision - why - what would reopen it
TASKS: task - status (todo/doing/blocked/waiting on X)
IDEAS: idea - condition or "maybe later"
FACTS WITH DATES: fact - true as of <date> - recheck <when>
OPEN: questions not yet answered
NEXT: the exact next step
WORDS: term - meaning
```

## Save state (user says "save state", or before the chat gets long, or at 85% usage)

1. Merge this chat's new decisions, preferences, design details, pieces made, facts, tasks, ideas, flow position, modules and next step into the current STATE.md (same lines as the ghm continue packet, so either can restart the work). Drop what is done and no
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
