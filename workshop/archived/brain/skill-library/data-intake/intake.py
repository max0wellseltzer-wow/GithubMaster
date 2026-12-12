"""intake - validate, store and log one batch of feed rows (backs the data-intake skill).

One call per batch:
  1. validate the rows against a data contract (schema-contract);
  2. if it passes -> status "clean"; if it fails and quarantine=True and there is no schema drift -> status
     "quarantined" (bad rows split out, never stored as clean); otherwise -> status "rejected", nothing written;
  3. store the canonical raw batch content-addressed (content-store), plus the clean / quarantined subsets;
  4. append an intake record {batch, rows, violations, drift, source, time, status, ...} to a write-ahead log
     (write-ahead-log). Same batch again -> status "duplicate", no second record.
Imports the sibling skills' tools; copies none. Pure stdlib + sibling skills.

    from intake import ingest
    rep = ingest(rows, contract, store_root="intake/store", wal_path="intake/intake.wal",
                 source="tv-poller", quarantine=False)
    rep["status"], rep["batch"], rep["record"]
    python intake.py --selftest
    python intake.py ROWS.(csv|jsonl|json) CONTRACT.json STORE_DIR WAL_PATH [--source S] [--quarantine]
"""
from __future__ import annotations

import datetime as _dt
import hashlib
import json
import os
import random
import re
import shutil
import sys
import tempfile
from pathlib import Path

SK = Path(__file__).resolve().parents[1]
for _s in ("schema-contract", "content-store", "write-ahead-log"):
    sys.path.insert(0, str(SK / _s))

from contract import validate, load_rows   # noqa: E402
from cas import Store                       # noqa: E402
from wal import WAL, replay                 # noqa: E402


def canonical(rows) -> bytes:
    """Byte-stable encoding of a batch: same rows -> same bytes -> same hash."""
    return json.dumps(rows, sort_keys=True, separators=(",", ":"), ensure_ascii=False, default=str).encode("utf-8")


def ingest(rows, contract, store_root, wal_path, source, quarantine=False, now=None):
    if not isinstance(rows, list) or not all(isinstance(r, dict) for r in rows):
        raise TypeError("rows must be a list of dicts")
    raw = canonical(rows)
    batch = hashlib.sha256(raw).hexdigest()
    rep = validate(rows, contract, examples=max(1, len(rows)))      # keep every bad row number
    viol = {k: g["count"] for k, g in rep["violations"].items()}
    drift = {k: g["count"] for k, g in rep["drift"].items()}
    out = {"batch": batch, "rows": len(rows), "violations": viol, "drift": drift, "summary": rep["summary"]}
    w = WAL(wal_path)
    for _, rec in replay(wal_path, base_seq=w.base_seq).records:
        if rec.get("batch") == batch:
            return {**out, "status": "duplicate", "record": rec}
    if rep["ok"]:
        status, bad_rows = "clean", []
    elif quarantine and not drift:
        status = "quarantined"
        bad_rows = sorted({i for g in rep["violations"].values() for i in g["rows"]})
    else:
        why = "schema drift cannot be quarantined row by row" if drift else "violations and quarantine=False"
        return {**out, "status": "rejected", "reason": why, "record": None}
    store = Store(store_root)
    stored = store.put(raw)
    assert stored == batch
    record = {"batch": batch, "rows": len(rows), "violations": viol, "drift": drift, "source": source,
              "time": now or _dt.datetime.now(_dt.timezone.utc).isoformat(), "status": status}
    if status == "quarantined":
        bad = set(bad_rows)
        record["quarantined_rows"] = bad_rows
        record["clean_hash"] = store.put(canonical([r for i, r in enumerate(rows, 1) if i not in bad]))
        record["quarantine_hash"] = store.put(canonical([r for i, r in enumerate(rows, 1) if i in bad]))
    seq = w.append(record)
    return {**out, "status": status, "record": record, "seq": seq}


# ------------------------------------------------- raw-body sniff + quarantine (before any parse or write)
SPREADSHEETML = b"urn:schemas-microsoft-com:office:spreadsheet"
_BARE_AMP = re.compile(rb"&(?!(amp|lt|gt|quot|apos|#[0-9]+|#x[0-9a-fA-F]+);)")


def sniff_body(body: bytes, expect: str = "any") -> str:
    """'' when the bytes look like the data format `expect` (json | csv | xml | xlsx | any), else the reason in words.
    A web page where data should be is the classic: on 2026-10-21 FRED's maintenance page was saved as all 172
    data files (L7049). Call this on every downloaded body BEFORE writing it under a data folder."""
    head = body[:2048].lstrip(b"\xef\xbb\xbf \t\r\n").lower()
    if head.startswith((b"<!doctype html", b"<html")) or b"<html" in head[:512] or b"<body" in head[:512]:
        return "HTML page, not data (maintenance / login / error page?)"
    if not body.strip():
        return "empty body"
    if expect == "xlsx":
        return "" if body[:4] == b"PK\x03\x04" else "not a .xlsx (zip) file"
    if SPREADSHEETML in body[:4096]:
        if expect in ("xml", "any"):
            return ""
        return "SpreadsheetML (Excel 2003 XML), not %s - iShares 'csv' links send this; parse as XML after fix_bare_ampersands" % expect
    if expect == "json":
        return "" if head[:1] in (b"{", b"[") else "not JSON (first byte %r)" % head[:1]
    if expect == "xml":
        return "" if head.startswith(b"<?xml") or head[:1] == b"<" else "not XML"
    if expect == "csv":
        return "" if b"," in head.split(b"\n", 1)[0] or b"\t" in head.split(b"\n", 1)[0] else "no delimiter in the first line"
    return ""


def fix_bare_ampersands(raw: bytes) -> bytes:
    """iShares SpreadsheetML carries a bare & in fund names ("S&P"): ElementTree stops with 'not well-formed
    (invalid token)' (2026-10-22 L10855). Escape every & that does not start an entity."""
    return _BARE_AMP.sub(b"&amp;", raw)


def quarantine_files(paths, root, date: str, label: str = "html", apply: bool = False):
    """Plan (apply=False) or do (apply=True) the move of rejected files to root/_rejected_<label>_<date>/<relative
    path>. NEVER deletes: the junk is evidence of what the server sent. A name already taken there gets a .1, .2 suffix.
    Returns [(src, dst)]."""
    root = Path(root)
    qdir = root / f"_rejected_{label}_{date}"
    moves = []
    for p in map(Path, paths):
        rel = p.resolve().relative_to(root.resolve())
        dst, n = qdir / rel, 0
        while dst.exists() or any(dst == d for _, d in moves):
            n += 1
            dst = (qdir / rel).with_name(f"{rel.name}.{n}")
        moves.append((p, dst))
    if apply:
        for src, dst in moves:
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.move(str(src), str(dst))
    return moves


def sniff_tree(folder, expect="any"):
    """[(path, reason)] for every file under folder whose body is not data. Read-only."""
    out = []
    for p in sorted(Path(folder).rglob("*")):
        if p.is_file():
            why = sniff_body(p.read_bytes(), expect)
            if why:
                out.append((p, why))
    return out


# -------------------------------------------------------------------- selftest
_CONTRACT = {
    "columns": {"ts": {"type": "datetime"}, "sym": {"type": "str"},
                "open": {"type": "float", "min": 0}, "high": {"type": "float", "min": 0},
                "low": {"type": "float", "min": 0}, "close": {"type": "float", "min": 0}},
    "unique": ["sym", "ts"],
    "rules": {"high_ge_low": "high >= low", "hl_brackets_oc": "high >= max(open, close) and low <= min(open, close)"},
}


def _bars(rng, n, t0):
    out, px = [], 100.0
    for h in range(n):
        o, c = px, px * (1 + rng.gauss(0, 0.01))
        out.append({"ts": (t0 + _dt.timedelta(hours=h)).isoformat(), "sym": "AAA", "open": round(o, 4),
                    "high": round(max(o, c) + 0.1, 4), "low": round(min(o, c) - 0.1, 4), "close": round(c, 4)})
        px = c
    return out


def _selftest() -> bool:
    ok = {}
    rng = random.Random("intake/selftest")
    root = tempfile.mkdtemp(prefix="intake-selftest-")
    try:
        sroot, wpath = os.path.join(root, "store"), os.path.join(root, "intake.wal")
        good = _bars(rng, 50, _dt.datetime(2026, 1, 1))
        a = ingest(good, _CONTRACT, sroot, wpath, "feedA", now="2026-10-15T00:00:00+00:00")
        st = Store(sroot)
        ok["clean batch: stored content-addressed, one WAL record"] = (
            a["status"] == "clean" and json.loads(st.get(a["batch"])) == good and len(replay(wpath).records) == 1)
        rec = replay(wpath).records[0][1]
        ok["record carries batch hash, rows, violations, source, time"] = (
            rec["batch"] == hashlib.sha256(canonical(good)).hexdigest() and rec["rows"] == 50
            and rec["violations"] == {} and rec["source"] == "feedA" and rec["time"].startswith("2026-10-15"))
        b = ingest([dict(r) for r in good], _CONTRACT, sroot, wpath, "feedA")
        ok["re-ingest same batch: duplicate, no second record"] = (
            b["status"] == "duplicate" and len(replay(wpath).records) == 1 and sum(1 for _ in st.iter_hashes()) == 1)
        bad = _bars(rng, 50, _dt.datetime(2026, 2, 1))
        bad[9]["high"], bad[9]["low"] = bad[9]["low"], bad[9]["high"]          # planted high < low on row 10
        n_blobs = sum(1 for _ in st.iter_hashes())
        c = ingest(bad, _CONTRACT, sroot, wpath, "feedB")
        ok["planted high<low batch rejected: nothing stored, nothing logged"] = (
            c["status"] == "rejected" and c["violations"].get("rule:high_ge_low") == 1
            and sum(1 for _ in st.iter_hashes()) == n_blobs and len(replay(wpath).records) == 1)
        d = ingest(bad, _CONTRACT, sroot, wpath, "feedB", quarantine=True)
        clean_part = json.loads(st.get(d["record"]["clean_hash"]))
        q_part = json.loads(st.get(d["record"]["quarantine_hash"]))
        ok["quarantine flag: bad row split out, never in the clean blob"] = (
            d["status"] == "quarantined" and d["record"]["quarantined_rows"] == [10] and len(clean_part) == 49
            and q_part == [bad[9]] and bad[9] not in clean_part and len(replay(wpath).records) == 2)
        drifted = [dict(r, note="x") for r in _bars(rng, 20, _dt.datetime(2026, 3, 1))]
        e = ingest(drifted, _CONTRACT, sroot, wpath, "feedC", quarantine=True)
        ok["schema drift (new column) rejected even with quarantine"] = (
            e["status"] == "rejected" and "new_column:note" in e["drift"] and len(replay(wpath).records) == 2)
        n, corrupt = st.verify_all()
        seqs = [s for s, _ in replay(wpath).records]
        ok["store verifies and WAL seqs run 1..2 after reopen"] = not corrupt and n == 4 and seqs == [1, 2]
        raised = 0
        for junk in ("not rows", [1, 2]):
            try:
                ingest(junk, _CONTRACT, sroot, wpath, "x")
            except TypeError:
                raised += 1
        ok["planted bad input (non-list / non-dict rows) rejected"] = raised == 2

        page = b"\r\n<!DOCTYPE html>\n<html><head><title>FRED - Maintenance</title></head><body>down</body></html>"
        ok["sniff: a maintenance page is refused as json and as csv; real json/csv/xlsx pass"] = (
            sniff_body(page, "json").startswith("HTML") and sniff_body(page, "csv").startswith("HTML")
            and sniff_body(b'{"observations": []}', "json") == "" and sniff_body(b"a,b\r\n1,2\r\n", "csv") == ""
            and sniff_body(b"PK\x03\x04rest", "xlsx") == "" and sniff_body(b"<html>maintenance</html>", "xlsx") != "")
        ss = (b'<?xml version="1.0"?>\n<ss:Workbook xmlns:ss="urn:schemas-microsoft-com:office:spreadsheet">'
              b'<ss:Worksheet ss:Name="Holdings"><ss:Table><ss:Row><ss:Cell><ss:Data>S&P 500</ss:Data></ss:Cell>'
              b'</ss:Row></ss:Table></ss:Worksheet></ss:Workbook>')
        import xml.etree.ElementTree as ET
        try:
            ET.fromstring(ss)
            bare_breaks = False
        except ET.ParseError:
            bare_breaks = True
        fixed = ET.fromstring(fix_bare_ampersands(ss))
        ok["SpreadsheetML 'csv': named in words; bare & breaks ET, fix_bare_ampersands parses it"] = (
            "SpreadsheetML" in sniff_body(ss, "csv") and sniff_body(ss, "xml") == "" and bare_breaks
            and "S&P 500" in "".join(fixed.itertext()) and fix_bare_ampersands(b"a &amp; b &#38;") == b"a &amp; b &#38;")
        pool = Path(root) / "pool"
        (pool / "series").mkdir(parents=True)
        (pool / "series" / "A.csv").write_bytes(page)
        (pool / "series" / "B.csv").write_bytes(b"date,value\n2026-10-01,1\n")
        bad = [p for p, _ in sniff_tree(pool, "csv")]
        plan = quarantine_files(bad, pool, "2026-10-21")
        ok["dry-run quarantine plans the move of the 1 html file and touches nothing"] = (
            len(plan) == 1 and plan[0][1] == pool / "_rejected_html_2026-10-21" / "series" / "A.csv"
            and (pool / "series" / "A.csv").exists() and not (pool / "_rejected_html_2026-10-21").exists())
        quarantine_files(bad, pool, "2026-10-21", apply=True)
        (pool / "series" / "A.csv").write_bytes(page)                       # the junk comes back on the next pull
        again = quarantine_files([pool / "series" / "A.csv"], pool, "2026-10-21", apply=True)
        kept = sorted(p.name for p in (pool / "_rejected_html_2026-10-21" / "series").iterdir())
        ok["apply moves, never deletes; a second copy gets .1, the good file stays"] = (
            kept == ["A.csv", "A.csv.1"] and again[0][1].name == "A.csv.1" and (pool / "series" / "B.csv").exists()
            and sniff_tree(pool / "series", "csv") == [])
    finally:
        shutil.rmtree(root, ignore_errors=True)
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    return all(ok.values())


def main(argv) -> int:
    if not argv or argv[0] == "--selftest":
        return 0 if _selftest() else 1
    if argv[0] == "--sniff":                 # --sniff FOLDER [--expect json|csv|xml|xlsx|any]   (read-only)
        expect = argv[argv.index("--expect") + 1] if "--expect" in argv else "any"
        files = [p for p in Path(argv[1]).rglob("*") if p.is_file()]
        bad = sniff_tree(argv[1], expect)
        reasons = {}
        for _, why in bad:
            reasons[why] = reasons.get(why, 0) + 1
        for p, why in bad[:5]:
            print(f"NOT DATA  {p}  {why}")
        print(f"{len(bad)} of {len(files)} files are not {expect} data" + "".join(f"; {n}x {w}" for w, n in reasons.items()))
        return 1 if bad else 0
    if len(argv) < 4:
        print(__doc__)
        return 2
    src = argv[argv.index("--source") + 1] if "--source" in argv else os.path.basename(argv[0])
    with open(argv[1], encoding="utf-8") as fh:
        contract = json.load(fh)
    rep = ingest(load_rows(argv[0]), contract, argv[2], argv[3], src, quarantine="--quarantine" in argv)
    print(json.dumps(rep, indent=2, default=str))
    return 0 if rep["status"] in ("clean", "duplicate", "quarantined") else 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
