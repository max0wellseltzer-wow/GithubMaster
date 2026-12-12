"""readonly-open-proof: prove that a "read-only" SQLite reader wrote nothing - sidecar files included.

The trap: `sqlite3.connect("file:x.db?mode=ro", uri=True)` on a WAL-mode database still creates x.db-shm (and often
x.db-wal) beside it, so a byte-for-byte check of the folder flags an honest reader, and a check of the .db bytes
alone misses a reader that writes through the WAL. The proof here works on a COPY: the copy is switched to
journal_mode=DELETE (no sidecars needed to read it), every file in the copy's folder is hashed, the reader runs
against the copy, and the folder is hashed again. Any new, changed or deleted file is a write.

    python ro_proof.py inspect DB                         # journal mode from the header bytes (no sqlite open), sidecars
    python ro_proof.py prove DB [--keep-wal] -- CMD ...   # run CMD against a copy; {db} in CMD is the copy's path
    python ro_proof.py prove DB --sql "SELECT count(*) FROM sqlite_master" [--open ro|immutable|rw]
    python ro_proof.py --selftest

The original DB is only read (copied); nothing is written next to it. Exit 0 = WROTE_NOTHING, 1 = WROTE, 2 = usage.
"""
from __future__ import annotations

import hashlib
import shutil
import sqlite3
import subprocess
import sys
import tempfile
from pathlib import Path

MODES = {1: "rollback (DELETE/TRUNCATE/PERSIST/MEMORY)", 2: "WAL"}


def header_mode(db: Path) -> str:
    """Bytes 18-19 of a SQLite header are the file-format write/read versions: 1 = rollback journal, 2 = WAL."""
    b = db.read_bytes()[:100] if db.stat().st_size < 4096 else db.open("rb").read(100)
    if not b.startswith(b"SQLite format 3\x00"):
        return "NOT_SQLITE"
    return MODES.get(b[18], f"unknown({b[18]})")


def sidecars(db: Path) -> list[str]:
    return [p.name for p in sorted(db.parent.glob(db.name + "-*"))]


def snapshot(folder: Path) -> dict[str, str]:
    return {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(folder.iterdir()) if p.is_file()}


def diff(before: dict[str, str], after: dict[str, str]) -> dict[str, list[str]]:
    return {"new": sorted(set(after) - set(before)), "deleted": sorted(set(before) - set(after)),
            "changed": sorted(k for k in set(before) & set(after) if before[k] != after[k])}


def make_copy(db: Path, work: Path, keep_wal: bool = False) -> Path:
    """Copy DB (and any -wal, so committed WAL pages are not lost) into WORK; unless keep_wal, switch the copy to
    journal_mode=DELETE, which checkpoints the WAL and removes both sidecars."""
    work.mkdir(parents=True, exist_ok=True)
    copy = work / db.name
    shutil.copyfile(db, copy)
    wal = db.with_name(db.name + "-wal")
    if wal.is_file():
        shutil.copyfile(wal, work / wal.name)
    if not keep_wal:
        con = sqlite3.connect(str(copy))
        try:
            mode = con.execute("PRAGMA journal_mode=DELETE").fetchone()[0]
        finally:
            con.close()
        if str(mode).lower() != "delete":
            raise RuntimeError(f"could not switch the copy to DELETE mode (got {mode})")
    return copy


def sql_reader(sql: str, how: str = "ro"):
    def run(copy: Path) -> str:
        uri = {"ro": f"file:{copy.as_posix()}?mode=ro", "immutable": f"file:{copy.as_posix()}?immutable=1",
               "rw": f"file:{copy.as_posix()}"}[how]
        con = sqlite3.connect(uri, uri=True)
        try:
            rows = con.execute(sql).fetchall()[:3]
            if how == "rw":
                con.commit()                      # an uncommitted write rolls back on close and writes nothing
            return repr(rows)
        finally:
            con.close()
    return run


def cmd_reader(cmd: list[str]):
    def run(copy: Path) -> str:
        argv = [a.replace("{db}", str(copy)) for a in cmd]
        p = subprocess.run(argv, capture_output=True, text=True, encoding="utf-8", errors="replace", check=False)
        return f"exit {p.returncode}: {(p.stdout + p.stderr).strip()[-300:]}"
    return run


def prove(db: Path, reader, keep_wal: bool = False, work: Path | None = None) -> dict:
    tmp = Path(tempfile.mkdtemp(prefix="ro_proof_")) if work is None else work
    try:
        copy = make_copy(db, tmp / "copy", keep_wal)
        before = snapshot(copy.parent)
        out = reader(copy)
        d = diff(before, snapshot(copy.parent))
        wrote = bool(d["new"] or d["deleted"] or d["changed"])
        return {"verdict": "WROTE" if wrote else "WROTE_NOTHING", "diff": d, "reader_said": out,
                "copy_mode": header_mode(copy), "kept_wal": keep_wal}
    finally:
        if work is None:
            shutil.rmtree(tmp, ignore_errors=True)


def show(r: dict) -> str:
    d = r["diff"]
    return (f"{r['verdict']}  copy journal={r['copy_mode']} kept_wal={r['kept_wal']}  new={d['new']} "
            f"changed={d['changed']} deleted={d['deleted']}  reader: {r['reader_said'][:120]}")


def _selftest() -> int:
    ok: dict[str, bool] = {}
    with tempfile.TemporaryDirectory(prefix="ro_selftest_") as t:
        t = Path(t)
        src = t / "src"
        src.mkdir()
        db = src / "w.db"
        con = sqlite3.connect(str(db))
        con.execute("PRAGMA journal_mode=WAL")
        con.execute("CREATE TABLE x(a)")
        con.executemany("INSERT INTO x VALUES (?)", [(i,) for i in range(50)])
        con.commit()
        con.close()
        ok["inspect reads WAL from the header bytes"] = header_mode(db) == "WAL"
        before_src = snapshot(src)
        r = prove(db, sql_reader("SELECT count(*) FROM x", "ro"))
        ok["known-good: mode=ro reader on a DELETE-mode copy -> WROTE_NOTHING"] = (
            r["verdict"] == "WROTE_NOTHING" and "50" in r["reader_said"] and r["copy_mode"].startswith("rollback"))
        r = prove(db, sql_reader("INSERT INTO x VALUES (99)", "rw"))
        ok["known-bad: a reader that inserts -> WROTE (db bytes changed)"] = (
            r["verdict"] == "WROTE" and "w.db" in r["diff"]["changed"])
        r = prove(db, sql_reader("SELECT count(*) FROM x", "ro"), keep_wal=True)
        ok["the trap: same honest reader on a WAL copy leaves sidecars (naive check false-alarms)"] = (
            r["verdict"] == "WROTE" and any(n.endswith(("-shm", "-wal")) for n in r["diff"]["new"]))
        r = prove(db, sql_reader("SELECT count(*) FROM x", "immutable"), keep_wal=True)
        ok["immutable=1 reads a WAL copy without creating sidecars"] = r["verdict"] == "WROTE_NOTHING"
        r = prove(db, cmd_reader([sys.executable, "-c", "import sys; open(sys.argv[1] + '-junk', 'w').write('x')",
                                  "{db}"]))
        ok["known-bad command reader: a stray file next to the db -> WROTE"] = (
            r["verdict"] == "WROTE" and "w.db-junk" in r["diff"]["new"])
        ok["the original folder was never written"] = snapshot(src) == before_src
        txt = t / "plain.db"
        txt.write_bytes(b"not a database at all")
        ok["a non-SQLite file is named, not guessed"] = header_mode(txt) == "NOT_SQLITE"
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    n = sum(ok.values())
    print(f"[readonly-open-proof] selftest {n}/{len(ok)} PASS")
    return 0 if n == len(ok) else 1


def main(argv: list[str]) -> int:
    if not argv or argv[0] in ("-h", "--help"):
        print(__doc__)
        return 2
    if argv[0] == "--selftest":
        return _selftest()
    if argv[0] == "inspect" and len(argv) == 2:
        db = Path(argv[1])
        print(f"{db}: journal={header_mode(db)} sidecars={sidecars(db)}")
        if header_mode(db) == "WAL":
            print("  WAL: a mode=ro open will create -shm/-wal here; prove readers on a DELETE-mode copy "
                  "(ro_proof.py prove) or read frozen files with immutable=1")
        return 0
    if argv[0] == "prove" and len(argv) >= 2:
        db, rest = Path(argv[1]), argv[2:]
        keep = "--keep-wal" in rest
        if "--" in rest:
            reader = cmd_reader(rest[rest.index("--") + 1:])
        elif "--sql" in rest:
            how = rest[rest.index("--open") + 1] if "--open" in rest else "ro"
            reader = sql_reader(rest[rest.index("--sql") + 1], how)
        else:
            print("prove needs --sql QUERY or -- CMD")
            return 2
        r = prove(db, reader, keep)
        print(show(r))
        return 0 if r["verdict"] == "WROTE_NOTHING" else 1
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
