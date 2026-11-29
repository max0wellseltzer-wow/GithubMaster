---
name: blockchain-decisions
description: Give a markdown decisions table (DECISIONS.md style - one ruling per row, key in the first cell) tamper evidence without touching it - seal prints a sidecar sha256 hash chain (row hash whitespace- and CRLF-blind, link = sha256(previous link + row hash)), verify names every EDITED, DELETED, INSERTED (slipped in before sealed rows), REORDERED or DUPLICATE-KEY row and a CHAIN-BROKEN sidecar, treats rows appended at the end as UNSEALED (still INTACT), and extend prints chain entries for the new rows only when the chain is intact. Read-only on the table. Use this whenever Max asks whether a ruling was changed after the fact, after a merge or hand edit touched DECISIONS.md, before quoting a decision number as settled, or to add tamper evidence to any append-only markdown table. Pairs with chain-fork-guard, decision-renumber and retire-a-rule.
---

# blockchain-decisions

Catalogue name: `blockchain-decisions` (#95, "DECISIONS.md x hash-chaining").

## The problem

CATALOG_JUDGED.md row 95 (2026-10-16) notes that jsonl hash chains exist (chain-fork-guard) but DECISIONS.md rows have none. On 2026-10-15 Max removed D70 (D160) and retired ceremonies (D161). A row that is quietly reworded later looks exactly like the original ruling. The live tv-guard hook protects `*.chain.jsonl` files, and this skill deliberately leaves the table itself alone. The chain is a sidecar that you save where you choose.

Real run on 2026-10-16: `seal C:\Autotrade\DECISIONS.md` gave 163 sealed rows (165 pipe lines, minus the header and separator). `verify` against that seal printed `VERDICT INTACT`.

## Procedure

1. Seal once: `python decision_chain.py seal DECISIONS.md > DECISIONS.sidecar.txt`. Pick a sidecar name your guard allows.
2. Before trusting the table, verify: `python decision_chain.py verify DECISIONS.md DECISIONS.sidecar.txt`. Exit 0 means INTACT; exit 2 means TAMPERED.
3. When new rulings are appended, extend: `python decision_chain.py extend DECISIONS.md DECISIONS.sidecar.txt >> DECISIONS.sidecar.txt`. It refuses on a tampered table.
4. On EDITED or REORDERED, find who changed the row (git log -L), then restore it or record the change as a new ruling.

## Tool

```
python decision_chain.py seal TABLE.md
python decision_chain.py verify TABLE.md SIDECAR
python decision_chain.py extend TABLE.md SIDECAR
python decision_chain.py --selftest
```
Output: `  EDITED  D2` ... `163 sealed rows, 163 table rows; VERDICT INTACT`.

Selftest: 11 checks (header skipped, intact table, CRLF and spacing blind, EDITED, DELETED, INSERTED, REORDERED, UNSEALED append, extend, a re-hashed sidecar entry is CHAIN-BROKEN, file round trip). **Planted 1, caught 1.** Disabling the row-hash comparison failed the EDITED check.

## Limits

Anyone who can rewrite both the table and the sidecar can forge a consistent pair. Keep the sidecar somewhere else too (git, mailbox, backup-witness). A table with several pipe tables is sealed as one sequence.

Pairs with chain-fork-guard (jsonl chains at merge time), decision-renumber, retire-a-rule and backup-witness.

## Provenance

`skill-foundry dry run 2026-10-16: blockchain-decisions: PASSES ALL GATES`. Finder top hit: content-store, norm 0.24.
