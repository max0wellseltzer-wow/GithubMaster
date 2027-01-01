"""Experiments with the guards that keep a winner honest (Max's EVO v0.1, HARNESS_COMPENDIUM sec. 5, THE_IMPORT_LOOP,
THREE_INSTRUMENT stopping rule). For the hundreds of experiments on how to run Claude sessions.

- Pre-registered: `deck exp new NAME --metric M --better higher|lower --predict V --budget N` is written before any
  result; the prediction and budget cannot change after the first try.
- Every try counts: the tries log keeps each variant and value; nothing is dropped, so a best-of-N is judged as one.
- Noise floor: tries marked --noise (a blind change, a shuffled input, a re-run of the baseline) set the ceiling a
  champion must beat. Best of N noise tries is the bar (EVO 3e: the champion must not pass more than chance does).
- Stopping rule: the run stops at the budget; `deck exp show` says WIN, NOT BEYOND NOISE, NO NOISE CONTROL or OPEN.
- Plateau pause (Recurrence Engine: paused after nine straight negatives, with a stated resume gate): after
  --plateau N (5) real tries in a row that do not beat the champion, more tries are refused until one is given with
  --resume WHY (the new object or evidence that makes the next try different).
- Prediction diff: the pre-registered value against the champion's, so a post-hoc story is visible.
`deck exp run NAME VARIANT [--noise] -- CMD...` runs a command and takes the last number it prints as the value.
"""
import os
import re
import time

from deck.base import store


def _dir() -> str:
    return os.path.join(store.home(), "exp")


def _path(name: str) -> str:
    if not re.fullmatch(r"[\w.-]{1,64}", name):
        raise ValueError("an experiment name is letters, digits, . _ - (at most 64)")
    return os.path.join(_dir(), name + ".json")


def load(name: str) -> dict:
    e = store._read_json(_path(name), None)
    if not isinstance(e, dict):
        raise KeyError(f"no experiment {name} (deck exp new {name} ...)")
    return e


def _save(e: dict) -> None:
    os.makedirs(_dir(), exist_ok=True)
    store._write_json(_path(e["name"]), e)


def new(name: str, metric: str, better: str = "higher", predict: float | None = None, budget: int = 20,
        why: str = "", plateau: int = 5) -> dict:
    if better not in ("higher", "lower"):
        raise ValueError("--better is higher or lower")
    if os.path.exists(_path(name)) and load(name)["tries"]:
        raise ValueError(f"{name} has tries already: its registration is frozen (start a new name)")
    e = {"name": name, "metric": metric, "better": better, "predict": predict, "budget": int(budget), "why": why, "plateau": int(plateau),
         "born": store.now(), "tries": []}
    _save(e)
    return e


def flat(e: dict) -> int:
    """Real tries in a row, at the end, that did not beat the champion before them (since the last resume)."""
    sign, best, run = (1 if e["better"] == "higher" else -1), None, 0
    for r in e["tries"]:
        if r["noise"]:
            continue
        if r.get("resume"):
            run = 0
        if best is None or sign * (r["value"] - best) > 0:
            best, run = r["value"], 0
        else:
            run += 1
    return run


def add(name: str, variant: str, value: float, noise: bool = False, note: str = "", resume: str = "") -> dict:
    e = load(name)
    if len(e["tries"]) >= e["budget"]:
        raise ValueError(f"{name} spent its budget of {e['budget']} tries (stopping rule): read deck exp show {name}")
    if not noise and not resume and flat(e) >= int(e.get("plateau") or 5):
        raise ValueError(f"{name} is paused: {flat(e)} tries in a row did not beat the champion. Give the next one "
                         "--resume WHY (what is new about it), or start another experiment")
    e["tries"].append({"variant": variant, "value": float(value), "noise": bool(noise), "note": note,
                       "t": time.time(), **({"resume": resume} if resume else {})})
    v = verdict(e)
    news = [w for w, yes in (("WIN", v["word"] == "WIN"), ("paused", v.get("paused")), ("stopped", v["stopped"]))
            if yes and w not in e.get("told", [])]
    e["told"] = e.get("told", []) + news
    _save(e)
    if news:  # phone, web, desktop tray and deck inbox show it until Max marks it seen
        try:
            from deck.base import core
            champ = v["champion"] or {}
            core.change("show_add", kind="experiment", ref=name, who="deck",
                        why=f"{', '.join(news)}: {v['word']}, {v['tries']}/{v['budget']} tries, champion "
                            f"{champ.get('variant', '-')} = {champ.get('value', '-')}")
        except Exception as ex:  # noqa: BLE001 the try is recorded either way
            from deck.base import errlog
            errlog.note("exp show", ex)
    return e


def _best(rows: list, better: str):
    if not rows:
        return None
    return max(rows, key=lambda r: r["value"]) if better == "higher" else min(rows, key=lambda r: r["value"])


def verdict(e: dict) -> dict:
    real = [r for r in e["tries"] if not r["noise"]]
    noise = [r for r in e["tries"] if r["noise"]]
    champ, bar = _best(real, e["better"]), _best(noise, e["better"])
    sign = 1 if e["better"] == "higher" else -1
    out = {"tries": len(e["tries"]), "budget": e["budget"], "champion": champ, "noise_bar": bar,
           "variants": len({r["variant"] for r in real})}
    if not champ:
        out["word"] = "OPEN"
    elif not bar:
        out["word"] = "NO NOISE CONTROL"
    elif sign * (champ["value"] - bar["value"]) > 0:
        out["word"] = "WIN"
    else:
        out["word"] = "NOT BEYOND NOISE"
    if champ and e.get("predict") is not None:
        out["predict_miss"] = round(champ["value"] - float(e["predict"]), 6)
    out["stopped"] = len(e["tries"]) >= e["budget"]
    out["flat"] = flat(e)
    if champ and out["flat"] >= int(e.get("plateau") or 5) and not out["stopped"]:
        out["paused"] = True
    return out


def names() -> list:
    return sorted(n[:-5] for n in (os.listdir(_dir()) if os.path.isdir(_dir()) else []) if n.endswith(".json"))


LAST_NUM = re.compile(r"-?\d+(?:\.\d+)?(?:[eE][-+]?\d+)?")


def last_number(text: str):
    found = LAST_NUM.findall(text or "")
    return float(found[-1]) if found else None
