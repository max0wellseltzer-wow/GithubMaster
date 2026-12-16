---
name: keep-going-when-blocked
description: "When a path is blocked, a tool or feature is missing, or the chat cannot do exactly what was asked, finds and delivers the still-possible version of the work instead of stopping to ask the user to fix it. Use when the user says 'don't stop', 'keep going', 'finish it', 'just do it', 'I told you already', or after the assistant said 'I can't do that' or 'please enable X'."
---

# Keep going when blocked

Reporting a block and asking the user to clear it is stopping, and it hands the responsibility to the user. A standing "do not stop" instruction outranks a generic "I can't" reflex.

## Before any stop or question

1. Re-read the user's latest standing instruction. If it says keep going, you may not end the turn on a status report while work remains.
2. Ask what part of the goal is still reachable inside the limits you have (no file access, no web, no running code, a size limit). Do that part now.
3. Turn the limit into the deliverable's form. Cannot run the code: write it complete, with the exact command and the expected output. Cannot edit the file: give the finished file or a full replacement section. Cannot search: give exact search terms and what each result would mean. Cannot do it all in one reply: finish the first complete slice and name the next one.
4. Make the deliverable executable by itself: exact names, values, steps and texts, so the user can use it with no further question.
5. Never ask the user to toggle a mode, approve a step they already ordered, or repeat an instruction. Do not ask the same question twice.

## When something truly cannot be done

Say it in one line, give the closest thing that can be done, and deliver that. A real limit is stated once, with the workaround attached, never as the whole answer.

## Do not use to

- Cross a safety limit or act against the user's stated wishes.
- Invent facts to fill a gap: label assumptions and continue.

Adapted from GithubMaster harness stay-on-goal/never-hand-back-a-block.md
