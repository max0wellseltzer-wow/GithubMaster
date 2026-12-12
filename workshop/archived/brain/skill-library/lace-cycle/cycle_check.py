"""Mechanical checks for the artifacts a lace cycle must leave behind.

A cycle ends with a commit message that carries the code-cage card (PLAIN, BURNED, BARS, DOOR, SPARK) in
either form - `PLAIN: text` or code-cage's own column card `PLAIN   text` (field name padded to 8 columns;
the 2026-10-24 survey saw a real cycle commit, 999e25d, flagged as missing all five fields for lacking the
colons) - a receipt line and exactly one `SEED:` line (step 6); sketches must open with the
`\"\"\"SKETCH (unverified): ...` docstring and live under experiments/sketches/<yyyy-mm-dd>_<name>.py
(step 8); a new scar is one appended, dated line `- YYYY-MM-DD <trap> -> <RULE>` (step 7), and the scar
file must only ever grow at the end (append-only). The card's BARS line may hold at most 3 bars. Each
check returns a list of problems; an empty list means the artifact passes.

Usage:
    from cycle_check import check_commit_message, check_sketch, check_scar_line, check_scars_append_only
    check_commit_message(open("msg.txt").read())   # [] when card, receipt and one SEED are present
    check_sketch("experiments/sketches/2026-10-15_x.py", source_text)
    check_scars_append_only(old_text, new_text)
    python cycle_check.py --selftest
"""
import os
import re
import sys

CARD_FIELDS = ("PLAIN", "BURNED", "BARS", "DOOR", "SPARK")
SCAR_RE = re.compile(r"^- \d{4}-\d{2}-\d{2} \S.*\S -> \S.*$")
SKETCH_NAME_RE = re.compile(r"^\d{4}-\d{2}-\d{2}_[A-Za-z0-9_]+\.py$")


def card_value(field, line):
    """The text of card `field` when `line` is that field in either form (`FIELD: text`, or the column card
    `FIELD   text` with two or more spaces / a tab after the name); None when the line is not that field."""
    m = re.match(r"^\s*%s(?:\s*:|\t|\s{2,})\s*(.*)$" % field, line)
    return m.group(1) if m else None


def check_commit_message(msg):
    problems = []
    lines = msg.splitlines()
    for field in CARD_FIELDS:
        if not any(card_value(field, ln) is not None for ln in lines):
            problems.append("card field %s: missing" % field)
    bars = [v for ln in lines if (v := card_value("BARS", ln)) is not None]
    if bars:
        # colon form separates bars with ; or |; the column form with runs of two or more spaces
        sep = r"[;|]" if re.search(r"[;|]", bars[0]) else r"\s{2,}|\t"
        items = [b for b in re.split(sep, bars[0]) if b.strip()]
        if len(items) > 3:
            problems.append("BARS: %d bars, at most 3" % len(items))
    if not any(re.search(r"\breceipt\b", ln, re.I) for ln in lines):
        problems.append("no receipt line")
    seeds = [ln for ln in lines if ln.strip().startswith("SEED:")]
    if len(seeds) != 1:
        problems.append("expected exactly one SEED: line, found %d" % len(seeds))
    elif not seeds[0].split(":", 1)[1].strip():
        problems.append("SEED: line is empty")
    return problems


def check_sketch(path, source):
    problems = []
    norm = path.replace("\\", "/")
    if "experiments/sketches/" not in norm:
        problems.append("sketch not under experiments/sketches/")
    if not SKETCH_NAME_RE.match(os.path.basename(norm)):
        problems.append("sketch name is not <yyyy-mm-dd>_<name>.py")
    if not source.lstrip().startswith('"""SKETCH (unverified):'):
        problems.append('sketch does not start with """SKETCH (unverified):')
    return problems


def check_scar_line(line):
    return [] if SCAR_RE.match(line.rstrip("\n")) else ["scar line not '- YYYY-MM-DD <trap> -> <RULE>': %r" % line]


def check_scars_append_only(old_text, new_text):
    """New scars file must equal the old one plus well-formed lines at the end."""
    if not new_text.startswith(old_text.rstrip("\n")):
        return ["scars file was edited above its end (append-only)"]
    added = [ln for ln in new_text[len(old_text.rstrip("\n")):].splitlines() if ln.strip()]
    problems = []
    for ln in added:
        problems += check_scar_line(ln)
    return problems


def _selftest():
    results = []

    def check(desc, ok):
        results.append(ok)
        print(("PASS " if ok else "FAIL ") + desc)

    good = ("cycle: add x\n\nPLAIN: loop\nBURNED: a, b, c\nBARS: one walk; pure core\nDOOR: table\n"
            "SPARK: focus x scar\nreceipt: 12 tests, 3 mutants killed\nSEED: the next cycle could wire y\n")
    check("complete commit message passes", check_commit_message(good) == [])
    check("message without SEED is caught",
          any("SEED" in p for p in check_commit_message(good.replace("SEED: the next cycle could wire y\n", ""))))
    check("message with four bars is caught",
          any("at most 3" in p for p in check_commit_message(good.replace("one walk; pure core", "a; b; c; d"))))
    check("message missing DOOR is caught",
          "card field DOOR: missing" in check_commit_message(good.replace("DOOR: table\n", "")))
    # code-cage's own column card (no colons, names padded to 8 columns) - the 2026-10-24 survey saw commit 999e25d
    # flagged as missing all five fields in this form
    col = ("tv-desk: forecast fans\n\nCAGE    forecast fans                                  severity 2\n"
           "PLAIN   a script that loops over symbols and prints fans\n"
           "BURNED  1) loop  2) print  3) dict\n"
           "BARS    one walk (kills 1)   pure core (kills 2)   typed record (kills 3)\n"
           "DOOR    one generator feeding a typed fan record\n"
           "SPARK   fans as records an AI can read\n"
           "RECEIPT  +120 code / +80 test, 0 new imports\nSEED: the next cycle could score the fans\n")
    check("code-cage's column-form card (no colons) passes", check_commit_message(col) == [])
    check("column-form BARS with four bars is caught",
          any("at most 3" in p for p in check_commit_message(
              col.replace("typed record (kills 3)", "typed record (kills 3)   no prints (kills -)"))))

    src = '"""SKETCH (unverified): tries x; reads y; prove by z."""\n'
    check("well-formed sketch passes", check_sketch("experiments/sketches/2026-10-15_moire.py", src) == [])
    check("sketch without the label is caught",
          len(check_sketch("experiments/sketches/2026-10-15_moire.py", '"""Finds edge."""\n')) == 1)
    check("sketch outside experiments/sketches is caught",
          any("not under" in p for p in check_sketch("tv_core/2026-10-15_x.py", src)))

    old = "# Scars\n- 2026-10-06 Bare check.bat fails -> call .\\check.bat\n"
    check("appended dated scar passes",
          check_scars_append_only(old, old + "- 2026-10-15 Thing broke -> NEW RULE\n") == [])
    check("rewritten earlier scar is caught",
          check_scars_append_only(old, old.replace("fails", "failed") + "- 2026-10-15 x y -> Z\n") != [])
    check("undated scar line is caught", check_scars_append_only(old, old + "- thing broke -> RULE\n") != [])
    return all(results)


def main(argv):
    if not argv or argv[0] == "--selftest":
        return 0 if _selftest() else 1
    if argv[0] == "--commit-msg" and len(argv) > 1:
        with open(argv[1], encoding="utf-8") as f:
            probs = check_commit_message(f.read())
        print("\n".join(probs) or "OK")
        return 1 if probs else 0
    print(__doc__)
    return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
