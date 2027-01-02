"""Preventable replies: the text Max had to type because a session got something wrong, forgot, or asked.

Pure code, no model. Patterns are copied from GithubMaster (workshop/archived/.../lean-study/pipeline/goal_71.py
CORR, checked by hand at 12 of 15 true; goal_80.py claim corrections; restart_tests.py rejections;
loadout/kits/watch/watch/watch.mood/watch_mood.py SIGNS and SHOUT; skill-maestro hindsight.py NOT_OWNER).

Each reply gets a kind and a cause: the dial that most likely made it happen, so the blame lands on the right
setting (a repeat after a rebirth is the handoff's fault, not the model's):

    clarify   Max answers a question the session asked in its first turns      -> handoff, opener, ask_first
    claim     Max corrects a wrong claim                                       -> model, effort
    correct   Max corrects work                                                -> model, effort, check
    repeat    Max says again what he said before a rebirth or in another session -> handoff, rebirth_at, card_cap
    redo      Max asks again for what he asked in this task                     -> check, escalation
    mood      frustration with no other sign                                    -> every dial a little

The first message of a task is the task itself, never preventable. Max's own labels (deck window: "not a
correction", thumbs) calibrate the detector: precision per kind starts from the hand check (12/15) and moves.
"""
import hashlib
import json
import os
import re

from deck.base import store

CORR = re.compile(r"\b(i told you|i said|i already|that'?s not|that is not|not what i|you didn'?t|you did not|you forgot|"
                  r"wrong|incorrect|why did you|why do we|stop (doing|being|making)|i asked|i never|again\b|you (still|keep)|"
                  r"still (not|doesn|broken)|do not do|didn'?t work|doesn'?t work|does not work|not working|you removed|"
                  r"undo|revert|nope|no[,.!] )", re.I)
CLAIM = re.compile(r"\b(not true|you said|you claimed|that'?s not (right|true)|false|mistake|made that up|hallucinat)", re.I)
SIGNS = re.compile(r"still broken|doesn'?t work|does not work|not working|same error|\bagain\b|\bwtf\b|why does|!!", re.I)
SHOUT = re.compile(r"\b[A-Z]{4,}\b")
REJECT = ("The user doesn't want", "[Request interrupted", "User rejected", "The user rejected")
NOT_OWNER = ("<system-reminder>", "<command-", "<local-command", "<task-notification", "<agent-message",
             "<bash-", "<teammate-message", "This session is being continued", "Caveat:", "<user-prompt-submit-hook", "[SYSTEM NOTIFICATION")
WORD = re.compile(r"[a-z0-9']+")
CAUSES = {
    "clarify": {"handoff": 0.4, "opener": 0.3, "ask_first": 0.3},
    "claim": {"model": 0.6, "effort": 0.4},
    "correct": {"model": 0.4, "effort": 0.3, "check": 0.3},
    "repeat": {"handoff": 0.5, "rebirth_at": 0.25, "card_cap": 0.25},
    "redo": {"check": 0.5, "escalation": 0.5},
    "mood": {"*": 1.0},
}
PRIOR = {"correct": (12, 3), "claim": (8, 2), "clarify": (8, 2), "repeat": (8, 2), "redo": (8, 2), "mood": (5, 5)}
LABELS = "reply_labels.jsonl"


def notice(text: str) -> bool:
    """Text the harness sends as a prompt (a finished agent, a peer's message, a command's output): no person typed it."""
    return (text or "").lstrip().startswith(tuple(x for x in NOT_OWNER if x[0] in "<["))


def typed(text: str) -> bool:
    """Text Max typed (not a reminder, hook output, peer message, interrupt or summary)."""
    s = (text or "").lstrip()
    return bool(s) and not s.startswith(NOT_OWNER) and not s.startswith(REJECT)


def words(text: str) -> set:
    return set(WORD.findall(text.lower()))


def jaccard(a: set, b: set) -> float:
    from deck.handoff import library  # here: replies loads on the routing path, library only when it compares
    return library.jaccard(a, b)


def key(text: str) -> str:
    return hashlib.sha1(" ".join(sorted(words(text))).encode()).hexdigest()[:12]


def classify(turns: list, before: list | None = None) -> list:
    """turns: [{"who": "max"|"claude", "text": str}] in order, one task. before: Max's earlier messages (before a
    rebirth, other sessions). Returns [{i, kind, text, signs}] for each preventable reply."""
    before = [b for b in (before or []) if typed(b)]
    out, mine, claude_turns, last_claude = [], [], 0, ""
    for i, t in enumerate(turns):
        text = str(t.get("text") or "")
        if t.get("who") != "max":
            claude_turns += 1
            last_claude = text
            continue
        if not typed(text):
            continue
        if not mine:  # the task itself
            mine.append(text)
            continue
        w = words(text)
        signs = []
        kind = ""
        if CLAIM.search(text):
            kind = "claim"
        elif CORR.search(text):
            kind = "correct"
        if len(w) >= 5 and any(jaccard(w, words(m)) >= 0.5 for m in mine[-10:]):
            kind = kind or "redo"
            signs.append("same ask")
        elif len(w) >= 8 and any(jaccard(w, words(b)) >= 0.6 for b in before):
            kind = kind or "repeat"   # a correction said again stays a correction
            signs.append("said before")
        if not kind and claude_turns <= 3 and last_claude.rstrip().endswith("?"):
            kind = "clarify"
        if not kind and (SIGNS.search(text) or len(SHOUT.findall(text)) >= 2):
            kind = "mood"
        if kind:
            signs += [m.group(0) for m in (CORR.search(text), CLAIM.search(text), SIGNS.search(text)) if m]
            out.append({"i": i, "kind": kind, "text": text[:200], "signs": sorted(set(signs)), "key": key(text)})
        mine.append(text)
    return out


def labels() -> list:
    p = store.path(LABELS)
    if not os.path.isfile(p):
        return []
    out = []
    with open(p, encoding="utf-8") as f:
        for ln in f:
            try:
                out.append(json.loads(ln))
            except ValueError:
                pass
    return out


def label(key_: str, kind: str, true: bool) -> dict:
    """Max's button: this detected reply was (true) or was not (false) a preventable reply."""
    row = {"key": key_, "kind": kind, "true": bool(true)}
    with open(store.path(LABELS), "a", encoding="utf-8") as f:
        f.write(json.dumps(row) + "\n")
    return row


def precision(rows: list | None = None) -> dict:
    """{kind: share of detections that are real}, the hand-check prior plus Max's labels."""
    rows = labels() if rows is None else rows
    out = {}
    for kind, (a, b) in PRIOR.items():
        t = sum(1 for r in rows if r.get("kind") == kind and r.get("true"))
        f = sum(1 for r in rows if r.get("kind") == kind and not r.get("true"))
        out[kind] = round((a + t) / (a + b + t + f), 3)
    return out


def pava(xs: list, ys: list) -> list:
    """Isotonic (non-decreasing) fit by pool-adjacent-violators: [(x, fitted y)] (autotrade isotonic-calibration)."""
    pts = sorted(zip(xs, ys))
    blocks = []  # [sum_y, n, x_lo, x_hi]
    for x, y in pts:
        blocks.append([float(y), 1, x, x])
        while len(blocks) > 1 and blocks[-2][0] / blocks[-2][1] > blocks[-1][0] / blocks[-1][1]:
            s, n, lo, _ = blocks[-2]
            s2, n2, _, hi = blocks.pop()
            blocks[-1] = [s + s2, n + n2, lo, hi]
    return [(b[2], round(b[0] / b[1], 4)) for b in blocks]


def calibrate(found: list, labelled: list | None = None) -> float:
    """Expected number of real preventable replies among detections: each counts its kind's precision; where Max
    labelled enough (8+), an isotonic fit of truth on the number of signs refines it."""
    labelled = labels() if labelled is None else labelled
    prec = precision(labelled)
    fit = []
    if len(labelled) >= 8:
        fit = pava([len(r.get("signs") or []) for r in labelled], [1.0 if r.get("true") else 0.0 for r in labelled])
    keyed = {r["key"]: r["true"] for r in labelled if r.get("key")}
    tot = 0.0
    for f in found:
        if f.get("key") in keyed:
            tot += 1.0 if keyed[f["key"]] else 0.0
            continue
        p = prec.get(f["kind"], 0.5)
        if fit:
            n = len(f.get("signs") or [])
            q = next((y for x, y in reversed(fit) if x <= n), fit[0][1])
            p = (p + q) / 2
        tot += p
    return round(tot, 3)


def blame(found: list) -> dict:
    """{dial: share of the preventable replies charged to it}."""
    out = {}
    for f in found:
        for dial, w in CAUSES.get(f["kind"], {"*": 1.0}).items():
            out[dial] = round(out.get(dial, 0) + w, 3)
    return out
