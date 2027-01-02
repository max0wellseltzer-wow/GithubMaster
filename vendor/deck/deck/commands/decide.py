"""deck decide: a closed decision, append-only: it reaches the card of matching work and is never reopened (Max only: decide --revoke ID WHY)

Tests that run it: COVERED_BY."""
from deck.commands._kit import *  # noqa: F401,F403  what cli.py's dispatch had in reach

USAGE = ""
JOB = "remember"
TOOL = None  # its MCP tools, if any, are in deck/interfaces/mcp.py
EXAMPLES: list = []
COVERED_BY = ('tests/test_bank.py', 'tests/test_live.py')


def run(a: list, as_json: bool) -> int:
    if "--revoke" in a:
        revoke = _flag(a, "--revoke", "")
        if runner.is_agent():
            p("deck: a decision is not reopened by a session; only the user revokes one (deck decide --revoke ID WHY)")
            return 3
        if not revoke or revoke.startswith("-"):
            p("deck decide --revoke ID WHY")
            return 2
        d = next((x for x in core.state().get("decisions", []) if x["id"].upper() == revoke.upper()), {})
        p(c("decision_revoke", did=revoke, why=" ".join(a) or "revoked by the user", who=_who(), text=d.get("text", "")))
    else:
        why = _flag(a, "--why", "")
        until = _flag(a, "--until", "")
        if not a:
            p('deck decide TEXT [--why "the reason"]')
            return 2
        task = core.session_task(core.state(), _sid()) if _sid() else core.active(core.state())
        from deck.handoff import library
        old = [d for d in core.state().get("decisions", []) if not d.get("revoked")]
        prec = library.matching([f"{d['text']} {d.get('why', '')}" for d in old], " ".join(a))[:2]
        p(c("decide", text=" ".join(a), why=why, who=_who(), task=(task or {}).get("id", ""),
            **({"until": until} if until else {})))
        for _, i in prec:  # precedent: the closest earlier decisions, so a new one does not contradict them
            p(f"  precedent {old[i]['id']}: {old[i]['text'][:120]}")
    return 0
