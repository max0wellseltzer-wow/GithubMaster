"""mx_atlas - an append-only atlas of mathematical concepts, each bound to a plan item, a job and an oracle
(backs mx-atlas-row).

add    normalise the concept name (accents, case, possessives, punctuation, plural s), refuse a DUPLICATE (same
       normal form) or a NEAR_DUPLICATE (difflib ratio >= --near, default 0.88; --force-new to add anyway with the
       near match recorded), require a binding (a plan item id like K12, O05, IC 31, CDU01, or a section like §MX.3),
       a job (what the concept does there) and an oracle (how a wrong use would be caught: 3+ words naming a method -
       brute force, enumerate, compare, simulate, sample, cross-check, prove, test, bound); with --plan the binding
       must appear in the plan text. Appends one JSON line; never rewrites the atlas.
check  lint every row the same way (duplicates across rows, missing binding / job / oracle, bindings absent from
       --plan) without writing.

    python mx_atlas.py add ATLAS.jsonl --name "Newman's lemma" --binding K12 --job "..." --oracle "..." [--plan P.md]
    python mx_atlas.py check ATLAS.jsonl [--plan P.md]
    python mx_atlas.py --selftest
Exit 0 added / clean, 1 refused / problems, 2 bad arguments.
"""
from __future__ import annotations

import datetime as dt
import difflib
import json
import re
import sys
import tempfile
import unicodedata
from pathlib import Path

BINDING = re.compile(r"^(?:§[A-Za-z0-9.]+|[A-Z]{1,4}\s?\d+[a-z]?(?:\.\d+)?)$")
METHOD = re.compile(r"\b(brute|enumerat|compar|simulat|sampl|cross-?check|prov|test|bound|exact|oracle|grid|"
                    r"permut|bootstrap|replay|recompute|count)", re.I)


def normalise(name: str) -> str:
    s = unicodedata.normalize("NFKD", name)
    s = "".join(c for c in s if not unicodedata.combining(c)).lower()
    s = re.sub(r"['’]s\b", "", s)
    s = re.sub(r"[^a-z0-9]+", " ", s).strip()
    words = [w[:-1] if len(w) > 3 and w.endswith("s") and not w.endswith("ss") else w for w in s.split()]
    return " ".join(words)


def read(atlas: Path) -> list:
    if not atlas.exists():
        return []
    rows = []
    for i, ln in enumerate(atlas.read_text(encoding="utf-8").splitlines(), 1):
        if ln.strip():
            try:
                rows.append(dict(json.loads(ln), _line=i))
            except ValueError:
                rows.append({"_line": i, "_bad": True})
    return rows


def problems(row: dict, plan_text: str | None) -> list:
    p = []
    b = (row.get("binding") or "").strip()
    if not b:
        p.append("NO_BINDING")
    elif not BINDING.match(b):
        p.append(f"BAD_BINDING {b!r} (want an item id like K12 or a section like §MX.3)")
    elif plan_text is not None and not re.search(r"(?<![\w§])" + re.escape(b) + r"(?![\w])", plan_text):
        p.append(f"BINDING_NOT_IN_PLAN {b}")
    if not (row.get("job") or "").strip():
        p.append("NO_JOB")
    o = (row.get("oracle") or "").strip()
    if not o:
        p.append("NO_ORACLE")
    elif len(o.split()) < 3 or not METHOD.search(o):
        p.append(f"WEAK_ORACLE {o!r} (name the method that would catch a wrong use)")
    return p


def nearest(norm: str, rows: list):
    best = (0.0, None)
    for r in rows:
        if r.get("_bad"):
            continue
        ratio = difflib.SequenceMatcher(None, norm, r.get("norm", "")).ratio()
        if ratio > best[0]:
            best = (ratio, r)
    return best


def add(atlas: Path, name, binding, job, oracle, plan_text=None, near=0.88, force_new=False) -> dict:
    rows = read(atlas)
    norm = normalise(name)
    row = {"name": name.strip(), "norm": norm, "binding": binding.strip(), "job": job.strip(), "oracle": oracle.strip()}
    p = problems(row, plan_text)
    if not norm:
        p.append("EMPTY_NAME")
    same = [r for r in rows if r.get("norm") == norm]
    if same:
        p.append(f"DUPLICATE of line {same[0]['_line']} ({same[0].get('name')})")
    else:
        ratio, r = nearest(norm, rows)
        if r is not None and ratio >= near:
            if force_new:
                row["near"] = {"line": r["_line"], "name": r.get("name"), "ratio": round(ratio, 3)}
            else:
                p.append(f"NEAR_DUPLICATE of line {r['_line']} ({r.get('name')}, ratio {ratio:.2f}); --force-new to add")
    if p:
        return {"added": False, "problems": p}
    row["added"] = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    with atlas.open("a", encoding="utf-8", newline="\n") as fh:
        fh.write(json.dumps(row, ensure_ascii=False) + "\n")
    return {"added": True, "problems": [], "row": row}


def check(atlas: Path, plan_text=None) -> list:
    rows, out, seen = read(atlas), [], {}
    for r in rows:
        if r.get("_bad"):
            out.append((r["_line"], "BAD_JSON"))
            continue
        for p in problems(r, plan_text):
            out.append((r["_line"], p))
        n = r.get("norm") or normalise(r.get("name", ""))
        if n in seen:
            out.append((r["_line"], f"DUPLICATE of line {seen[n]}"))
        seen.setdefault(n, r["_line"])
    return out


def main(argv) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    if argv[:1] == ["--selftest"]:
        return 0 if _selftest() else 1
    if len(argv) < 2 or argv[0] not in ("add", "check"):
        print(__doc__)
        return 2
    args, o = argv[2:], {}
    try:
        for f in ("--name", "--binding", "--job", "--oracle", "--plan", "--near"):
            if f in args:
                i = args.index(f)
                o[f] = args[i + 1]
                del args[i:i + 2]
    except IndexError:
        print("REFUSED: a flag is missing its value", file=sys.stderr)
        return 2
    force = "--force-new" in args
    args = [a for a in args if a != "--force-new"]
    if args:
        print(f"REFUSED: unexpected {args}", file=sys.stderr)
        return 2
    plan_text = Path(o["--plan"]).read_text(encoding="utf-8", errors="replace") if "--plan" in o else None
    atlas = Path(argv[1])
    if argv[0] == "check":
        rows = check(atlas, plan_text)
        for n, p in rows:
            print(f"L{n:<5} {p}")
        print(f"{len(read(atlas))} row(s), {len(rows)} problem(s)")
        return 1 if rows else 0
    if "--name" not in o:
        print("REFUSED: add needs --name", file=sys.stderr)
        return 2
    r = add(atlas, o["--name"], o.get("--binding", ""), o.get("--job", ""), o.get("--oracle", ""), plan_text,
            float(o.get("--near", 0.88)), force)
    if r["added"]:
        print(f"ADDED {r['row']['name']!r} (norm {r['row']['norm']!r}) -> {r['row']['binding']}")
        return 0
    print("REFUSED")
    for p in r["problems"]:
        print("  - " + p)
    return 1


def _selftest() -> bool:
    ok = {}
    with tempfile.TemporaryDirectory() as td:
        a = Path(td) / "atlas.jsonl"
        plan = "### K12 · Sutra lowering\n### O05 · something\n"
        orc = "brute-force every critical pair on k <= 6 and compare"
        r = add(a, "Newman's lemma", "K12", "certify canon confluence", orc, plan)
        ok["a complete row is added as one JSON line"] = r["added"] and len(a.read_text(encoding="utf-8").splitlines()) == 1
        ok["names normalise accents, possessives and plurals"] = (
            normalise("Newman's Lemmas") == "newman lemma" and normalise("Pólya counting") == "polya counting")
        r2 = add(a, "newmans lemma", "K12", "x", orc, plan)
        ok["the same concept in another spelling is a DUPLICATE"] = not r2["added"] and "DUPLICATE" in r2["problems"][0]
        r3 = add(a, "Newman lemmata", "K12", "x", orc, plan)
        ok["a close spelling is a NEAR_DUPLICATE, refused"] = not r3["added"] and any("NEAR_DUPLICATE" in p for p in r3["problems"])
        r3b = add(a, "Newman lemmata", "K12", "x", orc, plan, force_new=True)
        ok["--force-new adds it and records the near match"] = r3b["added"] and r3b["row"]["near"]["line"] == 1
        r4 = add(a, "Hoeffding bound", "", "", "", plan)
        ok["missing binding, job and oracle are each refused"] = (not r4["added"] and
                                                                 {"NO_BINDING", "NO_JOB", "NO_ORACLE"} <= set(r4["problems"]))
        r5 = add(a, "Hoeffding bound", "Z99", "cap the error", "it seems right", plan)
        ok["a binding absent from the plan and a weak oracle are refused"] = (
            not r5["added"] and any("BINDING_NOT_IN_PLAN" in p for p in r5["problems"])
            and any("WEAK_ORACLE" in p for p in r5["problems"]))
        r6 = add(a, "Hoeffding bound", "O05", "cap the error", "simulate 10^5 bounded draws and compare tail mass", plan)
        ok["a different concept bound to a real item is added"] = r6["added"]
        before = a.read_bytes()
        add(a, "newmans lemma", "K12", "x", orc, plan)
        ok["a refused add leaves the atlas byte-identical"] = a.read_bytes() == before
        with a.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps({"name": "Hoeffding's bounds", "norm": "hoeffding bound", "binding": "O05", "job": "j",
                                 "oracle": "o"}) + "\n{bad json\n")
        c = check(a, plan)
        kinds = " | ".join(p for _, p in c)
        ok["check finds a duplicate row, a weak oracle and bad JSON"] = (
            "DUPLICATE" in kinds and "WEAK_ORACLE" in kinds and "BAD_JSON" in kinds)
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    return all(ok.values())


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
