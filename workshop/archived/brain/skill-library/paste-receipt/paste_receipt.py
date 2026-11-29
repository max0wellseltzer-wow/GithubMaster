"""paste_receipt - one line saying exactly what arrived from a paste or an inbox file: size, first and last line, and
any sign it was cut (backs the paste-receipt skill, candidate #64).

Truncation signs, strongest first:
  PLACEHOLDER  "[Pasted text #1 +40 lines]" / "[Image #1]" style stand-ins - the content itself did not arrive
  MARKER       ends with "[truncated]", "(truncated)", "<truncated", "... N more lines", "…", "..."
  FENCE        an odd number of ``` fences (a code block that never closed)
  EXPECT       --expect-lines N / --expect-end TEXT given by Max and not met
  WEAK         the text ends mid-word with no final newline or punctuation (a hint only)

    python paste_receipt.py <file>            (or pipe text on stdin)   [--expect-lines N] [--expect-end TEXT]
    python paste_receipt.py --selftest
Prints: RECEIVED: <chars> chars, <lines> lines, sha256 <12>; first: '...'; last: '...'; truncation: <signs or none seen>
Exit 0 nothing seen (WEAK alone counts as nothing), 1 a strong sign, 2 bad args. Reads only. Stdlib only.
Long lines are cut at 70 characters and key-shaped strings are masked in the receipt.
"""
from __future__ import annotations

import hashlib
import re
import sys
import tempfile
from pathlib import Path

PLACEHOLDER = re.compile(r"\[(Pasted text|Image|Pasted image) #\d+[^\]]*\]", re.I)
END_MARK = re.compile(r"(\[truncated\]|\(truncated\)|<truncated[^>]*>?|\.\.\. ?\d+ more (lines|characters)|…|\.\.\.)\s*$",
                      re.I)
SECRETISH = re.compile(r"\b[A-Za-z0-9_\-]{32,}\b")


def _short(s: str) -> str:
    s = SECRETISH.sub("<masked>", s.strip())
    return s if len(s) <= 70 else s[:67] + "..."


def receipt(text: str, expect_lines: int | None = None, expect_end: str = "") -> dict:
    lines = text.splitlines()
    nonblank = [ln for ln in lines if ln.strip()]
    signs = []
    if PLACEHOLDER.search(text):
        signs.append("PLACEHOLDER: " + ", ".join(sorted(set(m.group(0) for m in PLACEHOLDER.finditer(text)))[:3]))
    if nonblank and END_MARK.search(nonblank[-1]):
        signs.append("MARKER: ends with " + END_MARK.search(nonblank[-1]).group(1))
    if text.count("```") % 2:
        signs.append("FENCE: a ``` block never closes")
    if expect_lines is not None and len(lines) < expect_lines:
        signs.append(f"EXPECT: {len(lines)} lines, expected {expect_lines}")
    if expect_end and not text.rstrip().endswith(expect_end.strip()):
        signs.append(f"EXPECT: does not end with {expect_end.strip()[:40]!r}")
    weak = bool(text) and not text.endswith("\n") and bool(re.search(r"[A-Za-z0-9]$", text)) and len(text) > 200
    return {"chars": len(text), "lines": len(lines), "sha12": hashlib.sha256(text.encode("utf-8")).hexdigest()[:12],
            "first": _short(nonblank[0]) if nonblank else "", "last": _short(nonblank[-1]) if nonblank else "",
            "signs": signs, "weak": weak}


def render(r: dict) -> str:
    t = "; ".join(r["signs"]) if r["signs"] else "none seen"
    if r["weak"] and not r["signs"]:
        t += " (ends mid-word without a newline - ask if that is the real end)"
    return (f"RECEIVED: {r['chars']:,} chars, {r['lines']:,} lines, sha256 {r['sha12']}; first: {r['first']!r}; "
            f"last: {r['last']!r}; truncation: {t}")


def _selftest() -> bool:
    ok = {}
    full = "Max prompt line one\nmiddle\nthe end.\n"
    r = receipt(full)
    ok["clean paste: counts, first/last, no signs"] = r["chars"] == len(full) and r["lines"] == 3 and \
        r["first"] == "Max prompt line one" and r["last"] == "the end." and r["signs"] == [] and not r["weak"]
    ok["placeholder [Pasted text #1 +40 lines] is flagged"] = receipt("see this: [Pasted text #1 +40 lines]")["signs"][0].startswith("PLACEHOLDER")
    ok["trailing [truncated] / ... are flagged"] = receipt("a\nb [truncated]\n")["signs"][0].startswith("MARKER") and \
        receipt("a\nsomething...\n")["signs"] != []
    ok["unclosed code fence is flagged"] = any(s.startswith("FENCE") for s in receipt("```py\nx=1\n")["signs"])
    ok["expect-lines and expect-end are checked"] = len(receipt(full, 10, "goodbye")["signs"]) == 2 and \
        receipt(full, 3, "the end.")["signs"] == []
    ok["mid-word ending without newline is WEAK only"] = receipt("x" * 199 + " half-wor")["weak"] and \
        receipt("x" * 199 + " half-wor")["signs"] == [] and not receipt("ok go")["weak"]
    key = "sk" + "FAKE0SENTINEL" + "9f3a1c2b7d04e5f6a7b8c9d0e1"
    ok["key-shaped strings are masked, long lines cut"] = "<masked>" in receipt(key + "\n")["first"] and \
        len(receipt("y " * 150 + "\n")["first"]) == 70
    ok["empty paste reports zero"] = receipt("")["chars"] == 0 and "none seen" in render(receipt(""))
    with tempfile.TemporaryDirectory() as td:
        p = Path(td) / "inbox.txt"
        p.write_text("one\r\ntwo [truncated]\r\n", encoding="utf-8", newline="")
        ok["main on a CRLF file: strong sign -> exit 1; bad arg -> 2"] = main([str(p)]) == 1 and main(["--bogus"]) == 2
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    return all(ok.values())


def main(argv: list) -> int:
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except (AttributeError, ValueError):
        pass
    if argv and argv[0] == "--selftest":
        return 0 if _selftest() else 1
    path, exp_lines, exp_end = None, None, ""
    it = iter(argv)
    for x in it:
        if x == "--expect-lines":
            exp_lines = int(next(it, "0"))
        elif x == "--expect-end":
            exp_end = next(it, "")
        elif x.startswith("--"):
            print(f"unknown argument {x}", file=sys.stderr)
            return 2
        else:
            path = x
    if path:
        text = Path(path).read_bytes().decode("utf-8", "replace").replace("\r\n", "\n")
    else:
        text = sys.stdin.read()
    r = receipt(text, exp_lines, exp_end)
    print(render(r))
    return 1 if r["signs"] else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
