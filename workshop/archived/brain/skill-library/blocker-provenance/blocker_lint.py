"""blocker-provenance: every "X waits on Y" / "can't until Y" in a report or plan must cite what binds it.

    python blocker_lint.py DRAFT.md [--claude-md CLAUDE.md] [--decisions DECISIONS.md] [--json]
    python blocker_lint.py --transcript SESSION.jsonl --line N [...]
    python blocker_lint.py --selftest

Allowed cites (the binding set):
  LIMIT     a D-id named in CLAUDE.md's section of limits that stay (here D22, D74, D1), or "CLAUDE.md" itself
  DECISION  a D-id that exists in DECISIONS.md (RETIRED_RULE if its row is about a process rule that CLAUDE.md
            lists as removed, e.g. design rules v3 / the pen / proof gates / protocols)
  CODE      an error code (UPPER_SNAKE, 2+ parts) together with a file.py:LINE where the code refuses
  FACT      an explicit [fact: ...] tag (RAM, a running job, data that does not exist yet ...)
Anything else is SUGGESTION_AS_BLOCKER: it must not stop work (exit 1). Pure stdlib, read-only.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

BLOCK_RE = re.compile(
    r"\b(?:waits?\s+(?:on|for|until)|waiting\s+(?:on|for|until)|blocked\s+(?:by|on|until)|"
    r"(?:can't|cannot|can\s+not|won't|must\s+not)\b[^.;]{0,80}?\b(?:until|before)\b|not\s+until|"
    r"only\s+(?:after|once|when)|starts?\s+(?:only\s+)?(?:once|after)|begins?\s+(?:once|after)|"
    r"gated\s+(?:by|on)|holds?\s+back|depends?\s+on|have\s+to\s+wait|need\s+to\s+wait|must\s+wait)\b", re.I)
D_ID = re.compile(r"\bD(\d{1,4})\b")
CODE = re.compile(r"\b[A-Z][A-Z0-9]+(?:_[A-Z0-9]+)+\b")
FILE_LINE = re.compile(r"\b[\w./\\-]+\.(?:py|toml|bat|ps1|json|md):\d+\b")
FACT = re.compile(r"\[fact:[^\]]+\]", re.I)
PROCESS_WORDS = re.compile(r"\b(phase|exit check|exit stamp|gate|gates|pen|proof|protocol|process rule|ritual|"
                           r"design rules?|sign-?off|wave)\b", re.I)


def binding_set(claude_md: str) -> tuple[set[str], list[str]]:
    """(D-ids in sections about limits that stay, retired terms from sections about removed rules)."""
    binding, retired = set(), []
    for sec in re.split(r"(?m)^#{1,4}\s", claude_md):
        head = sec.split("\n", 1)[0].lower()
        if re.search(r"limit|stay|binding|hard rule", head):
            binding |= {f"D{m}" for m in D_ID.findall(sec)}
        if re.search(r"removed|retired|no longer", head):
            for paren in re.findall(r"\(([^()]{8,200})\)", sec):
                retired += [t.strip().removeprefix("the ").strip() for t in re.split(r",|\band\b", paren)
                            if len(t.strip()) > 3 and not re.search(r"\d{4}-\d{2}|Max", t)]
    return binding, [t for t in retired if t]


def limit_hints(claude_md: str) -> list[tuple[str, re.Pattern]]:
    """(D-id, words of its CLAUDE.md bullet) so an uncited blocker about orders/Kraken/TradingView is pointed at
    the limit that really binds it."""
    out = []
    for sec in re.split(r"(?m)^#{1,4}\s", claude_md):
        if not re.search(r"limit|stay|binding|hard rule", sec.split("\n", 1)[0].lower()):
            continue
        for ln in sec.splitlines():
            ids = D_ID.findall(ln)
            if not ids:
                continue
            words = {w for w in re.findall(r"§\d+|\b[A-Z][a-zA-Z]{3,}\b", ln) if w not in ("Max", "Also")}
            words |= {w for w in re.findall(r"\b(orders?|account|automation|scripted|live trading|real money)\b",
                                            ln, re.I)}
            words.add("live trading") if re.search(r"orders", ln) else None
            if words:
                out.append((f"D{ids[0]}", re.compile("|".join(re.escape(w) for w in sorted(words)), re.I)))
    return out


def decisions(text: str) -> dict[str, str]:
    out = {}
    for ln in text.splitlines():
        m = re.match(r"\|\s*(D\d+)\s*\|(.*)", ln)
        if m:
            out[m.group(1)] = m.group(2)
    return out


def sentences(text: str) -> list[tuple[int, str]]:
    out, lines = [], text.splitlines()
    for i, ln in enumerate(lines, 1):
        s = ln.strip()
        if not s or re.match(r"^\|?[\s:|-]+\|?$", s):
            continue
        nxt = lines[i].strip() if i < len(lines) else ""
        if s.startswith("|") and re.match(r"^\|[\s:|-]+\|$", nxt):
            continue                                                   # a table header row
        for part in re.split(r"(?<=[.!?])\s+(?=[A-Z*(])", s):
            out.append((i, part))
    return out


def lint(text: str, claude_md: str = "", decisions_md: str = "") -> dict:
    binding, retired = binding_set(claude_md)
    drows = decisions(decisions_md)
    hints = limit_hints(claude_md)
    removal = next((m.group(0) for h in re.findall(r"(?m)^#{1,4}\s.*(?:removed|retired).*$", claude_md)
                    for m in [re.search(r"\d{4}-\d{2}-\d{2}", h)] if m), None)
    retired_re = re.compile("|".join(re.escape(t) for t in retired), re.I) if retired else None
    rows = []
    for line, s in sentences(text):
        m = BLOCK_RE.search(s)
        if not m:
            continue
        kinds, notes = [], []
        for d in {f"D{x}" for x in D_ID.findall(s)}:
            if d in binding:
                kinds.append(f"LIMIT {d}")
            elif d in drows:
                row = drows[d]
                if retired_re and retired_re.search(row):
                    notes.append(f"RETIRED_RULE {d}: its row names '{retired_re.search(row).group(0)}', "
                                 "which CLAUDE.md lists as removed")
                elif re.search(r"SUPERSEDED|RETIRED", row):
                    notes.append(f"RETIRED_RULE {d}: marked superseded/retired in DECISIONS.md")
                else:
                    kinds.append(f"DECISION {d}")
                    dates = re.findall(r"\d{4}-\d{2}-\d{2}", row)
                    if removal and dates and min(dates) < removal and PROCESS_WORDS.search(row):
                        notes.append(f"PRE_REMOVAL_PROCESS_RULE? {d} ({min(dates)}) mentions "
                                     f"'{PROCESS_WORDS.search(row).group(0)}' and predates the {removal} removal of "
                                     "process rules: check it still binds")
            elif drows:
                notes.append(f"UNKNOWN_D {d}: not in DECISIONS.md")
            else:
                kinds.append(f"DECISION {d} (unverified: no DECISIONS.md given)")
        if re.search(r"\bCLAUDE\.md\b", s) and not any(k.startswith("LIMIT") for k in kinds):
            kinds.append("LIMIT CLAUDE.md")
        codes = [c for c in CODE.findall(s) if not re.fullmatch(r"(?:OK|PASS|FAIL)(?:_[A-Z]+)?", c)]
        if codes and FILE_LINE.search(s):
            kinds.append(f"CODE {codes[0]} at {FILE_LINE.search(s).group(0)}")
        elif codes:
            notes.append(f"CODE_WITHOUT_LINE {codes[0]}: name the file:line that refuses")
        if FACT.search(s):
            kinds.append("FACT " + FACT.search(s).group(0))
        verdict = "CITED" if kinds else "SUGGESTION_AS_BLOCKER"
        hint = next(((d, p.search(s).group(0)) for d, p in hints if p.search(s)), None) if not kinds else None
        if hint:
            notes.append(f"HINT: the limit {hint[0]} covers this ('{hint[1]}'); cite it if it is what binds")
        elif not kinds and PROCESS_WORDS.search(s):
            notes.append(f"looks like a process rule ('{PROCESS_WORDS.search(s).group(0)}'); CLAUDE.md removed those"
                         if retired else f"looks like a process rule ('{PROCESS_WORDS.search(s).group(0)}')")
        rows.append({"line": line, "phrase": m.group(0), "text": s[:220], "verdict": verdict, "cites": kinds,
                     "notes": notes})
    bad = sum(r["verdict"] != "CITED" for r in rows)
    return {"blockers": rows, "binding": sorted(binding), "retired_terms": retired,
            "verdict": "PASS" if not bad else "FAIL", "uncited": bad}


def render(res: dict) -> str:
    out = []
    for r in res["blockers"]:
        out.append(f"L{r['line']:<4} {r['verdict']:<22} '{r['phrase']}': {r['text'][:150]}")
        for c in r["cites"]:
            out.append(f"       cite: {c}")
        for n in r["notes"]:
            out.append(f"       note: {n}")
    out.append(f"[blocker-provenance] {len(res['blockers'])} blocker phrase(s), {res['uncited']} without a binding "
               f"cite; binding set {res['binding'] or 'none (no CLAUDE.md given)'}; VERDICT {res['verdict']}")
    return "\n".join(out)


def transcript_text(path: Path, line: int) -> str:
    with path.open(encoding="utf-8", errors="replace") as f:
        for i, ln in enumerate(f, 1):
            if i == line:
                c = (json.loads(ln).get("message") or {}).get("content")
                if isinstance(c, list):
                    c = "\n".join(x.get("text", "") for x in c if isinstance(x, dict) and x.get("type") == "text")
                return c or ""
    raise SystemExit(f"line {line} not in {path}")


CMD = """# Root
## Process rules: removed (Max, 2026-10-19: "remove all the rules")
The earlier process rules (design rules v3, the pen workflow, proof gates, protocols) no longer bind.
## The three limits that stay
- No real orders until Max signs (D22).
- No scripted pulls from Kraken (D74(c)).
- No TradingView automation (D1).
"""
DEC = """| id | decision | why | status |
|---|---|---|---|
| D22 | No real orders anywhere | safety | OPEN |
| D158 | Design rules v3 are in force, replacing v2 | rules | DECIDED |
| D168 | Max chose card A | phase 3 | DECIDED |
| D166 | Max's answers of 2026-10-18: phase 6 still starts only after phase 3's exit check | plan | DECIDED |
"""


def _selftest() -> int:
    ok = {}
    b, r = binding_set(CMD)
    ok["CLAUDE.md parse: binding {D1, D22, D74}; retired terms include 'pen workflow' and 'proof gates'"] = (
        b == {"D1", "D22", "D74"} and "pen workflow" in r and "proof gates" in r)
    res = lint("Phase 6's new work starts once phase 3 clears.", CMD, DEC)
    ok["the 2026-10-19 sentence 'starts once phase 3 clears' is SUGGESTION_AS_BLOCKER (process rule)"] = (
        res["verdict"] == "FAIL" and res["blockers"][0]["verdict"] == "SUGGESTION_AS_BLOCKER"
        and "process rule" in " ".join(res["blockers"][0]["notes"]))
    res = lint("Sending real orders waits on Max's signature (D22).", CMD, DEC)
    ok["a wait citing D22 is CITED as LIMIT"] = res["verdict"] == "PASS" and res["blockers"][0]["cites"] == [
        "LIMIT D22"]
    res = lint("Building waits on the pen (D158).", CMD, DEC)
    ok["a wait citing D158 (design rules v3, removed) is RETIRED_RULE and fails"] = (
        res["verdict"] == "FAIL" and any("RETIRED_RULE D158" in n for n in res["blockers"][0]["notes"]))
    res = lint("The look cannot run until the card is READY: LOOK_NOT_READY at harness/confirm_route.py:212.", CMD,
               DEC)
    ok["an error code with file:line is CITED as CODE"] = res["verdict"] == "PASS" and res["blockers"][0][
        "cites"][0].startswith("CODE LOOK_NOT_READY")
    res = lint("The look cannot run until the card is READY (LOOK_NOT_READY).", CMD, DEC)
    ok["an error code with no file:line fails with CODE_WITHOUT_LINE"] = res["verdict"] == "FAIL" and any(
        "CODE_WITHOUT_LINE" in n for n in res["blockers"][0]["notes"])
    res = lint("The tv-forge check has to wait until tv-blend finishes [fact: 4 GB RAM, one heavy job at a time].",
               CMD, DEC)
    ok["a [fact: ...] tag is CITED as FACT"] = res["verdict"] == "PASS"
    res = lint("| Phase | Status | What it waits on |\n|---|---|---|\n| 2 | NEEDS YOU | the anchor |", CMD, DEC)
    ok["a table header 'What it waits on' is not a blocker claim"] = res["blockers"] == []
    res = lint("This waits on D999.", CMD, DEC)
    ok["an unknown D-id is UNKNOWN_D and fails"] = res["verdict"] == "FAIL" and any(
        "UNKNOWN_D D999" in n for n in res["blockers"][0]["notes"])
    res = lint("| 7 Live gate | NEEDS YOU | your signed form, only when you want live trading |", CMD, DEC)
    ok["an uncited live-trading wait fails with a HINT pointing at D22"] = res["verdict"] == "FAIL" and any(
        n.startswith("HINT: the limit D22") for n in res["blockers"][0]["notes"])
    res = lint("Phase 6 starts only after phase 3 exits (D166).", CMD, DEC)
    ok["citing D166 (a 10-18 phase rule, before the 10-19 removal) warns PRE_REMOVAL_PROCESS_RULE?"] = any(
        n.startswith("PRE_REMOVAL_PROCESS_RULE? D166") for n in res["blockers"][0]["notes"])
    res = lint("We build the cards next. The prices arrive hourly.", CMD, DEC)
    ok["text with no wait/block phrase passes with 0 blockers"] = res["verdict"] == "PASS" and not res["blockers"]
    n = sum(ok.values())
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    print(f"SELFTEST {n}/{len(ok)} PASS")
    return 0 if n == len(ok) else 1


def main(argv: list[str]) -> int:
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except (AttributeError, ValueError):
        pass
    if not argv or argv[0] in ("-h", "--help"):
        print(__doc__)
        return 2
    if argv[0] == "--selftest":
        return _selftest()

    def opt(name):
        return argv[argv.index(name) + 1] if name in argv else None
    if argv[0] == "--transcript":
        text = transcript_text(Path(argv[1]), int(opt("--line")))
    else:
        text = Path(argv[0]).read_text(encoding="utf-8")
    cm = Path(opt("--claude-md") or "CLAUDE.md")
    dm = Path(opt("--decisions") or "DECISIONS.md")
    res = lint(text, cm.read_text(encoding="utf-8") if cm.is_file() else "",
               dm.read_text(encoding="utf-8") if dm.is_file() else "")
    print(json.dumps(res, indent=1) if "--json" in argv else render(res))
    return 0 if res["verdict"] == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
