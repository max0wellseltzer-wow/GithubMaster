---
name: settings-probe
description: Prove what a permission rule actually does - run one throwaway `claude -p --model haiku` session in a chosen folder, ask it to use one tool on one target, and read the JSON result's permission_denials - BLOCKED (the rule fired), OK (the tool ran, no denial) or UNCLEAR (it never tried; raw text shown). `--expect` turns it into a pass/fail check; `--dry-run` prints the command and starts nothing. Use this whenever a deny or allow line is added or changed in any settings.json, when deny-list-advisor or permission-rot suggests a line, when a session asks "does this deny rule work", when a path form (//c/..., ~/..., ./...) is in doubt, and before telling Max a folder is protected. Pairs with deny-list-advisor, permission-rot and update-config.
---

# settings-probe

## The problem
A deny line reads like a guarantee, but whether it fires depends on the path form, the tool name, the cwd and
which settings file wins. Saying "that folder is blocked" without trying it is answering from memory.

## Procedure
1. `python -I probe.py --tool Read --target C:/path/file --cwd C:/Autotrade --expect BLOCKED` (any tool name:
   Read, Grep, Glob, Bash with a command as the target). Pick a harmless file in the denied folder.
2. Run a control on a file that should be allowed (`--expect OK`) so a BLOCKED is not just a broken probe.
3. UNCLEAR: read the printed raw text; the model may have refused or a hook stopped it (hooks are not denials).
4. Pick probe targets inside a denied folder that hold nothing private; the target is sent to the model.

## Proof
`--selftest` 8/8 PASS (parser only: denial for the tool -> BLOCKED, a denial for another tool ignored, ran -> OK,
one-turn "OK" -> UNCLEAR, model says BLOCKED with no denial -> UNCLEAR, non-JSON -> UNCLEAR, stream list form,
haiku + json flags). Live 2026-10-27 in C:/Autotrade: Read of quality-kit/.venv/pyvenv.cfg -> BLOCKED (1 denial,
rule `Read(//c/Autotrade/quality-kit/.venv/**)`); Read of quality-kit/README.md -> OK.

## Limits
Each probe is one short haiku session (seconds to a minute, a few cents at most). It tests the settings the
headless session loads in that cwd, which is the same set a normal session there loads, but not managed or
enterprise policy differences. It cannot see a PreToolUse hook's block as a denial (UNCLEAR). It never edits
settings.
