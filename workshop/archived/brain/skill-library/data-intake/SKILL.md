---
name: data-intake
description: Use this whenever Max ingests, lands or archives a batch of rows from a feed (poller output, CSV drop, API pull) and wants it checked before it is trusted, stored immutably, logged with an audit trail, or safe to re-run without duplicates. Combines schema-contract, content-store and write-ahead-log into one ingest call with optional row quarantine; sniff_body refuses an HTML maintenance page or a SpreadsheetML file posing as CSV before it is written, and quarantine_files moves junk files aside without deleting them. Also use when a pull came back far too small, a parser says not well-formed, or data files turn out to be web pages.
---

# data-intake

A feed batch should never land without three things: a contract check, an immutable copy, and a log line saying what came in and when. `ingest()` does all three in one call, and re-running it is harmless because the same batch has the same hash and produces no second record. It imports the sibling skills' tools and does not copy their code.

## The tool (ships with this skill)

`intake.py` - stdlib plus the sibling tools `contract.py`, `cas.py` and `wal.py`, found relative to the file. Selftest 12/12 (8 ingest checks, 4 sniff/quarantine checks added 2026-10-24).

```
from intake import ingest
rep = ingest(rows, contract, store_root="intake/store", wal_path="intake/intake.wal",
             source="tv-poller", quarantine=False)
rep["status"]    # clean | quarantined | rejected | duplicate
rep["batch"]     # sha256 of the canonical batch = its content-store key
rep["record"]    # the WAL record: batch, rows, violations, drift, source, time, status
python intake.py --selftest
python intake.py rows.csv contract.json STORE_DIR intake.wal --source feedA [--quarantine]
```

- **clean**: the batch passed the contract. The raw batch is stored and one record is appended.
- **quarantined** (only with `quarantine=True`): the batch has row violations but no schema drift. The raw batch, the clean subset and the bad subset are each stored. The record lists `quarantined_rows`, `clean_hash` and `quarantine_hash`.
- **rejected**: the batch failed and quarantine is off, or it has schema drift (a new, missing or retyped column cannot be fixed row by row). Nothing is written.
- **duplicate**: this batch hash is already in the log. Nothing is written.

## Before the rows: is the body data at all?

`ingest()` checks rows. A downloader that writes raw files needs one check earlier, on the bytes.

```
from intake import sniff_body, fix_bare_ampersands, quarantine_files, sniff_tree
why = sniff_body(body, expect="json")     # "" = data; else "HTML page, not data ..." / "SpreadsheetML ..." / "not JSON"
if why: refuse, log FAILED with why, write nothing under the data folder
quarantine_files(bad_paths, pool_root, "2026-10-21")              # dry run: the planned moves
quarantine_files(bad_paths, pool_root, "2026-10-21", apply=True)  # move to pool_root/_rejected_html_<date>/..., never delete
python intake.py --sniff FOLDER --expect json                     # read-only count by reason, exit 1 if any
```
Real run 2026-10-24 on the FRED quarantine: `172 of 172 files are not json data; 172x HTML page, not data`.

Format scars that look like "the parser is broken" but are the file:
- iShares' "Data Download" link is named .csv but sends SpreadsheetML (Excel 2003 XML). `sniff_body(.., "csv")`
  names it. It also carries a bare `&` in fund names, so ElementTree stops with "not well-formed (invalid token)";
  `fix_bare_ampersands(raw)` escapes them first.
- Bond funds (AGG, TLT) start their holdings table with a `Name` header, stock funds with `Ticker`. Find the header
  row by a set of accepted first cells, and keep one trimmed fixture per variant.
- FRED's API answers errors as a short JSON `error_message` with no observations, which parses fine. Test that body;
  api-probe's `refusal_kind` calls it `error`.

## Uses and limits

Use it as the landing step for any poller or downloader before data reaches research code. Limits:
- Duplicate detection reads the WAL records since the last compaction. If the log is compacted, also check `Store.has(batch)`.
- Batches are hashed as canonical JSON. The same rows in a different order count as a different batch.
- The whole batch is held in memory, so it suits batches of thousands of rows, not gigabyte files.
- Contract violations include duplicate keys and time order *within* the batch only. Cross-batch continuity is not checked.
- `sniff_body` is a cheap first-bytes test, not a parser. It passes a JSON error body; follow it with the parse.

## Scars
- 2026-10-21 L7049, L7491: FRED was down for maintenance. The first pull saved the maintenance web page as all 172
  data files (145 KB). The downloader kept whatever the server returned. Fix: refuse a web page where data should be,
  and move the 172 files to `_rejected_html_2026-10-21` (not deleted). Now `sniff_body` + `quarantine_files`.
- 2026-10-21 L7207: a planted-bug survivor showed FRED's JSON `error_message` body parses as an empty result.
- 2026-10-22 L10855: iShares SpreadsheetML with a bare `&` broke `ET.parse` at line 47.
- 2026-10-22 L11103: AGG's table starts with "Name", not "Ticker"; the parser refused every bond fund.
