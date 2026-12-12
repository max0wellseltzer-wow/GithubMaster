"""Check that a design write-up labels its statements the way the effort-relief skill requires.

Step 3 of "Running one": label every important statement Established / Observed / Assumed / Inferred /
Speculative / Unknown; Observed means read from a file or tool output in this session and the source is NAMED;
never present a hypothesis as a result. This checker reads markdown (a new `design_state.md` section, or any
prompt output) and treats every bullet or numbered item as a statement. It reports: items with no label;
Observed items whose source is not named on the line or by an earlier sourced Observed item in the same section
(a heading starts a new section; a sourced Observed in a prose line also counts); and Assumed/Speculative/Unknown
items that use result verbs ("proves", "confirmed", "shows that", "demonstrates"). Those two are ERRORs; an
unlabelled item is a WARN (it may be a plan or a rejected idea, not a claim). Questions, table rows, prose and
CHANGE LOG sections are not checked.

Usage:
    from label_check import check_labels, errors
    problems = check_labels(markdown_text)      # [] means every item is labelled honestly
    python label_check.py path/to/section.md [--strict]   # exit 1 on any ERROR (on any WARN too with --strict)
    python label_check.py --selftest
"""
import re
import sys

LABELS = ("Established", "Observed", "Assumed", "Inferred", "Speculative", "Unknown")
_LABEL_RE = re.compile(r"\b(" + "|".join(LABELS) + r")\b")
_ITEM_RE = re.compile(r"^\s*(?:[-*+]|\d+[.)])\s+(.*)$")
_HEAD_RE = re.compile(r"^\s*#{1,6}\s")
_SOURCE_RE = re.compile(r"`[^`]+`|[\w.\-]+[/\\][\w.\-/\\]+|\b[\w\-]+\.(?:py|md|txt|json|jsonl|csv|log|toml|yaml)\b|"
                        r"\bcommit\s+[0-9a-f]{6,40}\b|\bseed\s+\d+|\btool output\b|\bran\b", re.I)
_RESULT_VERBS = re.compile(r"\b(proves?|proven|confirm(?:s|ed)?|demonstrat(?:es|ed)|shows? that|established that)\b", re.I)
_WEAK = ("Assumed", "Speculative", "Unknown")


def check_labels(text):
    """Return problems as strings prefixed ERROR (dishonest labelling) or WARN (unlabelled item)."""
    problems = []
    section_has_source = False
    skip_section = False
    for n, line in enumerate(text.splitlines(), 1):
        if _HEAD_RE.match(line):
            section_has_source = False
            skip_section = bool(re.search(r"change\s*-?\s*log", line, re.I))
            continue
        if skip_section:
            continue
        m = _ITEM_RE.match(line)
        if not m:
            # a sourced Observed in a prose line also names the source for the section
            if "Observed" in line and _SOURCE_RE.search(line):
                section_has_source = True
            continue
        body = m.group(1).strip()
        if not body or body.rstrip("*_ ").endswith("?"):
            continue  # open questions are not claims
        labels = _LABEL_RE.findall(body[:160])
        if not labels:
            problems.append("WARN line %d: no epistemic label: %s" % (n, body[:70]))
            continue
        first = labels[0]
        if first == "Observed":
            if _SOURCE_RE.search(body):
                section_has_source = True
            elif not section_has_source:
                problems.append("ERROR line %d: Observed without a named source: %s" % (n, body[:70]))
        if first in _WEAK and _RESULT_VERBS.search(body):
            problems.append("ERROR line %d: %s item worded as a result (%s)" % (n, first, _RESULT_VERBS.search(body).group(0)))
    return problems


def errors(problems):
    return [p for p in problems if p.startswith("ERROR")]


def _selftest():
    ok = True

    def check(cond, desc):
        nonlocal ok
        print(("PASS " if cond else "FAIL ") + desc)
        ok = ok and bool(cond)

    good = """## Trial 2026-10-10
Some prose that is not checked.
- *(Observed: `experiments/effort_relief_trial.py`, seed 20261010)* a plain cache was wrong 174 of 400 times.
- *(Observed)* certificate reuse was safe on this workload.
- *(Inferred)* reuse saves most computes when data changes slowly.
- *(Speculative)* a network of PCs might share certificates.
| table | rows | are skipped |
"""
    check(check_labels(good) == [], "a properly labelled section passes (sourceless Observed covered by earlier sourced one)")

    check(any("no epistemic label" in p for p in check_labels(good + "- the cache is fast.\n")), "an unlabelled item is CAUGHT")

    orphan = "## New section\n- *(Observed)* the chain verifies in 2 ms.\n"
    check(any("without a named source" in p for p in check_labels(good + orphan)),
          "Observed with no source in a NEW section is caught (sources do not leak across headings)")
    check(check_labels("## S\n- *(Observed: commit 75cfe46)* x\n1. Observed in tool output: 3 of 3 green\n") == [],
          "commit hash and 'tool output' count as named sources; numbered items checked too")

    hyp = "## H\n- *(Speculative)* this proves the reuse layer is safe.\n"
    check(any("worded as a result" in p for p in check_labels(hyp)), "a Speculative item worded as a proof is caught")
    check(check_labels("## H\n- *(Assumed)* data changes slowly on daily bars.\n") == [], "an honest Assumed item passes")

    prose_src = "## T\n*(Observed: experiments/trial.py, seed 7)* results:\n- *(Observed)* 174 of 400 wrong.\n"
    check(check_labels(prose_src) == [], "a sourced Observed in a prose line covers the section's bare Observed items")
    check(check_labels("## Open\n- What should we measure?\n## CHANGE LOG\n- 2026-10-10 - created\n") == [],
          "open questions and CHANGE LOG entries are not treated as claims")
    return ok


def main(argv):
    if not argv or argv[0] == "--selftest":
        return 0 if _selftest() else 1
    with open(argv[0], encoding="utf-8", errors="replace") as f:
        probs = check_labels(f.read())
    for p in probs:
        print(p)
    errs = errors(probs)
    print("%d error(s), %d warning(s)" % (len(errs), len(probs) - len(errs)))
    return 1 if errs or ("--strict" in argv and probs) else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
