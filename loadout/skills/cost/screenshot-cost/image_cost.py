"""What a picture costs in tokens, from its pixel size; and the biggest size that stays under a token budget.

    python image_cost.py <width> <height>               the tokens it costs, and the size it is read at
    python image_cost.py <width> <height> --budget N    the biggest picture of the same shape at or under N tokens
    python image_cost.py --selftest

The rule is from workshop/vaults/languages/sutra-glyph.md: a picture costs ceil(w/28) * ceil(h/28) tokens, plus 3,
whatever text it holds; a picture with a long side over 1568 px is downscaled before it is read, so its cost is
taken after that. Standard library only. No model, no network.
"""

from __future__ import annotations

import argparse
import math
import sys

PATCH = 28      # pixels per image token side (sutra-glyph.md, line 8)
LONG = 1568     # longest side read at full size (sutra-glyph.md, line 31)
PLUS = 3        # fixed cost per image (sutra-glyph.md, line 8)


def read_size(width: int, height: int) -> tuple[int, int]:
    """The size the model reads: never enlarged, scaled down so the long side is LONG px at most."""
    long_side = max(width, height)
    if long_side <= LONG:
        return width, height
    scale = LONG / long_side
    return max(1, round(width * scale)), max(1, round(height * scale))


def cost(width: int, height: int) -> int:
    """Image tokens for a picture of width x height pixels as it is read."""
    w, h = read_size(width, height)
    return math.ceil(w / PATCH) * math.ceil(h / PATCH) + PLUS


def largest(width: int, height: int, budget: int) -> tuple[int, int] | None:
    """The biggest picture of the same shape costing at most budget tokens; None when even 1 px costs more."""
    top = max(width, height)

    def at(long_side: int) -> tuple[int, int]:
        scale = long_side / top
        return max(1, round(width * scale)), max(1, round(height * scale))

    best, low, high = None, 1, top
    while low <= high:
        middle = (low + high) // 2
        if cost(*at(middle)) <= budget:
            best, low = at(middle), middle + 1
        else:
            high = middle - 1
    return best


def selftest() -> int:
    checks = [
        (cost(28, 28) == 4, "28x28 is one patch: 1 + 3"),
        (cost(100, 50) == 11, "100x50 is 4 x 2 patches + 3"),
        (read_size(3000, 1000) == (1568, 523), "3000x1000 is read at 1568x523"),
        (cost(3000, 1000) == 1067, "3000x1000 costs 56 x 19 + 3"),
        (largest(1000, 1000, 100) == (252, 252), "square under 100 tokens is 252 px (9 x 9 patches + 3)"),
        (largest(10, 10, 3) is None, "nothing fits in 3 tokens"),
    ]
    bad = [text for ok, text in checks if not ok]
    print("selftest: ok" if not bad else "selftest: FAILED " + "; ".join(bad))
    return 0 if not bad else 1


def main(argv: list[str]) -> int:
    if argv[:1] == ["--selftest"]:
        return selftest()
    ap = argparse.ArgumentParser(description="image tokens for a picture of width x height pixels")
    ap.add_argument("width", type=int)
    ap.add_argument("height", type=int)
    ap.add_argument("--budget", type=int, default=0, help="the largest picture of the same shape at or under N tokens")
    a = ap.parse_args(argv)
    if a.width < 1 or a.height < 1:
        ap.error("width and height must be at least 1")
    w, h = read_size(a.width, a.height)
    print(f"{a.width}x{a.height} px: read at {w}x{h}, {cost(a.width, a.height)} tokens")
    if a.budget:
        size = largest(a.width, a.height, a.budget)
        if size is None:
            print(f"budget {a.budget}: nothing fits")
        else:
            print(f"budget {a.budget}: largest {size[0]}x{size[1]} px, {cost(*size)} tokens")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
