# Blind twins: what do a piece's tests not say, 2026-12-29

Max, 2026-12-26, on the seven strange steps: "I mean both lists of 5 are worth doing don't you think?", then "go even stranger". Step 4: a
Claude that never saw a piece rebuilds it from its tests alone; where the twin acts differently, the tests never said what the piece is
for. The tool is `workshop/bench/twinGHM.py`.

## First four

Picked by `twinGHM.py` from the pieces that were mended on 2026-12-24. The writer was the session that built the tool: it had seen one line
on what each piece does and none of its code. No paid run was made.

| Piece | Tries | Events compared | Partings | What they were |
|---|---|---|---|---|
| `wip.cap` | 1 | 68 | 1 | a new notebook passed the cap: a hole, mended, now in the test |
| `budget.spend` | 2 | 492 | 22, all one question | is reading a paid service's web page a paid call? The piece says no, and is right |
| `packet.fix` | 1 | 104 | 2, one question | is a script that is not there a command? The piece says no, and is right |
| `route.dupspawn` | 1 | 64 | 0 | |

- The same thing in other clothes (PowerShell, a cd, a helper, a second stop, Windows paths) parted no twin from its piece. All partings
  came from the events the twin's writer had noted as guesses. So the page now asks for those: they are worth more than any list of ours.
- Reading `wip.cap` for the first fault showed a second: two sessions at work in one folder wiped each other's count. Mended and tested.
- With the mend taken out again and its test line deleted, the kept twin alone made the gate red.

## Not shown

- Four small pieces. A twin written by another model may read a test another way. `build --pay` has Haiku write them: not run.
- A writer who had seen one line about each piece is not fully blind.
- 19 of 346 pieces can have a twin as it is: their test goes through `reply()` alone, and they wake by themselves.
