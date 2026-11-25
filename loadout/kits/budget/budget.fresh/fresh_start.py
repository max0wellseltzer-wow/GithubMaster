"""Stop hook: tell the owner, once, when a fresh session (with a handoff) has become cheaper than going on.

The rule is ski rental (rent or buy): every turn re-reads the whole context ("rent"); a fresh session costs one
cache write of its start ("buy"). Keep going while the extra rent paid since the start, above what a fresh
session's context would pay, is below the price of one fresh start; when it reaches it, say so. Never paying
more than twice the best choice in hindsight (the 2-competitive bound), and no threshold to guess.
Replayed on this repo's real transcripts (workshop/.../22-loadout/split.py, 2026-11-25): a 144-turn lead session
-13% (better than every fixed threshold tried), short sessions never told (0 of 6).

Env (settings): GHM_FRESH_HANDOFF tokens a handoff carries (default 3000), GHM_FRESH_REREAD tokens a fresh session
spends getting going again (default 15000). The line is a systemMessage: shown to the owner, not sent to the model
(no tokens). It never blocks and exits 0 on every path.
"""
import json
import os
import sys
from pathlib import Path

CW, CR = 1.25, 0.1                          # list price ratios to input: cache write (5 min), cache read


def contexts(transcript: Path) -> list:
    """Context size of each billed turn, deduped by message id (a streamed message repeats its usage)."""
    seen, out = set(), []
    with transcript.open(encoding="utf-8", errors="replace") as f:
        for line in f:
            if '"usage"' not in line:
                continue
            try:
                m = json.loads(line)
            except ValueError:
                continue
            msg = m.get("message") or {}
            u, mid = msg.get("usage"), msg.get("id")
            if m.get("type") != "assistant" or not u or mid in seen:
                continue
            seen.add(mid)
            out.append(u.get("input_tokens", 0) + u.get("cache_creation_input_tokens", 0) + u.get("cache_read_input_tokens", 0))
    return out


def verdict(ctx: list, handoff: int = 3000, reread: int = 15000):
    """(speak, line). Rent counts from the last big drop (a /compact or a resume that shrank the context)."""
    if len(ctx) < 2:
        return False, ""
    start = 0
    for i in range(1, len(ctx)):
        if ctx[i] < 0.7 * ctx[i - 1]:
            start = i
    prefix = ctx[0]
    fresh = prefix + handoff + reread
    buy = (CW - CR) * fresh
    rent = sum(CR * max(c - fresh, 0) for c in ctx[start:])
    if rent < buy:
        return False, ""
    now = ctx[-1]
    return True, (f"FRESH START PAYS NOW: context {now:,} tokens; a fresh session with a handoff would start near "
                  f"{fresh:,}. Every turn from here costs about {100 * (now - fresh) / max(fresh, 1):.0f}% more than "
                  f"it would there. Write the handoff, then start a new session.")


def main(told: dict, env: dict) -> str | None:
    path = Path(str(told.get("transcript_path") or ""))
    if not path.is_file():
        return None
    speak, line = verdict(contexts(path), int(env.get("GHM_FRESH_HANDOFF") or 3000), int(env.get("GHM_FRESH_REREAD") or 15000))
    if not speak:
        return None
    mark = Path(str(told.get("cwd") or ".")) / ".claude" / "fresh-start.said"
    sid = str(told.get("session_id") or path.stem)
    try:
        said = set(mark.read_text(encoding="utf-8").split()) if mark.is_file() else set()
        if sid in said:
            return None
        mark.parent.mkdir(exist_ok=True)
        with mark.open("a", encoding="utf-8") as f:
            f.write(sid + "\n")
    except OSError:
        pass
    return line


if __name__ == "__main__":
    try:
        told = json.load(sys.stdin) if not sys.stdin.isatty() else {}
        line = main(told, dict(os.environ))
        if line:
            print(json.dumps({"systemMessage": line}))
    except Exception:              # a hook that cannot judge says nothing; it never stops a reply
        pass
    sys.exit(0)
