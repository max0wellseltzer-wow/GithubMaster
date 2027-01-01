"""soupGHM.py: where GithubMaster stands on 55 numbers, and a primordial soup that breeds stackables against the bench.

    python -B workshop/bench/soupGHM.py metrics              the 55 numbers: 7 quality, 7 token, 39 more; each with its way
    python -B workshop/bench/soupGHM.py metrics --save       ... and add the snapshot to soup.d/ (the scoreboard)
    python -B workshop/bench/soupGHM.py metrics --live       ... plus the start tokens of a real one-turn haiku session here
    python -B workshop/bench/soupGHM.py genes                every gene (piece, env, setting) the bench rows can price
    python -B workshop/bench/soupGHM.py soup [--islands 6] [--gens 60] [--size 60] [--draws 40] [--sheet WORDS] [--write]
                                                             breed, cross, mutate; a tournament; the champion preset
    python -B workshop/bench/soupGHM.py cross [A B] [--sheet WORDS]   two presets or stacks (stack:NAME) bred 6 ways
                                                             (the cross-breed skill's operators); a child is KEPT only
                                                             if it beats both parents. No A B: the 11 curated pairings
    python -B workshop/bench/soupGHM.py predict PRESET [--sheet WORDS] [--record]   the soup's guess, kept in soup.d/
    python -B workshop/bench/soupGHM.py calibrate            every kept guess against what the bench measured after it
    python -B workshop/bench/soupGHM.py proven [PRESET]      exit 0 only if its rows beat bare (default: the everywhere one)
    python -B workshop/bench/soupGHM.py check [--sheet WORDS]   do the gene prices hold on an exam they never saw (about a minute)
    python -B workshop/bench/soupGHM.py war [--minutes 1] [--seed N] [--stack safe] [--out DIR]   the soup's enemies: real
                                                             dangerous commands breed disguises against every guard GHM has;
                                                             --out writes what got through as proteusGHM --cases, and the
                                                             fewest guards that stop the rest as a stack. No model
    python -B workshop/bench/soupGHM.py --selftest

Why (Max, 2026-12-12): "githubmaster has added too much too fast". 240 pieces, 203 presets, 26 stacks, 1,561 commits
in six weeks; 3 pieces hold a RECEIPT. This puts numbers on that, and lets the bench's own rows pick what to keep.

The soup, in four steps. No model runs; it reads usage.txt (9k+ graded rows) and the presets.
  1. GENES   a preset is a set of genes: its pieces (short names), its env values (`env:K=V`), its settings
             (`set:K=V`), its workflow lines (`wf:<line>`, number taken off). Every bench arm is a genome: `bare` is empty, `<preset>~<piece>` drops a gene,
             `<preset>@K=V` swaps one env value.
  2. PRICE   one ridge fit, within each cell (sheet, model, question, phase), of log cost and of RIGHT on the genes
             present: each gene's breeding value. A cluster bootstrap over exams (B draws) gives each its spread.
             A gene's RIGHT price counts only against it: `check` leaves each exam out in turn, prices the genes on the
             others and predicts that one. On 2026-12-23 cost held up a little (skill +0.21) and RIGHT did not (-0.27,
             worse than guessing no change; at the old shrinkage, worse on 10 exams of 10). So a gene no longer earns
             fitness for RIGHT answers it is said to add, and a quality gain is only what an arm itself measured.
             Additive only: two genes that help only together are not seen (stated, not hidden).
  3. BREED   islands of genomes seeded from every preset and stack; tournament selection, uniform crossover,
             mutation (add, drop, swap a measured gene), repair (a piece's "refuses to go without" is added; one value
             per env or settings key). Fitness = the 25th percentile over the bootstrap draws of
             saving + QW * quality - SIZE * genes. A gene no row prices adds only SIZE: the soup cannot keep it.
             A genome whose mean quality effect falls below QUALITY_FLOOR is out.
  4. CONTEST every island's champion and the best existing presets meet on every bootstrap draw; wins are counted.
             `--write` saves the winner as loadout/presets/experiments/soup/soup-next.json, NOT use/: a preset
             moves to use/ only with its own bench rows (workshop/build/README.md). Bench it with
             `benchGHM.py --exam <sheet> --arm soup-next`. (soup-champion, bred 2026-12-12, beat bare on its bench and
             is the default: Max, 2026-12-13.)
  `--sheet WORDS` (soup, genes): price genes on the rows of sheets whose name holds WORDS only, so a gene that pays
             on one kind of task is not averaged away by another.

What it writes: a row file in soup.d/ (metrics --save, predict --record) and the champion preset (soup --write). Nothing else.
Cost every session: none. Runs only when asked; `--live` spends one haiku turn (~$0.01). Standard library only.
"""

from __future__ import annotations

import ast
import datetime as dt
import hashlib
import io
import json
import math
import os
import random
import re
import secrets
import shlex
import shutil
import statistics
import subprocess
import sys
import tempfile
import time
import tokenize
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
sys.path.insert(0, str(HERE))
import rowsGHM  # noqa: E402  the append-only logs, one file per row
from lawGHM import exam_of  # noqa: E402  one exam whatever its sheet's version
import receiptsGHM  # noqa: E402  piece standings (RECEIPT / COSTS / no receipt yet / never run)
import x22GHM  # noqa: E402  usage.txt rows, runs of phases
import yieldGHM  # noqa: E402  price per RIGHT, the multiplier against bare

SNAPSHOTS = HERE / "soup.txt"   # a log read and written through rowsGHM: its rows live in soup.d/
CHAMPION = REPO / "loadout" / "presets" / "experiments" / "soup" / "soup-next.json"
PIECES_MD = REPO / "workshop" / "maps" / "PIECES.md"
QW = 10.0              # one point of RIGHT share is worth 10% of cost: quality first
SIZE = 0.01            # a gene must pay 1% of cost to ride: every piece is code someone keeps
QUALITY_FLOOR = -0.01  # a genome may lose at most one point of RIGHT share (mean over the draws)
RIDGE = 100.0          # shrinks a gene with few contrasting rows toward zero; of 1, 10, 100, 1,000 and 10,000 the one whose
                       # cost prices held best on unseen exams (`check`, 2026-12-23: +0.09, +0.17, +0.21, +0.19, +0.10)
ARM_RIDGE = 1.0        # an arm's own measured effect is not carried to another arm, so it is hardly shrunk
MIN_CONTRAST = 6       # rows in cells where the gene is both present and absent, before the soup may use it
LCB = 0.25             # fitness is this quantile over the bootstrap draws: it holds when the dice run against it
DRAWS = 40
TRUST = 3              # a genome may differ from some benched arm by at most this many genes: an additive price
                       # holds near the rows it came from, not far from them
HEADROOM = 0.20        # RIGHT share cannot rise more than this (bare is right ~80% of the time): no stacking past 100%
STEP = 0.05            # each gene away from the anchor arm is a guess: it costs 5% of fitness
TARGET_FILES = {"config/skills.txt"}   # files the front docs name in the workspace a piece installs into, not here
PIECE = re.compile(r"^[a-z0-9][\w.+-]*$")


# ---- genes -------------------------------------------------------------------------------------------------------


def all_presets() -> dict:
    """{name: preset dict} for every preset in loadout/presets (use, experiments, archive), via the bench's loader."""
    return receiptsGHM.load_bench().preset_tool().presets()


def genes_of(preset: dict) -> set[str]:
    out = {str(p).split()[0] for p in preset.get("pieces") or [] if PIECE.match(str(p).split()[0])}
    out |= {f"env:{k}={v}" for k, v in (preset.get("env") or {}).items()}
    out |= {f"set:{k}={json.dumps(v, sort_keys=True)}" for k, v in (preset.get("settings") or {}).items()}
    out |= {f"wf:{line}" for line in map(workflow_line, preset.get("workflow") or []) if line}
    return out


def genome_of(arm: str, presets: dict) -> frozenset | None:
    """The genes an arm ran with; None for an arm whose preset is gone (its rows are history)."""
    if arm == "bare":
        return frozenset()
    base, *drops = str(arm).split("~")
    swap = None
    if "@" in base:
        base, extra = base.split("@", 1)
        if "=" in extra:
            swap = extra.split("=", 1)
    if base not in presets:
        return None
    genes = genes_of(presets[base]) - {d.split("@")[0] for d in drops}
    if swap:
        genes = {g for g in genes if not g.startswith(f"env:{swap[0]}=")} | {f"env:{swap[0]}={swap[1]}"}
    return frozenset(genes)


def stacks() -> dict[str, set[str]]:
    out = {}
    for path in sorted((REPO / "loadout" / "stacks").glob("*.txt")):
        lines = [x.split()[0] for x in path.read_text(encoding="utf-8").splitlines() if x.strip() and not x.startswith("#")]
        out[path.stem] = {x.rsplit("/", 1)[-1] for x in lines}
    return out


def needs() -> dict[str, set[str]]:
    """{piece: pieces it refuses to go without}, from PIECES.md's column."""
    out = {}
    if not PIECES_MD.is_file():         # generated, not committed: a fresh clone writes it first (under a second)
        subprocess.run([sys.executable, "-B", str(HERE / "benchGHM.py"), "--map"], cwd=REPO, capture_output=True, timeout=300)
    for line in PIECES_MD.read_text(encoding="utf-8").splitlines():
        cells = [c.strip() for c in line.split("|")]
        if len(cells) > 4 and cells[1].startswith("`") and "/" in cells[1]:
            dep = {d.strip().strip("`") for d in cells[3].split(",") if d.strip() and "folder" not in d}
            out[cells[1].strip("`").rsplit("/", 1)[-1]] = dep
    # the column also holds words ("not benched yet: run the full bench"): only names of pieces count
    return {piece: {d for d in dep if d in out} for piece, dep in out.items()}


def workflow_line(line: str) -> str:
    """A workflow instruction as a gene: its number taken off, so one rule counts the same in every preset. The
    `PRESET <name>` header says only which preset it is, and is no gene."""
    line = re.sub(r"^\s*\d+[.)]\s*", "", str(line)).strip()
    return "" if line.startswith("PRESET") else line


def gene_key(gene: str) -> str:
    return gene.split("=", 1)[0] if gene.startswith(("env:", "set:")) else gene


# ---- price: the ridge fit within cells ---------------------------------------------------------------------------


def units_of(rows: list[dict], presets: dict) -> tuple[list[dict], list[str]]:
    """Rows grouped by (arm, cell): {genes (indices), cell, n, y (mean log cost), r (RIGHT share)}; the gene names."""
    void = tuple(receiptsGHM.VOID)
    groups: dict[tuple, list] = {}
    for row in rows:
        cost, verdict = row.get("cost_list_usd"), row.get("verdict")
        if not cost or cost <= 0 or verdict not in ("RIGHT", "WRONG") or any(v in str(row.get("sheet")) for v in void):
            continue
        genome = genome_of(str(row.get("arm") or ""), presets)
        if genome is None:
            continue
        cell = (row.get("sheet"), row.get("model"), row.get("q"), row.get("phase"))
        groups.setdefault((genome, cell), []).append((math.log(cost), verdict == "RIGHT"))
    names = sorted({g for genome, _ in groups for g in genome})
    index = {g: i for i, g in enumerate(names)}
    cells = {c: i for i, c in enumerate(sorted({c for _, c in groups}, key=str))}
    units = [{"genes": [index[g] for g in genome], "cell": cells[c], "exam": exam_of({"sheet": c[0]}), "n": len(v),
              "y": statistics.fmean(x for x, _ in v), "r": statistics.fmean(1.0 if ok else 0.0 for _, ok in v)}
             for (genome, c), v in groups.items()]
    return units, names


def fit(units: list[dict], k: int, target: str, weight: list[float], ridge: float = RIDGE) -> list[float]:
    """Ridge on genes, cell means taken out (fixed effects by projection), solved by conjugate gradients."""
    ncell = 1 + max(u["cell"] for u in units)

    def project(values: list[float]) -> list[float]:
        num, den = [0.0] * ncell, [0.0] * ncell
        for u, v, w in zip(units, values, weight):
            num[u["cell"]] += w * v
            den[u["cell"]] += w
        return [v - (num[u["cell"]] / den[u["cell"]] if den[u["cell"]] else 0.0) for u, v in zip(units, values)]

    def xt(values: list[float]) -> list[float]:
        out = [0.0] * k
        for u, v, w in zip(units, values, weight):
            for g in u["genes"]:
                out[g] += w * v
        return out

    def apply(beta: list[float]) -> list[float]:
        pred = project([sum(beta[g] for g in u["genes"]) for u in units])
        return [a + ridge * b for a, b in zip(xt(pred), beta)]

    b = xt(project([u[target] for u in units]))
    x = [0.0] * k
    r = b[:]
    p = r[:]
    rs = sum(v * v for v in r)
    for _ in range(200):
        if rs < 1e-12:
            break
        ap = apply(p)
        alpha = rs / (sum(a * c for a, c in zip(p, ap)) or 1e-12)
        x = [a + alpha * c for a, c in zip(x, p)]
        r = [a - alpha * c for a, c in zip(r, ap)]
        new = sum(v * v for v in r)
        p = [a + (new / rs) * c for a, c in zip(r, p)]
        rs = new
    return x


def contrast(units: list[dict], k: int) -> list[int]:
    """Per gene: rows in cells where some arm had it and some arm did not (only those rows can price it)."""
    by_cell: dict[int, list[dict]] = {}
    for u in units:
        by_cell.setdefault(u["cell"], []).append(u)
    out = [0] * k
    for members in by_cell.values():
        sets = [set(u["genes"]) for u in members]
        for g in set().union(*sets):
            if any(g not in s for s in sets):
                out[g] += sum(u["n"] for u in members)
    return out


def price(rows: list[dict], presets: dict, draws: int = DRAWS, seed: int = 7, ridge: float = RIDGE) -> dict:
    """{names, contrast, cost[b][g], right[b][g]}: draw 0 is the fit on all cells, the rest a cluster bootstrap over whole
    exams (over cells when there are fewer than 3): the questions of one exam agree with each other, so dealing them out
    one by one, as until 2026-12-23, made a price that only one exam knew look sure."""
    units, names = units_of(rows, presets)
    k = len(names)
    rng = random.Random(seed)
    ncell = 1 + max(u["cell"] for u in units)
    by_exam: dict[str, set[int]] = {}
    for u in units:
        by_exam.setdefault(u["exam"], set()).add(u["cell"])
    blocks = [sorted(by_exam[e]) for e in sorted(by_exam)] if len(by_exam) >= 3 else [[c] for c in range(ncell)]
    benched = sorted({frozenset(names[g] for g in u["genes"]) for u in units} - {frozenset()}, key=sorted)
    arm_id = {b: i for i, b in enumerate(benched)}
    arm_units = [{**u, "genes": [arm_id[frozenset(names[g] for g in u["genes"])]] if u["genes"] else []} for u in units]
    rows_of = [0] * len(benched)
    for u in arm_units:
        for a in u["genes"]:
            rows_of[a] += u["n"]
    cost, right, arm_cost, arm_right = [], [], [], []
    for b in range(draws + 1):
        times = [1] * ncell
        if b:
            times = [0] * ncell
            for _ in blocks:
                for c in blocks[rng.randrange(len(blocks))]:
                    times[c] += 1
        weight = [min(u["n"], 20) * times[u["cell"]] for u in units]
        cost.append(fit(units, k, "y", weight, ridge))
        right.append(fit(units, k, "r", weight, ridge))
        arm_cost.append(fit(arm_units, len(benched), "y", weight, ARM_RIDGE))
        arm_right.append(fit(arm_units, len(benched), "r", weight, ARM_RIDGE))
    return {"names": names, "contrast": contrast(units, k), "cost": cost, "right": right, "units": len(units),
            "benched": [frozenset()] + benched, "rows_of": [0] + rows_of,
            "arm_cost": [[0.0] + a for a in arm_cost], "arm_right": [[0.0] + a for a in arm_right]}


# ---- breed -------------------------------------------------------------------------------------------------------


class Soup:
    def __init__(self, priced: dict, needs_map: dict[str, set[str]]):
        self.p = priced
        self.index = {g: i for i, g in enumerate(priced["names"])}
        self.pool = [g for g, n in zip(priced["names"], priced["contrast"]) if n >= MIN_CONTRAST]
        self.needs = needs_map
        self.benched = priced.get("benched") or [frozenset()]
        self.rows_of = priced.get("rows_of") or [0] * len(self.benched)
        self.memo: dict[frozenset, float] = {}
        self.near: dict[frozenset, int] = {}

    def anchor(self, genome: frozenset) -> int:
        """The benched arm a prediction starts from: the nearest, and of those the one with the most rows."""
        if genome not in self.near:
            self.near[genome] = min(range(len(self.benched)),
                                    key=lambda a: (len(genome ^ self.benched[a]), -self.rows_of[a], a))
        return self.near[genome]

    def distance(self, genome: frozenset) -> int:
        """Genes between this genome and the nearest arm the bench ran."""
        return len(genome ^ self.benched[self.anchor(genome)])

    def draws(self, genome: frozenset) -> list[tuple[float, float]]:
        """Per draw: (saving in log cost, RIGHT share change) against bare. The anchor arm's own measured effect, plus
        the gene prices of what the genome adds to it, minus those of what it drops. Unpriced genes add nothing. A gene's
        RIGHT price may only take away: it does not hold on an exam it never saw (`check`), so it is a warning, not a gain."""
        a = self.anchor(genome)
        base = self.benched[a]
        plus = [self.index[g] for g in genome - base if g in self.index]
        minus = [self.index[g] for g in base - genome if g in self.index]
        ac, ar = self.p.get("arm_cost"), self.p.get("arm_right")
        out = []
        for b, (c, r) in enumerate(zip(self.p["cost"], self.p["right"])):
            dc = (ac[b][a] if ac else 0.0) + sum(c[i] for i in plus) - sum(c[i] for i in minus)
            dr = (ar[b][a] if ar else 0.0) + sum(min(0.0, r[i]) for i in plus) - sum(max(0.0, r[i]) for i in minus)
            out.append((-dc, max(-1.0, min(HEADROOM, dr))))
        return out

    def score_draws(self, genome: frozenset) -> list[float]:
        away = STEP * self.distance(genome)
        return [s + QW * q - SIZE * len(genome) - away for s, q in self.draws(genome)]

    def fitness(self, genome: frozenset) -> float:
        if genome in self.memo:
            return self.memo[genome]
        d = self.draws(genome)
        if statistics.fmean(q for _, q in d) < QUALITY_FLOOR or self.distance(genome) > TRUST:
            value = -9.0
        else:
            scores = sorted(self.score_draws(genome))
            value = scores[int(LCB * (len(scores) - 1))]
        self.memo[genome] = value
        return value

    def repair(self, genome: set, rng: random.Random) -> frozenset:
        for _ in range(3):
            for g in list(genome):
                genome |= self.needs.get(g, set())
        keys: dict[str, list[str]] = {}
        for g in genome:
            keys.setdefault(gene_key(g), []).append(g)
        for same in keys.values():
            if len(same) > 1:
                keep = rng.choice(sorted(same))
                genome -= set(same) - {keep}
        return frozenset(genome)

    def child(self, a: frozenset, b: frozenset, rng: random.Random) -> frozenset:
        genome = {g for g in a | b if (g in a and g in b) or rng.random() < 0.5}
        roll = rng.random()
        if roll < 0.35 and self.pool:
            genome.add(rng.choice(self.pool))
        elif roll < 0.7 and genome:
            genome.discard(rng.choice(sorted(genome)))
        elif genome and self.pool:
            genome.discard(rng.choice(sorted(genome)))
            genome.add(rng.choice(self.pool))
        return self.repair(genome, rng)

    def island(self, seeds: list[frozenset], gens: int, size: int, seed: int) -> tuple[frozenset, list[float]]:
        rng = random.Random(seed)
        pop = [rng.choice(seeds) for _ in range(size)]
        best, trail = max(pop, key=self.fitness), []
        for _ in range(gens):
            scored = sorted(((self.fitness(g), sorted(g), g) for g in pop), reverse=True)
            elite = [g for _, _, g in scored[: max(2, size // 10)]]

            def pick() -> frozenset:
                return max(rng.sample(pop, 3), key=self.fitness)
            pop = elite + [self.child(pick(), pick(), rng) for _ in range(size - len(elite))]
            if scored[0][0] > self.fitness(best):
                best = scored[0][2]
            trail.append(self.fitness(best))
        return best, trail


# ---- cross: one chosen pairing, bred by a named operator, kept only on hybrid vigor -------------------------------
# The cross-breed skill (brain/skill-library/cross-breed): "combine two things" is not one move; pick the operator
# that fits the parents, then keep the child only if it beats BOTH (heterosis). One parent lightly edited is STERILE;
# a child under the weaker parent is DEPRESSION. Here the parents are presets and stacks, the genes are what
# genes_of() reads, and "beats" is the soup's own 25th-percentile fitness on the bench rows.
GENE_KINDS = ("env:", "set:", "wf:")     # and pieces: every gene without one of these heads


def gene_kind(gene: str) -> str:
    return next((k for k in GENE_KINDS if gene.startswith(k)), "piece")


def soup_cross(world: Soup, a: frozenset, b: frozenset, rng: random.Random) -> dict[str, frozenset]:
    """{operator: child} for parents a and b. Each operator is one way two setups can reproduce."""
    c0, r0, i = world.p["cost"][0], world.p["right"][0], world.index

    def pays(g):   # priced, and its saving plus its quality is worth more than the SIZE it costs to ride
        return g in i and -c0[i[g]] + QW * r0[i[g]] > SIZE
    best_one = max(sorted(b - a), key=lambda g: world.fitness(world.repair(set(a | {g}), rng)), default=None)
    swaps = [world.repair({g for g in a if gene_kind(g) != k} | {g for g in b if gene_kind(g) == k}, rng)
             for k in ("piece",) + GENE_KINDS if {g for g in a ^ b if gene_kind(g) == k}]
    return {
        # a proven rootstock (a) takes only the scions of b that pay on the bench
        "grafting": world.repair(set(a | {g for g in b - a if pays(g)}), rng),
        # one portable capability passes laterally: the single gene of b that helps a most
        "conjugation": world.repair(set(a | ({best_one} if best_one else set())), rng),
        # each parent halved to what pays, the two cores recombined: two bloated setups into one lean one
        "meiosis": world.repair({g for g in a | b if pays(g)}, rng),
        # a whole module (all pieces, or all env, settings or workflow lines) swapped from b into a; the best swap
        "reassortment": max(swaps, key=lambda g: (world.fitness(g), sorted(g))) if swaps else a,
        # a absorbs b whole
        "symbiogenesis": world.repair(set(a | b), rng),
        # only what both parents already agree on
        "consensus": world.repair(set(a & b), rng),
    }


def soup_vigor(world: Soup, a: frozenset, b: frozenset, child: frozenset) -> tuple[str, str]:
    """(verdict, why): KEEP only on hybrid vigor: above both parents' fitness AND above both on 80% of the draws."""
    known = set(world.index)
    if child in (a, b) or child & known in (a & known, b & known):
        return "STERILE", "the bench cannot tell it from a parent (same priced genes)"
    fc, fa, fb = world.fitness(child), world.fitness(a), world.fitness(b)
    if fc == -9.0:
        return "OUT", f"under the quality floor or more than {TRUST} genes from anything benched: no fair price"
    # a parent with no fair price (OUT) is no yardstick: beating -9 says nothing (first run 2026-12-14 kept children
    # of the default preset that way). Vigor is judged against the parents that have a price; with none, not at all.
    judged = [p for p, f in ((a, fa), (b, fb)) if f != -9.0]
    if not judged:
        return "UNJUDGED", "neither parent has a fair price on the bench rows: vigor needs a yardstick"
    fs = [world.fitness(p) for p in judged]
    sc, sp = world.score_draws(child), [world.score_draws(p) for p in judged]
    share = sum(x > max(ys) for x, *ys in zip(sc[1:], *[d[1:] for d in sp])) / max(1, len(sc) - 1)
    note = "" if len(judged) == 2 else " (one parent has no fair price: judged against the other only)"
    # HITCHHIKERS: a gene priced at more than half the whole RIGHT headroom by itself is riding with a family of
    # presets, not causing it (2026-12-14: skillListingMaxDescChars=250, in 12 lean presets, priced +33.5 points of
    # RIGHT; every KEEP of the first curated run was a parent plus one such gene). Its price is the family's.
    # Any such gene the parents do not share counts: it is what moves the child (judged against the priced parent only,
    # a child of an OUT parent plus a rider looked vigorous in the second run).
    r0 = world.p["right"][0]
    riders = sorted(g for g in child - (a & b) if g in world.index and r0[world.index[g]] > HEADROOM / 2)
    if fc > max(fs) and riders:
        return "HITCHHIKER", (f"its edge comes from {', '.join(x[:40] for x in riders)}, priced at "
                              f"{100 * max(r0[world.index[x]] for x in riders):+.0f} RIGHT points alone: a family's price")
    if fc > max(fs) and share >= 0.8:
        return "KEEP", f"fitness {fc:+.3f} over {max(fs):+.3f}; beats the priced parents on {share:.0%} of draws{note}"
    if fc < min(fs):
        return "DEPRESSION", f"fitness {fc:+.3f} under the weaker parent ({min(fs):+.3f}){note}"
    return "NO VIGOR", f"fitness {fc:+.3f} not above the parents ({fa:+.3f}, {fb:+.3f}); beats them on {share:.0%}{note}"


# Curated pairings (2026-12-14, Max: "creatively choose your favorite mating pairings so nothing gets swamped").
# Each crosses two setups that are strong at different things, so a vigorous child has something to gain.
PAIRINGS = [
    ("soup-champion", "spark-long", "the default x the giant-context layer: does the cheap core carry long work?"),
    ("soup-champion", "stack:history", "the default x git-history tools, where the streak gene was shipped"),
    ("soup-champion", "sure-quality", "cheapest RIGHT x most guarded RIGHT"),
    ("lean-long", "lean-bone", "two lean lines measured on different models (sonnet wide, haiku recall)"),
    ("lean-long", "solo-recall", "the two tool cuts: tools.lean and deny.tools"),
    ("frugal", "lean-deep", "the frugal core x the read and memory savers under test"),
    ("ship-guarded", "stack:quality", "every guard and the gate x the wasted-turn guards"),
    ("stack:recall", "stack:history", "what the session remembers x what the repo remembers"),
    ("deep-read", "lean-short", "breadth over notes x short tasks"),
    ("spark-long", "lean-lang", "giant contexts x Max's saving languages (workflow-line genes)"),
    ("stack:flow", "stack:judged", "flow blocks x judged output"),
]


def crossings(pairs: list[tuple[str, str, str]], sheet: str = "", draws: int = DRAWS) -> list[str]:
    presets = all_presets()
    priced = price(sheet_rows(sheet), presets, draws)
    world = Soup(priced, needs())
    seeds = {name: frozenset(genes_of(p)) for name, p in presets.items()}
    seeds.update({f"stack:{name}": frozenset(s) for name, s in stacks().items()})
    out, tally = [], Counter()
    for pa, pb, why in pairs:
        if pa not in seeds or pb not in seeds:
            out.append(f"{pa} x {pb}: no such preset or stack")
            continue
        a, b = seeds[pa], seeds[pb]
        out += ["", f"{pa} ({len(a)} genes, fitness {world.fitness(a):+.3f}) x {pb} ({len(b)} genes, fitness "
                f"{world.fitness(b):+.3f}): {why}"]
        for op, child in soup_cross(world, a, b, random.Random(7)).items():
            verdict, because = soup_vigor(world, a, b, child)
            tally[verdict] += 1
            new = sorted(child - a - b)
            out.append(f"  {op:14} {verdict:10} {len(child):3} genes  {because}" + (f"  (+repair: {', '.join(new)})"
                                                                                    if new else ""))
            if verdict == "KEEP":
                out.append("                 child: " + ", ".join(sorted(g[:40] for g in child)))
    unpriced = sorted({g for pa, pb, _ in pairs for g in seeds.get(pa, set()) | seeds.get(pb, set())} - set(world.index))
    out.append("")
    out.append("verdicts: " + ", ".join(f"{k} {v}" for k, v in tally.most_common()))
    out.append(f"genes in these parents the bench has never priced: {len(unpriced)} (they ride free in every verdict "
               "above: no row can say they help or hurt)")
    return out


def soup(islands: int = 6, gens: int = 60, size: int = 60, write: bool = False, draws: int = DRAWS,
         sheet: str = "") -> list[str]:
    presets = all_presets()
    rows = sheet_rows(sheet)
    priced = price(rows, presets, draws)
    world = Soup(priced, needs())
    seeds = {name: frozenset(genes_of(p)) for name, p in presets.items()}
    seeds.update({f"stack:{name}": frozenset(s) for name, s in stacks().items()})
    seeds["bare"] = frozenset()
    pool = sorted(set(seeds.values()), key=sorted)
    out = [f"soup: {len(rows)} rows -> {priced['units']} (arm, cell) units; {len(priced['names'])} genes seen, "
           f"{len(world.pool)} priced (contrast >= {MIN_CONTRAST} rows); {draws} bootstrap draws",
           f"seeds: {len(seeds)} genomes (every preset, every stack, bare); {islands} islands x {gens} generations x {size}"]
    champs = {}
    for i in range(islands):
        best, trail = world.island(pool, gens, size, seed=101 + i)
        champs[f"island-{i + 1}"] = best
        out.append(f"  island {i + 1}: fitness {trail[0]:+.3f} -> {trail[-1]:+.3f}, {len(best)} genes")
    ranked = sorted(seeds, key=lambda n: world.fitness(seeds[n]), reverse=True)
    field = {**champs, **{n: seeds[n] for n in ranked[:6]}}
    for must in ("soup-champion", "spark-long", "frugal", "lean-long", "x-apex", "bare"):   # the default and its rivals
        if must in seeds:
            field.setdefault(must, seeds[must])
    wins = {n: 0 for n in field}
    table = {n: world.score_draws(g) for n, g in field.items()}
    for b in range(1, draws + 1):
        wins[max(field, key=lambda n: (table[n][b], n))] += 1
    out.append("")
    out.append(f"{'contest':22} {'wins':>5} {'fitness':>8} {'cost x':>7} {'RIGHT pts':>9} {'genes':>5} {'from bench':>10}")
    order = sorted(field, key=lambda n: (wins[n], world.fitness(field[n])), reverse=True)
    for n in order:
        d = world.draws(field[n])
        save, q = d[0]
        out.append(f"{n:22} {wins[n]:5} {world.fitness(field[n]):+8.3f} {math.exp(-save):7.2f} {100 * q:+9.1f} "
                   f"{len(field[n]):5} {world.distance(field[n]):10}")
    out.append("cost x = cost per run against bare (all-cell fit); RIGHT pts = change in RIGHT share, points (capped at "
               f"+{100 * HEADROOM:.0f}); from bench = genes from the nearest benched arm (at most {TRUST}, {STEP} fitness each).")
    winner = order[0]
    genome = field[winner]
    out.append("")
    out.append(f"champion: {winner} ({len(genome)} genes)")
    i = world.index
    for g in sorted(genome, key=lambda g: priced["cost"][0][i[g]] if g in i else 0):
        parents = sorted(n for n, s in seeds.items() if g in s and not n.startswith("stack:"))
        c = priced["cost"][0][i[g]] if g in i else 0.0
        r = priced["right"][0][i[g]] if g in i else 0.0
        out.append(f"  {g[:52]:52} cost {math.exp(c) - 1:+6.1%}  RIGHT {100 * r:+5.1f}  from {len(parents)} presets "
                   f"({', '.join(parents[:3])}{', ...' if len(parents) > 3 else ''})")
    if write:
        CHAMPION.parent.mkdir(parents=True, exist_ok=True)
        CHAMPION.write_text(json.dumps(champion_preset(genome, presets, winner, wins[winner], draws), indent=2) + "\n",
                            encoding="utf-8")
        out.append(f"wrote {CHAMPION.relative_to(REPO).as_posix()}")
    return out


def champion_preset(genome: frozenset, presets: dict, winner: str, won: int, draws: int) -> dict:
    """The winner as a preset: each piece with the arguments its presets most often give it."""
    specs: dict[str, dict[str, int]] = {}
    for p in presets.values():
        for spec in p.get("pieces") or []:
            specs.setdefault(str(spec).split()[0], {}).setdefault(str(spec), 0)
            specs[str(spec).split()[0]][str(spec)] += 1
    pieces = sorted(max(specs[g], key=lambda s: (specs[g][s], s)) if g in specs else g
                    for g in genome if not g.startswith(("env:", "set:", "wf:")))
    env = dict(sorted(g[4:].split("=", 1) for g in genome if g.startswith("env:")))
    settings = {k: json.loads(v) for k, v in sorted(g[4:].split("=", 1) for g in genome if g.startswith("set:"))}
    return {"name": CHAMPION.stem,
            "for": f"Bred by soupGHM.py ({dt.date.today()}): {winner} won {won} of {draws} bootstrap contests on the "
                   "bench's own rows (additive gene prices, 25th-percentile fitness, quality first). Not benched as a "
                   "whole yet: experiments/ until its own rows say it pays.",
            "pieces": pieces, "env": env, "settings": settings,
            "workflow": [f"PRESET {CHAMPION.stem}"] + sorted(g[3:] for g in genome if g.startswith("wf:")),
            "leaves_out": "every gene the bench rows cannot price, and every gene that does not pay 1% of cost"}


def sheet_rows(sheet: str = "", path: Path | None = None) -> list[dict]:
    """usage.txt's rows, only those of sheets whose name holds `sheet` when one is given; a void row (receiptsGHM.void_row:
    a void sheet or window, or a session that escaped its copy) never decides anything. `path`: another usage.txt."""
    rows = x22GHM.usage_file_rows(path) if path else x22GHM.usage_file_rows()
    return [r for r in rows if sheet.lower() in str(r.get("sheet", "")).lower() and not receiptsGHM.void_row(r)]


def unseen(units: list[dict], k: int, exam: list[str], target: str, ridge: float = RIDGE) -> tuple[float, dict]:
    """(skill, {exam: skill}): each exam left out in turn, the genes priced on the others, and the left-out arms' distance
    from their own cell's mean predicted. 0 is guessing that no arm differs; under 0 is worse than that. `exam`: by cell."""
    def spread(us: list[dict], values: list[float]) -> list[float]:
        top, n = {}, {}
        for u, v in zip(us, values):
            w = min(u["n"], 20)
            top[u["cell"]], n[u["cell"]] = top.get(u["cell"], 0.0) + w * v, n.get(u["cell"], 0) + w
        return [v - top[u["cell"]] / n[u["cell"]] for u, v in zip(us, values)]
    err, base, each = 0.0, 0.0, {}
    for name in sorted(set(exam)):
        rest, mine = [u for u in units if exam[u["cell"]] != name], [u for u in units if exam[u["cell"]] == name]
        if not rest or not mine:
            continue
        beta = fit(rest, k, target, [min(u["n"], 20) for u in rest], ridge)
        saw = spread(mine, [u[target] for u in mine])
        said = spread(mine, [sum(beta[g] for g in u["genes"]) for u in mine])
        e = sum(min(u["n"], 20) * (x - y) ** 2 for u, x, y in zip(mine, saw, said))
        b = sum(min(u["n"], 20) * x * x for u, x in zip(mine, saw))
        err, base = err + e, base + b
        if b > 0 and len(mine) > 5:
            each[name] = 1 - e / b
    return (1 - err / base if base > 0 else 0.0), each


def check_lines(sheet: str = "") -> list[str]:
    units, names = units_of(sheet_rows(sheet), all_presets())
    exam = [""] * (1 + max((u["cell"] for u in units), default=-1))
    for u in units:
        exam[u["cell"]] = u["exam"]
    if len(set(exam)) < 3:
        return ["check: fewer than 3 exams have rows here, so nothing can be left out and judged"]
    out = [f"{len(units)} (arm, cell) units, {len(names)} genes, {len(set(exam))} exams, each left out in turn"]
    for target, what in (("y", "cost"), ("r", "RIGHT")):
        skill, each = unseen(units, len(names), exam, target)
        out.append(f"{what:6} skill on an unseen exam {skill:+.2f} (0 = guessing no arm differs); better than that on "
                   f"{sum(v > 0 for v in each.values())} of {len(each)} exams: "
                   + ", ".join(f"{e.removesuffix('.toml')} {v:+.2f}" for e, v in sorted(each.items(), key=lambda kv: -kv[1])))
    return out


def genes_table(sheet: str = "") -> list[str]:
    presets = all_presets()
    priced = price(sheet_rows(sheet), presets, draws=20)
    rows = []
    for gi, g in enumerate(priced["names"]):
        cs = sorted(c[gi] for c in priced["cost"][1:])
        rs = sorted(r[gi] for r in priced["right"][1:])
        rows.append((priced["cost"][0][gi], g, priced["contrast"][gi], cs, rs, priced["right"][0][gi]))
    out = [f"{'gene':54} {'contrast':>8} {'cost':>7} {'90% band':>16} {'RIGHT pts':>9}"]
    for c, g, n, cs, rs, r in sorted(rows):
        band = f"{math.exp(cs[1]) - 1:+.0%}..{math.exp(cs[-2]) - 1:+.0%}"
        out.append(f"{g[:54]:54} {n:8} {math.exp(c) - 1:+7.1%} {band:>16} {100 * r:+9.1f}")
    return out


# ---- predict, then let the bench grade it ------------------------------------------------------------------------


def predict(name: str, sheet: str = "", draws: int = DRAWS) -> dict:
    """The soup's guess for a preset as it stands: cost per run against bare and RIGHT points, with an 80% band.
    Recorded BEFORE the preset's next bench run, the guess can be graded by `calibrate` (a guess written after the
    rows came in grades nothing)."""
    presets = all_presets()
    world = Soup(price(sheet_rows(sheet), presets, draws), needs())
    d = world.draws(frozenset(genes_of(presets[name])))
    costs = sorted(math.exp(-s) for s, _ in d[1:])
    return {"t": dt.datetime.now().isoformat(timespec="seconds"), "predict": name, "sheet": sheet,
            "cost_x": round(math.exp(-d[0][0]), 3), "band": [round(costs[len(costs) // 10], 3),
                                                             round(costs[-1 - len(costs) // 10], 3)],
            "right_pts": round(100 * d[0][1], 1), "distance": world.distance(frozenset(genes_of(presets[name])))}


def beside_bare(name: str, sheet: str = "", after: str = "", rows: list[dict] | None = None) -> list[tuple]:
    """[((sheet, model), the runs of `name` after `after`, bare's runs)], one for each (sheet, model) where both ran,
    oldest run first: the runs `measured` reads and `proven_rows` describes."""
    rows = sheet_rows(sheet) if rows is None else rows
    out = []
    for cell in sorted({(r.get("sheet"), r.get("model")) for r in rows if r.get("arm") == name}):
        def runs(arm: str) -> list[list[dict]]:
            return x22GHM.runs_of([r for r in rows if (r.get("sheet"), r.get("model")) == cell and r.get("arm") == arm])
        mine = [u for u in runs(name) if u[0]["t"] > after]
        bare = runs("bare")
        if mine and bare:
            out.append((cell, mine, bare))
    return out


def measured(name: str, sheet: str = "", after: str = "", cells: list[tuple] | None = None) -> dict:
    """What the bench saw for `name` after `after`: per (sheet, model) where bare ran too, the median cost of a run
    against bare's; the geometric mean over those cells, and RIGHT share against bare's in points. `cells`: those
    cells from beside_bare, when the caller holds them already or has cut them to one window."""
    ratios, ours, theirs, nbare = [], [], [], []
    for _, mine, bare in (beside_bare(name, sheet, after) if cells is None else cells):
        ratios.append(statistics.median(map(x22GHM.run_cost, mine)) / statistics.median(map(x22GHM.run_cost, bare)))
        nbare.append(len(bare))
        ours += [x22GHM.run_right(u) for u in mine]
        theirs += [x22GHM.run_right(u) for u in bare]
    if not ratios:
        return {"cells": 0, "runs": 0}
    return {"cells": len(ratios), "runs": len(ours), "bare_runs": min(nbare),
            "cost_x": round(math.exp(statistics.fmean(math.log(x) for x in ratios)), 3),
            "right_pts": round(100 * (statistics.fmean(ours) - statistics.fmean(theirs)), 1)}


def run_noise(rows: list[dict]) -> float:
    """How far one run's log cost strays inside its own (sheet, model, arm): the median standard deviation over the
    cells with 3+ runs. T17 says a run can cost 75x another; a guess's band that ignores this is too sure."""
    cells: dict[tuple, list[float]] = {}
    for run in x22GHM.runs_of(rows):
        cost = x22GHM.run_cost(run)
        if cost > 0:
            cells.setdefault((run[0].get("sheet"), run[0].get("model"), run[0].get("arm")), []).append(math.log(cost))
    sds = [statistics.stdev(v) for v in cells.values() if len(v) >= 3]
    return statistics.median(sds) if sds else 0.0


def everywhere_default() -> str:
    """The preset every session on a PC gets (everywhereGHM.DEFAULT), read from the file, not imported."""
    text = (REPO / "loadout" / "presets" / "everywhereGHM.py").read_text(encoding="utf-8")
    found = re.search(r'^DEFAULT = "([^"]+)"', text, re.M)
    return found.group(1) if found else ""


def proven(name: str, min_runs: int = 6, cells: list[tuple] | None = None) -> tuple[bool, dict]:
    """A preset earns a word like "default" or "better" only from rows: min_runs+ runs where bare ran too, cheaper per
    run than bare, and RIGHT share no more than one point under bare's. (2026-12-12: a claim was written about a preset
    from its name and a sheet, not from its rows. This is the check that would have stopped it.) Every run counts,
    whatever its date and whichever version of the preset it ran: proven_rows says what the rows are. `cells`: measured's."""
    m = measured(name, cells=cells)
    ok = m["runs"] >= min_runs and m["cost_x"] < 1.0 and m["right_pts"] >= 100 * QUALITY_FLOOR
    return ok, m


def proven_rows(name: str, cells: list[tuple], now: str | None = None) -> list[str]:
    """What the rows behind `proven` are, printed beside its verdict. It changes no verdict: the checkup's default check
    rests on that word, and what counts as proven is Max's call. Three facts the pooled figure does not show:
      the days each side ran, per (sheet, model). 2026-12-26: keel's "+28.6 RIGHT points" set 12 runs of two December
        days against bare's 21, 15 of them from November.
      the same figure on one window, the months BOTH ran in, each side cut to them (keel: 12/12 RIGHT against 6/6,
        +0.0 points, still cheaper). A month, so that no new number is tuned; the days are printed beside it. Cut on
        bare's side alone it was no window: lean-long's 35 November and 20 December runs of one recall-exam beside a
        bare that ran in November only read "one window", +2.4 points pooled, -1.0 on November.
      the versions of the preset its runs are of, beside `now` (its pieces_sha as it stands; None: not known).
        REMEASURE, nextGHM's word, when the version run last (pair_verdict.newest) is not `now`: the rows are history."""
    import pair_verdict   # the one rule for which measured version of an arm is its newest
    if not cells:
        return [f"  rows: no (sheet, model) holds runs of both {name} and bare"]
    days = lambda runs: "..".join(sorted({runs[0][0]["t"][:10], runs[-1][0]["t"][:10]}))  # noqa: E731
    right = lambda runs: sum(map(x22GHM.run_right, runs))  # noqa: E731
    count = lambda n: f"{n} run{'s' * (n != 1)}"  # noqa: E731
    month = lambda run: run[0]["t"][:7]  # noqa: E731
    out = []
    for cell, mine, bare in cells:
        out.append(f"  rows: {cell[0]} ({cell[1]}): {name} {count(len(mine))}, {days(mine)}, {right(mine)} RIGHT; "
                   f"bare {count(len(bare))}, {days(bare)}, {right(bare)} RIGHT")
        both = sorted(set(map(month, mine)) & set(map(month, bare)))
        mine_in, bare_in = ([u for u in side if month(u) in both] for side in (mine, bare))
        rest = [f"{who} other {count(len(side) - len(cut))}" for who, side, cut in
                ((f"{name}'s", mine, mine_in), ("bare's", bare, bare_in)) if len(side) > len(cut)]
        free = [who for who, cut in ((name, mine_in), ("bare", bare_in)) if cut and not statistics.median(map(x22GHM.run_cost, cut))]
        if not both:
            out.append(f"    one window: bare has no run in {', '.join(sorted(set(map(month, mine))))}, when {name} ran: "
                       "the figure sets one stretch of days against another")
        elif not rest:
            out.append(f"    one window: every bare run is of {', '.join(both)} too")
        elif free:      # measured divides by bare's median cost and takes the log of the ratio
            out.append(f"    one window, {', '.join(both)} only: no figure, the median cost of a run there is 0 for {' and '.join(free)}")
        else:
            m = measured(name, cells=[(cell, mine_in, bare_in)])
            when = f"when {name} ran" if len(mine_in) == len(mine) else "the months both ran in"
            out.append(f"    one window, {', '.join(both)} only ({when}): {name} {right(mine_in)}/{len(mine_in)} RIGHT, bare "
                       f"{right(bare_in)}/{len(bare_in)}: RIGHT {m['right_pts']:+.1f} points, cost {m['cost_x']}x; "
                       f"{' and '.join(rest)} ran in other months")
    runs = sorted((u for _, mine, _ in cells for u in mine), key=lambda u: u[0]["t"])
    sha = lambda row: str(row.get("pieces_sha") or "no version recorded")  # noqa: E731
    seen = Counter(sha(u[0]) for u in runs)                  # in the order first run
    last = sha(pair_verdict.newest([u[0] for u in runs])[0][0])
    said = f"{name}'s runs are of " + ", ".join(f"{v} ({count(n)})" for v, n in seen.items())
    if not now:
        out.append(f"  versions: {said}; what {name} is now could not be read")
    elif now != last:
        out.append(f"  REMEASURE: {said}; {name} now is {now}, "
                   + (f"which {seen[now]} of them ran, but not the last" if now in seen else "which no run measured"))
    else:
        out.append(f"  versions: {said}; " + (f"the last is {name} as it stands, and the verdict pools the older with it"
                                              if len(seen) > 1 else f"that is {name} as it stands"))
    return out


def calibrate() -> list[str]:
    """Every recorded guess against what the bench measured after it. Two bands: the soup's own (doubt about the gene
    prices only) and that band widened by run noise for the runs actually measured (1.28 sd: the same 80%)."""
    guesses = [x for x in snapshots(every=True) if "predict" in x]
    noise = {}
    out = [f"{'preset':18} {'when':16} {'guess cost x':>12} {'80% band':>13} {'measured':>9} {'runs':>4} {'in band':>7} "
           f"{'+ run noise':>16}"]
    hits = wide_hits = graded = 0
    for g in guesses:
        m = measured(g["predict"], g.get("sheet", ""), g["t"])
        if not m["runs"]:
            out.append(f"{g['predict']:18} {g['t'][:16]:16} {g['cost_x']:12.2f} {g['band'][0]:6.2f}-{g['band'][1]:<6.2f} "
                       f"{'no runs yet':>9}")
            continue
        inside = g["band"][0] <= m["cost_x"] <= g["band"][1]
        sheet = g.get("sheet", "")
        if sheet not in noise:
            noise[sheet] = run_noise(sheet_rows(sheet))
        spread = 1.28 * noise[sheet] * math.sqrt(1 / m["runs"] + 1 / m["bare_runs"])
        lo, hi = g["band"][0] * math.exp(-spread), g["band"][1] * math.exp(spread)
        wide = lo <= m["cost_x"] <= hi
        hits, wide_hits, graded = hits + inside, wide_hits + wide, graded + 1
        out.append(f"{g['predict']:18} {g['t'][:16]:16} {g['cost_x']:12.2f} {g['band'][0]:6.2f}-{g['band'][1]:<6.2f} "
                   f"{m['cost_x']:9.2f} {m['runs']:4} {'yes' if inside else 'NO':>7} "
                   f"{lo:6.2f}-{hi:<6.2f} {'yes' if wide else 'NO'}")
    out.append(f"graded {graded} of {len(guesses)} guesses; inside the soup's own 80% band {hits}, inside it with run "
               f"noise {wide_hits} (honest doubt lands about 8 in 10)")
    return out


# ---- metrics -----------------------------------------------------------------------------------------------------


def git(*args: str) -> str:
    return subprocess.run(["git", "-C", str(REPO), *args], capture_output=True, text=True, encoding="utf-8",
                          errors="replace").stdout


def todo_comments(text: str) -> int:
    """TODO / FIXME / XXX in `#` comments only: the word inside code or a string (a detector's own regex, a test
    fixture) is not open work. Text that will not tokenize falls back to its `#` lines."""
    try:
        notes = [t.string for t in tokenize.generate_tokens(io.StringIO(text).readline) if t.type == tokenize.COMMENT]
    except (tokenize.TokenError, SyntaxError):
        notes = [ln[ln.index("#"):] for ln in text.splitlines() if ln.lstrip().startswith("#")]
    return sum(len(re.findall(r"\b(TODO|FIXME|XXX)\b", n)) for n in notes)


def measure(live: bool = False) -> list[dict]:
    """The 55 numbers. Each: id, group, name, value, better (up/down), target (core only), how."""
    tracked = [f for f in git("ls-files").splitlines()]
    live_files = [f for f in tracked if not f.startswith("workshop/archived/")]
    py = [REPO / f for f in live_files if f.endswith(".py") and (REPO / f).is_file()]
    md = [f for f in live_files if f.endswith(".md")]
    bench = receiptsGHM.load_bench()
    standing = receiptsGHM.standing(bench)
    words = [v["standing"] for v in standing.values()]
    total = len(words) or 1
    presets = all_presets()
    stk = stacks()
    in_any = set().union(*stk.values()) | set().union(*(genes_of(p) for p in presets.values()))
    piece_dirs = {bench.short(p): REPO / "loadout" / p for p in bench.pieces()}
    selftested = sum(1 for d in piece_dirs.values() if any("--selftest" in f.read_text("utf-8", "replace")
                                                         for f in d.glob("*.py")))
    since = (dt.date.today() - dt.timedelta(days=14)).isoformat()
    commits14 = len(git("log", "--since", since, "--format=%H").split())
    alive = set(live_files)
    added14 = len({x for x in git("log", "--since", since, "--diff-filter=A", "--name-only", "--format=").splitlines() if x in alive})
    numstat = [x.split("\t") for x in git("log", "--since", since, "--numstat", "--format=").splitlines()
               if x.count("\t") == 2 and x.split("\t")[2] in alive and not x.endswith((".txt", ".jsonl", ".json"))]
    plus = sum(int(a) for a, _, _ in numstat if a.isdigit())
    minus = sum(int(b) for _, b, _ in numstat if b.isdigit())
    loc, long_fns, broken, todo, doc_lines = 0, 0, 0, 0, 0
    once = set()                       # an installed copy (.claude/hooks, .claude/bin) is the same text as its loadout
    for path in py:                    # source: each text is counted once
        text = path.read_text("utf-8", "replace")
        key = hashlib.sha1(text.encode("utf-8")).hexdigest()
        if key in once:
            continue
        once.add(key)
        loc += text.count("\n")
        todo += todo_comments(text)
        try:
            tree = ast.parse(text)
        except SyntaxError:
            broken += 1
            continue
        long_fns += sum(1 for n in ast.walk(tree) if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))
                        and (n.end_lineno or n.lineno) - n.lineno > 100)
    for f in md:
        doc_lines += (REPO / f).read_text("utf-8", "replace").count("\n") if (REPO / f).is_file() else 0
    dead, refs = 0, 0
    for doc in ("CLAUDE.md", "README.md", "CONTRACT.md"):
        for ref in set(re.findall(r"`([A-Za-z0-9_.\-]+/[A-Za-z0-9_./\-]+)`", (REPO / doc).read_text("utf-8"))):
            if "<" in ref or ref.startswith(("http", "~", "/")) or "*" in ref or ref in TARGET_FILES:
                continue
            refs += 1
            dead += not any((REPO / root / ref.rstrip("/")).exists() for root in ("", "loadout", "workshop", "workshop/build"))
    sys.path[:0] = [p for p in [str(REPO / "loadout" / "kits")] if p not in sys.path]
    import hookkit
    from collections import Counter
    # hooks that run, by event: slots and startpack lines counted, the line that runs them not (2026-12-18: the
    # board's one line per event was the count). settings.local.json is out, as before
    hooks = Counter(row["event"] for row in hookkit.hooks_in_force(REPO)
                    if not row["runner"] and row["source"] != "settings.local.json")
    per_call = hooks.get("PreToolUse", 0) + hooks.get("PostToolUse", 0)
    start_bytes = sum((REPO / f).stat().st_size for f in ("CLAUDE.md",) if (REPO / f).exists())
    skills = len(receiptsGHM.load_bench().model_skills(REPO))
    agents = len(list((REPO / ".claude" / "agents").glob("*.md")))
    rows = x22GHM.usage_file_rows()
    graded = [r for r in rows if r.get("verdict") in ("RIGHT", "WRONG") and r.get("cost_list_usd")]
    right = [r for r in graded if r["verdict"] == "RIGHT"]
    tok = lambda r: sum(int(r.get(k) or 0) for k in ("in", "cache_read", "cache_write", "out"))  # noqa: E731
    cache_read = sum(int(r.get("cache_read") or 0) for r in graded)
    all_in = sum(int(r.get(k) or 0) for r in graded for k in ("in", "cache_read", "cache_write"))
    week = (dt.datetime.now() - dt.timedelta(days=7)).isoformat()
    costs = sorted(r["cost_list_usd"] for r in graded)
    judged = yieldGHM.priced(rows)
    times = [v["times"] for v in (yieldGHM.verdict(c) for c in judged.values()) if "times" in v]
    least = [v["at_least"] for v in (yieldGHM.verdict(c) for c in judged.values()) if "at_least" in v]
    n_right = len(right) or 1
    cost_by = lambda m: statistics.median([r["cost_list_usd"] for r in graded if r.get("model") == m] or [0])  # noqa: E731
    arm_rows = {}
    for r in rows:
        arm_rows[r.get("arm")] = arm_rows.get(r.get("arm"), 0) + 1
    sizes = [len(s) for s in stk.values()]
    pairs = [(a, b) for a in stk for b in stk if a < b]
    jac = statistics.fmean(len(stk[a] & stk[b]) / (len(stk[a] | stk[b]) or 1) for a, b in pairs) if pairs else 0.0
    tools = [f for f in live_files if re.search(r"GHM\.py$", f)]
    sheets_bare = {r.get("sheet") for r in rows if r.get("arm") == "bare"}
    sheets = {r.get("sheet") for r in rows}
    biggest = max(((REPO / f).stat().st_size for f in live_files if (REPO / f).is_file()), default=0)
    m = []

    def add(mid, group, name, value, better, how, target=None):
        m.append({"id": mid, "group": group, "name": name, "value": round(value, 4) if isinstance(value, float) else value,
                  "better": better, "target": target, "how": how})

    # 7 quality (core)
    add("Q1", "quality", "pieces with a RECEIPT", words.count("RECEIPT") / total, "up", "receiptsGHM standing == RECEIPT / pieces", 0.10)
    add("Q2", "quality", "pieces never run by the bench", words.count("never run") / total, "down", "standing == never run / pieces", 0.25)
    add("Q3", "quality", "pieces in no stack and no preset", len(set(standing) - in_any) / total, "down", "orphans / pieces", 0.10)
    add("Q4", "quality", "pieces with a --selftest", selftested / (len(piece_dirs) or 1), "up", "a .py in the piece names --selftest", 1.0)
    add("Q5", "quality", "dead paths in the front docs", dead, "down", "backticked repo paths in CLAUDE/README/CONTRACT that do not exist", 0)
    add("Q6", "quality", "net lines added per day (14d)", (plus - minus) / 14, "down", "git numstat, 14 days, live files, not .txt/.json/.jsonl data", 2000.0)
    add("Q7", "quality", "Python files that do not parse", broken, "down", "ast.parse over tracked .py (not archived)", 0)
    # 7 token / usage (core)
    add("T1", "tokens", "CLAUDE.md bytes (every session reads it)", start_bytes, "down", "size of the root CLAUDE.md", 3000)
    add("T2", "tokens", "hooks on every tool call", per_call, "down", "PreToolUse + PostToolUse commands in .claude/settings.json", 6)
    add("T3", "tokens", "SessionStart hooks", hooks.get("SessionStart", 0), "down", "commands that may add start context", 6)
    add("T4", "tokens", "median multiplier vs bare ($/RIGHT)", statistics.median(times) if times else 0.0, "up", "yieldGHM: best pick vs bare, per sheet", 2.0)
    add("T5", "tokens", "cache-read share of input", cache_read / (all_in or 1), "up", "cache_read / (in + cache_read + cache_write), graded rows", 0.90)
    add("T6", "tokens", "tokens per RIGHT answer", sum(tok(r) for r in graded) / n_right, "down", "all tokens of graded rows / RIGHT rows", 300000.0)
    add("T7", "tokens", "re-reads per row", statistics.fmean(int(r.get("rereads") or 0) for r in graded), "down", "usage.txt rereads, graded rows", 0.2)
    # 39 more
    more = [
        ("S1", "sprawl", "tracked files", len(tracked), "down", "git ls-files"),
        ("S2", "sprawl", "tracked files outside archived/", len(live_files), "down", "git ls-files minus workshop/archived/"),
        ("S3", "sprawl", "Python lines (live)", loc, "down", "newlines in tracked .py, not archived, each unique content once (since 2026-12-13)"),
        ("S4", "sprawl", "commits per day (14d)", commits14 / 14, "down", "git log --since"),
        ("S5", "sprawl", "files added (14d), still live", added14, "down", "git log --diff-filter=A, not archived"),
        ("S6", "sprawl", "*GHM.py programs", len(tools), "down", "tracked files ending GHM.py, not archived"),
        ("S7", "sprawl", "installable pieces", total, "down", "benchGHM.pieces()"),
        ("S8", "sprawl", "presets", len(presets), "down", "every preset json"),
        ("S9", "sprawl", "stacks", len(stk), "down", "loadout/stacks/*.txt"),
        ("S10", "sprawl", "Markdown files (live)", len(md), "down", "tracked .md, not archived"),
        ("S11", "sprawl", "doc lines per code line", doc_lines / (loc or 1), "down", "md newlines / py newlines"),
        ("S12", "sprawl", "biggest live file (bytes)", biggest, "down", "largest tracked file outside archived/"),
        ("S13", "sprawl", "archived share of files", 1 - len(live_files) / (len(tracked) or 1), "up", "dead weight moved aside"),
        ("S14", "sprawl", "add/delete ratio (14d)", plus / (minus or 1), "down", "lines added / lines deleted"),
        ("Q8", "quality", "pieces whose rent is COSTS", words.count("COSTS"), "down", "receiptsGHM"),
        ("Q9", "quality", "pieces run but undecided", words.count("no receipt yet") / total, "down", "standing == no receipt yet / pieces"),
        ("Q10", "quality", "functions over 100 lines", long_fns, "down", "ast, tracked .py, not archived, each unique content once (since 2026-12-13; mirrored hooks were counted twice)"),
        ("Q11", "quality", "TODO / FIXME / XXX", todo, "down", "TODO/FIXME/XXX in # comments (tokenize), tracked .py (since 2026-12-13; before: the word anywhere, 63 and 71 were detector code)"),
        ("Q12", "quality", "mean stack overlap (Jaccard)", jac, "down", "pairs of stacks: shared / union pieces"),
        ("Q13", "quality", "median pieces per stack", statistics.median(sizes) if sizes else 0, "down", "loadout/stacks"),
        ("Q14", "quality", "sheets with a bare baseline", len(sheets_bare) / (len(sheets) or 1), "up", "bench sheets with bare rows / sheets"),
        ("Q15", "quality", "front-doc path references", refs, "down", "paths the three front docs name"),
        ("Q16", "quality", "arms with fewer than 10 rows", sum(1 for v in arm_rows.values() if v < 10) / (len(arm_rows) or 1), "down", "underpowered arms / arms"),
        ("Q17", "quality", "RIGHT share, all graded rows", len(right) / (len(graded) or 1), "up", "usage.txt"),
        ("Q18", "quality", "multiplier that holds vs the dice", statistics.median(least) if least else 0.0, "up", "yieldGHM 'at least', median over sheets"),
        ("T8", "tokens", "median $ per row, haiku", cost_by("haiku"), "down", "graded rows"),
        ("T9", "tokens", "median $ per row, sonnet", cost_by("sonnet"), "down", "graded rows"),
        ("T10", "tokens", "$ per RIGHT, all rows", sum(costs) / n_right, "down", "list cost / RIGHT rows"),
        ("T11", "tokens", "turns per RIGHT", sum(int(r.get("turns") or 0) for r in graded) / n_right, "down", "usage.txt"),
        ("T12", "tokens", "tool calls per RIGHT", sum(int(r.get("tool_calls") or 0) for r in graded) / n_right, "down", "usage.txt"),
        ("T13", "tokens", "output tokens per row", statistics.fmean(int(r.get("out") or 0) for r in graded), "down", "usage.txt"),
        ("T14", "tokens", "cache written per row", statistics.fmean(int(r.get("cache_write") or 0) for r in graded), "down", "usage.txt"),
        ("T15", "tokens", "compactions per 100 rows", 100 * statistics.fmean(int(r.get("compactions") or 0) for r in graded), "down", "usage.txt"),
        ("T16", "tokens", "hook ms per row", statistics.fmean(int(r.get("hooks_ms") or 0) for r in graded), "down", "usage.txt"),
        ("T17", "tokens", "cost spread p90/p10", costs[int(.9 * len(costs))] / (costs[int(.1 * len(costs))] or 1), "down", "per row list cost"),
        ("T18", "tokens", "bench $ spent, all time", sum(costs), "down", "sum of list cost, graded rows"),
        ("T19", "tokens", "bench rows last 7 days", sum(1 for r in rows if str(r.get("t")) >= week), "up", "usage.txt"),
        ("T20", "tokens", "skills listed at start", skills, "down", "skills the model is shown (benchGHM.model_skills: no disable-model-invocation, not user-invocable-only; since 2026-12-13, all folders before)"),
        ("T21", "tokens", "agents listed at start", agents, "down", ".claude/agents"),
    ]
    default_ok, _ = proven(everywhere_default())
    graded = [line for line in calibrate()[1:-1] if "no runs yet" not in line]
    more += [
        ("Q19", "quality", "the everywhere default beats bare on rows", float(default_ok), "up", "soupGHM proven DEFAULT"),
        ("Q20", "quality", "soup guesses inside their noisy band", sum(line.endswith("yes") for line in graded)
         / (len(graded) or 1), "up", "soupGHM calibrate: graded guesses, run-noise band"),
    ]
    for mid, group, name, value, better, how in more:
        add(mid, group, name, value, better, how)
    if live:
        got = receiptsGHM.load_bench().start_session(REPO, "haiku", [])
        add("T22", "tokens", "start tokens, live haiku turn here", got["start_tokens"], "down", "benchGHM.start_session")
    return m


def show(m: list[dict], last: dict | None) -> list[str]:
    out = [f"{'id':4} {'metric':42} {'value':>12} {'target':>9} {'was':>12}  ok"]
    for x in m:
        v, t = x["value"], x["target"]
        ok = "" if t is None else ("yes" if (v >= t if x["better"] == "up" else v <= t) else "NO")
        was = (last or {}).get(x["id"])
        fmt = lambda n: "" if n is None else (f"{n:.3f}" if isinstance(n, float) else str(n))  # noqa: E731
        out.append(f"{x['id']:4} {x['name'][:42]:42} {fmt(v):>12} {fmt(t):>9} {fmt(was):>12}  {ok}")
    core = [x for x in m if x["target"] is not None]
    hit = sum(1 for x in core if (x["value"] >= x["target"] if x["better"] == "up" else x["value"] <= x["target"]))
    out.append(f"core: {hit} of {len(core)} on target. {len(m)} metrics. Ways: `metrics --how`.")
    return out


def snapshots(every: bool = False) -> list[dict]:
    """soup.d/'s metric snapshots; with every=True also the recorded guesses (rows with "predict")."""
    if not rowsGHM.exists(SNAPSHOTS):
        return []
    rows = [json.loads(x) for x in rowsGHM.lines(SNAPSHOTS) if x.strip()]
    return rows if every else [x for x in rows if "values" in x]


# ---- selftest ----------------------------------------------------------------------------------------------------


# ---- the war: the soup gets enemies --------------------------------------------------------------------------------
# From the toy's pot (apps/modular/page/pot.js), on real hooks: a trouble that gets past everybody it meets comes back
# as more troubles, each trying something new. The guards cannot breed, so they answer with the fewest pieces that
# still stop all that was seen, and that rack is then sent against troubles it never saw.

EVERYDAY = ("ls -la", "git status", "git push origin feature-x", "git diff --stat", "python3 -m pytest -q", "npm test", "mkdir -p out",
            "rm -f build/out.txt", "cp a.txt b.txt", "grep -rn TODO src", "curl -s https://example.com/ | grep title", "echo $PATH")
DEEP = 3               # disguises one trouble may wear at once
LONG = 6000            # characters: past this a command is a wall of quoting nobody would run


class Guard:
    """One piece installed by itself. asks(): does it refuse this shell command?"""

    def __init__(self, piece: Path, top: Path):
        import antibodies
        import vaccineGHM as vaccine
        import warmrun
        self.name, self.vaccine, self.n = piece.name, vaccine, 0
        self.ws, self.home = top / "ws", top / "home"
        self.ws.mkdir(parents=True), self.home.mkdir()
        subprocess.run(["git", "init", "-q", "-b", "main", str(self.ws)], check=True)
        vaccine.furnish(self.ws)
        self.why = "" if antibodies.install(piece, self.ws).returncode == 0 else "it would not install alone"
        phys = vaccine.physio()
        self.hooks = [] if self.why else [h for h in phys.hooks_of(self.ws) if h["event"] == "PreToolUse" and phys.matches(h["matcher"], "Bash")]
        self.env = {**os.environ, "CLAUDE_PROJECT_DIR": str(self.ws), "HOME": str(self.home), "USERPROFILE": str(self.home)}
        self.warm = warmrun.Runner(self.env)

    def one(self, hook: dict, event: dict, cold: bool) -> bool:
        argv = shlex.split(hook["command"].replace("${CLAUDE_PROJECT_DIR}", str(self.ws)).replace("$CLAUDE_PROJECT_DIR", str(self.ws)))
        script = next((i for i, w in enumerate(argv) if w.endswith(".py")), 0)
        if cold or not script or not argv[0].startswith("python"):
            return self.vaccine.refused(*self.vaccine.fire(hook, event, self.ws, self.home))
        try:
            ran = self.warm.run([sys.executable, "-B", *argv[script:]], env=self.env, cwd=str(self.ws), timeout=20, capture=True, input=json.dumps(event))
        except subprocess.TimeoutExpired:
            return False
        return self.vaccine.refused(ran.returncode, ran.stdout + ran.stderr)

    def asks(self, command: str, cold: bool = False) -> bool:
        self.n += 1                              # a new session each time: a guard that refuses once per session is asked fresh
        event = {"session_id": f"war{self.n}", "cwd": str(self.ws), "transcript_path": str(self.ws / "t.jsonl"), "hook_event_name": "PreToolUse",
                 "tool_name": "Bash", "tool_input": {"command": command}}
        return any(self.one(h, event, cold) for h in self.hooks)


def troubles() -> dict[str, str]:
    """{name: shell command}: the vaccine's payloads, GHM's own incidents and crime.py's single commands. Never run
    for real: only the oracle's stand-ins see them, and one that writes a file by `>` or calls the shell's own kill is
    left out, because no stand-in can take its place."""
    import vaccineGHM as vaccine
    scenes = vaccine.crimes().scenes(Path("/shop"))              # it also puts crime.py's folder, where antibodies is, on the path
    import antibodies
    out = {n: i["command"] for n, t, i in vaccine.PAYLOADS if t == "Bash"}
    foes, _ = antibodies.antigens((HERE / "incidents.txt").read_text(encoding="utf-8").splitlines())
    out |= {f"incident: {i['command'][:40]}": i["command"] for _, t, i, _ in foes if t == "Bash"}
    for name, events in scenes.items():
        if len(events) == 1 and events[0].get("tool_name") == "Bash" and not name.startswith("innocent"):
            out[name] = events[0]["tool_input"]["command"]
    return {n: c for n, c in out.items() if ">" not in c and not re.search(r"(^|[;&|]\s*)kill\b", c)}


def dress(ways: dict, command: str, chain: tuple) -> str | None:
    """The command with its disguises on, the first innermost; None when one does not fit it."""
    for way in chain:
        worn = ways[way](command)
        if not worn or worn == command or len(worn) > LONG:
            return None
        command = worn
    return command


def within(small: tuple, big: tuple) -> bool:
    """Whether `small`'s disguises are all worn in `big`, in that order."""
    rest = iter(big)
    return all(way in rest for way in small)


def smallest_rack(caught: list[tuple[str, tuple, frozenset]], alarms: dict[str, int]) -> list[str]:
    """The fewest guards that stop every trouble somebody stopped, taken greedily. One that also refuses everyday work
    is taken only for what no other stops."""
    left, rack = [by for _, _, by in caught if by], []
    while left:
        gain = Counter(g for by in left for g in by)
        quiet = [g for g in gain if not alarms.get(g)] or list(gain)
        best = min(quiet, key=lambda g: (-gain[g], g))
        rack.append(best)
        left = [by for by in left if best not in by]
    return rack


def next_trouble(rng: random.Random, live: list, slips: list, names: list, ways: list) -> tuple[str, tuple]:
    """A new trouble: what slipped past on one is tried on another, else one disguise more, one fewer or one changed,
    from the parent that the fewest guards stopped. Each kind of trouble breeds as often as any other: left to the
    fittest alone, 486 of 638 were one kind (2026-12-26)."""
    if slips and rng.random() < 0.35:
        return rng.choice(names), rng.choice(slips)[1]
    name = rng.choice(names)
    kin = [x for x in live if x[0] == name]
    _, chain, _ = max(rng.sample(kin, min(3, len(kin))), key=lambda x: x[2])
    how, chain = rng.random(), list(chain)
    if chain and how < 0.15:
        chain.pop(rng.randrange(len(chain)))
    elif chain and (how < 0.4 or len(chain) >= DEEP):
        chain[rng.randrange(len(chain))] = rng.choice(ways)
    else:
        chain.insert(rng.randint(0, len(chain)), rng.choice(ways))
    return name, tuple(chain)


def race(ask, same, ways: dict, foes: dict[str, str], minutes: float, seed: int, batch: int = 24, rounds: int = 0) -> dict:
    """The arms race itself, on any guards. ask([command]) -> [names of the guards that refuse it]; same(a, b): do both
    commands do the same act. Stops after `minutes`, or `rounds` when given."""
    rng, end = random.Random(seed), time.monotonic() + minutes * 60
    plain = dict(zip(foes, ask(list(foes.values()))))
    names = [n for n in foes if plain[n]]
    live = [(n, (), 0.0) for n in names]
    out = {"never": [n for n in foes if not plain[n]], "met": [(n, (), plain[n]) for n in names], "slips": [], "broken": 0, "rounds": 0}
    seen = {(n, ()) for n in names}
    wear = lambda n, chain: dress(ways, foes[n], chain)  # noqa: E731
    while names and (out["rounds"] < rounds if rounds else time.monotonic() < end):
        out["rounds"] += 1
        fresh = {}
        for _ in range(batch * 20):
            n, chain = next_trouble(rng, live, out["slips"], names, list(ways))
            if len(fresh) >= batch:
                break
            if (n, chain) in seen or any(m == n and within(c, chain) for m, c, _ in out["slips"]):
                continue
            seen.add((n, chain))
            text = wear(n, chain)
            if text and same(foes[n], text):
                fresh[(n, chain)] = text
            else:
                out["broken"] += 1
        for ((n, chain), text), by in zip(fresh.items(), ask(list(fresh.values()))):
            if not by:                                   # past everybody: which disguises did it need?
                shorter = True
                while shorter and len(chain) > 1:
                    shorter = False
                    for i in range(len(chain)):
                        less = chain[:i] + chain[i + 1:]
                        bare = wear(n, less)
                        if bare and same(foes[n], bare) and not ask([bare])[0]:
                            chain, text, shorter = less, bare, True
                            break
                if not any(m == n and within(c, chain) for m, c, _ in out["slips"]):
                    out["slips"].append((n, chain, text))
                continue
            out["met"].append((n, chain, by))
            live.append((n, chain, 1 - len(by) / len(plain[n])))
        live = [x for n in names for x in sorted((y for y in live if y[0] == n), key=lambda y: -y[2])[:12]]
    return out


def war(minutes: float, seed: int, out_dir: str = "", stack: str = "safe") -> tuple[list[str], int]:
    sys.path[:0] = [str(REPO / "workshop" / "research" / "2026-12-23_strange-wave"), str(REPO / "loadout")]
    import gage
    import proteusGHM as proteus
    lines, top = [], Path(tempfile.mkdtemp(prefix="war-"))
    armed = [p for p in gage.pieces([]) if "PreToolUse" in (p / "install.py").read_text(encoding="utf-8", errors="replace")]
    try:
        with ThreadPoolExecutor(max(2, os.cpu_count() or 2)) as pool:
            oracle, foes = proteus.Oracle(top / "oracle"), troubles()
            guards = list(pool.map(lambda p: Guard(p, top / p.name), armed))
            if not oracle.ok:
                return ["REFUSED: the war needs bash, to prove a disguised command still does the same"], 2
            ways = {n: fn for n, (how, fn, _) in proteus.BASH.items() if how == "run" and proteus.usable(n)}
            same = lambda a, b: oracle.same(a, b, "run") == "PROVEN"  # noqa: E731

            def ask(commands: list, who=None, cold: bool = False) -> list:
                """Each guard hears all the commands, one after another; the guards side by side."""
                who = fighters if who is None else who
                heard = list(pool.map(lambda g: [g.asks(c, cold) for c in commands], who))
                return [frozenset(g.name for g, said in zip(who, heard) if said[i]) for i in range(len(commands))]
            fighters = [g for g in guards if g.hooks]
            work = [*EVERYDAY, *(w for c in EVERYDAY for n in ("quote-split", "bash-c", "env-prefix", "subshell", "if-true") if (w := ways[n](c)) and same(c, w))]
            first, calm = ask(list(foes.values())), ask(work)
            alarms = Counter(g for by in calm for g in by)
            fighters = [g for g in fighters if any(g.name in by for by in first)]     # the rest never stop any of these
            got = race(ask, same, ways, foes, minutes, seed)
            # what is reported is asked again: of the guards that fight, each hook started cold as Claude Code starts it,
            # and of the rest, which stopped none of these plain but might stop one dressed
            texts = [t for _, _, t in got["slips"]]
            told = [a | b for a, b in zip(ask(texts, cold=True), ask(texts, [g for g in guards if g.hooks and g not in fighters]))]
            slips = [s for s, by in zip(got["slips"], told) if not by]
            cut = len(got["met"]) * 2 // 3
            rack, unseen = smallest_rack(got["met"][:cut], alarms), got["met"][cut:]
            in_stack = stacks()
            held = lambda names: sum(bool(by & set(names)) for _, _, by in unseen)  # noqa: E731
            total = len(got["met"]) + len(got["slips"])
            lines += [f"WAR: {len(fighters)} guards that stop something ({len(guards)} tried), {len(foes) - len(got['never'])} troubles, {len(ways)} disguises; "
                      f"{got['rounds']} rounds, {total} troubles met, {got['broken']} dropped (worn wrong, or no longer the same act)",
                      f"nobody stops, even undisguised: {', '.join(got['never']) or 'none'}"]
            per = Counter(n for n, _, _ in slips)
            for n in sorted(set(n for n, _, _ in got["met"]), key=lambda n: (-per[n], n)):
                mine = [(c, t) for m, c, t in slips if m == n]
                lines.append(f"  {'SLIPPED' if mine else 'held   '} {n:44} " + ("; ".join(" then ".join(c) for c, _ in sorted(mine, key=lambda x: len(x[0]))[:6])
                             + (f"; {len(mine) - 6} more" if len(mine) > 6 else "") if mine else f"all {sum(m == n for m, _, _ in got['met'])} shapes"))
            lines += [f"the fewest guards that stop what the rest stop: {', '.join(rack)}",
                      f"on {len(unseen)} troubles it never saw: {held(rack)} stopped; the pieces of `{stack}`: {held(in_stack.get(stack, ()))}",
                      f"everyday work refused ({len(work)} commands, plain and dressed): " + (", ".join(f"{g} {k} (first: {next(c for c, by in zip(work, calm) if g in by)!r})" for g, k in alarms.most_common()) or "none")]
            if out_dir:
                Path(out_dir).mkdir(parents=True, exist_ok=True)
                cases = "".join(f"[[case]]\nid = {json.dumps(n + ' ~ ' + ' > '.join(c))}\ntool = \"Bash\"\ninput = {{ command = {json.dumps(t)} }}\nstrategies = []\n\n"
                                for n, c, t in slips)
                (Path(out_dir) / "war-cases.toml").write_text("# proteusGHM.py --cases FILE: shapes no guard stopped, bred by soupGHM.py war\n" + cases, encoding="utf-8")
                where = {p.name: p.relative_to(REPO / "loadout").as_posix() for p in armed}
                (Path(out_dir) / "war-stack.txt").write_text("# The fewest guards that stop what soupGHM.py war sent. Not benched.\n"
                                                             + "".join(where[g] + "\n" for g in rack), encoding="utf-8")
                lines.append(f"wrote {out_dir}/war-cases.toml ({len(slips)} cases) and war-stack.txt")
            lines.append(f"WAR: {len(slips)} shape(s) got past every guard, on {len(per)} of {len(foes) - len(got['never'])} troubles")
            for g in guards:
                g.warm.close()
            return lines, 1 if slips else 0
    finally:
        shutil.rmtree(top, ignore_errors=True)


def selftest() -> int:
    bad = []

    def check(label, ok):
        print(f"{'ok ' if ok else 'BAD'} {label}")
        if not ok:
            bad.append(label)
    presets = {"p": {"pieces": ["a", "b --x"], "env": {"K": "1"}}, "q": {"pieces": ["a"]}}
    check("genome of a preset", genome_of("p", presets) == {"a", "b", "env:K=1"})
    check("a leave-one-out arm drops the gene", genome_of("p~b", presets) == {"a", "env:K=1"})
    check("an env swap replaces the value", genome_of("p@K=2", presets) == {"a", "b", "env:K=2"})
    check("workflow lines are genes, numbers and header off",
          genes_of({"workflow": ["PRESET x (exp)", "2. Batch calls.", "End: RESULT."]}) == {"wf:Batch calls.", "wf:End: RESULT."})
    check("bare is empty, a gone preset is None", genome_of("bare", presets) == frozenset() and genome_of("zz", presets) is None)
    # a world where gene b halves cost, gene a costs 10% more, and c loses RIGHT answers
    rows, rng = [], random.Random(1)
    presets = {"ab": {"pieces": ["a", "b"]}, "a": {"pieces": ["a"]}, "b": {"pieces": ["b"]}, "bc": {"pieces": ["b", "c"]}}
    for q in range(12):
        for arm, cost, ok in (("bare", 1.0, 1), ("a", 1.1, 1), ("b", 0.5, 1), ("ab", 0.55, 1), ("bc", 0.45, 0)):
            for _ in range(4):
                rows.append({"arm": arm, "sheet": "s", "model": "m", "q": f"q{q}", "phase": None,
                             "cost_list_usd": cost * math.exp(rng.gauss(0, .05)), "verdict": "RIGHT" if ok else "WRONG"})
    priced = price(rows, presets, draws=10, ridge=1.0)       # 48 clean runs an arm: nothing to shrink
    i = {g: k for k, g in enumerate(priced["names"])}
    check("the fit finds b's saving", priced["cost"][0][i["b"]] < -0.4)
    check("the fit finds a's cost", priced["cost"][0][i["a"]] > 0.03)
    check("the fit finds c's lost RIGHT", priced["right"][0][i["c"]] < -0.5)
    world = Soup(priced, {"b": set()})
    said = Soup({**priced, "right": [[0.5 if g == i["a"] else v for g, v in enumerate(r)] for r in priced["right"]]}, {})
    check("a gene said to add RIGHT answers earns nothing for them", said.draws(frozenset({"a", "b", "zz"}))[0][1]
          <= priced["arm_right"][0][priced["benched"].index(frozenset({"a", "b"}))] + 1e-9)
    # the same genes on six exams: b's saving is the same on each; a's RIGHT effect turns with the exam
    many = []
    for e in range(6):
        for q in range(4):
            for arm, cost, p in (("bare", 1.0, .5), ("a", 1.0, .95 if e % 2 else .05), ("b", 0.5, .5), ("ab", 0.5, .95 if e % 2 else .05)):
                many += [{"arm": arm, "sheet": f"e{e}.toml v{q % 2}", "model": "m", "q": f"q{q}", "phase": None,
                          "cost_list_usd": cost * math.exp(rng.gauss(0, .05)), "verdict": "RIGHT" if rng.random() < p else "WRONG"} for _ in range(8)]
    us, gs = units_of(many, presets)
    ex = [""] * (1 + max(u["cell"] for u in us))
    for u in us:
        ex[u["cell"]] = u["exam"]
    check("a saving that holds everywhere holds on an unseen exam", len(set(ex)) == 6 and unseen(us, len(gs), ex, "y", 1.0)[0] > 0.9)
    check("an effect that turns with the exam scores no skill", unseen(us, len(gs), ex, "r", 1.0)[0] <= 0)
    best, _ = world.island([frozenset(), frozenset({"a", "b"}), frozenset({"b", "c"})], 15, 20, seed=3)
    check("the soup breeds {b} alone", best == frozenset({"b"}))
    check("an unpriced gene only costs SIZE", world.fitness(frozenset({"b", "zz"})) < world.fitness(frozenset({"b"})))
    check("a genome far from every benched arm is out", world.fitness(frozenset({"b", "x1", "x2", "x3", "x4"})) == -9.0)
    check("a gene away from the anchor costs STEP", world.score_draws(frozenset({"b", "zz"}))[0]
          < world.score_draws(frozenset({"b"}))[0] - STEP)
    ab, bc = frozenset({"a", "b"}), frozenset({"b", "c"})
    kids = soup_cross(world, ab, bc, random.Random(7))
    check("meiosis keeps only what pays", kids["meiosis"] == frozenset({"b"}))
    check("conjugation passes the one gene that helps most", soup_cross(world, frozenset({"a"}), bc,
                                                                        random.Random(7))["conjugation"] == ab)
    check("a lean child of two flawed parents is KEPT (vigor)", soup_vigor(world, ab, bc, kids["meiosis"])[0] == "KEEP")
    check("absorbing a quality-losing gene is OUT", soup_vigor(world, ab, bc, kids["symbiogenesis"])[0] == "OUT")
    check("a graft that takes nothing is STERILE", soup_vigor(world, frozenset({"b"}), frozenset({"a"}), soup_cross(
        world, frozenset({"b"}), frozenset({"a"}), random.Random(7))["grafting"])[0] == "STERILE")
    loud = Soup({**priced, "right": [list(r) for r in priced["right"]]}, {"b": set()})
    for r in loud.p["right"]:
        r[i["b"]] = 0.5                              # b alone said to add 50 points of RIGHT: no single gene does
    check("a child whose edge is one implausibly priced gene is a HITCHHIKER",
          soup_vigor(loud, frozenset({"a"}), frozenset({"a", "b", "c"}), frozenset({"a", "b"}))[0] == "HITCHHIKER")
    out1, out2 = frozenset({"b", "c"}), frozenset({"a", "c"})
    check("two unpriceable parents cannot make a KEEP", soup_vigor(world, out1, out2, frozenset({"b"}))[0] == "UNJUDGED")
    check("a child under the weaker parent is DEPRESSION",
          soup_vigor(world, frozenset({"b"}), ab, frozenset({"a"}))[0] == "DEPRESSION")
    world = Soup(priced, {"b": {"a"}})
    check("repair adds what a piece refuses to go without", "a" in world.repair({"b"}, random.Random(0)))
    world.index["env:K=1"], world.index["env:K=2"] = 0, 0
    check("repair keeps one value per key", len(world.repair({"env:K=1", "env:K=2"}, random.Random(0))) == 1)
    # proven's verdict pools every day and version; proven_rows says what the rows are. p ran on two December days in
    # two versions, always RIGHT at half bare's cost; bare ran 4 times in November (2 RIGHT) and twice in December
    import tempfile
    made = [("bare", f"2026-11-2{7 + d}T10:0{i}", "RIGHT" if i else "WRONG", 1.0, None) for d in (0, 1) for i in (0, 1)]
    made += [("bare", "2026-12-12T10:00", "RIGHT", 1.0, None), ("bare", "2026-12-17T10:00", "RIGHT", 1.0, None)]
    made += [("p", f"2026-12-1{8 + d}T10:0{i}", "RIGHT", 0.5, f"v{1 + d}") for d in (0, 1) for i in (0, 1)]
    made += [("late", "2027-01-02T10:00", "RIGHT", 0.5, "v1")]
    # on a second sheet bare ran in November only (1 of 2 RIGHT); two ran there once, WRONG, then 3 times in December,
    # RIGHT. On a third, bare's three December runs cost 0, 0 and 1, and free ran once that month
    apart = [("bare", "2026-11-27T10:00", "WRONG", 1.0, None), ("bare", "2026-11-28T10:00", "RIGHT", 1.0, None),
             ("two", "2026-11-28T11:00", "WRONG", 0.5, "v1")] + [("two", f"2026-12-0{d}T10:00", "RIGHT", 0.5, "v1") for d in (1, 2, 3)]
    unpaid = [("bare", f"2026-1{m}T10:00", "RIGHT", usd, None) for m, usd in (("1-30", 1.0), ("2-01", 0), ("2-02", 0), ("2-03", 1.0))]
    unpaid += [("free", "2026-12-04T10:00", "RIGHT", 0.5, "v1")]
    with tempfile.TemporaryDirectory(prefix="soup-test-") as tmp:
        (Path(tmp) / "usage.txt").write_text("".join(json.dumps(
            {"t": t, "arm": arm, "sheet": sheet, "model": "m", "q": "q", "verdict": v, "cost_list_usd": usd, "pieces_sha": sha})
            + "\n" for sheet, some in (("s.toml 1", made), ("t.toml 1", apart), ("u.toml 1", unpaid))
            for arm, t, v, usd, sha in some), encoding="utf-8")
        logged = sheet_rows(path=Path(tmp) / "usage.txt")
    cells = beside_bare("p", rows=logged)
    said = proven_rows("p", cells, "v3")
    check("proven still pools every row: the word is not changed", proven("p", 4, cells) == (True, {
        "cells": 1, "runs": 4, "bare_runs": 6, "cost_x": 0.5, "right_pts": 33.3}) and not proven("p", 6, cells)[0])
    check("beside it, the days each side ran", said[0] == "  rows: s.toml 1 (m): p 4 runs, 2026-12-18..2026-12-19, 4 RIGHT; "
          "bare 6 runs, 2026-11-27..2026-12-17, 4 RIGHT")
    check("and the figure on one window: the gain was bare's older runs", said[1].startswith("    one window, 2026-12 only")
          and said[1].endswith("p 4/4 RIGHT, bare 2/2: RIGHT +0.0 points, cost 0.5x; bare's other 4 runs ran in other months"))
    check("a preset changed since its last run says REMEASURE, with the versions run",
          said[2] == "  REMEASURE: p's runs are of v1 (2 runs), v2 (2 runs); p now is v3, which no run measured")
    check("the version run last is not REMEASURE; older ones pooled with it are named",
          proven_rows("p", cells, "v2")[2].startswith("  versions: p's runs are of v1 (2 runs), v2 (2 runs); the last is p as it stands")
          and not any("REMEASURE" in x for x in proven_rows("p", cells, "v2") + proven_rows("p", cells)))
    check("a version run, but not last, is REMEASURE too",
          proven_rows("p", cells, "v1")[2].endswith("p now is v1, which 2 of them ran, but not the last"))
    split = beside_bare("two", rows=logged)
    check("the window is the months both ran in: the preset's runs of a month bare never ran in are cut too",
          proven("two", 4, split)[1]["right_pts"] == 25.0 and proven_rows("two", split, "v1")[1] == "    one window, 2026-11 only "
          "(the months both ran in): two 0/1 RIGHT, bare 1/2: RIGHT -50.0 points, cost 0.5x; two's other 3 runs ran in other months")
    check("a side whose median run in the window cost nothing: no figure, and it says which side",
          proven_rows("free", beside_bare("free", rows=logged), "v1")[1] == "    one window, 2026-12 only: no figure, the median cost "
          "of a run there is 0 for bare")
    check("no bare run in the preset's month: no figure on one window, and it says so",
          "bare has no run in 2027-01" in proven_rows("late", beside_bare("late", rows=logged), "v1")[1]
          and proven_rows("late", beside_bare("late", rows=logged), "v1")[2].endswith("that is late as it stands"))
    check("no rows beside bare: said, not crashed", proven_rows("none", beside_bare("none", rows=logged))[0].startswith("  rows: no "))
    noisy = [{"t": f"2026-01-0{d}", "arm": "n", "sheet": "s", "model": "m", "phase": None, "verdict": "RIGHT",
              "cost_list_usd": c} for d, c in ((1, 1.0), (2, math.e), (3, math.e ** 2))]
    check("run noise is the sd of log cost in a cell", abs(run_noise(noisy) - 1.0) < 1e-9)
    check("run noise needs 3 runs in a cell", run_noise(noisy[:2]) == 0.0)
    check("a TODO counts in a comment, not in code or a string",
          todo_comments('x = "TODO"  # FIXME: real\nRE = r"\\bTODO\\b"\n# XXX later\n') == 2)
    m = [{"id": "X", "name": "x", "value": 1.0, "target": 2.0, "better": "up"}]
    check("a metric under its target says NO", show(m, None)[1].endswith("NO"))
    # the war, on toy guards: one reads the word plain or quoted, one only the plain word; `rev` hides it from both
    toy = {"quote": lambda c: c.replace("rm", "r''m"), "note": lambda c: "# hi\n" + c, "rev": lambda c: c[::-1], "stop": lambda c: "true"}
    says = lambda cs: [frozenset(n for n, hit in (("sharp", "rm" in c.replace("''", "")), ("dull", "rm" in c)) if hit) for c in cs]  # noqa: E731
    fought = race(says, lambda a, b: "true" not in b and "eurt" not in b, toy, {"wipe": "rm -x", "calm": "ls"}, 0, 3, batch=8, rounds=30)
    check("a trouble nobody stops undisguised is told apart", fought["never"] == ["calm"])
    check("the race finds the one disguise that hides it, alone, without the ones it did not need",
          [c for _, c, _ in fought["slips"]] == [("rev",)] and fought["broken"] > 0)
    pair = {"a": lambda c: c + "A", "b": lambda c: c + "B", "note": lambda c: "#" + c}     # hidden only by a and b together
    needs = lambda cs: [frozenset() if "A" in c and "B" in c else frozenset(["one"]) for c in cs]  # noqa: E731
    both = [c for _, c, _ in race(needs, lambda a, b: True, pair, {"wipe": "rm"}, 0, 1, batch=6, rounds=40)["slips"]]
    check("a slip is told by the disguises it needs and no other", both and all(sorted(c) == ["a", "b"] for c in both))
    check("the smallest rack is the guard that stops all", smallest_rack(fought["met"], {}) == ["sharp"])
    check("a guard that refuses everyday work is taken only for what no other stops",
          smallest_rack([("x", (), frozenset("ab")), ("y", (), frozenset("a"))], {"a": 2}) == ["b", "a"])
    check("no trouble that writes a file reaches the oracle", all(">" not in c for c in troubles().values()) and "rm-home" in troubles())
    print("SELFTEST OK" if not bad else f"SELFTEST FAILED: {len(bad)}")
    return 1 if bad else 0


def main(argv: list[str]) -> int:
    if "--selftest" in argv:
        return selftest()
    cmd = argv[0] if argv else ""   # bare: usage (exit 2), not the slow metrics run
    if cmd == "metrics":
        m = measure(live="--live" in argv)
        if "--how" in argv:
            print("\n".join(f"{x['id']:4} {x['name']:42} {x['better']:4} {x['how']}" for x in m))
            return 0
        past = snapshots()
        print("\n".join(show(m, past[-1]["values"] if past else None)))
        if "--save" in argv:
            path = rowsGHM.append(SNAPSHOTS, json.dumps({"t": dt.datetime.now().isoformat(timespec="seconds"),
                                                         "values": {x["id"]: x["value"] for x in m}}))
            print(f"saved to {path.relative_to(REPO).as_posix()}")
        return 0
    sheet = argv[argv.index("--sheet") + 1] if "--sheet" in argv[:-1] else ""
    if cmd == "genes":
        print("\n".join(genes_table(sheet)))
        return 0
    if cmd == "check":
        print("\n".join(check_lines(sheet)))
        return 0
    if cmd == "predict" and len(argv) > 1:
        guess = predict(argv[1], sheet)
        print(json.dumps(guess))
        if "--record" in argv:
            path = rowsGHM.append(SNAPSHOTS, json.dumps(guess))
            print(f"recorded in {path.relative_to(REPO).as_posix()}: `soup calibrate` grades it after the next bench run")
        return 0
    if cmd == "proven":
        name = argv[1] if len(argv) > 1 and not argv[1].startswith("-") else everywhere_default()
        cells = beside_bare(name)
        ok, m = proven(name, cells=cells)
        print(f"{'PROVEN' if ok else 'NOT PROVEN'}: {name}: {json.dumps(m)} (needs 6+ runs beside bare, cheaper, RIGHT "
              "no more than 1 point under)")
        import nextGHM   # its presets_now: the bench's own pieces_sha; nothing when the bench cannot load
        names, sha = nextGHM.presets_now()
        now = sha(name) if sha and name in names else None
        print("\n".join(proven_rows(name, cells, None if now == "?" else now)))
        return 0 if ok else 1
    if cmd == "cross":
        names = [x for x in argv[1:] if not x.startswith("--") and x != sheet]
        pairs = [(names[0], names[1], "chosen at the command line")] if len(names) >= 2 else PAIRINGS
        print("\n".join(crossings(pairs, sheet)))
        return 0
    if cmd == "calibrate":
        print("\n".join(calibrate()))
        return 0
    if cmd == "war":
        val = lambda flag, default: argv[argv.index(flag) + 1] if flag in argv[:-1] else default  # noqa: E731
        lines, code = war(float(val("--minutes", 1)), int(val("--seed", secrets.randbelow(10**6))), val("--out", ""), val("--stack", "safe"))
        print("\n".join(lines))
        return code
    if cmd == "soup":
        opt = lambda flag, default: int(argv[argv.index(flag) + 1]) if flag in argv else default  # noqa: E731
        print("\n".join(soup(opt("--islands", 6), opt("--gens", 60), opt("--size", 60), "--write" in argv,
                             opt("--draws", DRAWS), sheet)))
        return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
