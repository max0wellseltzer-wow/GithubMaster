---
name: key-hit-triage
description: For every key-shaped string found in some files (OpenAI, Anthropic, GitHub, AWS, Slack, broker ids), decide REAL versus FIXTURE without ever printing it - env_match (its sha256 equals the hash of an environment value, user environment included), first_seen in the session transcripts (USER-TYPED paste, TOOL-INPUT, TOOL-RESULT, ASSISTANT-TEXT, streamed), and fixture signs (fake/sentinel/example words, a tests path, repeated characters, low entropy) - giving REAL, FIXTURE or UNKNOWN-TREAT-AS-REAL. Prints only booleans, counts, shape names, lengths, paths and line numbers. Use this whenever a secret scan, staged-secret-scan or secretscan.py reports a hit, Max asks whether a key leaked, a transcript or scratch folder may hold a pasted key, or a session is about to check a key-shaped string by hand. Pairs with staged-secret-scan, fake-secret-sentinels and keys-in-process.
---
# key-hit-triage

## The problem
Secret scanners find shapes; they cannot tell a pasted real key from a test sentinel. Session 4443f5bc wrote three
passes by hand to decide that (`keycheck.py`, `keycheck2.py`, `keycheck3.py`), after a pasted paper-trading key
was found in session f562dc10 (layers4plus SUMMARY security note), and transcript-miner's digest.py needed a
redaction patch on 10-13 (unbuilt/UNNAMED_FOUND.md #10). Each hand pass risks printing the very key it checks.
staged-secret-scan and tools/secretscan.py find shapes, fake-secret-sentinels writes fakes, keys-in-process loads
keys - none triages. A real run on 2026-10-16 over C:\Autotrade\tools, tv-guard\tests and the three keycheck
scripts found 3 distinct hits (anthropic len 49, aws len 20, github len 40, the last twice), all FIXTURE.

## Procedure
1. Run it on the files or folders a scanner flagged; add `--transcripts` (the projects folder) to learn where each
   hit first appeared, and `--user-env` on Windows to compare with the user environment too.
2. REAL = matches a live environment value or was first typed by the user: rotate that key (Max's job - tell him
   which file:line, never the key) and scrub the file.
3. UNKNOWN-TREAT-AS-REAL = nothing proves it fake (e.g. first seen in a tool's output): treat it as REAL until
   Max says otherwise.
4. FIXTURE = fixture signs and no live match: leave it; if it is not built from pieces, consider
   fake-secret-sentinels so scanners stop flagging it.

## Tool
```
python key_triage.py C:\Autotrade\tools C:\Autotrade\tv-guard\tests --user-env
  key-hit-triage: 3 distinct key-shaped hits in 41 files
    H1   <anthropic len 49> occ=1 env_match=False user_paste=False first_seen=NOT-CHECKED fixture_signs=True  -> FIXTURE
    H3   <github len 40> occ=2 env_match=False user_paste=False first_seen=NOT-CHECKED fixture_signs=True  -> FIXTURE
    totals: FIXTURE=3
python key_triage.py SCRATCH_DIR --transcripts C:\Users\Max\.claude\projects\C--Users-Max --json
python key_triage.py --selftest        # 12 PASS lines, SELFTEST OK
```
Exit 0 every hit is FIXTURE (or none), 1 a REAL or UNKNOWN hit exists, 2 bad args. Environment values are only
hashed; nothing reads or prints them as text.

## Proof
Selftest 12/12, including "no key text or 8-character key fragment is ever printed" over both output modes.
Planted 9, caught 9 (env not consulted; first-seen keeps the latest record; tool results counted as user-typed and
a key prefix printed - both first SURVIVED, the tool-result case and the 8-character window check were added;
fixture signs ignored; unknown treated as fixture; entropy test off; exit 0 on REAL; repeats counted as new hits).

## Provenance
skill-foundry dry run 2026-10-16: `key-hit-triage: PASSES ALL GATES (dry run - nothing created)` (top finder hit
keys-in-process norm 0.22). [REAL: unbuilt/UNNAMED_FOUND.md #10 - three hand keycheck passes in one session]

Pairs with staged-secret-scan, fake-secret-sentinels, keys-in-process, transcript-grep, redaction.
