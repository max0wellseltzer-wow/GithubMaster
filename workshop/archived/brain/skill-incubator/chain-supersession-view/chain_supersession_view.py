"""Which entry of an append-only *.chain.jsonl is CURRENT, once corrections have been appended - and a correctly shaped
correction body to append next. Read-only, stdlib only (hashlib, json).

It first verifies the chain exactly as tv_core.chain does (seq in order; prev = hash of the entry before; hash = sha256
of the canonical JSON - sort_keys, separators (',', ':'), ensure_ascii=False - of the entry without 'hash'; sealed
segments <chain>.<a>-<b>.sealed first, each pinned by a SEGMENT entry's sha256), and cross-checks against
tv_core.chain.read_verified when that imports. Only the verified prefix is ever analysed.

Entries are grouped by SUBJECT: kind + the first of body.hypothesis, body.amends, the ID that opens body.statement
("H-TREND-1R: ..."), body.template+params (or --key FIELD[,FIELD] instead); a keyed entry holding forward_weeks or week
(--series FIELDS) is its own subject '... | series forward_weeks' (a weekly forward score is another measurement than a
one-off score of the same hypothesis). Supersession follows body.corrects_seq (an int, a list of ints or digit strings,
or either stringified). Of two unlinked CURRENT entries whose series value differs (digit strings compared as numbers),
the lower is an earlier point of the series, whichever seq is later (wild/score.py appends one score per forward week;
a linked correction of week 2 appended after week 3 is still the week-2 point): it leaves CURRENT and nothing is
flagged. A correction that restates most of its target's content fields supersedes it
WHOLE; one that touches only some fields (named by a shared key or by a quoted phrase found in a field) corrects
those FIELDS and the target stays CURRENT for the rest.

Flags: TEXT_ONLY_CORRECTION (a prose 'corrects' with no corrects_seq; the seq it most likely means is guessed from
'chain seq N', then 'the first <kind>', then the latest same-subject entry sharing a field), PROSE_DISAGREES
(the prose names an earlier seq of the same subject that corrects_seq neither names nor reaches; a seq of another
subject named as context is not a disagreement), FORKED_CURRENT (one subject has two CURRENT entries, neither linked to
the other nor a later point of a series, and the later restates at least half of the earlier's content or differs from
it on a decisive field - verdict, p, Sharpe, result, decision, test: which one is "the" score is undecided; two
unlinked entries with the same series value are compared so even when a later week has made both earlier points),
STALE_TARGET (a correction names a seq that earlier entries had already superseded whole, and names none of them, so it
forks the line instead of continuing it), UNFILLED_DRAFT (an entry still holds a --draft placeholder),
DUPLICATE_UNLINKED (same keyed subject, same content apart from timestamps, no link; repeats in a subject that is the
kind alone - a log, a heartbeat, an anchor - are listed, not flagged), DANGLING (corrects a missing or later seq, or
another subject), CORRECTION_CYCLE, BROKEN at seq, TORN (an incomplete last line), VERIFIER_DISAGREES (this reader and
read_verified differ).

    python chain_supersession_view.py CHAIN [CHAIN ...] [--key FIELDS] [--series FIELDS] [--json]
    python chain_supersession_view.py CHAIN --draft SEQ      # print a correction body; never writes
    python chain_supersession_view.py --selftest

Exit 0 clean, 1 flags found, 2 BROKEN / TORN / unreadable / verifier disagreement.
"""
from __future__ import annotations

import argparse
import ast
import contextlib
import io
import hashlib
import importlib
import json
import os
import re
import sys
import tempfile
from pathlib import Path

GENESIS = "0" * 64
SEGMENT = "SEGMENT"
TIMESTAMPS = {"made_utc", "scored_utc", "sealed_utc", "time_utc", "written_utc", "created_utc"}
META = TIMESTAMPS | {"why", "corrects", "corrects_seq", "kind_of_entry", "verdict_changed", "unchanged", "note"}
SEVERE = {"BROKEN", "TORN", "VERIFIER_DISAGREES", "UNREADABLE"}
# a field whose value rising from one entry to the next makes the later one the next point of a series (wild/score.py
# appends a 'score' per forward week, never linked): --series replaces this list
SERIES = ("forward_weeks", "week")
# a field that decides what is quoted: two unlinked CURRENT entries of one subject that differ on one are a fork
DECISIVE_RE = re.compile(r"(?:^|_)(?:verdict|p|pvalue|sharpe|result|decision|test)(?:_|$)", re.I)
ID_RE = re.compile(r"^\s*([A-Z][A-Z0-9]*(?:-[A-Z0-9]+)+)\s*:")
SEQ_RE = re.compile(r"\bseq(?:uence)?\.?\s*(?:no\.?\s*|#)?(\d+)", re.I)
ORD = {"first": 0, "second": 1, "third": 2, "fourth": 3, "fifth": 4, "last": -1, "previous": -1, "earlier": -1}
ORD_RE = re.compile(r"\b(first|second|third|fourth|fifth|last|previous|earlier)\s+([a-z_]+)", re.I)
QUOTE_RE = re.compile(r"(?<!\w)'([^']{12,}?)'(?!\w)|\"([^\"]{12,}?)\"")     # an apostrophe (seq 1's) opens no quote
# every placeholder --draft writes; an appended entry that still holds one is UNFILLED_DRAFT
PH_VALUE = "<corrected value, or CURRENT seq {c}'s if unchanged>"
PH_WHAT, PH_WHY = "<what was wrong, in one sentence>", "<who found it, how, and the script and commit that recomputed it>"
PH_TIME = "<UTC now, as tv_core.time.iso(utc_now()) writes it>"
PH_RE = re.compile(r"<corrected value, or CURRENT seq \d+'s if unchanged>|" + "|".join(
    re.escape(x) for x in (PH_WHAT, PH_WHY, PH_TIME)))


# ---------------------------------------------------------------- verification (as tv_core.chain does it)
def canonical(obj: dict) -> str:
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def entry_hash(entry: dict) -> str:
    return hashlib.sha256(canonical({k: v for k, v in entry.items() if k != "hash"}).encode("utf-8")).hexdigest()


def _lines(data: bytes) -> tuple[list[str], bool]:
    text = data.decode("utf-8").replace("\r\n", "\n").replace("\r", "\n")
    torn = bool(text) and not text.endswith("\n")
    return [ln for ln in text.split("\n") if ln.strip()], torn


def verify(path: Path) -> dict:
    """{'entries': the verified prefix, 'n_lines', 'broken': None | (seq, reason), 'torn': bool, 'head'}."""
    raw: list[tuple[str, str]] = []                      # (line, origin)
    digests: dict[str, str] = {}
    for seg in sorted(path.parent.glob(f"{path.name}.*-*.sealed")) if path.parent.is_dir() else []:
        data = seg.read_bytes()
        digests[seg.name] = hashlib.sha256(data).hexdigest()
        raw += [(ln, seg.name) for ln in _lines(data)[0]]
    live, torn = _lines(path.read_bytes())
    if torn:
        live = live[:-1]                                  # the torn line is not an entry
    raw += [(ln, path.name) for ln in live]
    out: list[dict] = []
    prev, broken = GENESIS, None
    for i, (ln, origin) in enumerate(raw):
        try:
            e = json.loads(ln)
        except json.JSONDecodeError as exc:
            broken = (i, f"line {i} of {origin} is not JSON ({exc.msg})")
            break
        if not isinstance(e, dict) or e.get("seq") != i:
            broken = (i, f"sequence number {e.get('seq') if isinstance(e, dict) else '?'} where {i} belongs")
            break
        if e.get("prev") != prev:
            broken = (i, "does not link to the entry before (prev)")
            break
        if entry_hash(e) != e.get("hash"):
            broken = (i, "content changed after it was written (hash)")
            break
        out.append(e)
        prev = e["hash"]
    if broken is None and digests:
        cited = {e["body"].get("sealed"): e for e in out if e.get("kind") == SEGMENT and isinstance(e.get("body"), dict)}
        for name, dg in digests.items():
            if name not in cited or cited[name]["body"].get("sha256") != dg:
                broken = (cited[name]["seq"] if name in cited else 0, f"sealed segment {name} not pinned by its SEGMENT")
                break
    return {"entries": out, "n_lines": len(raw), "broken": broken, "torn": torn, "head": prev}


def _tv_core_chain():
    """tv_core.chain if importable (installed, $TV_CORE_PATH, <root>/tv-core, <root>/../autotrade-tv-core). Imported
    without writing .pyc files, so a read-only run leaves no __pycache__ in tv_core's tree either."""
    old = sys.dont_write_bytecode
    sys.dont_write_bytecode = True
    try:
        return _import_tv_core_chain()
    finally:
        sys.dont_write_bytecode = old


def _import_tv_core_chain():
    try:
        return importlib.import_module("tv_core.chain")
    except ImportError:
        pass
    root = Path(__file__).resolve().parents[2]
    for c in [os.environ.get("TV_CORE_PATH", ""), root / "tv-core", root.parent / "autotrade-tv-core",
              root.parent / "tv-core"]:
        if c and (Path(c) / "tv_core" / "chain.py").is_file():
            sys.path.insert(0, str(c))
            try:
                return importlib.import_module("tv_core.chain")
            except ImportError:
                sys.path.remove(str(c))
    return None


def cross_check(path: Path, mine: dict) -> tuple[str, bool]:
    """(message, agrees). Agreement = same count and head, or both refuse the chain."""
    mod = _tv_core_chain()
    if mod is None:
        return "read_verified: tv_core not importable (own verification only)", True
    try:
        theirs = mod.read_verified(path)
    except Exception as exc:                              # ChainError, FileNotFoundError
        ok = mine["broken"] is not None or mine["torn"]
        return f"read_verified refused it: {exc}", ok
    if mine["broken"] or mine["torn"]:
        return f"read_verified accepted {len(theirs)} entries but this reader did not", False
    head = theirs[-1]["hash"] if theirs else GENESIS
    ok = len(theirs) == len(mine["entries"]) and head == mine["head"]
    return f"read_verified: {len(theirs)} entries, head {head[:12]} ({'equal' if ok else 'DIFFERENT'})", ok


# ---------------------------------------------------------------- parsing
def parse_body(b) -> dict:
    if isinstance(b, dict):
        return b
    if isinstance(b, str):
        for f in (json.loads, ast.literal_eval):
            try:
                v = f(b)
            except (ValueError, SyntaxError, TypeError):
                continue
            if isinstance(v, dict):
                return v
    return {"_raw": b}


def parse_seqs(v) -> list[int] | None:
    """corrects_seq as an int, a digit string, a list of ints or digit strings, or a stringified list; None when
    absent or unreadable."""
    if v is None or isinstance(v, bool):
        return None
    if isinstance(v, int):
        return [v]
    if isinstance(v, str):
        s = v.strip()
        if re.fullmatch(r"\d+", s):
            return [int(s)]
        for f in (json.loads, ast.literal_eval):
            try:
                return parse_seqs(f(s))
            except (ValueError, SyntaxError, TypeError):
                continue
        return None
    if isinstance(v, (list, tuple)) and v:
        out = [x if isinstance(x, int) and not isinstance(x, bool)
               else int(x.strip()) if isinstance(x, str) and re.fullmatch(r"\s*\d+\s*", x) else None for x in v]
        return None if None in out else out
    return None


def subject_of(kind: str, body: dict, key: list[str] | None, series=()) -> tuple[str, list[str]]:
    """(subject label, the body fields that made it). With SERIES, a keyed entry that holds a series field
    (forward_weeks, week) is labelled '... | series <field>': a weekly forward score of a hypothesis is another
    measurement than its one-off score, so the two never rival each other."""
    label, used = _subject(kind, body, key)
    if key is None and label != kind:
        f = next((f for f in series if body.get(f) is not None), None)
        if f:
            label += f" | series {f}"
    return label, used


def _subject(kind: str, body: dict, key: list[str] | None) -> tuple[str, list[str]]:
    if key is not None:
        used = [k for k in key if k != "kind"]
        return kind + "".join(f" | {k}={json.dumps(body.get(k), sort_keys=True)}" for k in used), used
    if isinstance(body.get("hypothesis"), str):
        return f"{kind} | {body['hypothesis']}", ["hypothesis"]
    if isinstance(body.get("amends"), str):
        return f"{kind} | {body['amends']}", ["amends"]
    m = ID_RE.match(body.get("statement", "")) if isinstance(body.get("statement"), str) else None
    if m:
        return f"{kind} | {m.group(1)}", []
    if "template" in body:
        return f"{kind} | {body['template']} {json.dumps(body.get('params'), sort_keys=True)}", ["template", "params"]
    return kind, []


def _content_keys(body: dict, used: list[str]) -> set[str]:
    return {k for k in body if k not in META and k not in used and not k.endswith("_had")}


def _text(v) -> str:
    return v if isinstance(v, str) else json.dumps(v, sort_keys=True, ensure_ascii=False)


# ---------------------------------------------------------------- analysis
NUM_RE = re.compile(r"\s*[+-]?\d+(?:\.\d+)?\s*")


def _num(v) -> float | None:
    """A number, or a digit string read as one ('10' > '9'); None otherwise."""
    if isinstance(v, bool):
        return None
    if isinstance(v, (int, float)):
        return float(v)
    return float(v) if isinstance(v, str) and NUM_RE.fullmatch(v) else None


def _sv(row: dict, f: str):
    """The row's series value for F: its own, else the one it inherited as a linked correction of a series point."""
    v = row["body"].get(f)
    return v if v is not None else row.get("inherit", {}).get(f)


def _series_order(x: dict, y: dict, series) -> tuple[str, int, int] | None:
    """(series field, seq of the earlier point, seq of the later point) when x and y both hold a series field with
    different values, ordered by that value and not by seq (a correction of week 2 appended after week 3 is still
    the week-2 point); None when absent, equal or not comparable."""
    for f in series:
        a, b = _sv(x, f), _sv(y, f)
        if a is None or b is None:
            continue
        na, nb = _num(a), _num(b)
        if na is not None and nb is not None:
            ka, kb = na, nb
        elif isinstance(a, str) and isinstance(b, str):
            ka, kb = a, b
        else:
            return None
        if ka == kb:
            return None
        return (f, x["seq"], y["seq"]) if ka < kb else (f, y["seq"], x["seq"])
    return None


def _contradicts(x: dict, y: dict) -> list[str]:
    """Decisive fields (verdict, p, Sharpe, result, test) that both entries hold with different values."""
    return sorted(k for k in x["content"] & y["content"]
                  if DECISIVE_RE.search(k) and canonical({"v": x["body"][k]}) != canonical({"v": y["body"][k]}))


def analyse(entries: list[dict], key: list[str] | None = None, series=SERIES) -> dict:
    rows: dict[int, dict] = {}
    for e in entries:
        if e.get("kind") == SEGMENT:
            continue
        body = parse_body(e.get("body"))
        subj, used = subject_of(e.get("kind", "?"), body, key, series)
        rows[e["seq"]] = {"seq": e["seq"], "kind": e.get("kind"), "time": e.get("time_utc"), "body": body,
                          "subject": subj, "base": subject_of(e.get("kind", "?"), body, key)[0],
                          "content": _content_keys(body, used),
                          "keyed": key is not None or subj != e.get("kind", "?")}
    flags: list[dict] = []
    links: list[dict] = []                                # {src, dst, how, fields (None = whole), guessed}
    prose_named: list[tuple[int, list[int], list[int]]] = []   # (seq, corrects_seq, seqs its prose names)

    def flag(name, seq, msg, **kw):
        flags.append(dict({"flag": name, "seq": seq, "msg": msg}, **kw))

    for s, r in rows.items():
        b = r["body"]
        unfilled = sorted(k for k, v in b.items() if PH_RE.search(_text(v)))
        if unfilled:
            flag("UNFILLED_DRAFT", s, f"still holds --draft placeholders in {', '.join(unfilled)}: those fields carry "
                 "no value; quote nothing from them, and append a filled correction")
        prose = " ".join(_text(b[k]) for k in ("corrects", "kind_of_entry") if k in b)
        named = sorted({int(x) for x in SEQ_RE.findall(prose)})
        seqs = parse_seqs(b.get("corrects_seq"))
        if seqs is None and "corrects_seq" in b:
            flag("DANGLING", s, f"corrects_seq {b['corrects_seq']!r} is not a seq or a list of seqs")
        guessed = False
        if seqs is None and "corrects" in b:
            guess, why = _guess(s, r, rows, named)
            flag("TEXT_ONLY_CORRECTION", s, f"'corrects' is prose with no corrects_seq; most likely seq {guess} "
                 f"({why})" if guess is not None else "'corrects' is prose with no corrects_seq; no seq guessed",
                 guess=guess)
            seqs, guessed = ([guess] if guess is not None else None), True
        elif seqs is not None and named and set(named) - set(seqs):
            prose_named.append((s, seqs, named))          # judged once the links are known (below)
        for t in seqs or []:
            if t not in rows:
                flag("DANGLING", s, f"corrects seq {t}, which is not in the verified chain" if t >= s or t < 0
                     else f"corrects seq {t}, which is not an entry it can correct (SEGMENT)")
                continue
            if t >= s:
                links.append({"src": s, "dst": t, "fields": None, "guessed": guessed, "forward": True})
                continue
            tr = rows[t]
            if tr["base"] != r["base"]:
                flag("DANGLING", s, f"corrects seq {t}, another subject ({tr['base']} vs {r['base']})")
                continue
            links.append({"src": s, "dst": t, "fields": _fields(r, tr), "guessed": guessed, "forward": False})

    # cycles (only possible through links that point forward)
    adj: dict[int, list[int]] = {}
    for ln in links:
        adj.setdefault(ln["src"], []).append(ln["dst"])
    in_cycle: set[int] = set()
    for start in adj:
        stack, seen = [(start, [start])], set()
        while stack:
            node, path = stack.pop()
            for nxt in adj.get(node, []):
                if nxt == start:
                    in_cycle.update(path)
                elif nxt not in seen:
                    seen.add(nxt)
                    stack.append((nxt, path + [nxt]))
    for c in sorted({min(in_cycle)} if in_cycle else set()):
        flag("CORRECTION_CYCLE", c, f"seqs {sorted(in_cycle)} correct each other in a loop: none is CURRENT")
    for ln in links:
        if ln["forward"] and ln["src"] not in in_cycle:
            flag("DANGLING", ln["src"], f"corrects seq {ln['dst']}, which was written after it")
    good = [ln for ln in links if not ln["forward"] and ln["src"] not in in_cycle and ln["dst"] not in in_cycle]

    # PROSE_DISAGREES: the prose names an EARLIER seq of the SAME subject that corrects_seq neither names nor reaches
    # through a target's own supersessions. A seq named only as context (another subject: 'seq 0's universe', 'the
    # hypothesis at seq 2'; one a target already supersedes; a missing or later seq) is not a disagreement - a link
    # to another subject would be DANGLING anyway, and the link, not the prose, decides
    for s, seqs, named in prose_named:
        cover = set(seqs)
        for t in seqs:
            cover |= _reach(t, good)
        odd = [n for n in named if n not in cover and n in rows and n < s and rows[n]["base"] == rows[s]["base"]]
        if odd:
            flag("PROSE_DISAGREES", s, f"corrects_seq {seqs} but its prose also names same-subject seq "
                 f"{', '.join(map(str, odd))}, which no link covers")

    # a linked correction of a series point that does not restate the series field (forward_weeks) inherits its
    # targets' subject and series value, so it stays that point of the series (not a second CURRENT entry in the
    # plain subject, and the series does not fall back to an older week). Only when every target is in one series
    # subject with one value; otherwise it stays in the plain subject (documented)
    if key is None:
        for s in sorted(rows):
            r = rows[s]
            if not r["keyed"] or any(r["body"].get(f) is not None for f in series):
                continue
            tg = sorted({ln["dst"] for ln in good if ln["src"] == s})
            subs = {rows[t]["subject"] for t in tg}
            if len(subs) != 1 or " | series " not in next(iter(subs)):
                continue
            f = next(iter(subs)).rsplit(" | series ", 1)[1]
            vals = {canonical({"v": _sv(rows[t], f)}) for t in tg}
            if len(vals) == 1 and _sv(rows[tg[0]], f) is not None:
                r["subject"], r["inherit"] = next(iter(subs)), {f: _sv(rows[tg[0]], f)}

    # duplicates: same subject, same content apart from timestamps, neither linked to the other. Flagged only for a
    # keyed subject: in a subject that is the kind alone (a bus EVENT, an anchor, a heartbeat) repeats are routine
    linked = {(ln["src"], ln["dst"]) for ln in links}
    seen_content: dict[tuple, int] = {}
    dup_of: dict[int, int] = {}
    for s in sorted(rows):
        r = rows[s]
        sig = (r["subject"], canonical({k: v for k, v in r["body"].items() if k not in TIMESTAMPS}))
        if sig in seen_content and (s, seen_content[sig]) not in linked:
            first = seen_content[sig]
            dup_of[s] = first
            if r["keyed"]:
                flag("DUPLICATE_UNLINKED", s, f"same subject and content as seq {first} (only timestamps differ), and "
                     f"no corrects_seq links them", first=first)
        seen_content.setdefault(sig, s)

    whole_by: dict[int, list[dict]] = {}
    field_by: dict[int, dict[str, list[dict]]] = {}
    for ln in good:
        if ln["fields"] is None:
            whole_by.setdefault(ln["dst"], []).append(ln)
        else:
            for f in ln["fields"] or ["(fields not named)"]:
                field_by.setdefault(ln["dst"], {}).setdefault(f, []).append(ln)
    subjects: dict[str, dict] = {}
    for s in sorted(rows):
        r = rows[s]
        sub = subjects.setdefault(r["subject"], {"current": [], "superseded": [], "duplicates": [], "cycle": [],
                                                 "series": [], "keyed": r["keyed"]})
        if s in in_cycle:
            sub["cycle"].append(s)
        elif s in dup_of:
            sub["duplicates"].append((s, dup_of[s]))
        elif s in whole_by:
            sub["superseded"].append((s, sorted(ln["src"] for ln in whole_by[s])))
        else:
            sub["current"].append(s)
    # a series: of two unlinked CURRENT entries whose series field (forward_weeks, week) differs, the one with the
    # lower value is an earlier point and leaves CURRENT, whichever seq is later (a linked correction of week 2
    # appended after week 3 is still the week-2 point); the latest point is the one to quote, no correction needed
    touch = {frozenset((ln["src"], ln["dst"])) for ln in links}
    for sub in subjects.values():
        sub["pool"] = list(sub["current"])                 # CURRENT before the series pass (the fork pass reads it)
        if not sub["keyed"]:
            continue
        cur = sub["current"]
        higher: dict[int, list[tuple[int, str]]] = {}
        for x in cur:
            later = [(y, o[0]) for y in cur if y != x and frozenset((x, y)) not in touch
                     for o in [_series_order(rows[x], rows[y], series)] if o and o[1] == x]
            if later:
                higher[x] = later
        sub["current"] = [c for c in cur if c not in higher]
        for x in cur:
            if x in higher:
                # name the point to quote: a CURRENT entry above x, else climb the series (values strictly rise, so
                # this ends) - never another earlier point when a CURRENT one is above it
                y, f = next(((y, f) for y, f in higher[x] if y in sub["current"]), higher[x][-1])
                seen = {x}
                while y in higher and y not in seen:
                    seen.add(y)
                    y = next((z for z, _f in higher[y] if z in sub["current"]), higher[y][-1][0])
                sub["series"].append((x, y, f))
    for sub in subjects.values():
        for c in sub["current"]:
            sub.setdefault("trail", {})[c] = _trail(c, good)

    # STALE_TARGET: a correction aimed at a seq that earlier entries had already superseded whole, naming none of them
    for ln in good:
        s, t = ln["src"], ln["dst"]
        before = sorted({o["src"] for o in good if o["dst"] == t and o["fields"] is None and o["src"] < s})
        missed = [b for b in before if b not in _reach(s, good)]
        if missed:
            flag("STALE_TARGET", s, f"corrects seq {t}" + (" (guessed link)" if ln["guessed"] else "") + ", which "
                 f"seq {', '.join(map(str, before))} had already superseded; it does not name "
                 f"{', '.join(map(str, missed))}, so it forks the line instead of continuing it", target=t,
                 missed=missed)
    # FORKED_CURRENT: two CURRENT entries of one keyed subject, unlinked, the later restating the earlier or
    # differing from it on a decisive field (verdict, p, Sharpe ...), however few fields it restates
    # The pass runs over the entries that were CURRENT before the series pass, so two unlinked scores of the SAME
    # earlier week (both already earlier points once week 4 exists) are compared too: a contradicting re-score of
    # week 3 is a fork of the week-3 point, not a silent earlier point. Pairs whose series values differ are a series
    forks: dict[int, set[int]] = {}
    for subj, sub in subjects.items():
        if not sub["keyed"]:
            continue
        pool, points = sub["pool"], {s for s, _l, _f in sub["series"]}
        for y in pool:
            rivals, contra = [], set()
            for x in pool:
                if x < y and frozenset((x, y)) not in touch and _series_order(rows[x], rows[y], series) is None:
                    c = _contradicts(rows[x], rows[y])
                    if c or _fields(rows[y], rows[x]) is None:
                        rivals.append(x)
                        contra.update(c)
            if rivals:
                pt = next((f"{f}={_text(_sv(rows[y], f))} point" for f in series
                           if y in points and _sv(rows[y], f) is not None), None)
                flag("FORKED_CURRENT", y, f"seq {y} and seq {', '.join(map(str, rivals))} are both "
                     + (f"the {pt} of {subj} (an earlier point of the series)" if pt else f"CURRENT for {subj}")
                     + ", and neither supersedes the other" + (f" (they differ on {', '.join(sorted(contra))})"
                                                                if contra else "") +
                     f": there is no single entry to quote until a correction names {sorted(rivals + [y])}",
                     rivals=rivals, contradicts=sorted(contra), **({"point": pt} if pt else {}))
                sub.setdefault("forked", set()).update(rivals + [y])
                for x in rivals:
                    forks.setdefault(x, set()).add(y)
                    forks.setdefault(y, set()).add(x)
    for sub in subjects.values():
        sub.pop("pool", None)
    return {"rows": rows, "flags": flags, "links": good, "subjects": subjects, "field_by": field_by,
            "whole_by": whole_by, "forks": forks, "dup_of": dup_of}


def _fields(r: dict, tr: dict) -> list[str] | None:
    """None = the correction supersedes its target whole; else the target fields it corrects."""
    shared = r["content"] & tr["content"]
    if tr["content"] and len(shared) * 2 >= len(tr["content"]):
        return None
    quoted = [a or b for v in r["body"].values() for a, b in QUOTE_RE.findall(_text(v))]
    hit = {k for k, v in tr["body"].items() for q in quoted if q in _text(v)}
    return sorted(shared | hit)


def _guess(s: int, r: dict, rows: dict, named: list[int]) -> tuple[int | None, str]:
    for n in named:
        if n in rows and n < s:
            return n, f"its prose says 'seq {n}'"
    m = ORD_RE.search(_text(r["body"].get("corrects", "")))
    if m:
        word, kind = m.group(1).lower(), m.group(2).lower()
        same = [q for q in sorted(rows) if q < s and rows[q]["base"] == r["base"]
                and (rows[q]["kind"] or "").lower().startswith(kind.rstrip("s"))]
        if same:
            i = ORD[word]
            if -len(same) <= i < len(same):
                return same[i], f"its prose says '{m.group(0)}'"
    for q in sorted(rows, reverse=True):
        if q < s and rows[q]["base"] == r["base"] and rows[q]["content"] & r["content"]:
            return q, "the latest earlier same-subject entry sharing a field"
    return None, ""


def _trail(c: int, links: list[dict]) -> list[str]:
    out, todo, seen = [], [c], set()
    while todo:
        x = todo.pop(0)
        for ln in sorted((ln for ln in links if ln["src"] == x and ln["fields"] is None), key=lambda ln: -ln["dst"]):
            if ln["dst"] not in seen:
                seen.add(ln["dst"])
                out.append(f"seq {x} supersedes seq {ln['dst']}" + (" (guessed link)" if ln["guessed"] else ""))
                todo.append(ln["dst"])
    return out


def _reach(c: int, links: list[dict]) -> set[int]:
    out, todo = set(), [c]
    while todo:
        x = todo.pop()
        for ln in links:
            if ln["src"] == x and ln["fields"] is None and ln["dst"] not in out:
                out.add(ln["dst"])
                todo.append(ln["dst"])
    return out


# ---------------------------------------------------------------- report and draft
def quote_for(a: dict, x: int) -> list[int]:
    """The CURRENT entries to quote in place of seq x: x itself if CURRENT, else the CURRENT entries that supersede it
    whole, else (x an earlier point of a series) its subject's CURRENT entries; [] when none."""
    cur_all = {c for sub in a["subjects"].values() for c in sub["current"]}
    if x in cur_all:
        return [x]
    over = sorted(c for c in cur_all if x in _reach(c, a["links"]))
    if over:
        return over
    sub = a["subjects"].get(a["rows"][x]["subject"], {}) if x in a["rows"] else {}
    if any(s == x for s, _l, _f in sub.get("series", ())):
        return sorted(sub["current"])
    return []


def _excerpt(body: dict, keys: set[str], width: int = 150) -> str:
    s = ", ".join(f"{k}={_text(body[k])}" for k in sorted(keys) if k in body)
    return s if len(s) <= width else s[:width - 3] + "..."


def report(path: Path, key: list[str] | None = None, series=SERIES) -> tuple[dict, list[str]]:
    v = verify(path)
    msg, agrees = cross_check(path, v)
    a = analyse(v["entries"], key, series)
    if v["broken"]:
        a["flags"].insert(0, {"flag": "BROKEN", "seq": v["broken"][0], "msg": f"{v['broken'][1]}. Only seqs < "
                              f"{v['broken'][0]} are read above; nothing at or after it can be quoted"})
    if v["torn"]:
        a["flags"].insert(0, {"flag": "TORN", "seq": v["n_lines"], "msg": "the last line is incomplete"})
    if not agrees:
        a["flags"].insert(0, {"flag": "VERIFIER_DISAGREES", "seq": None, "msg": msg})
    status = ("BROKEN" if v["broken"] else "TORN" if v["torn"] else "VERIFIED")
    out = [f"== {path}", f"  {status}: {len(v['entries'])} of {v['n_lines']} entries verified, head "
           f"{v['head'][:12]}; {msg}"]
    for subj, sub in a["subjects"].items():
        out.append(f"  subject {subj}")
        for c in sub["current"]:
            r = a["rows"][c]
            sup = sorted(_reach(c, a["links"]), reverse=True)
            out.append(f"    CURRENT seq {c} ({r['time']})" + (f"  supersedes {', '.join(map(str, sup))}" if sup else "")
                       + ("  FORKED: another CURRENT entry restates or contradicts it" if c in sub.get("forked", ())
                          else ""))
            out += [f"      {t}" for t in sub["trail"][c]]
            fb = a["field_by"].get(c, {})
            for f, lns in sorted(fb.items()):
                out.append(f"      field {f}: corrected by " + ", ".join(
                    f"seq {ln['src']}" + (" (text only, guessed)" if ln["guessed"] else "") for ln in lns))
            if fb:
                rest = sorted(r["content"] - set(fb))
                out.append(f"      seq {c} stays CURRENT for {', '.join(rest) if rest else 'no other content field'}")
            out.append(f"      {_excerpt(r['body'], r['content'])}")
        for s, by in sub["superseded"]:
            out.append(f"    superseded seq {s} by {', '.join(map(str, by))}")
        for s, later, f in sub["series"]:
            out.append(f"    earlier point seq {s} of a series ({f} rises to seq {later}'s; quote the latest)"
                       + ("  FORKED: another entry is the same point" if s in sub.get("forked", ()) else ""))
        for s, first in sub["duplicates"]:
            q = quote_for(a, first)
            fk = sorted({c for c in q if c in sub.get("forked", ())} | ({first} & set(sub.get("forked", ()))))
            out.append((f"    duplicate seq {s} of seq {first} (no link; " + (
                f"seq {', '.join(map(str, fk))} is FORKED: no single entry to quote)" if fk else
                f"quote seq {first})" if q == [first] else
                f"seq {first} is no longer CURRENT: quote CURRENT seq {', '.join(map(str, q))})" if q else
                f"seq {first} is no longer CURRENT and no single entry replaces it)")) if sub["keyed"] else
                       f"    repeat seq {s} of seq {first} (a subject that is the kind alone: routine, not flagged)")
        for s in sub["cycle"]:
            out.append(f"    in a correction cycle: seq {s}")
    for f in a["flags"]:
        out.append(f"  {f['flag']}" + (f" at seq {f['seq']}" if f["seq"] is not None else "") + f": {f['msg']}")
    if not a["flags"]:
        out.append("  no flags")
    a["verify"], a["status"], a["cross_check"] = v, status, msg
    return a, out


def draft(path: Path, seq: int, key: list[str] | None = None, series=SERIES) -> tuple[dict | None, list[str]]:
    """A correction body for SEQ. Every content value is a placeholder: the shape (field names) is taken from the
    CURRENT entry of SEQ's line, never a value, so an unedited draft cannot bring a superseded figure back. The line is
    SEQ, every CURRENT entry that supersedes it, and every CURRENT entry that corrects some of their fields (seq 3 and
    seq 7 for seq 1 on 2026-11-07): the draft names all of them and restates their fields, so the filled entry is the
    one CURRENT word. Reference values are printed beside it, each from the latest entry of the line that holds the
    field; a field corrected by an entry that does not restate it is marked CORRECTED, its old value not printed. An
    appended draft that still holds a placeholder is UNFILLED_DRAFT."""
    a, lines = report(path, key, series)
    if a["status"] != "VERIFIED":
        return None, [f"refused: the chain is {a['status']}; repair it (tv_core) before drafting a correction"]
    if seq not in a["rows"]:
        return None, [f"refused: seq {seq} is not an entry of this chain"]
    rows, links, field_by = a["rows"], a["links"], a["field_by"]
    r = rows[seq]
    cur_all = {c for sub in a["subjects"].values() for c in sub["current"]}

    def currents_of(x: int) -> list[int]:
        """x itself if CURRENT, else the CURRENT entries that supersede it whole."""
        return [x] if x in cur_all else sorted(c for c in cur_all if x in _reach(c, links))

    over = sorted({ln["src"] for ln in links if ln["dst"] == seq and ln["fields"] is None})
    currents = sorted(c for c in cur_all if seq in _reach(c, links))
    targets = {seq} | set(currents)
    fixers: set[int] = set()                    # CURRENT entries that correct some fields of the line
    rivals: set[int] = set()                    # entries FORKED with the line (an unlinked rival, same point)
    copies: set[int] = set()                    # unlinked DUPLICATE_UNLINKED copies of a line entry, and their CURRENT
    dup_of = a["dup_of"]
    todo = sorted(targets)
    while todo:
        x = todo.pop()
        # every copy of the same content (the original and each duplicate): naming one copy alone leaves the other
        # CURRENT, and the filled entry would fork the line
        orig = dup_of.get(x, x)
        for g in sorted({orig} | {d for d, o in dup_of.items() if o == orig}):
            for c in [g] + currents_of(g):
                if c not in targets:
                    targets.add(c)
                    copies.add(c)
                    todo.append(c)
        for rv in sorted(a["forks"].get(x, ())):
            for c in [rv] + [c for c in cur_all if rv in _reach(c, links)]:
                if c not in targets:
                    targets.add(c)
                    rivals.add(c)
                    todo.append(c)
        for lns in field_by.get(x, {}).values():
            for ln in lns:
                for c in currents_of(ln["src"]):
                    if c not in targets:
                        targets.add(c)
                        fixers.add(c)
                        todo.append(c)
    targets = sorted(targets)
    copy_cur = sorted(c for c in copies if c in cur_all)
    # the line's present shape: its latest CURRENT entry (or that of a copy of it)
    shape = rows[currents[-1]] if currents else rows[copy_cur[-1]] if copy_cur else r
    note = []
    if over:
        note.append(f"note: seq {seq} is already superseded by {over}; the CURRENT entry is {currents}. The draft "
                    f"corrects {targets} so the new entry supersedes the whole line, and takes its fields from CURRENT "
                    f"seq {shape['seq']}, not from seq {seq}")
    if len(currents) > 1:
        note.append(f"note: the line is FORKED (CURRENT {currents}); the draft names every one of them")
    if rivals:
        note.append(f"note: seq {seq}'s line is FORKED_CURRENT with {sorted(rivals)} (unlinked rivals for the same "
                    "subject or series point); the draft names them too, so the filled entry is the one word")
    if copies:
        note.append(f"note: seq {seq} has unlinked duplicate copies ({sorted(copies)} are copies of the same content, "
                    "or the CURRENT entries that superseded them); the draft names them too, so no copy stays CURRENT "
                    "beside the filled entry")
    if fixers:
        fixed = sorted({(t, f) for t in targets for f, lns in field_by.get(t, {}).items()
                        if any(ln["src"] in fixers or set(currents_of(ln["src"])) & fixers for ln in lns)})
        note.append(f"note: some fields of the line were corrected by {sorted(fixers)} (" +
                    ", ".join(f"seq {t}'s {f}" for t, f in fixed) + "); the draft names them too and restates their "
                    "fields, so the filled entry supersedes them all")
    _, used = subject_of(shape["kind"], shape["body"], key)
    body: dict = {k: shape["body"][k] for k in used if k in shape["body"]}
    if not used and ID_RE.match(_text(shape["body"].get("statement", ""))):
        body["statement"] = shape["body"]["statement"]
    keys = set(shape["content"]) | ({"verdict_changed", "unchanged", "note"} & set(shape["body"]))
    keys |= set(shape.get("inherit", {}))         # a series correction that dropped forward_weeks: restate it
    for fx in fixers:
        keys |= rows[fx]["content"]
    ref: dict = {}
    for k in sorted(keys - set(body)):
        holders = [t for t in targets if k in rows[t]["body"]]
        h = holders[-1] if holders else shape["seq"]
        body[k] = PH_VALUE.format(c=h)
        if not holders or k in META - {"verdict_changed", "unchanged", "note"}:
            continue
        by = sorted({ln["src"] for ln in field_by.get(h, {}).get(k, [])})
        ref[k] = (f"CORRECTED by seq {', '.join(map(str, by))}, which does not restate it: read that entry and write "
                  f"the corrected value; seq {h}'s value is not printed" if by else {f"seq {h}": rows[h]["body"][k]})
    ts = next((k for k in shape["body"] if k in TIMESTAMPS), "made_utc")
    names = " and ".join(f"seq {t}" for t in targets)
    body.update({
        "corrects_seq": targets[0] if len(targets) == 1 else targets,
        "corrects": f"chain {names}: {PH_WHAT}",
        "kind_of_entry": f"correction of {names} (a new entry; {'it stays' if len(targets) == 1 else 'they stay'} "
                         "as written)",
        "why": PH_WHY,
        ts: PH_TIME,
    })
    out = note + [f"kind: {r['kind']}", "body:", json.dumps(body, indent=1, sort_keys=True, ensure_ascii=False),
                  "Values for reference only, each from the latest entry of the line that holds the field (copy one "
                  "only if you checked it is still right):",
                  json.dumps(ref, indent=1, sort_keys=True, ensure_ascii=False),
                  "Replace every <...> with the corrected value (drop a field only on purpose); then append it from the "
                  "owning script with tv_core.chain.Chain(path, kinds).append(kind, body). This tool never writes; an "
                  "appended entry that still holds a <...> is flagged UNFILLED_DRAFT."]
    return {"kind": r["kind"], "body": body, "shape_seq": shape["seq"], "ref": ref}, out


# ---------------------------------------------------------------- selftest: the 2026-11-07 chains, real numbers
# copied from wild/runs/2026-11-07/{hypotheses,forward_plans}.chain.jsonl: kind, time_utc and body of every
# entry, each universe cut to its first 3 markets (so the hashes are recomputed; every other field is verbatim)
FIXTURE = {'forward_plans': [['forward_plan',
                    '2026-11-07T07:33:56.647780+00:00',
                    {'made_utc': '2026-11-07T07:33:56.647332+00:00',
                     'params': {'n': 20, 'tv': 0.005},
                     'predicted': {'dsr': 0.6198793360072389, 'pooled_oos_sharpe': 0.9033252880504605},
                     'score': 'pooled Sharpe of the forward weeks, its one-sided p, after 52 weeks',
                     'template': 'vol_target_trend',
                     'universe': ['kraken:XBTUSD:10080', 'kraken:ETHUSD:10080', 'kraken:LTCUSD:10080']}],
                   ['forward_plan',
                    '2026-11-07T07:38:01.631258+00:00',
                    {'made_utc': '2026-11-07T07:38:01.630583+00:00',
                     'params': {'n': 20, 'tv': 0.005},
                     'predicted': {'dsr': 0.6198793360072389, 'pooled_oos_sharpe': 0.9033252880504605},
                     'score': 'pooled Sharpe of the forward weeks, its one-sided p, after 52 weeks',
                     'template': 'vol_target_trend',
                     'universe': ['kraken:XBTUSD:10080', 'kraken:ETHUSD:10080', 'kraken:LTCUSD:10080']}]],
 'hypotheses': [['hypothesis',
                 '2026-11-07T07:19:28.208940+00:00',
                 {'cost_per_side': 0.001,
                  'last_bar_utc_before_seal': 1793232000,
                  'params': {'n': 20, 'tv': 0.005},
                  'prior_owners': 'Moskowitz, Ooi and Pedersen (2012), time-series momentum; Faber (2007), trend '
                                  'filter',
                  'score': 'one-sided t-test of the pooled weekly net returns over the 52 weeks after '
                           'last_bar_utc_before_seal; PASS if p < 0.05; nothing else is looked at before then',
                  'sealed_utc': '2026-11-07T07:19:28.208389+00:00',
                  'statement': 'H-TREND-1: an equal-weight weekly book over these 38 Kraken USD markets, each market '
                               'held long (weight in [0,1]) only while its close is above its own 20-week SMA, sized '
                               'by the 48-week volatility target 0.005 (wild template vol_target_trend, n=20, '
                               'tv=0.005), earns a positive Sharpe over the NEXT 52 weekly bars after sealing, net '
                               'of 0.10% per side.',
                  'template': 'vol_target_trend',
                  'universe': ['kraken:XBTUSD:10080', 'kraken:ETHUSD:10080', 'kraken:LTCUSD:10080'],
                  'why': 'the trend family was positive out of sample in 23-26 of 38 markets in four implementations '
                         'on 2026-11-07, pooled OOS Sharpe 0.71-0.90, each underpowered (pooled MDE 0.93); one '
                         'sealed test settles it without multiple-testing charges'}],
                ['amendment',
                 '2026-11-07T07:36:19.735697+00:00',
                 {'amends': 'H-TREND-1',
                  'calibration': "on 20 correlation-preserving shuffled universes the observatory's gate passed 10 "
                                 'of 220 template verdicts (4.5%, upper 8.2%): the backtest survivor is consistent '
                                 'with luck. Only forward data can decide',
                  'made_utc': '2026-11-07T07:36:19.735169+00:00',
                  'power': "at the backtest's pooled OOS Sharpe 0.90, deflated by the expected best of 6 effective "
                           'template families to 0.57, with effective breadth 3.38: 292 weeks are needed for 80% '
                           'power. The sealed 52-week test therefore has low power (about 22-50%); a non-pass at 52 '
                           'weeks is weak evidence of no edge',
                  'sequential_test': {'alpha': 0.05,
                                      'beta': 0.2,
                                      'kind': 'Wald Gaussian SPRT on the pooled weekly net returns after '
                                              'last_bar_utc_before_seal',
                                      'mu0': 0.0,
                                      'mu1': 0.00015701383039964952,
                                      'rule': 'stop at the first week the log-likelihood ratio crosses log(0.8/0.05) '
                                              '(edge) or log(0.2/0.95) (no edge); if neither by week 208, report '
                                              'inconclusive',
                                      'sigma_fixed_at_seal': 0.0019854363288255216},
                  'why': 'made before any forward data exists (the forward window starts after '
                         'last_bar_utc_before_seal); adds information and a sequential stopping rule, changes '
                         'nothing in the sealed 52-week test'}],
                ['hypothesis',
                 '2026-11-07T08:20:37.154964+00:00',
                 {'cost_per_side': 0.001,
                  'known_dependence': 'the same calendar years as discovery (2017-2026 against 2013-2026) and the '
                                      'common crypto factor: this is a replication on new assets, not on new time',
                  'params': {'n': 20, 'tv': 0.005},
                  'sealed_before': 'any Binance price of these markets was downloaded in this session (only the file '
                                   'listing was read)',
                  'sealed_utc': '2026-11-07T08:20:37.154379+00:00',
                  'statement': "H-TREND-1R: H-TREND-1's exact rule (wild template vol_target_trend, n=20, tv=0.005, "
                               'weekly bars, 0.10% per side) earns a positive pooled weekly net Sharpe on markets '
                               'that were NOT in its 38-market discovery set, over their full Binance Vision weekly '
                               'history',
                  'template': 'vol_target_trend',
                  'test': 'equal-weight pooled weekly net returns (each market from its first bar, every available '
                          'week to the last complete week before 2026-11-07); one-sided t-test of the mean, PASS if '
                          'p < 0.05 and the pooled Sharpe is positive; run ONCE; nothing else is reported as the '
                          'verdict',
                  'universe': ['binance:1INCHUSDT:1w', 'binance:ACAUSDT:1w', 'binance:ACHUSDT:1w'],
                  'universe_rule': 'Binance Vision spot USDT symbols, ASCII, no leveraged tokens '
                                   '(UP/DOWN/BULL/BEAR), no USD stablecoins, at least 36 monthly files of 1w klines '
                                   "on 2026-11-07, base asset not among the 38 discovery markets' bases (nor their "
                                   'renamed or dropped Kraken listings: WAVES EOS MKR ICX SOL ZRX)',
                  'universe_sha256': '615a7d79fb3843c46b479138688390f83ad3820c4c4caa69356a94266903b4bf'}],
                ['amendment',
                 '2026-11-07T08:22:41.721745+00:00',
                 {'amends': 'H-TREND-1',
                  'corrects': 'the power figures of the first amendment (about 292 weeks; about 27% at 52 weeks), '
                              'which divided the years by breadth although 0.90 was already a BOOK Sharpe (breadth '
                              'counted twice)',
                  'made_utc': '2026-11-07T08:22:41.721099+00:00',
                  'power': 'one pooled book is one return series: its Sharpe is judged against 2.486 / sqrt(years). '
                           "At the backtest's book Sharpe 0.90 taken at face value: 7.6 forward years for 80% power, "
                           '23% power at 52 weeks. Deflated for the best of about 6 families (book-Sharpe spread '
                           '1/sqrt(4.6 in-sample years), haircut 0.61): 0.29, about 72 years, 9% power at 52 weeks. '
                           'Forward data alone cannot decide this hypothesis in useful time',
                  'unchanged': "the sealed 52-week test and the first amendment's SPRT (its mu1 is in book units and "
                               'stays as sealed); only the stated power is corrected',
                  'what_decides_instead': 'H-TREND-1R (sealed on this chain before any price of its 287 markets was '
                                          'read): the same rule on markets that were not in discovery'}],
                ['score',
                 '2026-11-07T08:38:53.021518+00:00',
                 {'book_mde': 0.9625449217632306,
                  'book_sharpe_annual': 0.4883935642480758,
                  'hypothesis': 'H-TREND-1R',
                  'markets_sealed': 287,
                  'markets_used': 287,
                  'p_one_sided': 0.10354045997763883,
                  'run': 'once, as sealed',
                  'scored_utc': '2026-11-07T08:38:53Z',
                  'verdict': 'FAIL',
                  'weeks': 347,
                  'years': 6.673076923076923}],
                ['score',
                 '2026-11-07T11:34:38.652444+00:00',
                 {'book_mde': 0.9625449217632306,
                  'book_sharpe_annual': 0.48835667133886523,
                  'corrects': "chain seq 4: each market's phantom last week dropped (review finding 13); Student t "
                              'with n-1 df, as sealed, instead of a normal z (finding 14)',
                  'corrects_seq': 4,
                  'hypothesis': 'H-TREND-1R',
                  'kind_of_entry': 'correction of seq 4 (a new entry; seq 4 stays as written)',
                  'markets_sealed': 287,
                  'markets_used': 287,
                  'p_one_sided_t': 0.10398253002827718,
                  'scored_utc': '2026-11-07T11:34:38Z',
                  'seq4_had': {'book_sharpe_annual': 0.4883935642480758, 'p_one_sided_z': 0.10354045997763883},
                  'verdict': 'FAIL',
                  'verdict_changed': False,
                  'weeks': 347,
                  'why': "the PR #110 review: each market's last week had no known return (open-to-open, next open "
                         'unknown) and was counted as a cost-only week (finding 13); the sealed test is a one-sided '
                         't-test and seq 4 computed a normal z (finding 14). Recomputed by address_four_limits_v2.py '
                         'at commit c2b6c9c0.',
                  'years': 6.673076923076923}],
                ['score',
                 '2026-11-07T11:39:19.727213+00:00',
                 {'book_mde': 0.9198011456502686,
                  'book_sharpe_annual': 0.45996069453727434,
                  'corrects_seq': [4, 5],
                  'first_week_utc': 1549843200,
                  'hypothesis': 'H-TREND-1R',
                  'kind_of_entry': 'correction of seq 4 and seq 5 (a new entry; both stay as written)',
                  'last_week_utc': 1782086400,
                  'markets_sealed': 287,
                  'markets_used': 287,
                  'p_one_sided_t': 0.1072445351359923,
                  'scored_utc': '2026-11-07T11:39:19Z',
                  'verdict': 'FAIL',
                  'verdict_changed': False,
                  'weeks': 380,
                  'why': 'seq 4 and seq 5 kept weeks before cutoff 1762473600, which is 2025-11-07 00:00 UTC, not '
                         '2026-11-07 as their code comment said: they dropped every week after 2025-11-07 that the '
                         "sealed test includes ('every available week to the last complete week before 2026-11-07'). "
                         'Here a week is kept when it ended by 2026-11-07 (open + 7 days <= 1794009600); each '
                         "market's last week, with no known next open, is dropped (review finding 13); Student t "
                         "with n-1 df, as sealed (finding 14). Binance Vision's monthly 1w files end with 2026-06 "
                         '(last bar opened 2026-06-29), so the last scored week opened 2026-06-22. Found by the '
                         'coordinator while checking timestamps, after the PR #110 review. Script: '
                         'wild/runs/2026-11-07/htrend1r_cutoff_fix.py.',
                  'years': 7.3076923076923075}],
                ['amendment',
                 '2026-11-07T11:39:29.061696+00:00',
                 {'amends': 'H-TREND-1',
                  'corrects_seq': 1,
                  'kind_of_entry': "correction of seq 1's wording (seq 1 stays as written)",
                  'made_utc': '2026-11-07T11:39:29Z',
                  'statement': "seq 1 says it was 'made before any forward data exists'. That was not so: "
                               "H-TREND-1's last_bar_utc_before_seal is 2026-10-29 00:00 UTC, so the next weekly bar "
                               'opened 2026-11-05, two days before sealing (2026-11-07 07:19 UTC) and before seq 1 '
                               '(07:36 UTC), and part of it was visible. From this entry on, the scorer '
                               '(wild/score.py, PR #110 review finding 22) keeps only bars that opened at or after '
                               'sealed_utc, so that partly seen week is never scored. Nothing else about H-TREND-1 '
                               'changes.'}]]}


def _write_chain(path: Path, rows: list[list], start_prev: str = GENESIS) -> list[dict]:
    out, prev = [], start_prev
    for i, (kind, t, body) in enumerate(rows):
        e = {"seq": i, "kind": kind, "time_utc": t, "body": body, "prev": prev}
        e["hash"] = prev = entry_hash(e)
        out.append(e)
    path.write_text("".join(canonical(e) + "\n" for e in out), encoding="utf-8", newline="\n")
    return out


def _quiet_main(argv: list[str]) -> int:
    with contextlib.redirect_stdout(io.StringIO()):
        return main(argv)


def _capture_main(argv: list[str]) -> str:
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        main(argv)
    return buf.getvalue()


def _flags(a: dict, name: str) -> list[dict]:
    return [f for f in a["flags"] if f["flag"] == name]


def _selftest() -> int:
    with tempfile.TemporaryDirectory(prefix="csv_selftest_") as d:
        return _selftest_in(Path(d))


def _selftest_in(tmp: Path) -> int:
    checks: list[tuple[str, bool]] = []
    skipped: list[str] = []
    hyp, fp = tmp / "hypotheses.chain.jsonl", tmp / "forward_plans.chain.jsonl"
    _write_chain(hyp, FIXTURE["hypotheses"])
    _write_chain(fp, FIXTURE["forward_plans"])
    a, _ = report(hyp)
    sc = a["subjects"].get("score | H-TREND-1R", {})
    checks.append(("fixture verifies 8 of 8", a["status"] == "VERIFIED" and len(a["verify"]["entries"]) == 8))
    checks.append(("H-TREND-1R score CURRENT = seq 6, superseding 5 and 4",
                   sc.get("current") == [6] and _reach(6, a["links"]) == {4, 5}))
    cur = a["rows"][6]["body"]
    checks.append(("the quoted score is seq 6's (Sharpe 0.460, p 0.1072, 380 weeks), not seq 4's (0.488, 347)",
                   abs(cur["book_sharpe_annual"] - 0.45996069453727434) < 1e-15 and cur["weeks"] == 380
                   and abs(cur["p_one_sided_t"] - 0.1072445351359923) < 1e-15))
    checks.append(("seq 6's why records the 2025 cutoff (1762473600 = 2025-11-07)", "1762473600" in cur["why"]
                   and 1762473600 == 1794009600 - 365 * 86400))
    checks.append(("seq 5 links to 4 and its prose 'chain seq 4' agrees (no PROSE_DISAGREES)",
                   any(ln["src"] == 5 and ln["dst"] == 4 and not ln["guessed"] for ln in a["links"])
                   and not _flags(a, "PROSE_DISAGREES")))
    t3 = [f for f in _flags(a, "TEXT_ONLY_CORRECTION") if f["seq"] == 3]
    fb1 = a["field_by"].get(1, {})
    checks.append(("seq 3 TEXT_ONLY_CORRECTION of seq 1 ('the first amendment'), field power",
                   bool(t3) and t3[0]["guess"] == 1 and [ln["src"] for ln in fb1.get("power", [])] == [3]))
    am = a["subjects"].get("amendment | H-TREND-1", {})
    checks.append(("seq 7 corrects seq 1's wording (field why); seq 1 stays CURRENT for calibration, sequential_test",
                   [ln["src"] for ln in fb1.get("why", [])] == [7] and 1 in am.get("current", [])
                   and {"calibration", "sequential_test"} <= a["rows"][1]["content"] - set(fb1)))
    checks.append(("H-TREND-1 and H-TREND-1R hypotheses are separate subjects, both CURRENT",
                   a["subjects"].get("hypothesis | H-TREND-1", {}).get("current") == [0]
                   and a["subjects"].get("hypothesis | H-TREND-1R", {}).get("current") == [2]))
    b, _ = report(fp)
    d = _flags(b, "DUPLICATE_UNLINKED")
    checks.append(("forward_plans seq 0/1 DUPLICATE_UNLINKED (the plan sealed twice)",
                   len(d) == 1 and d[0]["seq"] == 1 and d[0]["first"] == 0))
    # seq 5 written with prose only (the shape the spec feared): guessed from 'chain seq 4'
    rows = json.loads(json.dumps(FIXTURE["hypotheses"]))
    del rows[5][2]["corrects_seq"]
    rows[6][2]["corrects_seq"] = [4]
    v5 = tmp / "v5.chain.jsonl"
    _write_chain(v5, rows)
    c, _ = report(v5)
    t5 = [f for f in _flags(c, "TEXT_ONLY_CORRECTION") if f["seq"] == 5]
    checks.append(("seq 5 without corrects_seq: TEXT_ONLY_CORRECTION pointing at 4 (from 'chain seq 4')",
                   bool(t5) and t5[0]["guess"] == 4))
    # one flipped byte in seq 5's body
    raw = bytearray(hyp.read_bytes())
    lines = raw.split(b"\n")
    i = lines[5].index(b"phantom")
    lines[5][i] ^= 0x01
    bad = tmp / "flipped.chain.jsonl"
    bad.write_bytes(b"\n".join(lines))
    e, e_out = report(bad)
    checks.append(("a BROKEN chain prints 'BROKEN at seq 5' once (as the flag), not twice",
                   sum(ln.lstrip().startswith("BROKEN at seq") for ln in e_out) == 1))
    checks.append(("one flipped byte of seq 5 -> BROKEN at 5, seqs 0-4 only",
                   e["status"] == "BROKEN" and e["verify"]["broken"][0] == 5 and max(e["rows"]) == 4))
    # stringified body and stringified list
    rows = json.loads(json.dumps(FIXTURE["hypotheses"]))
    rows[6][2] = repr(dict(rows[6][2], corrects_seq="[4, 5]"))
    st = tmp / "strbody.chain.jsonl"
    _write_chain(st, rows)
    f_, _ = report(st)
    checks.append(("stringified body and corrects_seq '[4, 5]' resolve the same (CURRENT 6)",
                   f_["subjects"]["score | H-TREND-1R"]["current"] == [6]))
    # dangling and cycle
    rows = json.loads(json.dumps(FIXTURE["hypotheses"]))
    rows.append(["score", "2026-11-07T12:00:00Z", dict(rows[6][2], corrects_seq=99)])
    rows.append(["score", "2026-11-07T12:00:01Z", {"hypothesis": "H-OTHER", "corrects_seq": 4, "verdict": "PASS"}])
    rows.append(["amendment", "2026-11-07T12:00:02Z", {"amends": "H-X", "corrects_seq": 11, "power": "a"}])
    rows.append(["amendment", "2026-11-07T12:00:03Z", {"amends": "H-X", "corrects_seq": 10, "power": "b"}])
    dg = tmp / "dangling.chain.jsonl"
    _write_chain(dg, rows)
    g, _ = report(dg)
    dang = sorted(f["seq"] for f in _flags(g, "DANGLING"))
    checks.append(("DANGLING: a missing seq (99) and another subject's seq 4", dang[:2] == [8, 9]))
    checks.append(("CORRECTION_CYCLE: seq 10 and 11 correct each other", bool(_flags(g, "CORRECTION_CYCLE"))
                   and g["subjects"]["amendment | H-X"]["current"] == []))
    # the draft: every content value a placeholder, shaped like CURRENT seq 6, never carrying seq 4's stale figures
    dr, _ = draft(hyp, 4)
    seq6 = FIXTURE["hypotheses"][6][2]
    vals = {k: v for k, v in dr["body"].items() if k not in ("hypothesis", "corrects_seq", "kind_of_entry")}
    stale = [x for x in ("0.488", "347", "6.673", "0.9625", "0.1035", "once, as sealed", "p_one_sided\"")
             if x in json.dumps(dr["body"])]
    checks.append(("--draft 4 corrects [4, 6], shaped like CURRENT seq 6 (p_one_sided_t, weeks...), every value a "
                   "<...> placeholder, none of seq 4's 0.488/347/0.1035/'once, as sealed'",
                   dr["body"]["corrects_seq"] == [4, 6] and dr["shape_seq"] == 6 and not stale
                   and "p_one_sided_t" in dr["body"] and "p_one_sided" not in dr["body"] and "run" not in dr["body"]
                   and all(PH_RE.search(_text(v)) for v in vals.values())))
    base = {(f["flag"], f["seq"]) for f in a["flags"]}
    rows = json.loads(json.dumps(FIXTURE["hypotheses"]))
    rows.append([dr["kind"], "2026-11-07T13:00:00Z", dr["body"]])
    du = tmp / "drafted_unfilled.chain.jsonl"
    _write_chain(du, rows)
    h0, _ = report(du)
    uf = _flags(h0, "UNFILLED_DRAFT")
    checks.append(("the draft appended unedited -> UNFILLED_DRAFT at seq 8 (not a silent new CURRENT)",
                   len(uf) == 1 and uf[0]["seq"] == 8))
    filled = dict(dr["body"])
    for k, v in list(filled.items()):
        if k in seq6 and PH_RE.search(_text(v)):
            filled[k] = seq6[k]
    filled.update(book_sharpe_annual=0.45, corrects="chain seq 4 and seq 6: a test correction", why="selftest",
                  scored_utc="2026-11-07T13:00:00Z")
    rows[-1][2] = filled
    dd = tmp / "drafted.chain.jsonl"
    _write_chain(dd, rows)
    h, _ = report(dd)
    checks.append(("the draft filled in and appended: the one CURRENT score, superseding 6, 5, 4, flags unchanged",
                   h["subjects"]["score | H-TREND-1R"]["current"] == [8] and _reach(8, h["links"]) == {4, 5, 6}
                   and {(f["flag"], f["seq"]) for f in h["flags"]} == base))
    # a forked line: seq 3 corrects [1, 2], then seq 4 corrects 1 only (already superseded) -> two CURRENT scores
    H = FIXTURE["hypotheses"]
    s1 = H[4][2]
    s2 = dict(H[5][2], corrects_seq=1, corrects="chain seq 1: x", kind_of_entry="correction of seq 1")
    s3 = dict(seq6, corrects_seq=[1, 2], kind_of_entry="correction of seq 1 and seq 2")
    s4 = dict(seq6, corrects_seq=1, book_sharpe_annual=0.47, kind_of_entry="correction of seq 1")
    fk = tmp / "fork.chain.jsonl"
    _write_chain(fk, [H[2], ["score", "t1", s1], ["score", "t2", s2], ["score", "t3", s3], ["score", "t4", s4]])
    k, _ = report(fk)
    st_, fc = _flags(k, "STALE_TARGET"), _flags(k, "FORKED_CURRENT")
    checks.append(("a correction of an already-superseded seq: STALE_TARGET at 4 (misses 2, 3), FORKED_CURRENT 3/4, "
                   "no other flag, exit 1", [(f["seq"], f["missed"]) for f in st_] == [(4, [2, 3])]
                   and len(k["flags"]) == 2
                   and [(f["seq"], f["rivals"]) for f in fc] == [(4, [3])]
                   and k["subjects"]["score | H-TREND-1R"]["current"] == [3, 4] and _quiet_main([str(fk)]) == 1))
    dk, _ = draft(fk, 1)
    checks.append(("--draft 1 on the forked line names every CURRENT entry ([1, 3, 4])",
                   dk["body"]["corrects_seq"] == [1, 3, 4]))
    # an unlinked re-score with new numbers, appended after the real line
    rows = json.loads(json.dumps(FIXTURE["hypotheses"]))
    rows.append(["score", "2026-11-07T14:00:00Z", dict(H[4][2], book_sharpe_annual=0.51)])
    ur = tmp / "rescore.chain.jsonl"
    _write_chain(ur, rows)
    m_, _ = report(ur)
    checks.append(("an unlinked re-score (no corrects_seq, new Sharpe): FORKED_CURRENT at 8 against CURRENT 6",
                   [(f["seq"], f["rivals"]) for f in _flags(m_, "FORKED_CURRENT")] == [(8, [6])]))
    # routine repeats in a subject that is the kind alone (an anchor, a bus EVENT, a heartbeat): no flag, exit 0
    anchor = {"chains": {"shared/cadence.chain.jsonl": {"entries": 13, "head": "fd85ab54"}}}
    event = {"payload": {"head": "fbdcb413", "kind": "gate", "problems": []}, "source": "factory",
             "topic": "factory.gate"}
    rp = tmp / "repeats.chain.jsonl"
    _write_chain(rp, [["ANCHOR", "t0", anchor], ["EVENT", "t1", event], ["EVENT", "t2", event],
                      ["ANCHOR", "t3", anchor], ["tick", "t4", {"status": "ok", "time_utc": "t4"}],
                      ["tick", "t5", {"status": "ok", "time_utc": "t5"}]])
    n_, _ = report(rp)
    checks.append(("identical ANCHOR / EVENT / tick bodies (kind-only subjects): no flag, exit 0",
                   not n_["flags"] and _quiet_main([str(rp)]) == 0))

    # weekly forward scores exactly as wild/score.py record() appends them (no corrects_seq, by design): a series
    WEEKLY = "score | H-TREND-1 | series forward_weeks"

    def wk(n, sh, p):
        t = f"2026-12-{7 * n - 7:02d}T09:00:00+00:00"            # one score per week, forward week n
        return ["score", t, {"hypothesis": "H-TREND-1", "forward_weeks": n, "scored_utc": t, "sharpe_annual": sh,
                             "p_one_sided": p, "sprt": {"llr": 0.1, "state": "continue"},
                             "sealed_52_week_test": f"NOT DUE ({52 - n} weeks to go)"}]
    rows = json.loads(json.dumps(FIXTURE["hypotheses"])) + [wk(2, 0.8, 0.3), wk(3, 0.5, 0.35), wk(4, 0.9, 0.25)]
    ws = tmp / "weekly.chain.jsonl"
    _write_chain(ws, rows)
    w_, _ = report(ws)
    wsub = w_["subjects"].get(WEEKLY, {})
    checks.append(("weekly scores (forward_weeks 2, 3, 4; score.py's shape): a series, CURRENT 10, earlier points 8 "
                   "and 9, no FORKED_CURRENT, flags unchanged",
                   wsub.get("current") == [10] and [s for s, _l, _f in wsub.get("series", [])] == [8, 9]
                   and {(f["flag"], f["seq"]) for f in w_["flags"]} == base))
    rows[-1] = wk(3, 0.9, 0.25)                        # the same week scored twice, with another Sharpe: not a series
    ws2 = tmp / "weekly_twice.chain.jsonl"
    _write_chain(ws2, rows)
    w2, _ = report(ws2)
    checks.append(("the same forward week scored twice with a new Sharpe: FORKED_CURRENT at 10 against 9",
                   [(f["seq"], f["rivals"]) for f in _flags(w2, "FORKED_CURRENT")] == [(10, [9])]))
    # a linked correction of an EARLIER point of the series (week 2 corrected after week 3 was scored): the corrected
    # week-2 point is still an earlier point, not a rival of week 3
    rows = json.loads(json.dumps(FIXTURE["hypotheses"])) + [wk(2, 0.8, 0.3), wk(3, 0.5, 0.35)]
    fix2 = dict(wk(2, 0.45, 0.3)[2], corrects_seq=8, corrects="chain seq 8: a test correction of forward week 2",
                kind_of_entry="correction of seq 8 (a new entry; it stays as written)", why="selftest")
    rows.append(["score", "2026-12-20T09:00:00+00:00", fix2])
    wc = tmp / "weekly_fix_earlier.chain.jsonl"
    _write_chain(wc, rows)
    wc_, _ = report(wc)
    wcs = wc_["subjects"].get(WEEKLY, {})
    checks.append(("a linked correction of an earlier week (seq 10 corrects week 2, seq 9 is week 3): CURRENT 9, "
                   "seq 10 an earlier point, no FORKED_CURRENT, flags unchanged",
                   wcs.get("current") == [9] and [s for s, _l, _f in wcs.get("series", [])] == [10]
                   and _reach(10, wc_["links"]) == {8} and {(f["flag"], f["seq"]) for f in wc_["flags"]} == base))
    # forward_weeks stored as digit strings '9' then '10': compared as numbers, not lexically
    rows = json.loads(json.dumps(FIXTURE["hypotheses"])) + [wk(9, 0.5, 0.3), wk(10, 0.6, 0.3)]
    rows[-2][2]["forward_weeks"], rows[-1][2]["forward_weeks"] = "9", "10"
    wd = tmp / "weekly_digits.chain.jsonl"
    _write_chain(wd, rows)
    wd_, _ = report(wd)
    checks.append(("forward_weeks '9' then '10' (digit strings) rise numerically: CURRENT 9, earlier point 8, flags "
                   "unchanged", wd_["subjects"].get(WEEKLY, {}).get("current") == [9]
                   and {(f["flag"], f["seq"]) for f in wd_["flags"]} == base))
    # a weekly forward score of H-TREND-1R (score.py scores every hypothesis) is another measurement than seq 6's
    # one-off book score: separate subjects, each with one CURRENT entry
    rows = json.loads(json.dumps(FIXTURE["hypotheses"])) + [wk(3, 1.1, 0.3)]
    rows[-1][2]["hypothesis"] = "H-TREND-1R"
    fr = tmp / "forward_1r.chain.jsonl"
    _write_chain(fr, rows)
    fr_, _ = report(fr)
    checks.append(("a weekly forward score of H-TREND-1R is its own subject: book score CURRENT [6], forward series "
                   "CURRENT [8], flags unchanged",
                   fr_["subjects"].get("score | H-TREND-1R", {}).get("current") == [6]
                   and fr_["subjects"].get("score | H-TREND-1R | series forward_weeks", {}).get("current") == [8]
                   and {(f["flag"], f["seq"]) for f in fr_["flags"]} == base))
    # --draft 1 on the real line: seq 1's power was corrected by seq 3 (text only) and its why by seq 7. The draft
    # must name them, print no corrected figure of seq 1 for reference, and, filled in and appended, add no flag
    d1, _ = draft(hyp, 1)
    refj = json.dumps(d1["ref"], ensure_ascii=False)
    checks.append(("--draft 1 corrects [1, 3, 7] (seq 1 and its field correctors), takes seq 3's what_decides_instead "
                   "and seq 7's statement, and its reference block holds seq 3's power, not seq 1's corrected '292 "
                   "weeks' or 'made before any forward data exists', and no timestamp",
                   d1["body"]["corrects_seq"] == [1, 3, 7]
                   and {"what_decides_instead", "statement", "power"} <= set(d1["body"])
                   and "292 weeks" not in refj and "22-50%" not in refj and "made before any forward" not in refj
                   .replace("'made before any forward data exists'", "") and "72 years" in refj
                   and not set(d1["ref"]) & TIMESTAMPS and "why" not in d1["ref"]))
    rows = json.loads(json.dumps(FIXTURE["hypotheses"]))
    f1 = dict(d1["body"])
    for k, v in d1["ref"].items():
        f1[k] = next(iter(v.values())) if isinstance(v, dict) else "a corrected value"
    f1.update(corrects="chain seq 1 and seq 3 and seq 7: a test correction", why="selftest",
              made_utc="2026-11-07T15:00:00Z")
    rows.append(["amendment", "2026-11-07T15:00:00Z", f1])
    da = tmp / "drafted_amendment.chain.jsonl"
    _write_chain(da, rows)
    da_, _ = report(da)
    checks.append(("--draft 1 filled in and appended: the one CURRENT amendment, superseding 1, 3 and 7, no new flag",
                   da_["subjects"]["amendment | H-TREND-1"]["current"] == [8] and _reach(8, da_["links"]) == {1, 3, 7}
                   and {(f["flag"], f["seq"]) for f in da_["flags"]} == base and not PH_RE.search(json.dumps(f1))))
    # a compact unlinked re-score that flips the verdict, restating only 3 of seq 6's 10 content fields
    rows = json.loads(json.dumps(FIXTURE["hypotheses"]))
    rows.append(["score", "2026-11-07T12:00:00Z", {"hypothesis": "H-TREND-1R", "book_sharpe_annual": 0.71,
                                                   "p_one_sided_t": 0.04, "verdict": "PASS",
                                                   "scored_utc": "2026-11-07T12:00:00Z"}])
    fl = tmp / "flip.chain.jsonl"
    _write_chain(fl, rows)
    q_, _ = report(fl)
    fq = _flags(q_, "FORKED_CURRENT")
    checks.append(("an unlinked short re-score flipping FAIL to PASS: FORKED_CURRENT at 8 against 6 on verdict, "
                   "p_one_sided_t, book_sharpe_annual",
                   [(f["seq"], f["rivals"]) for f in fq] == [(8, [6])]
                   and set(fq[0].get("contradicts", ())) == {"verdict", "p_one_sided_t", "book_sharpe_annual"}))
    # a contradicting re-score of an EARLIER week (week 3 scored again after week 4, unlinked, Sharpe 0.2 -> 0.9,
    # p 0.2 -> 0.01, verdict PASS): both week-3 entries are earlier points, and they still fork the week-3 point
    rows = json.loads(json.dumps(FIXTURE["hypotheses"])) + [wk(2, 0.1, 0.3), wk(3, 0.2, 0.2), wk(4, 0.3, 0.2)]
    re3 = wk(3, 0.9, 0.01)
    re3[2]["verdict"] = "PASS"
    rows.append(re3)
    w3 = tmp / "weekly_rescore_earlier.chain.jsonl"
    _write_chain(w3, rows)
    w3_, w3_out = report(w3)
    w3s = w3_.get("subjects", {}).get(WEEKLY, {})
    checks.append(("week 3 re-scored after week 4 with a new Sharpe and p (seq 11 vs seq 9, both earlier points): "
                   "FORKED_CURRENT at 11 against 9, CURRENT stays 10, every earlier point names seq 10 as the latest",
                   [(f["seq"], f["rivals"]) for f in _flags(w3_, "FORKED_CURRENT")] == [(11, [9])]
                   and w3s.get("current") == [10] and sorted(w3s.get("series", [])) == [(8, 10, "forward_weeks"),
                                                                                       (9, 10, "forward_weeks"),
                                                                                       (11, 10, "forward_weeks")]
                   and not any("rises to seq 11" in ln for ln in w3_out)))
    rows2 = json.loads(json.dumps(FIXTURE["hypotheses"])) + [wk(2, 0.1, 0.3), wk(3, 0.2, 0.2), wk(2, 0.5, 0.01)]
    w2e = tmp / "weekly_rescore_week2.chain.jsonl"
    _write_chain(w2e, rows2)
    w2e_, _ = report(w2e)
    checks.append(("week 2 re-scored after week 3 (Sharpe 0.1 -> 0.5, p 0.01): FORKED_CURRENT at 10 against 8, "
                   "CURRENT 9", [(f["seq"], f["rivals"]) for f in _flags(w2e_, "FORKED_CURRENT")] == [(10, [8])]
                   and w2e_.get("subjects", {}).get(WEEKLY, {}).get("current") == [9]))
    d9, _ = draft(w3, 9)
    checks.append(("--draft 9 on the forked week-3 point names its rival: corrects_seq [9, 11]",
                   d9 is not None and d9["body"]["corrects_seq"] == [9, 11]))
    if d9 is not None:
        f9 = dict(d9["body"])
        for k in list(f9):
            if PH_RE.search(_text(f9[k])):
                f9[k] = 0.25 if k in ("sharpe_annual", "p_one_sided") else "selftest value"
        f9.update(forward_weeks=3, corrects="chain seq 9 and seq 11: a test correction", why="selftest",
                  scored_utc="2026-12-30T09:00:00+00:00")
        w3f = tmp / "weekly_rescore_fixed.chain.jsonl"
        _write_chain(w3f, rows + [["score", "2026-12-30T09:00:00+00:00", f9]])
        w3f_, _ = report(w3f)
        checks.append(("that draft filled in and appended: no FORKED_CURRENT, CURRENT 10, seq 12 an earlier point "
                       "superseding 9 and 11, flags unchanged",
                       w3f_["subjects"].get(WEEKLY, {}).get("current") == [10] and _reach(12, w3f_["links"]) == {9, 11}
                       and {(f["flag"], f["seq"]) for f in w3f_["flags"]} == base))
    else:
        checks.append(("that draft filled in and appended: no FORKED_CURRENT (no draft to fill)", False))
    # the duplicated forward plan, then a whole correction of seq 0: the duplicate line must point at CURRENT seq 2,
    # never tell the reader to quote the superseded seq 0
    fprows = json.loads(json.dumps(FIXTURE["forward_plans"]))
    fx0 = dict(fprows[0][2], corrects_seq=0, corrects="chain seq 0: a test correction", why="selftest",
               kind_of_entry="correction of seq 0 (a new entry; it stays as written)")
    fprows.append([fprows[0][0], "2026-11-07T12:02:00+00:00", fx0])
    fpc = tmp / "fp_corrected.chain.jsonl"
    _write_chain(fpc, fprows)
    fpc_, fpc_out = report(fpc)
    dl = [ln for ln in fpc_out if ln.lstrip().startswith("duplicate seq 1")]
    checks.append(("forward plan seq 1 duplicates seq 0, then seq 2 corrects seq 0: the duplicate line says quote "
                   "CURRENT seq 2, not seq 0", len(dl) == 1 and "quote CURRENT seq 2" in dl[0]
                   and "quote seq 0" not in dl[0]))
    # corrects_seq as a list of digit strings
    rows = json.loads(json.dumps(FIXTURE["hypotheses"]))
    rows.append(["score", "2026-11-07T12:00:00Z", dict(seq6, corrects_seq=["4", "5", "6"], book_sharpe_annual=0.47,
                                                       scored_utc="2026-11-07T12:00:00Z")])
    sl = tmp / "strlist.chain.jsonl"
    _write_chain(sl, rows)
    u_, _ = report(sl)
    checks.append(("corrects_seq ['4', '5', '6'] links like [4, 5, 6]: CURRENT 8 superseding 6, 5, 4, flags unchanged",
                   u_["subjects"]["score | H-TREND-1R"]["current"] == [8] and _reach(8, u_["links"]) == {4, 5, 6}
                   and {(f["flag"], f["seq"]) for f in u_["flags"]} == base))
    # PROSE_DISAGREES: a seq named only as context (another subject) is not a disagreement; an uncovered seq of the
    # same subject still is
    hx = ["hypothesis", "2026-11-07T13:00:00+00:00", {"statement": "H-X: trend works", "universe": ["A", "B"]}]
    sx = {"hypothesis": "H-X", "p": 0.04, "sharpe": 0.5, "verdict": "PASS", "weeks": 100}
    cx = dict(sx, p=0.09, sharpe=0.3, verdict="FAIL", corrects_seq=[1], kind_of_entry="correction of seq 1",
              corrects="seq 1 scored a market that seq 0's universe does not hold")
    q1 = tmp / "prose_context.chain.jsonl"
    _write_chain(q1, [hx, ["score", "t1", sx], ["score", "t2", cx]])
    q1_, _ = report(q1)
    checks.append(("a linked correction whose prose names another subject's seq as context ('seq 0's universe'): "
                   "no PROSE_DISAGREES, CURRENT 2, exit 0",
                   not q1_["flags"] and q1_["subjects"]["score | H-X"]["current"] == [2] and _quiet_main([str(q1)]) == 0))
    rows = json.loads(json.dumps(FIXTURE["hypotheses"]))
    rows.append(["score", "2026-11-07T13:00:00Z", dict(seq6, corrects_seq=[6], book_sharpe_annual=0.45,
                                                       corrects="chain seq 6: it counted one market that the "
                                                                "hypothesis at seq 2 excluded",
                                                       kind_of_entry="correction of seq 6 (a new entry)")])
    p1 = tmp / "prose_context_real.chain.jsonl"
    _write_chain(p1, rows)
    p1_, _ = report(p1)
    checks.append(("a correction of seq 6 naming 'the hypothesis at seq 2': CURRENT 8, flags unchanged",
                   p1_["subjects"]["score | H-TREND-1R"]["current"] == [8]
                   and {(f["flag"], f["seq"]) for f in p1_["flags"]} == base))
    q2 = tmp / "prose_disagrees.chain.jsonl"
    _write_chain(q2, [["score", "t0", sx], ["score", "t1", dict(sx, sharpe=0.7)],
                      ["score", "t2", dict(cx, corrects="chain seq 0 and seq 1: both scored a wrong market")]])
    q2_, _ = report(q2)
    checks.append(("a correction naming [1] whose prose also names same-subject seq 0 (unlinked, not reached): "
                   "PROSE_DISAGREES at 2 still", [f["seq"] for f in _flags(q2_, "PROSE_DISAGREES")] == [2]))
    # --draft on an unlinked duplicate copy names the original too; filled in from its own reference values and
    # appended, it leaves one CURRENT plan and no fork
    fpb = {(f["flag"], f["seq"]) for f in b["flags"]}
    dfp, _ = draft(fp, 1)
    dfp0, _ = draft(fp, 0)
    checks.append(("--draft 1 on the duplicated forward plan names both copies: corrects_seq [0, 1] (and --draft 0 "
                   "too)", dfp["body"]["corrects_seq"] == [0, 1] and dfp0["body"]["corrects_seq"] == [0, 1]))
    ffp = dict(dfp["body"])
    for k_, v_ in dfp["ref"].items():
        ffp[k_] = next(iter(v_.values())) if isinstance(v_, dict) else "a corrected value"
    ffp.update(corrects="chain seq 0 and seq 1: a test correction", why="selftest", made_utc="2026-11-07T14:00:00Z")
    fprows = json.loads(json.dumps(FIXTURE["forward_plans"])) + [["forward_plan", "2026-11-07T14:00:00Z", ffp]]
    fpf = tmp / "fp_drafted.chain.jsonl"
    _write_chain(fpf, fprows)
    fpf_, fpf_out = report(fpf)
    fsub = next(iter(fpf_["subjects"].values()))
    checks.append(("that draft filled in and appended: CURRENT 2 superseding 0 and 1, no FORKED_CURRENT, flags "
                   "unchanged, the duplicate line says quote CURRENT seq 2",
                   fsub["current"] == [2] and _reach(2, fpf_["links"]) == {0, 1} and not PH_RE.search(json.dumps(ffp))
                   and {(f["flag"], f["seq"]) for f in fpf_["flags"]} == fpb
                   and any("quote CURRENT seq 2" in ln for ln in fpf_out if "duplicate seq 1" in ln)))
    # a correction naming the copy alone (the fork the old draft led to): the duplicate line must not say 'quote seq 0'
    fprows[-1] = ["forward_plan", "2026-11-07T14:00:00Z", dict(ffp, corrects_seq=1)]
    fpk = tmp / "fp_copy_only.chain.jsonl"
    _write_chain(fpk, fprows)
    fpk_, fpk_out = report(fpk)
    dl = [ln for ln in fpk_out if "duplicate seq 1" in ln]
    checks.append(("a correction of the copy alone: FORKED_CURRENT at 2 against 0, and the duplicate line says seq 0 "
                   "is FORKED, not 'quote seq 0'",
                   [(f["seq"], f["rivals"]) for f in _flags(fpk_, "FORKED_CURRENT")] == [(2, [0])]
                   and len(dl) == 1 and "quote seq 0" not in dl[0] and "FORKED" in dl[0]))
    # a linked correction of a weekly point that does not restate forward_weeks stays that point of the series
    rows = json.loads(json.dumps(FIXTURE["hypotheses"])) + [wk(2, 0.2, 0.3), wk(3, 0.3, 0.3)]
    for rw in rows[-2:]:
        rw[2]["hypothesis"] = "H-TREND-1R"
        del rw[2]["sprt"]                               # 4 content fields: restating 2 supersedes the point whole
    fx3 = {"hypothesis": "H-TREND-1R", "corrects_seq": 9, "kind_of_entry": "correction of seq 9", "sharpe_annual": 0.35,
           "p_one_sided": 0.2}
    rows.append(["score", "2026-12-20T09:00:00+00:00", fx3])
    p6 = tmp / "weekly_fix_drops_week.chain.jsonl"
    _write_chain(p6, rows)
    p6_, _ = report(p6)
    p6s = p6_["subjects"].get("score | H-TREND-1R | series forward_weeks", {})
    d9b, _ = draft(p6, 9)
    checks.append(("a whole correction of week 3 without forward_weeks: series CURRENT 10 (week 3), seq 8 an earlier "
                   "point, book score keeps CURRENT [6], flags unchanged, and --draft 9 restates forward_weeks",
                   p6s.get("current") == [10] and [s for s, _l, _f in p6s.get("series", [])] == [8]
                   and p6_["subjects"]["score | H-TREND-1R"]["current"] == [6]
                   and {(f["flag"], f["seq"]) for f in p6_["flags"]} == base
                   and d9b is not None and "forward_weeks" in d9b["body"]))
    rows = json.loads(json.dumps(FIXTURE["hypotheses"])) + [wk(2, 0.2, 0.3), wk(3, 0.3, 0.3)]
    for rw in rows[-2:]:
        rw[2]["hypothesis"] = "H-TREND-1R"
    rows.append(["score", "2026-12-20T09:00:00+00:00", fx3])
    p6b = tmp / "weekly_fieldfix_drops_week.chain.jsonl"
    _write_chain(p6b, rows)
    p6b_, _ = report(p6b)
    p6bs = p6b_["subjects"].get("score | H-TREND-1R | series forward_weeks", {})
    checks.append(("a field correction of week 3 (sharpe, p) without forward_weeks: it joins the week-3 point (series "
                   "CURRENT [9, 10], seq 9 kept for sprt), book score keeps CURRENT [6], flags unchanged",
                   p6bs.get("current") == [9, 10] and [s for s, _l, _f in p6bs.get("series", [])] == [8]
                   and sorted(p6b_["field_by"].get(9, {})) == ["p_one_sided", "sharpe_annual"]
                   and p6b_["subjects"]["score | H-TREND-1R"]["current"] == [6]
                   and {(f["flag"], f["seq"]) for f in p6b_["flags"]} == base))
    checks.append(("a directory given as a chain: UNREADABLE 'a directory', exit 2",
                   _quiet_main([str(tmp)]) == 2 and "directory" in _capture_main([str(tmp)])))
    # the real files, read-only
    real =Path(__file__).resolve().parents[2] / "wild" / "runs" / "2026-11-07"
    mod = _tv_core_chain()
    for name, n in (("hypotheses", 8), ("forward_plans", 2)):
        p = real / f"{name}.chain.jsonl"
        if not p.exists() or mod is None:
            skipped.append(f"real {name}: {'the chain' if not p.exists() else 'tv_core'} is absent on this machine")
            continue
        before = (p.stat().st_mtime_ns, hashlib.sha256(p.read_bytes()).hexdigest())
        r, _ = report(p)
        theirs = mod.read_verified(p)
        same = (r["status"] == "VERIFIED" and len(r["verify"]["entries"]) == len(theirs) == n
                and r["verify"]["head"] == theirs[-1]["hash"]
                and before == (p.stat().st_mtime_ns, hashlib.sha256(p.read_bytes()).hexdigest()))
        if name == "hypotheses":
            same = same and r["subjects"]["score | H-TREND-1R"]["current"] == [6] and \
                [(f["flag"], f.get("guess")) for f in r["flags"]] == [("TEXT_ONLY_CORRECTION", 1)]
        else:
            same = same and [(f["flag"], f["seq"]) for f in r["flags"]] == [("DUPLICATE_UNLINKED", 1)]
        checks.append((f"real {name}: {n} verified = read_verified, file untouched, same findings", same))
    ok = 0
    for label, passed in checks:
        ok += bool(passed)
        print(f"  {'ok  ' if passed else 'FAIL'} {label}")
    for label in skipped:
        print(f"  SKIP {label} (not counted as a pass)")
    print(f"selftest {ok}/{len(checks)}" + (f" ({len(skipped)} SKIP)" if skipped else ""))
    return 0 if ok == len(checks) else 1


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("chains", nargs="*", type=Path)
    ap.add_argument("--key", help="comma-separated body fields that name a subject (default: hypothesis, amends, "
                    "statement ID, template+params); 'kind' alone groups by kind only")
    ap.add_argument("--series", help="comma-separated body fields whose rising value makes a later unlinked entry the "
                    f"next point of a series, not a fork (default: {', '.join(SERIES)}); '' for none")
    ap.add_argument("--draft", type=int, metavar="SEQ", help="print a correction body for SEQ (never writes)")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--selftest", action="store_true")
    ns = ap.parse_args(argv)
    if ns.selftest:
        return _selftest()
    if not ns.chains:
        ap.error("give at least one chain file, or --selftest")
    key = [k.strip() for k in ns.key.split(",") if k.strip()] if ns.key else None
    series = SERIES if ns.series is None else tuple(k.strip() for k in ns.series.split(",") if k.strip())
    worst = 0
    for p in ns.chains:
        if not p.is_file():
            print(f"== {p}\n  UNREADABLE: " + ("a directory, not a chain file" if p.is_dir() else
                                                "not a regular file" if p.exists() else "no such file"))
            worst = 2
            continue
        try:
            p.read_bytes().decode("utf-8")
        except (OSError, UnicodeDecodeError) as exc:
            print(f"== {p}\n  UNREADABLE: {exc}")
            worst = 2
            continue
        if ns.draft is not None:
            d, lines = draft(p, ns.draft, key, series)
            print("\n".join(lines))
            worst = max(worst, 0 if d else 2)
            continue
        a, lines = report(p, key, series)
        if ns.json:
            print(json.dumps({"chain": str(p), "status": a["status"], "cross_check": a["cross_check"],
                              "flags": a["flags"], "subjects": {k: {kk: vv for kk, vv in v.items()}
                                                                for k, v in a["subjects"].items()}},
                             default=str, indent=1))
        else:
            print("\n".join(lines))
        names = {f["flag"] for f in a["flags"]}
        worst = max(worst, 2 if names & SEVERE else 1 if names else 0)
    return worst


if __name__ == "__main__":
    sys.exit(main())
