"""finder_null.py - judge a best-of-k search against its own null: did the winner beat chance, after counting tries?

    python3 -B finder_null.py <scores.json>      # exit 1 when NOT BEATEN; 0 when JUDGED
    python3 -B finder_null.py --selftest

scores.json: {"winner": "<name>", "scores": {"<change>": <value>, ...}, "null": [<best of each null run>, ...]}
A higher value is better. The null list is the best value of the same search run on data with no effect (for
example shuffled labels), one entry per run. p is the share of null runs whose best reaches the winner's value.
The verdict is JUDGED only when p is at most 0.05 divided by k (the number of single changes tried).
Standard library only. Reads only.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path


def judge(data: dict) -> dict:
    scores, null = data["scores"], data["null"]
    k = len(scores)
    best_name = max(scores, key=scores.get)
    if data["winner"] != best_name:
        raise ValueError(f"winner {data['winner']!r} is not the top score ({best_name!r})")
    best = scores[best_name]
    p = sum(1 for value in null if value >= best) / len(null) if null else 1.0
    threshold = 0.05 / k
    verdict = "JUDGED" if p <= threshold else "NOT BEATEN"
    return {"k": k, "best": best_name, "value": best, "runs": len(null), "p": p, "threshold": threshold,
            "verdict": verdict}


def selftest() -> int:
    real = judge({"winner": "a", "scores": {"a": 9, "b": 1, "c": 2, "d": 0}, "null": [1, 2, 3] * 100})
    chance = judge({"winner": "a", "scores": {"a": 3, "b": 1, "c": 2, "d": 0}, "null": [1, 2, 3] * 100})
    problems = [] if real["verdict"] == "JUDGED" else [f"clear winner not JUDGED: {real}"]
    problems += [] if chance["verdict"] == "NOT BEATEN" else [f"chance winner passed: {chance}"]
    problems += [] if real["k"] == 4 else ["k is not the number of scores"]
    try:
        judge({"winner": "b", "scores": {"a": 9, "b": 1}, "null": [1]})
        problems.append("a winner that is not the top score was accepted")
    except ValueError:
        pass
    print("\n".join(problems) or "selftest: ok")
    return 1 if problems else 0


def main(argv: list[str]) -> int:
    if argv[:1] == ["--selftest"]:
        return selftest()
    if not argv:
        print(__doc__)
        return 0
    result = judge(json.loads(Path(argv[0]).read_text(encoding="utf-8")))
    print(f"k={result['k']} best={result['best']} value={result['value']}")
    print(f"null runs={result['runs']} p={result['p']:.3f} threshold=0.05/{result['k']}={result['threshold']:.4f}")
    print(f"VERDICT: {result['verdict']}")
    return 0 if result["verdict"] == "JUDGED" else 1


if __name__ == "__main__":
    if sys.argv[1:2] in (["-h"], ["--help"]):
        print(__doc__)
        sys.exit(0)
    sys.exit(main(sys.argv[1:]))
