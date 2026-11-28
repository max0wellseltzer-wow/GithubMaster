"""blockchain-decisions: a sidecar sha256 hash chain over the rows of a markdown table (DECISIONS.md style).

The table is NEVER edited. The chain is printed to stdout; you save it where you like.

python decision_chain.py seal TABLE.md                > TABLE.chain.jsonl
python decision_chain.py verify TABLE.md TABLE.chain.jsonl
python decision_chain.py extend TABLE.md TABLE.chain.jsonl   >> TABLE.chain.jsonl   (only new rows, only if INTACT)
python decision_chain.py --selftest

Row key = the first cell (D71, D158 ...). Row hash = sha256 of the cells, whitespace-collapsed, CRLF-blind.
link_i = sha256(link_{i-1} + row_sha_i), genesis link = 64 zeros.
verify: CHAIN-BROKEN (the sidecar itself was altered), EDITED, DELETED, INSERTED (a new row placed before
sealed ones), REORDERED, DUPLICATE-KEY  -> TAMPERED (exit 2); only UNSEALED new rows at the end -> INTACT (exit 0).
"""
import argparse, hashlib, json, re, sys, tempfile
from pathlib import Path

GENESIS = "0" * 64
SEP = re.compile(r"^\|?\s*:?-{3,}:?\s*(\|\s*:?-{3,}:?\s*)*\|?\s*$")


def rows(text):
    """(key, row_sha) for every data row of every pipe table, header rows skipped"""
    out, prev_was_table = [], False
    lines = text.replace("\r\n", "\n").split("\n")
    for i, ln in enumerate(lines):
        s = ln.strip()
        if not s.startswith("|"):
            prev_was_table = False
            continue
        nxt = lines[i + 1].strip() if i + 1 < len(lines) else ""
        if SEP.match(s) or (not prev_was_table and SEP.match(nxt)):
            prev_was_table = True          # separator or header row
            continue
        prev_was_table = True
        cells = [re.sub(r"\s+", " ", c.strip()) for c in s.strip("|").split("|")]
        out.append((cells[0], hashlib.sha256("|".join(cells).encode("utf-8")).hexdigest()))
    return out


def link(prev, row_sha):
    return hashlib.sha256((prev + row_sha).encode("ascii")).hexdigest()


def seal(table_rows, start=0, prev=GENESIS):
    out = []
    for i, (k, h) in enumerate(table_rows[start:], start):
        prev = link(prev, h)
        out.append({"i": i, "key": k, "row_sha": h, "link": prev})
    return out


def verify(table_rows, chain):
    findings = []
    prev = GENESIS
    for n, e in enumerate(chain):
        if e.get("i") != n or link(prev, e["row_sha"]) != e["link"]:
            return "TAMPERED", [("CHAIN-BROKEN", f"sidecar entry {n} does not link to its predecessor")]
        prev = e["link"]
    keys = [k for k, _ in table_rows]
    for k in sorted({k for k in keys if keys.count(k) > 1}):
        findings.append(("DUPLICATE-KEY", k))
    tpos = {k: i for i, (k, _) in enumerate(table_rows)}
    thash = dict(table_rows)
    ckeys = [e["key"] for e in chain]
    for e in chain:
        if e["key"] not in tpos:
            findings.append(("DELETED", e["key"]))
        elif thash[e["key"]] != e["row_sha"]:
            findings.append(("EDITED", e["key"]))
    present = [k for k, _ in table_rows if k in set(ckeys)]
    expect = [k for k in ckeys if k in tpos]
    if present != expect:
        bad = next(a for a, b in zip(present, expect) if a != b)
        findings.append(("REORDERED", f"first out of place: {bad}"))
    last_sealed = max((tpos[k] for k in ckeys if k in tpos), default=-1)
    unsealed = []
    for i, (k, _) in enumerate(table_rows):
        if k not in set(ckeys):
            if i < last_sealed:
                findings.append(("INSERTED", k))
            else:
                unsealed.append(k)
    verdict = "TAMPERED" if findings else "INTACT"
    if unsealed:
        findings.append(("UNSEALED", f"+{len(unsealed)} new row(s): {', '.join(unsealed[:5])}"))
    return verdict, findings


def read_chain(p):
    return [json.loads(x) for x in Path(p).read_text(encoding="utf-8").splitlines() if x.strip()]


def _selftest():
    ok = True

    def check(name, cond):
        nonlocal ok
        ok &= bool(cond)
        print(("PASS " if cond else "FAIL ") + name)

    t = "# Decisions\n\n| id | ruling | date |\n|---|---|---|\n| D1 | use git | 10-01 |\n| D2 | paper only | 10-02 |\n| D3 | no kraken | 10-03 |\n"
    ch = seal(rows(t))
    check("seal covers 3 data rows, header skipped", [e["key"] for e in ch] == ["D1", "D2", "D3"])
    check("untouched table is INTACT", verify(rows(t), ch) == ("INTACT", []))
    check("CRLF and spacing changes stay INTACT", verify(rows(t.replace("\n", "\r\n").replace("| use git |", "|  use   git |")), ch)[0] == "INTACT")
    v, f = verify(rows(t.replace("paper only", "live trading")), ch)
    check("edited ruling is EDITED", v == "TAMPERED" and ("EDITED", "D2") in f)
    v, f = verify(rows(t.replace("| D3 | no kraken | 10-03 |\n", "")), ch)
    check("removed row is DELETED", ("DELETED", "D3") in f)
    v, f = verify(rows(t.replace("| D2 |", "| D2b | sneaky | 10-02 |\n| D2 |")), ch)
    check("row slipped in before sealed rows is INSERTED", ("INSERTED", "D2b") in f)
    sw = t.replace("| D2 | paper only | 10-02 |\n| D3 | no kraken | 10-03 |", "| D3 | no kraken | 10-03 |\n| D2 | paper only | 10-02 |")
    check("swapped rows are REORDERED", any(x[0] == "REORDERED" for x in verify(rows(sw), ch)[1]))
    t2 = t + "| D4 | new rule | 10-04 |\n"
    v, f = verify(rows(t2), ch)
    check("appended row is UNSEALED and still INTACT", v == "INTACT" and f and f[0][0] == "UNSEALED")
    ch2 = ch + seal(rows(t2), start=len(ch), prev=ch[-1]["link"])
    check("extend then verify is clean", verify(rows(t2), ch2) == ("INTACT", []))
    forged = [dict(e) for e in ch]
    forged[1]["row_sha"] = rows(t.replace("paper only", "live"))[1][1]
    check("rehashing one sidecar entry is CHAIN-BROKEN", verify(rows(t), forged)[1][0][0] == "CHAIN-BROKEN")
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "c.jsonl"
        p.write_text("".join(json.dumps(e) + "\n" for e in ch), encoding="utf-8")
        check("sidecar file round trip", read_chain(p) == ch)
    return ok


def main(argv=None):
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", nargs="?", choices=["seal", "verify", "extend"])
    ap.add_argument("table", nargs="?")
    ap.add_argument("chain", nargs="?")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args(argv)
    if a.selftest:
        return 0 if _selftest() else 1
    if not (a.cmd and a.table):
        ap.error("need a command and TABLE.md")
    tr = rows(Path(a.table).read_text(encoding="utf-8"))
    if a.cmd == "seal":
        for e in seal(tr):
            print(json.dumps(e))
        return 0
    if not a.chain:
        ap.error("verify/extend need the chain file")
    ch = read_chain(a.chain)
    v, f = verify(tr, ch)
    if a.cmd == "verify":
        for kind, what in f:
            print(f"  {kind:<14} {what}")
        print(f"{len(ch)} sealed rows, {len(tr)} table rows; VERDICT {v}")
        return 0 if v == "INTACT" else 2
    if v != "INTACT":
        print(f"refusing to extend a {v} chain", file=sys.stderr)
        return 2
    for e in seal(tr, start=len(ch), prev=ch[-1]["link"] if ch else GENESIS):
        print(json.dumps(e))
    return 0


if __name__ == "__main__":
    sys.exit(main())
