type: spec
status: closed 2026-12-04
blocked-by: none

## Question

Can code answer a prompt with no model request at all, and what does that save on a real run?

Answered by a real run: `claude -p "<a reflex phrase>" --output-format json` in a sandbox repo with the hook
installed must show the command's output and report no model request (no `usage`, or zero tokens), against the same
prompt without the hook. Made 2026-12-04 by makeGHM.py.

## Spec (the piece to build: `loadout/kits/reflex/route/route.reflex`, script `reflex.py`, a hook on hookkit)

Make it with `python -B workshop/build/makeGHM.py piece kits/reflex/route/route.reflex "<one sentence>" --hook UserPromptSubmit`
and copy moves from `loadout/kits/remember/decide/decide.log/` (a UserPromptSubmit hook on `hookkit.py`).

What it is: a reflex arc. A prompt that code can answer in full never reaches the model. The hooks reference says a
UserPromptSubmit hook that prints `{"decision": "block", "reason": "<text>"}` rejects the prompt, and the reason is
"Shown to the user" and "Not added to context" (mirror: hooks.md, UserPromptSubmit decision control). So the answer
costs no model request: no start context, no turn.

- Table: `.claude/reflexes.json` in the repo (tracked, the owner edits it): a list of
  `{"say": ["status", "what changed"], "run": ["git", "status", "--short"], "why": "..."}`. `say` phrases match the
  WHOLE prompt after lowercasing, trimming and dropping ONE final `?`/`.`/`!` and then ONE final `please`; never a substring, never a
  regex: a reflex must not steal a prompt meant for the model. `run` is an argv list, executed without a shell, in
  the repo root, timeout 20 s, output cut to 4,000 characters (head and tail kept).
- Only commands whose first words are on a read-only allowlist inside the script may run (`git status`, `git diff
  --stat`, `git log`, `git branch`, `ls`, `python -B <a path inside the repo> --selftest|--help|list|catalog|frontier`).
  Anything else in the table is refused at load with one line; the prompt then goes to the model untouched.
- A prompt starting with `claude:` always goes to the model (the escape hatch), and the block message ends with the
  line `[lace reflex: answered by code, 0 model tokens. Start with "claude:" to send it to the model.]`.
- Shipped default table (installed only when the file is missing): status / what changed -> `git status --short`;
  recent commits -> `git log --oneline -10`; which branch -> `git branch --show-current`.
- Idle toll (same hook, second reflex): when the transcript's last assistant line is more than 60 minutes old and its
  `message.usage` shows a prompt over 150,000 tokens, block ONCE (a marker in the git folder, cleared on the next
  prompt) and tell the user: the cache has likely expired, the next request rewrites about N tokens at the write
  price, and `/compact` or `/clear` first is cheaper; sending the prompt again goes through. Evidence for the
  toll: ticket 10 of first-whole-preset (294 idle returns were 10.4% of all cost).
- Every fire appends one JSON line to `lace-ledger.jsonl` in the git folder: time, which reflex, bytes shown.
- Selftest (must be able to FAIL): exact phrase fires and the output is in `reason`; the same words inside a longer
  prompt do not fire; `claude: status` does not fire; a table row with `rm` or a shell string is refused; an idle,
  large transcript blocks once and the second identical prompt passes; a fresh small transcript never blocks.
- Docstring says honestly what is measured (after the live run) and what is not.

## Resolution

Yes. A prompt that equals a listed phrase is answered by code and no model request is made. `route.reflex` is built
(`loadout/kits/reflex/route/route.reflex/reflex.py`, a UserPromptSubmit hook on `hookkit.py`).

- The real run the Question asks for (2026-12-04, cloud container, Claude Code 2.1.336, twin throwaway repos,
  `claude -p "<phrase>" --output-format json`): with the hook, "status", "which branch" and "Recent commits?" each
  came back with num_turns 0, every usage field 0, total_cost_usd 0, in 119 to 145 ms, the result holding the
  command's output. Without the hook, "status" took 2 turns and 53,872 tokens of all kinds (26,902 cache write,
  26,736 cache read, 230 out, 4 in), 3,276 ms. The control ran once. It has not been run again since; the piece
  changed in every attack round after it, and the selftest's hook cases stand in for it.
- What is NOT measured: how often a real session's prompts equal a phrase. Of the 11 prompts typed in the session
  that built this piece, none did. So the saving per fire is real and large; the saving per week is unknown until
  the ledger (`lace-ledger.jsonl`) has counted fires on Max's PC.
- Differences from the Spec, each on purpose: every session has its own idle-toll marker, named by a sum of its
  transcript's path, which names the transcript and the assistant row instead of being "cleared on the next
  prompt": the toll shows once per idle gap, and two sessions in one checkout do not silence each other. A newest
  assistant row that cannot be read means no toll. A command gets no stdin, none of the session's GIT_* variables,
  no network for git, 20 seconds, and is stopped past 1,000,000 bytes of output; a child that leaves its process
  group is named in the answer, not hidden. At most 200 rows are read and 5 refusal lines printed. The table is
  read only as a regular file of at most 64 KB. Nothing is written through a link.
- A limit that stays: the allow list checks the shape of a row. A `python -B <script> list` row runs that script as
  written; listing a script is the owner's trust in it. The selftest pins this.
- Proof: `python -I -B loadout/kits/reflex/route/route.reflex/reflex.py --selftest` prints route.reflex OK. Planted
  bugs (120 drawn by `mutantsGHM.py`, seed 8, 34 of them in the piece's own code): all 34 made the selftest fail.
- Attack rounds by fresh agents on frozen copies: round 7 found one blocking defect here (a flood down one pipe hid a
  child holding the other), round 8 held under both lenses with no blocking finding. What round 8 did find is
  closed (8 planted bugs, all caught): a git row runs only where git has a repository (outside one,
  `git diff --stat a b` compares two files, links followed); the sweep's 4,096-name bound, the hard-link guard on
  the ledger and the link check on paths each have a case that can fail. One stated exception to "once": a toll
  marker more than a day old is cleared at any session's next toll, so a session resumed after more than a day can
  be told once more (a session left for good and one not yet answered look the same).
