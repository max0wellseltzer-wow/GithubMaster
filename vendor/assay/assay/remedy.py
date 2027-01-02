#!/usr/bin/env python3
"""remedy.py: diagnose, mend, and (the opposite use) break. Laws read as an error-correcting code.

A file's laws are parity checks. In an error-correcting code the pattern of failed checks, the syndrome, names the
fault and often lets you undo it. Three uses follow:

  diagnose   many broken laws become one sentence: "every row was written twice", "the file was emptied",
             "rows were removed", "a row is the wrong width", "two branches' rows were interleaved".
  mend       the smallest edit that makes the broken laws hold again, built from the version before. A mend is only
             offered when the result passes the very gate that raised the alarm; otherwise it says CANNOT MEND and why.
  break      the opposite: the smallest edit that breaks one named law, written to a new file. A fault-injection kit:
             feed the broken copy to your own pipeline and see whether anything notices.

  python -I -B remedy.py mend  PATH [--prev FILE] [--write]      (default prev: PATH at HEAD in git) prints a unified diff
  python -I -B remedy.py break PATH LAW [--out FILE]             laws: see BREAKERS; never touches PATH
  python -I -B remedy.py selftest

Standard library. mend changes PATH only with --write; break never changes PATH.
"""
import collections as C
import difflib
import pathlib
import subprocess
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import native  # noqa: E402

BOM = b"\xef\xbb\xbf"

# syndrome -> diagnosis. First match wins; each entry: (laws that must all be broken, laws that must not be, the sentence)
SYNDROMES = [
    ({"exists"}, set(), "the file is gone"),
    ({"no_duplicate_rows", "never_doubles"}, set(), "every row seems to have been written twice"),
    ({"keeps_its_lines"}, set(), "the file was emptied or cut to a fraction of itself"),
    ({"never_loses_a_line"}, {"keeps_its_lines"}, "earlier rows were removed or changed in place"),
    ({"append_only"}, {"never_loses_a_line"}, "earlier rows were moved, not lost: the mark of two histories merged, or of a re-sort"),
    ({"no_duplicate_rows"}, {"never_doubles"}, "some rows were written more than once"),
    ({"rows_match_header"}, set(), "some rows are not as wide as the header"),
    ({"header_stable"}, set(), "the header changed"),
    ({"every_line_parses"}, set(), "some lines are no longer valid JSON"),
    ({"parses"}, set(), "the file no longer parses"),
    ({"no_byte_order_mark"}, set(), "a byte-order mark was added at the start, as some Windows tools do when they rewrite a file"),
    ({"utf8"}, set(), "the file is no longer UTF-8"),
    ({"no_conflict_markers"}, set(), "merge-conflict markers were committed"),
    ({"same_as"}, set(), "one copy was changed and its twin was not"),
]


def diagnose(laws):
    """One sentence for a set of broken laws, or '' when no syndrome fits. Column laws count under their family."""
    fam = {x.split(":")[0] for x in laws}
    for need, without, text in SYNDROMES:
        if need <= fam and not (without & fam):
            return text
    if {"unique", "vocabulary", "never_empty", "always_a_number", "ordered", "never_negative"} & fam:
        return "values in one or more columns are not what that column has always held"
    return ""


def lines_of(data):
    text = data.decode("utf-8-sig", "replace")
    keep = text.splitlines(keepends=True)
    return keep


def mend(path, prev, cur, broken, laws=None):
    """(mended bytes or None, [what was done or why not]). A mend is returned only if the result then passes the gate on
    EVERY law of the earlier version (laws), not just the ones that broke: a repair that satisfies the alarm and
    wrecks something else is not a repair. (Found the hard way, on a real pull request.)"""
    fam = {x.split(":")[0] for x in broken}
    out, notes = cur, []
    if "no_byte_order_mark" in fam and out.startswith(BOM):
        out, _ = out[len(BOM):], notes.append("removed the byte-order mark")
    if "header_stable" in fam and prev is not None and lines_of(prev) and lines_of(out):
        ls = lines_of(out)
        ls[0] = lines_of(prev)[0]
        out, _ = "".join(ls).encode("utf8"), notes.append("put the earlier header back")
    if fam & {"no_duplicate_rows", "never_doubles", "unique"}:
        seen, kept = set(), []
        for ln in lines_of(out):
            key = ln.rstrip("\r\n")
            if key.strip() and key in seen:
                continue
            seen.add(key)
            kept.append(ln)
        if len(kept) != len(lines_of(out)):
            notes.append(f"dropped {len(lines_of(out)) - len(kept)} repeated row(s), keeping the first of each")
            out = "".join(kept).encode("utf8")
    if fam & {"never_loses_a_line", "keeps_its_lines", "append_only"} and prev is not None:
        old, new = lines_of(prev), lines_of(out)
        have = C.Counter(x.rstrip("\r\n") for x in new)
        need = C.Counter(x.rstrip("\r\n") for x in old)
        if any(have[k] < n for k, n in need.items() if k.strip()):
            added = list((C.Counter(x.rstrip("\r\n") for x in new) - need).elements())
            tail = [ln for ln in new if ln.rstrip("\r\n") in set(added)]
            fixed = old + [ln for ln in tail if ln not in old]
            if fixed and not fixed[-1].endswith("\n"):
                fixed[-1] += "\n"
            notes.append(f"put back {sum((need - have).values())} earlier line(s) where they stood, and kept what was added after them")
            out = "".join(fixed).encode("utf8")
    if "exists" in fam and prev is not None:
        return prev, ["restored the file as it was"]
    if out == cur:
        return None, ["CANNOT MEND: none of the broken laws has a mechanical remedy (a wrong value, a missing number and a file that will not parse need a person, or the version before)"]
    still = native.judge(path, prev, out, laws or {x: 1 for x in broken}, notice=True)
    if still:
        return None, ["CANNOT MEND mechanically: the change is too tangled (after the obvious edits the gate still finds " + ", ".join(sorted({s[0] for s in still}))[:200]
                      + "). Nothing was changed. The earlier version keeps every law; restoring it is the safe remedy."]
    return out, notes


def _mid(ls):
    return max(1, len(ls) // 2)


# the opposite use: for each law, the smallest edit that breaks it (on a copy)
BREAKERS = {
    "no_duplicate_rows": lambda ls: ls[:_mid(ls) + 1] + [ls[_mid(ls)]] + ls[_mid(ls) + 1:],
    "never_doubles": lambda ls: ls + ls[1:],
    "never_loses_a_line": lambda ls: ls[:_mid(ls)] + ls[_mid(ls) + 1:],
    "keeps_its_lines": lambda ls: ls[:max(1, len(ls) // 4)],
    "rows_match_header": lambda ls: ls[:_mid(ls)] + [ls[_mid(ls)].rstrip("\r\n").rsplit(",", 1)[0].rsplit("\t", 1)[0] + "\n"] + ls[_mid(ls) + 1:],
    "header_stable": lambda ls: [ls[0].rstrip("\r\n") + "_renamed\n"] + ls[1:],
    "every_line_parses": lambda ls: ls[:_mid(ls)] + ["{this line is not json\n"] + ls[_mid(ls):],
    "parses": lambda ls: ls + ["}{ not valid\n"],
    "no_conflict_markers": lambda ls: ls[:_mid(ls)] + ["<<<<<<< HEAD\n"] + ls[_mid(ls):],
    "append_only": lambda ls: [ls[0]] + ls[2:] + [ls[1]] if len(ls) > 2 else ls[::-1],
}


def break_law(data, law):
    """A copy of data with the smallest edit that breaks `law`. `no_byte_order_mark` is the one that works on bytes."""
    if law == "no_byte_order_mark":
        return BOM + data
    if law not in BREAKERS:
        raise SystemExit(f"NO BREAKER for {law}: one of {', '.join(sorted(BREAKERS) + ['no_byte_order_mark'])}")
    return "".join(BREAKERS[law](lines_of(data))).encode("utf8")


def selftest():
    fails = []

    def ok(name, cond, got=""):
        print(("PASS " if cond else "FAIL ") + name + ("" if cond else f"  got: {str(got)[:400]!r}"))
        if not cond:
            fails.append(name)
    table = ("id,when,amount\n" + "".join(f"{i},2026-01-{i:02d},{i * 3}\n" for i in range(1, 29))).encode()
    rows = "".join('{"seq": %d, "kind": "gate"}\n' % i for i in range(30)).encode()
    held = lambda facts_laws: {k: 5 for k in facts_laws}         # noqa: E731
    all_table = held(["no_duplicate_rows", "never_doubles", "never_loses_a_line", "keeps_its_lines", "rows_match_header", "header_stable", "no_conflict_markers", "append_only", "no_byte_order_mark", "unique:id"])
    all_rows = held(["every_line_parses", "no_duplicate_rows", "never_loses_a_line", "append_only", "no_byte_order_mark", "unique:seq"])
    # break: each breaker breaks the law it names, as judged by the same gate (the opposite use, proven)
    for law in sorted(BREAKERS) + ["no_byte_order_mark"]:
        base, laws, name = (rows, all_rows, "x.jsonl") if law == "every_line_parses" else (table, all_table, "x.csv")
        if law == "parses":
            base, laws, name = b'{"a": 1}\n', {"parses": 5}, "x.json"
        broke = {b[0] for b in native.judge(name, base, break_law(base, law), laws)}
        ok(f"break: the smallest edit against {law} is caught by the gate as {law}", law in broke, broke)
    # mend: what can be undone mechanically is, and the mended file passes the gate (round trip: break, then mend)
    for law in ("no_duplicate_rows", "never_doubles", "never_loses_a_line", "keeps_its_lines", "header_stable", "no_byte_order_mark"):
        bad = break_law(table, law)
        broke = [b[0] for b in native.judge("x.csv", table, bad, all_table)]
        fixed, notes = mend("x.csv", table, bad, broke)
        ok(f"mend: after {law} is broken, the mend passes the gate and gives back the table", fixed is not None and native.judge("x.csv", table, fixed, all_table) == [] and fixed == table, (notes, None if fixed is None else fixed[:80]))
    grown = table + b"29,2026-01-29,87\n"
    cut = break_law(grown, "never_loses_a_line")
    fixed, notes = mend("x.csv", table, cut, ["never_loses_a_line"]) if cut != grown else (None, [])
    ok("mend: a lost row is put back and a row added since is kept", fixed is not None and fixed.count(b"\n") == grown.count(b"\n") and b"29,2026-01-29,87" in fixed, (notes, fixed))
    fixed, notes = mend("x.csv", table, break_law(table, "rows_match_header"), ["rows_match_header"])
    ok("mend: a short row has no mechanical remedy, and mend says so instead of guessing", fixed is None and notes[-1].startswith("CANNOT MEND"), notes)
    ok("mend: a deleted file is restored whole", mend("x.csv", table, b"", ["exists"]) == (table, ["restored the file as it was"]))
    # diagnose: the syndrome names the fault
    for laws, want in ((["no_duplicate_rows", "never_doubles", "unique:id", "unique:name", "ordered:id"], "written twice"), (["keeps_its_lines", "never_loses_a_line", "append_only"], "emptied"),
                       (["never_loses_a_line", "append_only"], "removed or changed"), (["append_only", "ordered:t"], "moved, not lost"), (["no_byte_order_mark"], "byte-order mark"),
                       (["unique:id"], "columns"), (["exists"], "gone")):
        ok(f"diagnose: {'+'.join(x.split(':')[0] for x in laws)} reads as '{want}'", want in diagnose(laws), diagnose(laws))
    ok("diagnose: a syndrome it does not know says nothing", diagnose(["some_future_law"]) == "")
    doubled = native.judge("x.csv", table, break_law(table, "never_doubles"), all_table)
    ok("the outage shape end to end: a table written twice is diagnosed in one sentence and mended to the bytes it was", "written twice" in diagnose([b[0] for b in doubled]) and mend("x.csv", table, break_law(table, "never_doubles"), [b[0] for b in doubled])[0] == table, doubled)
    tangled = ("id,when,amount,extra\n" + "".join(f"{i},2026-01-{i:02d},{i * 3},x\n" for i in range(1, 29)) + "5,2026-01-05,15,x\n").encode()
    broke = [b[0] for b in native.judge("x.csv", table, tangled, all_table)]
    fixed, notes = mend("x.csv", table, tangled, broke, dict(all_table, rows_match_header=5))
    ok("mend: a change that reshapes every row and adds a duplicate is not 'mended' into a file that breaks other laws; it says CANNOT MEND", fixed is None and "CANNOT MEND" in notes[-1] and "earlier version" in notes[-1], (notes, None if fixed is None else len(fixed)))
    print("SELFTEST " + ("PASS" if not fails else f"FAIL ({len(fails)})"))
    return 1 if fails else 0


def main(argv):
    sys.stdout.reconfigure(encoding="utf8", errors="replace")
    if argv[:1] == ["selftest"]:
        return selftest()
    opt = lambda flag: argv[argv.index(flag) + 1] if flag in argv else None       # noqa: E731
    rest = [x for i, x in enumerate(argv[1:], 1) if not x.startswith("--") and argv[i - 1] not in ("--prev", "--out")]
    if argv[:1] == ["break"] and len(rest) == 2:
        src = pathlib.Path(rest[0])
        out = pathlib.Path(opt("--out") or f"{src.with_suffix('')}.broken-{rest[1].replace(':', '-')}{src.suffix}")
        if out.resolve() == src.resolve():
            raise SystemExit("REFUSED: break never writes over the file it was given")
        out.write_bytes(break_law(src.read_bytes(), rest[1]))
        print(f"wrote {out}: {src.name} with the smallest edit that breaks {rest[1]}. Feed it to your pipeline; if nothing complains, nothing is checking.")
        return 0
    if argv[:1] == ["mend"] and len(rest) == 1:
        path = pathlib.Path(rest[0])
        cur = path.read_bytes() if path.is_file() else b""
        if opt("--prev"):
            prev = pathlib.Path(opt("--prev")).read_bytes()
        else:
            top = subprocess.run(["git", "rev-parse", "--show-toplevel"], cwd=path.parent if path.parent.exists() else ".", capture_output=True, text=True).stdout.strip()
            rel = path.resolve().relative_to(pathlib.Path(top).resolve()).as_posix() if top else rest[0]
            r = subprocess.run(["git", "show", f"HEAD:{rel}"], cwd=top or ".", capture_output=True)
            prev = r.stdout if r.returncode == 0 else None
        if prev is None:
            print("CANNOT MEND: there is no earlier version to mend from (give --prev FILE)")
            return 2
        laws, _ = native.walk(rest[0], [("a", 1, "", "p")] * (native.LAW_AT + 1), type("One", (), {"get": staticmethod(lambda k: prev)})())
        broke = [b[0] for b in native.judge_file(rest[0], prev, cur if path.is_file() else None, laws, {}, 1)]
        if not broke:
            print(f"nothing to mend: {rest[0]} breaks none of the laws its earlier version keeps")
            return 0
        print(f"diagnosis: {diagnose(broke) or 'no known syndrome'} ({', '.join(sorted(broke))})")
        fixed, notes = mend(rest[0], prev, cur, broke, laws)
        for n in notes:
            print("  " + n)
        if fixed is None:
            return 1
        sys.stdout.writelines(difflib.unified_diff(cur.decode("utf8", "replace").splitlines(keepends=True), fixed.decode("utf8", "replace").splitlines(keepends=True), rest[0], rest[0] + " (mended)", n=1))
        if "--write" in argv:
            path.write_bytes(fixed)
            print(f"\nwrote {rest[0]}")
        return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
