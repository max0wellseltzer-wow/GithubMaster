"""novice-operator - can a step list be followed literally by someone with no context? (backs novice-operator).

Walks the steps as a newcomer who does exactly what is written and knows nothing else. Per step it flags:
NO VERB (the step does not start with an action), VAGUE VERB (handle, fix, check, sort out, deal with, ensure...),
DANGLING REF (it / this / that / same as before / the usual), UNINTRODUCED "the X" (a definite thing never created
or named in an earlier step), NO HANDLE (an action with no command, path, file, flag or value to act on) and
COMPOUND (two actions glued with "and then"). Plan level: whether ANY step says how to know it worked.
Heuristic verb lists and noun tracking.

    python novice_operator.py RUNBOOK.md
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

SK = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True
sys.path.insert(0, str(SK / "pov-core"))
from pov_core import load_subject, view, run_cli, report, PROBES, words, STOP  # noqa: E402

KINDS = {"plan"}
VERBS = set("""run download open copy move delete remove set install rebuild build score land tell create write read edit
push pull commit merge restart start stop wait add type paste click save rename register claim post send compare
count list print import export fetch upload close kill launch call execute load cd mkdir git python pip tag archive
verify confirm record""".split())
VAGUE = re.compile(r"\b(handle|fix|check|sort out|deal with|ensure|make sure|look at|look into|clean up|tidy|tweak|"
                   r"improve|update|review|take care of|process|figure out|sync)\b", re.I)
DANGLE = re.compile(r"\b(it|this|that|them|those|same as before|as usual|the usual|the thing|stuff|etc)\b", re.I)
HANDLE = re.compile(r"`[^`]+`|\b[\w./\\-]+\.(?:py|bat|ps1|md|csv|json|txt|sh|exe)\b|--?\w[\w-]*|\b\d+\b|\"[^\"]+\"|"
                    r"[A-Za-z]:[\\/]|/\w+/", re.I)
SUCCESS = re.compile(r"\b(until|expect|should (?:see|print|show|return)|passes|exit (?:code )?0|succeeds?|you will see|"
                     r"confirm that|verify that|green|ok\b|done when)", re.I)
THE = re.compile(r"\bthe\s+([a-z][\w-]*(?:\s+[a-z][\w-]*)?)", re.I)


def apply(subject, kind=None, **opts) -> dict:
    kind, value = load_subject(subject, kind)
    if isinstance(value, str) and kind == "text":
        kind, value = load_subject(value, "plan")
    if kind not in KINDS:
        raise ValueError(f"novice-operator reads a step list (plan), not {kind}")
    steps = [s for s in value if s.strip()]
    if not steps:
        raise ValueError("empty step list")
    findings, clean, seen = [], 0, set()
    for i, s in enumerate(steps, 1):
        ws = words(s)
        first = ws[0] if ws else ""
        issues = []
        if first not in VERBS and not VAGUE.match(s.strip()):
            issues.append(f"NO VERB (starts with '{first}')")
        prose = HANDLE.sub(" ", s)                     # words inside commands/paths are not instructions
        v = VAGUE.search(prose)
        if v:
            issues.append(f"VAGUE VERB '{v[0]}' - do what, exactly?")
        d = DANGLE.search(prose)
        if d:
            issues.append(f"DANGLING REF '{d[0]}'")
        for m in THE.finditer(s):
            head = [w for w in words(m[1]) if w not in STOP]
            if head and not any(h in seen for h in head) and head[-1] not in ("main",):
                issues.append(f"UNINTRODUCED 'the {m[1]}' - which one, where?")
                break
        if first in VERBS and not HANDLE.search(s):
            issues.append("NO HANDLE (no command, path, flag or value)")
        if re.search(r"\band then\b|\bthen\b.*\band\b", s, re.I):
            issues.append("COMPOUND step")
        seen |= {w for w in ws if w not in STOP}
        if issues:
            findings.append({"what": f"step {i} '{s[:60]}': " + "; ".join(issues), "step": i, "issues": len(issues)})
        else:
            clean += 1
    has_success = any(SUCCESS.search(s) for s in steps)
    if not has_success:
        findings.append({"what": "PLAN: no step says how to know it worked (no expected output, exit code or 'until')",
                         "step": 0, "issues": 1})
    findings.sort(key=lambda f: -f["issues"])
    score = clean / len(steps)
    summary = (f"{clean}/{len(steps)} steps a newcomer can follow literally (followability {score:.2f}); "
               f"{sum(f['issues'] for f in findings)} snag(s); success condition {'stated' if has_success else 'MISSING'}")
    return view("novice-operator", kind, findings, summary, followable=round(score, 3), clean=clean,
                success_stated=has_success)


def _selftest() -> bool:
    ok = {}
    v = apply(PROBES["plan"])
    ok["probe plan: no success condition anywhere"] = v["stats"]["success_stated"] is False
    ok["probe plan: 'the cache' in step 2 was never introduced"] = any(
        f["step"] == 2 and "UNINTRODUCED 'the cache'" in f["what"] for f in v["findings"])
    ok["probe plan: 'run the screener' has no handle"] = any(f["step"] == 3 and "NO HANDLE" in f["what"] for f in v["findings"])
    good = apply(["run `python -B check.py --selftest` until PASS is printed", "open notes.md"])
    ok["planted: concrete commands with a success line score 1.0"] = good["stats"]["followable"] == 1.0
    bad = apply(["handle it as usual", "the deploy step and then fix stuff"])
    ok["planted: vague + dangling + compound steps all flagged"] = (bad["stats"]["clean"] == 0 and any(
        "COMPOUND" in f["what"] for f in bad["findings"]) and any("VAGUE" in f["what"] for f in bad["findings"]))
    ok["an introduced noun is not flagged later"] = not any(
        "UNINTRODUCED" in f["what"] for f in apply(["create config.json", "edit the config with key 1"])["findings"])
    try:
        apply([1.0, 2.0])
        ok["planted bad input (series) refused"] = False
    except ValueError:
        ok["planted bad input (series) refused"] = True
    return report(ok)


def main(argv):
    return run_cli("novice-operator", apply, argv, _selftest)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
