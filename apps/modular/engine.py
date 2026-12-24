"""Runs GithubMaster's own hook scripts the way Claude Code does: the event's JSON on stdin, the answer read from
stdout, stderr and the exit code. The scripts are GHM's, unchanged except for the knobs the player turns."""
import builtins, glob, io, json, os, re, shlex, shutil, subprocess, sys, tempfile, time, traceback, types

WS, HOME = "/ws", "/home/you"
SID = "0a0a0a0a-1111-2222-3333-444444444444"
mods, codes, turn = [], {}, [0]


class Done:
    def __init__(self, args, out="", rc=0, text=True):
        self.args, self.returncode = args, rc
        self.stdout, self.stderr = (out, "") if text else (out.encode(), b"")

    def check_returncode(self):
        if self.returncode:
            raise subprocess.CalledProcessError(self.returncode, self.args)


def tracked():
    out = []
    for d, ds, fs in os.walk(WS):
        ds[:] = [x for x in ds if x not in (".git", "__pycache__")]
        out += [os.path.relpath(os.path.join(d, f), WS) for f in fs]
    return sorted(out)


def fake_git(a):
    """The few questions hooks ask git. There is no git on a phone, so a small tidy repo on a branch answers."""
    a = [str(x) for x in a]
    while a and a[0].startswith("-"):
        a = a[2:] if a[0] in ("-C", "-c") else a[1:]
    v = a[0] if a else ""
    if v == "rev-parse":
        res = []
        for i, x in enumerate(a[1:]):
            if x == "--show-toplevel": res.append(WS)
            elif x in ("--git-dir", "--absolute-git-dir", "--git-common-dir"): res.append(WS + "/.git")
            elif x == "--git-path": res.append(WS + "/.git/" + a[i + 2]); break
            elif x == "--abbrev-ref": res.append("work"); break
            elif x == "--is-inside-work-tree": res.append("true")
            elif x == "--is-bare-repository": res.append("false")
            elif x.startswith("HEAD"): res.append("1" * 40)
        return "\n".join(res) + "\n", 0
    if v == "branch": return ("work\n" if "--show-current" in a else "* work\n"), 0
    if v == "symbolic-ref": return "refs/heads/work\n", 0
    if v == "ls-files": return "" if "--others" in a or "-o" in a else "\n".join(tracked()) + "\n", 0
    if v in ("status", "diff", "log", "stash", "worktree", "check-ignore", "for-each-ref", "rev-list", "config", "remote"): return "", 0 if v != "config" else 1
    return "", 128


def run(args, *_, **kw):
    argv = shlex.split(args) if isinstance(args, str) else [str(x) for x in args]
    text = bool(kw.get("text") or kw.get("encoding") or kw.get("universal_newlines"))
    if isinstance(args, str) and kw.get("input") and ".claude/hooks/" in args:      # a hook that runs other hooks, as flow.mod does
        got = one(args, json.loads(kw["input"])) or (1, "", "")
        d = Done(args, got[1], got[0], True); d.stderr = got[2]
        return d
    if not argv or os.path.basename(argv[0]).split(".")[0] != "git":
        raise FileNotFoundError(2, "not on this phone", argv[0] if argv else "")
    out, rc = fake_git(argv[1:])
    d = Done(args, out, rc, text)
    if kw.get("check"): d.check_returncode()
    return d


def install_shims():
    subprocess.run = run
    subprocess.check_output = lambda a, **k: run(a, **{**k, "check": True}).stdout
    subprocess.call = lambda a, **k: run(a, **k).returncode
    subprocess.check_call = lambda a, **k: run(a, **{**k, "check": True}).returncode

    class P:
        def __init__(self, a, **k):
            r = run(a, **k); self.returncode, self._o, self.pid = r.returncode, r.stdout, 1
            self.stdout = io.StringIO(r.stdout) if isinstance(r.stdout, str) else io.BytesIO(r.stdout); self.stderr = None
        def communicate(self, *a, **k): return self._o, type(self._o)()
        def wait(self, *a, **k): return self.returncode
        def poll(self): return self.returncode
        def kill(self): pass
        def __enter__(self): return self
        def __exit__(self, *a): pass
    subprocess.Popen = P
    shutil.which = lambda n, *a, **k: "/usr/bin/git" if n == "git" else None
    def leave(code=0): raise SystemExit(code)
    os._exit = leave
    os.environ.update(HOME=HOME, CLAUDE_PROJECT_DIR=WS, GHM_DATA=HOME + "/.githubmaster", GHM_OWNER="you", USER="you", TZ="UTC", CLAUDE_CODE_SESSION_ID=SID)


def put(path, text):
    os.makedirs(os.path.dirname(path) or "/", exist_ok=True)
    with open(path, "w", encoding="utf-8") as f: f.write(text)


def say(kind, content):
    """One transcript line, in Claude Code's shape: hooks read this file to see what was done."""
    row = {"type": kind, "sessionId": SID, "cwd": WS, "uuid": f"u{time.time_ns()}", "timestamp": time.strftime("%Y-%m-%dT%H:%M:%S.000Z", time.gmtime()),
           "message": {"role": kind, "content": content}}
    if kind == "assistant":
        row["message"].update(id=f"msg_{turn[0]}", model="claude-opus-5-6", usage={"input_tokens": 1200, "output_tokens": 80, "cache_read_input_tokens": 24000, "cache_creation_input_tokens": 900})
    with open(TR, "a", encoding="utf-8") as f: f.write(json.dumps(row) + "\n")


TR = HOME + "/.claude/projects/-ws/" + SID + ".jsonl"


def build(spec):
    """spec: [{name, files:{path:text}, hooks:[[event, matcher, command]], deny:[rule]}] in patch order."""
    global mods
    for d in (WS, HOME): shutil.rmtree(d, ignore_errors=True)
    for p in glob.glob(tempfile.gettempdir() + "/*"): shutil.rmtree(p, ignore_errors=True) if os.path.isdir(p) else os.remove(p)   # modules keep notes here
    os.chdir("/"); os.makedirs(WS + "/.git/info"); os.makedirs(HOME + "/.claude")
    put(WS + "/.git/HEAD", "ref: refs/heads/work\n"); put(WS + "/README.md", "# My project\n"); put(WS + "/app.py", "def hello():\n    return 'hello'\n"); put(TR, "")
    seen, settings = {}, {"hooks": {}, "permissions": {"deny": []}}
    for m in spec:
        for p, t in m["files"].items():
            if p in seen and seen[p] != t and (p.startswith("config/") or p == ".gitignore"):
                t = seen[p] + "".join(l + "\n" for l in t.splitlines() if l not in seen[p].splitlines())
            seen[p] = t
        for e, mt, c in m["hooks"]: settings["hooks"].setdefault(e, []).append({"matcher": mt, "hooks": [{"type": "command", "command": c}]})
        settings["permissions"]["deny"] += m.get("deny", [])
    for p, t in seen.items(): put(WS + "/" + p, t)
    put(WS + "/.claude/settings.json", json.dumps(settings))
    mods = spec


def one(command, event):
    """One hook script, run as its own program."""
    m = re.search(r'"?(?:\$CLAUDE_PROJECT_DIR|/ws)/([^"\s]+\.py)"?\s*([^|;&]*)', command)
    if not m or "githubmaster" in command.lower().replace("ghm", ""): return None
    path = WS + "/" + m.group(1)
    argv = [path] + [a.replace("$CLAUDE_PROJECT_DIR", WS) for a in shlex.split(m.group(2))]
    with open(path, encoding="utf-8") as f: src = f.read()
    here = os.path.dirname(path)
    keep = sys.argv, sys.path[:], sys.stdin, sys.stdout, sys.stderr, os.environ.copy(), set(sys.modules)
    out, err = io.TextIOWrapper(io.BytesIO(), "utf-8", write_through=True), io.TextIOWrapper(io.BytesIO(), "utf-8", write_through=True)
    sys.argv, sys.path[:0], rc = argv, [here], 0
    sys.stdin, sys.stdout, sys.stderr = io.TextIOWrapper(io.BytesIO(json.dumps(event).encode()), "utf-8"), out, err
    os.chdir(WS)
    main = types.ModuleType("__main__"); main.__file__ = path; old = sys.modules["__main__"]; sys.modules["__main__"] = main
    try:
        if codes.get(path, ("",))[0] != src: codes[path] = src, compile(src, path, "exec")
        exec(codes[path][1], main.__dict__)
    except SystemExit as e:
        rc = e.code if isinstance(e.code, int) else 0 if e.code is None else 1
        if isinstance(e.code, str): err.write(e.code)
    except BaseException: rc = 1; err.write(traceback.format_exc())
    finally:
        sys.modules["__main__"] = old
        sys.argv, sys.path[:], sys.stdin, sys.stdout, sys.stderr = keep[0], keep[1], keep[2], keep[3], keep[4]
        os.environ.clear(); os.environ.update(keep[5])
        for k in set(sys.modules) - keep[6]:
            if str(getattr(sys.modules[k], "__file__", "")).startswith(WS): del sys.modules[k]
    try: a, b = out.buffer.getvalue().decode("utf-8", "replace"), err.buffer.getvalue().decode("utf-8", "replace")
    except ValueError: a = b = ""
    return rc, a, b


def read(rc, out, err, event):
    """What the answer means, by Claude Code's rules."""
    if rc == 2: return {"v": "refuse", "text": err.strip() or out.strip()}
    if rc: return {"v": "crash", "text": (err.strip().splitlines() or ["it stopped"])[-1]}
    out = out.strip()
    if not out: return {"v": "quiet", "text": ""}
    try: j = json.loads(out)
    except ValueError: return {"v": "say", "text": out} if event in ("SessionStart", "UserPromptSubmit") else {"v": "quiet", "text": ""}
    if not isinstance(j, dict): return {"v": "quiet", "text": ""}
    h = j.get("hookSpecificOutput") or {}
    p = h.get("permissionDecision")
    if p in ("deny", "ask"): return {"v": "refuse" if p == "deny" else "ask", "text": h.get("permissionDecisionReason") or j.get("systemMessage") or ""}
    if j.get("decision") == "block": return {"v": "back" if event in ("Stop", "SubagentStop", "PostToolUse") else "refuse", "text": j.get("reason") or ""}
    if "updatedToolOutput" in h: 
        u = h["updatedToolOutput"]; return {"v": "swap", "text": h.get("additionalContext") or "", "new": u}
    if h.get("updatedInput"): return {"v": "rewrite", "text": h.get("permissionDecisionReason") or "", "new": h["updatedInput"]}
    if h.get("additionalContext"): return {"v": "say", "text": h["additionalContext"]}
    if j.get("systemMessage"): return {"v": "tell", "text": j["systemMessage"]}
    return {"v": "quiet", "text": ""}


def hits(matcher, tool):
    if not matcher or matcher == "*": return True
    try: return bool(re.fullmatch(matcher, tool or ""))
    except re.error: return False


def rule_hit(rules, tool, given):
    """A deny rule from settings.json, such as Bash(git push --force*)."""
    what = given.get("command") if tool == "Bash" else given.get("file_path", "")
    for r in rules:
        m = re.fullmatch(r"(\w+)\((.*)\)", r)
        if not m: 
            if r == tool: return r
            continue
        kinds = {"Bash": ["Bash"], "Read": ["Read"], "Edit": ["Edit", "Write"], "Write": ["Write"]}.get(m.group(1), [m.group(1)])
        if tool not in kinds: continue
        pat = m.group(2); pat = pat[:-2] + "*" if pat.endswith(":*") else pat
        rx = "".join(".*" if c == "*" else re.escape(c) for c in re.sub(r"\*+/?", "*", re.sub(r"^\./", "", pat)))
        w = str(what or ""); w = w[len(WS) + 1:] if w.startswith(WS + "/") else w
        if re.fullmatch(rx, w): return r
    return None


def fire(event, extra):
    """One moment. Claude Code runs the hooks of a moment side by side, so each gets the signal as it came and none sees
    another's change; when several rewrite the same thing one version is kept. Which one is not documented: here, the last."""
    ev = {"session_id": SID, "transcript_path": TR, "cwd": WS, "hook_event_name": event, "permission_mode": "default", **extra}
    rows, stop, kept = [], False, {}
    for m in mods:
        if event == "PreToolUse" and m.get("deny"):
            r = rule_hit(m["deny"], extra["tool_name"], extra["tool_input"])
            if r: rows.append({"m": m["name"], "e": event, "v": "refuse", "text": "Permission rule: " + r, "ms": 0}); stop = True
        for e, mt, c in m["hooks"]:
            if e != event or not hits(mt, extra.get("tool_name") or extra.get("source") or ""): continue
            t = time.perf_counter()
            got = one(c, ev)
            if got is None: continue
            r = read(*got, event); r.update(m=m["name"], e=event, ms=round((time.perf_counter() - t) * 1000, 1)); rows.append(r)
            if r["v"] in ("refuse", "ask"): stop = True
            if r["v"] in ("swap", "rewrite"):
                if r["v"] in kept: kept[r["v"]].update(v="lost", by=m["name"])
                kept[r["v"]] = r
    return rows, stop, ev


def size(x): return len(x.get("stdout", "") if isinstance(x, dict) else str(x or ""))


def step(s):
    """One thing that happens in a session, sent through every hook that listens for it."""
    k = s["k"]; turn[0] += 1; rows = []
    if k == "start": return fire("SessionStart", {"source": "startup"})[0]
    if k == "prompt":
        rows, _, _ = fire("UserPromptSubmit", {"prompt": s["text"]}); say("user", s["text"]); return rows
    if k == "reply":
        say("assistant", [{"type": "text", "text": s["text"]}])
        return fire("Stop", {"stop_hook_active": False, "last_assistant_message": s["text"]})[0]
    tid = f"toolu_{turn[0]:04d}"
    if k == "command": tool, given, resp = "Bash", {"command": s["text"], "description": ""}, {"stdout": s.get("out", ""), "stderr": "", "interrupted": False, "isImage": False}
    elif k == "write": tool, given, resp = "Write", {"file_path": WS + "/" + s["path"], "content": s["text"]}, {"type": "create", "filePath": WS + "/" + s["path"], "content": s["text"]}
    else: tool, given, resp = "Read", {"file_path": WS + "/" + s["path"]}, {"type": "text", "file": {"filePath": WS + "/" + s["path"], "content": s.get("text", ""), "numLines": s.get("text", "").count("\n") + 1, "startLine": 1, "totalLines": s.get("text", "").count("\n") + 1}}
    if k == "read" and s.get("text"): put(given["file_path"], s["text"])
    rows, stop, ev = fire("PreToolUse", {"tool_name": tool, "tool_input": given, "tool_use_id": tid})
    say("assistant", [{"type": "tool_use", "id": tid, "name": tool, "input": given}])
    if stop:
        say("user", [{"type": "tool_result", "tool_use_id": tid, "is_error": True, "content": next(r["text"] for r in rows if r["v"] in ("refuse", "ask"))}]); return rows
    if k == "write": put(given["file_path"], s["text"])
    failed = s.get("fail")
    if failed: more, _, ev = fire("PostToolUseFailure", {"tool_name": tool, "tool_input": given, "tool_use_id": tid, "error": s.get("out", "Exit code 1"), "is_interrupt": False})
    else:
        before = size(resp); more, _, ev = fire("PostToolUse", {"tool_name": tool, "tool_input": given, "tool_response": resp, "tool_use_id": tid})
        for r in more:
            if r["v"] in ("swap", "lost"): r["from"], r["to"] = before, size(r["new"]); r["new"] = str(r["new"].get("stdout", "") if isinstance(r["new"], dict) else r["new"])[:1500]
    say("user", [{"type": "tool_result", "tool_use_id": tid, **({"is_error": True} if failed else {}), "content": s.get("out", "") or s.get("text", "")[:2000]}])
    return rows + more


# ---- flows: GHM's own flow.py, run in the page ------------------------------------------------------------
FLOWS = "/ghm/loadout/skills/flow/flow-blocks"
REPO = "/flows"
runner = []


def flow_lib(lib):
    """GHM's flow.py with its blocks and flows, loaded as it stands."""
    for n, t in lib["blocks"].items(): put(f"{FLOWS}/blocks/{n}.md", t)
    for n, t in lib["flows"].items(): put(f"{FLOWS}/flows/{n}.flow", t)
    put(FLOWS + "/flow.py", lib["py"])
    F = types.ModuleType("ghm_flow"); F.__file__ = FLOWS + "/flow.py"
    exec(compile(lib["py"], F.__file__, "exec"), F.__dict__)
    runner[:] = [F]


def flow_write(F, repo, f):
    """The flow as GHM's files: <repo>/.claude/flow/{flows,blocks}. A step with snap-ons becomes a block of its own.
    Returns (text, new blocks, path of each program line)."""
    from pathlib import Path
    home, made = Path(repo) / ".claude" / "flow", {}
    for sub in ("blocks", "flows"): shutil.rmtree(home / sub, ignore_errors=True) if repo == REPO else None; (home / sub).mkdir(parents=True, exist_ok=True)
    def keep(n, t): made[n] = t; (home / "blocks" / (n + ".md")).write_text(t, encoding="utf-8")
    for n, t in (f.get("own") or {}).items(): keep(n, t)

    def snapped(s):
        if not s.get("snap"): return s["n"]
        n, i, b = s["n"] + "-with-" + "-".join(x["id"] for x in s["snap"])[:40].strip("-"), 2, F.block(Path(repo), s["n"])
        if not b: return s["n"]
        text = re.sub(r"(?m)^name:.*$", "name: " + n, b["path"].read_text(encoding="utf-8"), count=1).rstrip()
        text += "\n" + "".join("\n" + x["line"] for x in s["snap"]) + "\n"
        while made.get(n, text.replace(n, n)) != text: n, i = f"{n}-{i}", i + 1; text = re.sub(r"(?m)^name:.*$", "name: " + n, text, count=1)
        keep(n, text); return n

    def real(gate, body):
        return next((snapped(s) for s in body if s["t"] == "b" and s["n"] == gate), None) or next((r for s in body if s["t"] == "loop" for r in [real(gate, s["body"])] if r != gate), gate)

    def walk(steps, pad, path):
        lines, at = [], []
        for i, s in enumerate(steps):
            p = path + [i]
            if s["t"] == "loop":
                more, inner = walk(s["body"], pad + "  ", p)
                gate, _, exits = s["until"].partition(":")
                lines += [f"{pad}loop max={s['max']} until={real(gate, s['body'])}:{exits}"] + more; at += [p] + inner + [p]
            elif s["t"] == "use": lines.append(f"{pad}use {s['n']}"); at += [p] * len(F.flatten(F.parse(Path(repo), s["n"])[1]))
            else: lines.append(pad + " ".join([snapped(s)] + [f'{k}="{str(v).replace(chr(34), "")}"' if re.search(r"[\s'\\]", str(v)) else f"{k}={v}" for k, v in (s.get("args") or {}).items() if v != ""])); at.append(p)
        return lines, at
    lines, at = walk(f["steps"], "", [])
    head = ["# made in GHM modular", "goal: " + (" ".join((f.get("goal") or "").split()) or "(give one with --goal)")]
    cap = " ".join(f"{k}={v}" for k, v in (f.get("budget") or {}).items() if v)
    text = "\n".join(head + (["budget: " + cap] if cap else []) + lines) + "\n"
    (home / "flows" / (f["n"] + ".flow")).write_text(text, encoding="utf-8")
    return text, made, at


def flow_look(F, f):
    """What GHM's own check says of the flow, its price, and which step hands which file to which."""
    from pathlib import Path
    text, made, at = flow_write(F, REPO, f); bad = F.faults(Path(REPO), f["n"]); _, steps, _ = F.parse(Path(REPO), f["n"])
    try: prog = F.flatten(steps)
    except ValueError: prog = []
    wires, left = [], {}
    for i, op in enumerate(prog):
        b = F.block(Path(REPO), op["name"]) if op["op"] == "block" else None
        if not b: continue
        for x in b["in"]:
            if x not in ("goal", "last", "on") and re.search(r"[./]", x): wires.append({"file": x, "to": at[i], "from": left.get(x), "name": b["file"]})
        for x in b["out"]: left[x] = at[i]
    try: cost = F.price(Path(REPO), steps)
    except ValueError: cost = 0
    return {"text": text, "made": made, "faults": bad, "price": cost, "wires": wires}


def flow_state(F, st, at):
    from pathlib import Path
    on = st["status"] == "running"; op = st["prog"][st["pc"]] if on else {}; b = F.block(Path(REPO), op["name"]) if on else {}
    now, most = F.round_of(st) if on else (0, 0)
    return {"status": st["status"], "at": at[st["pc"]] if on else None, "name": op.get("name"), "kind": b.get("kind"), "exits": b.get("exits", []), "round": now, "max": most, "steps": st["steps"],
            "say": F.instructions(Path(REPO), st).rsplit("\n-- when finished", 1)[0].partition("\n")[2] if on else "", "log": F.history(Path(REPO), st)}


def flow(q):
    from pathlib import Path
    if q.get("lib"): flow_lib(q["lib"])
    if not runner: return {"error": "no lib"}
    F = runner[0]; os.makedirs(REPO, exist_ok=True); os.chdir(REPO); keep = sys.stdout; sys.stdout = io.StringIO()
    try:
        if q["op"] == "look": return flow_look(F, q["flow"])
        if q["op"] == "start":
            shutil.rmtree(REPO + "/.flow", ignore_errors=True); _, _, at = flow_write(F, REPO, q["flow"])
            st = F.start(Path(REPO), q["flow"]["n"], q["flow"].get("goal", "")); runner[1:] = [at]; return flow_state(F, st, at)
        st = F.load(Path(REPO)); b = F.block(Path(REPO), st["prog"][st["pc"]]["name"]); room = Path(REPO, ".flow", st["id"])
        for o in b["out"]:   # a walk makes no real work, so the file a step should leave is a stand-in
            p = room / o
            if o.endswith("/"): p.mkdir(parents=True, exist_ok=True)
            else: p.parent.mkdir(parents=True, exist_ok=True); p.write_text("a stand-in\n")
        F.record(Path(REPO), st, q.get("exit", ""), q.get("note", "")); return flow_state(F, st, runner[1])
    except SystemExit as e: return {"error": str(e.code)}
    finally: sys.stdout = keep


def api(text):
    q = json.loads(text)
    try:
        if q["do"] == "flow": return json.dumps(flow(q), default=str)
        if q["do"] == "build": build(q["mods"]); return json.dumps({"ok": True})
        if q["do"] == "play":
            build(q["mods"]); 
            for p in q.get("pre", []): step(p)
            return json.dumps({"rows": step(q["step"])}, default=str)
        return json.dumps({"rows": step(q["step"])}, default=str)
    except BaseException: return json.dumps({"error": traceback.format_exc()[-1500:]})
