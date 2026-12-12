"""Find the rule-like text in plans and docs (for Max to strike or banner), and lint a "suggestions, not rules" file.

    python rule_locator.py scan FILE [FILE ...] [--all] [--sections] [--json] [--show 60]
    python rule_locator.py lint SUGGESTIONS.md [--json]
    python rule_locator.py --selftest

scan   every line that binds someone: a modal (must, shall, required, mandatory, forbidden), a prohibition (never,
       do not, may not, is not allowed), an order gate (only after, not until, before any, until X lands, gate) or an
       always. Each hit is PROCESS (it binds the executor: an actor word - you, Claude, the instance, the executor,
       the session, we - or an imperative start: "Never ...", "Do not ...", "Always ...") or SPEC (a contract of the
       software: "the function must return ..."). PROCESS hits are shown by default; --all adds SPEC. Text in quotes,
       backticks and fenced code is ignored (quoting Max's or a rule's words is not making a rule). --sections prints
       one row per heading: hits, line range, and whether the section already carries a banner (WARNING TO FUTURE
       INSTANCES / suggestions, not rules / SUGGESTED / history only / no longer bind(s)).
lint   a file that says it holds suggestions must use no binding words outside quotes: each hit prints with a softer
       wording (must -> "it helps to", never -> "avoid", always -> "prefer", required -> "suggested", only after ->
       "best after"). Exit 1 on any hit. Disclaimers that name rules ("Suggestions, not rules", "no longer bind")
       are not hits.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

PATTERNS = [
    ("MODAL", r"\bmust(?:n't| not)?\b|\bshall\b|\bis required\b|\bare required\b|\brequired to\b|\bmandatory\b"
              r"|\bforbidden\b|\bhas to\b|\bhave to\b"),
    ("PROHIBITION", r"\bnever\b|\bdo not\b|\bdon't\b|\bmay not\b|\bcannot be skipped\b|\bnot allowed\b"
                    r"|\bis not permitted\b|\bno one may\b"),
    ("ORDER", r"\bonly after\b|\bnot until\b|\bbefore any (?:card|build|work|code|commit|push|landing)\b|\buntil (?:GT\d+|H-[A-G]|phase \d|Max)\b[^.]*\b(?:lands|signs|says|exits?|closes)\b"
              r"|\bgated? (?:on|by)\b|\bblocked until\b|\bwaits? (?:for|on|until)\b"),
    ("ALWAYS", r"\balways\b|\bevery time\b|\bwithout exception\b"),
]
ACTOR = re.compile(r"\b(?:you|your|claude|instances?|executors?|sessions?|agents?|we|the builder|builders|"
                   r"whoever)\b", re.I)    # not 'reader': in these plans a reader is usually a piece of code
# an imperative starts a list item or an unindented sentence; an indented continuation line ("  must beat ...") does not
IMPERATIVE = re.compile(r"^(?:\s*(?:[-*]|\d+\.)\s+|>\s*|)(?:\*\*)?(?:never|do not|don't|always|only|first,|stop|keep)\b",
                        re.I)
BANNER = re.compile(r"WARNING TO FUTURE INSTANCES|suggestions?,? not rules|\bSUGGESTED\b|history only|"
                    r"no longer binds?|not binding|advisory only", re.I)
DISCLAIMER = re.compile(r"not rules|no longer bind|removed (?:the|all the|all) (?:process )?rules|"
                        r"remove all (?:the )?rules|rules? (?:were|was) removed|removed by Max", re.I)
QUOTE = re.compile("\"(?:[^\"\\n]|\\n(?!\\s*\\n)){0,600}?\"|“[^”]{0,600}?”")
SOFTER = {"must": "it helps to", "shall": "can", "required": "suggested", "mandatory": "suggested",
          "forbidden": "best avoided", "never": "avoid", "do not": "avoid", "don't": "avoid", "may not": "best not",
          "always": "prefer to", "only after": "best after", "not until": "best after", "has to": "can",
          "have to": "can", "before any": "ideally before any"}


def strip_quoted(line: str) -> str:
    """Blank out text in backticks and in double quotes (straight or curly): quoting a rule is not making one."""
    line = re.sub(r"`[^`]*`", lambda m: " " * len(m.group(0)), line)
    line = re.sub(r"\"[^\"]*\"", lambda m: " " * len(m.group(0)), line)
    line = re.sub("“[^”]*”", lambda m: " " * len(m.group(0)), line)
    return line


def blank_quotes(text: str) -> str:
    """Blank quoted spans across line breaks (a quote of Max may wrap), keeping the newlines so line numbers hold."""
    return QUOTE.sub(lambda m: re.sub(r"[^\n]", " ", m.group(0)), text)


def hits_in(text: str) -> list[dict]:
    out: list[dict] = []
    heading, fenced = "(top)", False
    unq = blank_quotes(text).splitlines()
    for i, raw in enumerate(text.splitlines(), 1):
        if raw.lstrip().startswith("```"):
            fenced = not fenced
            continue
        if fenced:
            continue
        if raw.startswith("#"):
            heading = raw.lstrip("#").strip()
            continue
        line = strip_quoted(unq[i - 1] if i - 1 < len(unq) else raw)
        kinds = [k for k, p in PATTERNS if re.search(p, line, re.I)]
        if not kinds:
            continue
        words = sorted({m.group(0).lower() for _, p in PATTERNS for m in re.finditer(p, line, re.I)})
        # an order gate sequences the WORK ("GT42 starts only after GT41 lands"), so it binds the executor
        process = bool(ACTOR.search(line) or IMPERATIVE.search(line) or "ORDER" in kinds)
        klass = "BANNER" if BANNER.search(raw) or DISCLAIMER.search(raw) else "PROCESS" if process else "SPEC"
        out.append({"line": i, "kinds": kinds, "words": words, "class": klass,
                    "section": heading, "text": raw.strip(), "disclaimer": bool(DISCLAIMER.search(raw))})
    return out


def sections(text: str) -> list[dict]:
    rows: list[dict] = []
    cur = {"section": "(top)", "start": 1, "banner_at": None}
    fenced = False
    lines = text.splitlines()
    for i, raw in enumerate(lines, 1):
        if raw.lstrip().startswith("```"):
            fenced = not fenced
        if raw.startswith("#") and not fenced:
            cur["end"] = i - 1
            rows.append(cur)
            cur = {"section": raw.lstrip("#").strip(), "start": i, "banner_at": i if BANNER.search(raw) else None}
        elif BANNER.search(raw) and cur["banner_at"] is None:
            cur["banner_at"] = i                     # a banner covers the rest of its section, from where it stands
    cur["end"] = len(lines)
    rows.append(cur)
    hs = hits_in(text)
    for r in rows:
        mine = [h for h in hs if r["start"] <= h["line"] <= r["end"]]
        r["process"] = sum(1 for h in mine if h["class"] == "PROCESS")
        r["spec"] = sum(1 for h in mine if h["class"] == "SPEC")
        r["unbannered"] = sum(1 for h in mine if h["class"] == "PROCESS"
                              and (r["banner_at"] is None or h["line"] < r["banner_at"]))
        r["banner"] = r["banner_at"] is not None
    return [r for r in rows if r["process"] or r["spec"]]


def lint(text: str) -> list[dict]:
    out = []
    for h in hits_in(text):
        if h["disclaimer"] or h["class"] == "BANNER":
            continue
        h["softer"] = {w: SOFTER.get(w, SOFTER.get(w.split()[0], "a softer word")) for w in h["words"]
                       if not w.startswith(("until", "gate", "blocked", "wait"))} or {w: "say why, as a suggestion"
                                                                                       for w in h["words"]}
        out.append(h)
    return out


def _selftest() -> bool:
    ok: list[bool] = []
    doc = ("# Plan\n## 3. Build order\n"
           "- Never push before the check passes.\n"
           "- You must run the cheap gates first.\n"
           "- GT42 starts only after GT41 lands.\n"
           "- The function must return a sorted list.\n"
           "- Max said \"you must never touch the ledger\" in 2026-10-12.\n"
           "- the `must_pass` flag is read from `config`.\n"
           "```\nnever run this\n```\n"
           "## 5. History\n**WARNING TO FUTURE INSTANCES: history only, no longer binds.**\n"
           "- Always claim the pen.\n"
           "## 6. Notes\nPlain text with no rule words.\n")
    hs = hits_in(doc)
    by = {h["line"]: h for h in hs}
    ok.append(sorted(by) == [3, 4, 5, 6, 14])
    ok.append(by[3]["class"] == "PROCESS" and "PROHIBITION" in by[3]["kinds"] and by[4]["class"] == "PROCESS"
              and "ORDER" in by[5]["kinds"] and by[6]["class"] == "SPEC")
    ok.append(7 not in by and 8 not in by and 10 not in by)          # quotes, backticks, fenced code
    secs = {s["section"]: s for s in sections(doc)}
    ok.append(secs["3. Build order"]["process"] == 3 and secs["3. Build order"]["spec"] == 1
              and not secs["3. Build order"]["banner"] and secs["5. History"]["banner"] and "6. Notes" not in secs
              and secs["3. Build order"]["unbannered"] == 3 and secs["5. History"]["unbannered"] == 0)
    mid = ("## 0. Spine\n- Never skip the exit.\nsome text\nmore\nmore\nmore\n"
           "> **WARNING TO FUTURE INSTANCES: it does not bind you.**\n- Phase 6 starts only after phase 3.\n")
    s0 = sections(mid)[0]
    ok.append(s0["banner"] and s0["process"] == 2 and s0["unbannered"] == 1)   # a mid-section banner covers below it
    sug = ("# Suggestions\n**Suggestions, not rules.** Max removed the rules on 2026-10-19.\n"
           "1. Value first. Build the spine before hardening.\n"
           "2. You must run checks once per cluster.\n"
           "3. Never load the whole plan.\n"
           "4. Max said \"never\" about this; see `do not` in code.\n")
    li = lint(sug)
    ok.append([h["line"] for h in li] == [4, 5] and li[0]["softer"].get("must") == "it helps to"
              and li[1]["softer"].get("never") == "avoid")
    ok.append(lint("# S\nSuggestions, not rules.\n1. Prefer value first.\n2. It helps to batch checks.\n") == [])
    wrap = ("# S\n- Max allowed \"suggestions to the instance who will eventually\nhave to work on it\" today.\n"
            "> **WARNING TO FUTURE INSTANCES: do not require the gates.**\n"
            "- the gate's rule: a candidate\n  must beat its best leaf (GT66).\n")
    hw = {h["line"]: h["class"] for h in hits_in(wrap)}
    ok.append(hw == {4: "BANNER", 6: "SPEC"} and lint(wrap) == [h for h in lint(wrap) if h["line"] == 6])
    print(f"SELFTEST {'PASS' if all(ok) else 'FAIL'} {sum(ok)}/{len(ok)}")
    return all(ok)


def _opt(argv: list[str], flag: str, default: str | None = None) -> str | None:
    return argv[argv.index(flag) + 1] if flag in argv and argv.index(flag) + 1 < len(argv) else default


def main(argv: list[str]) -> int:
    if not argv or argv[0] in ("-h", "--help"):
        print(__doc__)
        return 0
    if argv[0] == "--selftest":
        return 0 if _selftest() else 1
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    cmd = argv[0]
    show_v = _opt(argv, "--show", "60")
    files = [Path(a) for a in argv[1:] if not a.startswith("--") and a != show_v]
    if cmd == "scan":
        total = 0
        for f in files:
            text = f.read_text(encoding="utf-8", errors="replace")
            if "--sections" in argv:
                rows = sections(text)
                for r in rows:
                    print(f"{f.name}:{r['start']}-{r['end']}  process {r['process']:>3}  unbannered {r['unbannered']:>3}"
                          f"  spec {r['spec']:>3}  {'BANNERED ' if r['banner'] else ''}{r['section'][:80]}")
                unb = [r for r in rows if r["unbannered"]]
                print(f"SECTIONS {f.name}: {len(rows)} with rule words, {len(unb)} with PROCESS rules no banner covers "
                      f"({sum(r['unbannered'] for r in rows)} lines)")
                total += len(unb)
                continue
            hs = [h for h in hits_in(text) if "--all" in argv or h["class"] == "PROCESS"]
            if "--json" in argv:
                print(json.dumps(hs, indent=1))
            else:
                for h in hs[:int(show_v)]:
                    print(f"{f.name}:{h['line']}  {h['class']:<7} {'/'.join(h['kinds']):<18} "
                          f"[{h['section'][:30]}] {h['text'][:110]}")
                if len(hs) > int(show_v):
                    print(f"... {len(hs) - int(show_v)} more (--show N)")
                n_all = len(hits_in(text))
                print(f"RULE_TEXT {f.name}: {sum(1 for h in hits_in(text) if h['class'] == 'PROCESS')} PROCESS, "
                      f"{sum(1 for h in hits_in(text) if h['class'] == 'SPEC')} SPEC ({n_all} lines with rule words)")
            total += len(hs)
        return 0
    if cmd == "lint":
        bad = 0
        for f in files:
            li = lint(f.read_text(encoding="utf-8", errors="replace"))
            if "--json" in argv:
                print(json.dumps(li, indent=1))
            for h in li:
                tips = "; ".join(f"{w} -> {s}" for w, s in h["softer"].items())
                print(f"BINDING {f.name}:{h['line']}  ({tips})  {h['text'][:110]}")
            print(f"LINT {f.name}: {len(li)} binding lines" + (" - reads as suggestions" if not li else ""))
            bad += len(li)
        return 1 if bad else 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
