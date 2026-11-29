#!/usr/bin/env python3
"""free.py - commands YOU run; they cost zero Claude usage. Works on Windows, Mac, Linux.

  python fractal-memory/free.py status         packs: size, age, stale?
  python fractal-memory/free.py repack         rebuild packs now
  python fractal-memory/free.py githook        auto-repack after every git commit (adds to existing hook, safe to rerun)
  python fractal-memory/free.py startup-cost   bytes/tokens a new session loads before your first message
  python fractal-memory/free.py wire [SETTINGS] add the 2 fractal-memory hooks to .claude/settings.json (safe to rerun)
  python fractal-memory/free.py skill-rent     each installed skill: always-loaded bytes vs times used; prints skillOverrides to paste
  python fractal-memory/free.py mine [N]       repeated tool-call chains in your transcripts = brace candidates (top N)
  python fractal-memory/free.py usage [REPO]   token report from Claude Code transcripts (uses GithubMaster usageGHM.py)
Token numbers are estimates (bytes/4).
"""
import glob, json, os, subprocess, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE); PY = sys.executable
FZ = os.path.join(HERE, "fz.py")

def status():
    for f in sorted(glob.glob(os.path.join(HERE, "packs", "*.fzm"))):
        age = (time.time() - os.path.getmtime(f)) / 3600
        print(f"{os.path.basename(f):<18} {os.path.getsize(f):>9} bytes  {age:6.1f} h old")
    subprocess.run([PY, "-B", FZ, "verify", os.path.join(HERE, "packs", "brain-core.fzm")])

def githook():
    gd = subprocess.run(["git", "-C", ROOT, "rev-parse", "--git-path", "hooks"], capture_output=True, text=True).stdout.strip()
    hp = os.path.join(ROOT, gd, "post-commit") if not os.path.isabs(gd) else os.path.join(gd, "post-commit")
    line = 'python3 -B fractal-memory/fz.py repack >/dev/null 2>&1 || python -B fractal-memory/fz.py repack >/dev/null 2>&1 || true'
    old = open(hp).read() if os.path.exists(hp) else "#!/bin/sh\n"
    if "fz.py repack" in old: print("already installed:", hp); return
    open(hp, "w", newline="\n").write(old.rstrip("\n") + "\n" + line + "\n"); os.chmod(hp, 0o755)
    print("installed:", hp)

def startup_cost():
    rows = []
    for p in [os.path.join(ROOT, "CLAUDE.md"), os.path.join(ROOT, ".claude", "CLAUDE.md"),
              os.path.expanduser("~/.claude/CLAUDE.md")]:
        if os.path.exists(p): rows.append((p, os.path.getsize(p)))
    s = os.path.join(ROOT, ".claude", "settings.json")
    if os.path.exists(s):
        for ev, groups in json.load(open(s)).get("hooks", {}).items():
            if ev not in ("SessionStart",): continue
            for g in groups:
                for h in g.get("hooks", []):
                    cmd = h["command"].replace("$CLAUDE_PROJECT_DIR", ROOT).replace('"', "")
                    out = subprocess.run(cmd, shell=True, capture_output=True, input="{}", text=True, cwd=ROOT).stdout
                    rows.append(("hook: " + cmd[-60:], len(out.encode())))
    tot = 0
    for name, b in rows: tot += b; print(f"{b:>8} bytes ~{b//4:>6} tok  {name}")
    print(f"{tot:>8} bytes ~{tot//4:>6} tok  TOTAL (plus Claude Code's own system prompt, tools, skill list)")

def wire(path=None):
    path = path or os.path.join(ROOT, ".claude", "settings.json")
    cfg = json.load(open(path)) if os.path.exists(path) else {}
    hooks = cfg.setdefault("hooks", {})
    want = {"SessionStart": 'python3 -B "$CLAUDE_PROJECT_DIR/fractal-memory/hooks/session_start.py" || python -B "$CLAUDE_PROJECT_DIR/fractal-memory/hooks/session_start.py"',
            "UserPromptSubmit": 'python3 -B "$CLAUDE_PROJECT_DIR/fractal-memory/hooks/prompt_brace.py" || python -B "$CLAUDE_PROJECT_DIR/fractal-memory/hooks/prompt_brace.py"'}
    for ev, cmd in want.items():
        groups = hooks.setdefault(ev, [])
        if any("fractal-memory/hooks" in h.get("command", "") for g in groups for h in g.get("hooks", [])):
            print("already wired:", ev); continue
        groups.append({"hooks": [{"type": "command", "command": cmd, "timeout": 60}]}); print("wired:", ev)
    if "statusLine" not in cfg:
        cfg["statusLine"] = {"type": "command", "command": 'python3 "$CLAUDE_PROJECT_DIR/fractal-memory/statusline.py" || python "$CLAUDE_PROJECT_DIR/fractal-memory/statusline.py"'}
        print("wired: statusLine")
    open(path, "w", newline="\n").write(json.dumps(cfg, indent=2) + "\n")

def skill_rent(weeks=4):
    """Mechanism mined from janitor-value (jeremylongshore catalogue, MIT): only the description is
    permanent rent; the body loads on use. Usage comes from Claude Code transcripts."""
    import re
    home = os.path.expanduser("~/.claude"); skills = {}
    for base in [os.path.join(home, "skills"), os.path.join(home, "plugins"), os.path.join(ROOT, ".claude", "skills")]:
        for f in glob.glob(os.path.join(base, "**", "SKILL.md"), recursive=True):
            t = open(f, encoding="utf-8", errors="replace").read(6000)
            m = re.search(r"^description:\s*(.+?)(?=^\w[\w-]*:|^---)", t, re.M | re.S)
            n = re.search(r"^name:\s*(.+)$", t, re.M)
            name = (n.group(1).strip().strip('"') if n else os.path.basename(os.path.dirname(f)))
            skills[name] = len((m.group(1) if m else "").encode()) + len(name) + 8
    used = {}; cut = time.time() - weeks * 7 * 86400
    for f in glob.glob(os.path.join(home, "projects", "**", "*.jsonl"), recursive=True):
        if os.path.getmtime(f) < cut: continue
        for m in re.finditer(r'"name":"Skill","input":\{"skill":"([^"]+)"', open(f, encoding="utf-8", errors="replace").read()):
            k = m.group(1).split(":")[-1]; used[k] = used.get(k, 0) + 1
    rows = sorted(((b, k, used.get(k, 0)) for k, b in skills.items()), reverse=True)
    dead = [(b, k) for b, k, u in rows if not u]
    for b, k, u in rows[:40]: print(f"{b:>6} B ~{b//4:>4} tok/request  used {u:>3}x  {k}")
    tot = sum(b for b, _, _ in rows); waste = sum(b for b, _ in dead)
    print(f"\n{len(rows)} skills, {tot} B (~{tot//4} tok) on EVERY request; unused in {weeks} wk: {len(dead)} = {waste} B (~{waste//4} tok)")
    if dead:
        print("\nPaste into .claude/settings.json to keep them callable by /name but out of every request:")
        print(json.dumps({"skillOverrides": {k: "name-only" for _, k in dead[:60]}}, indent=1))

def mine(top=15):
    """Each tool call -> a step word (tool, or tool:first-word-of-command). Chains of 3-5 steps seen often across
    sessions are work Claude re-plans every time: write a .brace for them."""
    import collections, re
    steps_by_file, cnt = [], collections.Counter()
    for f in glob.glob(os.path.expanduser("~/.claude/projects/**/*.jsonl"), recursive=True):
        seq = []
        for line in open(f, encoding="utf-8", errors="replace"):
            for m in re.finditer(r'"type":"tool_use","id":"[^"]*","name":"([^"]+)","input":(\{"command":"((?:[^"\\]|\\.){0,300}))?', line):
                w = m.group(3)
                if w:
                    w = re.sub(r"^((cd|export)\s+\S+\s*(&&|;|\\n)\s*|[A-Z_]+=\S*\s+|[A-Z]=\S+;\s*)+", "", w)
                    w = (w.split() or [""])[0]
                seq.append(m.group(1) + (":" + os.path.basename(w) if w else ""))
        for n in (3, 4, 5):
            seen = set(tuple(seq[i:i + n]) for i in range(len(seq) - n + 1))
            for g in seen:
                if len(set(g)) > 1: cnt[g] += 1
    for g, c in cnt.most_common(int(top)):
        print(f"{c:>3} sessions  " + " > ".join(g))
    if not cnt: print("no transcripts found under ~/.claude/projects")

def usage(repo):
    u = os.path.join(os.path.dirname(ROOT), "GithubMaster", "loadout", "usageGHM.py")
    if not os.path.exists(u): print("usageGHM.py not found at", u); return
    subprocess.run([PY, "-B", u, repo or ROOT])

if __name__ == "__main__":
    a = sys.argv[1:] or ["-h"]
    {"status": status, "repack": lambda: subprocess.run([PY, "-B", FZ, "repack"]), "githook": githook,
     "startup-cost": startup_cost, "skill-rent": skill_rent, "mine": lambda: mine(a[1] if len(a) > 1 else 15), "wire": lambda: wire(a[1] if len(a) > 1 else None), "usage": lambda: usage(a[1] if len(a) > 1 else None)}.get(a[0], lambda: print(__doc__))()
