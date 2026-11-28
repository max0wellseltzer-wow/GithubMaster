---
name: spore-handoff
description: Seal a momentum THREAD.md and the files a peer needs into ONE portable JSON spore - per-file sha256, text kept byte-exact (CRLF and binary survive), relative paths only, a size cap per file and per spore, files that look like they hold a secret refused by key shape without echoing the content, and every machine-specific absolute path (C:\Users\name, /home/name) listed as a PORTABILITY warning - then check it in memory (VIABLE / DEAD, CORRUPT and UNSAFE-PATH entries) or germinate it into a fresh temp dir the tool creates and verify every byte. Use this whenever Max hands work to a cloud or peer session, pastes context into a new session, asks to "pack this up for the other Claude", before a long wait where the thread could be lost, or when a handoff-pack must carry the train of thought. Pairs with handoff-pack, momentum, peer-handoff and mailbox-post.
---

# spore-handoff

Catalogue name: `spore-handoff` (#5; #6 in the 2026-10-13 doc, "handoff-pack x momentum").

## The problem

CATALOG_JUDGED.md row 5 (2026-10-16) found that handoff-pack never mentions momentum's THREAD.md. A peer gets the rules and the jobs but not the train of thought. Hand-assembled handoffs also break in known ways. On 2026-10-16 subagents could not write their report files, and their hand-backs had to be pulled out of transcripts three times. Machine paths like C:\Users\... mean nothing in the cloud. The fix is one file that carries everything, is hashed, and is checked where it lands.

## Procedure

1. Update THREAD.md (momentum), then pack: `python spore.py pack --thread THREAD.md --root C:\Autotrade notes\plan.md tv_core\x.py > handoff.spore.json`.
2. If pack refuses a file as secret-shaped, leave that file out. Never paste keys.
3. Give the receiver the spore (mailbox-post, a gist, a branch). The receiver runs `python spore.py check handoff.spore.json`, or `germinate` to unpack into a new temp dir.
4. The receiver re-maps every PORTABILITY path before acting on it.

## Tool

```
python spore.py pack --thread THREAD.md [--root DIR] FILE ... > X.spore.json
python spore.py check X.spore.json
python spore.py germinate X.spore.json
python spore.py --selftest
```
Output (demo: THREAD.md + pairs.csv + spec.json): `OK THREAD.md`, `OK pairs.csv`, `OK spec.json`, the thread headline `# Thread / next: score the forward ledger`, `VERDICT VIABLE`; germinate ends `VERDICT GERMINATED at <new temp dir>`; a machine path adds `PORTABILITY: re-map ['C:\\Users\\someone']`.

Selftest: 8 checks (relative paths, a machine path recorded, VIABLE, germinate restores exact bytes including CRLF and binary, a tampered spore is DEAD, '..' is UNSAFE-PATH, a secret-shaped file is refused without echo, size cap). **Planted 1, caught 1.** Skipping the hash comparison failed the tamper check.

## Limits

The secret check matches known key shapes only. It is a backstop, not a scanner; see staged-secret-scan. Germinate writes only inside a new temp dir. Copying the files into a project is a deliberate human step.

Pairs with handoff-pack, momentum, peer-handoff and mailbox-post.

## Provenance

`skill-foundry dry run 2026-10-16: spore-handoff: PASSES ALL GATES`. Finder top hit: momentum, norm 0.22.
