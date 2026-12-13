"""Rewrites packets, briefs and cards into sutra (terse English) by fixed rules; code does it, nothing is asked.

    python sutrafilter.py <file> [--write]      prints the rewrite and the bytes saved; --write replaces the file
    python sutrafilter.py --selftest

Rules (see RULES): drop articles and filler, shorten stock phrases. Never touched: fenced code, `backticks`,
"quoted text", a line starting `parity:` (card 056's check line), numbers and negations (no rule names them).
Refuses README*, which Max reads. Measured: not measured; bytes are shown, real tokens need card 008.
"""

import re
import sys
from pathlib import Path

RULES = [(r"\bin order to\b", "to"), (r"\b(?:due to|because of) the fact that\b", "because"), (r"\bwhich means\b", "so"),
         (r"\bfor example\b", "e.g."), (r"\b(?:please|just|really|very|basically|actually|simply)\s+", ""),
         (r"\b(?:the|a|an)\s+", ""), (r"[ \t]{2,}", " ")]


def rewrite(text: str) -> str:
    out, fenced = [], False
    for line in text.split("\n"):
        if line.lstrip().startswith("```"):
            fenced = not fenced
        elif not fenced and not line.startswith("parity:"):
            parts = re.split(r'(`[^`]*`|"[^"]*")', line)
            for i in range(0, len(parts), 2):
                for pat, sub in RULES:
                    parts[i] = re.sub(pat, sub, parts[i], flags=re.I)
            line = "".join(parts)
        out.append(line)
    return "\n".join(out)


def selftest() -> int:
    src = ('Please run the tests in order to find a fault.\nDo not drop the `the file` or "a quote".\n```\nthe a an\n```\n'
           "parity: 3 decisions, sum 12, negations: not\nThe sum is 12, and it is never 13.")
    got = rewrite(src)
    keep = lambda t: (re.findall(r"\d+", t), re.findall(r"\b(?:not|never|no)\b", t))
    bad = []
    bad += ["rules did nothing"] * (len(got) >= len(src))
    bad += ["a number or negation changed"] * (keep(got) != keep(src))
    bad += ["code, backticks or quote changed"] * any(x not in got for x in ("`the file`", '"a quote"', "the a an"))
    bad += ["parity line changed"] * ("parity: 3 decisions, sum 12, negations: not" not in got)
    bad += ["first line wrong"] * (got.split("\n")[0] != "run tests to find fault.")
    bad += ["plain line altered"] * (rewrite("Run tests.") != "Run tests.")
    for item in bad:
        print("  " + item)
    print("LAB SUTRAFILTER FAILED" if bad else "LAB SUTRAFILTER OK")
    return 1 if bad else 0


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[:1] == ["--selftest"]:
        sys.exit(selftest())
    try:
        path = Path(a[0])
        if path.name.upper().startswith("README"):
            sys.exit("REFUSED: README is read by Max; sutra is for packets, briefs and cards")
        old = path.read_text(encoding="utf-8")
    except (OSError, IndexError):
        sys.exit("REFUSED: give a readable file")
    new = rewrite(old)
    if "--write" in a:
        path.write_text(new, encoding="utf-8")
    else:
        print(new)
    print(f"sutrafilter: {len(old.encode())} -> {len(new.encode())} bytes", file=sys.stderr)
