"""One cold-reader round: briefs for N fresh readers, then merge their reports into one deduped list and a round ledger.

    python cold_reader.py brief --cards GT41,GT54,GT75 --readers 2 --out DIR [--plan PLAN.md] [--root C:/Autotrade]
                                [--section 14] [--allow PATH ...] [--truth]
    python cold_reader.py merge REPORT.md [REPORT.md ...] [--ledger rounds.jsonl] [--round NAME] [--json]
    python cold_reader.py trend --ledger rounds.jsonl
    python cold_reader.py --selftest

brief  writes reader_1.md .. reader_N.md: the question, what may be read (the plan, its appendix, the code; anything
       else is forbidden and being sent to it is itself a finding), the seven blocker kinds, and a fixed report
       schema. Cards are spread over readers by size. --truth runs card-truth-check (sibling skill) first and puts
       its verdicts in each brief, so readers spend their time on meaning, not stale lines.
merge  parses reports in the schema (or the looser markdown real readers write: '## 1. BLOCKERS', '**B1. ...**',
       '- **GT120 ...**', numbered items), dedupes the same finding from several readers (same kind, same card,
       word overlap), prints the merged list, appends one row to the ledger, and exits 1 while any BLOCKER remains.
trend  prints the ledger: blockers / ambiguities per round and the direction. The round is done at zero blockers.
"""
from __future__ import annotations

import json
import re
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
DEFAULT_ROOT = Path("C:/Autotrade")
KINDS = ("BLOCKER", "AMBIGUITY", "NEEDS_MAX")
ID = re.compile(r"\b(GT\d+|H-[A-G]|O\d)\b|(§\s?[\d.]+\d)")
STOP = set("that this with from have will when then them they their what which there these those into only must "
           "does said says card cards line lines plan test tests the and for not but are was".split())

BRIEF = """You are a strict cold reader of a build plan. The question you answer: could a fresh Claude instance execute
the part of the plan named below using ONLY the plan and the code, without asking anyone and without guessing?

What you may read: {allowed}, and the code in {root} and its project folders. Nothing else (no other plans, notes,
ledgers, DECISIONS.md, issues, memory); if the plan sends you to one, that is a finding. Read-only: never write under
{root}, never run a whole test suite or a project check (4 GB RAM); single targeted tests and small probes are fine.

For each card or step in your scope, a BLOCKER is any of:
1. The outcome is unclear or contradictory: two executors could build different things and both claim done.
2. The outcome cannot be reached without editing, weakening, renaming or deleting an existing test.
3. A red test would NOT fail on today's code, or could not pass after any reasonable implementation.
4. A plant would not be caught by the test named for it.
5. A contract disagrees with another card or with the exit that uses it, or a card needs something a LATER card builds.
6. A step needs a decision the plan leaves open and does not assign to Max.
7. A command is not runnable as written from the folder the plan says.
AMBIGUITIES are things an executor could resolve sensibly but might get wrong.
{truth}
Report EXACTLY in this form, one finding per line (continuation lines start with two spaces), so the rounds can be
merged by a script:
BLOCKER | <card id, e.g. GT41> | <one-line title> | plan line <n> | evidence: <file:line or command output> | fix: <smallest fix>
AMBIGUITY | <card id> | <one-line title> | plan line <n> | evidence: ... | fix: ...
NEEDS_MAX | <card id> | <what the plan assigns to Max>
VERDICT | yes (zero blockers) or no
Never report a problem you have not checked against the code. Do not soften: a blocker is a blocker.

YOUR SCOPE ({plan}):
{scope}
"""


def plan_cards(text: str) -> list[tuple[str, int, str]]:
    """(id, 1-based heading line, body) for every '### GTnnn:' / '### H-x:' card."""
    out = []
    for m in re.finditer(r"^### (GT\d+|H-[A-Z]):[^\n]*\n(.*?)(?=^### |^## |\Z)", text, re.M | re.S):
        out.append((m.group(1), text.count("\n", 0, m.start()) + 1, m.group(0)))
    return out


def section_span(text: str, sec: str) -> tuple[int, int] | None:
    lines = text.splitlines()
    start = next((i for i, ln in enumerate(lines) if re.match(rf"^## {re.escape(sec)}\.? ", ln)), None)
    if start is None:
        return None
    end = next((i for i in range(start + 1, len(lines)) if lines[i].startswith("## ")), len(lines))
    return start + 1, end


def split_readers(items: list[tuple[str, int]], n: int) -> list[list[str]]:
    """Greedy by size: the biggest item goes to the lightest reader; each reader's items keep plan order."""
    loads = [[0, []] for _ in range(max(1, n))]
    for name, size in sorted(items, key=lambda x: -x[1]):
        lightest = min(loads, key=lambda x: x[0])
        lightest[0] += size
        lightest[1].append(name)
    order = {name: i for i, (name, _) in enumerate(items)}
    return [sorted(b, key=order.get) for _, b in loads if b]


def truth_lines(cards: list[str], plan: Path, root: Path) -> str:
    cc = HERE.parent / "card-truth-check" / "cardcheck.py"
    if not cc.is_file():
        return "(card-truth-check not installed: no mechanical pre-check)\n"
    import importlib.util
    spec = importlib.util.spec_from_file_location("cardcheck", cc)
    mod = importlib.util.module_from_spec(spec)
    sys.dont_write_bytecode = True
    spec.loader.exec_module(mod)
    cs = mod.cards(plan.read_text(encoding="utf-8"))
    out = ["Mechanical pre-check already run (card-truth-check; do not re-report these, judge meaning):"]
    for c in cards:
        if c in cs:
            r = mod.check_card(c, cs[c], root)
            out.append("  " + mod.summary(r))
            out += ["  " + d for d in mod.details(r) if "RED_ABSENT" not in d]   # absent is normal before a build
    return "\n".join(out) + "\n"


def brief(plan: Path, root: Path, cards: list[str], sections: list[str], readers: int, out: Path,
          allow: list[str], truth: bool) -> list[Path]:
    text = plan.read_text(encoding="utf-8")
    pc = {c: (ln, body) for c, ln, body in plan_cards(text)}
    items: list[tuple[str, int]] = []
    desc: dict[str, str] = {}
    for c in cards:
        if c not in pc:
            raise SystemExit(f"NO_CARD {c}: no '### {c}:' heading in {plan}")
        ln, body = pc[c]
        items.append((c, len(body)))
        desc[c] = f"- card {c} (heading `### {c}:` at line {ln}, {body.count(chr(10))} lines)"
    for s in sections:
        span = section_span(text, s)
        if not span:
            raise SystemExit(f"NO_SECTION §{s} in {plan}")
        items.append((f"§{s}", sum(len(x) for x in text.splitlines()[span[0] - 1:span[1]])))
        desc[f"§{s}"] = f"- section §{s} (lines {span[0]}-{span[1]})"
    allowed = ", ".join([str(plan), str(plan.parent / "plan_appendix") + "\\"] + allow)
    out.mkdir(parents=True, exist_ok=True)
    paths = []
    for i, group in enumerate(split_readers(items, readers), 1):
        tr = truth_lines([g for g in group if not g.startswith("§")], plan, root) if truth else ""
        body = BRIEF.format(allowed=allowed, root=root, truth=("\n" + tr) if tr else "", plan=plan,
                            scope="\n".join(desc[g] for g in group))
        p = out / f"reader_{i}.md"
        p.write_text(body, encoding="utf-8")
        paths.append(p)
    return paths


def _clean(s: str) -> str:
    return re.sub(r"\s+", " ", re.sub(r"[*`#]", "", s)).strip()


def _card(s: str) -> str:
    m = ID.search(s)
    return (m.group(1) or m.group(2).replace(" ", "")) if m else "?"


MARK = re.compile(r"^(?:[-*]\s+)?(?:\*\*([BA])\d+\b|([BA])\d+\.\s)")    # **B1 ... / B1. ... starts a finding


def parse_report(text: str, reader: str = "") -> tuple[list[dict], str | None]:
    """Findings and verdict from one reader's report (schema rows or the usual markdown)."""
    found: list[dict] = []
    verdict = None
    for ln in text.splitlines():
        m = re.match(r"^\s*(BLOCKER|AMBIGUITY|NEEDS_MAX)\s*\|\s*([^|]*)\|\s*(.*)$", ln)
        if m:
            found.append({"kind": m.group(1), "card": _card(m.group(2)) if m.group(2).strip() else "?",
                          "title": _clean(m.group(3).split("|")[0]), "text": _clean(m.group(3)), "reader": reader})
        v = re.match(r"^\s*VERDICT\s*\|\s*(yes|no)", ln, re.I)
        if v:
            verdict = v.group(1).lower()
    if found or verdict:
        return found, verdict
    # markdown form
    section = None
    blocks: list[tuple[str, list[str]]] = []
    lines = text.splitlines()
    numbered = any(MARK.match(ln) for ln in lines)
    open_block = False
    for ln in lines:
        h = re.match(r"^\s*#{1,4}\s*(.*)$", ln) or re.match(r"^\s*\*\*\s*\d*\.?\s*(BLOCKERS?|AMBIGUIT\w*|NEEDS_MAX|"
                                                             r"Verdict)\b.*\*\*\s*:?\s*$", ln, re.I)
        if h:
            t = h.group(1).upper()
            section = ("BLOCKER" if "BLOCKER" in t else "AMBIGUITY" if "AMBIGU" in t else "NEEDS_MAX"
                       if "NEEDS_MAX" in t or "NEEDS MAX" in t else "VERDICT" if "VERDICT" in t else None)
            open_block = False              # a heading ends the finding above it
            continue
        if section == "VERDICT" and verdict is None:
            v = re.search(r"\b(yes|no)\b", ln, re.I)
            if v:
                verdict = v.group(1).lower()
            continue
        mk = MARK.match(ln)
        start = False
        kind = section
        if mk:
            start, kind = True, ("BLOCKER" if (mk.group(1) or mk.group(2)) == "B" else "AMBIGUITY")
        elif section in KINDS and not numbered and re.match(r"^(?:[-*]|\d+\.)\s+\S", ln):
            start = True
        elif section in KINDS and re.match(r"^\d+\.\s+\S", ln):
            start = True                    # numbered items start findings even where **B1.** marks are used
        if start and kind in KINDS:
            blocks.append((kind, [ln]))
            open_block = True
        elif blocks and open_block and ln.strip() and section in KINDS:
            blocks[-1][1].append(ln)        # evidence / fix lines belong to the finding above
    for kind, bl in blocks:
        title = _clean(re.sub(r"^(?:[-*]\s+)?(?:\*\*)?(?:[BA]\d+\.?|\d+\.)?\s*", "", bl[0]))
        if re.fullmatch(r"(?i)none\.?", title):
            continue
        card = _card(title)
        if card == "?":
            card = _card(" ".join(bl))
        found.append({"kind": kind, "card": card, "title": title[:200], "text": _clean(" ".join(bl))[:600],
                      "reader": reader})
    return found, verdict


def _words(s: str) -> set[str]:
    return {w for w in re.findall(r"[a-z_]{4,}", s.lower()) if w not in STOP}


def dedupe(found: list[dict], thresh: float = 0.3) -> list[dict]:
    out: list[dict] = []
    for f in found:
        w = _words(f["title"])
        for g in out:
            if g["kind"] == f["kind"] and g["card"] == f["card"]:
                gw = _words(g["title"])
                if w and gw and len(w & gw) / len(w | gw) >= thresh:
                    if f["reader"] not in g["readers"]:
                        g["readers"].append(f["reader"])
                    break
        else:
            out.append(dict(f, readers=[f["reader"]]))
    return out


def merge(paths: list[Path], ledger: Path | None, round_name: str | None) -> dict:
    allf: list[dict] = []
    verdicts = {}
    for p in paths:
        f, v = parse_report(p.read_text(encoding="utf-8", errors="replace"), p.stem)
        allf += f
        verdicts[p.stem] = v
    merged = dedupe(allf)
    cnt = {k: sum(1 for m in merged if m["kind"] == k) for k in KINDS}
    row = {"round": round_name or time.strftime("%Y-%m-%dT%H:%M"), "readers": len(paths), "raw": len(allf),
           "blockers": cnt["BLOCKER"], "ambiguities": cnt["AMBIGUITY"], "needs_max": cnt["NEEDS_MAX"],
           "cards_blocked": sorted({m["card"] for m in merged if m["kind"] == "BLOCKER"}),
           "verdicts": verdicts}
    if ledger:
        ledger.parent.mkdir(parents=True, exist_ok=True)
        with ledger.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(row) + "\n")
    return {"row": row, "merged": merged}


def trend(ledger: Path) -> list[str]:
    rows = [json.loads(x) for x in ledger.read_text(encoding="utf-8").splitlines() if x.strip()]
    out = []
    prev = None
    for r in rows:
        arrow = "" if prev is None else (" down" if r["blockers"] < prev else " up" if r["blockers"] > prev else " flat")
        out.append(f"{r['round']}: readers {r['readers']}, blockers {r['blockers']}{arrow}, ambiguities "
                   f"{r['ambiguities']}, needs_max {r['needs_max']}; blocked {', '.join(r['cards_blocked']) or '-'}")
        prev = r["blockers"]
    if rows:
        out.append("DONE: zero blockers in the last round" if rows[-1]["blockers"] == 0
                   else f"NOT DONE: {rows[-1]['blockers']} blockers in the last round")
    return out


def _selftest() -> bool:
    import tempfile
    ok: list[bool] = []
    plan_text = ("## 0. x\n## 14. Blocks\nblock text\nmore\n## 26. Cards\n"
                 "### GT41: env\n- repo: tv-blend\n" + "- line\n" * 30 +
                 "### GT54: laws\n- repo: tv-blend\n- line\n"
                 "### GT75: asof\n- repo: tv-blend\n" + "- line\n" * 10 + "## 27. end\n")
    with tempfile.TemporaryDirectory() as td:
        d = Path(td)
        plan = d / "PLAN.md"
        plan.write_text(plan_text, encoding="utf-8")
        ps = brief(plan, d, ["GT41", "GT54", "GT75"], ["14"], 2, d / "briefs", [], False)
        b1, b2 = (p.read_text(encoding="utf-8") for p in ps)
        ok.append(len(ps) == 2 and "card GT41" in b1 and "card GT41" not in b2 and "§14" in b1 + b2
                  and "BLOCKER | <card id" in b1)
        ok.append(split_readers([("a", 10), ("b", 9), ("c", 2), ("d", 1)], 2) == [["a", "d"], ["b", "c"]])
        try:
            brief(plan, d, ["GT99"], [], 1, d / "b2", [], False)
            ok.append(False)
        except SystemExit as e:
            ok.append("NO_CARD GT99" in str(e))
        schema = ("BLOCKER | GT41 | red test cannot pass for check.sh | plan line 790 | evidence: x | fix: y\n"
                  "AMBIGUITY | GT54 | cites moved lines | plan line 9\nNEEDS_MAX | O3 | pick a feed\nVERDICT | no\n")
        f, v = parse_report(schema, "r1")
        ok.append([(x["kind"], x["card"]) for x in f] == [("BLOCKER", "GT41"), ("AMBIGUITY", "GT54"),
                                                          ("NEEDS_MAX", "O3")] and v == "no")
        md = ("Intro mentions GT99.\n## 1. BLOCKERS\n\n**B1. GT41's red test cannot pass for check.sh as worded.**\n"
              "- **Plan line:** about 790.\n- **Evidence:** line 2 is a comment.\n\n## 2. AMBIGUITIES\n\n"
              "**A1. GT54 cites `__main__.py` lines that move.**\n- **Fix:** anchor on text.\n\n"
              "## 3. NEEDS_MAX\nNone.\n\n## 4. Verdict\n**no** - one blocker.\n")
        f, v = parse_report(md, "r2")
        ok.append([(x["kind"], x["card"]) for x in f] == [("BLOCKER", "GT41"), ("AMBIGUITY", "GT54")] and v == "no"
                  and "Evidence" in f[0]["text"])
        md3 = ("## 1. BLOCKERS\n\nB1. The exit's step (5) has no route (GT179).\n- Plan: PLAN.md:3001.\n"
               "- Wall 1, no usable rows: GT177 drops them.\n- Smallest fix: one card.\n\nB2. No confirmer named.\n"
               "- Code: gates.py.\n## 4. Verdict\n**No.**\n")
        f, v = parse_report(md3, "r5")
        ok.append([(x["kind"], x["card"]) for x in f] == [("BLOCKER", "GT179"), ("BLOCKER", "?")] and v == "no")
        md2 = ("## 1. BLOCKERS\nNone.\n## 2. AMBIGUITIES\n- **GT120 tests.json says 8 new entries** but 9.\n"
               "- **GT123 done-when** has no plant.\n1. **GT160 phase-2 rule** is loose.\n## 4. Verdict\nyes\n")
        f, v = parse_report(md2, "r3")
        ok.append([x["card"] for x in f] == ["GT120", "GT123", "GT160"] and v == "yes"
                  and f[0]["title"].startswith("GT120")
                  and all(x["kind"] == "AMBIGUITY" for x in f))
        (d / "r1.md").write_text(schema, encoding="utf-8")
        (d / "r2.md").write_text(md, encoding="utf-8")
        (d / "r3.md").write_text(md2, encoding="utf-8")
        led = d / "rounds.jsonl"
        res = merge([d / "r1.md", d / "r2.md", d / "r3.md"], led, "round 1")
        b = [m for m in res["merged"] if m["kind"] == "BLOCKER"]
        ok.append(len(b) == 1 and b[0]["readers"] == ["r1", "r2"] and res["row"]["raw"] == 8
                  and res["row"]["blockers"] == 1 and res["row"]["cards_blocked"] == ["GT41"])
        (d / "r4.md").write_text("VERDICT | yes\n", encoding="utf-8")
        merge([d / "r4.md"], led, "round 2")
        t = trend(led)
        ok.append(t[1].startswith("round 2: readers 1, blockers 0 down") and t[-1].startswith("DONE"))
        ok.append(dedupe([{"kind": "BLOCKER", "card": "GT1", "title": "plant survives first occurrence", "reader": "a"},
                          {"kind": "BLOCKER", "card": "GT2", "title": "plant survives first occurrence",
                           "reader": "b"}]).__len__() == 2)
    print(f"SELFTEST {'PASS' if all(ok) else 'FAIL'} {sum(ok)}/{len(ok)}")
    return all(ok)


def _opt(argv: list[str], flag: str, default: str | None = None) -> str | None:
    return argv[argv.index(flag) + 1] if flag in argv and argv.index(flag) + 1 < len(argv) else default


def _multi(argv: list[str], flag: str) -> list[str]:
    return [argv[i + 1] for i, a in enumerate(argv[:-1]) if a == flag]


def main(argv: list[str]) -> int:
    if not argv or argv[0] in ("-h", "--help"):
        print(__doc__)
        return 0
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")     # reports carry arrows and section signs
    if argv[0] == "--selftest":
        return 0 if _selftest() else 1
    cmd = argv[0]
    root = Path(_opt(argv, "--root", str(DEFAULT_ROOT)))
    if cmd == "brief":
        plan = Path(_opt(argv, "--plan", str(root / "plans" / "PLAN.md")))
        cards = [c.strip().upper() for c in (_opt(argv, "--cards", "") or "").split(",") if c.strip()]
        secs = _multi(argv, "--section")
        if not cards and not secs:
            print("brief needs --cards and/or --section")
            return 2
        ps = brief(plan, root, cards, secs, int(_opt(argv, "--readers", "1")), Path(_opt(argv, "--out", "briefs")),
                   _multi(argv, "--allow"), "--truth" in argv)
        for p in ps:
            scope = [ln for ln in p.read_text(encoding="utf-8").splitlines() if ln.startswith(("- card", "- section"))]
            print(f"{p}: {len(scope)} items ({', '.join(s.split()[2] for s in scope)})")
        print(f"BRIEFS {len(ps)}: give each fresh reader ONLY its file (\"Read the brief at <path> and follow it exactly\")")
        return 0
    if cmd == "merge":
        skip = {_opt(argv, f) for f in ("--ledger", "--round")}
        paths = [Path(a) for a in argv[1:] if not a.startswith("--") and a not in skip]
        led = _opt(argv, "--ledger")
        res = merge(paths, Path(led) if led else None, _opt(argv, "--round"))
        if "--json" in argv:
            print(json.dumps(res, indent=1))
        else:
            for m in res["merged"]:
                print(f"{m['kind']:<9} {m['card']:<6} {m['title'][:110]}  [{', '.join(r[-6:] for r in m['readers'])}]")
            r = res["row"]
            print(f"ROUND {r['round']}: readers {r['readers']}, findings {r['raw']} raw -> {len(res['merged'])} merged; "
                  f"BLOCKERS {r['blockers']} ({', '.join(r['cards_blocked']) or '-'}), AMBIGUITIES {r['ambiguities']}, "
                  f"NEEDS_MAX {r['needs_max']}")
        return 1 if res["row"]["blockers"] else 0
    if cmd == "trend":
        for line in trend(Path(_opt(argv, "--ledger", "rounds.jsonl"))):
            print(line)
        return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
