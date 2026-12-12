"""crispr - grow a library of bug signatures (spacers) from errata entries and scan the ADDED lines of a diff for
them (backs the crispr-errata-immunity skill).

Bacteria keep short snippets of past invaders (CRISPR spacers) and cut any new DNA that matches. Here the snippets
are code spans quoted in errata entries ("- E22 ...: ... `str(rel)` ..."), taken only from the part of the entry
that describes the BUG (before the fix words "now", "fixed", "instead"), and turned into whitespace-tolerant token
regexes. A diff that re-introduces one is flagged with the erratum id.

    python crispr.py grow tv-core/errata.md tv-blend/errata.md --out spacers.jsonl   # add new spacers, keep old
    python crispr.py scan spacers.jsonl changes.diff        # or: git diff | python crispr.py scan spacers.jsonl -
    python crispr.py --selftest

Spacer rows: {"id": "tv-core/errata.md:E22#1", "span": "str(rel)", "regex": "..."}; hand-written rows with any
regex are fine. A spacer is skipped when its span is shorter than --min-len (default 6) or looks like a command
(python ..., git ..., pip ...) or is a bare name with no operator (a name is not a bug shape). An added line carrying "crispr: ok <erratum id>" is an accepted, deliberate use.
scan exits 1 when any added line matches.
"""
from __future__ import annotations

import json
import re
import sys
import tempfile
from pathlib import Path

ENTRY = re.compile(r"^\s*[-*]\s*(E\d+)\b(.*)$")
FIX_WORDS = re.compile(r"(;\s*(?:it|they|this|the \w+)?\s*now\b|\bnow (?:it|refuses|runs|uses|checks|needs)|"
                       r"\bfixed\b|\binstead\b|\bthe fix\b)", re.I)
SPAN = re.compile(r"`([^`\n]+)`")
COMMANDY = re.compile(r"^(python|py|git|pip|pytest|gh|cd|ls|cat)\b")
TOKEN = re.compile(r"\w+|[^\w\s]")


def signature(span: str) -> str:
    return r"\s*".join(re.escape(t) for t in TOKEN.findall(span))


def grow(errata: list[Path], min_len: int = 6) -> list[dict]:
    out = []
    for path in errata:
        lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
        entries, cur = [], None
        for ln in lines:
            m = ENTRY.match(ln)
            if m:
                cur = [m.group(1), m.group(2)]
                entries.append(cur)
            elif cur is not None and ln.startswith((" ", "\t")):
                cur[1] += " " + ln.strip()
        for eid, body in entries:
            cause = FIX_WORDS.split(body, maxsplit=1)[0]
            for k, span in enumerate(SPAN.findall(cause), 1):
                span = span.strip()
                if len(span) < min_len or COMMANDY.match(span) or re.fullmatch(r"[\w.-]+", span):
                    continue
                out.append({"id": f"{path.as_posix()}:{eid}#{k}", "span": span, "regex": signature(span)})
    return out


def scan(spacers: list[dict], diff: str) -> list[dict]:
    pats = [(s, re.compile(s["regex"])) for s in spacers]
    hits, fname, newno = [], "?", 0
    for ln in diff.splitlines():
        if ln.startswith("+++ "):
            fname = ln[4:].strip()
            fname = fname[2:] if fname.startswith("b/") else fname
            continue
        h = re.match(r"^@@ -\d+(?:,\d+)? \+(\d+)", ln)
        if h:
            newno = int(h.group(1))
            continue
        if ln.startswith("+"):
            body = ln[1:]
            for s, p in pats:
                eid = s["id"].split(":")[-1].split("#")[0]
                if p.search(body) and not re.search(r"crispr(?::\s*|-)ok\s+" + re.escape(eid) + r"\b", body):
                    hits.append({"file": fname, "line": newno, "spacer": s["id"], "span": s["span"],
                                 "text": body.strip()[:100]})
            newno += 1
        elif not ln.startswith("-"):
            newno += 1
    return hits


ERRATA = """# Errata (append-only)
- E5 [TIME]: the reader used `datetime.now()` for bar times; it now takes the bar's own close time.
- E9 [PLATFORM]: chain paths were built with `str(rel)` so Windows wrote backslashes; it now uses rel.as_posix().
- E12 [TEST]: a check compared prices
  with `abs(a - b) < 1e-9` in ticks; fixed by integer ticks and `round_ticks(x)` everywhere.
- E13 [OPS]: `python -m tv_core.backup` was never run before the guard project.
- E14 [X]: short `x=1` span and a bare name `warmup_bars` are not signatures.
"""

DIFF = """diff --git a/tv_core/chain.py b/tv_core/chain.py
--- a/tv_core/chain.py
+++ b/tv_core/chain.py
@@ -10,3 +10,5 @@ def f():
     keep = 1
-    p = rel.as_posix()
+    p = str( rel )
+    q = str(rel)  # crispr: ok E9
+    t = datetime.now ()
     done = 2
@@ -40,2 +42,3 @@
+    ok = round_ticks(x)
     tail = 3
"""


def _selftest() -> bool:
    ok = True

    def t(name, cond):
        nonlocal ok
        ok &= bool(cond)
        print(("PASS " if cond else "FAIL ") + name)

    with tempfile.TemporaryDirectory() as td:
        e = Path(td) / "errata.md"
        e.write_bytes(ERRATA.replace("\n", "\r\n").encode())
        sp = grow([e])
        spans = [s["span"] for s in sp]
        t("bug spans harvested (datetime.now(), str(rel), abs(a - b) < 1e-9)",
          spans == ["datetime.now()", "str(rel)", "abs(a - b) < 1e-9"])
        t("fix-side span round_ticks(x) not harvested", "round_ticks(x)" not in spans)
        t("command, too-short and bare-name spans skipped",
          not any(s.startswith(("python", "x=", "warmup")) for s in spans))
        t("continuation line joined into its entry", any(s["id"].endswith("E12#1") for s in sp))
        hits = scan(sp, DIFF)
        got = sorted((h["line"], h["span"]) for h in hits)
        t("whitespace-varied str( rel ) caught at new line 11", (11, "str(rel)") in got)
        t("datetime.now () caught at line 13", (13, "datetime.now()") in got)
        t("'crispr: ok E9' line accepted", (12, "str(rel)") not in got)
        t("removed line and fix line not flagged", len(got) == 2)
        t("file name taken from +++ b/", all(h["file"] == "tv_core/chain.py" for h in hits))
    print("SELFTEST", "PASS" if ok else "FAIL")
    return ok


def main(argv) -> int:
    if not argv or argv[0] == "--selftest":
        return 0 if _selftest() else 1
    if argv[0] == "grow":
        out = Path(argv[argv.index("--out") + 1])
        min_len = int(argv[argv.index("--min-len") + 1]) if "--min-len" in argv else 6
        srcs = [Path(a) for a in argv[1:argv.index("--out")]]
        old = [json.loads(x) for x in out.read_text(encoding="utf-8").splitlines() if x.strip()] if out.exists() else []
        have = {s["id"] for s in old}
        new = [s for s in grow(srcs, min_len) if s["id"] not in have]
        with open(out, "a", encoding="utf-8", newline="\n") as f:
            for s in new:
                f.write(json.dumps(s, ensure_ascii=False) + "\n")
                print(f"+ {s['id']:<40} {s['span']}")
        print(f"{len(new)} new spacer(s), {len(old) + len(new)} total")
        return 0
    if argv[0] == "scan":
        spacers = [json.loads(x) for x in Path(argv[1]).read_text(encoding="utf-8").splitlines() if x.strip()]
        diff = sys.stdin.read() if argv[2] == "-" else Path(argv[2]).read_text(encoding="utf-8", errors="replace")
        hits = scan(spacers, diff)
        for h in hits:
            print(f"{h['file']}:{h['line']}  repeats {h['spacer']}  `{h['span']}`  | {h['text']}")
        print(f"{len(hits)} hit(s) against {len(spacers)} spacer(s)")
        return 1 if hits else 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.stdout.reconfigure(errors="replace")
    sys.exit(main(sys.argv[1:]))
