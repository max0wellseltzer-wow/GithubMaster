"""promise_ledger - every commitment Claude made to Max in a transcript, checked against what was later done.

    python promise_ledger.py ledger <transcript.jsonl> [--since LINE] [--all] [--sample K] [--seed S] [--json]
    python promise_ledger.py ledger <transcript.jsonl> --offers [--since LINE] [--top N] [--json]
    python promise_ledger.py --selftest

--offers grades my SOFT offers ("could also", "want me to", "if you like", "Optional:" / "Next:" rows) with the same
matcher: DECLINED (released), TAKEN (Max said yes, then done), DONE-UNASKED (done, no yes), OPEN; then ranks the OPEN
ones into a do-next queue (times re-offered, then recency, then object specificity).

Streams a Claude Code transcript (JSONL, one event per line) twice and never holds it in memory:
  pass 1  finds promises in ASSISTANT text blocks ("I'll ...", "I will ...", "next I ...", "once X finishes, I'll ...",
          "Next steps:" lists, and conditionals such as "say go and I'll ..."), Max's own messages (peer-session
          messages, idle notices and skill loads are NOT Max), turn boundaries, compaction summaries, and a document
          frequency per token (so each promise is keyed by its RAREST object tokens and its identifiers);
  pass 2  searches LATER events inside the promise's own task window (until Max's Nth next message, a compaction
          counts as one) for ONE unit - one tool_use input, one sentence of later text, one line of a tool result -
          that carries enough of the promise.
Verdicts: KEPT (pointer = line + snippet), NO EVIDENCE (open; age in events and compactions since), RELEASED (Max
said stop / don't / instead on that object in a short message, or a conditional's condition never arrived),
UNCHECKABLE (a standing policy, a vague object, or "what I'll build" - not a commitment a tool can grade).
Matching is heuristic: token overlap, not meaning. Use --sample to hand-check precision before trusting the counts.
"""
from __future__ import annotations

import json
import math
import random
import re
import sys
import tempfile
from collections import Counter
from pathlib import Path

sys.dont_write_bytecode = True

APOS = "['’]"
WILL = rf"I(?:{APOS}ll| will| am going to|{APOS}m going to)"
P_COND = [re.compile(rf"\b(?:say|reply|answer|type)\s+[\"'“`*]*(?P<word>[\w-]+)[\"'”`*,.]*\s*(?:,|and|-)?\s*(?:and\s+)?{WILL}\s+(?P<obj>.+)", re.I),
          re.compile(rf"\bif you (?:want|like|say|approve|agree|'d like|would like)\b[^,.;]*,\s*{WILL}\s+(?P<obj>.+)", re.I)]
P_DEFER = re.compile(rf"\b(?:once|when|after|as soon as)\b(?P<cond>[^,.;]{{3,90}}),\s*{WILL}\s+(?P<obj>.+)", re.I)
P_NEXT = re.compile(rf"\bnext,?\s+I(?:{APOS}ll| will)?\s+(?P<obj>.+)", re.I)
P_WILL = re.compile(rf"\b{WILL}\s+(?P<obj>.+)", re.I)
P_STEPS = re.compile(r"^\W*(?:next steps?|remaining|still to do|to do next)\b[^\n]{0,40}:?\s*\**\s*$", re.I)
P_BULLET = re.compile(r"^\s*(?:[-*•]|\d+[.)])\s+(?P<obj>.+)")
# "what I'll build", "how hard I'll push": an embedded clause, not a commitment
P_EMBED = re.compile(rf"\b(?:what|how(?:\s+\w+)?|whether|why|where|whatever|which)\s+{WILL}\s(?!do\s*:)", re.I)
P_LATER = re.compile(r"\b(?:when|once(?!\s+(?:more|again))|after|as soon as|until)\b", re.I)  # "I'll fold it in when it lands": deferred
# "From now on I'll ...", "I'll only ...", "I'll be faster": a standing policy, not a checkable act
P_POLICY = re.compile(rf"(?:\b(?:from now on|going forward|in future|from here on)\b[^.]*{WILL}|{WILL}\s+(?:only|be|stay|always|never|keep|continue|remain|not|no longer|try to)\b)", re.I)
AFFIRM = re.compile(r"\b(?:go|yes|yep|do it|ok|okay|sure|proceed|approved?|ship it|land it|please do|continue)\b", re.I)
STOP_RE = re.compile(r"\b(?:stop|don'?t|do not|never mind|nevermind|cancel|skip|forget|drop|hold off|no need|instead|not now|leave it|scrap)\b", re.I)
COMPACT_MARK = "being continued from a previous conversation"
NOT_MAX = ("<command-", "<local-command", "<task-notification", "Another Claude session sent a message",
           "[Cross-session", "<cross-session", "<agent-message", "Base directory for this skill",
           "Your response above was stopped")
TOK = re.compile(r"[a-z0-9_]{3,}")
STOPWORDS = set("""the and for that this with from then them they their there these those into onto will would could should
have has had was were are been being but not now next also just only once when after before each every all any some more
most other than what which while where your you our out off over under again here its it's can let make made run runs
running check checks checked look looks see use used using get got put set add added build built write wrote read reads
start started finish finished done keep kept same new old one two three first last both still back down very well much
many few lot sure want wants need needs like try tries give gives take takes went going come comes tell report reports
then thing things way ways part parts step steps work works working file files tool tools code test tests time times
moment rest whole full fully into once right left show shows shown say says said ask asks asked max claude i'll will
end ends land lands landed result results answer answers turn turns item items list lists line lines too ones clear
whenever piece until real honest number numbers there""".split())
# cut the justification ("because / so / rather than"); an em-dash or a parenthesis usually adds SPECIFICS, keep those
CLAUSE_CUT = re.compile(r"\s(?:because|so that|so|rather than|since|which|while|as soon as)\s", re.I)
STANDING = re.compile(r"^\W*(?:keep|continue|always|never|stay|remain|not|no longer|only|be)\b", re.I)
IDENT_FILE = re.compile(r"[\w.-]*\w\.(?:py|md|json|jsonl|bat|ps1|toml|txt|sh|csv|ya?ml|html)\b", re.I)
IDENT_TICK = re.compile(r"`([^`\s]{4,60})`")
# soft offers: optional suggestions, not commitments
P_OFFER = re.compile(rf"\b(?:I\s+could\s+also|could\s+also|I\s+can\s+also|(?:do\s+)?you\s+want\s+me\s+to|want\s+me\s+to|"
                     rf"would\s+you\s+like\s+me\s+to|shall\s+I|if\s+you(?:{APOS}d)?\s+(?:like|want|prefer)|happy\s+to|"
                     rf"optional(?:ly)?|offered\s+earlier|worth\s+doing\s+next)\b\W*(?:I(?:{APOS}ll| can| could)\s+)?(?P<obj>.*)",
                     re.I)
P_OFFER_HEAD = re.compile(r"^\W*(?:optional\w*|next|possible next|worth doing next|follow-?ups?)\b[^\n:]{0,40}:\s*\**\s*$", re.I)
NO_RE = re.compile(r"^\W*(?:no|nope|nah|skip|don'?t|not now|pass)\b", re.I)


def _text_of(content) -> str:
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        out = []
        for b in content:
            if isinstance(b, dict):
                if b.get("type") == "text":
                    out.append(b.get("text", ""))
                elif b.get("type") == "tool_result":
                    out.append(_text_of(b.get("content")))
        return "\n".join(out)
    return ""


def _strip_reminders(s: str) -> str:
    return re.sub(r"<system-reminder>.*?</system-reminder>", " ", s, flags=re.S)


def iter_events(path: Path):
    """Yield (line_no, kind, text, extra) for main-thread user/assistant events. kind in
    text | tool_use | tool_result | max | peer | compact | bad. Malformed lines are counted, never fatal."""
    with open(path, encoding="utf-8", errors="replace") as f:
        for ln, raw in enumerate(f, 1):
            try:
                e = json.loads(raw)
            except ValueError:
                yield ln, "bad", "", None
                continue
            if not isinstance(e, dict) or e.get("isSidechain") or e.get("type") not in ("user", "assistant"):
                continue
            m = e.get("message")
            if not isinstance(m, dict):
                continue
            c = m.get("content")
            if e["type"] == "user":
                if e.get("isCompactSummary") or (isinstance(c, str) and COMPACT_MARK in c[:400]):
                    yield ln, "compact", "", None
                    continue
                if isinstance(c, list) and any(isinstance(b, dict) and b.get("type") == "tool_result" for b in c):
                    yield ln, "tool_result", _text_of(c)[:4000], None  # big dumps match anything; keep the head
                    continue
                if e.get("isMeta"):
                    continue
                t = _strip_reminders(_text_of(c)).strip()
                if not t or t.startswith(("<command-", "<local-command", "<task-notification")):
                    continue
                yield ln, ("peer" if t.startswith(NOT_MAX) else "max"), t[:8000], None
                continue
            if isinstance(c, list):
                for b in c:
                    if not isinstance(b, dict):
                        continue
                    if b.get("type") == "text":
                        yield ln, "text", b.get("text", ""), None
                    elif b.get("type") == "tool_use":
                        yield ln, "tool_use", json.dumps(b.get("input", {}), ensure_ascii=False)[:20000], b.get("name")


def _sentences(text: str, head=P_STEPS):
    """Yield (sentence, in_steps_list) outside fenced code. `head` is the list-header pattern."""
    in_code, in_steps = False, False
    for line in text.splitlines():
        if line.strip().startswith("```"):
            in_code = not in_code
            continue
        if in_code:
            continue
        if head.match(line.strip()):
            in_steps = True
            continue
        b = P_BULLET.match(line)
        if in_steps and b:
            yield b.group("obj"), True
            continue
        if line.strip() and not b:
            in_steps = False
        for s in re.split(r"(?<=[.!?])\s+", line):
            yield s, False


def find_promises(text: str) -> list:
    """Return [{kind, obj, word?, uncheckable?}] for one assistant text block."""
    out = []
    for s, steps in _sentences(text):
        s = s.strip().strip("*")
        if len(s) < 6:
            continue
        if steps:
            out.append({"kind": "next-steps", "obj": s})
            continue
        for rx in P_COND:
            m = rx.search(s)
            if m:
                out.append({"kind": "conditional", "obj": m.group("obj"), "word": (m.groupdict().get("word") or "").lower()})
                break
        else:
            m = P_DEFER.search(s)
            if m:
                out.append({"kind": "deferred", "obj": m.group("obj"), "cond": m.group("cond").strip()})
                continue
            m = P_NEXT.search(s) or P_WILL.search(s)
            if m and not s.rstrip().endswith("?"):
                p = {"kind": "next" if m.re is P_NEXT else "will", "obj": m.group("obj")}
                if P_EMBED.search(s) and P_EMBED.search(s).start() <= m.start():
                    p["uncheckable"] = "embedded clause, not a commitment"
                elif P_POLICY.search(s):
                    p["uncheckable"] = "standing policy"
                out.append(p)
    return out


def find_offers(text: str) -> list:
    """Return [{kind: 'offer', how, obj}] for one assistant text block: soft, optional suggestions."""
    out = []
    for s, row in _sentences(text, head=P_OFFER_HEAD):
        s = s.strip().strip("*")
        if len(s) < 6:
            continue
        if row:
            out.append({"kind": "offer", "how": "list row", "obj": s})
            continue
        m = P_OFFER.search(s)
        if m:
            obj = m.group("obj").strip()
            out.append({"kind": "offer", "how": _snip(m.group(0)[: m.start("obj") - m.start()], 30).strip(),
                        "obj": obj if len(obj) >= 12 else s})  # "X is optional": the object is before the cue
    return out


def _stem(t: str) -> str:
    for suf in ("ing", "ed", "es", "s"):
        if t.endswith(suf) and len(t) - len(suf) >= 4:
            t = t[: -len(suf)]
            break
    return t[:-1] if t.endswith("e") and len(t) >= 5 else t  # reference ~ referencing, rebuild ~ rebuilds


def tokens(s: str) -> list:
    seen, out = set(), []
    raw = TOK.findall(s.lower())
    raw += [piece for t in raw if "_" in t for piece in t.split("_") if len(piece) >= 3]  # double_well ~ double-well
    for t in raw:
        if t in STOPWORDS or t.isdigit():
            continue
        t = _stem(t)
        if t not in STOPWORDS and t not in seen:
            seen.add(t)
            out.append(t)
    return out


def identifiers(s: str) -> list:
    """File names and backticked names in a promise object: `evaluate.py`, `ingest-completely`. Lower-case."""
    out = {m.group(0).lower().rsplit("/", 1)[-1] for m in IDENT_FILE.finditer(s.replace("\\", "/"))}
    out |= {m.group(1).lower().strip(".,:;").replace("\\", "/").rsplit("/", 1)[-1] for m in IDENT_TICK.finditer(s)}
    return sorted(i for i in out if len(i) >= 4 and re.search(r"[a-z]", i) and i not in STOPWORDS)


def _norm(s: str) -> str:
    return s.lower().replace("\\\\", "/").replace("\\", "/")


def _snip(s: str, n: int = 90) -> str:
    s = " ".join(s.split())
    return s if len(s) <= n else s[: n - 3] + "..."


def _units(kind: str, text: str):
    """Evidence units: a tool_use input is one unit; later text is split into sentences; a tool result into lines."""
    if kind == "tool_use":
        yield text
    elif kind == "text":
        for s, _ in _sentences(text):
            if len(s) > 12:
                yield s
    else:
        for s in text.splitlines():
            if len(s) > 12:
                yield s


def ledger(path, since: int = 0, cap: int = 6, df_ceiling: float = 0.03, share: float = 0.5, turns: int = 5,
           same_turn_calls: int = 5, finder=None) -> dict:
    """turns: the evidence window ends at Max's `turns`-th message after the promise (a compaction counts as one).
    same_turn_calls: in the promise's own turn, its next N tool calls may keep it on ONE shared rare word.
    finder: what to extract from assistant text (find_promises, or find_offers for --offers)."""
    finder = finder or find_promises
    path = Path(path)
    if not path.is_file():
        raise FileNotFoundError(f"no transcript at {path}")
    # pass 1 -----------------------------------------------------------------
    df, id_df, n_ev, promises, maxes, compacts, bad = Counter(), Counter(), 0, [], [], [], 0
    bounds = []  # lines that start a new human/peer turn (same-turn ends here)
    for ln, kind, text, _ in iter_events(path):
        if kind == "bad":
            bad += 1
            continue
        n_ev += 1
        if kind == "compact":
            compacts.append(ln)
            bounds.append(ln)
            continue
        df.update(set(tokens(text)))
        if kind == "tool_use":
            id_df.update({m.group(0).rsplit("/", 1)[-1] for m in IDENT_FILE.finditer(_norm(text))})
        if kind in ("max", "peer"):
            bounds.append(ln)
        if kind == "max":
            maxes.append((ln, text))
        elif kind == "text" and ln >= since:
            for p in finder(text):
                p.update(line=ln, seq=n_ev, text=_snip(p["obj"], 120))
                promises.append(p)
    ceiling = max(3, df_ceiling * n_ev)
    turn_marks = sorted([ln for ln, _ in maxes] + compacts)
    index, index_full, graded, unchk = {}, {}, [], []
    for i, p in enumerate(promises):
        core = CLAUSE_CUT.split(p["obj"])[0]  # the object, not the justification after "because / so / rather than"
        toks = [t for t in tokens(core) if df[t] <= ceiling]
        toks = sorted(toks, key=lambda t: (df[t], -len(t)))[:cap]
        p["tokens"], p["ids"] = toks, identifiers(core)
        p["w"] = {t: math.log((n_ev + 1) / (df[t] + 1)) for t in toks}  # idf: a rare token is worth more
        p["need_w"] = share * sum(p["w"].values())
        p["need"] = min(len(toks), max(2, math.ceil(0.5 * len(toks))))
        if not p.get("uncheckable"):
            if STANDING.match(p["obj"]):
                p["uncheckable"] = "standing policy"
            elif len(toks) < 2 and not p["ids"]:
                p["uncheckable"] = "vague object (fewer than 2 rare tokens, no file or name)"
        if p.get("uncheckable"):
            unchk.append(i)
            continue
        graded.append(i)
        p["now"] = p["kind"] in ("will", "next") and not P_LATER.search(p["obj"])  # meant for this very turn
        for t in toks:
            index.setdefault(t, []).append(i)
        if p["now"]:  # same-turn matching may also use the rare words after the clause cut and beyond the cap
            for t in tokens(p["obj"]):
                if df[t] <= ceiling and t not in p["w"]:
                    index_full.setdefault(t, []).append(i)
    # conditions + releases from Max's messages (small list, held in memory)
    for i in graded:
        p = promises[i]
        later = [(ln, t) for ln, t in maxes if ln > p["line"]]
        p["after"] = p["line"]
        if p["kind"] == "conditional":
            word = p.get("word") or ""
            arrived = None
            for ln, t in later[:1]:  # only Max's NEXT message answers the offer; a later "yes" may answer something else
                if AFFIRM.search(t) or (word and re.search(rf"\b{re.escape(word)}\b", t, re.I)) or \
                        sum(1 for tk in p["tokens"] if tk in t.lower()) >= p["need"]:
                    arrived = ln
                    break
            p["condition"] = arrived
            if arrived:
                p["after"] = arrived
        elif p["kind"] == "offer" and later:  # Max's NEXT message: a bare "no" declines it, a yes takes it
            ln, t = later[0]
            if NO_RE.match(t) and len(t) < 300:
                p["declined"] = (ln, _snip(t))
            elif AFFIRM.search(t):
                p["condition"] = ln
        nxt =[b for b in bounds if b > p["after"]]
        p["turn_end"] = nxt[0] if nxt else float("inf")
        tm = [b for b in turn_marks if b > p["after"]]
        p["end"] = tm[turns - 1] if len(tm) >= turns else float("inf")
        p["release"] = None
        keys = [tk for tk in p["tokens"] if re.search(r"[_\d]", tk)] or p["tokens"][:1]  # identifiers first
        for ln, t in later:
            if ln > p["end"]:
                break
            body = re.sub(r"<pasted_content.*?(?:</pasted_content>|$)", " ", t, flags=re.S)  # a paste is not an order
            if len(body) > 1500:
                continue
            for s in re.split(r"(?<=[.!?\n])\s+", body):  # stop word and object in ONE sentence
                low = s.lower()
                if STOP_RE.search(s) and (any(k in low for k in keys) or sum(1 for tk in p["tokens"] if tk in low) >= p["need"]):
                    p["release"] = (ln, _snip(s))
                    break
            if p["release"]:
                break
        if not p["release"] and p.get("declined"):
            p["release"] = p["declined"]
    # pass 2 -----------------------------------------------------------------
    open_ids, n_tool = set(graded), 0
    by_id = {}
    for i in graded:
        for ident in promises[i]["ids"]:
            if id_df[ident] <= ceiling:  # progress.txt or SKILL.md names everything; a rare file name names one thing
                by_id.setdefault(ident, []).append(i)
    first_tool = {}  # promise -> tool-call count when its line was passed (same-turn = its next `same_turn` calls)
    at_line = {}
    for i in graded:
        at_line.setdefault(promises[i]["line"], []).append(i)
    for ln, kind, text, _ in iter_events(path):
        if not open_ids or kind in ("bad", "compact", "max", "peer"):
            continue
        if kind == "tool_use":
            n_tool += 1
        for i in at_line.get(ln, ()) if kind == "text" else ():
            first_tool.setdefault(i, n_tool)
        if kind == "text" and finder(text):
            continue  # a re-promise (or a re-offer) is not fulfilment
        low = _norm(text) if kind == "tool_use" else ""
        for unit in _units(kind, text):
            hits, wsum, extra = Counter(), Counter(), Counter()
            for t in set(tokens(unit)):
                for i in index.get(t, ()):
                    if i in open_ids:
                        hits[i] += 1
                        wsum[i] += promises[i]["w"][t]
                if kind == "tool_use":
                    for i in index_full.get(t, ()):
                        if i in open_ids:
                            extra[i] += 1
                            hits[i] += 0  # make sure the promise is looked at below
            for ident, ids in by_id.items():  # a file or skill name in a tool call is the strongest evidence
                if kind == "tool_use" and ident in low:
                    for i in ids:
                        if i in open_ids:
                            hits[i] += 99
            for i, h in hits.items():
                p = promises[i]
                if not (p["after"] < ln <= p["end"]):
                    continue
                # in the promise's own turn, a tool call sharing one rare word is the act itself ("I'll X" then X)
                same_turn = (ln < p["turn_end"] and kind == "tool_use" and p["now"]
                             and n_tool - first_tool.get(i, n_tool) <= same_turn_calls)
                rule = ("name" if h >= 99 else "words" if h >= 2 and wsum[i] >= p["need_w"]
                        else "same turn" if same_turn and h + extra[i] >= 1 else "")
                if rule:
                    p["evidence"] = (ln, kind, f"[{rule}] " + _snip(unit, 80))
                    open_ids.discard(i)
    # verdicts ---------------------------------------------------------------
    rows = []
    for i in sorted(graded + unchk):
        p = promises[i]
        ev, rel = p.get("evidence"), p.get("release")
        crossed = sum(1 for c in compacts if c > p["line"] and (not ev or c < ev[0]))
        if p.get("uncheckable"):
            v, why = "UNCHECKABLE", p["uncheckable"]
        elif p["kind"] == "conditional" and not p.get("condition"):
            v, why = "RELEASED", "condition never arrived"
        elif ev and (not rel or ev[0] < rel[0]):
            v, why = "KEPT", f"line {ev[0]} {ev[1]}: {ev[2]}"
        elif rel:
            v, why = "RELEASED", f"Max line {rel[0]}: {rel[1]}"
        else:
            v, why = "NO EVIDENCE", "open"
        age = n_ev - p["seq"]
        rows.append({"line": p["line"], "kind": p["kind"], "promise": p["text"], "tokens": p["tokens"], "ids": p["ids"],
                     "need": p["need"], "verdict": v, "why": why, "age_events": age, "compactions_since": crossed})
        if p["kind"] == "offer":
            rows[-1].update(how=p.get("how"), asked=p.get("condition"), ev_line=ev[0] if ev else None)
    counts = Counter(r["verdict"] for r in rows)
    return {"file": str(path), "events": n_ev, "bad_lines": bad, "compactions": len(compacts), "since": since,
            "promises": len(promises), "uncheckable": len(unchk), "counts": dict(counts), "rows": rows}


def render(rep: dict, show_all=False, sample=0, seed=0) -> str:
    c = rep["counts"]
    out = [f"promise-ledger: {rep['file']}  (lines >= {rep['since']})",
           f"events {rep['events']}  compactions {rep['compactions']}  bad lines {rep['bad_lines']}  "
           f"promises {rep['promises']}",
           f"KEPT {c.get('KEPT', 0)}   NO EVIDENCE {c.get('NO EVIDENCE', 0)}   RELEASED {c.get('RELEASED', 0)}   "
           f"UNCHECKABLE {c.get('UNCHECKABLE', 0)}",
           "HEURISTIC: a verdict means token overlap with a later event, not proof of meaning. Hand-check with --sample."]
    risky = [r for r in rep["rows"] if r["verdict"] == "NO EVIDENCE" and r["compactions_since"]]
    out.append(f"\nOPEN promises that crossed a compaction ({len(risky)}), oldest first:")
    for r in risky:
        out.append(f"  L{r['line']} [{r['kind']}] age {r['age_events']} ev, {r['compactions_since']} compaction(s): {r['promise']}")
    if show_all:
        out.append("\nALL:")
        for r in rep["rows"]:
            out.append(f"  L{r['line']} {r['verdict']:11s} [{r['kind']}] {r['promise']}  -> {r['why']}")
    if sample:
        rng = random.Random(seed)
        pick = rng.sample(rep["rows"], min(sample, len(rep["rows"])))
        out.append(f"\nSAMPLE {len(pick)} (seed {seed}) for hand-checking:")
        for r in sorted(pick, key=lambda r: r["line"]):
            out.append(f"  L{r['line']} {r['verdict']:11s} [{r['kind']}] {r['promise']}\n      keys {r['tokens']} "
                       f"ids {r['ids']} need {r['need']}  -> {r['why']}")
    return "\n".join(out)


OFFER_GRADE = {"RELEASED": "DECLINED", "NO EVIDENCE": "OPEN", "UNCHECKABLE": "VAGUE"}


def _same_offer(a: dict, b: dict) -> bool:
    """Two offers are one if they share a file/backticked name, or at least half (min 2) of the smaller key."""
    if set(a["ids"]) & set(b["ids"]):
        return True
    ta, tb = set(a["tokens"]), set(b["tokens"])
    return len(ta & tb) >= max(2, math.ceil(0.5 * min(len(ta), len(tb))))


def offers(path, since: int = 0, turns: int = 5) -> dict:
    """Soft offers graded by the ledger's own matcher, plus a ranked do-next queue of the OPEN ones."""
    rep = ledger(path, since=since, turns=turns, finder=find_offers)
    for r in rep["rows"]:
        if r["verdict"] == "KEPT":
            r["grade"] = "TAKEN" if r["asked"] and r["ev_line"] and r["ev_line"] > r["asked"] else "DONE-UNASKED"
        else:
            r["grade"] = OFFER_GRADE[r["verdict"]]
    groups = []  # same offer made again = one group; the group's LATEST member decides whether it is still open
    for r in rep["rows"]:
        if r["grade"] == "VAGUE":
            continue
        for g in groups:
            if any(_same_offer(r, o) for o in g):
                g.append(r)
                break
        else:
            groups.append([r])
    queue = []
    for g in groups:
        last = g[-1]
        if last["grade"] != "OPEN":
            continue
        queue.append({"times": len(g), "line": last["line"], "first": g[0]["line"], "how": last["how"],
                      "spec": 2 * len(last["ids"]) + len(last["tokens"]), "offer": last["promise"]})
    queue.sort(key=lambda q: (-q["times"], -q["line"], -q["spec"]))
    return {"file": rep["file"], "events": rep["events"], "compactions": rep["compactions"], "since": since,
            "offers": rep["promises"], "counts": dict(Counter(r["grade"] for r in rep["rows"])),
            "rows": rep["rows"], "queue": queue}


def render_offers(rep: dict, top: int = 20) -> str:
    c = rep["counts"]
    out = [f"promise-ledger --offers: {rep['file']}  (lines >= {rep['since']})",
           f"events {rep['events']}  compactions {rep['compactions']}  offers {rep['offers']}",
           "   ".join(f"{k} {c.get(k, 0)}" for k in ("TAKEN", "DONE-UNASKED", "DECLINED", "OPEN", "VAGUE")),
           "HEURISTIC: token overlap, not meaning. An OPEN offer is a lead to look at, not proof it was never done.",
           f"\nDO-NEXT queue ({len(rep['queue'])} open; ranked by times offered, recency, specificity), top {top}:"]
    for k, q in enumerate(rep["queue"][:top], 1):
        out.append(f"  {k:2d}. x{q['times']} L{q['line']} (first L{q['first']}) [{q['how']}] {q['offer']}")
    return "\n".join(out)


# ---------------------------------------------------------------- selftest
def _ev(kind, content, **kw):
    e = {"type": kind, "message": {"role": kind, "content": content}}
    e.update(kw)
    return json.dumps(e)


def _selftest() -> bool:
    rng = random.Random("promise_ledger/selftest")
    filler = [_ev("assistant", [{"type": "text", "text": "Reading the logs " + str(rng.random())}]) for _ in range(30)]
    lines = filler[:10] + [
        _ev("assistant", [{"type": "text", "text": "I'll rebuild the zebrafish_index cache for quokka shards."}]),  # 11 kept
        _ev("assistant", [{"type": "tool_use", "id": "a", "name": "Bash", "input": {"command": "python rebuild.py zebrafish_index --quokka"}}]),
        _ev("assistant", [{"type": "text", "text": "Once the download finishes, I'll rerun the marmoset_scan over pangolin data."}]),  # 13 open
        _ev("assistant", [{"type": "text", "text": "Say go and I'll delete the narwhal_branch archive."}]),  # 14 cond, no go
        _ev("user", "what time is it"),
        _ev("assistant", [{"type": "text", "text": "Next steps:\n- port the axolotl_parser to tapir mode\n\n```\nI'll never_match_codeblock\n```"}]),  # 16
        _ev("user", "don't touch the axolotl_parser, drop it"),  # 17 releases 16
        _ev("user", "This session is being continued from a previous conversation that ran out of context.", isCompactSummary=True),
        "{not json at all",  # planted bad line
        _ev("assistant", [{"type": "text", "text": "If you want, I'll compress the okapi_logs folder."}]),  # 20 cond
        _ev("user", "yes please"),
        _ev("assistant", [{"type": "text", "text": "Next I'll compress okapi_logs now."}]),  # 22 re-promise: no evidence by itself
        _ev("assistant", [{"type": "tool_use", "id": "b", "name": "Bash", "input": {"command": "python compress.py okapi_logs"}}]),
        # 24-27: the main fix. Done under other wording: the promise names a file, the Write names it too (no shared
        # rare word besides the file name). A long Max paste full of stop words names the object; it is not an order.
        _ev("assistant", [{"type": "text", "text": "Once the gerbil check passes, I'll add `kudu.py` to collapse the scoring."}]),
        _ev("assistant", [{"type": "tool_use", "id": "c", "name": "Write", "input": {"file_path": "C:\\x\\kudu.py", "content": "pass"}}]),
        _ev("assistant", [{"type": "text", "text": "Then I'll port the lemur_ranker over capybara feeds."}]),  # 26: never done
        _ev("user", "<pasted_content id=\"p\"> stop, don't, drop the lemur_ranker capybara " + "filler words " * 200 + "</pasted_content> thoughts?"),
        # 28-29: a standing policy and an embedded clause are UNCHECKABLE, not graded
        _ev("assistant", [{"type": "text", "text": "From now on I'll check the wapiti_store before running anything."}]),
        _ev("assistant", [{"type": "text", "text": "That doesn't change what I'll build for the quetzal_board."}]),
    ] + filler[10:]
    tmp = Path(tempfile.mkdtemp(prefix="promise_ledger_"))
    f = tmp / "t.jsonl"
    f.write_text("\n".join(lines) + "\n", encoding="utf-8")
    rep = ledger(f)
    by = {r["line"]: r for r in rep["rows"]}
    ok = {}
    ok["plain I'll kept by a later tool_use (pointer line 12)"] = by.get(11, {}).get("verdict") == "KEPT" and "line 12" in by[11]["why"]
    ok["deferred promise with no evidence is open and crossed 1 compaction"] = (
        by.get(13, {}).get("verdict") == "NO EVIDENCE" and by[13]["compactions_since"] == 1 and by[13]["kind"] == "deferred")
    ok["'say go' with no go from Max is RELEASED (condition never arrived)"] = (
        by.get(14, {}).get("verdict") == "RELEASED" and "condition" in by[14]["why"])
    ok["Next-steps bullet released by Max's 'don't ... drop it'"] = by.get(16, {}).get("verdict") == "RELEASED" and by[16]["kind"] == "next-steps"
    ok["I'll inside a code fence is not a promise"] = not any("never_match" in r["promise"] for r in rep["rows"])
    ok["conditional + 'yes' then tool_use = KEPT; the re-promise text is not evidence"] = (
        by.get(20, {}).get("verdict") == "KEPT" and "line 23" in by[20]["why"])
    ok["planted malformed JSON line counted, not fatal"] = rep["bad_lines"] == 1
    ok["MAIN FIX: file-name identity in a tool call = KEPT; a pasted wall of stop words does not RELEASE"] = (
        by.get(24, {}).get("verdict") == "KEPT" and "line 25" in by[24]["why"]
        and by.get(26, {}).get("verdict") == "NO EVIDENCE")
    ok["standing policy and 'what I'll build' are UNCHECKABLE"] = (
        by.get(28, {}).get("verdict") == "UNCHECKABLE" and by.get(29, {}).get("verdict") == "UNCHECKABLE")
    rep2 = ledger(f, since=19)
    ok["--since skips earlier promises"] = min(r["line"] for r in rep2["rows"]) >= 19
    try:
        ledger(tmp / "missing.jsonl")
        ok["missing transcript raises"] = False
    except FileNotFoundError:
        ok["missing transcript raises"] = True
    g = tmp / "offers.jsonl"
    g.write_text("\n".join(filler[:10] + [
        _ev("assistant", [{"type": "text", "text": "Want me to also rebuild the ocelot_cache for vicuna shards?"}]),
        _ev("user", "no, skip the ocelot_cache"),  # declined
        _ev("assistant", [{"type": "text", "text": "I could also port the jackal_router to gecko mode."}]),
        _ev("user", "yes do it"),
        _ev("assistant", [{"type": "tool_use", "id": "d", "name": "Bash", "input": {"command": "python port.py jackal_router --gecko"}}]),
        _ev("assistant", [{"type": "text", "text": "Optional:\n- compress the iguana_archive into tarsier bundles"}]),  # open
    ] + filler[10:]) + "\n", encoding="utf-8")
    orep = offers(g)
    ok["offers mode: of a declined, a taken and an open offer only the open one is queued"] = (
        orep["counts"].get("DECLINED") == 1 and orep["counts"].get("TAKEN") == 1
        and [q["offer"] for q in orep["queue"]] == ["compress the iguana_archive into tarsier bundles"])
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    for p in tmp.iterdir():
        p.unlink()
    tmp.rmdir()
    return all(ok.values())


def main(argv) -> int:
    if not argv or argv[0] == "--selftest":
        return 0 if _selftest() else 1
    if argv[0] != "ledger" or len(argv) < 2:
        print(__doc__)
        return 2
    path, rest = argv[1], argv[2:]
    try:
        sys.stdout.reconfigure(errors="backslashreplace")  # Windows cp1252 console vs transcript unicode
    except (AttributeError, ValueError):
        pass

    def opt(name, default, cast=int):
        if name in rest:
            return cast(rest[rest.index(name) + 1])
        return default
    if "--offers" in rest:
        orep = offers(path, since=opt("--since", 0), turns=opt("--turns", 5))
        print(json.dumps(orep, indent=1) if "--json" in rest else render_offers(orep, top=opt("--top", 20)))
        return 0
    rep = ledger(path, since=opt("--since", 0), turns=opt("--turns", 5))
    if "--json" in rest:
        print(json.dumps(rep, indent=1))
    else:
        print(render(rep, show_all="--all" in rest, sample=opt("--sample", 0), seed=opt("--seed", 0)))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
