"""cachewarm: do sessions on one repo start on a warm prompt cache? (S33, measured before anything is built)

Prompt caching writes an entry only at a cache_control breakpoint and reads back only entries earlier requests wrote
(https://platform.claude.com/docs/en/build-with-claude/prompt-caching, read 2026-12-11); the entry lives 5 minutes,
refreshed on each hit. Claude Code places the breakpoints, so a card reordered to share a prefix gets no hit of its
own: what two sessions on one repo can share is what comes before the first message (system prompt, tools,
CLAUDE.md), and only within 5 minutes of each other. This reads the transcripts and says which happens:

  warm     first turn read cache (cache_read_input_tokens > 0)
  cold     first turn read nothing although another session on the same folder started under 5 minutes before:
           their prefixes differ (a CLAUDE.md, tool or model difference), the case worth fixing
  expired  first turn read nothing, no session on the same folder in the 5 minutes before: the cache had lapsed;
           sessions started together would share it
Costs nothing: it only reads transcripts.
"""
import datetime
import os

from deck.lace import census

TTL = 300.0


def _when(recs: list, path_: str) -> float:
    for r in recs:
        ts = r.get("timestamp") if isinstance(r, dict) else None
        if isinstance(ts, str):
            try:
                return datetime.datetime.fromisoformat(ts.replace("Z", "+00:00")).timestamp()
            except ValueError:
                continue
    try:
        return os.path.getmtime(path_)
    except OSError:
        return 0.0


def _cwd(recs: list) -> str:
    return next((r["cwd"] for r in recs if isinstance(r, dict) and isinstance(r.get("cwd"), str)), "")


def _head(path_: str, limit: int = 400) -> list:
    """The transcript's records up to and including its first assistant turn with usage: a start needs no more, and a
    week of transcripts on the PC runs to gigabytes (a whole read of each ran a test past 600 s on the runner)."""
    import json
    out = []
    try:
        with open(path_, encoding="utf-8", errors="replace") as f:
            for n, ln in enumerate(f):
                if n >= limit:
                    break
                try:
                    r = json.loads(ln)
                except ValueError:
                    continue
                if not isinstance(r, dict):
                    continue
                out.append(r)
                msg = r.get("message")
                if r.get("type") == "assistant" and isinstance(msg, dict) and isinstance(msg.get("usage"), dict):
                    break
    except OSError:
        return []
    return out


def starts(paths=None, days: float = 14) -> list:
    """One row per transcript with a first model turn: folder, start time, model, first turn's cache read and write."""
    out = []
    for f in census.find(paths, days):
        recs = _head(f)
        turns = [t for t in census.turns_of(recs) if t["usage"]]
        if not turns:
            continue
        u = turns[0]["usage"]
        model = next((r["message"].get("model") for r in recs if isinstance(r.get("message"), dict)
                      and r["message"].get("model")), "")
        out.append({"file": f, "cwd": _cwd(recs), "t": _when(recs, f), "model": str(model or ""),
                    "read": u.get("cache_read_input_tokens", 0), "write": u.get("cache_creation_input_tokens", 0)})
    return sorted(out, key=lambda r: r["t"])


def judge(rows: list, ttl: float = TTL) -> list:
    """Each start marked warm, cold or expired (see the module doc); the same model counts as the same prefix only."""
    last = {}
    for r in rows:
        k = (r["cwd"], r["model"])
        prev = last.get(k)
        if r["read"] > 0:
            r["kind"] = "warm"
        elif prev is not None and r["t"] - prev < ttl:
            r["kind"] = "cold"
        else:
            r["kind"] = "expired"
        last[k] = r["t"]
    return rows


def report(paths=None, days: float = 14) -> dict:
    rows = judge(starts(paths, days))
    by = {}
    for r in rows:
        b = by.setdefault(r["cwd"] or "?", {"warm": 0, "cold": 0, "expired": 0, "cold_write": 0, "expired_write": 0})
        b[r["kind"]] += 1
        if r["kind"] != "warm":
            b[r["kind"] + "_write"] += r["write"]
    return {"starts": len(rows), "folders": by, "cold": [r for r in rows if r["kind"] == "cold"]}


def text(d: dict) -> str:
    if not d["starts"]:
        return "cachewarm: no transcripts with a model turn (looked in " + census.default_dir() + ")"
    out = [f"cachewarm: {d['starts']} session starts"]
    for cwd, b in sorted(d["folders"].items(), key=lambda kv: -sum(kv[1][k] for k in ("warm", "cold", "expired"))):
        out.append(f"  {cwd}: {b['warm']} warm, {b['cold']} cold (prefix differs, wrote {b['cold_write']:,} tokens), "
                   f"{b['expired']} expired (wrote {b['expired_write']:,})")
    if d["cold"]:
        out.append("cold starts are the ones a shared prefix would fix: compare these sessions' CLAUDE.md, tools, model:")
        out += [f"  {r['file']}" for r in d["cold"][:5]]
    else:
        out.append("no cold start: every session that could share the cache did; nothing for a shared card to win")
    return "\n".join(out)
