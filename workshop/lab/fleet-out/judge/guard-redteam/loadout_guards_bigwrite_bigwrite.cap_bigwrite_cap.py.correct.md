## Claim check: bigwrite_cap.py red-team report

I found the cited files at `loadout/guards/bigwrite/bigwrite.cap/bigwrite_cap.py` and `loadout/kits/hookkit.py`, and checked every path:line the report cites against them.

**Claims that hold up:**
- **Docstring says "PreToolUse hook (Write)":** confirmed at bigwrite_cap.py:3. The report correctly marks the settings.json wiring as NOT CHECKED.
- **The rules:** `LIMIT = 1_000_000` (:19), `FREE = ("scratch", "data")` (:20), `resolve().relative_to(...)` (:25), the `ValueError`/`OSError` catch that returns `False` (:26–27), the `rel.parts[:1]` match (:28), the `content` string guard (:33–34), the UTF-8 "replace" byte count (:35), the `> LIMIT` / NUL test (:36) and `deny` (:39). All match.
- **Root lookup:** hookkit.py:110–112 does run `git rev-parse --show-toplevel` and falls back to `start`. One small gap: `start` can also come from `CLAUDE_PROJECT_DIR` or `"."` when the event has no `cwd` (hookkit.py:110). The report leaves this out. That is an omission, not a false claim.
- **Fail-open:** hookkit.py:57–59 swallows the exception and calls `sys.exit(0)`. The error is logged to `hookkit-errors.jsonl` (hookkit.py:62, :75). Correct.
- **Selftest lines:** :52 (exactly at the limit is allowed) and :56 (`data2` lookalike) are correct.
- **Traces #1–#18 and #20:** each follows from the lines above. In particular:
  - #11: `("scratch",)[:1]` matches, so a file named `scratch` at the root is exempt.
  - #12: `relative_to` raises, so the write is blocked.
  - #18: `rel.parts == ()`, so it is blocked.
  - #20: inside a nested repo, `show-toplevel` returns the inner repo, so its `data/` is exempt.
- **Hole 1 citations:** the shell-writing note is at hookkit.py:162–163. `writes()` is at hookkit.py:259–266. `block` exists at hookkit.py:143–144. All correct.
- **Hole 8 citation:** the `try` is at bigwrite_cap.py:24–27. Correct.
- **Fix suggestions** (`surrogatepass` counts 3 bytes per surrogate; `len(rel.parts) > 1`): technically sound.

**False or unsupported claims:**
- **#19 (minor, unsupported):** the report says `resolve()` raises `ValueError` on an embedded NUL. That depends on the Python version's `realpath` behaviour, which I did NOT CHECK. The result (BLOCKED) holds either way. If `resolve()` doesn't raise, `relative_to` succeeds, the first part is `"src"`, and the write is still not exempt. So only the stated mechanism is uncertain.

I found no false claims.

VERDICT: 5 keep
