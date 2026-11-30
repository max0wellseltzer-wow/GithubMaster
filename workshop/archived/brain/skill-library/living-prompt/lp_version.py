"""Versioned edits to a living-prompt file (the templates/living_prompt.md layout), append-only by construction.

A living prompt's text is revised by bumping `## Prompt (current version: vN)` to vN+1, replacing the
prompt body, and appending `- vN+1 <date>: <diff>. reason: <reason>` to `## Versions` - a revision with no
reason or no diff line is refused. Run-log rows are appended to the `## Run log` table. `check_append_only`
compares an old and a new copy of the file and reports any append-only section (Versions, Run log, Seals)
whose earlier lines were edited or removed, so a hand edit that rewrote history is caught. Max's edits
section is read back with `max_edits` so the step boundary can obey it.

Usage:
    from lp_version import current_version, revise, append_run, check_append_only, max_edits
    text = open("LP-007_slug.md", encoding="utf-8").read()
    new = revise(text, "new prompt text", diff="ANSWER narrowed to US stocks", reason="question ill-posed",
                 date="2026-10-15")
    new = append_run(new, ["2026-10-15 14:02", "3", "screen run", "receipt r12", "TRUSTED"])
    assert check_append_only(text, new) == []
    python lp_version.py --selftest
"""
import re
import sys

APPEND_ONLY = ("Versions", "Run log", "Seals")
PROMPT_HDR = re.compile(r"^## Prompt \(current version: v(\d+)\)\s*$")


def _sections(text):
    """List of [header_line_or_None, [body lines]] in order."""
    out = [[None, []]]
    for line in text.splitlines():
        if line.startswith("## "):
            out.append([line, []])
        else:
            out[-1][1].append(line)
    return out


def _join(secs):
    lines = []
    for hdr, body in secs:
        if hdr is not None:
            lines.append(hdr)
        lines.extend(body)
    return "\n".join(lines) + "\n"


def _find(secs, name):
    for s in secs:
        if s[0] is not None and (s[0][3:].strip() == name or s[0][3:].startswith(name + " ")):
            return s
    raise ValueError("section '## %s' not found" % name)


def current_version(text):
    for line in text.splitlines():
        m = PROMPT_HDR.match(line)
        if m:
            return int(m.group(1))
    raise ValueError("no '## Prompt (current version: vN)' header")


def max_edits(text):
    """Non-comment, non-empty lines under '## Max's edits'."""
    body = _find(_sections(text), "Max's edits")[1]
    return [ln for ln in body if ln.strip() and not ln.strip().startswith("<!--")]


def revise(text, new_prompt, diff, reason, date):
    if not str(diff).strip():
        raise ValueError("a revision needs its one-line diff")
    if not str(reason).strip():
        raise ValueError("a revision needs its reason")
    n = current_version(text) + 1
    secs = _sections(text)
    for s in secs:
        if s[0] is not None and PROMPT_HDR.match(s[0]):
            s[0] = "## Prompt (current version: v%d)" % n
            s[1] = [new_prompt.rstrip("\n"), ""]
    ver = _find(secs, "Versions")
    body = ver[1]
    while body and not body[-1].strip():
        body.pop()
    body.append("- v%d %s: %s. reason: %s" % (n, date, diff.strip().rstrip("."), reason.strip()))
    body.append("")
    return _join(secs)


def append_run(text, cells):
    secs = _sections(text)
    log = _find(secs, "Run log")
    body = log[1]
    while body and not body[-1].strip():
        body.pop()
    body.append("| " + " | ".join(str(c).replace("|", "/") for c in cells) + " |")
    body.append("")
    return _join(secs)


def check_append_only(old_text, new_text):
    problems = []
    old_secs, new_secs = _sections(old_text), _sections(new_text)
    for name in APPEND_ONLY:
        try:
            old_body = [ln for ln in _find(old_secs, name)[1] if ln.strip()]
        except ValueError:
            continue
        try:
            new_body = [ln for ln in _find(new_secs, name)[1] if ln.strip()]
        except ValueError:
            problems.append("section %s was removed" % name)
            continue
        if new_body[:len(old_body)] != old_body:
            problems.append("section %s: earlier lines were edited or removed" % name)
    try:
        if current_version(new_text) < current_version(old_text):
            problems.append("prompt version went backwards")
    except ValueError as e:
        problems.append(str(e))
    return problems


SAMPLE = """# LP-001: sample

status: ACTIVE

## Max's edits (read first at every step; they win over everything below)
<!-- Write anything here -->
only US stocks

## Prompt (current version: v1)
find the top movers

## Versions (append-only)
- v1 2026-10-14: born. first cut

## Run log (append-only)
| when (UTC) | step | what ran | receipt | verdict |
|---|---|---|---|---|

## Seals (append-only)
"""


def _selftest():
    results = []

    def check(desc, ok):
        results.append(ok)
        print(("PASS " if ok else "FAIL ") + desc)

    check("reads current version v1", current_version(SAMPLE) == 1)
    check("reads Max's edits, skipping the comment", max_edits(SAMPLE) == ["only US stocks"])
    v2 = revise(SAMPLE, "find the top US movers", "added US filter", "Max's edit", "2026-10-15")
    check("revise bumps to v2 and replaces the prompt body",
          current_version(v2) == 2 and "find the top US movers" in v2 and "find the top movers\n" not in v2)
    check("revise appends a version row with diff and reason",
          "- v2 2026-10-15: added US filter. reason: Max's edit" in v2)
    check("revision is append-only against the old file", check_append_only(SAMPLE, v2) == [])
    try:
        revise(SAMPLE, "x", "changed", "  ", "2026-10-15")
        check("revision without a reason is refused", False)
    except ValueError:
        check("revision without a reason is refused", True)
    r = append_run(v2, ["2026-10-15 14:02", "3", "screen", "r12", "TRUSTED"])
    check("run row lands in the Run log table",
          "| 2026-10-15 14:02 | 3 | screen | r12 | TRUSTED |" in r and check_append_only(v2, r) == [])
    tampered = r.replace("- v1 2026-10-14: born. first cut", "- v1 2026-10-14: born. better cut")
    check("a rewritten old version line is caught", any("Versions" in p for p in check_append_only(r, tampered)))
    return all(results)


def main(argv):
    if not argv or argv[0] == "--selftest":
        return 0 if _selftest() else 1
    if argv[0] == "--check" and len(argv) == 3:
        with open(argv[1], encoding="utf-8") as a, open(argv[2], encoding="utf-8") as b:
            probs = check_append_only(a.read(), b.read())
        print("\n".join(probs) or "OK: append-only sections intact")
        return 1 if probs else 0
    print(__doc__)
    return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
