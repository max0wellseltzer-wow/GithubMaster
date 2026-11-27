"""SessionStart: hand the session the failing tests and the import graph of the code they touch, so it skips exploring."""
import json, os, re, subprocess, sys
root = os.environ.get("CLAUDE_PROJECT_DIR", os.getcwd())
t = subprocess.run([sys.executable, "-m", "pytest", "-q", "--tb=line", "-p", "no:cacheprovider"], cwd=root, capture_output=True, text=True).stdout
fails = "\n".join(l for l in t.splitlines() if "Error" in l or "assert" in l or l.startswith(("FAILED", "E ")))[-1500:]
# files the tests import, and what those import (one level)
seen, todo = [], []
for f in os.listdir(os.path.join(root, "tests")):
    if f.endswith(".py"): todo += re.findall(r"from (\w+)\.(\w+) import", open(os.path.join(root, "tests", f)).read())
while todo:
    pk, m = todo.pop()
    p = f"{pk}/{m}.py"
    if p in seen or not os.path.exists(os.path.join(root, p)): continue
    seen.append(p)
    todo += [(pk, x) for x in re.findall(r"from \.(\w+) import", open(os.path.join(root, p)).read())]
ctx = f"Failing tests (pytest --tb=line):\n{fails}\nCode the tests reach (read only these): {', '.join(seen)}"
print(json.dumps({"hookSpecificOutput": {"hookEventName": "SessionStart", "additionalContext": ctx}}))
