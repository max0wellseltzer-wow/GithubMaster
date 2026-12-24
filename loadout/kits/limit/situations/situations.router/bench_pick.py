"""Score every picker in situation.py against labeled prompt sets. Costs no Claude usage.

    python bench_pick.py --train dev.jsonl --cv 5 [--sure 0,1,2,3] [--misses N]     tune: cross-validated on one set
    python bench_pick.py --train dev.jsonl --eval test.jsonl [--sure ...]           held out: train on one, score other
    python bench_pick.py --train dev.jsonl --train test.jsonl --save-model  write model.json (nb + lr) from all sets

Each line of a set: {"prompt": "...", "label": "<situation or none>"}. Per picker it prints:
    right   the pick equals the label (for an ack: no harness given)
    wrong   a harness was given and it is the wrong one: the costly mistake (wrong orders, bytes wasted)
    missed  a situation got no harness: the cheap mistake (the session runs as it would without this piece)
    false   an ack got a harness
    loss    wrong + false + 0.3 x missed, per 100 prompts: lower is better; the number the default is picked on
    bytes   harness bytes given per prompt if every prompt opened a fresh session (an upper bound)
--cv k splits the train set into k folds (every k-th line), trains on k-1, scores the one left out, adds them up.
--misses N prints N mistakes of the best picker (dev set only; never tune on the held-out set).
"""

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import situation as S  # noqa: E402

TRAINED = {"nb": False, "hyb": True, "hybc": True, "combo": True, "lr": True, "lrc": True}   # how -> model has keyword markers


_FIT = {}


def fit(rows: list, how: str) -> dict:
    key = (hash(tuple(r["prompt"] for r in rows)), how in ("lr", "lrc"), how in ("agree", "either", "strict"), TRAINED.get(how, True), L2, EPOCHS, CHARS, ALPHA, how == "hybc")
    if key not in _FIT:
        _FIT[key] = _fit(rows, how)
    return _FIT[key]


L2, EPOCHS, ALPHA = 1e-4, 25, 0.5


def _fit(rows: list, how: str) -> dict:
    if how in ("agree", "either", "strict"):
        return {"nb": fit(rows, "hyb"), "lr": fit(rows, "lr")}
    if how in ("lr", "lrc"):
        return S.train_lr(rows, hits=True, chars=CHARS, l2=L2, epochs=EPOCHS)
        return S.train_lr(rows, hits=True, chars=CHARS)
    return S.train(rows, TRAINED.get(how, True), chars=(how == "hybc"), alpha=ALPHA)


CHARS = True


def rows(path) -> list:
    return [json.loads(x) for x in Path(path).read_text(encoding="utf-8").splitlines() if x.strip()]


def score(data: list, how: str, m: dict | None, out: dict) -> None:
    size = {k: len((S.HARNESSES / f"{k}.md").read_text(encoding="utf-8").strip()) for k in S.NAMES}
    for x in data:
        want = x["label"] if x["label"] in S.NAMES else None
        got = S.pick(x["prompt"], how, m)
        out["n"] += 1
        out["bytes"] += size[got] if got else 0
        kind = "right" if got == want else "missed" if got is None else "false" if want is None else "wrong"
        out[kind] += 1
        if kind != "right":
            out["bad"].append((want, got, x["prompt"]))


def blank() -> dict:
    return {"n": 0, "right": 0, "wrong": 0, "missed": 0, "false": 0, "bytes": 0, "bad": []}


def line(name: str, r: dict) -> str:
    n = r["n"]
    loss = 100 * (r["wrong"] + r["false"] + 0.3 * r["missed"]) / n
    return (f"{name:14} {r['right'] / n:6.1%} {r['wrong'] / n:6.1%} {r['missed'] / n:6.1%} {r['false'] / n:6.1%} "
            f"{loss:6.1f} {r['bytes'] / n:6.0f}"), loss


def main(a: list) -> int:
    global L2, EPOCHS, CHARS, ALPHA
    ALPHA = float(a[a.index("--alpha") + 1]) if "--alpha" in a else ALPHA
    train = [x for i, v in enumerate(a) if v == "--train" for x in rows(a[i + 1])]
    evals = [a[i + 1] for i, v in enumerate(a) if v == "--eval"]
    sures = [float(x) for x in a[a.index("--sure") + 1].split(",")] if "--sure" in a else [S.SURE]
    k = int(a[a.index("--cv") + 1]) if "--cv" in a else 0
    misses = int(a[a.index("--misses") + 1]) if "--misses" in a else 0
    if "--save-model" in a:
        m = {"nb": S.train(train, True, alpha=ALPHA), "lr": S.train_lr(train, hits=True, chars=CHARS, l2=L2,
                                                                          epochs=EPOCHS)}
        S.MODEL.write_text(json.dumps(m, separators=(",", ":"), sort_keys=True), encoding="utf-8")
        print(f"model.json written: {S.MODEL.stat().st_size} bytes from {len(train)} prompts")
        return 0
    L2 = float(a[a.index("--l2") + 1]) if "--l2" in a else L2
    EPOCHS = int(a[a.index("--epochs") + 1]) if "--epochs" in a else EPOCHS
    CHARS = "--nochars" not in a
    probs = [float(x) for x in a[a.index("--prob") + 1].split(",")] if "--prob" in a else [S.PROB]
    hows = a[a.index("--how") + 1].split(",") if "--how" in a else ["kw", "score", "nb", "hyb", "hybc", "combo", "lr", "lrc"]
    cases = [(h, None) for h in hows if h in ("kw", "score")] + [
        (h, s) for h in hows if h in ("nb", "hyb", "hybc", "combo", "agree", "either", "strict") for s in sures] + [
        (h, ("p", q)) for h in hows if h in ("lr", "lrc") for q in probs]
    files = [a[i + 1] for i, v in enumerate(a) if v == "--train"]
    targets = [("cv%d" % k, None)] if k else [(Path(e).stem, rows(e)) for e in evals]
    if "--loso" in a:
        targets = [(Path(f).stem, rows(f)) for f in files]
    print(f"{'set  picker':20} {'right':>6} {'wrong':>6} {'missed':>6} {'false':>6} {'loss':>6} {'bytes':>6}")
    for tname, data in targets:
        best = None
        for how, s in cases:
            if isinstance(s, tuple):
                S.PROB = s[1]
            elif s is not None:
                S.SURE = s
            r = blank()
            if k:
                for f in range(k):
                    tr = [x for i, x in enumerate(train) if i % k != f]
                    te = [x for i, x in enumerate(train) if i % k == f]
                    score(te, how, fit(tr, how), r)
            elif "--loso" in a:
                held = files[[Path(f).stem for f in files].index(tname)]
                score(data, how, fit([x for f in files if f != held for x in rows(f)], how), r)
            else:
                score(data, how, fit(train, how), r)
            name = how if s is None else f"{how} p={s[1]:g}" if isinstance(s, tuple) else f"{how} s={s:g}"
            text, loss = line(name, r)
            print(f"{tname:5} {text}")
            if best is None or loss < best[0]:
                best = (loss, name, r)
        print(f"{tname:5} best: {best[1]}")
        for want, got, p in best[2]["bad"][:misses]:
            print(f"   want {want!s:9} got {got!s:9} | {' '.join(p.split())[:105]}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
