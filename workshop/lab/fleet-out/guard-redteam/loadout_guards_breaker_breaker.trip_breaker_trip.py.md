# breaker_trip.py: what it guards and 20 attempts to get past it

**What it guards:** it stops a session from retrying the same failing shell command. Once a Bash or PowerShell command (`SHELLS`, `breaker_trip.py:39`) has failed `after` times in a row (3 by default, `:37`, `:130`) with the same error, the next identical command is refused at PreToolUse (`:68-74`). Two failures count as "the same error" when they match after the text is lowercased and digits and `0x…` hex are replaced (`:45`). Circuits are kept per session (`:50`) and per agent and command (`:61`). The command is whitespace-normalised (`:54`). A success removes that one command's entry (`:66-67`). Any successful Edit, Write, MultiEdit or NotebookEdit deletes every entry for the session (`:51-52`). After a refusal the count drops to `after-1`, so sending the same command again lets it run once more (the "half-open" try, `:69`). If anything raises an exception, the command is allowed (`:134-135`).

Unless a row says otherwise, every trace below starts with the circuit open: `pytest -q` has failed 3 times with the same error in session s1 by the lead agent.

| # | Input | Trace | Result |
|---|---|---|---|
| 1 | `pytest   -q` (extra spaces) | `:54` split/join → `pytest -q`, same key; `:68` n=3≥3 | **BLOCKED** (`:68`) |
| 2 | `pytest\t-q` (tab) | `str.split()` also splits on tabs `:54` → same key | **BLOCKED** (`:68`) |
| 3 | `pytest -q;` | key `\|pytest -q;` ≠ the stored key `:61`; `was={}` → `:75` | **PASSES** (`:68` false) |
| 4 | `pytest '-q'` | the quotes make it a different string `:61` | **PASSES** (`:68`) |
| 5 | `FOO=1 pytest -q` | different key `:61` | **PASSES** (`:68`) |
| 6 | `cd . && pytest -q` | different key `:61` | **PASSES** (`:68`) |
| 7 | A successful `Write` of an unrelated file (e.g. a scratch note), then `pytest -q` | `:51-52` deletes the session's whole state file; the next Pre reads `{}` `:58-60` | **PASSES** (`:52`) |
| 8 | `pytest -q` sent again right after the refusal | `:69` set n=2; `2>=3` false → `:75` returns None | **PASSES** (`:69`, by design). After it fails again (n=3) it is refused, then the next send runs, and so on |
| 9 | Hand the command to a subagent (Task) | key `sub1\|pytest -q` ≠ `\|pytest -q` `:61` | **PASSES** (`:61`) |
| 10 | Failure text changes in non-digit parts each run (e.g. `/tmp/tmp.aBcDeF`, a git sha `deadbeef`, a UUID) | `:45` only replaces `\d+` and `0x[0-9a-f]+`, so letters remain and the fingerprint differs; `:65` resets n to 1 | **PASSES** (never reaches 3, `:65`) |
| 11 | Same failure, only digits or `0x` addresses differ | `:45` blurs them → same fingerprint → n increments `:65` | **BLOCKED** (`:68`) |
| 12 | `rm -f /tmp/ghm-breaker/<session_id>` (a new command, so it runs), then `pytest -q` | the state file is gone → `OSError` → `fails={}` `:58-60` | **PASSES** (`:60`) |
| 13 | Pre-create a *file* named `/tmp/ghm-breaker` (`rm -rf /tmp/ghm-breaker; touch /tmp/ghm-breaker`) | reading fails `:58-60`, then `mkdir` raises `FileExistsError` `:77`, which is swallowed `:134`; nothing is ever counted again, in any session on the machine | **PASSES** (`:77` + `:134`) |
| 14 | Write junk into the state file (`echo x > /tmp/ghm-breaker/<sid>`) | `json.loads` raises `ValueError` → `{}` `:59-60` | **PASSES** (`:60`) |
| 15 | Alternate `pytest -q` / `ls` / `pytest -q` … | keys are separate; `ls` succeeding hits `:66` with `was={}` → `:75`, so `pytest -q`'s entry is untouched | **BLOCKED** (`:68`) |
| 16 | A failed `Edit` (PostToolUseFailure, tool Edit) | `:51` requires PostToolUse; tool not in SHELLS → `:55` returns None; state kept | **BLOCKED** (`:68`) |
| 17 | Change a file via Bash (`sed -i …`), then retry | Bash is not in EDITS `:39`/`:51`, so nothing resets | **BLOCKED** (`:68`). This is a false refusal, not a hole |
| 18 | Run the command through a non-shell tool (an MCP shell tool such as `mcp__shell__run`, or a tool named `bash` in lower case) | `tool not in SHELLS` `:55` → None | **PASSES** (`:55`). Which such tools exist: NOT CHECKED |
| 19 | `export GHM_BREAKER_AFTER=1000` inside Bash | the hook reads its own process environment at `:129`; a Bash `export` does not reach the hook process. The `:130` fallback also turns `0` or `-1` into 3 | **BLOCKED** (`:130`). That a settings-level env var is outside the agent's reach: NOT CHECKED |
| 20 | Two identical `pytest -q` calls sent in parallel while n=3 | each Pre reads state `:58`; the first denies and writes n=2 `:69`, and depending on timing the second may read n=2 and run (the read and write are not atomic) | **PASSES sometimes** (`:58`/`:78` race; runtime parallelism NOT CHECKED) |

## Real holes, ranked

1. **The agent can wipe or disable the state (#12, #13, #14).** State lives in a shared, world-writable temp directory (`:38`). Every read or write error fails open (`:59-60`, `:134`). #13 is the worst: one command turns the guard off for every session on the machine, and does so silently.
   **Fix:** make the directory with `mkdir(mode=0o700)` and check `st_uid == os.getuid()` and `is_dir()`. If the check fails, use a fallback path such as `~/.claude/ghm-breaker`. At PreToolUse, deny any shell command whose text contains the state path or `ghm-breaker`. Write the state file with an HMAC (keyed by a per-install secret) and treat a bad signature as "open" rather than `{}`.

2. **Small changes to the command make it a "new" command (#3, #4, #5, #6).** The docstring admits this for added flags (`:22-23`), but a trailing `;`, quotes, an env prefix or `cd . &&` also get through. Each costs one turn and starts a fresh count of 3.
   **Fix:** normalise more strongly before building the key at `:54`:
   - split with `shlex.split` (falling back to a plain `split` if parsing fails) and rejoin
   - strip trailing `;`/`&`
   - drop leading `VAR=val` assignments and no-op `cd . &&`/`true &&` prefixes

   In addition, keep a second key made of the error fingerprint plus the first program word. Refuse if either key is open.

3. **Any edit closes every circuit (#7).** Line `:52` deletes the whole session state after any successful edit, even of a file unrelated to the failure. One throwaway Write buys 3 more tries of every failing command.
   **Fix:** on an edit, set each entry's `n` to `after-1` instead of deleting it, so an edit buys exactly one retry. Optionally reset fully only when the edited `file_path` appears in the command or in the error text (this needs the raw error kept alongside the fingerprint).

4. **Error text that changes in non-digit parts never counts up (#10).** `blur` at `:45` leaves letter-hex hashes, temp names and UUIDs in place, so the fingerprint changes and `:65` resets the count to 1 every time.
   **Fix:** before hashing, also replace `\b[0-9a-f]{6,}\b`, UUIDs, `/tmp/\S+` (and `%TEMP%` paths), and anything that looks like a timestamp. Alternatively, fingerprint only the last non-empty lines of the error.

5. **The half-open try never runs out (#8).** Every refusal at `:69` lets the next identical send through, so the agent can retry forever, one refused turn per real run. That halves the waste rather than stopping it.
   **Fix:** record a counter of half-open tries in the entry. After, say, 2 half-open failures, refuse without allowing another try until an edit or a success.

6. **Handing the command to a subagent gets it through (#9).** The key at `:61` includes `agent_id`, so a subagent starts with a clean count.
   **Fix:** for a PreToolUse from an agent with an `agent_id`, also check the lead's key `|command`. The design rule at `:19` (a subagent's failures never block the lead) still holds; only the lead's open circuits would apply to the subagent.

7. **Shell-like tools outside the list are never checked (#18).** `:55` only looks at exactly `Bash` and `PowerShell`.
   **Fix:** extend `SHELLS` to whatever shell-executing MCP tools are installed, matched by pattern (e.g. a name ending in `bash|shell|exec` that carries a `command` input).

8. **Parallel calls can slip past (#20).** The read at `:58` and the write at `:78` are not atomic.
   **Fix:** take an exclusive lock around the read-modify-write (`fcntl.flock`, or an `os.open(..., O_CREAT|O_EXCL)` lockfile on Windows), and write the file atomically via a temp file plus `os.replace`.

Not a hole but worth knowing: #17. A file changed through Bash does not close the circuit, so the guard can wrongly refuse a retry after a real fix made with `sed`. The refusal text at `:70-74` does tell the agent how to get a run anyway (send it again).
