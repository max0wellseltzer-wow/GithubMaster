"""brief_check.py FILE|-: counts a handoff and fails it over 600 tokens, or without the words that read right.

    python -S -B brief_check.py handoff.md       prints "<n> tokens: ok|FAIL (why)", exit 1 on FAIL
    python -S -B brief_check.py handoff.md --files [--cap N]   bytes of the files it names; which to drop, largest first, to fit N
    python -S -B brief_check.py --selftest

Core only: front end over packet.handbrief, which writes the packet in the handbrief's shape (its 1,470-byte allowance
is 600 tokens at 2.45 bytes a token); this is the checker that holds any handoff to that. Tokens are bytes / 2.45, not
the real counter. A handoff that names commits or a finished item must say "closed" and "never" (Max's fresh-reader
test: 14 of 14 against 12 of 14).
Carries drop-largest-until-cap from handoff.size (folded 2026-12-18): `--files [--cap N]` sums the bytes of the files the
handoff names (default cap 6000), lists which to drop, largest first, until the rest fits, and exits 1 when over.
"""

import re
import sys

LIMIT, BYTES_PER_TOKEN = 600, 2.45


def tokens(text: str) -> int:
    return round(len(text.encode("utf-8")) / BYTES_PER_TOKEN)


def check(text: str) -> tuple[bool, str]:
    n, why = tokens(text), []
    if n > LIMIT:
        why.append(f"over {LIMIT}")
    done = re.search(r"\b[0-9a-f]{7,40}\b|\bdone\b|\bfinished\b|\bfixed\b", text.lower())
    for word in ("closed", "never"):
        if done and word not in text.lower():
            why.append(f'no "{word}"')
    return not why, f"{n} tokens: " + ("ok" if not why else "FAIL (" + ", ".join(why) + ")")


NAMED = re.compile(r"(?<![\w/.-])((?:[\w.-]+/)*[\w.-]+\.(?:py|md|json|jsonl|txt|toml|yml|yaml|sh|js|ts|fzm|cfg|ini))(?![\w/-])")


def sized_files(handoff) -> dict:
    """The files a handoff names that exist beside it, with their bytes (from handoff.size)."""
    from pathlib import Path
    handoff = Path(handoff)
    names = sorted(set(NAMED.findall(handoff.read_text(encoding="utf-8", errors="replace"))))
    return {n: (handoff.resolve().parent / n).stat().st_size for n in names if (handoff.resolve().parent / n).is_file()}


def drop_order(sizes: dict, cap: int) -> tuple:
    """(total bytes, files to drop, largest first, until what is left is within cap)."""
    total, left, dropped = sum(sizes.values()), sum(sizes.values()), []
    for name, size in sorted(sizes.items(), key=lambda kv: (-kv[1], kv[0])):
        if left <= cap:
            break
        dropped.append(name)
        left -= size
    return total, dropped


def selftest() -> int:
    good = "## Now\nauth fix\n## Do not redo\nclosed, never do again: abc1234 fix login\n"
    bad = []
    ok, line = check(good)
    bad += ["good brief failed"] * (not ok)
    bad += ["too long passed"] * check(good + "word " * 900)[0]
    bad += ["no never passed"] * check("## Do not redo\nclosed: abc1234 fix login\n")[0]
    bad += ["silent text failed"] * (not check("## Now\nreading the repo\n")[0])
    bad += ["count"] * (tokens("x" * 245) != 100)
    import tempfile
    from pathlib import Path
    root = Path(tempfile.mkdtemp())
    for name, size in (("a.md", 100), ("b.py", 300), ("c.txt", 50)):
        (root / name).write_bytes(b"x" * size)
    note = root / "HANDOFF.md"
    note.write_text("Read a.md, b.py and c.txt, then gone.md.\n", encoding="utf-8")
    sizes = sized_files(note)
    total, dropped = drop_order(sizes, 200)
    bad += ["the named files' byte sum is wrong (from handoff.size)"] * (total != 450)
    bad += ["a file that is not there was counted"] * ("gone.md" in sizes)
    bad += ["the largest file was not the first to drop"] * (dropped[:1] != ["b.py"])
    bad += ["what is left is over the cap"] * (total - sum(sizes[n] for n in dropped) > 200)
    bad += ["a handoff under the cap lost files"] * (drop_order(sizes, 1000)[1] != [])
    for item in bad:
        print("  " + item)
    print("PACKET BRIEF FAILED" if bad else "PACKET BRIEF OK")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    if sys.argv[2:3] == ["--files"]:                         # the named files a session would read, and what to drop
        cap = int(sys.argv[sys.argv.index("--cap") + 1]) if "--cap" in sys.argv else 6000
        sizes = sized_files(sys.argv[1])
        total, dropped = drop_order(sizes, cap)
        print(f"{total} bytes in {len(sizes)} named files; cap {cap}")
        for name in dropped:
            print(f"  drop {name} ({sizes[name]} bytes)")
        sys.exit(1 if total > cap else 0)
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    ok, line = check(sys.stdin.read() if sys.argv[1] == "-" else open(sys.argv[1], encoding="utf-8").read())
    print(line)
    sys.exit(0 if ok else 1)
