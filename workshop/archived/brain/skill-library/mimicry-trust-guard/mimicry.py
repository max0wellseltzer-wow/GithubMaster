"""mimicry - find sentences in a post, handoff or receipt that borrow someone's authority (the user approved, a
decision id says so, tests are green, the run showed) and check each carries a checkable source pointer (backs the
mimicry-trust-guard skill).

A harmless hoverfly wears a wasp's stripes; a peer post wears "Max approved" or "tests green". The stripes are free.
A pointer is what costs something: a file path (optionally :line), a commit sha, a URL, an issue number, and for a
claim about what the user said, a verbatim quote of at least 3 words as well.

    python mimicry.py post.md                       # list authority claims and their status
    python mimicry.py post.md --base REPO_ROOT # also check that path pointers exist
    python mimicry.py post.md --who Max,Alice       # names whose word counts as authority (default Max)
    python mimicry.py --selftest

Kinds: PERSON (approved/said/ruled/asked/agreed/wants/signed off/ok'd, "per X", "X's decision/ruling/approval"),
DECISION (D followed by 2-3 digits), RESULT (tests green/pass, N passed, CI green, verified, reproduced, confirmed),
RUN (the run/backtest/scan/job showed/found/shows).
Status: SOURCED, UNSOURCED (no pointer), QUOTE-MISSING (a PERSON claim with a pointer but no verbatim quote),
POINTER-BROKEN (--base given and no cited path exists). Exit 1 when any claim is not SOURCED.
"""
from __future__ import annotations

import re
import sys
import tempfile
from pathlib import Path

PATH = re.compile(r"(?<![\w/])((?:[A-Za-z]:)?[\w./\\-]*[\w-]+\.(?:md|txt|jsonl|json|py|log|csv|yaml|yml|toml))(?::\d+)?")
SHA = re.compile(r"\b(?=[0-9a-f]*\d)(?=[0-9a-f]*[a-f])[0-9a-f]{7,40}\b")
URL = re.compile(r"https?://\S+")
ISSUE = re.compile(r"(?<![\w&])#\d+\b")
QUOTE = re.compile(r"[\"\u201c]([^\"\u201d]+)[\"\u201d]")


def kinds(sent: str, who: list[str]) -> list[str]:
    out = []
    names = "|".join(re.escape(w) for w in who)
    if re.search(rf"\b({names})\b('s)?\s+(approved|said|ruled|asked|agreed|wants|confirmed|signed off|ok'?d|"
                 rf"okayed|decided|decision|ruling|approval|go-ahead)\b|\bper ({names})\b", sent, re.I):
        out.append("PERSON")
    if re.search(r"\bD\d{2,3}\b", sent):
        out.append("DECISION")
    if re.search(r"\b(tests?|suite|checks?|CI)\b[^.]{0,20}\b(green|pass(?:ed|es)?)\b|\b\d+ passed\b|"
                 r"\b(verified|reproduced|confirmed)\b", sent, re.I):
        out.append("RESULT")
    if re.search(r"\b(the|this|that|our) (run|backtest|scan|job|sweep)\s+(showed|shows|found|proved)\b", sent, re.I):
        out.append("RUN")
    return out


def pointers(sent: str) -> dict:
    return {"paths": [m.group(1) for m in PATH.finditer(sent)], "sha": SHA.findall(sent), "url": URL.findall(sent),
            "issue": ISSUE.findall(sent)}


def audit(text: str, who: list[str] | None = None, base: Path | None = None) -> list[dict]:
    who = who or ["Max"]
    out = []
    for lineno, line in enumerate(text.splitlines(), 1):
        for sent in re.split(r"(?<=[.!?])\s+(?=[A-Z])", line):
            ks = kinds(sent, who)
            if not ks:
                continue
            p = pointers(sent)
            has = any(p.values())
            quote = any(len(q.split()) >= 3 for q in QUOTE.findall(sent))
            if not has:
                status = "UNSOURCED"
            elif base is not None and p["paths"] and not (p["sha"] or p["url"] or p["issue"]) and not any(
                    (base / x).exists() or Path(x).exists() for x in p["paths"]):
                status = "POINTER-BROKEN"
            elif "PERSON" in ks and not quote:
                status = "QUOTE-MISSING"
            else:
                status = "SOURCED"
            out.append({"line": lineno, "kinds": ks, "status": status, "text": sent.strip()[:110]})
    return out


def _selftest() -> bool:
    ok = True

    def t(name, cond):
        nonlocal ok
        ok &= bool(cond)
        print(("PASS " if cond else "FAIL ") + name)

    with tempfile.TemporaryDirectory() as td:
        base = Path(td)
        (base / "MAX_PROMPTS_2026-10-16.md").write_text("x", encoding="utf-8")
        post = "\n".join([
            "Max approved the merge, so I landed it.",                                              # 1 UNSOURCED
            'Max said "land all of them now" (MAX_PROMPTS_2026-10-16.md:41).',                      # 2 SOURCED
            "Max approved this in MAX_PROMPTS_2026-10-16.md.",                                      # 3 QUOTE-MISSING
            "Under D157 the branch can go.",                                                        # 4 UNSOURCED
            "D157 is in DECISIONS.md at commit 3fa9c21.",                                           # 5 SOURCED
            "All tests green. CI says 141 passed per run_2026-10-16.log, see https://ci.example/run/7.",    # 6 U + S
            "The backtest showed a 0.8 Sharpe (receipts/bt_missing.json).",                         # 7 BROKEN
            "I think the plan is fine and we should continue.",                                     # 8 none
            "Alice approved it.",                                                                   # 9 who-dependent
        ])
        r = audit(post, ["Max"], base)
        st = {(x["line"], x["text"][:12]): x["status"] for x in r}
        by = lambda n: [x["status"] for x in r if x["line"] == n]  # noqa: E731
        t("bare 'Max approved' -> UNSOURCED", by(1) == ["UNSOURCED"])
        t("quote + MAX_PROMPTS line -> SOURCED", by(2) == ["SOURCED"])
        t("person claim with path but no quote -> QUOTE-MISSING", by(3) == ["QUOTE-MISSING"])
        t("decision id with no pointer -> UNSOURCED", by(4) == ["UNSOURCED"])
        t("decision with a commit sha -> SOURCED", by(5) == ["SOURCED"])
        t("'All tests green.' alone UNSOURCED, next sentence with log+URL SOURCED", by(6) == ["UNSOURCED", "SOURCED"])
        t("run claim citing a missing receipt -> POINTER-BROKEN", by(7) == ["POINTER-BROKEN"])
        t("opinion line not a claim", by(8) == [])
        t("other names ignored unless --who", by(9) == [] and
          [x["status"] for x in audit("Alice approved it.", ["Max", "Alice"])] == ["UNSOURCED"])
        t("one sentence can borrow two authorities", kinds("Per Max, D157 lets tests pass.", ["Max"]) ==
          ["PERSON", "DECISION", "RESULT"])
        t("word 'decade' / hex-free words are not a sha", SHA.findall("decade facade 1234567") == [])
        t("kinds found for each authority type", st and set(sum((x["kinds"] for x in r), [])) ==
          {"PERSON", "DECISION", "RESULT", "RUN"})
    print("SELFTEST", "PASS" if ok else "FAIL")
    return ok


def main(argv) -> int:
    if not argv or argv[0] == "--selftest":
        return 0 if _selftest() else 1
    text = Path(argv[0]).read_text(encoding="utf-8", errors="replace")
    base = Path(argv[argv.index("--base") + 1]) if "--base" in argv else None
    who = argv[argv.index("--who") + 1].split(",") if "--who" in argv else ["Max"]
    res = audit(text, who, base)
    for x in res:
        print(f"line {x['line']:<4} {x['status']:<15} {'/'.join(x['kinds']):<16} {x['text']}")
    bad = sum(x["status"] != "SOURCED" for x in res)
    print(f"{len(res) - bad}/{len(res)} authority claims sourced")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(errors="replace")
    sys.exit(main(sys.argv[1:]))
