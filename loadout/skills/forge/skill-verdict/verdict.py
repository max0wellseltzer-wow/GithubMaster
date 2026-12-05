"""verdict.py - WIN, LOSS or TIE between two configurations of a skill-creator benchmark, by the exact sign test.

    python verdict.py <workspace>/iteration-N [--a with_skill] [--b without_skill] [--alpha 0.05]
    python verdict.py --selftest

Reads <iteration>/<case>/<config>/grading.json (or <config>/run-*/grading.json, averaged) and timing.json.
For each case both configurations ran, the one with the higher pass rate wins the case; equal rates are a tie
and say nothing. The sign test (taken from GithubMaster's bench, workshop/bench/benchGHM.py, so the bench and
this script can never disagree) gives how likely a split this uneven is if the two were the same.

GithubMaster's rule (armsGHM.py): a cheaper configuration that is WRONG more often is a loss, never a saving,
so cost is shown but never turns a LOSS into a WIN. Standard library only. Reads only.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

GHM = next(p for p in Path(__file__).resolve().parents if (p / "workshop" / "bench" / "benchGHM.py").is_file())
sys.path.insert(0, str(GHM / "workshop" / "bench"))
from benchGHM import sign_test  # noqa: E402


def grading_runs(config_dir: Path) -> list[Path]:
    if (config_dir / "grading.json").is_file():
        return [config_dir]
    return sorted(p for p in config_dir.glob("run-*") if (p / "grading.json").is_file())


def mean(values: list[float]) -> float | None:
    return sum(values) / len(values) if values else None


def score(config_dir: Path) -> tuple[float | None, float | None]:
    """(mean pass rate, mean tokens) over the runs of one configuration of one case."""
    rates, tokens = [], []
    for run in grading_runs(config_dir):
        grading = json.loads((run / "grading.json").read_text(encoding="utf-8"))
        summary = grading.get("summary") or {}
        if "pass_rate" in summary:
            rates.append(float(summary["pass_rate"]))
        else:
            marks = [bool(e.get("passed")) for e in grading.get("expectations", [])]
            if marks:
                rates.append(sum(marks) / len(marks))
        timing = run / "timing.json"
        if timing.is_file():
            spent = json.loads(timing.read_text(encoding="utf-8")).get("total_tokens")
            if spent is not None:
                tokens.append(float(spent))
    return mean(rates), mean(tokens)


def judge(iteration: Path, a: str, b: str, alpha: float = 0.05) -> tuple[str, list[str]]:
    wins = losses = ties = 0
    lines, cost_a, cost_b = [], [], []
    for case in sorted(p for p in iteration.iterdir() if p.is_dir()):
        rate_a, tok_a = score(case / a)
        rate_b, tok_b = score(case / b)
        if rate_a is None or rate_b is None:
            lines.append(f"  {case.name}: left out (no grading for {a if rate_a is None else b})")
            continue
        mark = "WIN" if rate_a > rate_b else "LOSS" if rate_a < rate_b else "tie"
        wins, losses, ties = wins + (mark == "WIN"), losses + (mark == "LOSS"), ties + (mark == "tie")
        cost_a += [tok_a] if tok_a is not None else []
        cost_b += [tok_b] if tok_b is not None else []
        lines.append(f"  {case.name}: {a} {rate_a:.2f} vs {b} {rate_b:.2f} -> {mark}")
    p = sign_test(wins, losses)
    if wins + losses == 0:
        verdict = "TIE (no case parted them)"
    elif p <= alpha:
        verdict = "WIN" if wins > losses else "LOSS"
    else:
        need = next(n for n in range(1, 40) if sign_test(n, 0) <= alpha)
        verdict = f"TIE (p={p:.3f} > {alpha}; at least {need} cases must part them for a verdict)"
    head = [f"VERDICT: {a} vs {b}: {verdict}",
            f"cases: {wins} won, {losses} lost, {ties} tied; sign test p={p:.3f}"]
    if cost_a and cost_b:
        head.append(f"tokens per run: {a} {mean(cost_a):,.0f} vs {b} {mean(cost_b):,.0f} "
                    "(cost never turns a LOSS into a WIN)")
    return verdict, head + lines


def selftest() -> int:
    import tempfile
    bad, root = [], Path(tempfile.mkdtemp())

    def put(case: str, config: str, rate: float, tokens: int) -> None:
        folder = root / case / config
        folder.mkdir(parents=True)
        (folder / "grading.json").write_text(json.dumps({"summary": {"pass_rate": rate}}))
        (folder / "timing.json").write_text(json.dumps({"total_tokens": tokens}))

    for n in range(6):
        put(f"c{n}", "with_skill", 1.0, 100)
        put(f"c{n}", "without_skill", 0.5, 80)
    verdict, _ = judge(root, "with_skill", "without_skill")
    bad += [f"6 of 6 cases won should be a WIN, got {verdict}"] * (verdict != "WIN")
    verdict, _ = judge(root, "without_skill", "with_skill")
    bad += [f"6 of 6 cases lost should be a LOSS, got {verdict}"] * (verdict != "LOSS")
    small = Path(tempfile.mkdtemp())
    root = small
    for n in range(5):
        put(f"c{n}", "with_skill", 1.0, 100)
        put(f"c{n}", "without_skill", 0.0, 100)
    verdict, _ = judge(small, "with_skill", "without_skill")
    bad += [f"5 of 5 cannot reach p<=0.05, should be a TIE, got {verdict}"] * (not verdict.startswith("TIE"))
    got, head = judge(Path(tempfile.mkdtemp()), "with_skill", "without_skill")
    bad += [f"no cases should be a TIE, got {got}"] * (got != "TIE (no case parted them)")
    root = Path(tempfile.mkdtemp())
    for n in range(8):
        put(f"c{n}", "with_skill", 0.5, 100)
        put(f"c{n}", "without_skill", 0.5, 80)
    verdict, lines = judge(root, "with_skill", "without_skill")
    bad += [f"equal rates in 8 of 8 cases must not be a WIN, got {verdict}"] * (verdict != "TIE (no case parted them)")
    bad += [f"equal rates should count 0 won, 0 lost, 8 tied: {lines[1]}"] * ("0 won, 0 lost, 8 tied" not in lines[1])
    bad += ["equal rate case not marked tie"] * (not all(line.endswith("-> tie") for line in lines[3:]))
    bad += [f"tokens line wrong: {lines[2:3]}"] * (lines[2] != "tokens per run: with_skill 100 vs without_skill 80 "
                                                  "(cost never turns a LOSS into a WIN)")
    root = Path(tempfile.mkdtemp())
    put("c0", "with_skill", 1.0, 100)
    (root / "c0" / "without_skill").mkdir()
    put("c1", "with_skill", 1.0, 100)
    put("c1", "without_skill", 0.0, 100)
    verdict, lines = judge(root, "with_skill", "without_skill")
    bad += [f"left-out case not reported: {lines}"] * ("  c0: left out (no grading for without_skill)" not in lines)
    bad += [f"left-out case was counted: {lines[1]}"] * ("1 won, 0 lost, 0 tied" not in lines[1])
    (root / "c2" / "with_skill").mkdir(parents=True)
    put("c2", "without_skill", 1.0, 100)
    _, lines = judge(root, "with_skill", "without_skill")
    bad += [f"missing a-side not named: {lines}"] * ("  c2: left out (no grading for with_skill)" not in lines)
    print("\n".join(bad) or "selftest: ok")
    return 1 if bad else 0


def main(argv: list[str]) -> int:
    if not argv or argv[0] in ("-h", "--help"):
        print(__doc__)
        return 0
    if argv[0] == "--selftest":
        return selftest()
    pick = lambda flag, default: argv[argv.index(flag) + 1] if flag in argv else default  # noqa: E731
    _, lines = judge(Path(argv[0]), pick("--a", "with_skill"), pick("--b", "without_skill"), float(pick("--alpha", "0.05")))
    print("\n".join(lines))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
