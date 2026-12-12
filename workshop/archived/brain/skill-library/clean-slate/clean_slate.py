"""clean_slate - restate a requirement without any word of the current solution and measure how much of it was
solution (backs the clean-slate skill). OBLITERATE lens of the point-of-view family.

With --opt solution=<file|text> the solution vocabulary is every word and identifier part of that solution. Without
it, solution-shaped tokens are found in the text itself: backticks, snake_case, CamelCase, file.ext, paths, ACRONYMS.

    python clean_slate.py --selftest
    python clean_slate.py <requirement.txt|text> [--opt solution=impl.py] [--json]
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

SK = Path(__file__).resolve().parents[1]; sys.dont_write_bytecode = True; sys.path.insert(0, str(SK / "pov-core"))
from pov_core import PROBES, STOP, load_subject, report, run_cli, sentences, view  # noqa: E402

NAME = "clean-slate"
KINDS = {"text"}
TOKEN = re.compile(r"`[^`]+`|[A-Za-z_][\w./\\-]*")
SHAPED = re.compile(r"^`.+`$|_|\.[a-z]{1,4}$|[\\/]|^[a-z]+[A-Z]|^[A-Z][a-z]+[A-Z]|^[A-Z]{3,}$")


def vocab(solution: str) -> set:
    out = set()
    for tok in re.findall(r"[A-Za-z_][A-Za-z0-9_]*", solution):
        out.add(tok.lower())
        for part in re.split(r"_|(?<=[a-z])(?=[A-Z])", tok):
            if len(part) >= 3:
                out.add(part.lower())
    return {w for w in out if w not in STOP}


def _is_solution(tok: str, sol) -> bool:
    if sol is None:
        return bool(SHAPED.search(tok))
    t = tok.strip("`").lower()
    return t in sol or any(p in sol for p in re.split(r"[_./\\-]", t) if len(p) >= 3)


def apply(subject, kind=None, solution=None, **opts) -> dict:
    kd, text = load_subject(subject, kind)
    if kd in ("series", "items", "table"):
        raise ValueError(f"clean-slate reads a requirement text, not {kd}")
    kd, text = load_subject(subject, "text")
    if not str(text).strip():
        raise ValueError(f"clean-slate reads a requirement text, not {kd}")
    sol = None
    if solution:
        p = Path(str(solution))
        sol = vocab(p.read_text(encoding="utf-8", errors="replace") if len(str(solution)) < 400 and p.is_file() else str(solution))
    f, tot_c, tot_s, masked_all = [], 0, 0, []
    for s in sentences(text):
        toks = [t.rstrip(".-/\\") for t in TOKEN.findall(s)]
        content = [t for t in toks if t.lower().strip("`") not in STOP and len(t) >= 3]
        hit = [t for t in content if _is_solution(t, sol)]
        tot_c += len(content)
        tot_s += len(hit)
        masked_all += hit
        restated = s
        for t in sorted(set(hit), key=len, reverse=True):
            restated = re.sub(r"(?<![\w`])" + re.escape(t) + r"(?![\w`])", "[_]", restated)
        ratio = len(hit) / max(1, len(content))
        tag = "pure need" if not hit else "mostly solution" if ratio >= 0.5 else "mixed"
        f.append({"what": f"{tag} ({ratio:.0%}): {restated[:150]}", "ratio": round(ratio, 3), "masked": hit})
    if not f:
        raise ValueError("no sentences in the requirement")
    share = tot_s / max(1, tot_c)
    pure = sum(1 for x in f if not x["masked"])
    return view(NAME, kd, f, f"{share:.0%} of the requirement's content words belong to the current solution; "
                f"{pure} of {len(f)} sentences are pure need", contamination=round(share, 4), pure_sentences=pure,
                masked=sorted(set(masked_all)), source="given solution" if sol is not None else "solution-shaped tokens")


def _selftest() -> bool:
    ok = {}
    p = apply(PROBES["text"])
    ok["probe text: TradingView is masked as solution-shaped"] = "TradingView" in p["stats"]["masked"]
    ok["probe text: most sentences are pure need"] = p["stats"]["pure_sentences"] >= 5
    req = "Speed up the nightly job by storing bars in redis_cache. Max must see results before 9am."
    r = apply(req, solution="def redis_cache(key):\n    return client.get(key)\n")
    ok["planted solution word redis_cache is masked, nightly is not"] = (
        "redis_cache" in r["stats"]["masked"] and "nightly" not in r["stats"]["masked"])
    ok["planted: second sentence stays pure need"] = r["findings"][1]["masked"] == []
    ok["restated text carries the [_] placeholder"] = "[_]" in r["findings"][0]["what"]
    q = apply("Call fetch_bars() in screener/cache.py via the TV_API.")
    ok["planted self-detected tokens: snake_case, path and acronym"] = (
        q["stats"]["contamination"] >= 0.5 and any("cache.py" in m for m in q["stats"]["masked"]))
    try:
        apply("   ")
        ok["planted bad input (empty requirement) is refused"] = False
    except ValueError:
        ok["planted bad input (empty requirement) is refused"] = True
    return report(ok)


def main(argv):
    return run_cli(NAME, apply, argv, _selftest)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
