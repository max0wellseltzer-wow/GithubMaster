"""Check DECISIONS.md rows that record Max's words against the prompts they cite. Reads, writes nothing.

    python check_max_rows.py --repo <repo> --rows D78,D156        (or --since 150)
    python check_max_rows.py --selftest     (hermetic: synthetic DECISIONS.md + MAX_PROMPTS in a temp dir)

For every row that attributes something to Max:
  NO_QUOTE             no "quoted" words: a ruling is recorded in his words, not a paraphrase
  NO_SOURCE            no MAX_PROMPTS_<date>.md + P<n> citation to check the quote against
  QUOTE_NOT_IN_SOURCE  the quote is not in the cited prompt(s): a paraphrase posing as a quote
  QUESTION_NEARBY      the quoted words sit in, or right after, a sentence ending in "?" - was it a ruling or a
                       question? (D78 recorded "they may hold clues" as "no branch is deleted"; the sentence before
                       was "why would I want to delete old branches?" - D153 had to correct it)
A row whose text says OPEN or QUESTION is exempt from QUESTION_NEARBY: it already records the doubt.
NO_QUOTE and NO_SOURCE are notes (rows older than the MAX_PROMPTS files cite Max differently) unless --strict, which
is how a NEW row is checked before it lands. Exit 1 on a QUESTION_NEARBY or QUOTE_NOT_IN_SOURCE (or any finding with
--strict), 0 otherwise, 2 on bad usage.
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

ROW = re.compile(r"^\| D(\d+) \|(.*)$", re.MULTILINE)
QUOTED = re.compile(r"[\"\u201c]([^\"\u201d]{3,}?)[\"\u201d]")
PROMPTS_FILE = re.compile(r"MAX_PROMPTS_(\d{4}-\d{2}-\d{2})\.md")
PROMPT_NO = re.compile(r"\bP(\d+)(?:\s*-\s*P?(\d+))?\b")
# a row CLAIMS Max's word (a mention like "until Max answers" or "Max's broker" does not)
MAX_CLAIM = re.compile(r"Max's (answers?|words|choice|decision|ruling|reply)|\bMax\b[^|.;]{0,20}\b(said|says|chose|decided|"
                       r"answered|confirmed|ruled|asked|wrote)\b|\(Max,? \d{4}-\d{2}-\d{2}|\bMax,? \d{4}-\d{2}-\d{2}\b")
SPEAKER = re.compile(r"\bMax\b[^\"“|]{0,60}$")    # a quote counts as Max's if "Max" precedes it closely
DOUBT = re.compile(r"\bOPEN\b|\bQUESTION\b")
SENTENCE = re.compile(r"(?<=[.?!])\s+|\n+")


def norm(s: str) -> str:
    return re.sub(r"\s+", " ", s.replace("\u2019", "'")).strip().lower()


def prompt_texts(repo: Path, row: str) -> list[str] | None:
    """The cited prompts' text, from '### P<n>' sections of the cited MAX_PROMPTS file(s); None if nothing cited."""
    files = PROMPTS_FILE.findall(row)
    nums = [(int(a), int(b or a)) for a, b in PROMPT_NO.findall(row)]
    if not files or not nums:
        return None
    out = []
    for date in files:
        f = repo / f"MAX_PROMPTS_{date}.md"
        if not f.is_file():
            continue
        for sec in re.split(r"^(?=#{2,3} P\d)", f.read_text(encoding="utf-8"), flags=re.MULTILINE):
            m = re.match(r"#{2,3} P(\d+)(?:-P?(\d+))?", sec)
            if m and any(lo <= int(m.group(1)) <= hi or (m.group(2) and lo <= int(m.group(2)) <= hi)
                         for lo, hi in nums):
                out.append(sec)
    return out


def question_nearby(quote: str, text: str) -> bool:
    sentences = [norm(s) for s in SENTENCE.split(text) if s.strip()]
    q = norm(quote)
    for i, s in enumerate(sentences):
        if q in s or (len(q) > 12 and q[:12] in s):
            return s.endswith("?") or (i > 0 and sentences[i - 1].endswith("?"))
    return False


def check_row(num: int, row: str, repo: Path) -> list[str]:
    claim = MAX_CLAIM.search(row)
    first_cell = row.split("|", 1)[0]          # the decision text; a claim there makes its quotes Max's
    quotes = [m.group(1) for m in QUOTED.finditer(row)
              if (claim and claim.start() < len(first_cell) and m.start() < len(first_cell))
              or SPEAKER.search(row[max(0, m.start() - 80):m.start()])]
    if not claim and not quotes:
        return []
    found = []
    if not quotes:
        found.append(f"D{num} NO_QUOTE")
    texts = prompt_texts(repo, row)
    if texts is None:
        found.append(f"D{num} NO_SOURCE")
        return found
    joined = norm("\n".join(texts))
    for q in quotes:
        if norm(q) not in joined:
            found.append(f"D{num} QUOTE_NOT_IN_SOURCE: \"{q[:60]}\"")
        elif not DOUBT.search(row) and any(question_nearby(q, t) for t in texts):
            found.append(f"D{num} QUESTION_NEARBY: \"{q[:60]}\" - confirm with Max it was a ruling, else record OPEN")
    return found


def _selftest() -> bool:
    """Hermetic: a synthetic DECISIONS.md and MAX_PROMPTS file in a temp dir. Prints PASS/FAIL per check."""
    import io
    import shutil
    import tempfile
    from contextlib import redirect_stdout

    prompts = ("# prompts\n\n### P3\nwhy would I want to delete old branches? they may hold clues.\n\n"
               "### P4\nUse the new folder. keep the archive tags always.\n")
    src = "(MAX_PROMPTS_2026-10-12.md P3)"
    rows = {
        1: f'Max said "they may hold clues" {src} |',                          # question right before -> flag
        2: 'Max said "keep the archive tags always" (MAX_PROMPTS_2026-10-12.md P4) |',  # clean ruling
        3: f'Max said "no branch is ever deleted" {src} |',                    # paraphrase posing as a quote
        4: f'OPEN: Max said "they may hold clues" {src} |',                     # doubt already recorded
        5: 'Max decided to keep them |',                                         # no quote, no source
        6: 'the cache uses Max\'s broker account |',                             # a mention, not a claim
    }
    ok: dict[str, bool] = {}
    tmp = Path(tempfile.mkdtemp(prefix="check_max_rows_selftest_"))
    try:
        (tmp / "MAX_PROMPTS_2026-10-12.md").write_text(prompts, encoding="utf-8")
        (tmp / "DECISIONS.md").write_text(
            "# Decisions\n\n" + "\n".join(f"| D{n} | {body}" for n, body in rows.items()) + "\n", encoding="utf-8")
        f = {n: check_row(n, " " + body, tmp) for n, body in rows.items()}
        ok["planted: a quote right after a question -> QUESTION_NEARBY"] = any("QUESTION_NEARBY" in x for x in f[1])
        ok["a quote found in a non-question prompt is clean"] = f[2] == []
        ok["planted: a paraphrase posing as a quote -> QUOTE_NOT_IN_SOURCE"] = any(
            "QUOTE_NOT_IN_SOURCE" in x for x in f[3])
        ok["a row that already says OPEN is exempt"] = f[4] == []
        ok["no quote and no source are both noted"] = (any("NO_QUOTE" in x for x in f[5])
                                                       and any("NO_SOURCE" in x for x in f[5]))
        ok["a mere mention of Max is not a claim"] = f[6] == []
        with redirect_stdout(io.StringIO()):
            c_clean = main(["--repo", str(tmp), "--rows", "D2,D6"])
            c_hard = main(["--repo", str(tmp), "--since", "1"])
            c_soft = main(["--repo", str(tmp), "--rows", "D5"])
            c_strict = main(["--repo", str(tmp), "--rows", "D5", "--strict"])
            c_usage = main(["--repo", str(tmp)])
        ok["exit codes: clean 0, hard 1, notes 0, --strict notes 1, usage 2"] = (
            (c_clean, c_hard, c_soft, c_strict, c_usage) == (0, 1, 0, 1, 2))
    except Exception as e:  # a crash is a FAIL line, not a traceback
        ok[f"temp-dir checks ran ({type(e).__name__}: {e})"] = False
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    for name, passed in ok.items():
        print(f"{'PASS' if passed else 'FAIL'} {name}")
    return all(ok.values())


def main(argv: list[str]) -> int:
    if argv and argv[0] == "--selftest":
        return 0 if _selftest() else 1
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--repo", default=".")
    ap.add_argument("--rows", help="comma-separated, e.g. D78,D156")
    ap.add_argument("--since", type=int, help="every row numbered at least this")
    ap.add_argument("--strict", action="store_true", help="NO_QUOTE / NO_SOURCE also fail (use on NEW rows)")
    a = ap.parse_args(argv)
    if not a.rows and a.since is None:
        ap.print_usage()
        return 2
    repo = Path(a.repo)
    wanted = {int(x.strip().lstrip("D")) for x in a.rows.split(",")} if a.rows else None
    rows = [(int(n), body) for n, body in ROW.findall((repo / "DECISIONS.md").read_text(encoding="utf-8"))
            if (wanted is None and int(n) >= a.since) or (wanted is not None and int(n) in wanted)]
    findings = [f for n, body in rows for f in check_row(n, body, repo)]
    for f in findings:
        print(f)
    print(f"SUMMARY: {len(rows)} row(s) read, {len(findings)} finding(s)")
    hard = [f for f in findings if a.strict or not f.split()[1].startswith(("NO_QUOTE", "NO_SOURCE"))]
    return 1 if hard else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
