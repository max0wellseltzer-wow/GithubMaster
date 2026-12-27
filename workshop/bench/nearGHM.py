"""nearGHM: how often route.near hears a request right, how often an ordinary prompt wakes it, and its word table made anew.

    python -B workshop/bench/nearGHM.py                    the marks, then what passes them: ordinary prompts, near.txt's own lines
                                                           each heard without itself, and requests.jsonl, half of it never tuned on
    python -B workshop/bench/nearGHM.py words FILE.json    the word table from the public vectors of the npm package
                                                           wink-embeddings-sg-100d (MIT; needs numpy); a new line needs only `route_near.py build`
    python -B workshop/bench/nearGHM.py --selftest         no blind request may wake the wrong tool, nor fewer than 15 the right one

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
    text, leave = job
    close, name = EAR.near(text, leave)[0]
    return (close, name) if name != near.ORDINARILY else (0.0, "")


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
    """Prints the exam; {"right", "wrong"}: the blind requests that pass SURE."""
    read = lambda page: [json.loads(line) for line in page.read_text(encoding="utf-8").splitlines() if line.strip()]  # noqa: E731
    plain = {part: [row["prompt"] for page in sorted(CORPUS.glob("*.jsonl")) if ("test" in page.name) == (part == "unseen")
                    for row in read(page) if len(row["prompt"]) <= near.LONG and len(near.telling(row["prompt"])) >= near.FEW] for part in ("set", "unseen")}
    own = [(line, (name, n), name) for name, lines in EAR.tools.items() if name != near.ORDINARILY for n, line in enumerate(lines)]
    asked = read(PIECE / "requests.jsonl")
    with ProcessPoolExecutor(4) as pool:
        run = lambda jobs: list(pool.map(hears_one, jobs, chunksize=32))  # noqa: E731
        ordinary = {part: run([(text, ()) for text in texts]) for part, texts in plain.items()}
        alone, blind = run([(line, leave) for line, leave, _ in own]), run([(row["text"], ()) for row in asked])
    blind_sure = {"right": 0, "wrong": 0}
    marks = sorted((close for close, _ in ordinary["set"]), reverse=True)
    print("marks for 3 and 10 in 1,000 ordinary prompts:", " ".join(f"{marks[int(len(marks) * share)]:.3f}" for share in (0.003, 0.01)),
          f"(in use: {near.SURE} {near.LIKELY})")
    for word, mark in (("sure", near.SURE), ("likely or sure", near.LIKELY)):
        print(f"{word}:")
        for part, got in ordinary.items():
            print(f"  ordinary prompts, {part}: {sum(close >= mark for close, _ in got)} of {len(got)} wake it")
        print(f"  near.txt's lines, each heard without itself: {sum(close >= mark and name == want for (close, name), (_, _, want) in zip(alone, own))} of {len(own)} right")
        for kind in ("clear", "unclear", "near"):
            for part in ("seen", "blind"):
                rows = [(got, row) for got, row in zip(blind, asked) if row["kind"] == kind and row["part"] == part]
                right = sum(got[0] >= mark and got[1] == row["tool"] for got, row in rows)
                wrong = sum(got[0] >= mark and (kind == "near" or got[1] != row["tool"]) for got, row in rows)
                if part == "blind" and mark == near.SURE:
                    blind_sure = {"right": blind_sure["right"] + right, "wrong": blind_sure["wrong"] + wrong}
                print(f"  requests, {kind}, {part}: {right} right, {wrong} wrong, of {len(rows)}")
    return blind_sure


def main(a: list) -> int:
    if a[:1] == ["words"] and len(a) == 2:
        made = learn(Path(a[1]))
        (PIECE / near.TABLE).write_text(json.dumps(made, ensure_ascii=False) + "\n", encoding="utf-8")
        print(f"{near.TABLE}: {len(made['rare'])} words")
        return 0
    if a and a != ["--selftest"]:
        print(__doc__)
        return 0 if a[0] in ("-h", "--help") else 2
    got = marks_and_misses()
    if a:
        held = got["wrong"] == 0 and got["right"] >= 15
        print("NEAR OK" if held else f"NEAR FAILED: {got}")
        return int(not held)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
