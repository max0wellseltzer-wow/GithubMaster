"""deck speed: how fast each hook runs here (whole process, median of 5), against the live link running now."""
import json
import os
import subprocess
import sys
import time

from deck.sessions import live
from deck.run import runner

USAGE = ""
JOB = "sessions"
EXAMPLES = [([], "status line")]


def run(a: list, as_json: bool) -> int:
    hook = os.path.join(runner.PKG, "hookrun.py")
    sid = "speedtest-" + str(os.getpid())
    cases = [("pre-tool, read", "pre-tool", {"tool_name": "Read", "tool_input": {"file_path": "x"}}),
             ("pre-tool, edit", "pre-tool", {"tool_name": "Edit", "tool_input": {"file_path": "x"}}),
             ("post-tool", "post-tool", {"tool_name": "Read"}), ("status line", "statusline", {})]
    try:
        t0 = time.perf_counter()
        live.call("state", "", wait_ms=1000)
        rows = [f"round trip: {(time.perf_counter() - t0) * 1000:.1f} ms (live link up)"]
    except OSError:
        rows = ["live link: down (hooks pass everything; the first hook starts it)"]
    for label, ev, data in cases:
        times = []
        for _ in range(5):
            t0 = time.perf_counter()
            subprocess.run([sys.executable, "-S", hook, ev], input=json.dumps({"session_id": sid, "cwd": os.getcwd(),
                           **data}), capture_output=True, text=True, encoding="utf-8", errors="replace")
            times.append((time.perf_counter() - t0) * 1000)
        rows.append(f"{label:16} {sorted(times)[2]:6.1f} ms (median of 5, whole process)")
    try:
        live.call("end", sid, wait_ms=500, forget=True)
    except OSError:
        pass
    print("\n".join(rows))
    return 0
