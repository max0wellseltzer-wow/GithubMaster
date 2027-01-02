"""sense: what a request means, read by code in well under a millisecond. The one reader every routing build shares.

A semantic router is a small classifier plus rules (IBM's "semantic routing" talk, 2026; vLLM Semantic Router). This
is the classifier, in the standard library: no model, no download, no network.

  meaning(text)     a bag of concepts: words are folded to stems and synonym groups ("error", "bug", "crash" are one
                    concept; "what's", "figure out", "diagnose" are another), so two wordings of one ask compare equal
  similar(a, b)     cosine of two meanings, 0..1
  same_ask(a, b)    that cosine when the subjects (file names, numbers, names) agree too, else 0
  difficulty(text)  routine | standard | hard, with the signals that decided it
  script(text)      the writing system most letters are in (latin, cjk, cyrillic, arabic, ...), and its share
  rung(text)        the model a call needs: the cheapest that its difficulty and language allow
  log(...)          one line per routing decision in DECK_HOME/lace/router.jsonl (deck router reads it)

Standard library only, no Deck imports: the fast hook path loads it.
"""
import json
import math
import os
import re
import time
import unicodedata

LADDER = ["haiku", "sonnet", "opus"]  # cheapest first; "opus" also means "leave the session's own model"

# phrases first (longest wins), then single words; each folds to one concept
PHRASES = [
    (r"\b(?:figure|find|work|sort) out\b|\bwhat(?:'s| is| was)\b|\bwhats\b|\btell me\b|\bdiagnos\w*|\bidentify\b|"
     r"\bpinpoint\b|\btrack down\b|\bwhat went wrong\b", " _identify "),
    (r"\broot cause\b|\bwhy (?:does|do|is|did|would)\b", " _cause "),
    (r"\bonly (?:fails?|happens?|breaks?)\b|\bintermittent\w*|\bflak\w+|\bsometimes fails?\b|\bunder load\b|"
     r"\brace condition\b|\bdeadlock\w*|\bheisenbug\b", " _elusive "),
    (r"\btime ?zones?\b|\bdst\b|\butc\b|\bdaylight saving\b", " _timezone "),
    (r"\bstep by step\b|\bend to end\b|\btrade-?offs?\b", " _deep "),
]
GROUPS = {
    "_fault": "error errors bug bugs fault faults failure failures fail fails failing failed exception exceptions crash "
              "crashes crashing crashed broken breaks breaking issue issues problem problems defect regression "
              "traceback stacktrace panic",
    "_fix": "fix fixes fixing fixed repair patch resolve solve correct",
    "_list": "list ls show display print enumerate dir tree",
    "_read": "read open cat view look peek check see",
    "_summary": "summarize summarise summary summaries tldr recap condense digest gist overview",
    "_find": "find search grep locate where lookup",
    "_count": "count how many number",
    "_files": "file files folder folders directory directories path paths",
    "_test": "test tests testing spec specs unittest pytest suite",
    "_log": "log logs logging output stdout stderr trace",
    "_plan": "plan design architect architecture approach strategy redesign rethink",
    "_debug": "debug debugging investigate analyse analyze reason prove proof derive",
    "_change": "refactor rewrite migrate migration port restructure overhaul",
    "_risk": "security secure auth authentication permission permissions concurrency concurrent thread threads async "
             "lock locks memory leak leaks performance optimize",
    "_rename": "rename format reformat lint typo spelling whitespace bump",
    "_code": "code function functions class classes method module script",
    "_comment": "comment comments docstring docstrings note notes",
}
WORD2 = {w: g for g, ws in GROUPS.items() for w in ws.split()}
STOP = set("a an the this that these those it its is are was were be been to of in on at for from by with and or "
           "but if then so do does did me my we our you your i please can could would should will just also some "
           "any all again into about up out over".split())
TOKEN = re.compile(r"[a-z0-9_]+")

ROUTINE = {"_list", "_read", "_summary", "_find", "_count", "_rename", "_files"}
HARD = {"_cause", "_elusive", "_plan", "_debug", "_change", "_risk", "_deep"}


def _stem(w: str) -> str:
    for suf in ("ing", "ed", "es", "s"):
        if len(w) > len(suf) + 3 and w.endswith(suf):
            return w[: -len(suf)]
    return w


def tokens(text: str) -> list:
    t = " " + (text or "").lower().replace("’", "'") + " "
    for pat, concept in PHRASES:
        t = re.sub(pat, concept, t)
    out = []
    for w in TOKEN.findall(t):
        if w.startswith("_"):
            out.append(w)
        elif w not in STOP and len(w) > 1:
            out.append(WORD2.get(w) or _stem(w))
    return out


def meaning(text: str) -> dict:
    """{concept: weight}. Concepts count double: they carry the ask; plain words carry the subject."""
    v: dict = {}
    for w in tokens(text):
        v[w] = v.get(w, 0.0) + (2.0 if w.startswith("_") else 1.0)
    return v


def similar(a, b) -> float:
    va = a if isinstance(a, dict) else meaning(a)
    vb = b if isinstance(b, dict) else meaning(b)
    if not va or not vb:
        return 0.0
    dot = sum(x * vb.get(k, 0.0) for k, x in va.items())
    return dot / (math.sqrt(sum(x * x for x in va.values())) * math.sqrt(sum(x * x for x in vb.values())))


def same_ask(a: str, b: str, at: float = 0.8) -> float:
    """similar(a, b) when the two ask the same thing about the same subject, else 0. The subject (the plain words:
    file names, numbers, names) must mostly agree too, so "the error in auth.py" never answers "the error in db.py"."""
    ta, tb = tokens(a), tokens(b)
    sa, sb = {w for w in ta if not w.startswith("_")}, {w for w in tb if not w.startswith("_")}
    if (sa or sb) and len(sa & sb) / len(sa | sb) < 0.6:
        return 0.0
    s = similar(a, b)
    return s if s >= at else 0.0


def script(text: str) -> tuple:
    """(writing system of most letters, its share of all letters). Latin text is "latin"."""
    n, by = 0, {}
    for ch in (text or "")[:4000]:
        if not ch.isalpha():
            continue
        n += 1
        if ch.isascii():
            k = "latin"
        else:
            name = unicodedata.name(ch, "")
            k = ("cjk" if name.startswith(("CJK", "HIRAGANA", "KATAKANA", "HANGUL")) else
                 name.split(" ")[0].lower() if name else "other")
            if k in ("latin",):
                k = "latin"
        by[k] = by.get(k, 0) + 1
    if not n:
        return "latin", 0.0
    foreign = {k: c for k, c in by.items() if k != "latin"}
    if foreign:
        k = max(foreign, key=foreign.get)
        if foreign[k] / n >= 0.15:  # a few names or symbols do not make a text foreign
            return k, round(foreign[k] / n, 2)
    return "latin", round(by.get("latin", 0) / n, 2)


def difficulty(text: str) -> dict:
    """{"tier": routine|standard|hard, "score": int, "why": [signals]}. Routine: an ask to list, read, find, count or
    summarize with nothing hard in it. Hard: a cause to find, something elusive, a plan, a rewrite or a risky area,
    or a long ask with code in it."""
    toks = set(tokens(text))
    why, score = [], 0
    hard = sorted(toks & HARD)
    if hard:
        score += 2 * len(hard)
        why += [h[1:] for h in hard]
    if "_fault" in toks and ("_identify" in toks or "_fix" in toks or "_timezone" in toks):
        score += 1
        why.append("a fault to find or fix")
    if "_timezone" in toks:
        score += 1
        why.append("time zones")
    n = len(text or "")
    if n > 1500:
        score += 1
        why.append(f"long ({n} chars)")
    if "```" in (text or "") or "Traceback (most recent call last)" in (text or ""):
        score += 1
        why.append("code or a traceback")
    routine = sorted(toks & ROUTINE)
    if score == 0 and routine:
        return {"tier": "routine", "score": -1, "why": [r[1:] for r in routine]}
    return {"tier": "hard" if score >= 3 else "standard", "score": score, "why": why or ["no routine or hard signal"]}


def rung(text: str, floor: str = "haiku") -> dict:
    """{"model", "tier", "script", "why"}: routine to haiku, standard to sonnet, hard to opus; text mostly in another
    writing system never goes below sonnet (the small model is weakest outside English); never below floor."""
    d = difficulty(text)
    i = {"routine": 0, "standard": 1, "hard": 2}[d["tier"]]
    sc, share = script(text)
    why = [f"{d['tier']} ({', '.join(d['why'])})"]
    if sc != "latin" and i < 1:
        i = 1
        why.append(f"{share:.0%} {sc} text: multilingual floor")
    if floor in LADDER and LADDER.index(floor) > i:
        i = LADDER.index(floor)
        why.append(f"floor {floor}")
    return {"model": LADDER[i], "tier": d["tier"], "script": sc, "why": "; ".join(why)}


# ---- telemetry: one line per decision ----

def _home() -> str:
    return os.environ.get("DECK_HOME") or os.path.join(os.path.expanduser("~"), ".deck")


def log_path() -> str:
    p = os.path.join(_home(), "lace", "router.jsonl")
    os.makedirs(os.path.dirname(p), exist_ok=True)
    return p


CAP = 2_000_000  # bytes; past it the older half is dropped


def log(build: str, decision: str, ms: float, **extra) -> None:
    """build: which router decided; decision: what it did; ms: how long deciding took."""
    p = log_path()
    try:
        if os.path.getsize(p) > CAP:
            with open(p, encoding="utf-8") as f:
                keep = f.readlines()
            with open(p, "w", encoding="utf-8") as f:
                f.writelines(keep[len(keep) // 2:])
    except OSError:
        pass
    try:
        with open(p, "a", encoding="utf-8", errors="replace") as f:
            f.write(json.dumps({"t": round(time.time(), 3), "build": build, "decision": decision,
                                "ms": round(ms, 3), **extra}, ensure_ascii=False) + "\n")
    except OSError:
        pass


def read_jsonl(p: str) -> list:
    """Every line of a JSON-lines file that parses; [] when it is missing."""
    out = []
    try:
        with open(p, encoding="utf-8") as f:
            for ln in f:
                try:
                    out.append(json.loads(ln))
                except ValueError:
                    pass
    except OSError:
        pass
    return out


def rows() -> list:
    return read_jsonl(log_path())


def clock() -> float:
    return time.perf_counter()


def since(t0: float) -> float:
    return (time.perf_counter() - t0) * 1000
