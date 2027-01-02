"""effects: what Deck itself put into or cut from a session's context, counted exactly where Deck does it.

Fractal-dimension task 3's best method was the exact one, read off the construction instead of measured from the
output. A bench gap between Deck and plain has an exact part too: the text Deck's hooks add (context, deny reasons,
stop reasons, start and prompt text) and the output its bank and trim cut. Every hook answer that changes the context
is noted here, once, as characters added and cut, with the tool call it rode on:

    DECK_HOME/effects.jsonl   {"t", "sid", "ev", "tool", "add", "cut"}

deck/carried.py joins those rows to the session's turns (a transcript or a `claude -p --output-format stream-json` log):
a change that entered after turn k is re-read by every later turn, so it cost (or saved) its tokens times the turns
that carried it. Characters become tokens by the ratio the same session's own logged usage gives (deck/rent.py
calibration, the known value), else / 4. What is left of a measured gap after this direct part is the change in how
the session behaved (fewer or more turns, other reads). No Deck imports at module level: the fast hook path
(deck/hookrun.py) loads it.
"""
import json
import os
import time

KEEP = 16 << 20  # past this the ledger moves to effects.jsonl.old (one generation kept)


def home() -> str:
    return os.environ.get("DECK_HOME") or os.path.join(os.path.expanduser("~"), ".deck")


def path() -> str:
    return os.path.join(home(), "effects.jsonl")


def text_of(x) -> str:
    """A tool's output as the model sees it: a string, Bash's stdout + stderr, a Read's file, or a list of blocks."""
    if isinstance(x, str):
        return x
    if isinstance(x, dict):
        f = x.get("file")
        if isinstance(f, dict) and isinstance(f.get("content"), str):
            return f["content"]
        return "\n".join(x[k] for k in ("stdout", "stderr", "output", "content", "error") if isinstance(x.get(k), str))
    if isinstance(x, list):
        return "\n".join(text_of(y) if not isinstance(y, dict) else str(y.get("text") or "") for y in x)
    return ""


def measure(event: str, data: dict, out: str) -> tuple:
    """(characters added, characters cut) by one hook answer `out` to the event `data`. What reaches the model, per
    https://code.claude.com/docs/en/hooks.md (read 2026-12-07): additionalContext; a deny's permissionDecisionReason
    (an ask's goes to the person); a block's reason on Stop and PostToolUse (on UserPromptSubmit it goes to the person
    only); plain stdout on SessionStart and UserPromptSubmit; updatedToolOutput replaces the output Claude sees."""
    if not out:
        return 0, 0
    try:
        j = json.loads(out)
    except ValueError:
        j = None
    if not isinstance(j, dict):  # plain stdout reaches the model only at session start and on a prompt
        return (len(out.strip()), 0) if event in ("session-start", "prompt") else (0, 0)
    add, cut = 0, 0
    h = j.get("hookSpecificOutput") if isinstance(j.get("hookSpecificOutput"), dict) else {}
    if isinstance(h.get("additionalContext"), str):
        add += len(h["additionalContext"])
    if h.get("permissionDecision") == "deny" and isinstance(h.get("permissionDecisionReason"), str):  # the model
        add += len(h["permissionDecisionReason"])  # reads a deny's reason; an allow's or ask's goes to the person
    if j.get("decision") == "block" and isinstance(j.get("reason"), str) and event != "prompt":  # a blocked
        # prompt's reason goes to Max, not the model (deck/lace merge())
        add += len(j["reason"])
    if "updatedToolOutput" in h:
        cut += len(text_of(data.get("tool_response"))) - len(text_of(h["updatedToolOutput"]))
    return add, cut


def note(event: str, data, out: str) -> None:
    """Called with every hook answer; writes a row only when the answer changed the context. Never raises."""
    try:
        if not isinstance(data, dict):
            return
        add, cut = measure(event, data, out or "")
        if not add and not cut:
            return
        p = path()
        os.makedirs(os.path.dirname(p), exist_ok=True)
        try:
            if os.path.getsize(p) > KEEP:
                os.replace(p, p + ".old")
        except OSError:
            pass
        row = {"t": round(time.time(), 3), "sid": str(data.get("session_id") or ""), "ev": event,
               "tool": str(data.get("tool_use_id") or ""), "add": add, "cut": cut}
        with open(p, "a", encoding="utf-8") as f:
            f.write(json.dumps(row) + "\n")
    except Exception as e:  # noqa: BLE001 the meter must never block a hook: kept in the error log instead
        try:
            import importlib
            importlib.import_module(f"{__package__}.errlog" if __package__ else "errlog").note("effects", e, quiet=True)
        except Exception as e2:  # noqa: BLE001 expected: no error log either, and the hook still goes on
            del e2


def rows(home_dir: str = "", sid: str = "") -> list:
    """The ledger's rows (one session's when sid is given), each change once: one tool call seen by two hooks is one."""
    p = os.path.join(home_dir, "effects.jsonl") if home_dir else path()
    out, seen = [], set()
    try:
        with open(p, encoding="utf-8") as f:
            for ln in f:
                try:
                    r = json.loads(ln)
                except ValueError:
                    continue
                if not isinstance(r, dict) or (sid and not str(r.get("sid") or "").startswith(sid)):
                    continue
                k = (r.get("sid"), r.get("ev"), r.get("tool"), r.get("add"), r.get("cut")) if r.get("tool") else None
                if k and k in seen:
                    continue
                if k:
                    seen.add(k)
                out.append(r)
    except OSError:
        return []
    return out
