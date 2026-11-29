"""fold_check.py - before (or after) folding a draft section of GTnnn build cards into plans/PLAN.md, list what
plans/card_audit.py and the plan conventions will require. Read-only: it never writes, never imports project code.

    python fold_check.py DRAFT.md PLAN.md [--repo C:/Autotrade] [--ref origin/main] [--json]
    python fold_check.py DRAFT.md PLAN.md --folded      # PLAN.md already holds the draft: verify the fold
    python fold_check.py --selftest

Findings (one line each, the card or section named):
  ID_TAKEN        a draft card id already has a '### GTnnn:' heading in PLAN.md (local file)
  ID_TAKEN_REF    ... or in <ref>:plans/PLAN.md of --repo (origin/main by default; run `git fetch` first)
  ID_MENTIONED    the id is named somewhere in PLAN.md without a heading (a reservation or a cross-reference)
  SECTION_TAKEN   a draft '## N.' / '### N.M' section number already exists (local or ref)
  DUPLICATE       --folded: the card heading occurs more than once
  NO_RED          no red test line in the form card_audit reads ("red tests:", "- check:" or "  - red")
  NO_BODY         no '- files' / '- change' / '- check' / '- rule' / '- amends' / '- outcome' line
  TESTS_NOT_RED   a '- tests ...' line exists but no 'red tests:' (card_audit does not read 'tests')
  NO_DONE_WHEN    no literal 'done when' line (card_audit defaults it from §0; the convention writes it)
  NEED_PHASE_ROW  the card says '· phase N' (N not 6) and §0's phase-N row does not name it
  PHASE_CONFLICT  §0 already puts the id in another phase's row
  NEED_BLOCK_C    a phase-3 card that §14 Block C's 'Order:' line (and §4's O-items) does not name
  PHASE6_ROW      a phase-6 card: §0's phase-6 row is prose (card_audit computes phase 6), list its section there
  INVERSION       a phase-3 card depends on a card neither phase 3 nor landed, with no 'until GTx lands' sentence
Exit 0 when nothing is listed (or only PHASE6_ROW / ID_MENTIONED info lines), 1 otherwise, 2 bad arguments.
The regexes mirror plans/card_audit.py (2026-10-24, root 4421b80); if card_audit changes, re-check them.
"""
from __future__ import annotations

import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

LANDED = {"GT01", "GT34", "GT35", "GT36", "GT37"}          # card_audit.LANDED
FALLBACK = re.compile(r"until (?:GT\d+|H-[A-G])(?: and GT\d+)? (?:lands|exists?)|is not built, so|In phase 3 ", re.I)
CARD_RE = re.compile(r"^### (GT\d+):[^\n]*\n(.*?)(?=^### |^## |\Z)", re.M | re.S)
SECTION_RE = re.compile(r"^#{2,3} (\d+(?:\.\d+)*)[. ]", re.M)
INFO = {"PHASE6_ROW", "ID_MENTIONED"}


def ids(span: str) -> set[str]:
    out = set(re.findall(r"GT\d+|H-[A-G]", span))
    for a, b in re.findall(r"GT(\d+)-GT(\d+)", span):
        out |= {f"GT{i}" for i in range(int(a), int(b) + 1)}
    return out


def phase_rows(t: str) -> dict[str, set[str]]:
    """phase digit -> ids named in its §0 row (card_audit.phase_of, kept per phase)."""
    if "## 0. " not in t or "## 1. " not in t:
        return {}
    s0 = t[t.index("## 0. "):t.index("## 1. ")]
    out: dict[str, set[str]] = {}
    for line in s0.splitlines():
        m = re.match(r"^\| (\d) [^|]+\| ([^|]*) \|", line)
        if m:
            out.setdefault(m.group(1), set()).update(ids(m.group(2)))
    return out


def block_bc(t: str) -> set[str]:
    out: set[str] = set()
    if "**Block C" in t:
        bc = t[t.index("**Block C"):]
        bc = bc[:bc.index("\n\n")] if "\n\n" in bc else bc
        if "Order:" in bc:
            out |= ids(bc.split("Order:")[1].split("Each card")[0])
    if "## 4. " in t and "## 5. " in t:
        s4 = t[t.index("## 4. "):t.index("## 5. ")]
        for row in re.findall(r"^\| O\d \| ([^|]*) \|", s4, re.M):
            out |= set(re.findall(r"GT\d+", row))
    return out


def ref_plan(repo: str, ref: str) -> tuple[str | None, str]:
    try:
        sha = subprocess.run(["git", "-C", repo, "rev-parse", "--short", ref], capture_output=True, text=True,
                             timeout=30).stdout.strip()
        r = subprocess.run(["git", "-C", repo, "show", f"{ref}:plans/PLAN.md"], capture_output=True, timeout=60)
        if r.returncode != 0:
            return None, f"git show {ref}:plans/PLAN.md failed"
        return r.stdout.decode("utf-8", "replace"), sha
    except (OSError, subprocess.SubprocessError) as e:
        return None, str(e)


def check(draft: str, plan: str, folded: bool = False, ref_text: str | None = None) -> list[tuple[str, str]]:
    f: list[tuple[str, str]] = []
    dcards = [(m.group(1), m.group(2)) for m in CARD_RE.finditer(draft)]
    dsecs = SECTION_RE.findall(draft)
    plan_heads = re.findall(r"^### (GT\d+):", plan, re.M)
    ref_heads = set(re.findall(r"^### (GT\d+):", ref_text, re.M)) if ref_text else set()
    plan_secs = SECTION_RE.findall(plan)
    ref_secs = set(SECTION_RE.findall(ref_text)) if ref_text else set()
    for s in dsecs:
        n = plan_secs.count(s)
        if (n >= 1 and not folded) or n > 1:
            f.append(("SECTION_TAKEN", f"§{s} already in PLAN.md ({n}x)"))
        elif s in ref_secs and not folded:
            f.append(("SECTION_TAKEN", f"§{s} already on the ref"))
    rows = phase_rows(plan)
    order = block_bc(plan)
    p3_after = set(rows.get("3", set())) | {c for c, b in dcards if re.search(r"· phase 3\b", b)}
    for cid, body in dcards:
        n = plan_heads.count(cid)
        if folded:
            if n > 1:
                f.append(("DUPLICATE", f"{cid}: {n} headings in PLAN.md"))
            elif n == 0:
                f.append(("ID_TAKEN", f"{cid}: --folded but PLAN.md has no '### {cid}:' heading"))
        else:
            if n:
                f.append(("ID_TAKEN", f"{cid}: PLAN.md already has '### {cid}:'"))
            elif cid in ref_heads:
                f.append(("ID_TAKEN_REF", f"{cid}: the ref's PLAN.md already has it (a peer took it)"))
            elif re.search(rf"\b{cid}\b", plan) or cid in ids(plan):
                f.append(("ID_MENTIONED", f"{cid}: named in PLAN.md without a heading (reserved? cross-ref?)"))
        if not re.search(r"red tests?:|^- check:|^\s+- red\b", body, re.M | re.I):
            f.append(("NO_RED", f"{cid}: no 'red tests:' / '- check:' / '  - red' line"))
            if re.search(r"^- tests\b", body, re.M | re.I):
                f.append(("TESTS_NOT_RED", f"{cid}: rename '- tests' to '- red tests' (card_audit reads only that)"))
        if not re.search(r"^- (files|change|check|rule|amends|outcome)", body, re.M):
            f.append(("NO_BODY", f"{cid}: no files/change/check/rule/amends/outcome line"))
        if not re.search(r"done when", body, re.I):
            f.append(("NO_DONE_WHEN", f"{cid}: no 'done when' line"))
        m = re.search(r"· phase (\d)", body)
        ph = m.group(1) if m else "6"
        other = sorted(p for p, s in rows.items() if cid in s and p != ph and p != "6")
        if other:
            f.append(("PHASE_CONFLICT", f"{cid}: card says phase {ph}, §0 row {other} names it"))
        if ph != "6" and cid not in rows.get(ph, set()):
            f.append(("NEED_PHASE_ROW", f"{cid}: add to §0 phase {ph} row"))
        if ph == "6" and cid not in rows.get("6", set()):
            f.append(("PHASE6_ROW", f"{cid}: phase 6 (computed); name its section in §0's phase-6 row for readers"))
        if ph == "3":
            if cid not in order:
                f.append(("NEED_BLOCK_C", f"{cid}: add to §14 Block C 'Order:' line"))
            d = re.search(r"depends(?: on)?:? ([^\n]+)", body)
            deps = set(re.findall(r"GT\d+|H-[A-G]", d.group(1))) if d else set()
            bad = sorted(x for x in deps if x not in p3_after and x not in LANDED)
            if bad and not FALLBACK.search(body):
                f.append(("INVERSION", f"{cid}: depends on {bad} (not phase 3); say what it does until they land"))
    return f


def report(findings: list[tuple[str, str]], ncards: int, nsecs: int) -> int:
    for k, msg in findings:
        print(f"  {k:<15}{msg}")
    hard = [k for k, _ in findings if k not in INFO]
    counts: dict[str, int] = {}
    for k, _ in findings:
        counts[k] = counts.get(k, 0) + 1
    tail = ", ".join(f"{k} {v}" for k, v in sorted(counts.items())) or "nothing to do"
    print(f"FOLD {'READY' if not hard else 'NEEDS ' + str(len(hard))} - cards {ncards}, sections {nsecs}; {tail}")
    return 0 if not hard else 1


def _selftest() -> int:
    plan = ("# P\n## 0. Spine\n| phase | cards | exit | today |\n|---|---|---|---|\n"
            "| 3 Honest | GT07, GT10 | x | y |\n| 6 Platform | every other card | x | y |\n"
            "| 8 Sandbox | GT171 | x | y |\n## 1. Goal\ntext GT12 reserved\n"
            "## 14. Prompts\n**Block C: rest.**\n> Order: GT07, GT10. Each card is built.\n\n"
            "### GT10: old\n- repo: r · phase 3\n- change: c\n- red tests: t\n- done when: d\n"
            "## 30. Cloud\n### 30.1 What\n")
    good = ("### 30.2 New\n### GT11: a\n- repo: r · depends: GT07 · phase 3\n- change: c\n- red tests: t\n"
            "- done when: d\n### GT13: b\n- repo: r · phase 6\n- files: f\n- red tests: t\n- done when: d\n")
    ok: dict[str, bool] = {}
    f = check(good, plan)
    keys = {k for k, _ in f}
    ok["phase-3 card missing from §0 row and Block C is flagged"] = {"NEED_PHASE_ROW", "NEED_BLOCK_C"} <= keys
    ok["fully formed card has no field findings"] = not keys & {"NO_RED", "NO_BODY", "NO_DONE_WHEN"}
    ok["phase-6 card is info only"] = ("PHASE6_ROW", "GT13: phase 6 (computed); name its section in §0's phase-6 "
                                       "row for readers") in f
    taken = good.replace("GT11", "GT10")
    ok["planted taken id GT10 is ID_TAKEN"] = any(k == "ID_TAKEN" and "GT10" in m for k, m in check(taken, plan))
    ok["taken section 30.1 is SECTION_TAKEN"] = any(k == "SECTION_TAKEN" for k, _ in
                                                    check(good.replace("30.2", "30.1"), plan))
    ok["id only on the ref is ID_TAKEN_REF"] = any(k == "ID_TAKEN_REF" for k, _ in
                                                   check(good, plan, ref_text=plan + "### GT11: peer\n"))
    ok["reserved mention GT12 is ID_MENTIONED"] = any(k == "ID_MENTIONED" for k, _ in
                                                      check(good.replace("GT11", "GT12"), plan))
    bad = good.replace("- red tests: t\n- done when: d\n### GT13", "- tests (12): t\n### GT13")
    kb = {k for k, _ in check(bad, plan)}
    ok["planted '- tests' field gives NO_RED + TESTS_NOT_RED + NO_DONE_WHEN"] = {
        "NO_RED", "TESTS_NOT_RED", "NO_DONE_WHEN"} <= kb
    inv = good.replace("depends: GT07", "depends: GT171")
    ok["phase-3 card on a phase-8 card is INVERSION"] = any(k == "INVERSION" for k, _ in check(inv, plan))
    ok["... unless it says what it does until GT171 lands"] = not any(
        k == "INVERSION" for k, _ in check(inv.replace("- change: c", "- change: c until GT171 lands"), plan))
    folded = (plan.replace("GT07, GT10 |", "GT07, GT10, GT11 |").replace("Order: GT07, GT10.", "Order: GT07, GT10, GT11.")
              + good)
    ff = check(good, folded, folded=True)
    ok["correct fold (--folded) has no hard finding"] = not [k for k, _ in ff if k not in INFO]
    ok["--folded with a doubled heading is DUPLICATE"] = any(k == "DUPLICATE" for k, _ in
                                                             check(good, folded + good, folded=True))
    with tempfile.TemporaryDirectory() as td:
        p = Path(td)
        (p / "d.md").write_text(good, encoding="utf-8")
        (p / "p.md").write_text(plan, encoding="utf-8-sig")
        r = subprocess.run([sys.executable, __file__, str(p / "d.md"), str(p / "p.md")], capture_output=True, text=True)
        ok["CLI exits 1 on a fold that needs edits"] = r.returncode == 1 and "FOLD NEEDS" in r.stdout
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    print(f"selftest {sum(ok.values())}/{len(ok)}")
    return 0 if all(ok.values()) else 1


def main(argv: list[str]) -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    if "--selftest" in argv:
        return _selftest()
    pos = [a for a in argv if not a.startswith("--")]
    opts = {a: argv[i + 1] for i, a in enumerate(argv[:-1]) if a in ("--repo", "--ref")}
    pos = [a for a in pos if a not in opts.values()]
    if len(pos) != 2:
        print(__doc__)
        return 2
    draft = Path(pos[0]).read_text(encoding="utf-8-sig")
    plan = Path(pos[1]).read_text(encoding="utf-8-sig")
    ref_text = None
    if "--repo" in opts:
        ref = opts.get("--ref", "origin/main")
        ref_text, info = ref_plan(opts["--repo"], ref)
        print(f"ref {ref} {info}" + ("" if ref_text else " (ref check skipped)"))
    folded = "--folded" in argv
    f = check(draft, plan, folded=folded, ref_text=ref_text)
    if "--json" in argv:
        print(json.dumps([{"kind": k, "msg": m} for k, m in f], ensure_ascii=False, indent=1))
    return report(f, len(CARD_RE.findall(draft)), len(SECTION_RE.findall(draft)))


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
