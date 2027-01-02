"""deck verify: triangulation. Each fact Deck keeps is checked against another source that was written independently,
and every disagreement is shown with both sides. Run by Max (or a string); it never runs on a hook, so it costs a
session nothing.

    deck verify [--json]      exit 0 when every check agrees, 1 when one disagrees

Checks (docs/IDEAS.md, V-numbers):
  sessions  V9   a session the state calls working vs what the live link saw (ended, gone, archived)
  claims    V10  each repo's slot holder in the live link vs the newest git claim (config lock_remote)
  paths     V11  a task's --paths vs the files its sessions edited (workset)
  handoff   V4   files a handoff names vs the files its task's sessions edited
  done      V1   a done task vs its traces: an episode note, or files edited by its sessions
  notes     V17  a note about files vs git: a file changed after the note was written
  twins     V30  two open tasks that say the same thing (their words), so work is not done twice
  config    V12  DECK_HOME/config.json vs the amendments log: a key changed by hand, outside Deck's record
  overlap   V31  two working sessions editing the same files of one repo at once (workset)
  saved     V16  output Deck says it cut (effects.jsonl) vs the session's own logged usage: the turn after a cut
                 should grow by the kept part, not by the whole output; a cut the usage does not show is flagged
A source that is not there (live link down, no workset yet) is "unknown", never a disagreement.
"""
import os

from deck.base import core, store
from deck.remember import memory, repos, workset


def _edited(sids: list) -> set:
    return {p for sid in sids for _, kind, p, _ in workset.rows_of(sid) if kind == "e"}


def _on(s: dict, tid: str) -> list:
    return [k for k, v in s["sessions"].items() if v.get("task") == tid]


def _live() -> dict | None:
    try:
        from deck.sessions import live
        return live.call("state", wait_ms=800).get("state")
    except (OSError, ValueError):
        return None


def check_sessions(s: dict, st: dict | None) -> list:
    if st is None:
        return [{"check": "sessions", "agree": None, "claim": "live link down: sessions not checked"}]
    out = []
    seen = st.get("sessions") or {}
    for sid, se in s["sessions"].items():
        if se.get("status") != "working" or sid not in seen:
            continue
        lv = seen[sid].get("state") or "live"
        if lv in ("ended", "gone", "archived", "retired"):
            out.append({"check": "sessions", "agree": False, "claim": f"{sid[:8]} working",
                        "state": "working", "live": lv, "do": f"deck hold {sid[:8]} or deck forget {sid[:8]}"})
    return out


def check_claims(st: dict | None) -> list:
    remote = store.config().get("lock_remote")
    if not remote or st is None:
        return []
    from deck.sessions import claims
    out = []
    for key, sl in (st.get("lanes") or {}).items():
        if not sl.get("sid"):
            continue
        try:
            got = claims.who(key, str(remote))
        except Exception:  # noqa: BLE001 expected: no network is unknown, not a disagreement
            continue
        if got.get("sid") != sl["sid"]:
            out.append({"check": "claims", "agree": False, "claim": f"{os.path.basename(key)} slot",
                        "live": sl["sid"][:8], "git": (got.get("sid") or "free")[:8],
                        "do": "the holder's next write claims again; deck lock who to look"})
    return out


def check_paths(s: dict) -> list:
    out = []
    for t in s["tasks"]:
        if not t.get("paths") or t["status"] == "done":
            continue
        off = sorted(p for p in _edited(_on(s, t["id"])) if not core.in_scope(t, p))
        if off:
            out.append({"check": "paths", "agree": False, "claim": f"{t['id']} only {', '.join(t['paths'])}",
                        "edited": off[:5], "do": f"widen the paths or look at the edits ({t['id']})"})
    return out


def check_handoffs(s: dict) -> list:
    out = []
    for t in s["tasks"]:
        h = t.get("handoff") or {}
        named = {os.path.basename(x) for x in memory.PATHISH.findall(h.get("text") or "") if "." in os.path.basename(x)}
        sids = _on(s, t["id"])
        if not named or not sids or t["status"] == "done":
            continue
        edited = {os.path.basename(p) for p in _edited(sids)}
        if not edited:
            continue  # no workset for these sessions: unknown
        missing = sorted(named - edited)
        if missing:
            out.append({"check": "handoff", "agree": False, "claim": f"{t['id']} handoff names {', '.join(missing)}",
                        "edited": sorted(edited)[:5], "do": "the handoff names files its sessions never edited"})
    return out


def check_done(s: dict) -> list:
    out = []
    for t in s["tasks"]:
        if t["status"] != "done" or not t.get("steps"):
            continue
        episode = f"episode-{t['id']}" in s["notes"]
        edited = _edited(_on(s, t["id"]))
        if not episode and not edited:
            out.append({"check": "done", "agree": False, "claim": f"{t['id']} done",
                        "episode": False, "edited": 0, "do": f"no trace of the work: look before trusting {t['id']}"})
    return out


def check_notes(s: dict) -> list:
    out = []
    where = repos.all_repos()
    for k in memory.live_keys(s):
        n = s["notes"][k]
        root = where.get(n.get("repo") or "")
        if not root or not n.get("files"):
            continue
        f = memory.stale(n, root)
        if f:
            out.append({"check": "notes", "agree": False, "claim": f"note {k}", "git": f"{f} changed since",
                        "do": f"deck get {k}, then rewrite or deck memory archive {k}"})
    return out


def check_twins(s: dict, at: float = 0.6) -> list:
    from deck.handoff import library
    open_ = [t for t in s["tasks"] if t["status"] != "done"]
    out = []
    for i, a in enumerate(open_):
        wa = library.words(a["title"])
        for b in open_[i + 1:]:
            wb = library.words(b["title"])
            if len(wa) >= 2 and len(wb) >= 2 and memory._jaccard(wa, wb) >= at:
                out.append({"check": "twins", "agree": False, "claim": f"{a['id']} and {b['id']} are two tasks",
                            "words": f"{a['title']!r} ~ {b['title']!r}", "do": "deck park or merge one of them"})
    return out


def check_overlap(s: dict, hours: float = 2) -> list:
    import time
    since = time.time() - hours * 3600
    edits = {}
    for sid, se in s["sessions"].items():
        if se.get("status") == "working":
            edits[sid] = {p for t, kind, p, _ in workset.rows_of(sid) if kind == "e" and t >= since}
    out = []
    sids = sorted(edits)
    for i, a in enumerate(sids):
        for b in sids[i + 1:]:
            both = sorted(edits[a] & edits[b])
            if both:
                out.append({"check": "overlap", "agree": False, "claim": f"{a[:8]} and {b[:8]} both edit",
                            "files": both[:5], "do": "one of them holds or yields (deck hold SID)"})
    return out


def check_config() -> list:
    import json
    last = {}
    try:
        with open(store.path("amendments.jsonl"), encoding="utf-8") as f:
            for ln in f:
                try:
                    r = json.loads(ln)
                    last[r["key"]] = r.get("new")
                except (ValueError, KeyError):
                    continue
    except OSError:
        return []
    cfg = store.config()
    return [{"check": "config", "agree": False, "claim": f"config {k}", "file": cfg.get(k), "log": v,
             "do": "changed by hand: fine if it was you; else look who wrote it"}
            for k, v in sorted(last.items()) if cfg.get(k) != v]


SMALL_CUT = 500    # tokens: a smaller cut is lost in the noise of a turn's own output and overhead
LANDED_BELOW = 0.8  # the next turn grew by less than this share of the cut: the cut reached the model


def _transcripts(root: str = "") -> dict:
    """Session id -> transcript path (Claude Code names each transcript SID.jsonl)."""
    from deck.lace import census
    out = {}
    for d, _, names in os.walk(root or census.default_dir()):
        for n in names:
            if n.endswith(".jsonl"):
                out.setdefault(n[:-6], os.path.join(d, n))
    return out


def saved_session(effect_rows: list, transcript: str) -> dict:
    """One session's cuts against its logged usage. Each cut that rode on a tool call is judged on the turn after it:
    that turn's context (input + cache read + cache write, the API's own count) minus the calling turn's is what the
    tool result and the turn's output added. Had the cut not reached the model, that growth would be at least the cut."""
    from deck import carried
    from deck.lace import census
    d = carried.direct_file(effect_rows, transcript)
    cpt = d["chars_per_token"] or 4.0
    recs = carried.records(transcript)
    turns = [t for t in census.turns_of(recs) if t["usage"]]
    ctx = [census._ctx(t["usage"]) for t in turns]
    at = {c["id"]: i for i, t in enumerate(turns) for c in t["calls"] if c["id"]}
    from deck import effects
    shown = {}
    for m in recs:
        content = (m.get("message") or {}).get("content") if isinstance(m.get("message"), dict) else None
        for b in content if isinstance(content, list) else []:
            if isinstance(b, dict) and b.get("type") == "tool_result":
                shown[str(b.get("tool_use_id") or "")] = len(effects.text_of(b.get("content")))
    cuts = [r for r in effect_rows if int(r.get("cut") or 0) > 0]
    judged, missed, small, unplaced = 0, [], 0, 0
    for r in cuts:
        k = at.get(r.get("tool") or "")
        if k is None or k + 1 >= len(turns):
            unplaced += 1
            continue
        cut_t = int(r["cut"]) / cpt
        grew = ctx[k + 1] - ctx[k]
        if cut_t < SMALL_CUT or grew < 0:  # a small cut, or the context was compacted between the turns
            small += 1
            continue
        judged += 1
        if grew >= LANDED_BELOW * cut_t:
            missed.append({"tool": r["tool"], "cut_tokens": round(cut_t), "next_turn_grew": grew,
                           "transcript_chars": shown.get(r["tool"])})
    return {"cuts": len(cuts), "judged": judged, "landed": judged - len(missed), "missed": missed,
            "small": small, "unplaced": unplaced, "self_count": sum(int(r["cut"]) for r in cuts) // 4,
            "reread_saved": d["tokens_cut"], "chars_per_token": d["chars_per_token"], "ratio_from": d["ratio_from"]}


def check_saved(days: float = 14, root: str = "") -> list:
    """V16: per session with cuts in the last `days`, Deck's claim (characters cut, as `deck saved` counts them) vs
    the session's logged usage. No transcript on this machine: unknown, never a disagreement."""
    from deck import effects
    since = __import__("time").time() - days * 86400
    by = {}
    for r in effects.rows():
        if int(r.get("cut") or 0) > 0 and float(r.get("t") or 0) >= since and r.get("sid"):
            by.setdefault(r["sid"], []).append(r)
    if not by:
        return []
    found = _transcripts(root)
    out = []
    for sid, rows in sorted(by.items()):
        path_ = found.get(sid)
        if not path_:
            out.append({"check": "saved", "agree": None, "claim": f"{sid[:8]} cut {len(rows)} output(s)",
                        "usage": "no transcript on this machine"})
            continue
        v = saved_session(effects.rows(sid=sid), path_)
        claim = (f"{sid[:8]} cut {v['cuts']} output(s), ~{v['self_count']:,} tokens by its own count, "
                 f"~{v['reread_saved']:,} re-read tokens kept out")
        if not v["judged"]:
            out.append({"check": "saved", "agree": None, "claim": claim,
                        "usage": f"no cut large enough to see ({v['small']} small, {v['unplaced']} not matched)"})
        elif v["missed"]:
            m = v["missed"][0]
            out.append({"check": "saved", "agree": False, "claim": claim,
                        "usage": f"{len(v['missed'])} of {v['judged']} cuts not seen: the turn after one grew "
                                 f"{m['next_turn_grew']:,} tokens for a {m['cut_tokens']:,}-token cut",
                        "do": "the cut may not reach the model: check the hook's updatedToolOutput on this version"})
        else:
            out.append({"check": "saved", "agree": True, "claim": claim,
                        "usage": f"all {v['judged']} large cuts show in the next turn's size"})
    return out


def run() -> list:
    s = store.load_local()
    st = _live()
    return (check_sessions(s, st) + check_claims(st) + check_paths(s) + check_handoffs(s) + check_done(s)
            + check_notes(s) + check_twins(s) + check_overlap(s) + check_config() + check_saved())


def text(rows: list) -> str:
    bad = [r for r in rows if r["agree"] is False]
    out = [f"verify: {len(bad)} disagreement(s)" if bad else "verify: every source agrees"]
    for r in rows:
        sides = "; ".join(f"{k} {v}" for k, v in r.items() if k not in ("check", "agree", "claim", "do"))
        mark = "DISAGREE" if r["agree"] is False else "agree   " if r["agree"] else "unknown "
        out.append(f"  {mark} {r['check']:8} {r['claim']}"
                   + (f" | {sides}" if sides else "") + (f" -> {r['do']}" if r.get("do") else ""))
    return "\n".join(out)
