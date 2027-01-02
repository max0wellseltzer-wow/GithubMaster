"""Check a shortened copy of a memory file or note against the original: numbers, "not", "only", "unless", code, paths
and links still stand where they stood, and the original holds no credential before it is sent to a model.

    python -S -B .claude/hooks/rewrite_facts.py BEFORE AFTER     after a rewrite: exit 1 names each lost fact
    python -S -B .claude/hooks/rewrite_facts.py --git FILE       BEFORE is FILE as committed at HEAD
    python -S -B .claude/hooks/rewrite_facts.py --send FILE      before a rewrite: exit 1 if FILE holds a credential
    python rewrite_facts.py --selftest

Run it after any tool or model has shortened a file (caveman-compress, a summary, a hand edit). It reads no model and
changes nothing. A number or a guard word must turn up in the sentence of AFTER that shares most words with its own (or
that sentence's neighbours), so a fact kept elsewhere in the file does not cover one cut here. It counts words, not
meaning: a rewording with none of the old words is reported as lost, and "A before B" turned round is not seen.

Bred from secrets.write (its key kinds, imported) and the validator of caveman-compress (JuliusBrussee/caveman,
Apache-2.0: what a rewrite must keep), which lets a number or a "not" vanish. Standard library only.
"""

from __future__ import annotations

import re
import subprocess
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
if not (HERE / "secrets_write.py").is_file():                        # in GithubMaster: the guard's own folder
    for top in (p for p in HERE.parents if p.name == "loadout"):
        sys.path += [str(top / "guards" / "secrets" / "secrets.write"), str(top / "kits")]
        break
sys.path.insert(0, str(HERE))
from secrets_write import kind  # noqa: E402

GUARDS = {"not": r"\b(?:not|no|never|none|nothing|nor|without|cannot)\b|n't\b",
          "only": r"\bonly\b", "unless": r"\b(?:unless|except)\b"}
WORDS = dict(zip("two three four five six seven eight nine ten eleven twelve".split(), map(str, range(2, 13))))
STOP = set("that this with from have will would they them then than when what which where your into also each".split())
NUMBER = re.compile(r"(?<![A-Za-z_\d])\d+(?:[.,]\d+)*")
EXACT = re.compile(r"`[^`\n]+`|https?://[^\s)`\]>\"]*[^\s)`\]>\".,;:]|(?<![\w/])[\w.-]*(?:/[\w.-]+)+\.\w+")


def units(text: str) -> list[tuple[int, str, set, Counter, Counter]]:
    """One row per sentence outside code blocks: line, text, its content words' stems, its numbers and guard words, each counted."""
    rows, fenced = [], False
    for number, line in enumerate(text.splitlines(), 1):
        if line.lstrip().startswith(("```", "~~~")):
            fenced = not fenced
            continue
        if fenced:
            continue
        line = re.sub(r"^\s*(?:\d+[.)]|[-*+>#]+)\s+", "", line)      # a list number orders, it states nothing
        for part in re.split(r"(?<=[.!?;])\s+", line):
            low = part.lower().replace("\u2019", "'")
            stems = {word[:5] for word in re.findall(r"[a-z_]{3,}", low) if word not in STOP}
            stated = Counter(n.replace(",", "") for n in NUMBER.findall(low))
            stated.update(WORDS[word] for word in re.findall(r"[a-z]+", low) if word in WORDS)
            guards = Counter({name: len(re.findall(pattern, low)) for name, pattern in GUARDS.items()})
            guards = +guards                                          # keep only the kinds that are there
            if stems or stated or guards:
                rows.append((number, part.strip(), stems, stated, guards))
    return rows


def exact(text: str) -> dict[str, list[int]]:
    """What must survive letter for letter: code-block lines, code spans, links, paths; each with the lines it is on."""
    found, fenced = {}, False
    for number, line in enumerate(text.splitlines(), 1):
        if line.lstrip().startswith(("```", "~~~")):
            fenced = not fenced
            continue
        for item in ([line.strip()] if fenced else (span.strip("`") for span in EXACT.findall(line))):
            if item:
                found.setdefault(" ".join(item.split()), []).append(number)
    return found


def matches(stems: set, rows: list, place: float) -> list:
    """The row of `rows` that shares most words, and a neighbour of it that holds two more of them (a split sentence).
    Of equal rows, the one nearest the same `place` in the file (0 to 1): logs and tables repeat their words.
    A sentence of bare figures has no words to follow: any row will do."""
    if not stems:
        return rows
    shared = [len(stems & row[2]) for row in rows]
    if not any(shared):
        return []
    top = max(range(len(rows)), key=lambda i: (shared[i], -abs(i - place * len(rows))))
    rest = stems - rows[top][2]
    return [rows[top]] + [rows[i] for i in (top - 1, top + 1) if 0 <= i < len(rows) and len(rest & rows[i][2]) >= 2]


def lost(before: str, after: str) -> list[str]:
    """One line per fact of `before` that `after` no longer holds."""
    old, new, said = units(before), units(after), []
    for index, (number, part, stems, stated, guards) in enumerate(old):
        if not stated and not guards:
            continue
        near = matches(stems, new, index / len(old))
        gone = sorted((stated - sum((row[3] for row in near), Counter())).elements())
        gone += [f'"{g}"' for g in sorted(guards - sum((row[4] for row in near), Counter()))]
        if gone:
            said.append(f"line {number}: {', '.join(gone)} lost from: {part[:90]}")
    kept = exact(after)
    for item, on in exact(before).items():
        left = len(kept.get(item, ()))
        if left < len(on):
            said.append(f"line {on[0]}: `{item[:80]}` was there {len(on)} times, now {left}")
    return said


def read(path: str) -> str:
    return Path(path).read_text(encoding="utf-8-sig", errors="replace")


def committed(path: str) -> str:
    file = Path(path).resolve()
    got = subprocess.run(["git", "-C", str(file.parent), "show", f"HEAD:./{file.name}"], capture_output=True)
    if got.returncode:
        raise OSError(f"{path} is not committed at HEAD")
    return got.stdout.decode("utf-8-sig", "replace")


def main(argv: list[str]) -> int:
    try:
        if len(argv) == 2 and argv[0] == "--send":
            found = kind(read(argv[1]))
            print(f"rewrite.facts: {argv[1]} holds a secret ({found}); do not send it to a model" if found
                  else f"rewrite.facts: no credential seen in {argv[1]}")
            return 1 if found else 0
        if len(argv) != 2:
            print(__doc__)
            return 2
        before, after = (committed(argv[1]), read(argv[1])) if argv[0] == "--git" else (read(argv[0]), read(argv[1]))
    except OSError as why:
        print(f"rewrite.facts: {why}")
        return 2
    said = lost(before, after)
    print("\n".join(said[:20]))
    print(f"rewrite.facts: {len(said)} facts lost" if said else
          f"rewrite.facts: nothing lost ({len(before)} -> {len(after)} characters)")
    return 1 if said else 0


def selftest() -> int:
    import tempfile
    old = ("# Backups\n\nDo not delete the backup for 30 days. Only the owner runs `db drop`.\n"
           "Retry three times unless the host is down.\nSee docs/run/restore.md and https://example.com/a.\n"
           "The cache holds 4,096 entries.\nThe queue holds 12 jobs.\n```\nmake restore --from=latest\n```\n")
    good = ("# Backups\n\nNever delete backup for 30 days. Only owner runs `db drop`.\nRetry 3 times unless host down.\n"
            "See docs/run/restore.md, https://example.com/a.\nCache holds 4096 entries.\nQueue: 12 jobs.\n"
            "```\nmake restore --from=latest\n```\n")
    bad = [f"a faithful rewrite was reported: {lost(old, good)}"] * bool(lost(old, good))
    for name, a, b in (("a dropped not", "Never delete", "Delete"), ("a dropped number", " for 30 days", ""),
                       ("a changed number", "4096", "409"), ("a dropped only", "Only owner", "Owner"),
                       ("a dropped unless", " unless host down", ""), ("a changed command", "=latest", "=last"),
                       ("a dropped path", "docs/run/restore.md, ", ""), ("a dropped line", "Queue: 12 jobs.\n", ""),
                       ("a number kept only on another line", "Queue: 12 jobs.", "Queue: jobs, 12.5 mean.")):
        bad += [f"{name} was not seen"] * (not lost(old, good.replace(a, b)))
    bad += ["a dropped one-letter span went unseen"] * (not lost("Pass `a` to it.", "Pass it a value."))
    bad += ["one of two uses of a command went unseen"] * (not lost("Run `make x`. Then `make x`.", "Run `make x`. Then again."))
    with tempfile.TemporaryDirectory() as tmp:
        one, two = Path(tmp) / "a.md", Path(tmp) / "b.md"
        one.write_text(old, encoding="utf-8")
        two.write_text(good, encoding="utf-8")
        bad += ["a faithful pair did not exit 0"] * (main([str(one), str(two)]) != 0)
        two.write_text("# Backups\n", encoding="utf-8")
        bad += ["a gutted file did not exit 1"] * (main([str(one), str(two)]) != 1)
        bad += ["a clean file was refused"] * (main(["--send", str(one)]) != 0)
        one.write_text("db = postgres://admin:" + "Zq8vLm2rTx@db.internal/prod\n", encoding="utf-8")
        bad += ["a password in a URL was let go to a model"] * (main(["--send", str(one)]) != 1)
        bad += ["a missing file did not exit 2"] * (main([str(one), str(Path(tmp) / "none.md")]) != 2)
    for item in bad:
        print("  " + item)
    print("REWRITE FACTS FAILED" if bad else "REWRITE FACTS OK")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:] == ["--selftest"]:
        sys.exit(selftest())
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.exit(main(sys.argv[1:]))
