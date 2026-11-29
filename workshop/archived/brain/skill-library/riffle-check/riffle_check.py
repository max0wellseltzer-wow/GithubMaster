"""riffle_check.py - is a merged log an honest riffle of its sources?

A riffle shuffle interleaves two packets and keeps the order inside each packet (the invariant behind card magic's
Gilbreath principle). An honest union-merge of append-only files (progress.txt, errata, ledgers, MAX_PROMPTS) is a
riffle: every source's lines appear in the merged file IN THEIR ORIGINAL ORDER, nothing is lost, nothing new
appears. This checks exactly that:
  DROPPED    a source line the merged file does not contain (enough times)
  REORDERED  a source line present in the merged file, but not after that source's previous line
  INVENTED   merged lines (or extra copies) that no source contains
and, when every line is unique, how many times the merged order switches source (the riffle's "cuts").

    python riffle_check.py MERGED SOURCE1 SOURCE2 [...] [--key FIELD] [--ignore-blank] [--json]
    python riffle_check.py --selftest

Lines compare with CR stripped; --key compares JSON lines by one field (e.g. "hash" or "id"). A source that is the
common base of the others may be passed too (its lines then appear in every source and must still be in order).
Exit 0 VALID RIFFLE, 1 BROKEN, 2 bad input. Read-only.
"""
from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
from pathlib import Path


def read_keys(path, key=None, ignore_blank=False):
    out = []
    with open(path, encoding="utf-8", errors="replace", newline="") as fh:
        for line in fh:
            s = line.rstrip("\n").rstrip("\r")
            if ignore_blank and not s.strip():
                continue
            if key:
                try:
                    obj = json.loads(s)
                    s = json.dumps(obj.get(key), sort_keys=True) if isinstance(obj, dict) else s
                except ValueError:
                    pass
            out.append(s)
    return out


def riffle(merged, sources):
    """Pure core. merged: list of keys; sources: dict name -> list of keys."""
    mcount = Counter(merged)
    problems = []
    for name, src in sources.items():
        pos, scount = 0, Counter(src)
        for i, s in enumerate(src):
            j = next((k for k in range(pos, len(merged)) if merged[k] == s), None)
            if j is not None:
                pos = j + 1
                continue
            kind = "REORDERED" if mcount[s] >= scount[s] else "DROPPED"
            problems.append({"kind": kind, "source": name, "source_line": i + 1, "text": s[:120]})
    need = Counter()
    for src in sources.values():
        for s, c in Counter(src).items():
            need[s] = max(need[s], c)          # shared lines (a common base) count once
    extra = mcount - need
    for s, c in sorted(extra.items()):
        problems.append({"kind": "INVENTED", "source": None, "source_line": None, "text": s[:120], "copies": c})
    owner = {}
    for name, src in sources.items():
        for s in src:
            owner.setdefault(s, set()).add(name)
    cuts = None
    if all(len(v) == 1 for v in owner.values()) and all(c == 1 for c in mcount.values()):
        labels = [next(iter(owner[s])) for s in merged if s in owner]
        cuts = sum(1 for a, b in zip(labels, labels[1:]) if a != b)
    return {"merged_lines": len(merged), "problems": problems, "cuts": cuts,
            "verdict": "BROKEN" if problems else "VALID RIFFLE"}


def _selftest() -> int:
    import tempfile
    ok = True

    def check(name, cond):
        nonlocal ok
        ok &= bool(cond)
        print(("PASS " if cond else "FAIL ") + name)

    ours, theirs = ["a1", "a2", "a3"], ["b1", "b2"]
    r = riffle(["a1", "b1", "a2", "b2", "a3"], {"ours": ours, "theirs": theirs})
    check("valid riffle", r["verdict"] == "VALID RIFFLE" and r["cuts"] == 4)
    r = riffle(["a1", "a2", "a3", "b1", "b2"], {"ours": ours, "theirs": theirs})
    check("ours-then-theirs is one cut", r["cuts"] == 1)
    r = riffle(["a1", "a3", "b1", "a2", "b2"], {"ours": ours, "theirs": theirs})
    check("reordered line found", [p["kind"] for p in r["problems"]] == ["REORDERED"]
          and r["problems"][0]["source_line"] == 3)
    r = riffle(["a1", "a2", "b1", "b2"], {"ours": ours, "theirs": theirs})
    check("dropped line found", [(p["kind"], p["text"]) for p in r["problems"]] == [("DROPPED", "a3")])
    r = riffle(["a1", "a2", "a3", "X", "b1", "b2", "b2"], {"ours": ours, "theirs": theirs})
    check("invented line and extra copy found", sorted((p["text"], p["copies"]) for p in r["problems"]) ==
          [("X", 1), ("b2", 1)])
    base = ["h1", "h2"]
    r = riffle(["h1", "h2", "a", "b"], {"base": base, "ours": base + ["a"], "theirs": base + ["b"]})
    check("common base counted once", r["verdict"] == "VALID RIFFLE" and r["cuts"] is None)
    check("one merged line cannot serve two source copies", [p["kind"] for p in riffle(["x"], {"s": ["x", "x"]})[
        "problems"]] == ["DROPPED"])
    r = riffle(["h1", "h1", "h2", "a", "b"], {"base": base, "ours": base + ["a"], "theirs": base + ["b"]})
    check("an extra copy of a shared base line is INVENTED", [p["kind"] for p in r["problems"]] == ["INVENTED"])
    r = riffle(["dup", "dup"], {"s": ["dup"]})
    check("duplicate of a source line is INVENTED", [p["kind"] for p in r["problems"]] == ["INVENTED"])
    r = riffle(["x", "x"], {"s": ["x", "x"]})
    check("repeated lines in a source are fine when kept", r["verdict"] == "VALID RIFFLE")
    with tempfile.TemporaryDirectory() as td:
        d = Path(td)
        (d / "m.jsonl").write_bytes(b'{"id":1,"t":"a"}\r\n{"id":2,"t":"b-edited"}\r\n')
        (d / "o.jsonl").write_bytes(b'{"id":1,"t":"a"}\n')
        (d / "t.jsonl").write_bytes(b'{"id":2,"t":"b"}\n')
        m, o, t = (read_keys(d / f, "id") for f in ("m.jsonl", "o.jsonl", "t.jsonl"))
        check("--key compares one field, CRLF-safe", riffle(m, {"o": o, "t": t})["verdict"] == "VALID RIFFLE")
        (d / "crlf.txt").write_bytes(b"a1\r\nb1\r\n")
        (d / "lf1.txt").write_bytes(b"a1\n")
        (d / "lf2.txt").write_bytes(b"b1\n")
        check("CRLF merged vs LF sources is still a riffle", main([str(d / "crlf.txt"), str(d / "lf1.txt"),
                                                                   str(d / "lf2.txt")]) == 0)
        check("cli without --key sees the edited line", main([str(d / "m.jsonl"), str(d / "o.jsonl"),
                                                               str(d / "t.jsonl")]) == 1)
    print("SELFTEST", "OK" if ok else "FAILED")
    return 0 if ok else 1


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("files", nargs="*")
    ap.add_argument("--key")
    ap.add_argument("--ignore-blank", action="store_true")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args(argv)
    if a.selftest:
        return _selftest()
    if len(a.files) < 2:
        ap.error("MERGED and at least one SOURCE required")
    try:
        merged = read_keys(a.files[0], a.key, a.ignore_blank)
        sources = {}
        for f in a.files[1:]:
            sources[f if f not in sources else f + "#2"] = read_keys(f, a.key, a.ignore_blank)
    except OSError as e:
        print(f"REFUSED: {e}", file=sys.stderr)
        return 2
    r = riffle(merged, sources)
    if a.json:
        print(json.dumps(r, indent=1))
    else:
        cuts = "" if r["cuts"] is None else f", {r['cuts']} cut(s)"
        print(f"{r['verdict']}: {r['merged_lines']} merged lines from {len(sources)} source(s){cuts}, "
              f"{len(r['problems'])} problem(s)")
        for p in r["problems"][:50]:
            where = f" ({p['source']} line {p['source_line']})" if p["source"] else f" x{p.get('copies', 1)}"
            print(f"  {p['kind']}{where}: {p['text']}")
    return 1 if r["problems"] else 0


if __name__ == "__main__":
    sys.exit(main())
