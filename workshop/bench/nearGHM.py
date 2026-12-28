"""nearGHM: how often route.near hears a request right, how often an ordinary prompt wakes it, and its word table made anew.

    python -B workshop/bench/nearGHM.py                    the marks, then what passes them: ordinary prompts, near.txt's own lines
                                                           each heard without itself, and requests.jsonl, whose blind and fresh parts were never tuned on
    python -B workshop/bench/nearGHM.py words FILE.json    the word table from the public vectors of the npm package
                                                           wink-embeddings-sg-100d (MIT; needs numpy); a new line needs only `route_near.py build`
    python -B workshop/bench/nearGHM.py --selftest         no request nobody tuned on may wake the wrong tool, and 85 of those 138 must be heard

No model, no tokens, about 6 seconds. Writes nothing but the table, with `words`.
"""
import json
import math
import re
import sys
import base64
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

LOADOUT = Path(__file__).resolve().parents[2] / "loadout"
PIECE = LOADOUT / "kits/reflex/route/route.near"
sys.path.insert(0, str(PIECE))
import route_near as near  # noqa: E402

CORPUS = LOADOUT / "kits/limit/situations/situations.router/corpus"
EAR = near.Ear(near.table())


def hears_one(job: tuple) -> tuple:
    return EAR.near(*job)


def learn(page: Path, most: int = 8000) -> dict:
    """The word table from the public vectors: the commonest words and every word of near.txt, turned to near.DIMS numbers of one byte."""
    import numpy as np
    vectors = json.loads(page.read_text(encoding="utf-8"))["vectors"]
    order = [word for word in vectors if re.fullmatch(r"[a-z0-9]+", word) and word not in near.QUIET]
    tools = near.lines_of((PIECE / "near.txt").read_text(encoding="utf-8"))
    ours = {word for lines in tools.values() for line in lines for word in near.telling(line)}
    keep = [word for n, word in enumerate(order) if n < most or word in ours]
    prompts = [json.loads(line)["prompt"] for page in sorted(CORPUS.glob("*.jsonl")) if "test" not in page.name
               for line in page.read_text(encoding="utf-8").splitlines() if line.strip()]
    holds = Counter(word for text in [*prompts, *(line for lines in tools.values() for line in lines)] for word in {*near.telling(text)})
    # what a word tells: how rare it is in the prompts people type to a coding session, not in English
    rarity = lambda word: math.log(1 + len(prompts) / (1 + holds[word]))  # noqa: E731
    whole = np.array([vectors[word][:100] for word in keep], dtype=float)
    whole -= whole.mean(0)
    whole /= np.linalg.norm(whole, axis=1, keepdims=True)
    turned = whole @ np.linalg.svd(whole, full_matrices=False)[2][:near.DIMS].T
    turned /= np.linalg.norm(turned, axis=1, keepdims=True)
    small = np.clip(np.rint(turned / np.abs(turned).max() * 127), -127, 127).astype("int8")
    return {"from": "npm wink-embeddings-sg-100d 1.1.0 (MIT)", "dims": near.DIMS, "words": " ".join(keep),
            "rare": [round(rarity(word), 2) for word in keep], "vectors": base64.b64encode(small.tobytes()).decode(), "tools": tools}


def marks_and_misses() -> dict:
    """Prints the exam; {"heard", "wrong"}: the requests nobody tuned on that are heard right, and those that wake a wrong tool."""
    read = lambda page: [json.loads(line) for line in page.read_text(encoding="utf-8").splitlines() if line.strip()]  # noqa: E731
    plain = {part: [row["prompt"] for page in sorted(CORPUS.glob("*.jsonl")) if ("test" in page.name) == (part == "unseen")
                    for row in read(page) if len(row["prompt"]) <= near.LONG and len(near.telling(row["prompt"])) >= near.FEW] for part in ("set", "unseen")}
    own = [(line, (name, n), name) for name, lines in EAR.tools.items() if name != near.ORDINARILY for n, line in enumerate(lines)]
    asked = read(PIECE / "requests.jsonl")
    with ProcessPoolExecutor(4) as pool:
        run = lambda jobs: list(pool.map(hears_one, jobs, chunksize=32))  # noqa: E731
        ordinary = {part: run([(text, ()) for text in texts]) for part, texts in plain.items()}
        alone, blind = run([(line, leave) for line, leave, _ in own]), run([(row["text"], ()) for row in asked])
    marks = [sorted((got[which] for got in ordinary["set"]), reverse=True) for which in (0, 2)]
    print("marks: sure at 3 in 1,000 ordinary prompts, likely at 10:", " ".join(f"{mark[int(len(mark) * share)]:.3f}" for mark, share in zip(marks, (0.003, 0.01))),
          f"(in use: {near.SURE} {near.LIKELY})")
    total = {"heard": 0, "wrong": 0}

    def tell(what: str, got: list, wants: list) -> dict:
        """One line: how many were answered, told to the owner, or met with silence, and how many of each were wrong."""
        out = {"sure": 0, "told": 0, "wrong": 0, "told wrong": 0}
        for (clear, name, close, names), want in zip(got, wants):
            if clear >= near.SURE:
                out["sure" if name == want else "wrong"] += 1
            elif close >= near.LIKELY:
                out["told" if want in names else "told wrong"] += 1
        print(f"  {what}: {out['sure']} answered, {out['told']} told to the owner; {out['wrong']} answered wrong, {out['told wrong']} told wrong; of {len(got)}")
        return out

    for part, got in ordinary.items():
        tell(f"ordinary prompts, {part}", got, [""] * len(got))
    tell("near.txt's lines, each heard without itself", alone, [want for _, _, want in own])
    for part in ("seen", "blind", "fresh"):
        for kind in ("clear", "unclear", "near"):
            rows = [(got, row) for got, row in zip(blind, asked) if row["kind"] == kind and row["part"] == part]
            if rows:
                out = tell(f"requests, {kind}, {part}", [got for got, _ in rows], [row["tool"] if kind != "near" else "" for _, row in rows])
                if part != "seen":
                    total = {"heard": total["heard"] + out["sure"] + out["told"], "wrong": total["wrong"] + out["wrong"]}
    return total


def main(a: list) -> int:
    if a[:1] == ["words"] and len(a) == 2:
        made = learn(Path(a[1]))
        (PIECE / near.TABLE).write_text(json.dumps(made, ensure_ascii=False) + "\n", encoding="utf-8")
        (PIECE / near.TABLE).write_text(json.dumps(near.build(), ensure_ascii=False) + "\n", encoding="utf-8")
        print(f"{near.TABLE}: {len(made['rare'])} words")
        return 0
    if a and a != ["--selftest"]:
        print(__doc__)
        return 0 if a[0] in ("-h", "--help") else 2
    got = marks_and_misses()
    if a:
        held = got["wrong"] == 0 and got["heard"] >= 85
        print("NEAR OK" if held else f"NEAR FAILED: {got}")
        return int(not held)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
