"""row_append - append ONE numbered ledger row (a D decision table row, an E erratum, or a plain progress line) safely.

    python row_append.py FILE --kind D --row "| D? | **Title.** text | DECIDED |" [--also-taken 165,166]
    python row_append.py FILE --kind E --row "- E? [DATA] what broke and the fix"
    python row_append.py FILE --row "- 2026-10-16 progress line"                     # plain line, no number
    ... add  --write --claim-id ID --pen-chain WRITER_CHAIN   to really append
    python row_append.py --selftest

What it checks before it would write:
  * the number: "D?" / "E?" becomes 1 + the highest id DEFINED in the file (a line that starts with the id after
    "|", "-", "*", "#", "**"), or in --also-taken (ids claimed elsewhere, e.g. next_free_id.py's NEXT_FREE - 1);
    an explicit number that is already defined is refused;
  * the shape: a table row must be one line, start and end with "|" and have as many cells as the last row of
    the same kind; an E entry needs a [CLASS] from --classes (default: the errata classes); continuation lines
    of a multi-line entry must be indented;
  * the bytes: the file's line ending (CRLF or LF, by majority) is used, and a missing final newline is added
    first so the new row never glues onto the last line.
DRY RUN by default: prints the exact row and changes nothing. --write also needs the pen: --claim-id must hash
(sha256) to the claim_id_sha256 of the OPEN claim on --pen-chain; otherwise it refuses. Just before appending
it re-reads the file and refuses if anything changed since it planned (a concurrent writer); after appending it
re-reads and checks the old bytes are an exact prefix, the new id is the last defined one and the file ends
with a newline. The claim id is never printed.
Exit: 0 ok (dry run or written), 2 bad args or bad shape, 3 pen refused, 4 file changed under us / post-check failed.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
import tempfile
from pathlib import Path

CLASSES = ("TIME", "TRUST", "CONCURRENCY", "CRASH", "ENCODING", "CONTRACT", "TEST-GAP", "LOOKAHEAD", "DATA", "DOC",
           "PLATFORM", "SCOPE")


class Refuse(Exception):
    def __init__(self, code: int, msg: str):
        super().__init__(msg)
        self.code = code


def def_re(kind: str) -> re.Pattern:
    return re.compile(r"^[ \t]*(?:[-*|#]+[ \t]*)*(?:\*\*)?" + re.escape(kind) + r"(\d+)\b", re.M)


def defined(text: str, kind: str) -> list:
    return [int(m.group(1)) for m in def_re(kind).finditer(text)]


def cells(line: str) -> int:
    return len(line.strip().strip("|").split("|"))


def eol_of(data: bytes) -> bytes:
    crlf = data.count(b"\r\n")
    return b"\r\n" if crlf and crlf >= data.count(b"\n") - crlf else b"\n"


def plan(data: bytes, row: str, kind: str | None, also_taken=(), classes=CLASSES) -> dict:
    text = data.decode("utf-8")
    row = row.replace("\r\n", "\n").rstrip("\n")
    new_id = None
    if kind:
        taken = defined(text, kind)
        m = re.search(re.escape(kind) + r"(\?|\d+)", row)
        if not m:
            raise Refuse(2, f"the row must name its id as {kind}? (or an explicit {kind}<n>)")
        if m.group(1) == "?":
            new_id = max(taken + list(also_taken) + [0]) + 1
            row = row[:m.start(1)] + str(new_id) + row[m.end(1):]
        else:
            new_id = int(m.group(1))
            if new_id in taken or new_id in also_taken:
                raise Refuse(2, f"{kind}{new_id} is already defined")
        if def_re(kind).match(row) is None or defined(row, kind)[:1] != [new_id]:
            raise Refuse(2, f"the row does not START with {kind}{new_id} after its table/list marker")
        if row.lstrip().startswith("|"):
            if "\n" in row:
                raise Refuse(2, "a table row must be one line")
            if not row.rstrip().endswith("|"):
                raise Refuse(2, "a table row must end with |")
            last = [ln for ln in text.splitlines() if def_re(kind).match(ln) and ln.lstrip().startswith("|")]
            if last and cells(last[-1]) != cells(row):
                raise Refuse(2, f"the row has {cells(row)} cells, the last {kind} row has {cells(last[-1])}")
        if kind == "E" and classes:
            cm = re.search(r"\[([A-Z][A-Z-]+)\]", row)
            if not cm or cm.group(1) not in classes:
                raise Refuse(2, f"an E entry needs a [CLASS] from {', '.join(classes)}")
    if any(ln and not ln[0].isspace() for ln in row.split("\n")[1:]):
        raise Refuse(2, "continuation lines of a multi-line entry must be indented")
    eol = eol_of(data)
    add = row.replace("\n", eol.decode()).encode("utf-8") + eol
    if data and not data.endswith(b"\n"):
        add = eol + add
    return {"id": new_id, "kind": kind, "row": row, "bytes": add, "eol": "CRLF" if eol == b"\r\n" else "LF",
            "sha_before": hashlib.sha256(data).hexdigest()}


def _norm(s: str) -> str:
    return " ".join(s.split())


def find_present(data: bytes, row: str, kind: str | None, key: str | None = None):
    """Idempotent re-runs (--skip-if-present). Returns ("absent"|"present"|"conflict", id_or_None, why).
    present  = the same row is already in the file (whitespace and line endings ignored; for "D?" the text after the
               id matches a defined row, whatever its number), or a defined row / line contains --present-key;
    conflict = an explicit id (D175) is already defined with DIFFERENT text - never skipped, never appended.
    Born from d175.py being rewritten 3 times and a re-run script that reverted its own notes (2026-10-21, L7187)."""
    text = data.decode("utf-8").replace("\r\n", "\n")
    first = row.replace("\r\n", "\n").strip("\n").split("\n")[0]
    lines = text.split("\n")
    if not kind:
        if key:
            hit = next((ln for ln in lines if key in ln), None)
            return ("present", None, f"a line contains {key!r}") if hit else ("absent", None, "")
        return ("present", None, "the same line is already in the file") if _norm(first) in {_norm(x) for x in lines} \
            else ("absent", None, "")
    rx = def_re(kind)
    m = re.search(re.escape(kind) + r"(\?|\d+)", first)
    pat_rest = _norm(first[m.end():]) if m else None
    explicit = int(m.group(1)) if m and m.group(1) != "?" else None
    for ln in lines:
        dm = rx.match(ln)
        if not dm:
            continue
        lid = int(dm.group(1))
        same = pat_rest is not None and _norm(ln[dm.end():]) == pat_rest and _norm(ln[:dm.start(1) - len(kind)]) == \
            _norm(first[:m.start()])
        if key and key in ln:
            return "present", lid, f"{kind}{lid} contains {key!r}"
        if explicit is not None and lid == explicit:
            return ("present", lid, f"{kind}{lid} is already in the file, same text") if same else \
                ("conflict", lid, f"{kind}{lid} is already defined with different text - pick a new number "
                                  "(decision-renumber) or fix the row")
        if explicit is None and same:
            return "present", lid, f"the same row is already in the file as {kind}{lid}"
    return "absent", None, ""


def open_claim_hash(chain: Path) -> str | None:
    holder = None
    with open(chain, encoding="utf-8", errors="replace") as fh:
        for ln in fh:
            try:
                e = json.loads(ln)
            except json.JSONDecodeError:
                continue
            k = e.get("kind")
            if k == "CLAIM":
                holder = e
            elif k == "OVERRIDE":
                holder = None if (e.get("body") or {}).get("action") == "release" else e
            elif k == "RELEASE":
                holder = None
    return (holder.get("body") or {}).get("claim_id_sha256") if holder else None


def check_pen(claim_id: str | None, chain: str | None) -> None:
    if not claim_id or not chain:
        raise Refuse(3, "refused: --write needs --claim-id and --pen-chain (take the pen first)")
    want = open_claim_hash(Path(chain))
    if want is None:
        raise Refuse(3, "refused: the pen is not held (no open claim on the writer chain)")
    if hashlib.sha256(claim_id.encode("utf-8")).hexdigest() != want:
        raise Refuse(3, "refused: this claim id is not the open claim's (someone else holds the pen)")


def write(path: Path, p: dict) -> None:
    now = path.read_bytes()
    if hashlib.sha256(now).hexdigest() != p["sha_before"]:
        raise Refuse(4, "refused: the file changed since the row was planned (a concurrent writer) - re-run")
    with open(path, "ab") as fh:
        fh.write(p["bytes"])
    after = path.read_bytes()
    problems = []
    if after[:len(now)] != now:
        problems.append("old bytes are not an exact prefix")
    if not after.endswith(b"\n"):
        problems.append("no final newline")
    if p["kind"] and (defined(after.decode("utf-8"), p["kind"]) or [None])[-1] != p["id"]:
        problems.append(f"{p['kind']}{p['id']} is not the last defined id (a concurrent append?)")
    if problems:
        raise Refuse(4, "post-check FAILED: " + "; ".join(problems))


def main(argv: list) -> int:
    ap = argparse.ArgumentParser(description="append one numbered ledger row; dry run unless --write with the pen")
    ap.add_argument("file", nargs="?")
    ap.add_argument("--row")
    ap.add_argument("--kind")
    ap.add_argument("--also-taken", default="")
    ap.add_argument("--classes", default=",".join(CLASSES))
    ap.add_argument("--write", action="store_true")
    ap.add_argument("--claim-id")
    ap.add_argument("--pen-chain")
    ap.add_argument("--skip-if-present", action="store_true",
                    help="idempotent: exit 0 without writing when the same row (or --present-key) is already there")
    ap.add_argument("--present-key", help="text that identifies the row (implies --skip-if-present)")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args(argv)
    if a.selftest:
        return _selftest()
    if not a.file or a.row is None:
        print("bad args: FILE and --row are required", file=sys.stderr)
        return 2
    path = Path(a.file)
    try:
        if a.skip_if_present or a.present_key:
            st, pid, why = find_present(path.read_bytes(), a.row, a.kind, a.present_key)
            if st == "present":
                print(f"ALREADY PRESENT - {why}; nothing written")
                return 0
            if st == "conflict":
                print(f"refused: {why}", file=sys.stderr)
                return 2
        taken = [int(x) for x in a.also_taken.split(",") if x.strip()]
        p = plan(path.read_bytes(), a.row, a.kind, taken, tuple(c for c in a.classes.split(",") if c))
        label = f"{a.kind}{p['id']}" if a.kind else "plain line"
        if not a.write:
            print(f"DRY RUN - would append {label} to {path.name} ({p['eol']}):")
            print(p["row"])
            print("(add --write --claim-id ID --pen-chain WRITER_CHAIN to append)")
            return 0
        check_pen(a.claim_id, a.pen_chain)
        write(path, p)
        print(f"APPENDED {label} to {path.name} ({p['eol']}); pen claim verified; post-check OK")
        return 0
    except Refuse as r:
        print(str(r), file=sys.stderr)
        return r.code
    except (OSError, UnicodeDecodeError, ValueError) as ex:
        print(f"bad args: {ex}", file=sys.stderr)
        return 2


def _selftest() -> int:
    ok = {}
    D = ("| D | Decision | Status |\r\n|---|---|---|\r\n| D163 | a | DECIDED |\r\n| D164 | b | DECIDED |\r\n"
         "Mentions D999 in prose.\r\n").encode()
    p = plan(D, "| D? | **New.** c | DECIDED |", "D")
    ok["next id is 1 + the highest DEFINED id (a prose mention is not a claim)"] = p["id"] == 165
    ok["CRLF file gets CRLF bytes"] = p["bytes"] == b"| D165 | **New.** c | DECIDED |\r\n" and p["eol"] == "CRLF"
    ok["--also-taken lifts the number"] = plan(D, "| D? | c | DECIDED |", "D", [170])["id"] == 171

    def refused(fn) -> bool:
        try:
            fn()
        except Refuse:
            return True
        return False
    ok["wrong cell count is refused"] = refused(lambda: plan(D, "| D? | c |", "D"))
    ok["a taken explicit id is refused"] = refused(lambda: plan(D, "| D164 | c | DECIDED |", "D"))
    ok["a row not starting with its id is refused"] = refused(lambda: plan(D, "| x | D? | DECIDED |", "D"))
    E = b"# errata\n- E1 [DATA] one\n  continued\n- E2 [TIME] two"
    pe = plan(E, "- E? [CONCURRENCY] race in append", "E")
    ok["a missing final newline is added before the row"] = pe["bytes"] == b"\n- E3 [CONCURRENCY] race in append\n"
    ok["an E entry without a known [CLASS] is refused"] = refused(lambda: plan(E, "- E? [WEIRD] x", "E")) and \
        refused(lambda: plan(E, "- E? no class", "E"))
    ok["an unindented continuation line is refused"] = refused(lambda: plan(E, "- E? [DATA] x\nnot indented", "E"))
    ok["a plain progress line needs no id"] = plan(E, "- 2026-10-16 progress", None)["id"] is None
    with tempfile.TemporaryDirectory() as td:
        f = Path(td) / "DECISIONS.md"
        f.write_bytes(D)
        ch = Path(td) / "writer.chain.jsonl"
        cid = "c0ffee" * 5
        ch.write_text(json.dumps({"kind": "CLAIM", "body": {"claim_id_sha256": hashlib.sha256(cid.encode()).hexdigest()}})
                      + "\n", encoding="utf-8")
        row = "| D? | **New.** c | DECIDED |"
        ok["dry run writes nothing"] = main([str(f), "--kind", "D", "--row", row]) == 0 and f.read_bytes() == D
        ok["--write without a claim id is refused (3)"] = main([str(f), "--kind", "D", "--row", row, "--write",
                                                                "--pen-chain", str(ch)]) == 3 and f.read_bytes() == D
        ok["a wrong claim id is refused (3)"] = main([str(f), "--kind", "D", "--row", row, "--write", "--claim-id",
                                                      "nope", "--pen-chain", str(ch)]) == 3 and f.read_bytes() == D
        ok["the right claim id appends, post-check OK"] = main([str(f), "--kind", "D", "--row", row, "--write",
                                                                "--claim-id", cid, "--pen-chain", str(ch)]) == 0 \
            and f.read_bytes() == D + b"| D165 | **New.** c | DECIDED |\r\n"
        pl = plan(f.read_bytes(), row, "D")
        f.write_bytes(f.read_bytes() + b"| D166 | peer | DECIDED |\r\n")
        try:
            write(f, pl)
            ok["a file changed after planning is refused (4)"] = False
        except Refuse as r:
            ok["a file changed after planning is refused (4)"] = r.code == 4 and b"D166 | **New" not in f.read_bytes()
        ch.write_text(ch.read_text(encoding="utf-8") + json.dumps({"kind": "RELEASE", "body": {}}) + "\n",
                      encoding="utf-8")
        ok["a released pen refuses (3)"] = main([str(f), "--kind", "D", "--row", row, "--write", "--claim-id", cid,
                                                 "--pen-chain", str(ch)]) == 3
        # ---- --skip-if-present (2026-10-24): re-running the same append is a no-op, never a duplicate
        g = Path(td) / "D2.md"
        g.write_bytes(D)
        ch.write_text(ch.read_text(encoding="utf-8") + json.dumps({"kind": "CLAIM", "body": {
            "claim_id_sha256": hashlib.sha256(cid.encode()).hexdigest()}}) + "\n", encoding="utf-8")
        w = [str(g), "--kind", "D", "--row", row, "--write", "--claim-id", cid, "--pen-chain", str(ch),
             "--skip-if-present"]
        r1 = main(w)
        once = g.read_bytes()
        r2 = main(w)
        ok["--skip-if-present: first run appends, second run writes nothing"] = r1 == 0 and r2 == 0 \
            and g.read_bytes() == once and once.count(b"**New.** c") == 1
        ok["an explicit id already there with the SAME text is present (spacing ignored)"] = \
            find_present(once, "| D165 |  **New.** c | DECIDED |", "D")[0] == "present"
        ok["an explicit id already there with DIFFERENT text is a conflict, refused (2)"] = \
            find_present(once, "| D165 | **Other.** z | DECIDED |", "D")[0] == "conflict" and \
            main([str(g), "--kind", "D", "--row", "| D165 | **Other.** z | DECIDED |", "--skip-if-present"]) == 2
        ok["--present-key finds a reworded re-run"] = \
            find_present(once, "| D? | **New, reworded.** c | DECIDED |", "D", "**New.**")[:2] == ("present", 165)
        ok["planted: a different row under D? is absent (no false skip)"] = \
            find_present(once, "| D? | **Brand new.** q | DECIDED |", "D")[0] == "absent"
        ok["plain line skip-if-present"] = find_present(b"- a\n- 2026-10-16 progress\n", "- 2026-10-16  progress",
                                                        None)[0] == "present"
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    print("SELFTEST " + ("OK" if all(ok.values()) else "FAILED"))
    return 0 if all(ok.values()) else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
