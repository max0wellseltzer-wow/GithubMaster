"""backup_witness.py - old backups as an independent notary for append-only files.

For every snapshot directory under BACKUPS (each holds a MANIFEST.json mapping relative path -> sha256):
  1. re-hash each backed-up file against its manifest     -> INTACT / CORRUPT / ABSENT (listed but not in snapshot)
  2. compare it with the LIVE file of the same path       -> PREFIX_OK (+N bytes since) / IDENTICAL /
                                                             DIVERGES at byte N / SHRUNK (live is a cut-off copy) /
                                                             GONE (no live file)
  3. snapshots in name order: an older snapshot's bytes must begin the newer one's -> ORDER_OK / ORDER_BREAK
An append-only file that DIVERGES from a backup was rewritten. A chain that was rewritten and then re-hashed passes
its own hash check, but it cannot make itself begin with bytes that were backed up before the rewrite.
Files not matched by --append-only (glob, repeatable; default *.jsonl, *.log, *.md, *.txt) only report SAME/CHANGED.

    python backup_witness.py BACKUPS LIVE [--append-only "*.chain.jsonl"] [--manifest MANIFEST.json] [--json]
    python backup_witness.py --selftest

Streams files in 1 MiB chunks. Read-only. Exit 0 all good, 1 any CORRUPT/ABSENT/DIVERGES/SHRUNK/GONE/ORDER_BREAK,
2 bad input.
"""
from __future__ import annotations

import argparse
import fnmatch
import hashlib
import json
import sys
from pathlib import Path

CHUNK = 1 << 20
BAD = {"CORRUPT", "ABSENT", "DIVERGES", "SHRUNK", "GONE", "ORDER_BREAK"}


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for b in iter(lambda: fh.read(CHUNK), b""):
            h.update(b)
    return h.hexdigest()


def prefix_relation(old: Path, cur: Path):
    """(state, n): IDENTICAL, PREFIX_OK n=bytes added, SHRUNK n=bytes lost (cur is a prefix of old),
    DIVERGES n=first differing byte offset."""
    so, sc = old.stat().st_size, cur.stat().st_size
    pos = 0
    with open(old, "rb") as a, open(cur, "rb") as b:
        while True:
            x, y = a.read(CHUNK), b.read(CHUNK)
            if not x or not y:
                break
            if x != y:
                m = min(len(x), len(y))
                i = next((k for k in range(m) if x[k] != y[k]), m)
                if i < m:
                    return "DIVERGES", pos + i
                # equal over the common part, one chunk was short (only at EOF)
                pos += m
                break
            pos += len(x)
    # no differing byte over the common length (pos == min(so, sc)): the sizes decide
    if so == sc:
        return "IDENTICAL", 0
    return ("PREFIX_OK", sc - so) if sc > so else ("SHRUNK", so - sc)


def is_append_only(rel: str, globs) -> bool:
    name = rel.replace("\\", "/")
    return any(fnmatch.fnmatch(name, g) or fnmatch.fnmatch(name.rsplit("/", 1)[-1], g) for g in globs)


def witness(backups: Path, live: Path, globs, manifest_name="MANIFEST.json"):
    snaps = sorted(p for p in backups.iterdir() if (p / manifest_name).is_file())
    if not snaps:
        raise ValueError(f"no snapshot under {backups} has a {manifest_name}")
    rows, last_seen = [], {}
    for snap in snaps:
        man = json.loads((snap / manifest_name).read_text(encoding="utf-8"))
        for rel, want in sorted(man.items()):
            f = snap / rel
            ao = is_append_only(rel, globs)
            row = {"snapshot": snap.name, "path": rel, "append_only": ao}
            if not f.is_file():
                row.update(integrity="ABSENT", live="-", order="-")
                rows.append(row)
                continue
            row["integrity"] = "INTACT" if sha256(f) == str(want).lower() else "CORRUPT"
            cur = live / rel
            if not cur.is_file():
                row["live"], row["live_n"] = "GONE", 0
            elif ao:
                row["live"], row["live_n"] = prefix_relation(f, cur)
            else:
                row["live"], row["live_n"] = ("SAME", 0) if sha256(f) == sha256(cur) else ("CHANGED", 0)
            row["order"] = "-"
            prev = last_seen.get(rel)
            if ao and prev is not None and row["integrity"] == "INTACT":
                st, _ = prefix_relation(prev, f)
                row["order"] = "ORDER_OK" if st in ("IDENTICAL", "PREFIX_OK") else "ORDER_BREAK"
            if row["integrity"] == "INTACT":
                last_seen[rel] = f
            rows.append(row)
    return rows


def render(rows):
    out = []
    for r in rows:
        live = r["live"] + (f" (+{r['live_n']} bytes since)" if r["live"] == "PREFIX_OK" else
                            f" at byte {r['live_n']}" if r["live"] == "DIVERGES" else
                            f" (-{r['live_n']} bytes)" if r["live"] == "SHRUNK" else "")
        order = "" if r["order"] == "-" else f"  {r['order']} vs previous snapshot"
        out.append(f"{r['integrity']:<7} {r['snapshot']}/{r['path']}: live {live}{order}")
    bad = sum(1 for r in rows if {r["integrity"], r["live"], r["order"]} & BAD)
    out.append(f"{len(rows)} file-snapshot rows, {bad} with a problem")
    return "\n".join(out)


def _selftest() -> int:
    import tempfile
    ok = True

    def check(name, cond):
        nonlocal ok
        ok &= bool(cond)
        print(("PASS " if cond else "FAIL ") + name)

    with tempfile.TemporaryDirectory() as td:
        td = Path(td)
        bk, live = td / "bk", td / "live"
        live.mkdir()

        def snap(name, files, tamper=None):
            d = bk / name
            d.mkdir(parents=True)
            man = {}
            for rel, data in files.items():
                (d / rel).parent.mkdir(parents=True, exist_ok=True)
                (d / rel).write_bytes(data)
                man[rel] = hashlib.sha256(data).hexdigest()
            if tamper:
                (d / tamper).write_bytes(b"X" + (d / tamper).read_bytes()[1:])
            (d / "MANIFEST.json").write_text(json.dumps(man), encoding="utf-8")

        snap("2026-10-01", {"a.jsonl": b"1\n2\n", "b.jsonl": b"x\ny\n", "c.cfg": b"k=1", "s/d.jsonl": b"q\n"})
        snap("2026-10-05", {"a.jsonl": b"1\n2\n3\n", "b.jsonl": b"x\nY\n", "e.jsonl": b"e\n"}, tamper="e.jsonl")
        snap("2026-10-09", {"e.jsonl": b"e\nf\n"})
        (live / "a.jsonl").write_bytes(b"1\n2\n3\n4\n")
        (live / "b.jsonl").write_bytes(b"x\nY\nz\n")           # rewritten line 2, then appended
        (live / "c.cfg").write_bytes(b"k=2")
        (live / "s").mkdir()
        (live / "s" / "d.jsonl").write_bytes(b"")              # truncated
        rows = {(r["snapshot"], r["path"]): r for r in witness(bk, live, ["*.jsonl"])}
        a1 = rows[("2026-10-01", "a.jsonl")]
        check("intact + prefix ok with bytes added", a1["integrity"] == "INTACT" and a1["live"] == "PREFIX_OK"
              and a1["live_n"] == 4)
        b1 = rows[("2026-10-01", "b.jsonl")]
        check("rewrite caught at the exact byte", b1["live"] == "DIVERGES" and b1["live_n"] == 2)
        b2 = rows[("2026-10-05", "b.jsonl")]
        check("newer snapshot of rewritten file is prefix of live", b2["live"] == "PREFIX_OK")
        check("snapshot-to-snapshot order break", b2["order"] == "ORDER_BREAK")
        check("snapshot-to-snapshot order ok", rows[("2026-10-05", "a.jsonl")]["order"] == "ORDER_OK")
        check("non-append-only reports CHANGED", rows[("2026-10-01", "c.cfg")]["live"] == "CHANGED")
        check("truncated live is SHRUNK", rows[("2026-10-01", "s/d.jsonl")]["live"] == "SHRUNK")
        check("tampered backup is CORRUPT", rows[("2026-10-05", "e.jsonl")]["integrity"] == "CORRUPT")
        check("a corrupt snapshot is not used as the order baseline",
              rows[("2026-10-09", "e.jsonl")]["order"] == "-")
        check("file gone from live is GONE", rows[("2026-10-05", "e.jsonl")]["live"] == "GONE")
        # chunk-boundary divergence: differ at byte CHUNK + 5
        big = bytes(range(256)) * (CHUNK // 256 + 8)
        o, c = td / "o.bin", td / "c.bin"
        o.write_bytes(big)
        c.write_bytes(big[:CHUNK + 5] + b"\x00\x00" + big[CHUNK + 7:] + b"tail")
        check("divergence offset across a chunk boundary", prefix_relation(o, c) == ("DIVERGES", CHUNK + 5))
        c.write_bytes(big + b"more")
        check("prefix ok across chunks", prefix_relation(o, c) == ("PREFIX_OK", 4))
        c.write_bytes(big)
        check("identical", prefix_relation(o, c) == ("IDENTICAL", 0))
        try:
            witness(live, live, ["*.jsonl"])
            check("refuses a dir with no manifests", False)
        except ValueError:
            check("refuses a dir with no manifests", True)
    print("SELFTEST", "OK" if ok else "FAILED")
    return 0 if ok else 1


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("backups", nargs="?")
    ap.add_argument("live", nargs="?")
    ap.add_argument("--append-only", action="append")
    ap.add_argument("--manifest", default="MANIFEST.json")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args(argv)
    if a.selftest:
        return _selftest()
    if not (a.backups and a.live):
        ap.error("BACKUPS and LIVE required")
    globs = a.append_only or ["*.jsonl", "*.log", "*.md", "*.txt"]
    try:
        rows = witness(Path(a.backups), Path(a.live), globs, a.manifest)
    except (ValueError, OSError) as e:
        print(f"REFUSED: {e}", file=sys.stderr)
        return 2
    print(json.dumps(rows, indent=1) if a.json else render(rows))
    return 1 if any({r["integrity"], r["live"], r["order"]} & BAD for r in rows) else 0


if __name__ == "__main__":
    sys.exit(main())
