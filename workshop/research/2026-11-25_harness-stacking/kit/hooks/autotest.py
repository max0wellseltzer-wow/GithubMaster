"""PostToolUse Edit|Write: run the tests and hand the model a short result, so it needs no separate test turn.

    --selftest
"""
import json, os, subprocess, sys


def reply(ev, root):
    """The hook's stdout text for one payload ("" = say nothing)."""
    ev = ev if isinstance(ev, dict) else {}
    ti = ev.get("tool_input")
    f = str((ti if isinstance(ti, dict) else {}).get("file_path", ""))
    if not f.endswith(".py") or not os.path.isdir(os.path.join(root, "tests")): return ""
    try:
        p = subprocess.run([sys.executable, "-m", "pytest", "-q", "--tb=line", "-p", "no:cacheprovider"], cwd=root,
                           capture_output=True, text=True, timeout=60)
    except subprocess.TimeoutExpired:
        return ""
    lines = [l for l in p.stdout.splitlines() if l.strip()]
    keep = [l for l in lines if l.startswith(("FAILED", "ERROR", "E ")) or "Error" in l or "assert" in l][:12] + lines[-1:]
    msg = "autotest after this edit (`python -m pytest -q`): " + " | ".join(keep)[:1500]
    return json.dumps({"hookSpecificOutput": {"hookEventName": "PostToolUse", "additionalContext": msg}})


def selftest():
    import tempfile
    bad = []
    with tempfile.TemporaryDirectory() as tmp:
        os.mkdir(os.path.join(tmp, "tests"))
        with open(os.path.join(tmp, "tests", "test_a.py"), "w") as fh:
            fh.write("def test_a():\n    assert True\n")
        for name, ev in [("[1]", [1]), ("null", None), ('"s"', "s"), ("{}", {}),
                         ("tool_input [1]", {"tool_input": [1]}), ("tool_input x", {"tool_input": "x"}),
                         ("non-py file", {"tool_input": {"file_path": "a.txt"}})]:
            try:
                got = reply(ev, tmp)
            except Exception as error:
                bad.append(f"{name} raised {type(error).__name__}")
                continue
            if got != "":
                bad.append(f"{name} gave {got!r}")
        got = reply({"tool_input": {"file_path": "a.py"}}, tmp)
        if '"PostToolUse"' not in got or "1 passed" not in got:
            bad.append(f"a .py edit with tests gave {got!r}")
    for line in bad:
        print("  " + line)
    print("AUTOTEST FAILED" if bad else "AUTOTEST OK")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:] == ["--selftest"]:
        sys.exit(selftest())
    ev = json.load(sys.stdin)
    out = reply(ev, os.environ.get("CLAUDE_PROJECT_DIR", os.getcwd()))
    if out: print(out)
