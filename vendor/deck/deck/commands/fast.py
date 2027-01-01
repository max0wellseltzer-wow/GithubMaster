"""deck fast: compile the C++ floor for SessionStart + status line; time it

Its EXAMPLES are its test (`deck fast` with nothing built in the test home only reports that)."""
from deck.commands._kit import *  # noqa: F401,F403  what cli.py's dispatch had in reach

USAGE = ""
JOB = "more"
TOOL = None  # its MCP tools, if any, are in deck/interfaces/mcp.py
EXAMPLES = [([], "deckfast")]
COVERED_BY = ()


def _fast_bench(fast) -> str:
    """Median of 9: the C++ status line against the Python one, whole process each."""
    import subprocess
    sid = json.dumps({"session_id": _sid() or "bench"})
    out = []
    for name, cmd in (("C++", hooks.fast_command("statusline")), ("Python", hooks.hook_command("statusline"))):
        ts = []
        for _ in range(9):
            t0 = time.perf_counter()
            subprocess.run(cmd, shell=True, input=sid, capture_output=True, text=True,
                           encoding="utf-8", errors="replace")
            ts.append((time.perf_counter() - t0) * 1000)
        out.append(f"{name} status line: {sorted(ts)[4]:.1f} ms")
    return "; ".join(out)


def run(a: list, as_json: bool) -> int:
    from deck import fast
    if a[:1] == ["build"]:
        p(fast.build())
    else:
        p(f"deckfast: {fast.built() or 'not built (deck fast build)'}")
        if fast.built():
            p(_fast_bench(fast))
    return 0
