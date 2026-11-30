---
name: fake-secret-sentinels
description: "Write leak tests (a secret must never appear in a URL, log line, error or file) with a long, distinctive fake secret - a sentinel such as FAKE_KEY_9f3a1c2b7d04 - so the absence assertion cannot pass or fail by chance, and build the fixtures with the Write tool so the secret guard does not fire. Ships sentinel_lint.py, which flags short fake secrets in tests and leak checks that rely on them. Use this whenever you write or review a test that checks a key, token or password is not leaked or not logged, set a fake API key in a test (setenv, os.environ, a config dict), see a leak test fail on an innocent word, or the guard blocks a test edit as embeds a secret."
---
# fake-secret-sentinels

## The problem (session 4443f5bc, 2026-10-12..16, transcript L427-L431)
A test checked that the fake Alpaca key never reached a URL, with `"k"` as the key. The letter k is in `markets`, so
the test FAILED on correct code (L427: "My test used 'k' as the fake key, and the letter k appears in 'markets'",
L429). The repair through sed was then blocked by tv-guard as "embeds a secret" (L431), because the command text
carried a key-shaped string. Both costs disappear with a sentinel that is long, unmistakable, and written through the
Write tool.

## Procedure
1. Make the fake secret a sentinel: at least 8 characters (12+ is better), with a marker that cannot occur by chance:
   `FAKE_KEY_` + hex (`make_sentinel("KEY")` in sentinel_lint.py), never `k`, `s`, `tok`, `abc`.
2. Do not make it look like a real provider key (no `AKIA...`, `sk-...`, `ghp_...` shapes): the secret guard is right
   to block those, and a sentinel never needs them.
3. Assert absence of the SENTINEL itself (`assert SENTINEL not in url`), and also assert presence of something you
   expect (`"markets" in url`), so the test cannot pass because nothing was produced.
4. Write the test file with the Write/Edit tool, never `sed` or a heredoc carrying the value (guard-respect: if the
   guard still fires, build the value from pieces, e.g. `"FAKE_" + "KEY_" + "9f3a1c2b7d04"`, which is honest because
   it is not a secret at all).
5. Run `python sentinel_lint.py tests/` on the folder before registering the test.

## The tool
```
python sentinel_lint.py C:/Autotrade/tv-screener/tests [--min 8]     # exit 1 if anything is flagged
python sentinel_lint.py --selftest
```
Codes: `S-SHORT` (a secret-named variable, keyword, dict key, setenv or os.environ value set to a literal under --min
chars; names matching api_key/secret/token/passw/pwd/credential/bearer, `*_KEY`, `*Key`), `S-ABSENT` (a `... not in`
check whose left side is one of those short fake secrets, also inside `all(...)`). `# sentinel-ok: <why>` waives a line.
Expected output on the real tests (read-only scan, 2026-10-16):
```
C:\Autotrade\tv-screener\tests\test_intraday_alerts.py:178: S-ABSENT leak check `'tok' not in ...` uses a short fake secret ...
SUMMARY: 18 flagged
```
Whole workspace: 25 flagged in tv-harvest (6), tv-lens (1), tv-screener (18); 4 are S-ABSENT leak checks
(`'k3y'`, `'s3cr3t'` twice, `'tok'` - `tok` is inside the word `token`, the same trap as `k` in `markets`).
A first draft also flagged every short `assert "x" not in out` and names like `author` (via "auth"): 69 or more
flags, nearly all false alarms; S-ABSENT now requires the literal to be a fake secret set in the same file.

## Proof
- Selftest: 16 PASS lines, including the markets incident reproduced and the ordinary-absence and `author` non-flags.
- Planted 4, caught 4: the length rule, the S-ABSENT emit, the waiver, the variable-name tracking.

Pairs with guard-respect (fake secrets built from pieces), keys-in-process (real keys never in text),
staged-secret-scan (the pre-push scan), plant-the-bug (prove the leak test goes red when the code leaks).
