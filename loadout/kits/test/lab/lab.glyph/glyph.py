"""The two checks that decide whether bulk reference prose may be kept as an image (sutra-glyph).

    python glyph.py ratio --text-tokens N --width W --height H     refuses (exit 1) when text tokens per image token >= 2.5
    python glyph.py plant [--n 20] [--seed S]                      writes 20 planted facts as JSON on stdout
    python glyph.py readback <facts.json> <answers.json>           exit 1 if ANY planted fact is read wrong
    python glyph.py --selftest

Builds the core only: the gate and the scorer. Drawing the text as an image needs an imaging library and a model
reading it back, neither stdlib; the caller does both. --text-tokens must come from card 008's real counter: this
file never estimates text tokens. Image tokens use the documented width*height/750 rule, an estimate, and say so.
"""

import json
import random
import sys

MAX_RATIO = 2.5


def ratio(text_tokens: int, width: int, height: int) -> tuple:
    image = max(1, -(-width * height // 750))
    return text_tokens / image, image


def readback(facts: dict, answers: dict) -> list:
    return sorted(k for k, v in facts.items() if str(answers.get(k, "")).strip() != str(v))


def plant(n: int, seed: int) -> dict:
    rng = random.Random(seed)
    return {f"item-{i:02d}": f"{rng.choice('BCDFGHJK')}{rng.randrange(1000, 9999)}-{rng.randrange(10, 99)}" for i in range(n)}


def selftest() -> int:
    bad, facts = [], plant(20, 1)
    bad += ["plant count/determinism wrong"] * (len(facts) != 20 or facts != plant(20, 1) or facts == plant(20, 2))
    bad += ["perfect answers failed"] * bool(readback(facts, dict(facts)))
    wrong = dict(facts, **{"item-07": "X0000-00"})
    bad += ["one wrong fact not caught"] * (readback(facts, wrong) != ["item-07"])
    bad += ["a missing answer not caught"] * (len(readback(facts, {})) != 20)
    r, img = ratio(1500, 1000, 1000)
    bad += ["image tokens wrong"] * (img != 1334)
    bad += ["ratio wrong"] * (abs(r - 1500 / 1334) > 1e-9 or r >= MAX_RATIO)
    bad += ["dense ratio not above max"] * (ratio(9000, 500, 500)[0] < MAX_RATIO)
    for item in bad:
        print("  " + item)
    print("LAB GLYPH FAILED" if bad else "LAB GLYPH OK")
    return 1 if bad else 0


if __name__ == "__main__":
    a = sys.argv[1:]
    opt = lambda k, d=None: a[a.index(k) + 1] if k in a else d
    if a[:1] == ["--selftest"]:
        sys.exit(selftest())
    if a[:1] == ["ratio"]:
        try:
            r, img = ratio(int(opt("--text-tokens")), int(opt("--width")), int(opt("--height")))
        except (TypeError, ValueError):
            sys.exit("REFUSED: --text-tokens (a real count), --width, --height are whole numbers")
        print(f"{r:.2f} text tokens per image token ({img} image tokens, estimated by width*height/750)")
        sys.exit(1 if r >= MAX_RATIO else 0)
    if a[:1] == ["plant"]:
        print(json.dumps(plant(int(opt("--n", 20)), int(opt("--seed", 1))), indent=1))
    elif a[:1] == ["readback"] and len(a) == 3:
        try:
            wrong = readback(*(json.load(open(p, encoding="utf-8")) for p in a[1:]))
        except (OSError, ValueError):
            sys.exit("REFUSED: two readable JSON files")
        print(f"read wrong: {', '.join(wrong)} -> the idea dies" if wrong else "all planted facts read back exactly")
        sys.exit(1 if wrong else 0)
    else:
        sys.exit("usage: glyph.py ratio|plant|readback|--selftest")
