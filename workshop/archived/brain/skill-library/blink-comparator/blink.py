"""blink - flip between two versions of a report and find the numbers that moved without a word (backs the
blink-comparator skill).

Astronomers found Pluto with a blink comparator: two plates of the same sky shown alternately, so anything that
moved jumps out. Here the plates are two versions of a report, receipt, README or memory file. Every sentence that
carries a number becomes a claim; its TEMPLATE is the sentence with each number replaced by '#'. Claims are paired by
identical template, then by fuzzy template match (difflib ratio >= --fuzz, default 0.85).
  SILENT-CHANGE   same claim, different numbers, and no correction note
  NOTED-CHANGE    same claim, different numbers, and the new sentence (or a changelog/errata line in the new
                  version that names the claim's old or new number) carries a correction word: revised, corrected,
                  updated, erratum, errata, was <number>, previously, fix
  VANISHED        a numeric claim of the old version has no partner in the new one
  NEW             a numeric claim only in the new version
Exit 1 when any SILENT-CHANGE is found.

    python blink.py REPORT_v1.md REPORT_v2.md
    python blink.py old.md new.md --fuzz 0.9 --show-new
    python blink.py --selftest
"""
from __future__ import annotations

import difflib
import re
import sys
import tempfile
from pathlib import Path

NUM = re.compile(r"(?<![\w.])[-+]?\d[\d,]*(?:\.\d+)?%?")
NOTE = re.compile(r"\b(revised|corrected|corrections?|updated|erratum|errata|changelog|previously|formerly|"
                  r"fix(?:ed)?)\b|"
                  r"\(was\s+[-+]?\d", re.I)


def claims(text: str) -> list[dict]:
    out = []
    for lineno, line in enumerate(text.splitlines(), 1):
        for sent in re.split(r"(?<=[.!?;])\s+", line.strip()):
            nums = NUM.findall(re.sub(r"\([^)]*\)", "", sent))
            if not nums:
                continue
            # parenthetical asides (where correction notes usually go) are not part of the claim's identity
            core = re.sub(r"\([^)]*\)", "", sent)
            tpl = re.sub(r"\s+", " ", NUM.sub("#", core)).strip(" .;").lower()
            if len(re.sub(r"[#\W]", "", tpl)) < 3:
                continue
            out.append({"line": lineno, "text": sent.strip(), "tpl": tpl, "nums": nums})
    return out


def _norm(n: str) -> str:
    return n.replace(",", "")


def compare(old: str, new: str, fuzz: float = 0.85) -> list[dict]:
    a, b = claims(old), claims(new)
    note_lines, in_notes = [], False
    for ln in new.splitlines():
        if ln.lstrip().startswith("#"):
            in_notes = bool(NOTE.search(ln))
        if in_notes or NOTE.search(ln):
            note_lines.append(ln)
    used, pairs = set(), []
    for i, ca in enumerate(a):
        j = next((j for j, cb in enumerate(b) if j not in used and cb["tpl"] == ca["tpl"]), None)
        if j is None:
            scored = [(difflib.SequenceMatcher(None, ca["tpl"], cb["tpl"]).ratio(), j) for j, cb in enumerate(b)
                      if j not in used]
            best = max(scored, default=(0, None))
            j = best[1] if best[0] >= fuzz else None
        if j is None:
            pairs.append({"status": "VANISHED", "old": ca, "new": None})
            continue
        used.add(j)
        cb = b[j]
        if [_norm(x) for x in ca["nums"]] == [_norm(x) for x in cb["nums"]]:
            continue
        changed = [(x, y) for x, y in zip(ca["nums"], cb["nums"]) if _norm(x) != _norm(y)]
        note_nums = [{_norm(n) for n in NUM.findall(ln)} for ln in note_lines]
        noted = bool(NOTE.search(cb["text"])) or any(
            any(_norm(x) in nn or _norm(y) in nn for x, y in changed) for nn in note_nums)
        pairs.append({"status": "NOTED-CHANGE" if noted else "SILENT-CHANGE", "old": ca, "new": cb,
                      "changed": changed})
    for j, cb in enumerate(b):
        if j not in used:
            pairs.append({"status": "NEW", "old": None, "new": cb})
    return pairs


def _selftest() -> bool:
    ok = True

    def t(name, cond):
        nonlocal ok
        ok &= bool(cond)
        print(("PASS " if cond else "FAIL ") + name)

    old = ("# Result\nThe forward hit rate is 0.57 on 140 calls.\nSharpe 0.82 over 2 years.\n"
           "Max drawdown was 12% in March.\nWe tested 30 variants.\nThe cache holds 1,204 symbols.\n")
    new = ("# Result\nThe forward hit rate is 0.61 on 140 calls.\nSharpe 0.79 over 2 years (revised after the "
           "fee fix).\nMax drawdown was 14% in March.\nThe cache holds 1204 symbols.\nA new note: 3 feeds lag.\n"
           "## Errata\n- the drawdown figure changed from 12% after recount\n")
    r = compare(old, new)
    st = {(p["old"] or p["new"])["text"][:18]: p["status"] for p in r}
    t("hit rate moved with no note -> SILENT-CHANGE", st.get("The forward hit ra") == "SILENT-CHANGE")
    t("Sharpe moved with 'revised' in the sentence -> NOTED-CHANGE", st.get("Sharpe 0.82 over 2") == "NOTED-CHANGE")
    t("drawdown moved, errata line names the old number -> NOTED-CHANGE", st.get("Max drawdown was 1") ==
      "NOTED-CHANGE")
    t("'We tested 30 variants' dropped -> VANISHED", st.get("We tested 30 varia") == "VANISHED")
    t("1,204 vs 1204 is not a change", not any(p["old"] and "cache" in p["old"]["text"] for p in r))
    t("new numeric sentence -> NEW", st.get("A new note: 3 feed") == "NEW")
    t("changed pair lists old and new values", [p["changed"] for p in r if p["status"] == "SILENT-CHANGE"] ==
      [[("0.57", "0.61")]])
    t("'was 14%' in the claim itself is not a note",
      [p["status"] for p in compare("Drawdown was 12%.\n", "Drawdown was 14%.\n")] == ["SILENT-CHANGE"])
    t("'(was 12%)' aside is a note and its number is not compared",
      [p["status"] for p in compare("Drawdown was 12%.\n", "Drawdown was 14% (was 12%).\n")] == ["NOTED-CHANGE"])
    fz = compare("Hit rate is 0.57 on 140 forward calls.\n", "Hit rate is 0.60 on 140 forward calls so far.\n")
    t("fuzzy template match pairs a lightly edited sentence", [p["status"] for p in fz] == ["SILENT-CHANGE"])
    t("strict --fuzz 0.99 treats it as VANISHED + NEW", sorted(p["status"] for p in compare(
        "Hit rate is 0.57 on 140 forward calls.\n", "Hit rate is 0.60 on 140 forward calls so far.\n", 0.99))
      == ["NEW", "VANISHED"])
    with tempfile.TemporaryDirectory() as td:
        p1, p2 = Path(td) / "a.md", Path(td) / "b.md"
        p1.write_bytes(old.replace("\n", "\r\n").encode())
        p2.write_text(new, encoding="utf-8")
        t("CRLF old vs LF new compares the same", main([str(p1), str(p2)]) == 1)
    print("SELFTEST", "PASS" if ok else "FAIL")
    return ok


def main(argv) -> int:
    if not argv or argv[0] == "--selftest":
        return 0 if _selftest() else 1
    fuzz = float(argv[argv.index("--fuzz") + 1]) if "--fuzz" in argv else 0.85
    old = Path(argv[0]).read_text(encoding="utf-8", errors="replace")
    new = Path(argv[1]).read_text(encoding="utf-8", errors="replace")
    res = compare(old, new, fuzz)
    show_new = "--show-new" in argv
    for p in res:
        if p["status"] == "NEW" and not show_new:
            continue
        if p["status"] in ("SILENT-CHANGE", "NOTED-CHANGE"):
            ch = ", ".join(f"{x} -> {y}" for x, y in p["changed"])
            print(f"{p['status']:<14} old L{p['old']['line']} / new L{p['new']['line']}  {ch}  | {p['new']['text'][:80]}")
        else:
            c = p["old"] or p["new"]
            print(f"{p['status']:<14} L{c['line']}  | {c['text'][:90]}")
    silent = sum(p["status"] == "SILENT-CHANGE" for p in res)
    counts = {s: sum(p["status"] == s for p in res) for s in ("SILENT-CHANGE", "NOTED-CHANGE", "VANISHED", "NEW")}
    print("  ".join(f"{k} {v}" for k, v in counts.items()))
    return 1 if silent else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(errors="replace")
    sys.exit(main(sys.argv[1:]))
