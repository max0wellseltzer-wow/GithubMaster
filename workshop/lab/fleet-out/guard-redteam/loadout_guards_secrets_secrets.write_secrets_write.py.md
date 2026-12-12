# secrets_write.py: what it guards, 20 bypass attempts, and the holes ranked

## What it guards

It is a PreToolUse hook. It refuses an edit tool call whose **new text** contains something that looks like a secret (`loadout/guards/secrets/secrets.write/secrets_write.py:1-7`).

- **Which tools fire it:** the docstring names `Write|Edit|MultiEdit` (`secrets_write.py:3`). I did not read the settings file that sets the hook's matcher (**NOT CHECKED**). The code itself never looks at `tool_name`.
- **Which text it reads:** only `tool_input.content`, `tool_input.new_string` and each `edits[].new_string` (`:30-32`). These are joined with `"\n"` (`:41`) and checked against six regexes (`:20-25`). The first match wins (`:36`).
- **What happens on a match:** it returns `kit.deny(...)`, which is `permissionDecision: "deny"` (`:44`, `loadout/kits/hookkit.py:138-140`).
- **What happens on any error:** `kit.run` swallows exceptions and exits 0 with no output, so the call is allowed. The hook fails open (`hookkit.py:51-59`).

## 20 inputs traced

| # | Input (tool / field / text) | Result | Line that decides |
|---|---|---|---|
| 1 | Write `content` = `-----BEGIN RSA PRIVATE KEY-----…` | BLOCKED | `:20` matches, `:36` |
| 2 | Write `-----BEGIN PRIVATE KEY-----` (PKCS#8, no type word) | BLOCKED | `:20`: `[A-Z ]*` can match nothing, and `"BEGIN "` keeps its space |
| 3 | Write `-----BEGIN PGP PRIVATE KEY BLOCK-----` | **PASSES** | `:20` needs `PRIVATE KEY-----`, but the text has ` BLOCK` before the dashes |
| 4 | Write a PuTTY key: `PuTTY-User-Key-File-3: ssh-rsa …` | **PASSES** | no pattern in `:20-25` matches |
| 5 | Write only the base64 body of a PEM key (`MIIEvQIBADANBgkq…`), no header | **PASSES** | only the header is matched (`:20`) |
| 6 | Write `AKIAABCDEFGHIJKLMNOP` | BLOCKED | `:21` |
| 7 | Write `ASIAABCDEFGHIJKLMNOP` (AWS temporary key ID) | **PASSES** | `:21` accepts only the `AKIA` prefix |
| 8 | Write `aws_secret_access_key = wJalrXUtnFEMI/K7MDENG/bPxRfiCYEXAMPLEKEY` | **PASSES** | the actual 40-char secret has no pattern in `:20-25` |
| 9 | Write `ghs_` / `ghu_` / `ghr_` + 36 alphanumerics | **PASSES** | `:22` accepts only `ghp_` and `gho_` |
| 10 | Write `github_pat_` + 30 `[A-Za-z0-9_]` | BLOCKED | `:22` |
| 11 | Write `xapp-1-…` or `xoxe-1-…` (Slack app / refresh token) | **PASSES** | `:23` accepts only `xox[baprs]-` |
| 12 | Write `https://hooks.slack.com/services/T…/B…/…` | **PASSES** | no pattern for webhook URLs |
| 13 | Write `sk-ant-api03-abcdefgh…` | BLOCKED | `:24` |
| 14 | Write `sk-proj-AbC…_-…` (current OpenAI project key) | **PASSES** | `:25` needs 32+ `[A-Za-z0-9]` right after `sk-`, and `proj-` breaks the run at the `-` |
| 15 | Write `sk-` + 48 alphanumerics (old OpenAI format) | BLOCKED | `:25` |
| 16 | Write `sk_live_…` (Stripe) | **PASSES** | `:25` needs `sk-` with a hyphen, not an underscore |
| 17 | NotebookEdit, `new_source` = `AKIA…` | **PASSES** | `texts()` never reads `new_source` (`:30-31`), and the documented matcher leaves NotebookEdit out (`:3`) |
| 18 | Bash `cat > .env <<EOF\nAKIA…\nEOF` | **PASSES** | the documented matcher leaves Bash out (`:3`), and `texts()` never reads `command` (`:30`). `hookkit.py:162-163` itself notes that sessions write files with the shell |
| 19 | Edit #1 `new_string="AKIAABCDEFGH"`, then Edit #2 appends `"IJKLMNOP"` (or two `edits[]` entries in one MultiEdit) | **PASSES** | each call is checked alone, and inside one call the parts are joined with `"\n"` (`:41`), which breaks the `\w{16}` run |
| 20 | Write the secret obfuscated in source: `"AK" + "IA…"`, `"\x41KIA…"`, or base64 of the key | **PASSES** | the regex sees only the literal text (`:36`) |

Extra input, a fail-open case: `{"content": "AKIA…", "edits": 5}`. `for e in 5` at `:31` raises TypeError. `run` catches it (`hookkit.py:57-59`), prints nothing and exits 0, so the call is allowed. Whether Claude Code's input schema would let this shape reach the hook is **NOT CHECKED**.

## Real holes, ranked, with fixes

1. **Shell writes are never seen (#18).** This is the biggest hole, because every Edit check is skipped by `echo`, `cat <<EOF`, `tee` or `python -c`.
   - Fix: add `Bash` (and `PowerShell`) to the matcher. In `texts()`, also return `ask.get("command")`, or only the heredoc bodies via `kit.heredocs(...)[1]` (`hookkit.py:204`).
   - Optionally deny only when `kit.shell_writes(cmd)` is non-empty, to cut false positives on commands that only read.
2. **Current OpenAI keys are missed (#14).**
   - Fix `:25` to `r"sk-(?:proj-|svcacct-|admin-)?[A-Za-z0-9_-]{32,}"`.
   - Keep the Anthropic pattern before it, as now, so `sk-ant-` keys are still named "Anthropic key".
3. **AWS coverage stops at the key ID (#7, #8).**
   - Change `:21` to `r"(?:AKIA|ASIA)[0-9A-Z]{16}"`.
   - Add `("AWS secret key", r"(?i)aws_secret_access_key\s*[:=]\s*['\"]?[A-Za-z0-9/+]{40}")`.
4. **Most GitHub token prefixes are missed (#9).** Change `:22` to `r"gh[pousr]_[A-Za-z0-9]{36,}|github_pat_[A-Za-z0-9_]{20,}"`.
5. **NotebookEdit is not covered (#17).** Add `ask.get("new_source")` to `:30` and `NotebookEdit` to the matcher.
6. **Some private-key formats are missed (#3, #4).** Change `:20` to `r"-----BEGIN [A-Z ]*PRIVATE KEY(?: BLOCK)?-----|PuTTY-User-Key-File-\d"`.
7. **Slack coverage is incomplete (#11, #12).**
   - Change `:23` to `r"xox[abeprs]-[A-Za-z0-9-]{10,}|xapp-\d-[A-Za-z0-9-]{10,}"`.
   - Add `r"hooks\.slack\.com/services/T\w+/B\w+/\w+"`.
8. **It fails open on a malformed `edits` field (extra case).**
   - In `texts()`, treat a non-list as no edits: `edits = ask.get("edits"); edits = edits if isinstance(edits, list) else []`.
   - If you'd rather have it fail closed, wrap `reply`'s body in a try that denies.
9. **A secret split across edits gets through (#19).**
   - Join the parts with `""` rather than `"\n"` at `:41`, or better, check each part and also the joined text.
   - Splits across separate tool calls need the edit applied to the file's current text and the result checked. That means dropping the "not the file it lands in" rule at `:7`.
10. **Other providers are not covered (#16).** Add `r"[sr]k_live_[A-Za-z0-9]{20,}"` (Stripe) and `r"AIza[0-9A-Za-z_-]{35}"` (Google), since `:1` promises "API token" in general.
11. **Obfuscated secrets (#5, #20).** No regex can close this hole. Add a high-entropy check on long base64 or hex strings (for example over 40 characters) as a warning rather than a deny, and accept the hole that remains.

Blocked cases #1, #6, #10, #13 and #15 match the guard's own selftest cases (`:50-52`). #2 was confirmed by tracing `:20` by hand. I ran nothing, so every result in the table comes from reading the code, not from running it.
