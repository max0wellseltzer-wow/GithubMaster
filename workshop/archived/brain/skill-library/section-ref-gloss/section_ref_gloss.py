"""section_ref_gloss - catch plan sections (§50, §50.4), card ids (GT555) and hypothesis ids (H-TREND-1R) that reach
Max with no gloss on their first use, and propose one from the plan or the hypotheses chain (backs section-ref-gloss).

Max, 2026-11-07, 05:53-05:55Z, after a reply that said "a new §50 in plans/PLANactive.md, in §34's card format":
"what is s5o?" / "answer me" / "WHAT IS §50". plain-terms' scan() flagged nothing in that passage and
over-the-shoulder's IDS regex flagged GT555 and GT572 but not §50, §34 or §35.

A first use counts as glossed when, in the same sentence, the id is followed by a parenthesis of plain words (two or
more plain words before any comma or colon, ids and numbers not counted, the first not a status, clause, preposition
or instruction word: not '(D191)', '(fix D191)', '(also §51)', '(PR #110)', '(done)', '(in progress)', '(waiting on
Max)' or '(landed, tv-blend only)'), "means / is the / is a / stands for / refers to", "= ...", ", i.e.", ", meaning",
", that is" or ", which is/covers/..."; or by a dash, colon or ", the/a/section/card/build card/hypothesis ..." that
reads as a description (three or more words after a dash or colon; not '§50: done.', '§50: merged and pushed today.',
'§50 - landed in PR 110.', 'GT555 — take it or leave it.', '§50, the tests all pass.', and not the en dash of a range
'GT555–GT572'); or when the plain name comes first: in brackets after plain words ("section 50 (§50)", "a test that
keeps them equal (GT574)"), between commas after it ("the plan's section 50, §50, is new") or the kind of thing just
before the id ("24 new build cards, GT555 to GT578", "The build cards GT555, GT556 and GT557", "hypothesis
H-TREND-1R"). Two ids of the same kind joined by to/through/and/or/a dash share one result, from either side ("GT555
and GT556 (two packaging cards)"); a comma list shares only a kind word in front of it. '§ 50' and '§' + no-break
space + '50' are the same id as '§50'. Later uses of the same id pass.

    python section_ref_gloss.py draft.md [--plan plans/PLANactive.md] [--chain X.chain.jsonl ...] [--json]
    python section_ref_gloss.py - < draft.md          |   python section_ref_gloss.py --text "See §50 now."
    python section_ref_gloss.py --selftest
A draft path that is not a file, a --plan/--chain that is not a file, or an unknown flag exits 2 and scans nothing.
Exit 1 when any first use is UNGLOSSED (a gloss is proposed) or UNRESOLVED (the id has no heading of its own; gloss
it by hand - an unheaded '§50.9' is UNRESOLVED, with a note naming the nearest headed parent, never §50's title).
Reads the plan and the chain only; writes nothing.
"""
from __future__ import annotations

import contextlib
import io
import json
import re
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PLAN = ROOT / "plans" / "PLANactive.md"
CHAIN_GLOB = "wild/runs/*/hypotheses.chain.jsonl"

# The three id patterns this skill adds to plain-terms' jargon.py (beside its D-number pattern). '§ 50' (with a
# space) is the same id as '§50'; scan() reports it under the spaced spelling and looks it up without the space.
ID_PATTERNS = {
    "section": r"§[ \u00a0\u202f]?\d+(?:\.\d+)*",
    "card": r"\bGT\d{2,4}\b",
    "hypothesis": r"\bH-[A-Z0-9]+(?:-[A-Z0-9]+)*\b",
}
ID_RE = re.compile("|".join(f"(?P<{k}>{v})" for k, v in ID_PATTERNS.items()))

# over-the-shoulder's IDS line as it stood on 2026-11-07, copied unchanged, and the proposed one-line replacement.
OLD_IDS = re.compile(r"(?<![\w#])(?:[A-Z]{1,2}\d{1,4}|#\d+)\b|\b[0-9a-f]{7,40}\b")
NEW_IDS = re.compile(r"(?<![\w#])(?:[A-Z]{1,2}\d{1,4}|#\d+)\b|§[ \u00a0\u202f]?\d+(?:\.\d+)*|\bH-[A-Z0-9]+(?:-[A-Z0-9]+)*\b|\b[0-9a-f]{7,40}\b")

_EMPH = r"[*_`\"']*"
_ANY_ID = r"(?:§[ \u00a0\u202f]?\d|GT\d|H-[A-Z0-9])"
# Gloss markers that are explicit whatever follows them: "means", "=", ", i.e.". A parenthesis is judged
# separately (_plain_bracket), because '(D191)', '(PR #110)', '(done)' or '(landed, tv-blend only)' gloss nothing.
GLOSS_AFTER = re.compile(
    r"^" + _EMPH + r"\s*(?:,\s*(?:i\.e\.|meaning\b|that is\b|which (?:is|are|was|covers|holds|says|means|lists|adds|names|describes)\b)"
    r"|(?:means|is the|is a|is an|stands for|refers to)\b"
    r"|=\s*" + _EMPH + r"\w)", re.I)
# A dash, colon or ", the/a/an" counts only when what follows reads like a description of the id, not like the rest
# of the sentence: see _described().
# An appositive with no article counts only when it opens with the kind word, as this tool's own proposals do:
# '§50, section 50 of the build plan, adds cards.' / 'GT555, build card 555 in the plan, waits.'
SOFT_AFTER = re.compile(r"^" + _EMPH + r"\s*(?:(?P<dash>[—–:]|\s-)|,\s*(?=(?:the|a|an|section|(?:build )?card|hypothesis)\b))"
                        + _EMPH + r"\s*(?P<rest>.*)$", re.I | re.S)
_CLAUSE_START = set("""if when whenever because so but and or then now later today tomorrow yesterday soon maybe probably
    perhaps done yes no not i we you it they he she this that these those there here should would could can will may
    might must shall do does did is are was were has have had please see still also just already only never always
    again yet even""".split())
# Words that open a status or an instruction, not a description: '§50: merged and pushed today.', '§50 - landed in
# PR 110.', 'GT555 — take it or leave it.', '(in progress)', '(on hold)', '(waiting on Max)'.
_PREP = set("in on at by for from with to under after before until since into onto via per".split())
_ACTION = set("""take leave make add write merge push ship wait hold keep drop skip fix pick approve reject say tell ask go
    get put send start stop try let""".split())
_VERB = re.compile(r"\b(?:is|are|was|were|be|been|has|have|had|will|would|can|could|should|did|does|do|pass|passes|"
                   r"passed|fail|fails|failed|run|runs|ran|work|works|worked|wait|waits|waited|need|needs|needed|go|"
                   r"goes|went|look|looks|got|gets|landed|merged|broke|breaks)\b", re.I)
# Before the id: the plain name first ("section 50 (§50)", "a test that keeps them equal (GT574)"), or the kind of
# thing it is right in front of it ("24 new build cards, GT555", "hypothesis H-TREND-1R").
GLOSS_BEFORE = re.compile(r"(?:\b(?:section|card|hypothesis)\b[^.\n()]{0,60}\(\s*" + _EMPH + r"$)", re.I)
NAME_THEN_BRACKET = re.compile(r"(?<![§\w-])[A-Za-z][a-z]{2,}" + _EMPH + r"\s*\(\s*" + _EMPH + r"$")
BRACKET_AFTER = re.compile(r"^" + _EMPH + r"\s*\((?P<inner>[^()\n]*)")
_PLAIN_WORD = re.compile(r"[A-Za-z][a-z'-]*")
_STATUS = set("""ok landed merged shipped pending open closed wip todo tbd failed passed blocked live draft parked
    dropped retired superseded waiting awaiting running ongoing stalled stuck queued started finished complete completed
    approved rejected pushed fixed written wrote added removed deleted reverted held""".split())
_NOT_A_GLOSS_START = _CLAUSE_START | _STATUS | _PREP | _ACTION
KIND_BEFORE = re.compile(r"\b(?:sections?|(?:build )?cards?|hypothes[ie]s)" + _EMPH + r"\s*[,:]?\s*" + _EMPH + r"$", re.I)
_ID_ALT = "|".join(ID_PATTERNS.values())
# Pairs and ranges of the same kind share one gloss, before ('GT555 to GT578' after 'build cards') or after
# ('GT555 and GT556 (two packaging cards)'); a comma list shares only a kind word in front ('The build cards GT555,
# GT556 and GT557'), never a gloss that follows it.
RANGE_BEFORE = re.compile(r"(?P<prev>" + _ID_ALT + r")" + _EMPH + r"\s*(?:to|through|and|or|[–—-])\s*" + _EMPH + r"$")
RANGE_AFTER = re.compile(r"^" + _EMPH + r"\s*(?:to|through|and|or|[–—-])\s*" + _EMPH + r"(?P<next>" + _ID_ALT + r")")
LIST_BEFORE = re.compile(r"(?P<prev>" + _ID_ALT + r")" + _EMPH + r"\s*,\s*" + _EMPH + r"$")
# The plain name, then the id between commas: "The plan's section 50, §50, is new."
NAME_THEN_COMMA = re.compile(r"\b(?:section|(?:build )?card)\s+\d+(?:\.\d+)*" + _EMPH + r"\s*,\s*" + _EMPH + r"$", re.I)
# Sentence ends. ", i.e." still splits here; GLOSS_AFTER accepts it because nothing (no \b) has to follow the dot.
SENT_END = re.compile(r"(?<=[.!?])\s+|\n")


def _norm(ident: str) -> str:
    return re.sub(r"[ \u00a0\u202f]", "", ident)


def _kind(ident: str) -> str:
    return "§" if ident.startswith("§") else ident[:2]


def _clean(title: str, limit: int = 90) -> str:
    t = re.sub(r"\s*\((?:[^()]|\([^()]*\))*\)\s*$", "", title.strip())   # drop a trailing "(Max, 2026-11-07)"
    t = t.replace("`", "").strip().rstrip(".:")
    if len(t) > limit:
        t = t[:limit].rsplit(" ", 1)[0] + " ..."
    return t[:1].lower() + t[1:] if t[:2] != t[:2].upper() else t


def plan_headings(plan_text: str) -> dict:
    """Map §N, §N.M and GTnnn to their heading titles: '## 50. Title', '## §50 Title', '### 50.4 Title',
    '### §9.1 Title', '### GT555: Title'."""
    out = {}
    for line in plan_text.splitlines():
        m = re.match(r"^#{2,5}\s+(GT\d{2,4}):\s*(.+)$", line)
        if m:
            out.setdefault(m.group(1), _clean(m.group(2)))
            continue
        m = re.match(r"^#{2,5}\s+§?(\d+(?:\.\d+)*)\.?\s+(.+)$", line)
        if m:
            out.setdefault("§" + m.group(1), _clean(m.group(2)))
    return out


def chain_hypotheses(lines) -> dict:
    """Map H-* ids to their statement, from 'hypothesis' entries (statement 'H-X: ...', or a hypothesis/name field)."""
    out = {}
    for line in lines:
        line = line.strip()
        if not line:
            continue
        try:
            e = json.loads(line)
        except ValueError:
            continue                                   # a torn tail is the chain's business, not ours
        b = e.get("body", e) if isinstance(e, dict) else {}
        if not isinstance(b, dict):
            continue
        st = str(b.get("statement", ""))
        m = re.match(r"^(H-[A-Z0-9]+(?:-[A-Z0-9]+)*):\s*(.+)$", st, re.S)
        if e.get("kind", "hypothesis") == "hypothesis" and m:
            out.setdefault(m.group(1), _clean(m.group(2), 110))
        elif b.get("name") and re.fullmatch(r"H-[A-Z0-9]+(?:-[A-Z0-9]+)*", str(b.get("hypothesis", ""))):
            out.setdefault(b["hypothesis"], _clean(str(b["name"]), 110))
    return out


def load_sources(plan: Path | None = None, chains=None) -> dict:
    heads = {}
    p = plan or PLAN
    if p.exists():
        heads.update(plan_headings(p.read_text(encoding="utf-8")))
    for c in (chains if chains is not None else sorted(ROOT.glob(CHAIN_GLOB))):
        try:
            heads.update({k: v for k, v in chain_hypotheses(Path(c).read_text(encoding="utf-8").splitlines()).items()
                          if k not in heads})
        except OSError:
            pass
    return heads


def propose(ident: str, heads: dict) -> str | None:
    """A gloss from the id's OWN heading or chain entry, or None. '§50.9' with no '50.9' heading gets None, never
    §50's title: the plan may have no such part (see nearest())."""
    if ident not in heads:
        return None
    if ident.startswith("§"):
        return f"{ident} (section {ident[1:]} of the build plan: {heads[ident]})"
    if ident.startswith("GT"):
        return f"{ident} (build card {ident[2:]} in the plan: {heads[ident]})"
    return f"{ident} (a hypothesis on record: {heads[ident]})"


def nearest(ident: str, heads: dict) -> str | None:
    """For an unheaded '§50.9': a note naming the nearest headed parent, so the writer can check it by hand."""
    key = ident
    while "." in key:
        key = key.rsplit(".", 1)[0]
        if key in heads:
            return f"the plan has no heading {ident}; the nearest one is {key}: {heads[key]}"
    return None


def _sentence_bounds(text: str, at: int):
    start = 0
    for m in SENT_END.finditer(text):
        if m.end() <= at:
            start = m.end()
        else:
            return start, m.start()
    return start, len(text)


def _plain_bracket(after: str) -> bool:
    """'(plain words)' right after the id: the part before the first comma, semicolon or colon holds at least two
    words and starts with a plain word that is not a status or clause word. '(section 50 of the plan)' and
    '(the one-package card)' pass; '(D191)', '(PR #110)', '(plans/PLANactive.md)', '(done)', '(§ is ...)' and
    '(landed, tv-blend only)', '(in progress)', '(also §51)', '(fix D191)' do not: at least two plain words, ids
    and numbers not counted. A heuristic: it judges the first word and the word count, not the meaning."""
    m = BRACKET_AFTER.match(after)
    if not m:
        return False
    toks = [t.strip("*_`\"'.") for t in re.split(r"[,;:]", m.group("inner"), maxsplit=1)[0].split()]
    toks = [t for t in toks if t]
    plain = [t for t in toks if _PLAIN_WORD.fullmatch(t)]
    return (len(plain) >= 2 and bool(_PLAIN_WORD.fullmatch(toks[0]))
            and toks[0].lower() not in _NOT_A_GLOSS_START)


def _described(rest: str, dash: bool) -> bool:
    """Is the text after a dash, colon or ', the' a description of the id, rather than the sentence carrying on?"""
    if re.match(_ANY_ID, rest):
        return False                                    # 'GT555–GT572' is a range, not a gloss
    m = re.match(r"(?P<g>[^,;()—–]*?)(?P<close>\s*(?:,|;|\)|—|–|\s-\s)|$)", rest)
    g, closed = m.group("g").strip(), bool(m.group("close").strip()) if m.group("close") else False
    ws = re.findall(r"[A-Za-z][\w'-]*", g)
    if not ws or ws[0].lower() in _NOT_A_GLOSS_START:
        return False                                    # '§50: done.', '§50 - landed in PR 110.', 'GT555 — take it ...'
    if dash:
        return len(ws) >= 3                             # '§50: function synergy and simplification ...'
    return closed or not _VERB.search(g)                # ', the one-package card, waits' / not ', the tests all pass'


def _same_kind(a: str, b: str) -> bool:
    return _kind(_norm(a)) == _kind(_norm(b))


def glossed(text: str, start: int, end: int, _depth: int = 0, _way: str | None = None) -> bool:
    """_way: None for the id itself; 'back' / 'fwd' when judging the other end of a pair or range; 'list' when
    walking back along a comma list (and any range in it), where only a kind word in front counts."""
    s0, s1 = _sentence_bounds(text, start)
    after, before = text[end:s1], text[s0:start]
    if KIND_BEFORE.search(before):
        return True
    if _way != "list":
        if GLOSS_AFTER.match(after) or _plain_bracket(after):
            return True
        m = SOFT_AFTER.match(after)
        if m and _described(m.group("rest"), bool(m.group("dash"))):
            return True
        if NAME_THEN_BRACKET.search(before) and re.match(_EMPH + r"\s*\)", after):
            return True
        if NAME_THEN_COMMA.search(before) and re.match(_EMPH + r"\s*,", after):
            return True
        if GLOSS_BEFORE.search(before):
            return True
    if _depth >= 4:
        return False
    ident = text[start:end]
    li = LIST_BEFORE.search(before)
    if li and _way != "fwd" and _same_kind(li.group("prev"), ident):
        return glossed(text, s0 + li.start("prev"), s0 + li.end("prev"), _depth + 1, "list")
    r = RANGE_BEFORE.search(before)                     # 'GT555 to GT578' shares GT555's gloss, or its lack of one
    if (r and _way != "fwd" and _same_kind(r.group("prev"), ident)
            and glossed(text, s0 + r.start("prev"), s0 + r.end("prev"), _depth + 1, _way or "back")):
        return True
    f = RANGE_AFTER.match(after)                        # 'GT555 and GT556 (two packaging cards)'
    return bool(f and _way is None and _same_kind(f.group("next"), ident)
                and glossed(text, end + f.start("next"), end + f.end("next"), _depth + 1, "fwd"))


def scan(text: str, heads: dict | None = None) -> list:
    """One finding per id whose FIRST use has no gloss: {id, at, status: UNGLOSSED|UNRESOLVED, suggest, note}.
    note is None except for an unheaded subsection, where it names the nearest headed parent."""
    heads = load_sources() if heads is None else heads
    seen, out = set(), []
    for m in ID_RE.finditer(text):
        ident = _norm(m.group(0))
        if ident in seen:
            continue
        seen.add(ident)
        if glossed(text, m.start(), m.end()):
            continue
        g = propose(ident, heads)
        out.append({"id": m.group(0), "at": m.start(), "status": "UNGLOSSED" if g else "UNRESOLVED", "suggest": g,
                    "note": None if g else nearest(ident, heads)})
    return out


def jargon_findings(text: str, heads: dict | None = None) -> list:
    """The same findings in plain-terms' jargon.scan() shape ({term, at, suggest}), for merging into its output."""
    return [{"term": f["id"], "at": f["at"], "suggest": f["suggest"] or "no heading found - gloss it by hand"}
            for f in scan(text, heads)]


# ---------------------------------------------------------------------------------------------------- selftest
# Verbatim from the session transcript (46ca379e...jsonl): the assistant reply at 2026-11-07T05:43:54Z (its
# "What happens next" part) and the answer at 05:55:58Z (its first paragraph), after Max's P07-P09.
REPLY_0543 = (
    "**What happens next:**\n\n1. You decide three things: whether to take the five starting ideas as one wave, yes "
    "or no on each §35 row, and which of GT555 to GT572 to take.\n2. I add the cards you pick as a new §50 in "
    "`plans/PLANactive.md`, in §34's card format. I also add an \"extended by\" line to each of the 24 existing "
    "cards, and the missing rows to §35.\n3. I check the card numbers are still free, place the cards in build order, "
    "and confirm the plan files still agree (`card_audit.py --waves`, `plans_in_use.py check`).\n4. If you want your "
    "own words on record, you run `plans_in_use.py intake` yourself, because it writes a `plans/MAX_*.md` file and "
    "only you write those.\n\n**Decision for you:** do you want all 18 new cards plus §35 yes for the indicator "
    "library and tv-desk's rule language? If so, I'll write §50 now.")
ANSWER_0555 = (
    "**§50 means \"section 50\"** (§ is the section sign). It's the new section I just added at the end of your build "
    "plan, `plans/PLANactive.md`, which had sections 0 to 49. It's how this session's work got into the plan. It's on "
    "draft PR [max0wellseltzer-wow/Autotrade#110](https://github.com/max0wellseltzer-wow/Autotrade/pull/110).\n\n")
# Two more lines of the same 05:55:58Z answer, verbatim: the plain name first, the id after it.
ANSWER_0555_LATER = (
    "2. **24 new build cards, GT555 to GT578.** These are the brainstorm ideas that weren't already in the plan, such as one installable package for all projects, one strategy format every language compiles to, and `shadow(strategy)`.\n"
    "- **The screener's two SMA/RMA versions are identical.** One handles whole histories, the other one bar at a time, so I kept both and planned a test that keeps them equal (GT574).\n")
# Real headings from plans/PLANactive.md and a real line shape from wild/runs/2026-11-07/hypotheses.chain.jsonl.
FIXTURE_PLAN = """## 34. Phase 6's exit cards: the platform an LLM agent or a quant drives (2026-10-29)
## 35. Roll in or keep separate (V8Q, PROPOSED 2026-10-29; every retirement waits on Max's yes)
## 50. Function synergy and simplification without a change in behaviour (Max, 2026-11-07)
### 50.1 Simplification cards (what the measurement found)
### GT555: one installable workspace: every project importable by name, and the 53 `sys.path.insert` lines gone
### GT572: `shadow(strategy)`: any candidate runs forward beside the book before outcomes
"""
FIXTURE_CHAIN = [json.dumps({"kind": "hypothesis", "seq": 2, "body": {"statement": (
    "H-TREND-1R: H-TREND-1's exact rule (wild template vol_target_trend, n=20, tv=0.005, weekly bars, 0.10% per "
    "side) earns a positive pooled weekly net Sharpe on markets that were NOT in its 38-market discovery set")}}),
    '{"kind": "score", "body": {"hypothesis": "H-TREND-1R", "verdict": "FAIL"', ""]   # torn tail: skipped


def _selftest() -> bool:
    heads = plan_headings(FIXTURE_PLAN)
    heads.update(chain_hypotheses(FIXTURE_CHAIN))
    ok = {}
    f = scan(REPLY_0543, heads)
    by = {x["id"]: x for x in f}
    ok["05:43:54Z reply: §50, §34, §35, GT555 and GT572 are all UNGLOSSED"] = all(
        by.get(i, {}).get("status") == "UNGLOSSED" for i in ("§50", "§34", "§35", "GT555", "GT572"))
    ok["§50's proposed gloss is taken from the fixture plan heading"] = (by.get("§50", {}).get("suggest") ==
        "§50 (section 50 of the build plan: function synergy and simplification without a change in behaviour)")
    ok["later uses pass: §35 (3 uses) and §50 (2 uses) are each reported once"] = (
        [x["id"] for x in f].count("§35") == 1 and [x["id"] for x in f].count("§50") == 1 and len(f) == 5)
    ok["05:55:58Z answer, first paragraph: '§50 means \"section 50\"' counts as glossed"] = scan(ANSWER_0555, heads) == []
    old_hits = {m.group(0) for m in OLD_IDS.finditer(REPLY_0543)}
    new_hits = {m.group(0) for m in NEW_IDS.finditer(REPLY_0543)}
    ok["05:55:58Z answer, later lines: 'build cards, GT555 to GT578' and 'keeps them equal (GT574)' pass"] = (
        scan(ANSWER_0555_LATER, heads) == [])
    ok["'§50 = section 50 ...' and '§50, i.e. section 50 ...' count as glossed"] = scan(
        "§50 = section 50 of the plan. I wrote §34, i.e. section 34 of the plan, today.", heads) == []
    fake = ["Status of §50: done.", "I will write §50 - if you say yes.", "I will write §50 — tomorrow probably.",
            "I updated §50, the tests all pass.", "See GT555–GT572 now.", "See § 50 now."]
    ok["a dash, colon or ', the' that is not a description, an en-dash range and '§ 50' are all caught"] = [
        [x["id"] for x in scan(t, heads)] for t in fake] == [["§50"], ["§50"], ["§50"], ["§50"], ["GT555", "GT572"],
                                                             ["§ 50"]]
    ok["the unchanged old IDS regex misses §50/§34/§35 (catches GT555); the new line catches all"] = (
        not old_hits & {"§50", "§34", "§35"} and "GT555" in old_hits and new_hits >= {"§50", "§34", "§35", "GT572"})
    ok["a planted gloss in parentheses, an appositive, and 'section 50 (§50)' all pass"] = scan(
        "Done: §50 (section 50 of the plan) is in. GT555, the one-package card, waits. The new section 34 (§34) "
        "is fine. GT572 (the shadow card) waits.", heads) == []
    u = scan("See §99 and GT9999.", heads)
    ok["an id with no heading is UNRESOLVED, with no invented gloss"] = (
        [(x["id"], x["status"], x["suggest"]) for x in u] == [("§99", "UNRESOLVED", None), ("GT9999", "UNRESOLVED", None)])
    h = scan("H-TREND-1R failed its first score.", heads)
    ok["a hypothesis id resolves from the chain's statement (torn tail skipped)"] = (
        len(h) == 1 and h[0]["suggest"].startswith("H-TREND-1R (") and "H-TREND-1's exact rule" in h[0]["suggest"])
    opaque = ["I wrote §50 (D191) yesterday.", "I wrote §50 (PR #110) yesterday.",
              "I wrote §50 (plans/PLANactive.md) yesterday.", "I wrote §50 (done) and GT555 (yes).",
              "It is GT39 (landed, tv-blend only) plus more."]
    ok["a bracket holding an id, PR number, path or status word is not a gloss"] = [
        [x["id"] for x in scan(t, heads)] for t in opaque] == [["§50"], ["§50"], ["§50"], ["§50", "GT555"], ["GT39"]]
    sub = scan("Per §50.9, merge them. Per §50.1, merge them.", heads)
    ok["an unheaded §50.9 is UNRESOLVED (no title borrowed from §50); a headed §50.1 resolves"] = (
        [(x["id"], x["status"]) for x in sub] == [("§50.9", "UNRESOLVED"), ("§50.1", "UNGLOSSED")]
        and sub[0]["suggest"] is None and "§50.9" in sub[0]["note"] and "§50" in sub[0]["note"])
    ok["the H-* proposal adds no new jargon word ('sealed')"] = bool(h) and "sealed" not in (h[0]["suggest"] or "")
    ok["jargon_findings gives plain-terms' {term, at, suggest} shape"] = (
        set(jargon_findings(REPLY_0543, heads)[0]) == {"term", "at", "suggest"})
    with tempfile.TemporaryDirectory() as d:
        missing = str(Path(d) / "nonexist.md")
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            codes = [main([missing]), main(["--plan", missing, "--text", "x"]), main(["--txet", "x"]),
                     main(["--text", "See §50 now.", "--plan", missing.replace("nonexist", "p")])]
            (Path(d) / "plan.md").write_text(FIXTURE_PLAN, encoding="utf-8")
            codes.append(main(["--plan", str(Path(d) / "plan.md"), "--text", "See §50 now."]))
            codes.append(main(["--plan", str(Path(d) / "plan.md"), "--text", "See section 50 (§50) now."]))
    ok["a mistyped draft or --plan path and an unknown flag exit 2; --text scans literal text (1, then 0)"] = (
        codes == [2, 2, 2, 2, 1, 0])
    status = ["§50: merged and pushed today.", "§50 - landed in PR 110.", "GT555 — take it or leave it.",
              "§50: synergy cards.", "See GT555–GT572 for the details."]
    ok["a status or instruction after a dash/colon, a two-word dash and a range are not glosses"] = [
        [x["id"] for x in scan(t, heads)] for t in status] == [["§50"], ["§50"], ["GT555"], ["§50"], ["GT555", "GT572"]]
    brackets = ["I wrote §50 (in progress) today.", "I wrote §50 (on hold) today.", "I wrote §50 (still open) today.",
                "I wrote §50 (waiting on Max) today.", "I wrote §50 (also §51) today.",
                "I wrote §50 (merged into main) today.", "I wrote §50 (packaging) today.", "I wrote §50 (fix D191).",
                "I wrote §50 (ruling D191)."]
    ok["a status bracket, a one-word bracket and a bracket holding only an id are not glosses"] = [
        [x["id"] for x in scan(t, heads)] for t in brackets] == [["§50"]] * 4 + [["§50", "§51"]] + [["§50"]] * 4
    natural = ["§50, section 50 of the build plan, adds cards.", "GT555, build card 555 in the plan, waits.",
               "The plan's section 50, §50, is new.", "GT555 and GT556 (two packaging cards) wait.",
               "The build cards GT555, GT556 and GT557 wait."]
    ok["natural gloss forms pass: a kind-word appositive, 'section 50, §50,', a glossed pair and a kind-word list"] = [
        scan(t, heads) for t in natural] == [[]] * 5
    nb = scan("Read §\u00a050 now. Read GT555, GT572 (the shadow card) now. Read §34 and GT39 (the card) now.", heads)
    ok["'§' + no-break space is '§50'; a comma list, or a pair of two kinds, borrows no gloss that follows it"] = (
        [(x["id"], x["status"]) for x in nb] == [("§\u00a050", "UNGLOSSED"), ("GT555", "UNGLOSSED"),
                                                 ("§34", "UNGLOSSED")]
        and nb[0]["suggest"].startswith("§50 (section 50")
        and [x["id"] for x in scan("See section 60, §60, §61 now.", heads)] == ["§61"]
        and scan("See sections §60 to §61, §62 now.", heads) == [])
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    n = sum(ok.values())
    print(f"selftest {n}/{len(ok)}")
    return n == len(ok)


def _usage_error(msg: str) -> int:
    print(f"[section-ref-gloss] ERROR: {msg}; nothing was scanned (exit 2)", file=sys.stderr)
    return 2


def main(argv) -> int:
    """A positional argument is a draft FILE or '-' (stdin); literal text goes after --text. A path that is not a
    file, a missing --plan/--chain file or an unknown flag is an error (exit 2), never a clean pass on text unread."""
    if not argv or argv[0] == "--selftest":
        return 0 if _selftest() else 1
    plan, chains, as_json, src, text = None, None, False, None, None
    it = iter(argv)
    for a in it:
        if a in ("--plan", "--chain", "--text"):
            v = next(it, None)
            if v is None:
                return _usage_error(f"{a} needs a value")
            if a == "--text":
                text = v
            elif not Path(v).is_file():
                return _usage_error(f"{a} {v!r} is not a file")
            elif a == "--plan":
                plan = Path(v)
            else:
                chains = (chains or []) + [Path(v)]
        elif a == "--json":
            as_json = True
        elif a.startswith("--"):
            return _usage_error(f"unknown flag {a!r}")
        elif src is not None:
            return _usage_error(f"two drafts given ({src!r}, {a!r})")
        else:
            src = a
    if (src is None) == (text is None):
        print(__doc__)
        return 2
    if src == "-":
        text = sys.stdin.read()
    elif src is not None:
        if not Path(src).is_file():
            return _usage_error(f"draft {src!r} is not a file (to scan literal text, pass it after --text)")
        text = Path(src).read_text(encoding="utf-8")
    f = scan(text, load_sources(plan, chains))
    if as_json:
        print(json.dumps(f, ensure_ascii=False, indent=1))
    else:
        for x in f:
            if x["status"] == "UNGLOSSED":
                print(f"UNGLOSSED {x['id']} at {x['at']}: first use has no gloss; write e.g. {x['suggest']}")
            else:
                print(f"UNRESOLVED {x['id']} at {x['at']}: no plan heading or chain hypothesis found; gloss it by hand"
                      + (f" ({x['note']})" if x["note"] else ""))
        print(f"[section-ref-gloss] {len(f)} unglossed first use(s)")
    return 1 if f else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
