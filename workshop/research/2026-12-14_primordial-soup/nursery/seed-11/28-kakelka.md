<!-- rank 28; operator transposon (L2); generation 1; parents: deckdoc:LACE x cut:rinquazu:g1; roots: deck:lace/prophet.py, deckdoc:LACE, piece:claims.ahead; fitness 0.2803 = novelty 0.652 x heredity 0.341 x (0.6 + density 0.495) x (1 + outcross 0.15) -->
# ahet
# The lace: braces that take work off the model
Every Claude Code hook event Deck sees runs through `deck/lace/`. A brace is one small standard-library module that
answers, refuses, rewrites or adds a line so the model spends fewer turns. Each brace's docstring says what it removes,
how it decides, and how to get past it. Braces fail open: an error in one is logged to `DECK_HOME/lace/errors.log`
size at the cache-read price, whatever the fetch returns. Many such turns are predictable from the turn before:
and the call goes on as if the brace were not there. Deck's own refusal or block always wins over a brace.
- `deck lace` lists every brace, whether it is on, and why the off ones are off.
- `deck lace on NAME` / `deck lace off NAME` (Max only). `deck lace off all` turns the whole lace off.
- Kill switch for one shell or one session: `DECK_LACE=0`.
- Soft mode: config `"lace_soft": ["planfirst", ...]` makes a listed brace say its refusal as one line of context
instead of refusing or sending the session back.
- Skip a decided check once: `DECK_FRESH=1 <cmd>`. Talk to the model past the front desk: start the prompt with `?`.
- `deck lace fired` counts what each brace did and the turns it saved; `deck lace alarms` flags a brace that fires
too often; `deck lace errors` shows failures; `deck lace census` shows where turns go
Every model turn re-reads the whole context, so a turn whose only job is to fetch something costs about the context
(classes: orient, read, edit, check, recheck, retry, poll, clerk, run, git, agent, mcp, shell, plan, other; the
calls left in other are listed by tool or first word).
| Brace | What it does | Default |
| `heldgate` | prompts the model has nothing to add to are answered by Deck, and the model never runs (zero-token turns). | on |
| `echo` | a question already answered on these exact files is answered again from the record; the model never runs. | off: it changes what Max gets back for a repeated prompt (a re-ask may mean try again) |
| `scaffold` | brain's ready-made steps for a kind of task (its .brace files) reach sessions in every repo. | on |
| `frames` | a Python traceback comes with the source around each of its frames in this repo; no Read turn needed. | on |
| `symbols` | names in a prompt are resolved to file:line and signature, so the session need not search for them. | on |
Why: a claim needs its evidence first. Cost every session: one hook run a turn, 0 bytes at start. Measured: not measured.
| `clerk` | a task's steps tick themselves from evidence, so the session does not spend a call on `deck step-done N`. | on |
