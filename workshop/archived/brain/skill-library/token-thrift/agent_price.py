"""PreToolUse hook on Agent: a price tag for big jobs (Max, 2026-10-31). Informs, never blocks; any failure exits silent.
From a session's 4th agent on, shows Max what the next one typically costs and what the session's agents have added up to.
Prices: typical (median) and high (p90) list dollars per agent since 10-24, from brain/library/lean-study/pipeline/agent_prices.py; 7 of 22 sessions spawned 6+ agents.
Test seam: AGENT_PRICE_DIR = where the counts go. Run: python agent_price.py --selftest
"""
import json
import os
import sys

PRICES = {"general-purpose": (2.28, 5.38), "lean-worker": (.24, 3.97), "lean-reader": (.49, 1.01), "Explore": (1.15, 2.04), "claude-code-guide": (.31, .86), "numbers-auditor": (.52, .91)}
OTHER = (1.0, 3.0)
FROM_AGENT = 4


def tag(event, folder):
    if event.get("tool_name") != "Agent":
        return None
    typ = (event.get("tool_input") or {}).get("subagent_type") or "general-purpose"
    os.makedirs(folder, exist_ok=True)
    path = os.path.join(folder, str(event.get("session_id", "none")) + ".json")
    try:
        with open(path, encoding="utf-8") as f:
            st = json.load(f)
    except (OSError, ValueError):
        st = {"n": 0, "usd": 0.0}
    typical, high = PRICES.get(typ, OTHER)
    st["n"] += 1
    st["usd"] += typical
    with open(path, "w", encoding="utf-8") as f:
        json.dump(st, f)
    if st["n"] < FROM_AGENT:
        return None
    msg = f"Agent #{st['n']} this session ({typ}): typically ${typical:.2f}, high ${high:.2f}. Agents so far about ${st['usd']:.0f} list."
    if typ == "general-purpose":
        msg += " lean-worker is typically $0.24."
    return msg


def selftest():
    import tempfile
    with tempfile.TemporaryDirectory() as d:
        e = {"tool_name": "Agent", "session_id": "s", "tool_input": {"subagent_type": "general-purpose"}}
        got = [tag(e, d) for _ in range(4)]
        assert got[:3] == [None, None, None], got
        assert "Agent #4" in got[3] and "$9 list" in got[3] and "lean-worker" in got[3], got[3]
        assert tag({"tool_name": "Read", "session_id": "s"}, d) is None
        e2 = {"tool_name": "Agent", "session_id": "s", "tool_input": {"subagent_type": "lean-worker"}}
        assert "lean-worker is typically" not in tag(e2, d)
    print("agent_price selftest ok")


def main():
    if "--selftest" in sys.argv:
        return selftest()
    try:
        folder = os.environ.get("AGENT_PRICE_DIR") or os.path.join(os.path.expanduser("~"), ".claude", "mods-data", "agent_price")
        msg = tag(json.load(sys.stdin), folder)
        if msg:
            print(json.dumps({"systemMessage": msg, "suppressOutput": True}))
    except Exception:  # noqa: BLE001 - a price tag must never get in the way
        pass


if __name__ == "__main__":
    main()
