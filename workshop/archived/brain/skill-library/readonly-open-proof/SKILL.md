---
name: readonly-open-proof
description: Prove that a "read-only" SQLite reader really wrote nothing, sidecar files included - run it against a copy switched to journal_mode=DELETE, hash every file in the copy's folder before and after, and say WROTE_NOTHING or WROTE with the new, changed and deleted files. Use this whenever code opens SQLite with mode=ro (or claims to only read a .db), when a test asserts a reader left the database untouched, when a read-only test fails because -shm/-wal files appeared, when a read-write plant survives a read-only test, or when Max asks whether a reader can damage the screener cache. Companion to live-root-pollution-guard and windows-gotchas (it extends their snapshot idea to SQLite sidecars).
---

# readonly-open-proof

From session beadd1d3 (2026-10-19), building tv-blend's `ask`, which opens the screener's latest.db with
`file:...?mode=ro`: "Read-only test failed: SQLite creates -shm/-wal on a WAL db; narrowed to db bytes plus an
empty wal", then "The read-write plant survived; the fixture is switched to journal_mode=DELETE first". Two
wrong turns: checking the whole folder flags an honest reader (mode=ro on a WAL database still creates `-shm`),
and checking only the .db bytes lets a writer through (its pages sit in `-wal`). The real cache shows the trap
today: `data/stocks/cache/latest.db` is dated Oct 18 while its `latest.db-shm` is dated Oct 19 19:42, left by
readers.

## Procedure

1. `inspect` the database: the journal mode comes from header bytes 18-19, so this opens nothing.
2. If it is WAL, never prove a reader on the live file. `prove` copies it (plus any -wal), switches the COPY to
   journal_mode=DELETE (a DELETE-mode file can be read with no sidecars), hashes every file in the copy's folder,
   runs the reader on the copy and hashes again.
3. WROTE_NOTHING is the proof. WROTE lists exactly which file appeared, changed or vanished.
4. In a test fixture, do the same: build or copy the db, `PRAGMA journal_mode=DELETE`, then snapshot the whole
   folder. For files that are frozen for the reader's lifetime, `?immutable=1` reads even a WAL file with no
   sidecars; never use it on a file another process may be writing.

## The tool

```
python ro_proof.py inspect DB
python ro_proof.py prove DB --sql "SELECT count(*) FROM latest" [--open ro|immutable|rw] [--keep-wal]
python ro_proof.py prove DB -- python my_reader.py {db}      # {db} becomes the copy's path
python ro_proof.py --selftest                                 # 8 checks
```

Pure stdlib (sqlite3, hashlib). Exit 0 = WROTE_NOTHING, 1 = WROTE. The original is only read.

Selftest (2026-10-19): `[readonly-open-proof] selftest 8/8 PASS` - an honest mode=ro reader passes; a committing
writer and a stray file are caught; the same honest reader on a WAL copy is flagged (the trap reproduced);
immutable=1 on WAL creates nothing; the source folder is untouched.

Real-data receipt (2026-10-19, a copy of C:\Autotrade\data\stocks\cache\latest.db, 18 MB, in temp):
```
C:\Autotrade\data\stocks\cache\latest.db: journal=WAL sidecars=['latest.db-shm', 'latest.db-wal']
WROTE_NOTHING  copy journal=rollback (DELETE/TRUNCATE/PERSIST/MEMORY) kept_wal=False  new=[] changed=[] deleted=[]  reader: [(12747,)]
WROTE  copy journal=WAL kept_wal=True  new=['latest.db-shm'] changed=[] deleted=[]  reader: [(12747,)]
```
Same reader, same 12,747 rows: proven clean on the DELETE copy, false-alarmed on the WAL copy.

## Uses and limits

- It proves the reader on a copy. A reader that behaves differently on the real path (hard-coded paths, a
  different file) is not covered; pass `{db}` and make the reader take its path as an argument.
- Copying a database while another process writes it can give a torn copy; copy from a quiet moment or use the
  sqlite backup API. The tool reads the original only once, through `shutil.copyfile`.
- It sees files in the db's own folder only. A reader that writes a log elsewhere is out of scope (use
  live-root-pollution-guard or own-writes-guard for that).
