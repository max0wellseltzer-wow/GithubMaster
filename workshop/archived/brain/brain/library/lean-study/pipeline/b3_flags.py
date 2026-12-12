"""b3_flags.py: does each hook decide the same under a fast Python start? Same input, plain python against python -S -B: compare exit code, stdout, stderr, and time."""
import json, os, statistics as st, subprocess, sys, tempfile, time
from pathlib import Path
H = Path.home()
tmp = tempfile.NamedTemporaryFile("w", suffix=".jsonl", delete=False)
tmp.write(json.dumps({"type": "user", "message": {"role": "user", "content": "hello there"}, "timestamp": "2026-10-31T10:00:00Z"}) + "\n")
tmp.close()
base = {"session_id": "flagtest", "transcript_path": tmp.name, "cwd": r"C:\Autotrade", "permission_mode": "default"}
bs = "\\"
def tool(name, **inp):
    return {**base, "hook_event_name": "PreToolUse", "tool_name": name, "tool_input": inp}
S, T, U = "C:/Autotrade/skill-library", "C:/Autotrade/tools/hooks", str(H / ".claude/hooks").replace("\\", "/")
BIG = r"C:\Autotrade\plans\PLAN.md"
TESTF = r"C:\Autotrade\tv-exec\tests\test_limits.py"
CASES = [
 ("escape_check", [S + "/escape-proof/scripts/escape_check.py"], [tool("Bash", command="git status"), tool("Bash", command=f"cat > t.py <<'EOF'\nprint('a{bs}{bs}b')\nEOF")]),
 ("usage_hooks shell", [S + "/token-thrift/usage_hooks.py", "shell"], [tool("Bash", command="git status"), tool("Bash", command=f"cat {BIG}")]),
 ("usage_hooks read", [S + "/token-thrift/usage_hooks.py", "read"], [tool("Read", file_path=r"C:\Autotrade\CLAUDE.md"), tool("Read", file_path=BIG)]),
 ("usage_hooks batch", [S + "/token-thrift/usage_hooks.py", "batch"], [{**base, "hook_event_name": "PostToolUse", "tool_name": "Read", "tool_input": {"file_path": "x"}, "tool_response": {"content": "x"}}]),
 ("judge_bash_guard", [T + "/judge_bash_guard.py"], [tool("Bash", command="git status"), tool("Bash", command="python tools/judge_run.py --score")]),
 ("type_guard", [S + "/code-types/type_guard.py", "edit"], [tool("Edit", file_path=r"C:\Autotrade\tools\usage_meter.py", old_string="a", new_string="b"), tool("Write", file_path=r"C:\Autotrade\tools\zz_new.py", content="def f(a, b):\n    return a\n")]),
 ("no_test_weakening", [T + "/no_test_weakening.py"], [tool("Edit", file_path=r"C:\Autotrade\tools\usage_meter.py", old_string="a", new_string="b"), tool("Edit", file_path=TESTF, old_string="assert x == 1\n", new_string="pass\n")]),
 ("rule_gate", [T + "/rule_gate.py"], [tool("Edit", file_path=r"C:\Autotrade\tools\usage_meter.py", old_string="a", new_string="b"), tool("Edit", file_path=r"C:\Autotrade\CLAUDE.md", old_string="Limits", new_string="Never do x")]),
 ("compact_warn", [U + "/compact_warn.py"], [{**base, "hook_event_name": "UserPromptSubmit", "prompt": "hi"}]),
 ("topic_switch", [U + "/topic_switch.py"], [{**base, "hook_event_name": "UserPromptSubmit", "prompt": "hi"}]),
 ("turn_log prompt", [U + "/turn_log.py", "prompt"], [{**base, "hook_event_name": "UserPromptSubmit", "prompt": "hi"}]),
 ("handoff_watch", [U + "/handoff_watch.py"], [{**base, "hook_event_name": "UserPromptSubmit", "prompt": "hi"}]),
 ("turn_log stop", [U + "/turn_log.py", "stop"], [{**base, "hook_event_name": "Stop"}]),
 ("after_compact", [T + "/after_compact.py"], [{**base, "hook_event_name": "SessionStart", "source": "compact"}]),
 ("required_context_pointer", [T + "/required_context_pointer.py"], [{**base, "hook_event_name": "SessionStart", "source": "startup"}]),
 ("pulse_brief", ["C:/Autotrade/brain/pulse_brief.py"], [{**base, "hook_event_name": "SessionStart", "source": "startup"}]),
]
env = {**os.environ, "CLAUDE_PROJECT_DIR": r"C:\Autotrade"}
def go(flags, script, inp):
    t = time.perf_counter()
    p = subprocess.run(["python"] + flags + script, input=json.dumps(inp), capture_output=True, text=True, encoding="utf-8", errors="replace", cwd=r"C:\Autotrade", env=env, timeout=120)
    return p.returncode, p.stdout.strip(), p.stderr.strip(), (time.perf_counter() - t) * 1000
print(f"{'hook':28}{'same':>6}{'plain ms':>10}{'fast ms':>9}  decisions (exit per case); a difference shows both")
for name, script, cases in CASES:
    same, pv, fv, dec = True, [], [], []
    why = ""
    for c in cases:
        a = go([], script, c)
        b = go(["-S", "-B"], script, c)
        a2 = go([], script, c)
        b2 = go(["-S", "-B"], script, c)
        pv += [a[3], a2[3]]
        fv += [b[3], b2[3]]
        dec.append(a[0])
        if a[:3] != b[:3]:
            same = False
            why = f"plain exit {a[0]} out {a[1][:50]!r} err {a[2][:70]!r} | fast exit {b[0]} out {b[1][:50]!r} err {b[2][:90]!r}"
    print(f"{name:28}{str(same):>6}{int(st.median(pv)):10}{int(st.median(fv)):9}  {dec} {why}")
print("STATUSLINE", go([], [str(H / ".claude/statusline.py")], {"model": {"display_name": "x"}, "cwd": r"C:\Autotrade"})[3:], go(["-S", "-B"], [str(H / ".claude/statusline.py")], {"model": {"display_name": "x"}, "cwd": r"C:\Autotrade"})[3:])
os.unlink(tmp.name)
