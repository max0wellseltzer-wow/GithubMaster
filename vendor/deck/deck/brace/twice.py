"""twice: one question, two independent answers, compared by code; only where they disagree goes to Max (V23).

Two `claude -p` calls (deck/brace/cascade.py's _call: the fuse and the child-session guard come with it), by default
on two different models so their mistakes are less alike. Or two answers that already exist (two threads, two
sessions), compared for nothing. Each answer is cut into claims (lines and sentences); a claim is matched to the other
answer's closest claim by shared words. A close pair whose numbers differ, or where one side negates, is a conflict;
a claim with no close match is said by one side only (unconfirmed, not wrong). Conflicts become one open question
(deck ask), so Max reads the disagreements instead of both answers.
"""
import re

MODELS = ("sonnet", "opus")
SAME = 0.5    # shared-word share at or above which two claims talk about the same thing
WORD = re.compile(r"[a-z][a-z0-9_'-]*|\d+(?:\.\d+)?")
NUM = re.compile(r"(?<![\w.])-?\d+(?:[.,]\d+)?%?")
NEG = {"not", "no", "never", "none", "cannot", "can't", "isn't", "doesn't", "don't", "won't", "without", "false"}
STOP = {"the", "a", "an", "and", "or", "of", "to", "in", "on", "is", "are", "be", "it", "that", "this", "for", "with",
        "as", "by", "at", "from", "so", "if", "then", "its", "was", "were", "has", "have", "will", "would", "can"}


def claims(text: str) -> list:
    """Lines and sentences of an answer, bullets and markup stripped; fragments under four words dropped."""
    out = []
    for ln in str(text or "").splitlines():
        ln = re.sub(r"^\s*(?:[-*+>]|\d+[.)]|#+)\s*", "", ln).replace("**", "").replace("`", "").strip()
        for s in re.split(r"(?<=[.!?;])\s+(?=[A-Z0-9])", ln):
            s = s.strip()
            if len(s.split()) >= 4:
                out.append(s)
    return out


def _words(s: str) -> set:
    return {w for w in WORD.findall(s.lower()) if w not in STOP and not w[0].isdigit()}


def _nums(s: str) -> set:
    return {n.replace(",", "") for n in NUM.findall(s)}


def _sim(a: set, b: set) -> float:
    return len(a & b) / len(a | b) if a and b else 0.0


def compare(a: str, b: str) -> dict:
    """{"agree": [(ca, cb)], "conflict": [(ca, cb, why)], "only_a": [..], "only_b": [..]}."""
    ca, cb = claims(a), claims(b)
    wa, wb = [_words(x) for x in ca], [_words(x) for x in cb]
    out = {"agree": [], "conflict": [], "only_a": [], "only_b": []}
    used = set()
    for i, x in enumerate(ca):
        best, j = max(((_sim(wa[i], wb[k]), k) for k in range(len(cb))), default=(0.0, -1))
        if best < SAME:
            out["only_a"].append(x)
            continue
        used.add(j)
        y = cb[j]
        na, nb = _nums(x), _nums(y)
        nega, negb = bool(set(x.lower().split()) & NEG), bool(set(y.lower().split()) & NEG)
        if na and nb and na != nb:
            out["conflict"].append((x, y, f"numbers differ: {sorted(na)} vs {sorted(nb)}"))
        elif nega != negb:
            out["conflict"].append((x, y, "one side says not"))
        else:
            out["agree"].append((x, y))
    out["only_b"] = [y for k, y in enumerate(cb) if k not in used and
                     max((_sim(wb[k], w) for w in wa), default=0.0) < SAME]
    return out


def ask_both(question: str, models=MODELS) -> list:
    """Two independent answers: [{"model", "answer", "cost", "error"?}]. Each call is fresh (no shared session)."""
    from deck.brace import cascade
    out = []
    for m in models[:2]:
        r = cascade._call(m, question)
        out.append({"model": m, **(r or {"answer": "", "cost": 0.0, "error": "no call ran (DECK_NO_LAUNCH or no claude)"})})
    return out


def question_text(question: str, d: dict, names=("A", "B")) -> str:
    """The open question Max gets: the conflicts only, each side quoted short."""
    parts = [f"twice: two answers to {question[:80]!r} disagree on {len(d['conflict'])} point(s)."]
    for x, y, why in d["conflict"][:5]:
        parts.append(f"{names[0]}: {x[:160]} | {names[1]}: {y[:160]} ({why})")
    return " ".join(parts)


def text(d: dict, names=("A", "B")) -> str:
    out = [f"twice: {len(d['agree'])} agreed, {len(d['conflict'])} conflict(s), "
           f"{len(d['only_a'])} said only by {names[0]}, {len(d['only_b'])} only by {names[1]}"]
    for x, y, why in d["conflict"]:
        out += [f"  CONFLICT ({why})", f"    {names[0]}: {x}", f"    {names[1]}: {y}"]
    for tag, rows in ((names[0], d["only_a"]), (names[1], d["only_b"])):
        for x in rows[:8]:
            out.append(f"  only {tag}: {x}")
    return "\n".join(out)
