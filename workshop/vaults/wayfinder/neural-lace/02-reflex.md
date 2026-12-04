type: spec
status: open
blocked-by: none

## Question

Can code answer a prompt with no model request at all, and what does that save on a real run?

Answered by a real run: `claude -p "<a reflex phrase>" --output-format json` in a sandbox repo with the hook
installed must show the command's output and report no model request (no `usage`, or zero tokens), against the same
prompt without the hook. Made 2026-12-04 by makeGHM.py.

## Spec (the piece to build: `loadout/kits/find/route/route.reflex`, script `reflex.py`, a hook on hookkit)

Make it with `python -B workshop/build/makeGHM.py piece kits/find/route/route.reflex "<one sentence>" --hook UserPromptSubmit`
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
