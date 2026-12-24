"""parity.py make|check FILE: a note ends with one code-made line, so a reader can tell it misread.

    python -S -B parity.py make note.md      appends "parity: 3 decisions, sum 42, neg: not, never"
    python -S -B parity.py check note.md     recomputes it from the lines above it; exit 1 and the diff if it differs
    python -S -B parity.py --selftest

Decisions are the lines starting "- "; sum is the total of every number in them; neg lists the negations in order of
appearance (not, never, no, n't, without). A flipped negation or a changed number changes the line.
"""

import re
import sys

NEG = re.compile(r"\b(not|never|no|without|cannot)\b|n't\b", re.I)


def line_of(body: str) -> str:
    decisions = [x for x in body.splitlines() if x.startswith("- ")]
    total = sum(float(n) for x in decisions for n in re.findall(r"\d+(?:\.\d+)?", x))
    negs = [m.group(0).lower() for x in decisions for m in NEG.finditer(x)]
    return f"parity: {len(decisions)} decisions, sum {total:g}, neg: {', '.join(negs) or 'none'}"


def split(text: str) -> tuple[str, str]:
    rows = text.rstrip("\n").splitlines()
    if rows and rows[-1].startswith("parity: "):
        return "\n".join(rows[:-1]), rows[-1]
    return "\n".join(rows), ""


def make(text: str) -> str:
    body, _ = split(text)
    return body + "\n" + line_of(body) + "\n"


def check(text: str) -> str:
    body, have = split(text)
    want = line_of(body)
    return "" if have == want else f"has:  {have or '(no parity line)'}\nwant: {want}"


def clashes(text_a: str, text_b: str) -> list:
    """A line is `key: value`. A key both packets hold with two different values is listed once with both (from packet.merge)."""
    def keyed(text: str) -> dict:
        found = {}
        for line in (x for x in text.splitlines() if x.strip()):
            key, sep, value = line.partition(":")
            found.setdefault(key.strip() if sep else line.strip(), value.strip())
        return found
    a, b = keyed(text_a), keyed(text_b)
    return [f"clash {key}: A={a[key]} | B={b[key]}" for key in a if key in b and a[key] != b[key]]


def selftest() -> int:
    note = "# n\n- use port 8080\n- never retry more than 3 times\n- do not cache\n"
    done = make(note)
    bad = []
    bad += ["line wrong"] * (not done.endswith("parity: 3 decisions, sum 8083, neg: never, not\n"))
    bad += ["true note failed"] * bool(check(done))
    bad += ["negation flip passed"] * (not check(done.replace("never retry", "always retry")))
    bad += ["number change passed"] * (not check(done.replace("8080", "8081")))
    bad += ["missing line passed"] * (not check(note))
    bad += ["twice"] * (make(done) != done)
    one, two = "goal: ship the parser\nstep: write tests\nnote: kept\n", "goal: ship the lexer\nstep: write tests\nextra: here\n"
    bad += ["a goal clash was not listed (from packet.merge)"] * (clashes(one, two) != ["clash goal: A=ship the parser | B=ship the lexer"])
    bad += ["a key held by one packet, or the same value, was called a clash"] * (clashes(one, one) != [] or any("extra" in c for c in clashes(one, two)))
    for item in bad:
        print("  " + item)
    print("PACKET PARITY FAILED" if bad else "PACKET PARITY OK")
    return 1 if bad else 0


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[:1] == ["--selftest"]:
        sys.exit(selftest())
    if len(a) == 3 and a[0] == "clash":                      # two parallel sessions' packets: where they disagree
        found = clashes(open(a[1], encoding="utf-8").read(), open(a[2], encoding="utf-8").read())
        print("\n".join(found) or "no clash")
        sys.exit(1 if found else 0)
    if len(a) != 2 or a[0] not in ("make", "check"):
        sys.exit(__doc__)
    text = open(a[1], encoding="utf-8").read()
    if a[0] == "make":
        open(a[1], "w", encoding="utf-8").write(make(text))
        print(split(make(text))[1])
    else:
        diff = check(text)
        print(diff or "parity ok")
        sys.exit(1 if diff else 0)
