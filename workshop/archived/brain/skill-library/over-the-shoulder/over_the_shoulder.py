"""over-the-shoulder - read an output as a stranger with no context (backs the over-the-shoulder skill).

    python over_the_shoulder.py --selftest
    python over_the_shoulder.py <file|text> [--json]
Flags: undefined acronyms (ALL CAPS not introduced as 'Long Name (ACR)' or 'ACR = ...'), opaque ids (D71, W6, #41,
hex shas), code-ish jargon (snake_case, camelCase, file.ext), dangling references (a paragraph opening on it/this/that/
they, 'the above', 'as discussed', 'like last time'). The stranger cost is the count per 100 words.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

SK = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True
sys.path.insert(0, str(SK / "pov-core"))
from pov_core import PROBES, load_subject, report, run_cli, sentences, view, words  # noqa: E402

NAME = "over-the-shoulder"
COMMON = {"I", "OK", "AI", "US", "UK", "EU", "PM", "AM", "TV", "ID", "PS", "CEO", "USD", "CSV", "JSON", "HTML", "PDF", "URL"}
ACR = re.compile(r"\b[A-Z][A-Z0-9]{1,6}s?\b")
IDS = re.compile(r"(?<![\w#])(?:[A-Z]{1,2}\d{1,4}|#\d+)\b|\b[0-9a-f]{7,40}\b")
JARGON = re.compile(r"\b[\w-]+\.(?:py|bat|json|md|csv|jsonl|yaml|txt)\b|\b[a-z]+_[a-z0-9_]+\b|\b[A-Za-z][a-z]+[A-Z][A-Za-z]+\b")
DANGLE_START = re.compile(r"^(?:it|this|that|these|those|they|he|she)\b", re.I)
DANGLE_ANY = re.compile(r"\b(?:the above|as discussed|as before|like last time|as mentioned|the usual|the thing|that one)\b", re.I)


def apply(subject, kind=None, **opts) -> dict:
    k, text = load_subject(subject, kind or (None if isinstance(subject, (list, tuple)) else "text"))
    if k == "plan":
        text = "\n\n".join(text)
    elif k != "text":
        raise ValueError(f"over-the-shoulder reads text, not {k}")
    if not text.strip():
        raise ValueError("over-the-shoulder needs non-empty text")
    defined = set(re.findall(r"\(([A-Z][A-Z0-9]{1,6}s?)\)", text)) | set(re.findall(r"\b([A-Z][A-Z0-9]{1,6})\s*(?:=|stands for|means)", text))
    f, seen = [], set()

    def add(kind_, tok, why):
        if (kind_, tok) not in seen:
            seen.add((kind_, tok))
            f.append({"what": f"{kind_}: {tok} - {why}", "flag": kind_})
    for m in IDS.finditer(text):
        add("opaque id", m.group(0), "a stranger cannot look this up")
    ids = {t for kk, t in seen}
    for m in ACR.finditer(text):
        a = m.group(0)
        if a not in COMMON and a.rstrip("s") not in defined and a not in defined and a not in ids:
            add("undefined acronym", a, "never spelled out")
    for m in JARGON.finditer(text):
        add("jargon", m.group(0), "insider name with no gloss")
    for para in re.split(r"\n\s*\n", text.strip()):
        s = sentences(para)
        if s and DANGLE_START.match(s[0]):
            add("dangling start", s[0][:70], "opens on a pronoun with nothing before it to point at")
    for m in DANGLE_ANY.finditer(text):
        add("dangling reference", m.group(0), "points at context the reader never saw")
    n = max(1, len(words(text)))
    cost = len(f) / n * 100
    by = {}
    for d in f:
        by[d["flag"]] = by.get(d["flag"], 0) + 1
    return view(NAME, "text", f, f"a stranger trips {len(f)} times ({cost:.1f} per 100 words): "
                + (", ".join(f"{v} {kk}" for kk, v in by.items()) or "reads clean"), cost=round(cost, 3), flags=by)


def _selftest() -> bool:
    ok = {}
    p = apply(PROBES["text"], kind="text")
    ok["probe: 'They say ...' is not a paragraph opener, so no dangling start"] = "dangling start" not in p["stats"]["flags"]
    ok["probe: TradingView is code-ish jargon"] = any("TradingView" in d["what"] for d in p["findings"])
    planted = "It failed again. The PBO was 0.3 per D71 and W6, see check_all.bat and #41.\n\nAs discussed, ship it."
    q = apply(planted)
    toks = " ".join(d["what"] for d in q["findings"])
    ok["planted: PBO undefined, D71/W6/#41 opaque, check_all.bat jargon"] = all(t in toks for t in ("PBO", "D71", "W6", "#41", "check_all.bat"))
    ok["planted: 'It failed again.' dangles and 'As discussed' is flagged"] = (
        q["stats"]["flags"].get("dangling start") == 1 and "As discussed" in toks)
    d = apply("The Probability of Backtest Overfitting (PBO) was 0.3. The PBO is fine.")
    ok["a defined acronym is not flagged"] = "PBO" not in " ".join(x["what"] for x in d["findings"])
    try:
        apply(PROBES["series"])
        ok["planted bad input (series) is refused"] = False
    except ValueError:
        ok["planted bad input (series) is refused"] = True
    return report(ok)


def main(argv):
    return run_cli(NAME, apply, argv, _selftest)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
