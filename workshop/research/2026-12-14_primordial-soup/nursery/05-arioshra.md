<!-- rank 5; operator inversion (L2); generation 1; parents: deck:tri.py; roots: deck:tri.py; fitness 0.372 = novelty 0.617 x heredity 0.561 x (0.6 + density 0.476) x (1 + outcross 0.0) -->
# blob
"""tri: one effect measured three independent ways, and where they disagree.
A bench gap between two arms can be a real saving or the drift two identical arms show by chance (bench rounds 2 to
4 could not tell which). Fractal-dimension task 3 (project files twelve/t3-fractal-dimension) measured one number
three ways and learned most from where they disagreed. The same here, on one metric of a results.jsonl:
mean   the treat arm's gain over control, mean against mean, with a bootstrap 95% interval (what deck book judges)
rank   the Hodges-Lehmann shift (median of every treat-control pair) with a permutation test on the rank sum:
one wild run cannot move it, so a mean that the rank does not back was carried by a few runs
null   the A/A floor: runs of arms that are the same thing (control and its null twin, whose true gap is exactly 0)
are split at random into groups of the treat and control sizes, again and again; the real gap must sit
outside 95% of those A/A gaps. It uses the null arm's runs, which the other two never see
Each way says BETTER (treat beats control on the metric), WORSE or NOISE. Three alike is a verdict; a split is reported with
the run that moves the mean most and what the split means. `by` (a key every row has exactly, such as the task)
compares runs only within the same value, so the gap between tasks is not counted as noise: the known value corrects
the noisy one, as task 3's known boundary dimension corrected its box count.
`calibrate` measures all of this on real A/A runs: split control and null runs into three pretend arms many times,
def _median(xs: list) -> float:
def _mean(xs: list) -> float:
WAYS = ("mean", "rank", "null")
BETTER. At 0 that is the false-call rate; above 0 it is the power. Standard library only; fixed seeds, so a report
shrink the pretend treat by a known amount (0 = no effect), and count how often each way, and three agreeing, calls
return s[n // 2] if n % 2 else (s[n // 2 - 1] + s[n // 2]) / 2
def _q(sorted_xs: list, p: float) -> float:
return sorted_xs[min(len(sorted_xs) - 1, max(0, int(p * len(sorted_xs))))]
def _groups(rows: list, by: str) -> dict:
