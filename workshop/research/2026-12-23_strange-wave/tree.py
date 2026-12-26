"""tree.py: which two pieces do the same job? The family tree by likeness, and convergent evolution (PR 493).

Two pieces can be alike in two ways. HOMOLOGY: their code is alike, so one came from the other. CONVERGENCE: they say
they do the same thing, yet their code is different and their families are too, as a bat and a bird both fly. The dupes
checks see the first kind (names, copied code) and cannot see the second.

    python -B tree.py converge [--top N]   pairs that do one job from two lineages, the closest first
    python -B tree.py kin [--top N]        pairs whose code is nearly one, across families
    python -B tree.py --selftest

Likeness is a cosine of word weights: of descriptions for the job, of code names for the code. A pair is a place to
look, not a verdict. lineageGHM draws the tree by birth date and folder; this one ignores both. Reads git only.
"""
from __future__ import annotations

import re
import sys

from ghosts import blobs, cos, git, pieces, vectors

JOB, CODE = 0.38, 0.30      # alike in what they say; unalike in how they do it


def code(commit: str = "HEAD") -> dict[str, str]:
    """{piece: the names its own scripts use}, docstrings and comments left out, install.py too."""
    paths = [p for p in git("ls-tree", "-r", "--name-only", commit, "loadout/").decode().splitlines()
             if p.endswith(".py") and "." in p.split("/")[-2] and "archived" not in p and not p.endswith("/install.py")]
    out: dict[str, str] = {}
    for path, text in zip(paths, blobs([f"{commit}:{p}" for p in paths])):
        text = re.sub(r'"""(?s:.*?)"""|#.*', " ", text)
        name = path.split("/")[-2]
        out[name] = out.get(name, "") + " " + re.sub(r"(?<=[a-z])(?=[A-Z])|_", " ", text)
    return out


def pairs(texts: dict[str, str], codes: dict[str, str]) -> list[tuple[float, float, str, str]]:
    """(job likeness, code likeness, piece, piece) of every pair from two families that both have code."""
    job, _ = vectors(texts)
    how, _ = vectors(codes)
    names = sorted(job.keys() & how.keys())
    return [(cos(job[a], job[b]), cos(how[a], how[b]), a, b) for i, a in enumerate(names) for b in names[i + 1:]
            if a.split(".")[0] != b.split(".")[0]]


def converge(rows: list[tuple[float, float, str, str]]) -> list[tuple[float, float, str, str]]:
    return sorted((r for r in rows if r[0] >= JOB and r[1] <= CODE), key=lambda r: (r[1] - r[0], r[2], r[3]))


def branches(vecs: dict[str, dict[str, float]]) -> list:
    """The tree as nested pairs: the two closest clumps join first, a clump standing at the mean of its members."""
    clumps = [(n, dict(v), 1) for n, v in sorted(vecs.items())]
    near = {(i, j): cos(clumps[i][1], clumps[j][1]) for i in range(len(clumps)) for j in range(i)}
    alive, size = set(range(len(clumps))), len(clumps)
    while len(alive) > 1:
        i, j = max(((i, j) for i in alive for j in alive if j < i), key=lambda p: (near[p], -p[0], -p[1]))
        (a, _, m), (b, _, n) = clumps[i], clumps[j]
        alive -= {i, j}
        for k in alive:      # the mean likeness of the two, weighed by how many each holds
            near[size, k] = (m * near[max(i, k), min(i, k)] + n * near[max(j, k), min(j, k)]) / (m + n)
        clumps.append(([a, b, round(near[i, j], 3)], {}, m + n))
        alive.add(size)
        size += 1
    return clumps[-1][0]


def selftest() -> int:
    texts = {"bat.base": "flies by night over water", "bird.base": "flies by night over water", "mole.base": "digs a deep tunnel",
             "bird.copy": "sings a loud morning song"}
    codes = {"bat.base": "skin finger stretch", "bird.base": "feather barb hollow", "mole.base": "claw spade shovel",
             "bird.copy": "feather barb hollow"}
    rows = pairs(texts, codes)
    assert [r[2:] for r in converge(rows)] == [("bat.base", "bird.base")], converge(rows)
    assert not any({"bird.base", "bird.copy"} == set(r[2:]) for r in rows), "one family was called two"
    vecs, _ = vectors(texts)
    top = branches(vecs)
    assert ["bird.base", "bat.base"] in [x[:2] for x in (top, *[t for t in top[:2] if isinstance(t, list)],
                                                        *[u for t in top[:2] if isinstance(t, list) for u in t[:2] if isinstance(u, list)])], top
    print("TREE OK")
    return 0


def main(argv: list[str]) -> int:
    if "--selftest" in argv:
        return selftest()
    top = int(argv[argv.index("--top") + 1]) if "--top" in argv else 20
    if argv[:1] not in (["converge"], ["kin"]):
        print(__doc__)
        return 2
    texts = pieces()
    rows = pairs(texts, code())
    rows = converge(rows) if argv[0] == "converge" else sorted(rows, key=lambda r: (-r[1], r[2]))
    print(f"{len(rows)} pairs" if argv[0] == "converge" else "the closest code across families")
    for job, how, a, b in rows[:top]:
        print(f"job {job:.2f}  code {how:.2f}  {a} / {b}\n    {texts[a].split('. ', 1)[1][:150]}\n    {texts[b].split('. ', 1)[1][:150]}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
