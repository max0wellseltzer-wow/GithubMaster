"""first-person-rewrite - rewrite passive and unowned claims into first person and count claims nobody owns.

    python first_person_rewrite.py --selftest
    python first_person_rewrite.py <file|text> [--opt who=I] [--json]
Backs the first-person-rewrite skill. Passive = be-verb + participle (optionally 'by X'); unowned = passive with no
'by X', or an impersonal source ('it was decided', 'they say', 'people say', 'somehow', 'it is believed').
With 'by X' the owner is X; otherwise the rewrite puts `who` (default [WHO?]) in front so the missing owner is visible.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

SK = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True
sys.path.insert(0, str(SK / "pov-core"))
from pov_core import PROBES, load_subject, report, run_cli, sentences, view  # noqa: E402

NAME = "first-person-rewrite"
PASSIVE = re.compile(r"^(?P<subj>.*?)\b(?P<aux>was|were|is|are|has been|have been|had been|will be|got|been)\s+"
                     r"(?:\w+ly\s+)?(?P<vb>\w+(?:ed|en|wn|lt|ught|ade|one|ut|et))\b(?P<rest>.*?)(?P<end>[.!?]*)$", re.I)
BY = re.compile(r"\s+by\s+(?P<who>(?:the\s+)?[\w-]+(?:\s+[\w-]+)?)", re.I)
IMPERSONAL = re.compile(r"\b(?:they say|people say|it is (?:said|believed|known|thought)|it was (?:decided|agreed|felt)|"
                        r"somehow|mistakes were made|everyone knows|it turned out)\b", re.I)
NOT_PARTICIPLE = {"often", "even", "open", "seven", "ten", "when", "then", "golden", "hidden"}


def rewrite(s: str, who: str):
    m = PASSIVE.match(s)
    if m and m.group("vb").lower() not in NOT_PARTICIPLE and m.group("subj").strip():
        rest, owner = m.group("rest"), None
        b = BY.search(rest)
        if b:
            owner = b.group("who")
            rest = rest[:b.start()] + rest[b.end():]
        subj = m.group("subj").strip()
        subj = subj[0].lower() + subj[1:] if subj[:2] != subj[:2].upper() else subj
        actor = owner or who
        return f"{actor[0].upper() + actor[1:]} {m.group('vb')} {subj}{rest}{m.group('end') or '.'}", ("owned" if owner else "unowned"), owner
    if IMPERSONAL.search(s):
        return f"{who} claim: " + IMPERSONAL.sub(lambda x: f"[{x.group(0)} -> who?]", s), "unowned", None
    return None, "active", None


def apply(subject, kind=None, who="[WHO?]", **opts) -> dict:
    k, text = load_subject(subject, kind or (None if isinstance(subject, (list, tuple)) else "text"))
    if k == "plan":
        text = "\n\n".join(text)
    elif k != "text":
        raise ValueError(f"first-person-rewrite reads text, not {k}")
    sents = sentences(text)
    if not sents:
        raise ValueError("first-person-rewrite needs non-empty text")
    f, counts = [], {"active": 0, "owned": 0, "unowned": 0}
    for s in sents:
        new, status, owner = rewrite(s, str(who))
        counts[status] += 1
        if new:
            f.append({"what": f"[{status}{' by ' + owner if owner else ''}] {s[:80]}  =>  {new[:110]}", "status": status})
    claims = len(sents)
    return view(NAME, "text", f, f"{counts['unowned']} of {claims} claims are owned by nobody; {counts['owned']} passive with "
                f"a named owner rewritten active", **counts, unowned_share=round(counts["unowned"] / claims, 4))


def _selftest() -> bool:
    ok = {}
    p = apply(PROBES["text"], kind="text")
    ok["probe: 'They say' and 'Somehow' are unowned"] = p["stats"]["unowned"] == 2
    ok["probe: the active sentences are left alone"] = p["stats"]["active"] == len(sentences(PROBES["text"])) - 2
    q = apply("The cache was rebuilt by the nightly job. Mistakes were made. The limit was raised. I ran the tests.")
    w = [d["what"] for d in q["findings"]]
    ok["planted 'by the nightly job' becomes 'The nightly job rebuilt the cache.'"] = any(x.endswith("The nightly job rebuilt the cache.") for x in w)
    ok["planted: 'The limit was raised' becomes '[WHO?] raised the limit.'"] = any(x.endswith("[WHO?] raised the limit.") for x in w)
    ok["planted: 2 unowned, 1 owned, 1 active"] = (q["stats"]["unowned"], q["stats"]["owned"], q["stats"]["active"]) == (2, 1, 1)
    try:
        apply(PROBES["items"])
        ok["planted bad input (items) is refused"] = False
    except ValueError:
        ok["planted bad input (items) is refused"] = True
    return report(ok)


def main(argv):
    return run_cli(NAME, apply, argv, _selftest)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
