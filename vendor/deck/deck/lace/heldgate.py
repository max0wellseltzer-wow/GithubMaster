"""heldgate: prompts the model has nothing to add to are answered by Deck, and the model never runs (zero-token turns).

Two kinds, both on UserPromptSubmit with Claude Code's block (the prompt never reaches the model; Max sees the
reason):
  held        a session on hold may do no work, so its model used to spend a whole turn (re-reading the whole
              context) to print one fixed sentence (deck SKILL.md "If you are HELD ... say so in one line").
              Now Deck says it: the hold, why, and the command that wakes it.
  front desk  status questions Deck answers from its own state, word for word: "status", "where are we",
              "what's next", "board", "brief", "ready". Only a prompt that is exactly one of
              these (any case, end punctuation ignored); anything longer goes to the model as before.
              Config "lace_heldgate": {"desk": {"PHRASE": "deck command words"}} adds phrases; "desk_off": true
              turns the front desk off and keeps the hold gate.
Escape: start the prompt with "?" and it always goes to the model (the "?" is left in; the model reads it).
Source: Airbus dark cockpit (only what needs a pilot reaches the pilot); trap-and-emulate (Popek & Goldberg 1974).
"""
import io
import re
from contextlib import redirect_stdout

from . import setting

NAME = "heldgate"
ABOUT = "a held session's prompt and plain status questions are answered by Deck; the model never runs"
DESK = {"status": "brief", "where are we": "brief", "where am i": "brief", "brief": "brief", "board": "board",
        "whats next": "next", "what is next": "next", "next": "next", "next step": "next",
        "ready": "ready", "what can start": "ready", "tasks": "tasks", "log": "log"}


def _norm(p: str) -> str:
    return " ".join(re.sub(r"[^\w\s]", "", p.lower().replace("'", "")).split())


def _deck(words: list) -> str:
    from deck.base import cli
    buf = io.StringIO()
    with redirect_stdout(buf):
        cli.main(list(words))
    return buf.getvalue().strip()


def prompt(ev):
    p = ev.prompt.strip()
    if not p or p.startswith("?"):
        return None
    from deck.base import core
    se = (core.state(max_age=60).get("sessions") or {}).get(ev.sid) or {}
    if se.get("status") == "held":
        return {"block": (f"Deck: this session is ON HOLD ({se.get('reason') or 'no reason given'}), so it does no "
                          f"work and the model was not asked. Wake it: deck wake {ev.sid[:8]}"
                          f"  (or deck start {se.get('task') or 'TASK'}). To ask the model anyway, start with ?")}
    if setting(NAME, "desk_off"):
        return None
    ran = _run_string(ev, p)
    if ran:
        return ran
    desk = dict(DESK)
    extra = setting(NAME, "desk") or {}
    if isinstance(extra, dict):
        desk.update({_norm(k): str(v) for k, v in extra.items()})
    words = desk.get(_norm(p))
    if not words:
        return None
    out = _deck(words.split())
    if not out:
        return None
    return {"block": f"Deck answered from its state (`deck {words}`; the model was not asked; start with ? to ask "
                     f"it):\n{out[:6000]}"}


RUN = re.compile(r"(?:deck\s+)?run\s+([\w.-]+)((?:\s+\w+=\S+)*)\s*[.!]?", re.I)


def _run_string(ev, p: str):
    """A prompt that is only "run NAME [K=V]..." for a Deck string that autorun allows (Max's switch on, not
    confirm-only, no destructive step, may run here) is started by Deck in the background; the model never runs.
    The result lands in Deck's run log (deck runs) like any run."""
    m = RUN.fullmatch(p)
    if not m:
        return None
    from deck.handoff import hooks
    cmd = f"deck run {m.group(1)}{m.group(2) or ''}"
    name = hooks.autorun_ok(cmd, ev.sid)
    if not name:
        return None
    from . import common
    from .cells import spawn
    log = common.path("runs", f"{name}.log")
    if not spawn(["deck", "run", name, *(m.group(2) or "").split()], log, ev.cwd):
        return None
    return {"block": f"Deck started `{cmd}` itself (an autorun string; the model was not asked). Its result goes to "
                     f"Deck's run log: `deck runs`, or {log}. Start with ? to hand it to the model instead."}


def cli(args: list) -> int:
    print("front desk phrases: " + ", ".join(sorted(DESK)))
    extra = setting(NAME, "desk") or {}
    if extra:
        print("added: " + ", ".join(f"{k} -> deck {v}" for k, v in extra.items()))
    return 0
