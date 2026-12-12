import json, subprocess, sys, shutil, os
S = sys.argv[1]; d = os.path.join(S, "rtkt2")
if not os.path.exists(d):
    shutil.copytree(os.path.join(S, "..", "fixtures", "task2-inventory"), d)
    for c in ["git init -q", "git add inv tests docs README.md", "git -c user.email=a@b -c user.name=a commit -qm init"]:
        subprocess.run(c, shell=True, cwd=d)
    open(os.path.join(d, "inv/units.py"), "a").write("x=1\n")
for c in open(os.path.join(S, "rtkcases.txt")).read().splitlines():
    h = subprocess.run(["rtk", "hook", "claude"], input=json.dumps({"tool_name": "Bash", "tool_input": {"command": c}}), capture_output=True, text=True, cwd=d).stdout
    new = json.loads(h)["hookSpecificOutput"]["updatedInput"]["command"] if h.strip() else c
    raw = subprocess.run(c, shell=True, capture_output=True, text=True, cwd=d, stdin=subprocess.DEVNULL, timeout=20)
    if new == c: print(f"{len(raw.stdout+raw.stderr):7}  kept   {c}"); continue
    rw = subprocess.run(new, shell=True, capture_output=True, text=True, cwd=d, stdin=subprocess.DEVNULL, timeout=20)
    a, b = raw.stdout + raw.stderr, rw.stdout + rw.stderr
    flag = "EXIT!" if raw.returncode != rw.returncode else "     "
    print(f"{len(a):7}->{len(b):6} {flag} {c}  =>  {new}")
    if flag.strip() or len(b) < 0.3 * len(a): print("        RAW:", a[:150].replace("\n", " | ")); print("        RTK:", b[:150].replace("\n", " | "))
