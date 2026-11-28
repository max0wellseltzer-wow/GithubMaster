"""presupposition-scan - the background claims a text takes for granted (backs presupposition-scan).

    python presupposition_scan.py --selftest
    python presupposition_scan.py <file|text> [--json]
Triggers: iteratives (again, another, re-verbs), continuation (still, keep -ing), change of state (stop, start,
no longer), factives (realize, know that, regret), scalar/additive (even, too), why-questions, comparatives and
first-mention definite descriptions ('the X'). Each yields the proposition that must already be true for the
sentence to make sense, whether the sentence is asserted, negated or asked.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

SK = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True
sys.path.insert(0, str(SK / "pov-core"))
from pov_core import PROBES, STOP, load_subject, report, run_cli, sentences, view  # noqa: E402

NAME = "presupposition-scan"
TRIGGERS = [  # (type, regex, template for the background claim; {c} = the clause with the trigger removed)
    ("iterative", r"\bagain\b|\banymore\b|\bonce more\b", "'{c}' has happened before"),
    ("iterative", r"\bre(?:run|build|start|try|do|open|load|write|fetch)\w*\b", "the thing was done once already: '{c}'"),
    ("iterative", r"\banother\b", "at least one earlier instance exists: '{c}'"),
    ("continuation", r"\bstill\b|\bkeeps? \w+ing\b|\bcontinues? to\b", "'{c}' was already true earlier"),
    ("change-of-state", r"\bstop(?:s|ped)?\b|\bquit\b|\bno longer\b|\bceased?\b", "'{c}' was going on until now"),
    ("change-of-state", r"\bstart(?:s|ed)?\b|\bbegin\b|\bbegan\b|\bfinish(?:ed)?\b", "'{c}' was in a different state before"),
    ("factive", r"\brealiz\w+|\bnotic\w+|\bdiscover\w+|\bregret\w*|\bknows? that\b|\baware that\b|\bturns? out\b",
     "the complement is simply true: '{c}'"),
    ("scalar", r"\beven\b", "'{c}' is the least expected case; the others hold too"),
    ("additive", r"\btoo\b|\bas well\b", "something else already satisfies '{c}'"),
    ("why-question", r"^\s*why\b", "the event asked about really happened: '{c}'"),
    ("comparative", r"\b(?:better|worse|faster|slower|more|less|cheaper)\b(?! than ever)", "a baseline exists to compare against: '{c}'"),
]
DEF = re.compile(r"\b[Tt]he ((?:[a-z][\w\-]* ){0,2}[a-z][\w\-]+)")
VERBISH = set("fails fail runs run came comes goes went said says wants want next week today tomorrow yesterday "
              "works breaks writes reads holds needs gets got makes made shows".split())


def _clause(sent: str, start: int, end: int) -> str:
    left = max(sent.rfind(ch, 0, start) for ch in ",;:") + 1
    rights = [i for i in (sent.find(ch, end) for ch in ",;:.!?") if i != -1]
    c = (sent[left:start] + sent[end:min(rights) if rights else len(sent)])
    c = re.sub(r"^\s*(?:if|when|and|but|so)\s+", "", re.sub(r"\s+", " ", c).strip(), flags=re.I)
    return c[:90] or sent[:90]


def apply(subject, kind=None, **opts) -> dict:
    k, text = load_subject(subject, kind or (None if isinstance(subject, (list, tuple)) else "text"))
    if k == "plan":
        text = ". ".join(text)
    elif k != "text":
        raise ValueError(f"{NAME} reads text, not {k}")
    sents = sentences(text)
    if not sents:
        raise ValueError(f"{NAME} needs non-empty text")
    f, seen_nouns, counts = [], set(), {}
    for si, s in enumerate(sents):
        for typ, pat, tmpl in TRIGGERS:
            for m in re.finditer(pat, s, re.I):
                bg = tmpl.format(c=_clause(s, m.start(), m.end()))
                f.append({"what": f"'{m.group(0)}' ({typ}) presupposes {bg}", "trigger": m.group(0).lower(),
                          "type": typ, "sentence": si})
                counts[typ] = counts.get(typ, 0) + 1
        for m in DEF.finditer(s):
            toks = []
            for t in m.group(1).split():
                if t in STOP or t in VERBISH or re.search(r"ed$", t):
                    break
                toks.append(t)
            if not toks:
                continue
            phrase, head = " ".join(toks), toks[-1]
            if head in seen_nouns:
                continue
            seen_nouns.add(head)
            f.append({"what": f"'the {phrase}' (definite) presupposes exactly one {phrase} exists and the reader knows it",
                      "trigger": "the", "type": "definite", "sentence": si})
            counts["definite"] = counts.get("definite", 0) + 1
    loaded = sorted({d["sentence"] for d in f})
    return view(NAME, "text", f, f"{len(f)} presuppositions in {len(loaded)}/{len(sents)} sentences: "
                + ", ".join(f"{n} {t}" for t, n in sorted(counts.items(), key=lambda kv: -kv[1])),
                by_type=counts, loaded_sentences=loaded)


def _selftest() -> bool:
    ok = {}
    p = apply(PROBES["text"], kind="text")
    ok["probe: 'fails again' presupposes an earlier failure of the nightly job"] = any(
        d["trigger"] == "again" and "nightly job fails" in d["what"] for d in p["findings"])
    ok["probe: 'the new screener' is a definite description"] = any(
        d["type"] == "definite" and "new screener" in d["what"] for d in p["findings"])
    ok["probe: 'was better' needs a comparison baseline"] = any(d["type"] == "comparative" for d in p["findings"])
    q = apply("Why did the cache rebuild stop? Max still thinks the VPN is fine. Even the tests passed.")
    types = {d["type"] for d in q["findings"]}
    ok["planted why-question, continuation, change-of-state and scalar are all found"] = {
        "why-question", "continuation", "change-of-state", "scalar"} <= types
    ok["negation keeps the presupposition ('did not stop' still presupposes running)"] = any(
        d["type"] == "change-of-state" for d in apply("The job did not stop.")["findings"])
    ok["a plain factual sentence has no trigger"] = apply("Prices rose 3 percent on Monday.")["findings"] == []
    try:
        apply([1.0, 2.0, 3.0])
        ok["planted bad input (series) is refused"] = False
    except ValueError:
        ok["planted bad input (series) is refused"] = True
    return report(ok)


def main(argv):
    return run_cli(NAME, apply, argv, _selftest)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
