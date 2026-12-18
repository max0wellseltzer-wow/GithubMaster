"""brief_check.py FILE|-: counts a handoff and fails it over 600 tokens, or without the words that read right.

    python -S -B brief_check.py handoff.md       prints "<n> tokens: ok|FAIL (why)", exit 1 on FAIL
    python -S -B brief_check.py --selftest

Core only: front end over packet.handbrief, which writes the packet in the handbrief's shape (its 1,470-byte allowance
is 600 tokens at 2.45 bytes a token); this is the checker that holds any handoff to that. Tokens are bytes / 2.45, not
the real counter. A handoff that names commits or a finished item must say "closed" and "never" (Max's fresh-reader
test: 14 of 14 against 12 of 14).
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


def selftest() -> int:
    good = "## Now\nauth fix\n## Do not redo\nclosed, never do again: abc1234 fix login\n"
    bad = []
    ok, line = check(good)
    bad += ["good brief failed"] * (not ok)
    bad += ["too long passed"] * check(good + "word " * 900)[0]
    bad += ["no never passed"] * check("## Do not redo\nclosed: abc1234 fix login\n")[0]
    bad += ["silent text failed"] * (not check("## Now\nreading the repo\n")[0])
    bad += ["count"] * (tokens("x" * 245) != 100)
    for item in bad:
        print("  " + item)
    print("PACKET BRIEF FAILED" if bad else "PACKET BRIEF OK")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    ok, line = check(sys.stdin.read() if sys.argv[1] == "-" else open(sys.argv[1], encoding="utf-8").read())
    print(line)
    sys.exit(0 if ok else 1)
