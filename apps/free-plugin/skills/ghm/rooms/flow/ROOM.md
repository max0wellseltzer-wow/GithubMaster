<!-- ghm room flow: SKILL_DIR below means this folder, rooms/flow/ inside the ghm skill -->
# flow: run a job as named steps that survive fresh chats

A **block** is one step with a clear end. A **flow** is a list of blocks, with bounded loops, that can include
another flow. A **module** is a room (playbook) kept active for the whole job; modules stack (up to 3). The
position, the modules and the rules ride in the `ghm continue` packet, so a new chat resumes at the same step.

## Blocks
| block | kind | ends when |
|---|---|---|
| goal | think | goal, why, and "done when" written in one line each |
| split | do | the ask is cut into 3-7 one-subject parts, each with its check |
| pick-next | decide | the next open part is named, or the list is done |
| plan | think | the part has 3-7 verb-first steps and a check |
| work | do | the smallest change that does the part is made |
| check | check | the part's check was run or walked through; result stated |
| attack | check | the strongest counterexample or failure case was tried (room stress-test) |
| decide | decide | PASS (go on), AGAIN (loop), or DROP, with one reason |
| save | carry | the result is given as a file or block the user can keep |
| retro | think | what took longest, what was redone, what the user corrected: one line each |
| handoff | carry | the `ghm continue` packet is written |

## Ready flows
- **build** (apps, documents, code): goal > split > loop max 5 until pick-next:done [ pick-next > plan > work > check > decide ] > save > handoff
- **decide** (a choice): goal > option-map room > attack > decide > save
- **write** (an essay, post, letter): goal > plan > work > attack (avoid-ai-writing room) > decide > save
- **learn** (a topic): goal > split > loop [ pick-next > explain room > check (quiz the user) ] > save
- **fix** (a bug): goal > debug-root-cause room > work > check > decide > save
- **create** (art, stories, songs, designs, videos, games: anything made in pieces that must match): goal > canon room > loop [ pick-next > plan > work > check (against CANON) > decide (the user picks; record MADE, Rejected and any taste) ] > save > handoff
- **design** (posters, logos, social posts, slides, brand sets): goal > canon room (Principles, Look, sizes) > loop max 5 [ 2-3 directions as sibling branches (artifact-build, SVG) > check (design_check.py against CANON) > decide (the user chooses one, drops the rest with a reason: canon.py mark) ] > save (exports + CANON.md) > handoff
- **video** (promos, reels, explainers, music videos): goal > canon room (Work: aspect, fps, length; Look; Sound: track, BPM) > shots (Shots list + storyboard artifact, one frame per shot) > loop max 5 [ cut as a branch > work > check (canon.py check: shots in order, no gaps, sum to length; Look and Words line by line) > decide ] > save (edit list, prompts, CANON.md) > handoff

User commands: `ghm flow build <goal>` starts a flow; `ghm flow` shows where we are; `ghm flow next` does the next
block; `ghm flow compose plan > work > check x3 > save` makes a custom flow (`x3` = loop max 3);
`ghm stack artifact-build + stress-test` makes those rooms modules for the rest of the job.

## Running
- Start: write the flow as one line with the current block in [brackets], then do that block.
- Each reply: do one block (or several quick ones), end with one status line:
  `FLOW build: step 4/9 check (loop 2/5) | next: decide`.
- A loop stops at its max even if not passed: say so and go to the step after the loop.
- Modules: open each listed room once per chat and follow it inside the blocks it fits.

## In the packet (the door writes these lines when a flow or modules are active)
```
FLOW: build: step 4/9 check (loop 2/5) | rest: decide > save > handoff | parts done: 2 of 4
MODULES: artifact-build, stress-test
```
In the new chat: reopen the MODULES rooms, rebuild the flow from the FLOW line, and do the step named.
