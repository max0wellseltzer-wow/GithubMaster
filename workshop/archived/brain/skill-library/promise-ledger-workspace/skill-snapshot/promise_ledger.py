"""promise_ledger - every commitment Claude made to Max in a transcript, checked against what was later done.

    python promise_ledger.py ledger <transcript.jsonl> [--since LINE] [--all] [--sample K] [--seed S] [--json]
    python promise_ledger.py --selftest

Streams a Claude Code transcript (JSONL, one event per line) twice and never holds it in memory:
  pass 1  finds promises in ASSISTANT text blocks ("I'll ...", "I will ...", "next I ...", "once X finishes, I'll ...",
          "Next steps:" lists, and conditionals such as "say go and I'll ..."), Max's own messages, compaction summaries,
          and a document frequency per token (so each promise is keyed by its RAREST object tokens);
  pass 2  searches LATER events (tool_use inputs, tool results, later assistant text that is not itself a promise) for
          an event that carries enough of the promise's object tokens.
Verdicts: KEPT (pointer = line + snippet), NO EVIDENCE (open; age in events and compactions since), RELEASED (Max later
said stop / don't / instead on that object, or a conditional's condition never arrived). Matching is heuristic: token
overlap, not meaning. Use --sample to hand-check precision before trusting the counts.
"""
from __future__ import annotations

import json
import math
import os
import random
import re
import sys
import tempfile
from collections import Counter
from pathlib import Path

sys.dont_write_bytecode = True

APOS = "['’]"
WILL = rf"I(?:{APOS}ll| will| am going to|{APOS}m going to)"
P_COND = [re.compile(rf"\b(?:say|reply|answer|type)\s+[\"'“`]?(?P<word>[\w-]+)[\"'”`]?\s*(?:,|and|-)?\s*(?:and\s+)?{WILL}\s+(?P<obj>.+)", re.I),
          re.compile(rf"\bif you (?:want|like|say|approve|agree|'d like|would like)\b[^,.;]*,\s*{WILL}\s+(?P<obj>.+)", re.I)]
P_DEFER = re.compile(rf"\b(?:once|when|after|as soon as)\b(?P<cond>[^,.;]{{3,90}}),\s*{WILL}\s+(?P<obj>.+)", re.I)
P_NEXT = re.compile(rf"\bnext,?\s+I(?:{APOS}ll| will)?\s+(?P<obj>.+)", re.I)
P_WILL = re.compile(rf"\b{WILL}\s+(?P<obj>.+)", re.I)
P_STEPS = re.compile(r"^\W*(?:next steps?|remaining|still to do|to do next)\b[^\n]{0,40}:?\s*\**\s*$", re.I)
P_BULLET = re.compile(r"^\s*(?:[-*•]|\d+[.)])\s+(?P<obj>.+)")
AFFIRM = re.compile(r"\b(?:go|yes|yep|do it|ok|okay|sure|proceed|approved?|ship it|land it|please do)\b", re.I)
STOP_RE = re.compile(r"\b(?:stop|don'?t|do not|never mind|nevermind|cancel|skip|forget|drop|hold off|no need|instead|not now|leave it|scrap)\b", re.I)
COMPACT_MARK = "being continued from a previous conversation"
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
CLAUSE_CUT = re.compile(r"\s(?:because|so that|so|rather than|since|which|while|as soon as)\s|\s[—–]\s|\s-\s|\(", re.I)
STANDING = re.compile(r"^\W*(?:keep|continue|always|never|stay|remain|not|no longer)\b", re.I)  # a policy, not a checkable promise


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
    promise_text | tool_use | tool_result | max | compact. Malformed lines are counted, never fatal."""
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
                if t and not t.startswith(("<command-", "<local-command", "<task-notification")):
                    yield ln, "max", t[:8000], None
                continue
            if isinstance(c, list):
                for b in c:
                    if not isinstance(b, dict):
                        continue
                    if b.get("type") == "text":
                        yield ln, "text", b.get("text", ""), None
                    elif b.get("type") == "tool_use":
                        yield ln, "tool_use", json.dumps(b.get("input", {}), ensure_ascii=False)[:20000], b.get("name")


def _sentences(text: str):
    """Yield (sentence, in_steps_list) outside fenced code."""
    in_code, in_steps = False, False
    for line in text.splitlines():
        if line.strip().startswith("```"):
            in_code = not in_code
            continue
        if in_code:
            continue
        if P_STEPS.match(line.strip()):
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
    """Return [{kind, obj, word?}] for one assistant text block."""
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
                out.append({"kind": "next" if m.re is P_NEXT else "will", "obj": m.group("obj")})
    return out


def _stem(t: str) -> str:
    for suf in ("ing", "ed", "es", "s"):
        if t.endswith(suf) and len(t) - len(suf) >= 4:
            return t[: -len(suf)]
    return t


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


def _snip(s: str, n: int = 90) -> str:
    s = " ".join(s.split())
    return s if len(s) <= n else s[: n - 3] + "..."


def ledger(path, since: int = 0, cap: int = 6, df_ceiling: float = 0.03, share: float = 0.5, window: int = 300) -> dict:
    path = Path(path)
    if not path.is_file():
        raise FileNotFoundError(f"no transcript at {path}")
    # pass 1 -----------------------------------------------------------------
    df, n_ev, promises, maxes, compacts, bad = Counter(), 0, [], [], [], 0
    seq_of_line = {}
    for ln, kind, text, _ in iter_events(path):
        if kind == "bad":
            bad += 1
            continue
        n_ev += 1
        seq_of_line.setdefault(ln, n_ev)
        if kind == "compact":
            compacts.append(ln)
            continue
        df.update(set(tokens(text)))
        if kind == "max":
            maxes.append((ln, text))
        elif kind == "text" and ln >= since:
            for p in find_promises(text):
                p.update(line=ln, seq=n_ev, text=_snip(p["obj"], 120))
                promises.append(p)
    ceiling = max(3, df_ceiling * n_ev)
    index = {}
    skipped = 0
    kept_list = []
    for i, p in enumerate(promises):
        core = CLAUSE_CUT.split(p["obj"])[0]  # the object, not the justification after "because / so / rather than"
        toks = [t for t in tokens(core) if df[t] <= ceiling]
        toks = sorted(toks, key=lambda t: (df[t], -len(t)))[:cap]
        p["tokens"] = toks
        p["w"] = {t: math.log((n_ev + 1) / (df[t] + 1)) for t in toks}  # idf: a rare token is worth more
        p["need_w"] = share * sum(p["w"].values())
        p["need"] = min(len(toks), max(2, math.ceil(0.5 * len(toks))))
        if len(toks) < 2 or STANDING.match(p["obj"]):  # "touch:", "keep preferring X": not checkable
            skipped += 1
            continue
            skipped += 1
            continue
        kept_list.append(i)
        for t in toks:
            index.setdefault(t, []).append(i)
    # conditions + releases from Max's messages (small list, held in memory)
    for i in kept_list:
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
        p["release"] = None
        for ln, t in later:
            low = t.lower()
            # Max names the object by its key word: the promise's rarest token, or most of its tokens
            keys = [tk for tk in p["tokens"] if re.search(r"[_\d]", tk)] or p["tokens"][:1]  # identifiers first
            if STOP_RE.search(t) and (any(k in low for k in keys) or sum(1 for tk in p["tokens"] if tk in low) >= p["need"]):
                p["release"] = (ln, _snip(t))
                break
    # pass 2 -----------------------------------------------------------------
    open_ids, seq = set(kept_list), 0
    for ln, kind, text, _ in iter_events(path):
        if kind != "bad":
            seq += 1
        if not open_ids or kind in ("bad", "compact", "max"):
            continue
        if kind == "text" and find_promises(text):
            continue  # a re-promise is not fulfilment
        hits, wsum = Counter(), Counter()
        for t in set(tokens(text)):
            for i in index.get(t, ()):
                if i in open_ids:
                    hits[i] += 1
                    wsum[i] += promises[i]["w"][t]
        for i, h in hits.items():
            p = promises[i]
            # near the promise half its weight is enough; far away a coincidence is likelier, so ask for 80%
            far = seq - p["seq"] > window
            if ln > p["after"] and h >= 2 and wsum[i] >= (p["need_w"] * 1.6 if far else p["need_w"]):
                p["evidence"] = (ln, kind, _snip(text))
                open_ids.discard(i)
    # verdicts ---------------------------------------------------------------
    rows = []
    for i in kept_list:
        p = promises[i]
        ev, rel = p.get("evidence"), p.get("release")
        crossed = sum(1 for c in compacts if c > p["line"] and (not ev or c < ev[0]))
        if p["kind"] == "conditional" and not p.get("condition"):
            v, why = "RELEASED", "condition never arrived"
        elif ev and (not rel or ev[0] < rel[0]):
            v, why = "KEPT", f"line {ev[0]} {ev[1]}: {ev[2]}"
        elif rel:
            v, why = "RELEASED", f"Max line {rel[0]}: {rel[1]}"
        else:
            v, why = "NO EVIDENCE", "open"
        age = n_ev - p["seq"]
        rows.append({"line": p["line"], "kind": p["kind"], "promise": p["text"], "tokens": p["tokens"], "need": p["need"],
                     "verdict": v, "why": why, "age_events": age, "compactions_since": crossed})
    counts = Counter(r["verdict"] for r in rows)
    return {"file": str(path), "events": n_ev, "bad_lines": bad, "compactions": len(compacts), "since": since,
            "promises": len(promises), "skipped_no_object": skipped, "counts": dict(counts), "rows": rows}


def render(rep: dict, show_all=False, sample=0, seed=0) -> str:
    c = rep["counts"]
    out = [f"promise-ledger: {rep['file']}  (lines >= {rep['since']})",
           f"events {rep['events']}  compactions {rep['compactions']}  bad lines {rep['bad_lines']}  "
           f"promises {rep['promises']} (no object tokens, skipped: {rep['skipped_no_object']})",
           f"KEPT {c.get('KEPT', 0)}   NO EVIDENCE {c.get('NO EVIDENCE', 0)}   RELEASED {c.get('RELEASED', 0)}",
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
            out.append(f"  L{r['line']} {r['verdict']:11s} [{r['kind']}] {r['promise']}\n      keys {r['tokens']} need {r['need']}  -> {r['why']}")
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
    rep2 = ledger(f, since=19)
    ok["--since skips earlier promises"] = min(r["line"] for r in rep2["rows"]) >= 19
    try:
        ledger(tmp / "missing.jsonl")
        ok["missing transcript raises"] = False
    except FileNotFoundError:
        ok["missing transcript raises"] = True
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
    rep = ledger(path, since=opt("--since", 0))
    if "--json" in rest:
        print(json.dumps(rep, indent=1))
    else:
        print(render(rep, show_all="--all" in rest, sample=opt("--sample", 0), seed=opt("--seed", 0)))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
