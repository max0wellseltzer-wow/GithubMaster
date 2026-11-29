"""b17_escape.py: does a heredoc still corrupt backslashes on this PC? In a temp folder, with hooks off for this one test session only, have the Bash tool write known text through a quoted and an unquoted heredoc, and through python -c. Compare bytes."""
import json, os, subprocess, sys
d = sys.argv[1]
os.makedirs(d, exist_ok=True)
bs = "\\"
line = f"C:{bs}temp{bs}x and a{bs}{bs}b and tab{bs}t and new{bs}n end"
cases = {
    "quoted": (f"cat > q.txt <<'EOF'\n{line}\nEOF", "q.txt", line),
    "unquoted": (f"cat > u.txt <<EOF\n{line}\nEOF", "u.txt", None),
    "python_stdin_quoted": (f"python - <<'EOF'\nopen('p.txt','w').write(r'''{line}''')\nEOF", "p.txt", line),
}
for name, (cmd, out, want) in cases.items():
    p = os.path.join(d, out)
    if os.path.exists(p):
        os.remove(p)
    prompt = f"Run this exact command with the Bash tool, character for character, changing nothing, then reply OK:\n\n{cmd}"
    for attempt in range(2):
        r = subprocess.run(["claude", "-p", prompt, "--model", "sonnet", "--allowedTools", "Bash", "--settings", '{"disableAllHooks":true}', "--output-format", "json", "--no-session-persistence"], cwd=d, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=240, stdin=subprocess.DEVNULL)
        got = open(p, encoding="utf-8", errors="replace").read().rstrip("\n") if os.path.exists(p) else None
        print(f"{name:22} try {attempt}: identical {got == want if want else 'n/a'}  got {got!r}")
print("wanted                  ", repr(line))
