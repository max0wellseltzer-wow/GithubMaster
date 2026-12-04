I found no high or medium issues in `loadout/checks/claims/claims.answers/claims_answers.py`. The file has no shell call, `subprocess`, `eval`/`exec` or unsafe deserialisation. Its normal hook path writes no files, and nothing in it holds a secret. I found four low or informational items, listed below.

## What I checked

| Area | Result | Evidence |
|---|---|---|
| Shell injection / subprocess / eval | **Clean.** The only imports are `json`, `re`, `sys`, `pathlib` and `hookkit`. There is no `subprocess`, `os.system`, `eval` or `exec` in the file. | claims_answers.py:17-24 |
| Deserialisation | **Clean.** Only `json.loads` is used on transcript lines, and it is wrapped in `try`/`except ValueError`. There is no pickle, yaml or marshal. | claims_answers.py:51-54 |
| Path traversal | **Low risk.** The only path it opens comes from the event's `transcript_path`, and it only reads that file. Details in finding 1. | claims_answers.py:82 |
| Files written | **Clean in hook mode.** `reply()` writes nothing. Only `--selftest` writes, to `t.jsonl` inside `kit.sandbox()`, which is `tempfile.mkdtemp(prefix="hookkit-")`. | claims_answers.py:93,109-110,114; hookkit.py:292-293 |
| Secrets in code or logs | **Clean.** The file holds no credentials. Its output is the owner's own question text, cut to 120 characters, sent back to the same session. | claims_answers.py:87-88 |
| Errors and logging | Any exception goes up to `kit.run`. That function catches it and writes the error's type and message, cut to 300 characters, to `hookkit-errors.jsonl` in the git folder. It does not log transcript content. | hookkit.py:51-58,72-77 |
| Import path | `sys.path` is prepended with the script's own folder and `loadout/kits`, so `hookkit` loads from beside the script. | claims_answers.py:22-24 |

## Findings

### 1. `transcript_path` is read without checking where it points (Low)
- **Location:** claims_answers.py:82
- **How it is reached:** The Stop hook event JSON comes in on stdin (hookkit.py:40-45). From there, `reply(ev)` calls `Path(str(ev.get("transcript_path"))).read_text(...)`. The path is not restricted to a set folder.
- **Impact:** The hook only reads the file. Text from it reaches the output only if a line parses as a `user`/`queued_command` entry that contains a `?` (claims_answers.py:32-44, 71, 87-88). Anyone who controls the event can already read files, so the exposure is minimal. There is also an oddity: when the key is missing, `str(None)` gives `"None"`, so the hook tries to open a file called `None` in the current folder. `hookkit.transcript` avoids this with `or ""` (hookkit.py:180).
- **Fix:** Use `kit.transcript(ev)` instead of reading the file yourself. Alternatively write `ev.get("transcript_path") or ""` and return `None` when it is empty. If you want a hard limit, also require the resolved path to be under `~/.claude/projects`.

### 2. A transcript that is not valid UTF-8 skips the hook (Low, fails open)
- **Location:** claims_answers.py:81-84
- **How it is reached:** `read_text(encoding="utf-8")` raises `UnicodeDecodeError` on bad bytes. That error is a `ValueError`, not an `OSError`, so the `except OSError` at line 83 does not catch it. It goes up to `run()`, which swallows it, logs it (hookkit.py:57-58), and exits 0. The check is skipped without notice.
- **Impact:** The hook fails open and the owner's question check does not run. The log entry holds only the codec message, not transcript content.
- **Fix:** Add `errors="replace"`, as hookkit.py:180 does, or use `kit.transcript(ev)`.

### 3. The question regex can run slowly on very long lines (Low, slowdown only)
- **Location:** claims_answers.py:29 (`[^?.!\n]*\?`), used at :71
- **How it is reached:** Through owner prompt text. A very long run of characters with no `?`, `.`, `!` or newline makes `findall` take roughly quadratic time, because the match is retried from each starting point and fails each time. The worst case is a slow Stop hook. Nothing can be executed this way.
- **Fix:** Cut each prompt before matching, e.g. `words[:20000]`. Or split the text on `[.!\n]` first and look for `?` in each piece.

### 4. Selftest temp folders are never deleted (Info)
- **Location:** claims_answers.py:93; hookkit.py:293
- **How it is reached:** Only by running `--selftest`. Each run leaves a `hookkit-*` folder in the system temp directory. Nothing is written outside the temp directory.
- **Fix:** Optional. Call `shutil.rmtree(top, ignore_errors=True)` before `kit.report`.

## NOT CHECKED
- Which `hookkit.py` an installed copy actually loads. I read `loadout/kits/hookkit.py`, but the script loads the copy beside it first (claims_answers.py:23), and I did not check whether the installed copy matches.
- Whether Claude Code makes sure `transcript_path` belongs to the session.
- How `.claude/hooks/` is installed and what its permissions are.
