"""Image token cost from pixel size, and the biggest size under a token budget.

    python3 image_cost.py W H            tokens and the size the picture is read at
    python3 image_cost.py W H --budget N the biggest picture of the same shape at or under N tokens
    python3 image_cost.py --selftest

Rule: ceil(w/28) * ceil(h/28) + 3 tokens, taken after a long side over 1568 px is scaled down to 1568.
Standard library only.
"""
import math
import sys

CAP = 1568


def as_read(w, h):
    k = min(1.0, CAP / max(w, h))
    return (w, h) if k == 1.0 else (max(1, round(w * k)), max(1, round(h * k)))


def tokens(w, h):
    a, b = as_read(w, h)
    return math.ceil(a / 28) * math.ceil(b / 28) + 3


def fit(w, h, budget):
    """Biggest same-shape size costing <= budget tokens, or None."""
    top, best = max(w, h), None
    for side in range(top, 0, -1):
        k = side / top
        size = (max(1, round(w * k)), max(1, round(h * k)))
        if tokens(*size) <= budget:
            best = size
            break
    return best


def selftest():
    assert tokens(28, 28) == 4
    assert tokens(3000, 1000) == 1067
    assert as_read(3000, 1000) == (1568, 523)
    got = fit(3000, 1000, 500)
    assert tokens(*got) <= 500 < tokens(got[0] + 4, got[1] + 2)
    print("selftest: ok")


def cli(argv):
    if argv[:1] == ["--selftest"]:
        return selftest()
    if len(argv) not in (2, 4) or (len(argv) == 4 and argv[2] != "--budget"):
        print(__doc__)
        return 2
    w, h = int(argv[0]), int(argv[1])
    if len(argv) == 2:
        a, b = as_read(w, h)
        print(f"{w}x{h} px: read at {a}x{b}, {tokens(w, h)} tokens")
    else:
        got = fit(w, h, int(argv[3]))
        print("nothing fits" if got is None else f"budget {argv[3]}: largest {got[0]}x{got[1]} px, {tokens(*got)} tokens")
    return 0


if __name__ == "__main__":
    sys.exit(cli(sys.argv[1:]))
