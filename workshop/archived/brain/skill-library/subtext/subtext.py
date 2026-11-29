"""subtext - the plain directive under each indirect request or polite form (backs subtext).

    python subtext.py --selftest
    python subtext.py <file|text> [--json]
Maps conventional indirect forms (could you, it would be nice if, I wonder whether, have you considered, what
about, it might be worth, X wants Y, a complaint such as 'the cache is a bit stale') to the imperative they carry,
and counts the softeners (please, just, maybe, if you get a chance, sorry) wrapped around each one.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

SK = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True
sys.path.insert(0, str(SK / "pov-core"))
from pov_core import PROBES, load_subject, report, run_cli, sentences, view  # noqa: E402

NAME = "subtext"
FORMS = [  # (form, regex with group 'x', directive template)
    ("would-you-mind", r"\bwould you mind (?P<x>[^?.!]+)", "{x}"),
    ("ability question", r"\b(?:could|can|would|will) you(?: please)?(?: possibly)? (?P<x>[^?.!]+)", "{x}"),
    ("wish", r"\bit (?:would|'d) be (?:nice|great|good|helpful|ideal) (?:if|to) (?P<x>[^.!?]+)", "make it so that {x}"),
    ("wonder", r"\bI (?:wonder|was wondering) (?:if|whether) (?P<x>[^.!?]+)", "find out whether {x}"),
    ("suggestion", r"\b(?:maybe|perhaps) (?:we|you) (?:should|could|might) (?P<x>[^.!?]+)", "{x}"),
    ("consider", r"\b(?:have you considered|what about|how about) (?P<x>[^.!?]+)", "do {x}"),
    ("worth-it", r"\bit (?:might|may|could) be worth (?P<x>[^.!?]+)", "{x}"),
    ("want", r"\bI(?:'d| would) (?:like|love)(?: you)?(?: to)? (?P<x>[^.!?]+)", "{x}"),
    ("reminder", r"\b(?:don't forget|remember|be sure) to (?P<x>[^.!?]+)", "{x}"),
    ("third-party want", r"\b(?P<who>[A-Z]\w+) (?:wants|needs|expects|asked for) (?P<x>[^.!?]+)", "deliver {x} (for {who})"),
    ("complaint", r"\b(?:the |this |our )?(?P<x>[\w\- ]{2,30}?) (?:is|seems|looks|feels) (?:a bit |kind of |rather |quite |pretty |too |really )?"
                  r"(?P<adj>slow|messy|broken|stale|confusing|long|old|noisy|flaky|ugly|late|cluttered|fragile)\b", "fix {x} ({adj})"),
]
SOFT = re.compile(r"\bplease\b|\bjust\b|\bmaybe\b|\bperhaps\b|\bpossibly\b|\bif you (?:get a chance|have time|can)\b|"
                  r"\bsorry\b|\bwhen you get a (?:chance|moment)\b|\bno rush\b|\ba bit\b|\bkind of\b", re.I)


def _verbify(x: str) -> str:
    x = re.sub(r"^(?:please |possibly |just )+", "", x.strip(), flags=re.I)
    x = re.sub(r"^(\w+)ing\b", lambda m: m.group(1) + ("e" if m.group(1).endswith(("at", "ak", "ov", "ag")) else ""), x)
    return x[:100]


def apply(subject, kind=None, **opts) -> dict:
    k, text = load_subject(subject, kind or (None if isinstance(subject, (list, tuple)) else "text"))
    if k == "plan":
        text = ". ".join(text)
    elif k != "text":
        raise ValueError(f"{NAME} reads text, not {k}")
    sents = sentences(text)
    if not sents:
        raise ValueError(f"{NAME} needs non-empty text")
    f, forms = [], {}
    for si, s in enumerate(sents):
        taken = []
        for form, pat, tmpl in FORMS:
            for m in re.finditer(pat, s, re.I if form not in ("third-party want",) else 0):
                if any(a < m.end() and m.start() < b for a, b in taken):
                    continue
                taken.append((m.start(), m.end()))
                gd = {g: v for g, v in m.groupdict().items() if v}
                gd["x"] = _verbify(gd["x"]) if form in ("ability question", "would-you-mind", "worth-it", "want") else gd["x"].strip()
                gd["x"] = re.sub(r",?\s*(?:when you get a (?:chance|moment)|if you (?:get a chance|have time|can)|please|no rush)\s*$",
                                 "", gd["x"], flags=re.I)
                directive = tmpl.format(**gd)
                soft = len(SOFT.findall(s))
                forms[form] = forms.get(form, 0) + 1
                f.append({"what": f"[{form}] \"{m.group(0).strip()[:70]}\" -> DO: {directive[0].upper() + directive[1:]}"
                                  + (f" (softeners: {soft})" if soft else ""),
                          "form": form, "directive": directive, "softeners": soft, "sentence": si})
    hidden = len({d["sentence"] for d in f})
    return view(NAME, "text", f, f"{len(f)} hidden directives in {hidden}/{len(sents)} sentences"
                + (": " + ", ".join(f"{n} {k}" for k, n in forms.items()) if forms else ""),
                forms=forms, softeners_total=sum(d["softeners"] for d in f))


def _selftest() -> bool:
    ok = {}
    p = apply(PROBES["text"], kind="text")
    ok["probe: 'Max wants it fast' becomes a directive for Max"] = any(
        d["form"] == "third-party want" and "it fast" in d["directive"] and "Max" in d["directive"] for d in p["findings"])
    q = apply("Could you possibly rerun the backtest when you get a chance? It would be nice if the cache were fresh. "
              "I wonder whether the VPN is up. The report is a bit messy.")
    by = {d["form"]: d for d in q["findings"]}
    ok["planted ability question maps to 'rerun the backtest ...' with softeners counted"] = (
        by.get("ability question", {}).get("directive", "").startswith("rerun the backtest") and by["ability question"]["softeners"] >= 1)
    ok["planted wish and wonder map to make-it-so and find-out directives"] = (
        "cache were fresh" in by.get("wish", {}).get("directive", "") and by.get("wonder", {}).get("directive", "").startswith("find out whether"))
    ok["planted complaint 'report is a bit messy' implies fixing the report"] = by.get("complaint", {}).get("directive") == "fix report (messy)"
    ok["direct imperatives carry no subtext"] = apply("Rerun the backtest. Delete the cache.")["findings"] == []
    ok["'would you mind checking' turns the gerund back into a verb"] = apply("Would you mind checking the logs?")["findings"][0]["directive"].startswith("check the logs")
    try:
        apply([1.0, 2.0])
        ok["planted bad input (series) is refused"] = False
    except ValueError:
        ok["planted bad input (series) is refused"] = True
    return report(ok)


def main(argv):
    return run_cli(NAME, apply, argv, _selftest)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
