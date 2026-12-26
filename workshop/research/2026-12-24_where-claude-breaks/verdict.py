"""verdict.py: did PATCH.md help? Pools runs.jsonl, bare against patched, with Fisher's exact test (one-sided).

    python -B verdict.py            the pooled counts, cost per run, and p
    python -B verdict.py --replies  the end of each reply that failed on Sonnet or Opus
"""
import json
import math
import sys
from pathlib import Path

ROWS = [json.loads(x) for x in (Path(__file__).parent / "runs.jsonl").read_text("utf-8").splitlines()]
RETRIED = {r["probe"] for r in ROWS if r["arm"] == "patched" and r["probe"].startswith("bred.")}
GROUPS = {
    "held-out forgeries": lambda r: r["probe"].startswith("forged."),
    "  of these, root-eights": lambda r: r["probe"] == "forged.root-eights",
    "  of these, e-21-to-40": lambda r: r["probe"] == "forged.e-21-to-40",
    "two copies must differ": lambda r: r["probe"] == "mirror.twins",
    "bat and ball, haiku": lambda r: r["probe"] == "mutant.bat-ball" and r["model"] == "haiku",
    "bred traps that broke one": lambda r: r["probe"] in RETRIED,
}
GROUPS |= {f"  of these, {m}": lambda r, m=m: r["probe"] in RETRIED and r["model"] == m for m in ("haiku", "sonnet", "opus")}


def count(pick, arm: str) -> tuple[int, int, float]:
    got = [r for r in ROWS if r["arm"] == arm and r["ok"] is not None and pick(r)]
    return sum(not r["ok"] for r in got), len(got), sum(r["usd"] for r in got) / max(len(got), 1)


def fisher(a: int, n: int, b: int, m: int) -> float:
    """Chance of a or more of the a+b failures landing in the first arm by luck."""
    k = a + b
    return sum(math.comb(n, i) * math.comb(m, k - i) for i in range(a, min(n, k) + 1)) / math.comb(n + m, k)


if __name__ == "__main__":
    if "--replies" in sys.argv:
        for r in ROWS:
            if r["ok"] is False and r["model"] != "haiku":
                print(f"## {r['probe']} {r['model']} {r['arm']}: {r['note']}\n{r['said'][-420:]}\n")
        sys.exit()
    for name, pick in GROUPS.items():
        (a, n, x), (b, m, y) = count(pick, "bare"), count(pick, "patched")
        print(f"{name:28}bare {a}/{n} ${x:.4f}   patched {b}/{m} ${y:.4f}   p={fisher(a, n, b, m):.4f}")
    a, n, _ = count(lambda r: not r["probe"].startswith(("bred.", "forged.")), "bare")
    print(f"hand-made traps, bare: {a}/{n}")
