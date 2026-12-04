"""Pick the harness that fits each prompt and hand it to Claude only when the situation changes.

    UserPromptSubmit hook:  python -S -B .claude/hooks/situations/situation.py
    SessionStart hook (matcher compact):  python -S -B .claude/hooks/situations/situation.py --reset
    python situation.py pick "<prompt>" [--how kw|score|nb|combo]    which harness, and the scores
    python situation.py --selftest

Twelve situations, one short harness each (harnesses/<name>.md, 430-720 bytes): debug, question, build, review,
research, creative, refactor, plan, gitops, docs, data, setup. A prompt that fits none (thanks, ok, continue) gets
nothing and keeps the harness already given.

Costs no Claude usage: the pick is plain Python on the prompt text, a few ms. Context cost: one harness's bytes the
first time its situation comes up in a session; a one-line pointer (about 70 bytes) when it comes back; nothing
when the situation did not change. After a compaction the record is wiped (the SessionStart hook), so the harness
is given again in full.

Overrides, typed anywhere in a prompt: `harness:<name>` forces one, `harness:off` / `harness:on` stop and restart
the hook for the session. Env SITUATIONS_OFF=1 stops it everywhere. State: .claude/situations/state/<session>.json.

How it picks (`how`; default PICKER below; the measured numbers are in README.md next to this file):
    kw     first keyword list that matches, in a fixed order
    score  every situation adds up its weighted patterns; highest wins if it clears a floor
    nb     naive Bayes on words and word pairs, trained on a labeled prompt set (model.json)
    combo  score when it is sure (wins by a margin), else nb, else nothing
    lr     softmax regression on the same tokens plus 4-letter word pieces
    either nb when very sure, else nb and lr agreeing
    strict nb (margin >= 5) and lr (probability >= 0.95) must agree; else no harness.  The default: Max's ruling
           2026-11-28, "never the wrong harness; none when unsure".
"""

import json
import math
import os
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
HARNESSES = HERE / "harnesses"
MODEL = HERE / "model.json"
PICKER = "strict"
NAMES = ["debug", "question", "build", "review", "research", "creative", "refactor", "plan", "gitops", "docs",
         "data", "setup"]

# Weighted patterns. \b at the start only, so "fix" also hits "fixing", "fixes".
P = {
    "debug": [(3, r"\btraceback\b|\bstack ?trace\b|\bexception\b|\bsegfault|\bcrash|\bpanic(ked|s)?\b"),
              (3, r"\w*error\b|\bfail(s|ed|ing|ure)?\b|\bbroke(n)?\b|\bbug(gy|s)?\b|\bregression\b|\bflak(y|ey)"),
              (2, r"\bfix\b|\bdebug|\bnot working\b|\bdoes(n'?t| not) work|\bwon'?t (run|start|load|build|compile)"),
              (2, r"\bwrong (output|result|value|number|answer)|\bhangs?\b|\btimes? out\b|\bundefined\b|\bnull\b"),
              (1, r"\bwhy (is|does|did) .{0,40}(fail|break|crash|wrong|slow|empty|null|undefined)"),
              (2, r"\b(4\d\d|5\d\d) (error|response)|\bexit (code|status) [1-9]|\bnan\b|\bkeyerror|\bnpe\b")],
    "question": [(2, r"^(what|why|how|where|when|which|who|is|are|does|do|can|should|could|would)\b"),
                 (2, r"\bexplain\b|\bwhat does\b|\bwhat is\b|\bhow does\b|\bwhat'?s the difference\b|\bmeaning of\b"),
                 (1, r"\?\s*$"), (1, r"\bright\?|\bcorrect\?|\bam i\b|\bdo we\b|\bis there\b|\bwhere (is|are|do)\b"),
                 (2, r"\bwalk me through\b|\bhelp me understand\b|\bclarify\b|\btell me (about|what|how|why)\b")],
    "build": [(3, r"\b(add|create|build|implement|write|make|generate|scaffold) (a|an|the|new|me|some|support)\b"),
              (2, r"\bnew (feature|endpoint|page|component|script|command|tool|module|class|function|api|screen)"),
              (2, r"\bimplement|\bscaffold|\bprototype\b|\bfeature\b|\bendpoint\b|\bsupport for\b"),
              (1, r"\b(add|create|build|make|write)\b")],
    "review": [(3, r"\breview\b|\baudit\b|\bcode review\b|\bcritique\b|\bsecond (pair of eyes|opinion)"),
               (2, r"\blook over\b|\blook at (my|this|the) (diff|pr|change|code|branch)|\bsanity.?check"),
               (2, r"\bany (issues|problems|bugs|holes)\b|\bwhat'?s wrong with\b|\bspot\b|\bpoke holes\b|\bnitpick"),
               (1, r"\bdiff\b|\bpull request\b|\bpr\b|\bsecurity (hole|issue|check)|\bvulnerab")],
    "research": [(3, r"\bresearch\b|\bcompare\b|\bvs\.?\b|\bversus\b|\balternatives?\b|\bbest practices?\b"),
                 (2, r"\b(library|libraries|framework|package|service|tool|sdk)s? (for|to|that)\b|"
                     r"\bwhich (library|tool|framework|db|database|service)"),
                 (2, r"\blook up\b|\bfind out\b|\bdocs for\b|\bdocumentation (for|on)\b|\bstate of the art\b|\bsurvey\b"),
                 (1, r"\bpros and cons\b|\bworth (it|using|switching)\b|\bwhat do people use\b|\bon the (web|internet)")],
    "creative": [(3, r"\bbrainstorm|\bideas?\b|\bcreative\b|\bnovel\b|\boriginal\b|\binvent|\bout(side)? (of )?the box"),
                 (2, r"\bname (for|it|this|ideas)|\bnaming\b|\bconcept\b|\bunique\b|\bfresh (take|approach|angle)"),
                 (2, r"\bwhat if\b|\bwild\b|\bimagine\b|\bcome up with\b|\bunusual\b|\bnobody has\b|\bnever been done"),
                 (1, r"\bgame (idea|concept|mechanic)|\btagline|\bslogan|\bstory\b|\btheme\b")],
    "refactor": [(3, r"\brefactor|\brename\b|\bclean ?up\b|\bdedupe|\bde-?duplicate|\bextract (a |the |this )?\w+"),
                 (2, r"\bsplit (this|the|it)\b|\bmove (the|this|it|all)\b.{0,40}\b(to|into)\b|\brestructure|"
                     r"\breorganize the code"),
                 (2, r"\bmigrate (from|to)\b|\bconvert (to|all)\b|\breplace all\b|\bsimplify\b|\btidy\b|\bdry\b"),
                 (1, r"\bwithout changing (behavior|behaviour|what it does)|\bsame behavio")],
    "plan": [(3, r"\bplan\b|\broadmap\b|\barchitect|\bhow should (we|i) (approach|structure|design|do)"),
             (2, r"\bdesign (the|a|an)\b|\bstrategy\b|\bapproach\b|\bsteps? to\b|\bbefore (we|i|you) (start|code|build)"),
             (2, r"\btrade-?offs?\b|\bphases?\b|\bmilestones?\b|\bbreak (it|this) down\b|\bwhere (do|should) (we|i) start")],
    "gitops": [(3, r"\bcommit\b|\bpush\b|\bmerge\b|\brebase\b|\bcherry-?pick|\bgit\b|\bbranch(es)?\b|\bstash\b"),
               (3, r"\bpull request\b|\bopen a pr\b|\bmake a pr\b|\bdeploy|\brelease\b|\btag (it|v\d|a release)"),
               (2, r"\brevert\b|\brollback|\broll back|\bship it\b|\bforce.?push|\bsquash")],
    "docs": [(3, r"\breadme\b|\bdocs?\b|\bdocumentation\b|\bdocstrings?\b|\bchangelog\b|\bcomments? (to|for|in)\b"),
             (2, r"\borgani[sz]e|\bsort (the|this|my|these) (folder|files|repo)|\bfolder (structure|layout)|\bwrite ?up\b"),
             (2, r"\bdocument (the|this|how|it)\b|\bnotes? (on|about|for)\b|\bguide\b|\btutorial\b|\bhow-?to\b")],
    "data": [(3, r"\bcsv\b|\bdataset|\bdataframe|\bpandas\b|\bmetrics?\b|\bbenchmark|\bstatistic|\bstats\b"),
             (2, r"\banaly[sz]e|\banalysis\b|\bchart\b|\bplot\b|\bgraph (of|the)\b|\bhistogram|\baverage\b|\bmedian\b"),
             (2, r"\blogs? (show|for|from)\b|\bhow many\b|\bpercent|\bcorrelat|\btrend|\boutliers?\b|\bp\d\d\b"),
             (1, r"\bnumbers\b|\bresults\b|\bspreadsheet|\bexcel\b|\bsql query\b|\btokens? (used|spent)")],
    "setup": [(3, r"\binstall|\bconfigure|\bconfig\b|\bsetup\b|\bset up\b|\bsettings?\b|\benv (var|file)|\.env\b"),
              (2, r"\bdocker|\bci\b|\bgithub actions\b|\bworkflow file|\bhooks?\b|\bplugins?\b|\bmcp\b|\bdependenc"),
              (2, r"\bpip\b|\bnpm\b|\bbrew\b|\bapt\b|\bvenv\b|\bpath variable|\bpermissions? (mode|rule)|\bclaude\.md\b")],
}
RX = {k: [(w, re.compile(r, re.I)) for w, r in v] for k, v in P.items()}
NONE = re.compile(r"^\W*(ok(ay)?|k|yes|yep|yeah|y|no|nope|thanks?|thank you|thx|ty|cool|nice|great|lol|hmm+|go|do it|"
                  r"continue|proceed|next|sure|sounds good|perfect|got it|ok go|go ahead|lgtm|done)\W*$", re.I)
ORDER = ["gitops", "debug", "review", "refactor", "creative", "research", "plan", "data", "setup", "docs", "build",
         "question"]
FLOOR, MARGIN = 2, 2
PROB = 0.5   # lr: probability the top situation needs to be given
STRICT = (5.0, 0.95)   # strict: nb margin and lr probability both needed (0 wrong held out)
SURE = 1.0   # nb: log margin over the runner-up needed to give a harness
SLASH = {"/plan": "plan", "/review": "review", "/debug": "debug", "/research": "research", "/docs": "docs",
         "/grill-me": "plan", "/brainstorm": "creative", "/refactor": "refactor", "/commit": "gitops"}
WORD = re.compile(r"[a-z][a-z0-9_']+")


def text(prompt: str) -> str:
    return " ".join(prompt.split())[:2000]


def scores(prompt: str) -> dict:
    t = text(prompt)
    return {k: sum(w for w, rx in pats if rx.search(t)) for k, pats in RX.items()}


def by_kw(prompt: str):
    t = text(prompt)
    for k in ORDER:
        if any(rx.search(t) for w, rx in RX[k] if w >= 2):
            return k
    return None


def by_score(prompt: str, sure: bool = False):
    ranked = sorted(scores(prompt).items(), key=lambda kv: (-kv[1], ORDER.index(kv[0])))
    (k1, v1), (_, v2) = ranked[0], ranked[1]
    if v1 < FLOOR or (sure and v1 - v2 < MARGIN):
        return None
    return k1


def tokens(prompt: str, hits: bool = True) -> list:
    """Words, word pairs, and (hits) one marker per situation whose patterns score 2 or more: the keyword
    lists become evidence the model weighs, not rules that decide."""
    t = text(prompt)
    w = WORD.findall(t.lower())
    out = w + [a + "_" + b for a, b in zip(w, w[1:])]
    if len(w) <= 3:
        out.append("~short")
    if hits:
        out += [f"~{k}{min(v, 6)}" for k, v in scores(t).items() if v >= 2]
    return out


def train(rows: list, hits: bool = True, chars: bool = False, alpha: float = 0.5) -> dict:
    """Document counts of each token per label; `none` is a label too, so an ack is learned, not listed."""
    counts, docs, vocab = {}, {}, set()
    for r in rows:
        lab = r["label"] if r["label"] in NAMES else "none"
        c = counts.setdefault(lab, {})
        docs[lab] = docs.get(lab, 0) + 1
        for t in set(features(r["prompt"], hits, chars)):
            c[t] = c.get(t, 0) + 1
            vocab.add(t)
    return {"counts": counts, "docs": docs, "vocab": len(vocab), "hits": hits, "chars": chars, "alpha": alpha}


_M = None


def model():
    global _M
    if _M is None:
        _M = json.loads(MODEL.read_text()) if MODEL.exists() else {}
    return _M


def nb_rank(prompt: str, m: dict | None = None) -> list:
    """[(log score, label)], best first. Only tokens seen in training count."""
    m = m or model()
    if not m:
        return []
    total = sum(m["docs"].values())
    known = m.get("_known") or m.setdefault("_known", set().union(*[set(c) for c in m["counts"].values()]))
    toks = [t for t in features(prompt, m.get("hits", True), m.get("chars", False)) if t in known]
    a = m.get("alpha", 0.5)
    out = []
    for k, c in m["counts"].items():
        n = m["docs"][k]
        out.append((math.log(n / total) + sum(math.log((c.get(t, 0) + a) / (n + 2 * a)) for t in toks), k))
    return sorted(out, reverse=True) if toks else []


def by_nb(prompt: str, m: dict | None = None, sure: float = 0.0):
    """Best label, None when it is `none`, or when it beats the runner-up by less than `sure` (log units)."""
    r = nb_rank(prompt, m)
    if not r or r[0][1] == "none":
        return None
    if len(r) > 1 and r[0][0] - r[1][0] < sure:
        return None
    return r[0][1]


LABELS = NAMES + ["none"]


def features(prompt: str, hits: bool = True, chars: bool = True) -> list:
    """tokens(), plus (chars) 4-letter pieces of each word, so typos and word endings still match."""
    f = tokens(prompt, hits)
    if chars:
        for w in set(WORD.findall(text(prompt).lower())):
            w = f"<{w}>"
            f += [f"#{w[i:i + 4]}" for i in range(max(1, len(w) - 3))]
    return list(set(f))


def train_lr(rows: list, hits: bool = True, chars: bool = True, epochs: int = 25, l2: float = 1e-4,
             rate: float = 0.5, seed: int = 7) -> dict:
    """Softmax regression over LABELS, trained with AdaGrad. Features seen once only are dropped."""
    import random
    seen = {}
    data = []
    for r in rows:
        f = features(r["prompt"], hits, chars)
        data.append((f, LABELS.index(r["label"] if r["label"] in NAMES else "none")))
        for x in f:
            seen[x] = seen.get(x, 0) + 1
    keep = {x for x, c in seen.items() if c >= 2}
    data = [([x for x in f if x in keep], y) for f, y in data]
    L = len(LABELS)
    W = {x: [0.0] * L for x in keep}
    G = {x: [1e-8] * L for x in keep}
    b, gb = [0.0] * L, [1e-8] * L
    rnd = random.Random(seed)
    for _ in range(epochs):
        rnd.shuffle(data)
        for f, y in data:
            z = [b[j] + sum(W[x][j] for x in f) for j in range(L)]
            mx = max(z)
            e = [math.exp(v - mx) for v in z]
            tot = sum(e)
            for j in range(L):
                g = e[j] / tot - (1.0 if j == y else 0.0)
                gb[j] += g * g
                b[j] -= rate * g / math.sqrt(gb[j])
                for x in f:
                    gx = g + l2 * W[x][j]
                    G[x][j] += gx * gx
                    W[x][j] -= rate * gx / math.sqrt(G[x][j])
    W = {x: [round(v, 3) for v in w] for x, w in W.items() if max(abs(v) for v in w) >= 0.01}
    return {"kind": "lr", "labels": LABELS, "w": W, "b": [round(v, 3) for v in b], "hits": hits, "chars": chars}


def lr_probs(prompt: str, m: dict | None = None) -> list:
    """[(probability, label)], best first."""
    m = m or model()
    if not m or m.get("kind") != "lr":
        return []
    L, W = len(m["labels"]), m["w"]
    f = [x for x in features(prompt, m["hits"], m["chars"]) if x in W]
    z = [m["b"][j] + sum(W[x][j] for x in f) for j in range(L)]
    mx = max(z)
    e = [math.exp(v - mx) for v in z]
    tot = sum(e)
    return sorted(((v / tot, k) for v, k in zip(e, m["labels"])), reverse=True)


def by_lr(prompt: str, m: dict | None = None, prob: float | None = None):
    """Best label if it is a situation and its probability is at least `prob` (default PROB)."""
    r = lr_probs(prompt, m)
    if not r or r[0][1] == "none" or r[0][0] < (PROB if prob is None else prob):
        return None
    return r[0][1]


def pick(prompt: str, how: str = PICKER, m: dict | None = None):
    """The situation for a prompt, or None. Same front rules in every picker: an ack is None; `harness:<name>`
    and a known slash word decide first."""
    t = text(prompt)
    if not t or NONE.match(t):
        return None
    forced = re.search(r"\bharness:([a-z]+)", t)
    if forced and forced.group(1) in NAMES:
        return forced.group(1)
    first = t.split()[0].lower()
    if first in SLASH:
        return SLASH[first]
    if how == "front":
        return "?"
    if how == "kw":
        return by_kw(t)
    if how == "score":
        return by_score(t)
    if how in ("nb", "hyb", "hybc"):
        return by_nb(t, (m or model()).get("nb", m), SURE)
    if how == "lr":
        return by_lr(t, m)
    if how == "strict":
        m = m or model()
        a = by_nb(t, m.get("nb"), STRICT[0]) if m else None
        return a if a and a == by_lr(t, m.get("lr"), STRICT[1]) else None
    if how == "agree":
        m = m or model()
        a = by_nb(t, m.get("nb"), SURE) if m else None
        return a if a and a == by_lr(t, m.get("lr")) else None
    if how == "either":
        m = m or model()
        a = by_nb(t, m.get("nb"), SURE + 2) if m else None
        return a or (by_nb(t, m.get("nb"), SURE) if by_nb(t, m.get("nb"), 0) == by_lr(t, m.get("lr")) else None)
    if how == "lrc":
        return by_score(t, sure=True) or by_lr(t, m)
    if how == "combo":
        return by_score(t, sure=True) or by_nb(t, m, SURE)
    raise ValueError(how)


# ---- the hook ----

def state_path(repo: Path, session: str) -> Path:
    safe = re.sub(r"[^A-Za-z0-9_-]", "", session or "")[:80] or "nosession"
    return repo / ".claude" / "situations" / "state" / f"{safe}.json"


def load(p: Path) -> dict:
    try:
        return json.loads(p.read_text())
    except (OSError, ValueError):
        return {}


def decide(prompt: str, st: dict, how: str = PICKER):
    """(text to inject or None, new state). Pure apart from reading a harness file; hook and selftest share it."""
    st = {"last": st.get("last"), "given": list(st.get("given", [])), "off": st.get("off", False)}
    if "harness:off" in prompt:
        st["off"] = True
        return "Situation harnesses off for this session.", st
    if "harness:on" in prompt:
        st["off"] = False
    if st["off"]:
        return None, st
    k = pick(prompt, how)
    if k is None or k == st["last"]:
        return None, st
    st["last"] = k
    if k in st["given"]:
        return f"HARNESS {k} again: follow the {k} harness given earlier in this session.", st
    st["given"].append(k)
    return (HARNESSES / f"{k}.md").read_text().strip(), st


def _input() -> dict:
    try:
        told = json.load(sys.stdin)
    except ValueError:
        return {}
    return told if isinstance(told, dict) else {}     # a list, string or null is no hook input: say nothing


def hook() -> int:
    if os.environ.get("SITUATIONS_OFF") == "1":
        return 0
    data = _input()
    repo = Path(os.environ.get("CLAUDE_PROJECT_DIR") or data.get("cwd") or ".")
    p = state_path(repo, data.get("session_id", ""))
    say, st = decide(data.get("prompt", ""), load(p))
    try:
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps(st))
    except OSError:
        pass
    if say:
        print(json.dumps({"hookSpecificOutput": {"hookEventName": "UserPromptSubmit", "additionalContext": say}}))
    return 0


def reset() -> int:
    data = _input()
    repo = Path(os.environ.get("CLAUDE_PROJECT_DIR") or data.get("cwd") or ".")
    p = state_path(repo, data.get("session_id", ""))
    if p.exists():
        p.unlink()
    return 0


def selftest() -> int:
    bad = [f"no harness file {k}.md" for k in NAMES if not (HARNESSES / f"{k}.md").is_file()]
    cases = [("thanks", None), ("ok go", None), ("continue", None),
             ("pytest fails with KeyError: 'price' in cart.py", "debug"),
             ("push this to my branch and open a PR", "gitops"),
             ("brainstorm 10 names for a puzzle game", "creative"),
             ("harness:review whatever", "review"), ("/plan the migration", "plan")]
    for how in ("kw", "score", "combo"):
        for prompt, want in cases:
            got = pick(prompt, how)
            if got != want:
                bad.append(f"{how}: {prompt!r} gave {got}, want {want}")
    st, seen = {}, []
    for pr in ["fix the failing test in cart.py", "still failing, same error", "now commit and push it",
               "the test fails again with a new error", "harness:off", "explain what cart.py does"]:
        say, st = decide(pr, st, "kw")
        seen.append(say)
    a, b, c, d, e, f = seen
    if not (a and a.startswith("HARNESS debug") and b is None and c and c.startswith("HARNESS gitops")
            and d and "again" in d and e and f is None):
        bad.append(f"decide sequence wrong: {seen}")
    import subprocess
    import tempfile
    away = tempfile.mkdtemp()                         # its state is written here, not in this repo
    for odd in ("[]", '"x"', "null"):                 # JSON that is no object: the hook stays quiet, never exit 1
        run = subprocess.run([sys.executable, "-S", "-B", __file__], input=odd, capture_output=True, text=True, cwd=away,
                             env={**os.environ, "SITUATIONS_OFF": "", "CLAUDE_PROJECT_DIR": away})
        if run.returncode or run.stdout.strip():
            bad.append(f"stdin {odd} gave exit {run.returncode}: {(run.stderr or run.stdout).strip()[-80:]}")
    for line in bad:
        print("FAIL", line)
    print("selftest:", "PASS" if not bad else f"{len(bad)} failed")
    return 1 if bad else 0


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[:1] == ["--selftest"]:
        sys.exit(selftest())
    if a[:1] == ["--reset"]:
        sys.exit(reset())
    if a[:1] == ["pick"]:
        how = a[a.index("--how") + 1] if "--how" in a else PICKER
        print(pick(a[1], how), {k: v for k, v in scores(a[1]).items() if v})
        sys.exit(0)
    sys.exit(hook())
