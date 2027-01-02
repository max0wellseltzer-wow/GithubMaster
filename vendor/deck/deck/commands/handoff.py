"""deck handoff: where the work stands; the next session's brief shows it

Tests that run it: COVERED_BY."""
from deck.commands._kit import *  # noqa: F401,F403  what cli.py's dispatch had in reach

USAGE = ""
JOB = "pass"
TOOL = None  # its MCP tools, if any, are in deck/interfaces/mcp.py
EXAMPLES: list = []
COVERED_BY = ('tests/test_bank.py', 'tests/test_kernel.py', 'tests/test_memory.py')


YOUNG_MIN = 2  # a session this new has not done the work a handoff describes


def _guard(s: dict, tid, repo: str, text: str, force: bool) -> str:
    """Block C (2026-12-07): a fresh session wrote deck_handoff "placeholder" over the handoff it had not read yet.
    Replacing someone else's handoff is refused when this session is minutes old or the new text has no Done/Left
    part; the refusal prints the handoff it would have lost. --force replaces it anyway."""
    if force:
        return ""
    old = (core._task(s, tid).get("handoff") if tid else s["notes"].get(f"handoff-{repo}")) or {}
    writer = old.get("who") or old.get("by") or "?"
    if not old.get("text") or writer == _who():
        return ""
    se = s["sessions"].get(_sid()) or {}
    young = bool(se.get("joined")) and core.minutes_since(se["joined"], store.now()) < YOUNG_MIN
    empty = not re.search(r"(?<![A-Za-z])(Done|Left|S)\s*:", text, re.I)
    if not (young or empty):
        return ""
    why = f"this session joined under {YOUNG_MIN} minutes ago" if young else "the new text has no Done: or Left: part"
    return (f"refused: that would replace the handoff from {writer} ({str(old.get('t', ''))[:16]}), and "
            f"{why}. It says:\n  {old['text']}\nDo what its Left says first. To replace it on purpose: "
            f"deck handoff --force \"Done: ... Left: ... Watch: ...\"")


def run(a: list, as_json: bool) -> int:
    s = core.state()
    force = _bool(a, "--force")
    tid = _flag(a, "--task") or (core.session_task(s, _sid()) or {}).get("id")
    from deck.lace import common as _lc0
    no = _guard(s, tid, os.path.basename(_lc0.root(os.getcwd()) or os.getcwd()) or "here", " ".join(a), force)
    if no:
        p(no)
        return 1
    if not tid:  # no task: the handoff is kept per repo, and the next brief with no active task shows it
        from deck.lace import common as _lc
        repo = os.path.basename(_lc.root(os.getcwd()) or os.getcwd()) or "here"
        c("note_set", key=f"handoff-{repo}", text=" ".join(a), tags=["handoff"], who=_who())
        p(f"handoff saved as note handoff-{repo} (no active task); the next session's brief shows it")
    else:
        p(c("handoff", tid=tid, who=_who(), text=" ".join(a)))
    ht = " ".join(a)
    sbar = bool(re.match(r"\s*S:", ht)) or store.config().get("handoff_style") == "sbar"  # SBAR (#23)
    parts = ("S:", "B:", "A:", "R:") if sbar else ("Done:", "Left:")
    miss = [x for x in parts if not re.search(r"(?<![A-Za-z])" + x, ht, re.I)]
    if miss or len(ht) > 400:  # the style guide and the editor's desk: a hint, the handoff is saved as given
        p("  style: " + "; ".join(([f"no {' '.join(miss)} part"] if miss else []) + (["over 400 characters"] if len(ht) > 400 else []))
          + (" (S: situation B: background A: assessment R: recommendation)" if sbar
             else " (Done: ... Left: ... Watch: ...)"))
    from deck.remember import links
    cited = [k for k in links.of(" ".join(a)) if k in s["notes"]]
    if cited:  # citations: a note a handoff relied on counts as used
        from deck.remember import memory
        memory.mark(cited, "used")
    return 0
