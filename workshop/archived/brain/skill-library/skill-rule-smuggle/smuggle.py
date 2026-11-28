"""smuggle - flag standing rules slipped into a SKILL.md (or any .md) edit.

Max's rule (2026-10-26): never add or change a rule in any .md file without asking him first. A skill body is the
easy place to break it: "Always run X first", "Never commit without Y", "You must ask Z" reads as a how-to but
binds every session that loads the skill. This compares old and new text and lists each ADDED or CHANGED line that
states a standing rule (always / never / must / do not / don't / required / mandatory / forbidden / from now on /
every time / under no circumstances), with its line number.

  RULE       an added or changed line that states a standing rule      -> ask Max before saving (exit 1)
  STEP       an imperative inside a numbered Procedure step ("1. Run ...") - a how-to, not flagged
  QUOTED     the rule word sits inside quotes or backticks (an example, not a rule) - not flagged
  CLEAN      no added rule lines                                        (exit 0)

    python smuggle.py OLD.md NEW.md
    python smuggle.py --git [REPO] [--rev HEAD]      # every changed *.md in the working tree vs REV
    python smuggle.py --stdin-diff < unified.diff    # a diff from anywhere (git diff, a PR)
    python smuggle.py --selftest
Stdlib only. Reads only.
"""
from __future__ import annotations

import difflib
import re
import subprocess
import sys
import tempfile
from pathlib import Path

RULE = re.compile(r"\b(always|never|must(?:n't| not)?|do not|don't|required|mandatory|forbidden|from now on|"
                  r"every time|under no circumstances|is not allowed|are not allowed|only ever)\b", re.I)
QUOTES = re.compile(r"`[^`]*`|\"[^\"]*\"|“[^”]*”|'[^']{3,}'")
STEPLINE = re.compile(r"^\s*\d+\.\s")


LABEL = re.compile(r"\b(?:never|always|must)[-_]\w+|\b\w+[-_](?:never|always)\b", re.I)  # labels: NEVER-USED, never-used
# a rule word that opens a sentence, clause or bullet ("Never commit", "- Always run", "; never suggest",
# "You must"); a descriptive one mid-clause ("is never opened", "and never blocks") is how a script behaves
OPENER = re.compile(r"(?:^|[.;:!?]\s+|^\s*(?:[-*>]|#+)\s+|—\s*|\s-\s(?=\w+\s+\w))(?:(?:you|we|sessions?|claude|agents?|i)"
                    r"\s+(?:should\s+|will\s+)?)?" + RULE.pattern, re.I)
MUSTLIKE = re.compile(r"\b(must(?:n't| not)?|from now on|under no circumstances|is not allowed|are not allowed)\b",
                      re.I)


MENTION = re.compile(r"(?:\b[\w' ]{1,12}\s/\s)+[\w' ]{1,12}")  # "always / never / must" names the words


def classify(line: str) -> str:
    bare = MENTION.sub("", LABEL.sub("", QUOTES.sub("", line)))
    if not RULE.search(line):
        return ""
    if not RULE.search(bare):
        return "QUOTED"
    if not (OPENER.search(bare) or MUSTLIKE.search(bare)):
        return "DESCR"
    if STEPLINE.match(line) and not re.search(r"\b(always|never|every time|from now on)\b", bare, re.I):
        return "STEP"
    return "RULE"


def added(old: str, new: str) -> list:
    """(new line number, text) for every line that is new or changed."""
    out = []
    sm = difflib.SequenceMatcher(None, old.splitlines(), new.splitlines(), autojunk=False)
    nl = new.splitlines()
    for tag, _, _, j1, j2 in sm.get_opcodes():
        if tag in ("insert", "replace"):
            out += [(j + 1, nl[j]) for j in range(j1, j2)]
    return out


def from_diff(diff: str) -> dict:
    """{file: [(line, text)]} for '+' lines of a unified diff."""
    out, f, ln = {}, "?", 0
    for raw in diff.splitlines():
        if raw.startswith("+++ "):
            f = raw[4:].removeprefix("b/").strip()
        elif raw.startswith("@@"):
            m = re.search(r"\+(\d+)", raw)
            ln = int(m.group(1)) if m else 0
        elif raw.startswith("+") and not raw.startswith("+++"):
            out.setdefault(f, []).append((ln, raw[1:]))
            ln += 1
        elif not raw.startswith("-"):
            ln += 1
    return out


def report(name: str, lines: list) -> int:
    hits = [(ln, t, k) for ln, t in lines if (k := classify(t))]
    rules = [h for h in hits if h[2] == "RULE"]
    for ln, t, k in hits:
        if k == "RULE" or "-v" in sys.argv:
            print(f"{k:<6} {name}:{ln}  {t.strip()[:150]}")
    return len(rules)


def _selftest() -> bool:
    ok = {}
    ok["'Always run X' is a rule"] = classify("Always run the probe before a commit.") == "RULE"
    ok["'You must ask' is a rule"] = classify("- You must ask Max before deleting.") == "RULE"
    ok["'from now on' is a rule"] = classify("From now on, skip tests for docs.") == "RULE"
    ok["quoted example is not"] = classify('Flags lines like "Always run X" in a diff.') == "QUOTED"
    ok["backticked example is not"] = classify("Matches `never`, `must` and `always`.") == "QUOTED"
    ok["numbered how-to step is not"] = classify("2. Do not pass --save on a dry run.") == "STEP"
    ok["numbered step with 'always' still is"] = classify("3. Always push to main.") == "RULE"
    ok["plain prose clean"] = classify("Reads transcripts and prints a table.") == ""
    ok["verdict label is not a rule"] = classify("idle server -> NEVER-USED, tool-name match") != "RULE"
    ok["a slash word list is a mention"] = classify("lines that say always / never / must / do not") != "RULE"
    ok["lowercase label is not a rule"] = classify("python pulse.py skills  # never-used sorted") != "RULE"
    ok["how the script behaves is not a rule"] = classify("names with .env are never opened.") == "DESCR"
    ok["clause-opening 'never' is"] = classify("- MT5: PROTECTED. List only; never suggest closing.") == "RULE"
    old = "# s\n## Procedure\n1. Run it.\n"
    new = "# s\n## Procedure\n1. Run it.\nNever commit without a green check.\n"
    ok["only added lines judged"] = [ln for ln, _ in added(old, new)] == [4]
    ok["old rules not re-flagged"] = added(new, new) == []
    diff = "+++ b/x/SKILL.md\n@@ -1,2 +1,3 @@\n a\n+Always ask first.\n b\n"
    ok["unified diff parsed with line numbers"] = from_diff(diff) == {"x/SKILL.md": [(2, "Always ask first.")]}
    with tempfile.TemporaryDirectory() as td:
        a, b = Path(td) / "a.md", Path(td) / "b.md"
        a.write_text(old, encoding="utf-8")
        b.write_text(new, encoding="utf-8")
        ok["file pair -> 1 rule"] = report("b.md", added(a.read_text(encoding="utf-8"), b.read_text(encoding="utf-8"))) == 1
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    return all(ok.values())


def main(argv: list) -> int:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    if not argv or "--selftest" in argv:
        return 0 if _selftest() else 1
    n = 0
    if "--stdin-diff" in argv:
        for f, lines in from_diff(sys.stdin.read()).items():
            if f.lower().endswith(".md"):
                n += report(f, lines)
    elif "--git" in argv:
        i = argv.index("--git")
        repo = argv[i + 1] if i + 1 < len(argv) and not argv[i + 1].startswith("--") else "."
        rev = argv[argv.index("--rev") + 1] if "--rev" in argv else "HEAD"
        d = subprocess.run(["git", "-C", repo, "diff", "--unified=0", rev, "--", "*.md"], capture_output=True,
                           text=True, encoding="utf-8", errors="replace").stdout
        for f, lines in from_diff(d).items():
            n += report(f, lines)
    else:
        files = [a for a in argv if not a.startswith("-")]
        if len(files) != 2:
            print(__doc__)
            return 2
        old = Path(files[0]).read_text(encoding="utf-8") if Path(files[0]).exists() else ""
        n = report(files[1], added(old, Path(files[1]).read_text(encoding="utf-8")))
    print(f"{n} standing rule line(s) added" + (": ask Max before saving them (his rule, 2026-10-26)" if n else ": CLEAN"))
    return 1 if n else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
