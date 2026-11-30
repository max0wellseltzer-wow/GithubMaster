---
name: chain-query
description: Read any hash-chained *.chain.jsonl ledger (writer pen, registry, forward, cadence, packets, tries) through the chain verifier and then filter its rows - by kind, by any body field with a regex, by label, by time window, the newest N, or a count per kind - printing seq, kind, time and a masked body excerpt, with VERIFIED, BROKEN (where the link or hash fails) or TORN per file and sealed segments read first. Read-only, never touches or locks a chain. Use this whenever Max or a session asks who holds the pen, what the last N registry runs were, what was claimed or released between two times, what kinds a chain holds, or is about to write a python one-liner that json.loads a chain file. Pairs with chain-fork-guard, check-under-concurrent-writers and writer-pen.
---
# chain-query

## The problem
Every shared record in C:\Autotrade\shared is a hash chain (`seq`, `kind`, `time_utc`, `body`, `prev`, `hash`), and
`tv_core.chain` has no command-line reader. The unnamed-skill mining pass of 2026-10-16 (unbuilt/UNNAMED_FOUND.md #2)
counted about 130 inline python snippets in 7 sessions that opened a chain file by hand to answer "who holds the
pen", "what did the registry record", "what landed since T" - 69 in session e4e41a0f alone. Those one-liners skip the
verifier, so a tampered or torn chain reads as if it were fine. chain-fork-guard only detects forks and
check-under-concurrent-writers' chain_window.py only labels a time window MINE/FOREIGN.

## Procedure
1. Point the tool at one chain file or the shared folder (every `*.chain.jsonl` in it).
2. Read the header line per file first: VERIFIED, BROKEN (with the first bad entry and why) or TORN (a writer was
   mid-append; the partial line is skipped). On BROKEN, rows still print but are tagged UNVERIFIED; stop and use
   chain-fork-guard before trusting them.
3. Narrow with `--kind`, `--where FIELD=REGEX` (bare FIELD means `body.FIELD`; dotted paths reach anything),
   `--label`, `--since/--until` (ISO, inclusive), `--last N`; `--count` gives kinds per file; `--json` for piping.
4. Key-shaped strings and e-mail addresses in bodies are masked as `<masked N>` in every output mode.

## Tool
```
python chain_query.py C:\Autotrade\shared\writer.chain.jsonl --last 3 --width 120
  # writer.chain.jsonl: VERIFIED 411 entries, 3 selected
  writer.chain.jsonl 409 CLAIM 2026-10-16T07:18:59.016494+00:00  {"claim_id_sha256": "49e7...", ...
python chain_query.py C:\Autotrade\shared --count           # kinds per chain (registry 680 RUN, writer 205 CLAIM ...)
python chain_query.py SHARED\registry.chain.jsonl --where project=tv-forward --since 2026-10-15T00:00Z
python chain_query.py --selftest                             # 14 PASS lines, SELFTEST OK
```
Exit 0 all verified, 3 a chain is BROKEN or TORN, 2 bad args. Real run 2026-10-16: all 14 shared chains VERIFIED
(writer 411 entries, registry 680), matching tv_core's own hash scheme.

## Proof
Selftest 14/14. Planted 8, caught 8 (prev-link check removed - first run SURVIVED, which added the
"rehashed entry that does not link" check; hash check removed; sealed segments ignored; torn tail kept; masking
off; --last keeps oldest; label ignores `by`; broken exit 0).

## Provenance
skill-foundry dry run 2026-10-16: `chain-query: PASSES ALL GATES (dry run - nothing created)` (top finder hit
time-loop-self-consistency norm 0.25). [REAL: unbuilt/UNNAMED_FOUND.md #2 - about 130 inline chain snippets in 7 sessions]

Pairs with chain-fork-guard, check-under-concurrent-writers, writer-pen, tree-status.
