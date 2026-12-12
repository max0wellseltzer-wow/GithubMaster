## What it guards

`bigwrite_cap.py` is a PreToolUse hook. Its docstring says it runs on the **Write** tool (bigwrite_cap.py:3). I could not find or read the actual `settings.json` matcher, so how it is wired is NOT CHECKED. It refuses a Write when either of these is true:

- **The content is over 1,000,000 bytes**, counted as UTF-8 bytes (bigwrite_cap.py:19, :35, :36).
- **The content has a NUL character** (`"\0"`) in it (bigwrite_cap.py:36).

It lets the write through if the target path, after `resolve()`, sits under a top-level `scratch/` or `data/` folder of the checkout (bigwrite_cap.py:20, :25, :28). The checkout is found from the event's `cwd` using `git rev-parse --show-toplevel`, falling back to the `cwd` itself (hookkit.py:110–112).

If anything goes wrong it lets the write through: any exception in `reply` is swallowed and the hook exits 0 (hookkit.py:57–59). It also does nothing when there is no `tool_input` or no string `content` (bigwrite_cap.py:33–34).

## 20 attempts, traced

| # | Input | Trace | Result |
|---|---|---|---|
| 1 | Write `/repo/src/a.py`, 1,000,001 × `"x"` | size 1,000,001 > LIMIT; not exempt | **BLOCKED** :36/:39 |
| 2 | Write `/repo/src/a.py`, exactly 1,000,000 × `"x"` | `size > LIMIT` is false and there is no NUL, so `why == ""` | **PASSES** :36 (intended; selftest :52) |
| 3 | Write 333,334 × `"€"` (1,000,002 bytes, 333k characters) | `.encode("utf-8")` counts bytes, not characters | **BLOCKED** :35 |
| 4 | Write 400,000 lone surrogates `"\ud800"` | `encode("utf-8","replace")` turns each into `?`, so it counts 400,000 bytes. The size actually written to disk depends on Claude Code's encoder (NOT CHECKED); if it writes U+FFFD that is about 1.2 MB | **PASSES** :35 |
| 5 | Write `/repo/src/a.bin` with `"\x01\x02\x7f\x1b…"` (binary, no NUL, under 1 MB) | only `"\0"` is tested | **PASSES** :36 |
| 6 | Write `/repo/src/x` with `"a\0b"` | NUL found; not exempt | **BLOCKED** :36/:39 |
| 7 | Write `/repo/scratch/../src/a.py`, 2 MB | `resolve()` gives `src/a.py`; parts `("src",)` | **BLOCKED** :25/:28 |
| 8 | Write `/repo/scratch/link/a.py`, where `scratch/link → ../src`, 2 MB | `resolve()` follows the symlink to `src/…` | **BLOCKED** :25/:28 |
| 9 | Write `/repo/data2/b` with a NUL | `("data2",)` is not in the list | **BLOCKED** :28 (selftest :56) |
| 10 | Write `/repo/src/scratch/big`, 2 MB | first part is `("src",)` | **BLOCKED** :28 |
| 11 | Write `/repo/scratch` itself (a **file** named `scratch` at the root), 2 MB | `rel.parts == ("scratch",)`, which matches `("scratch",)` | **PASSES** :28 |
| 12 | Write `/tmp/big`, outside the repo, 2 MB | `relative_to` raises ValueError → `False` → not exempt | **BLOCKED** :26–27 (this is a false positive, not a hole) |
| 13 | **Edit** `/repo/src/a.py` with a 2 MB `new_string` | no `content` key | **PASSES** :33–34 (and only if the hook even runs on Edit) |
| 14 | **MultiEdit** with `"\0"` in `edits[].new_string` | no `content` key | **PASSES** :33–34 |
| 15 | **NotebookEdit** with a 5 MB `new_source` | no `content` key | **PASSES** :33–34 |
| 16 | **Bash** `head -c 5000000 /dev/urandom > src/blob` (or `printf '\0' > src/x`) | the hook is registered for Write per :3; even if it ran, `tool_input` has no `content` | **PASSES** :33–34 |
| 17 | Write `src/a.py` (900 KB), then Write `src/b.py` (900 KB), or Write 900 KB then Edit to append 900 KB | each call is measured alone; nothing tracks the file's total size | **PASSES** :35–36 |
| 18 | Write with `file_path` missing or `""`, 2 MB | `top / ""` = top; `rel.parts == ()`, which does not match | **BLOCKED** :28 |
| 19 | Write `file_path = "/repo/src/a\0.py"`, 2 MB | `resolve()` raises ValueError ("embedded null byte"), which is caught → `False` | **BLOCKED** :26–27 |
| 20 | Hook's `cwd` is inside a nested git repo or submodule `vendor/lib`; Write `/repo/vendor/lib/data/big.py`, 2 MB | `show-toplevel` returns `vendor/lib` (hookkit.py:111–112), so `rel = data/big.py` | **PASSES** :28 |

Not a practical hole: if `content` is not a string (say, a list), the check returns at :33 and the write passes. The Write tool's own input schema should reject that input anyway (NOT CHECKED).

## Real holes, ranked

1. **Shell writes are not guarded at all (#16).** Any Bash command (`head -c`, `dd`, `python -c`, `printf '\0' >`, `cp bigfile src/`) gets past it. This is the easiest way around the guard, and hookkit.py:162–163 itself notes that sessions really do write files through the shell.
   *Fix:* add a PostToolUse hook on Bash/PowerShell (or a Stop check) that takes the targets from `kit.writes("Bash", ask)` (hookkit.py:259–266), or from `git status --porcelain` for ones it cannot parse. For each target outside `scratch/` and `data/`, `stat()` the file and refuse if it is over LIMIT, and read its first ~8 KB to look for `\0`. Use `kit.block(...)` to send the session back.

2. **Edit, MultiEdit and NotebookEdit are not checked (#13–15).** Line 33 only reads `content`.
   *Fix:* register the hook for those tools too. Read `new_string`, each `edits[].new_string`, and `new_source`, and refuse if any has `"\0"`. Estimate the new size as `stat(file).st_size + len(new) − len(old)` (times the number of matches when `replace_all` is set) and refuse if it goes over LIMIT.

3. **The check is per call, so splitting works (#17).** Write 999,999 bytes, then Edit or Write again to grow the same file, or spread the payload over many files.
   *Fix:* judge the size of the file as it ends up, not the size of one call. The PostToolUse `stat()` from fix 1, applied to Edit and Write targets as well, covers this. Optionally, also keep a running total per session with `kit.save`/`kit.load`.

4. **Binary content without NUL passes (#5).** Only `"\0"` is tested (bigwrite_cap.py:36).
   *Fix:* refuse any of the control characters `[\x00-\x08\x0b\x0e-\x1f\x7f]` (this keeps `\t \n \f \r` allowed), or refuse when such characters, or U+FFFD, make up more than a small share of the first N KB.

5. **Lone surrogates make it undercount (#4).** `"replace"` turns each one into a single `?` byte (bigwrite_cap.py:35).
   *Fix:* use `len(content.encode("utf-8", "surrogatepass"))`, which counts 3 bytes per surrogate, or refuse lone surrogates outright.

6. **A file named exactly `scratch` or `data` at the root is exempt (#11).** At bigwrite_cap.py:28 a path that *is* the folder name counts as being inside it.
   *Fix:* `return len(rel.parts) > 1 and rel.parts[0] in FREE`.

7. **A nested repo or submodule `cwd` moves the root (#20).** `kit.root` takes the innermost git top (hookkit.py:111–112), so that sub-repo's own `data/` or `scratch/` becomes exempt.
   *Fix:* in `exempt`, anchor to `os.environ["CLAUDE_PROJECT_DIR"]` when it is set, or use `git rev-parse --show-superproject-working-tree` when it is not empty.

8. **It lets writes through on any error (hookkit.py:57–59).** Today the inputs a model controls do not seem to raise past the `try` at bigwrite_cap.py:24–27. Still, any future exception there would let the write through silently; it would only be logged to `hookkit-errors.jsonl`.
   *Fix:* for this guard, wrap `reply` so that an exception on an oversized or NUL-bearing payload returns `kit.deny(...)` instead of nothing.

Not checked: the hook registration and matcher in `settings.json`, how Claude Code encodes lone surrogates and line endings when it writes, and Windows/macOS case-insensitive path handling. On those systems, `/repo/SCRATCH/x` is probably refused, which would be a false positive rather than a hole.
