---
name: terms-gate
description: Make a data source's terms verdict binding in code - a terms.lock records each source's verdict (terms-reader vocabulary), the sha256 of the saved terms text, its API hosts and the date read; `require(name, lock)` at the top of an adapter raises unless the source is allowed and its saved terms still match; `verify` reports OK, TERMS-CHANGED (edited copy or a freshly saved copy differs), TERMS-MISSING or REFUSED; `scan` lists every http(s) host in a code tree as LOCKED, UNLOCKED-HOST or REFUSED-HOST and finds deny-listed names such as kraken. Use this whenever a new data source, feed or API adapter is added, when terms are re-read, when Max asks "are we allowed to pull this?", "is anything calling a source we never cleared?", "did their terms change?", and in a landing check of harvest or adapter code. Paper-only research. Pairs with terms-reader.
---
# terms-gate

Catalogue name: `terms-gate` (row 119 of CATALOG_JUDGED.md; SKILLS_FROM_THIS_SESSION.md "Read a source's terms
and wire the runtime refusal", plan PG44 and O34).

## The problem
The data rules changed on 2026-10-15 (D160 removed D70: any public source is fine once its terms are read) but two
bans stay: no scripted Kraken pulls (D74(c)) and no ETF-holdings scripts (D159). terms-reader produces a careful
verdict per vendor; nothing in code reads that verdict. An adapter can call a host nobody cleared, and a vendor can
change its terms after the reading without anyone noticing. The 2026-10-16 judgement rated this Medium: it enforces
D71/D74 in code.

## Procedure
1. After terms-reader rules on a vendor, save the terms text under `terms/` and `lock` it with the verdict word
   and the hosts the adapter will call.
2. Put `require("<source>", "<path to terms.lock>")` as the first line of the adapter's fetch function (copy
   terms_gate.py beside the adapter, or import it). A refused source raises TermsRefused before any request.
3. `scan` the adapter code with `--deny kraken` (and any other banned names). UNLOCKED-HOST means code calls a
   host no reading covers; REFUSED-HOST means it calls one a reading refused.
4. When terms are re-read, save the new copy and `verify --fresh name=newcopy`; TERMS-CHANGED means re-run
   terms-reader before the next pull. Then re-lock.

## The tool (example output is illustrative, not a recorded run)
```
python terms_gate.py lock terms.lock binance --verdict ALLOWED --terms terms/binance_2026-10-15.txt --hosts api.binance.com
locked binance: ALLOWED sha256 4be1f0c2a9d3 hosts ['api.binance.com']
python terms_gate.py verify terms.lock --fresh binance=terms/binance_2026-11-01.txt
binance              TERMS-CHANGED  ALLOWED              read 2026-10-15
python terms_gate.py scan terms.lock C:\Autotrade\tv-harvest --deny kraken
UNLOCKED-HOST  tv_harvest/feeds.py:41                  data.example.org
DENIED-NAME    tv_harvest/notes.py:7                   kraken
python terms_gate.py --selftest
```
Allowed verdicts: ALLOWED, ALLOWED WITH LIMITS, CONFIRMED. The terms hash ignores CRLF vs LF. A subdomain of a
locked host counts as locked.

## Proof
Selftest 13/13: allowed OK; forbidden REFUSED; require passes allowed and refuses forbidden and unknown sources; a
CRLF->LF re-save stays OK; a fresh copy with new wording and an edited saved copy are TERMS-CHANGED; a deleted copy is
TERMS-MISSING; scan passes a locked host and its subdomain, flags a refused host, an unknown host and "Kraken" in a
comment.
Planted 5, caught 5 (only BANNED refused, CRLF not normalised, fresh copy ignored, subdomains not matched, verdict
case not normalised).

## Pairs with
terms-reader (produces the verdict), paper-only, feed-poller-add (new feeds should start with a lock), api-probe,
gate-registry (prove the refusal fires).

## Provenance
- skill-foundry dry run 2026-10-16: `terms-gate: PASSES ALL GATES` (metaphor BUILD; no collision).
- Source: CATALOG_JUDGED.md row 119 (PARTIAL: terms-reader); C:/Autotrade/plans/tv_blend_v3_raw/SKILLS_FROM_THIS_SESSION.md line 14.
