"""lexicon - Max's own vocabulary: what HIS words mean, with the quote that shows it (backs the max-lexicon skill).

plain-terms explains our jargon to Max. This goes the other way: a glossary of the terms Max uses (glossary.json:
term -> meaning, aliases, a source quote, a date), a lookup, and a miner for phrases Max coins or favours that the
glossary does not hold yet.
  * define(term)      - exact or alias match, case-insensitive; None when unknown (near(term) suggests spellings)
  * candidates(paths) - Max-favoured phrases not yet in the glossary. method "memes": prompt-genealogy's memes()
                        (phrases Max used first that Claude then adopted); method "freq": n-grams in many of his
                        prompts that are not common English (built-in common-word list as the general-text baseline)
  * validate()        - every entry has a meaning, a date, and a quote or a stated source
Pure stdlib + prompt-genealogy (sibling). Read-only on transcripts.

    python lexicon.py define "the pen"
    python lexicon.py candidates [--freq] [--top 30] [transcripts...]
    python lexicon.py --selftest
"""
from __future__ import annotations

import difflib
import json
import random
import re
import sys
from pathlib import Path

sys.dont_write_bytecode = True
SK = Path(__file__).resolve().parents[1]
GLOSSARY = Path(__file__).resolve().parent / "glossary.json"
sys.path.insert(0, str(SK / "prompt-genealogy"))
try:
    from genealogy import iter_prompts, default_paths, ngrams, MEME_STOP, memes as _memes
except ImportError:                                   # degrade: no sibling, no transcript mining
    iter_prompts = default_paths = ngrams = _memes = None
    MEME_STOP = set()

COMMON = set(MEME_STOP) | set(
    "make made get got go going know think see look want like time way thing things work working one two three new "
    "good great well back first last next still even really need please thanks okay ok yes yeah right sure done "
    "said say tell ask give take put keep let try use used every each many much lot little big small long short "
    "day today now then again sure while because before after where there here what why how who whom whose "
    "can could would should will shall may might must did does doing have having been being get gets getting "
    "file files code run running check part start end point able ever never always sometimes something nothing "
    "anything everything someone people person place word words way ways fact case number numbers list set "
    "step steps show turn add stop change follow open close full half whole different real true false best better "
    "worst high low left line page call hand find found help mean means read write wrote talk feel call came come "
    "went seem seems kind sort lot lots fine glad sorry maybe probably actually already yet soon later early late "
    "another same own sure world life year years week month hour minute question answer problem idea reason "
    "don't can't won't isn't it's that's i've you're".split())


HARNESS = re.compile(r"\[(Request interrupted|Pasted (text|content)|Image)[^\]]{0,120}\]|^(Ran|Called) .*$", re.I | re.M)


def load_glossary(path=GLOSSARY) -> dict:
    return json.loads(Path(path).read_text(encoding="utf-8"))


def _norm(s: str) -> str:
    return " ".join(s.lower().replace("-", " ").split())


def define(term: str, glossary: dict = None):
    """-> {term, meaning, quote, date, source, aliases} or None."""
    g = load_glossary() if glossary is None else glossary
    t = _norm(term)
    for k, v in g.items():
        if t == _norm(k) or t in (_norm(a) for a in v.get("aliases", [])):
            return {"term": k, **v}
    return None


def near(term: str, glossary: dict = None, n: int = 3) -> list:
    g = load_glossary() if glossary is None else glossary
    keys = {_norm(k): k for k in g}
    keys.update({_norm(a): k for k, v in g.items() for a in v.get("aliases", [])})
    return sorted({keys[m] for m in difflib.get_close_matches(_norm(term), list(keys), n=n, cutoff=0.6)})


def validate(glossary: dict) -> list:
    bad = []
    for k, v in glossary.items():
        if not isinstance(v, dict) or not str(v.get("meaning", "")).strip():
            bad.append(f"{k}: no meaning")
            continue
        if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", str(v.get("date", ""))):
            bad.append(f"{k}: date is not YYYY-MM-DD")
        if not str(v.get("quote", "")).strip() and not str(v.get("source", "")).strip():
            bad.append(f"{k}: neither a quote nor a stated source")
    return bad


def _known(glossary: dict) -> set:
    return {_norm(k) for k in glossary} | {_norm(a) for v in glossary.values() for a in v.get("aliases", [])}


def _covered(phrase: str, known: set) -> bool:
    p = f" {phrase} "
    return any(f" {k} " in p or f" {phrase} " in f" {k} " for k in known)


def candidates(paths, glossary: dict = None, method: str = "memes", top: int = 30, min_prompts: int = 3,
               max_chars: int = 2000, min_words: int = 2) -> list:
    """Max-coined / Max-favoured phrases absent from the glossary. -> [{phrase, score, prompts|adoptions, method}]
    freq counts phrases of min_words..3 words (min_words=1 adds single words, which are mostly topic words)."""
    if iter_prompts is None:
        raise RuntimeError("prompt-genealogy is not importable; cannot read transcripts")
    g = load_glossary() if glossary is None else glossary
    known = _known(g)
    if method == "memes":
        rows = [m for m in _memes(paths, top=0) if m["coined_by"] == "max" and not _covered(m["phrase"], known)
                and any(w not in COMMON for w in m["phrase"].split())]
        return [{"phrase": m["phrase"], "score": m["adoptions"], "adoptions": m["adoptions"],
                 "first": m["coined_ts"], "method": "memes"} for m in rows[:top]]
    if method != "freq":
        raise ValueError("method must be 'memes' or 'freq'")
    count = {}
    for p in iter_prompts(paths):
        text = HARNESS.sub(" ", p["text"][:max_chars])     # "[Request interrupted by user]", "[Pasted text #1]"
        for gram in ngrams(text, min_words, 3):
            count[gram] = count.get(gram, 0) + 1
    rows = []
    for phrase, c in count.items():
        words = phrase.split()
        rare = sum(w not in COMMON and not w.isdigit() and len(w) > 2 for w in words)
        if c < min_prompts or not rare or _covered(phrase, known):
            continue
        rows.append({"phrase": phrase, "score": round(c * rare / len(words) * (1 + 0.5 * (len(words) - 1)), 2),
                     "prompts": c, "method": "freq"})
    longer = {}
    for r in rows:
        longer.setdefault(r["prompts"], []).append(r["phrase"])
    rows = [r for r in rows if not any(o != r["phrase"] and f" {r['phrase']} " in f" {o} "
                                      for o in longer[r["prompts"]])]       # same count inside a longer phrase
    rows.sort(key=lambda r: (-r["score"], r["phrase"]))
    return rows[:top]


def _selftest() -> bool:
    import shutil
    import tempfile
    rng = random.Random("max-lexicon/selftest")
    ok = {}
    tmp = Path(tempfile.mkdtemp(prefix="max_lexicon_selftest_"))
    try:
        real = load_glossary()
        ok["the shipped glossary validates (meaning, date, quote-or-source) and holds the seed terms"] = (
            validate(real) == [] and all(define(t, real) for t in (
                "the pen", "cycle", "cage", "sex skills", "cross pollinate", "go", "#code", "state packet", "wave",
                "land")))
        ok["define: case/alias/hyphen-insensitive, unknown -> None, near() suggests the spelling"] = (
            define("PEN", real)["term"] == "the pen" and define("cross-pollination", real)["term"] == "cross pollinate"
            and define("frobnicate", real) is None and "cross pollinate" in near("cross polinat", real))
        bad = {"x": {"meaning": "", "date": "2026-10-16", "quote": "q"},
               "y": {"meaning": "m", "date": "16/10/2026", "quote": "q"},
               "z": {"meaning": "m", "date": "2026-10-16", "quote": "", "source": ""}, "w": "not a dict"}
        ok["planted bad glossary entries are each reported"] = len(validate(bad)) == 4

        def rec(text, ts, who="user"):
            content = text if who == "user" else [{"type": "text", "text": text}]
            return json.dumps({"type": who, "timestamp": ts, "sessionId": "s1", "message": {"content": content}})
        lines = [rec("run the spirit pass over these prompts and take the pen", "2026-10-01T10:00:00Z"),
                 rec("I ran the spirit pass you asked for", "2026-10-01T10:05:00Z", "assistant"),
                 rec("another spirit pass please, then the next step", "2026-10-02T10:00:00Z"),
                 rec("spirit pass again with the pen and the next step", "2026-10-03T10:00:00Z"),
                 rec("the next step is fine, do the spirit pass", "2026-10-04T10:00:00Z"),
                 rec("finished another spirit pass", "2026-10-04T10:05:00Z", "assistant"),
                 rec("take the pen and finish the next step", "2026-10-05T10:00:00Z"),
                 "{ broken json"]
        (tmp / "t.jsonl").write_text("\n".join(lines) + "\n", encoding="utf-8")
        gloss = {"the pen": real["the pen"]}
        fr = candidates([tmp], gloss, method="freq", min_prompts=3)
        phrases = [r["phrase"] for r in fr]
        ok["freq: Max's repeated coinage 'spirit pass' is a candidate, ranked first"] = (
            phrases[:1] == ["spirit pass"] and fr[0]["prompts"] == 4)
        ok["freq: common English ('the next step') and glossary terms ('the pen') are not candidates"] = (
            not any("next step" in p or p == "next" for p in phrases) and not any("pen" in p.split() for p in phrases))
        mm = candidates([tmp], gloss, method="memes")
        ok["memes: a Max-coined phrase Claude adopted is found with its adoption count"] = any(
            r["phrase"] == "spirit pass" and r["adoptions"] == 2 for r in mm)
        shuffled = lines[:]
        rng.shuffle(shuffled)
        (tmp / "t.jsonl").write_text("\n".join(shuffled) + "\n", encoding="utf-8")
        ok["freq candidates do not depend on line order (broken line skipped)"] = candidates(
            [tmp], gloss, method="freq", min_prompts=3) == fr
    except Exception as e:
        ok[f"selftest crashed: {type(e).__name__}: {e}"] = False
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    return all(ok.values())


def main(argv) -> int:
    argv = list(argv)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(errors="replace")
    if not argv or argv[0] == "--selftest":
        return 0 if _selftest() else 1
    if argv[0] == "define" and len(argv) > 1:
        term = " ".join(argv[1:])
        d = define(term)
        print(json.dumps(d, indent=1) if d else f"'{term}' is not in the glossary; near: {near(term) or 'none'}")
        return 0 if d else 1
    if argv[0] == "candidates":
        method = "freq" if "--freq" in argv else "memes"
        rest = [a for a in argv[1:] if a != "--freq"]
        top = 30
        if "--top" in rest:
            i = rest.index("--top")
            top = int(rest[i + 1])
            del rest[i:i + 2]
        for r in candidates(rest or default_paths(), method=method, top=top):
            print(f"{r['score']:8} {r['phrase']}")
        return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
