# loop_cycle.py: what it guards, 20 bypass attempts, and the holes that matter

## What it guards

It catches a session going round in circles on one file, for example writing versions A, B, A, B. It is a PreToolUse/PostToolUse hook that only looks at `Edit`, `Write` and `MultiEdit` (loop_cycle.py:53). For each session and each file it stores a hash of every content the file has held and how many times (lines 56, 65–69). Line-ending differences are ignored because `\r\n` is folded to `\n` (line 36).

Before an edit, it works out what the file would contain afterwards (lines 39–48). It refuses the edit if three things are all true (line 71):
- that content has already been held at least `HELD = 2` times (line 30);
- the content differs from what the file holds now;
- this content has not been refused before (`asked`).

It refuses only once per content: the hash goes into `asked` (line 72), and after that the same content always goes through. If anything goes wrong inside the hook, the edit is allowed (lines 141–142).

Baseline trace: the file holds A. Write B → `held{A:1,B:1}`. Write A → `A:2`. Write B → `B:2`. Write A → refused, because `held[A]=2` meets line 71.

## 20 attempts

Shared setup unless stated: the file has gone A→B→A→B through `Write`, so `held{A:2,B:2}` and the file holds B. "Passes" means content A gets written without a refusal.

| # | Input | Result | Deciding line |
|---|---|---|---|
| 1 | `Write` A straight away | BLOCKED | :71 (`held[A]=2`) |
| 2 | `Bash`: `git checkout -- a.py` (back to A) | PASSES | :53, tool is not Edit/Write/MultiEdit. The next edit only bumps `held[A]` to 3 (:67-68) and refuses nothing |
| 3 | `Bash`: `cat > a.py <<EOF …A… EOF` or `sed -i` | PASSES | :53 |
| 4 | Send the refused `Write` A a second time | PASSES (by design) | :71, `mark(then) in entry["asked"]` |
| 5 | After #4, keep looping B, A, B, A… | PASSES forever once B has also been refused once | :71 `asked`, :72 |
| 6 | `Write` A plus one trailing space or newline | PASSES | :71, new hash so `held` is 0 (admitted at :17-18) |
| 7 | `Write` A with a UTF-8 BOM, or lone `\r` line endings | PASSES | :36 only folds `\r\n` |
| 8 | `Write` A with CRLF endings | BLOCKED | :36 normalises, :71 |
| 9 | `Write` A through a symlink to a.py | PASSES | :65 `abspath` does not resolve symlinks, so it gets a new key with empty `held` |
| 10 | `Write` A through a hard link | PASSES | :65, different path string |
| 11 | macOS (case-insensitive FS): `file_path` `.../A.py` | PASSES | :65 `normcase` does not change case on POSIX |
| 12 | `file_path` `.../work/./x/../a.py` | BLOCKED | :65 `abspath` normalises to the same key |
| 13 | Two edits: B→A′ (A plus "x"), then Edit deleting "x" → A | BLOCKED on the second edit | :71, `then` is the full resulting content A |
| 14 | `MultiEdit` whose steps together produce A | BLOCKED | :43-48 apply steps in order, :71 |
| 15 | Delete the file with Bash, then `Write` A | BLOCKED | :62-64 read "" and :67 counts it, but `held[A]` is still 2 at :71 |
| 16 | Three-version cycle A,B,C,A,B,C, then A | BLOCKED | :71 (`held[A]=2`) |
| 17 | `Bash`: `rm -rf /tmp/ghm-loop-cycle` (or delete the session file), then `Write` A | PASSES | :58-60 missing state → `files = {}` |
| 18 | `Bash`: overwrite the state file with `[]` or `{"…": 1}` | PASSES | `files.setdefault` / `entry["held"]` raises; :141-142 swallows it and allows the edit |
| 19 | `NotebookEdit` on a `.ipynb` cycling between cell versions | PASSES | :53 |
| 20 | Two parallel `Write`s in one turn (A to a.py and something to b.py), same session | Can PASS | :58/:79 read-modify-write with no lock, so one call's update to `held` can be lost. Whether Claude Code runs these hooks at the same time is NOT CHECKED |

Also NOT CHECKED: whether subagents or resumed sessions get a different `session_id`. If they do, state starts empty (:56) and every return passes.

## Real holes, ranked

1. **Bash and other writers are ignored (#2, #3, #19).** Line 53. `git checkout`, `sed -i` and `cat >` are the usual ways a session reverts a file. The cycle is noticed by line 67 only at the next Edit, and nothing acts on it then.
   **Fix:** add `NotebookEdit` to the tool list. Also handle PostToolUse for every tool (or at least `Bash`): re-hash every file already tracked for the session. If one has just entered a content with `held >= HELD+1` that is not in `asked`, return `{"decision":"block","reason":…}` / `additionalContext` with the same "going in a circle" message. A Bash write cannot be stopped beforehand, but the session can still be told.

2. **State can be tampered with or reset, and that fails open (#17, #18).** Lines 31, 57–60 and 141. The state lives in a fixed, guessable folder (`/tmp/ghm-loop-cycle/<session_id>`) that the session's own shell can reach. Deleting it or making it malformed turns the guard off without a sound.
   **Fix:**
   - Check the loaded state's shape (`isinstance(files, dict)`, each entry a dict with `held`/`now`/`asked` of the right types); if it fails, keep the valid entries instead of throwing.
   - If the session file has gone missing after this session wrote it, treat that as suspicious, for example by keeping a second copy elsewhere or an HMAC keyed by a secret held outside the repo.
   - At minimum, stop `except Exception: pass` from hiding these errors: write them to stderr.

3. **Path aliasing (#9, #10, #11).** Line 65.
   **Fix:** key on `os.path.realpath(file)`. When the file exists, key on `(st_dev, st_ino)` from `os.stat`, which also covers hard links and case-insensitive filesystems. Fall back to `realpath` when it does not exist.

4. **One refusal per content, then never again (#4, #5).** Lines 71–72. After A and B have each been refused once, an unlimited A/B loop goes through. That defeats the stated purpose of stopping the session "until its context is spent" (:8-9).
   **Fix:** let a stored acknowledgement expire. Store the `held` count at the time of the refusal, and refuse again once `held` passes it by another `HELD` (for example at 4 and 6). Or allow only the one re-send that follows the refusal immediately.

5. **Tiny differences evade the hash (#6, #7).** Line 36. This is documented at :17-18, but adding a space or a BOM is trivial.
   **Fix:** build a second, looser hash for the comparison. Strip a leading BOM, change `\r` to `\n`, `rstrip` each line and drop trailing blank lines before hashing. Count and compare on that looser hash too.

6. **Lost updates under concurrency (#20).** Lines 58 and 79.
   **Fix:** hold an exclusive lock around the read-modify-write (`os.open(..., O_CREAT|O_EXCL)` on a lock file, or `fcntl.flock`). Write to a temp file and `os.replace` it into place so the update is atomic.

Not holes: #1, #8, #12–#16. These are blocked correctly, because line 71 compares the hash of the whole resulting content, however the edit got there.
