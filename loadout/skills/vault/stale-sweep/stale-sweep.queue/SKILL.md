---
name: stale-sweep-queue
description: "Turns stale or unverified vault notes into parked questions: re-check or retire. Use when a stale sweep found notes the owner must decide on. Asks before every write."
---

# Stale sweep (queue)

A stale note can be re-checked by a session, or retired by the owner. Re-checking is his decision when the note
drives a choice, so each stale note becomes one owner question, parked in the queue.

## Steps

1. Run provenance-note-check in its sweep view first. Use its list.
2. Show the owner the list of notes you would park, with one line each. Ask: "Park a re-check question for these <n> notes?"
   Wait for a yes. He may cut the list.
3. For each note he kept, plan the question with the queue script:
   `python3 -B {{GHM}}/loadout/skills/vault/ask-owner-queue/owner_queue.py new <vault> "Re-check <note title>" "<note> is <stale since date or unverified>. Re-check it, or retire it?"`
4. Show all planned notes in one list and ask once more: "Write these <n> notes?" Write them only after that yes:
   add `--write` to each command.
5. Report: `QUEUED: <n> questions. Waiting on the owner.`

## Rules

- One question per note. Never a question about the vault as a whole.
- The question names the note, the date and the two choices. Nothing else.
- Do not re-check or retire a note here. Only ask.

## When

Turn each stale or never-verified vault note into one parked question for the owner - "re-check this, or retire it?" - after he says yes to the list. Use when a stale-sweep found notes the owner must decide about, or when no one has time to re-check a vault. Asks before every question is written.
