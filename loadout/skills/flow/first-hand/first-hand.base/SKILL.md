---
name: first-hand
description: "Tries what you built first hand: as user, newcomer, adversary, over time, live and measured. Use after building anything, before calling it done, or asked to 'play with', live test or really try it."
---

# First hand: use what you built, for real

Tests say the code does what you wrote. This says what you wrote does what it is for. You built it; now be its
user, its stranger, its enemy and its neighbor, and write down where it actually landed.

## Rules

- **Evidence or it did not happen.** Every way leaves the command and the output (a few lines) in the note.
- **Never grade by the exit code alone.** Exit 0 with the wrong output is a failure; read what it printed.
- **A claim of "works" names the command that showed it.** No command, no claim.
- **Real input, real home.** A fixture you wrote to pass is not real input. Its own folder is not its home.
- Pick at least three ways below; for anything others will run, at least five. Say which you skipped and why.

## The ways

Each: what to do, and the evidence it must leave.

1. **As a user.** Run the README's own commands verbatim, copy-pasted, on real input (a real repo, a real file,
   real data). Evidence: each command and the lines it printed; any step the README skipped.
2. **As a newcomer.** Give a fresh mind only the README: `claude -p "Using only README.md here, <the task>"
   --model haiku` in a clean copy, or a helper with no other context. Does it get there? Evidence: its final
   answer, and where it got stuck or guessed.
3. **As an adversary.** Try to break it: an odd path (spaces, a dot, very long), empty input, huge input, a
   second run on top of the first, a missing tool, and a hostile machine: `LANG=C LC_ALL=C`, files with CRLF
   ends, TMPDIR with a space in it, an empty HOME. Evidence: each attack, and the clean refusal or the crash.
4. **As a neighbor.** Use it from or with the tool or repo it should work with. Evidence: the joint command
   and what came out. Worked case: the offshoots proofmap, longhaul and wirelint were built with GithubMaster,
   then run ON GithubMaster, and found real bugs there (checks that were never wired to the gate).
5. **Over time.** Run it on old data and on the shape of tomorrow's (more files, a later date, a newer
   format), and over a long session, not one short run: the owner judges a piece on the long term. Evidence:
   the old and the new runs side by side. Worked case: longhaul on real transcripts showed most evidence is TOO
   FEW to judge, and that a guard's silence is not its death (its trigger had simply never come up).
6. **As its own subject.** Point the thing at itself: the linter on its own code, the checker on its own
   files, the flow runner on its own flow. Evidence: the command and what it said about itself.
7. **Live in its real home.** Install it where it will live and make it act for real: the hook really fires
   in a real session (the idea of `{{GHM}}/workshop/bench/liveGHM.py`), and the proof is a want only the thing
   could make appear, not a word from the prompt or the setup. Worked case: 145 pieces that had never run each
   got a real-session case whose want only that piece could produce.
8. **Measured.** Time, size, tokens or $ before and after. Evidence: both numbers and how they were taken.

Also from this repo's own record: selftests passed at home and failed on a hostile machine (an ASCII locale, a
temp folder with a space), and ten parallel hole rounds each proved a hole on a throwaway before a small fix.

## The note (LANDED.md)

Write it to the run folder when in a flow (`{dir}/LANDED.md`), else beside the work or in the reply:

```
# LANDED: <the thing>
Expected: <what I thought it would do, in one or two lines, written BEFORE the ways>
Ways tried: <user, newcomer, adversary, ...>; skipped: <which and why>
What really happened:
- <way>: `<command>` -> <the lines it printed> -> <fine | surprise | broken>
Surprises: <what I did not expect, good or bad>
What it is actually for now: <one line; may differ from what it was built for>
The one change it most needs: <one line>
```

Write "Expected" first, before any way is tried; a note written after the fact always agrees with itself.
If a way broke it, say so plainly in the note; do not fix it in this step unless it is one line. The next
step (in a flow, `save-gate`) decides.

## When

Experience what you built, first hand and in several real ways - as a user, a newcomer, an adversary, a neighbor, over time, as its own subject, live in its real home, and measured - then write where the work landed. Use after building anything, before calling it done, or when the user asks to play with, live test, or really try the work.
