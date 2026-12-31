"""Runs GithubMaster's own hook scripts the way Claude Code does: the event's JSON on stdin, the answer read from
stdout, stderr and the exit code. The scripts are GHM's, unchanged except for the knobs the player turns."""
import datetime, builtins, contextlib, glob, importlib, io, json, os, re, shlex, shutil, subprocess, sys, tempfile, time, traceback, types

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
    if isinstance(args, str) and kw.get("input") and ".claude/hooks/" in args and dict(kw.get("env") or {}).get("CLAUDE_PROJECT_DIR", WS) != WS:      # a hook of a copy of the project
        home = kw["env"]["CLAUDE_PROJECT_DIR"]; return python(shlex.split(args.replace("${CLAUDE_PROJECT_DIR}", home).replace("$CLAUDE_PROJECT_DIR", home)), home, dict(kw["env"]), kw, True)
    if isinstance(args, str) and kw.get("input") and ".claude/hooks/" in args:      # a hook that runs other hooks, as flow.mod does
        got = one(args, json.loads(kw["input"])) or (1, "", "")
        d = Done(args, got[1], got[0], True); d.stderr = got[2]
        return d
    name = os.path.basename(argv[0]).split(".")[0] if argv else ""
    cwd, env = str(kw.get("cwd") or os.getcwd()), dict(kw.get("env") or os.environ)
    if deep and (kw.get("shell") or name in ("sh", "bash") and "-c" in argv):
        rc, out, err = shell(args if isinstance(args, str) else argv[argv.index("-c") + 1], cwd, env, kw.get("input") or "")
        d = Done(args, out + (err if kw.get("stderr") == subprocess.STDOUT else ""), rc, text); d.stderr = err if text else err.encode()
    elif deep and (name.startswith("python") or argv and argv[0] == sys.executable): d = python(argv, cwd, env, kw, text)
    elif deep and name == "cat": d = Done(args, *shell(" ".join(map(shlex.quote, argv)), cwd, env)[1::-1], text)
    elif name in env.get("PRETEND", "").split(): d = Done(args, name + " 1.0\n" if "--version" in argv else "", 0, text)
    elif name != "git": raise FileNotFoundError(2, "not on this phone", argv[0] if argv else "")
    elif deep:
        import minigit
        if not os.path.isdir(cwd): raise FileNotFoundError(2, "No such file or directory", cwd)
        out, err, rc = minigit.main(argv[1:], cwd, env)
        d = Done(args, out, rc, True)
        if not text: d.stdout = out.encode("utf-8", "surrogateescape")
        d.stderr = err if text else err.encode()
        if kw.get("universal_newlines") or text: d.stdout = d.stdout.encode("utf-8", "surrogateescape").decode("utf-8", kw.get("errors") or "replace")
    else: d = Done(args, *fake_git(argv[1:]), text)
    for k in ("stdout", "stderr"):
        to = kw.get(k)
        if hasattr(to, "write"): to.write(getattr(d, k)); setattr(d, k, None)
    if kw.get("check"): d.check_returncode()
    return d


deep = False    # a program was asked for: git keeps real history and python runs python. Hooks keep the quick answers.
depth = [0]


def python(argv, cwd, env, kw, text):
    """`python script.py args`, run here, one at a time, as if it were a program of its own."""
    a = argv[1:]
    while a and a[0] in ("-S", "-B", "-I", "-E", "-s", "-u", "-SB", "-X", "-W"): a = a[2:] if a[0] in ("-X", "-W") else a[1:]
    given = kw.get("input"); given = given if given is not None else kw["stdin"].read() if hasattr(kw.get("stdin"), "read") else ""
    given = given.decode("utf-8", "replace") if isinstance(given, bytes) else given
    if depth[0] > 6: raise RecursionError("programs too deep")
    keep, was = os.environ.copy(), os.getcwd(); os.environ.clear(); os.environ.update(env); depth[0] += 1
    try:
        if a and a[0] == "-c": got = program("-c", a[2:], given, cwd, a[1])
        elif a and a[0] == "-m":
            if a[1:2] == ["unittest"]: a = a[:2] + [x[:-3].replace("/", ".") if x.endswith(".py") else x for x in a[2:]]
            import importlib.util; os.chdir(cwd); ahead = [cwd, *filter(None, env.get("PYTHONPATH", "").split(":"))]; sys.path[:0] = ahead; importlib.invalidate_caches(); sp = importlib.util.find_spec(a[1]); sp = importlib.util.find_spec(a[1] + ".__main__") if sp and sp.submodule_search_locations else sp; del sys.path[:len(ahead)]
            got = program(sp.origin, a[2:], given, cwd, sp.loader.get_source(sp.name), cwd, sp.parent) if sp else (1, "", f"No module named {a[1]}")
        elif not a or a[0] == "-": got = program("<stdin>", a[1:], "", cwd, given)
        elif a[0] == "--version": got = 0, "Python 3.12.7\n", ""
        elif not os.path.isfile(os.path.join(cwd, a[0])): got = 2, "", f"can't open file '{a[0]}'"
        else: got = program(os.path.join(cwd, a[0]), a[1:], given, cwd)
    finally: depth[0] -= 1; os.environ.clear(); os.environ.update(keep); os.chdir(was)
    d = Done(argv, got[1] + (got[2] if kw.get("stderr") == subprocess.STDOUT else ""), got[0], text)
    d.stderr = got[2] if text else got[2].encode()
    return d


def small_ls(a, cwd):
    names = [x for x in a if x[0] != "-"] or ["."]; long = any("R" in x for x in a if x[0] == "-"); out = []
    for n in names:
        p = os.path.join(cwd, n)
        if os.path.isfile(p): out.append(n); continue
        for d, ds, fs in os.walk(p) if long else [(p, [], sorted(x for x in os.listdir(p) if x[0] != "."))]:
            ds[:] = [x for x in ds if x[0] != "." and x != "__pycache__"]; out += [os.path.relpath(os.path.join(d, f), cwd) if long else f for f in fs if f != "__pycache__"]
    return "\n".join(out) + "\n", 0


def small_grep(a, cwd):
    flags = "".join(x[1:] for x in a if x[0] == "-" and x[1:2] != "-"); rest = [x for x in a if x[0] != "-"]; look = re.compile(rest[0].replace("\\|", "|"), re.I if "i" in flags else 0); hit = []
    files = []
    for n in rest[1:] or ["."]:
        p = os.path.join(cwd, n); files += [p] if os.path.isfile(p) else [os.path.join(d, f) for d, _, fs in os.walk(p) for f in fs if "/." not in d[len(cwd):] and "__pycache__" not in d]
    for f in files:
        try: L = open(f, encoding="utf-8").read().splitlines()
        except (OSError, UnicodeDecodeError): continue
        n = os.path.relpath(f, cwd); got = [(i, x) for i, x in enumerate(L, 1) if bool(look.search(x)) != ("v" in flags)]
        if "l" in flags: hit += [n] if got else []
        else: hit += [(f"{n}:" if len(files) > 1 else "") + (f"{i}:" if "n" in flags else "") + x for i, x in got]
    return "\n".join(hit) + ("\n" if hit else ""), 0 if hit else 1


def small_mv(a, cwd):
    a = [os.path.join(cwd, x) for x in a if x[0] != "-"]; shutil.move(a[0], a[1]); return "", 0


def small_cp(a, cwd):
    a = [os.path.join(cwd, x) for x in a if x[0] != "-"]; shutil.copytree(a[0], a[1], dirs_exist_ok=True) if os.path.isdir(a[0]) else shutil.copy(a[0], a[1]); return "", 0


def small_rm(a, cwd):
    for x in a:
        p = os.path.realpath(os.path.join(cwd, x))
        if x[0] == "-": continue
        if not p.startswith(WS + "/"): raise OSError("outside the practice project")
        shutil.rmtree(p) if os.path.isdir(p) else os.remove(p)
    return "", 0


def small_mkdir(a, cwd):
    for x in a:
        if x[0] != "-": os.makedirs(os.path.join(cwd, x), exist_ok=True)
    return "", 0


def small_part(end):
    def cut(a, cwd):
        n = next((int(re.sub(r"\D", "", x)) for x in a if re.fullmatch(r"-n?\d+", x)), None) or (int(a[a.index("-n") + 1]) if "-n" in a else 10)
        L = open(os.path.join(cwd, a[-1]), encoding="utf-8").read().splitlines(True); return "".join(L[-n:] if end else L[:n]), 0
    return cut


SMALL = {"ls": small_ls, "grep": small_grep, "mv": small_mv, "cp": small_cp, "rm": small_rm, "mkdir": small_mkdir, "head": small_part(0), "tail": small_part(1), "pwd": lambda a, cwd: (cwd + "\n", 0),
         "find": lambda a, cwd: small_ls(["-R", *a[:1]], cwd), "wc": lambda a, cwd: (f"{len(open(os.path.join(cwd, a[-1]), encoding='utf-8').read().splitlines())} {a[-1]}\n", 0)}


def shell(text, cwd, env, given=""):
    """The small part of a shell that checks use: commands joined by && || ; with echo, cat, true, false and exit."""
    out = err = ""; rc = 0; go = True
    lex = shlex.shlex(text.replace("2>&1", " ").replace("\n", " ; "), posix=False, punctuation_chars=";&|"); lex.whitespace_split = True; lex.commenters = ""; parts = [""]
    for w in lex:
        if w in ("&&", "||", ";"): parts += [w, ""]
        else: parts[-1] += " " + w
    for part in parts:
        part = part.strip()
        if part == "&&": go = rc == 0; continue
        if part == "||": go = rc != 0; continue
        if part in (";", ""): go = True if part else go; continue
        if not go: continue
        links, into = [x.strip() for x in part.split(" | ")], re.search(r"(?<![\d&>])(>>?)\s*([\w./-]+)$", part)
        if len(links) > 1 or into and into.group(2) != "/dev/null":      # a pipe, or output into a file
            if into: links[-1] = links[-1][:links[-1].rindex(into.group(1))].strip()
            told = None; pipe = "/tmp/_pipe"
            for x in links:
                if told is not None:
                    put(pipe, told); x = f"{x} {pipe}" if x.split()[0] in ("grep", "head", "tail", "wc", "cat") else x
                    if x.split()[0] == "sort": rc, told = 0, "".join(sorted(told.splitlines(True), reverse="-r" in x)); continue
                    if x.split()[0] == "uniq": rc, told = 0, "".join(l for i, l in enumerate(told.splitlines(True)) if not i or l != told.splitlines(True)[i - 1]); continue
                rc, told, e = shell(x, cwd, env); err += e; told = told.replace(" " + pipe, "")
            if into:
                p = os.path.join(cwd, into.group(2))
                if not os.path.realpath(p).startswith((WS, "/tmp", HOME)): err += "outside the practice project\n"; rc = 1; continue
                was = open(p, encoding="utf-8").read() if into.group(1) == ">>" and os.path.exists(p) else ""; put(p, was + told)
            else: out += told
            continue
        part = re.sub(r"'[^']*'|\$\{?(\w+)\}?", lambda m: env.get(m[1], "") if m[1] else m[0], part)
        a = shlex.split(part); quiet = [x for x in a if re.match(r"\d?>", x)]; a = [x for x in a if x not in quiet]
        while a and re.match(r"\w+=", a[0]): k, _, v = a.pop(0).partition("="); env = {**env, k: v}
        if not a: continue
        if a[0] == "exit": return int(a[1]) if len(a) > 1 else rc, out, err
        if a[0] in ("true", ":"): rc = 0
        elif a[0] == "false": rc = 1
        elif a[0] == "echo": out += " ".join(a[1:]) + "\n"; rc = 0
        elif a[0] == "cat":
            try: out += "".join(open(os.path.join(cwd, x), encoding="utf-8").read() for x in a[1:]); rc = 0
            except OSError as e: err += f"cat: {e}\n"; rc = 1
        elif a[0] in SMALL:
            try: o, rc = SMALL[a[0]](a[1:], cwd); out += o
            except (OSError, IndexError, re.error) as e: err += f"{a[0]}: {e}\n"; rc = 1
        elif a[0] == "cd": cwd = os.path.join(cwd, a[1]); rc = 0
        else:
            try: d = run(a, cwd=cwd, env=env, text=True, **({"input": given} if given else {})); given = ""; out += d.stdout or ""; err += d.stderr or ""; rc = d.returncode
            except FileNotFoundError: err += f"{a[0]}: not found\n"; rc = 127
    return rc, out, err


def begin(th):
    """A thread, run to its end where it starts. Deck's heartbeat has no end, so it does not start."""
    th._started.set(); th._is_stopped = True
    if getattr(th._target, "__name__", "") != "beat": th.run()


class Now:
    """A thread pool where there are no threads: each job is done when it is given."""
    def __init__(self, *a, **k): pass
    def submit(self, f, *a, **k):
        import concurrent.futures as c; x = c.Future()
        try: x.set_result(f(*a, **k))
        except Exception as e: x.set_exception(e)
        return x
    def map(self, f, *a, **k): return [f(*x) for x in zip(*a)]
    def shutdown(self, *a, **k): pass
    def __enter__(self): return self
    def __exit__(self, *a): pass


def install_shims():
    sys.executable = "/usr/bin/python3"
    subprocess.run = run
    import threading, concurrent.futures as c; threading.Thread.start = begin; c.ThreadPoolExecutor = Now      # one job at a time: a page has no threads
    subprocess.check_output = lambda a, **k: run(a, **{**k, "check": True}).stdout
    subprocess.call = lambda a, **k: run(a, **k).returncode
    subprocess.check_call = lambda a, **k: run(a, **{**k, "check": True}).returncode

    class P:
        def __init__(self, a, **k):
            self.args, self.stdin = a, None; r = run(a, **{**k, "stdout": k.get("stdout") if hasattr(k.get("stdout"), "write") else None}); self.returncode, self._o, self.pid = r.returncode, r.stdout, 1
            self.stdout = io.StringIO(r.stdout) if isinstance(r.stdout, str) else io.BytesIO(r.stdout); self.stderr = None
        def communicate(self, *a, **k): return self._o, type(self._o)()
        def wait(self, *a, **k): return self.returncode
        def poll(self): return self.returncode
        def kill(self): pass
        def __enter__(self): return self
        def __exit__(self, *a): pass
    class Batch(P):
        """`git cat-file --batch`, which answers each line as it is asked."""
        def __init__(self, a, **k):
            self.args, self.returncode, self.pid, self.a, self.cwd, self.buf = a, 0, 1, list(a), k.get("cwd"), b""; self.stdin = self.stdout = self; self.stderr = None
        def write(self, b):
            import minigit
            for n in (b if isinstance(b, bytes) else b.encode()).decode("utf-8", "surrogateescape").splitlines():
                c = [x for x in self.a[1:] if not x.startswith("--batch")]
                sha, _, rc = minigit.main([*c[:c.index("cat-file")], "rev-parse", n], self.cwd or os.getcwd(), {}); kind = minigit.main([*c, "-t", n], self.cwd or os.getcwd(), {})[0].strip() if not rc else ""
                d = minigit.main([*c, "-p", n], self.cwd or os.getcwd(), {})[0].encode("utf-8", "surrogateescape") if kind == "blob" else b""
                self.buf += f"{sha.strip()} {kind} {len(d)}\n".encode() + ((d + b"\n") if "--batch" in self.a else b"") if kind else f"{n} missing\n".encode()
        def flush(self): pass
        def close(self): pass
        def readline(self): a, s, b = self.buf.partition(b"\n"); self.buf = b; return a + s
        def read(self, n=-1): n = len(self.buf) if n < 0 else n; a, self.buf = self.buf[:n], self.buf[n:]; return a
    subprocess.Popen = lambda a, **k: (Batch if deep and "cat-file" in a and any(x.startswith("--batch") for x in a) and "input" not in k and k.get("stdin") == subprocess.PIPE else P)(a, **k)
    shutil.which = lambda n, *a, **k: "/usr/bin/" + n if n == "git" or deep and n in ("python", "python3", "cat") or n in os.environ.get("PRETEND", "").split() else None
    def leave(code=0): raise SystemExit(code)
    os._exit = leave
    os.link = lambda a, b, **k: shutil.copyfile(a, b)
    import _thread; _thread.start_new_thread = lambda *a, **k: 0      # only watchdogs use it here
    os.environ.update(HOME=HOME, CLAUDE_PROJECT_DIR=WS, GHM_DATA=HOME + "/.githubmaster", GHM_OWNER="you", USER="you", TZ="UTC", CLAUDE_CODE_SESSION_ID=SID)


def put(path, text):
    os.makedirs(os.path.dirname(path) or "/", exist_ok=True)
    with open(path, "w", encoding="utf-8") as f: f.write(text)


size_now = [24000, "claude-opus-5-6"]      # what Claude has read so far, in tokens, and which Claude
wait_for = [0]
yes = [False]             # True while a step runs that the person has said yes to: a hook that asks has its answer
asis = [False]            # True while an old recording is played: what was done then stays done, whatever a hook says now


def say(kind, content):
    """One transcript line, in Claude Code's shape: hooks read this file to see what was done."""
    row = {"type": kind, "sessionId": SID, "cwd": WS, "uuid": f"u{time.time_ns()}", "timestamp": time.strftime("%Y-%m-%dT%H:%M:%S.000Z", time.gmtime()),
           "message": {"role": kind, "content": content}}
    if kind == "assistant":
        row["message"].update(id=f"msg_{turn[0]}", model=size_now[1], usage={"input_tokens": 1200, "output_tokens": 80, "cache_read_input_tokens": size_now[0], "cache_creation_input_tokens": 900})
    with open(TR, "a", encoding="utf-8") as f: f.write(json.dumps(row) + "\n")


TR = HOME + "/.claude/projects/-ws/" + SID + ".jsonl"


def look_first():
    """Claude says it is done after doing something. A reply sent on its own gets one look at a file before it, so hooks
    that judge a report only after a turn in which something ran see such a turn."""
    for line in reversed(open(TR, encoding="utf-8").read().splitlines()):
        try: row = json.loads(line)
        except ValueError: continue
        if not isinstance(row, dict) or row.get("type") != "user": continue
        held = (row.get("message") or {}).get("content")
        if isinstance(held, list) and any(x.get("type") == "tool_result" for x in held): return
        break
    tid, path = f"toolu_{turn[0]:04d}", WS + "/README.md"
    say("assistant", [{"type": "tool_use", "id": tid, "name": "Read", "input": {"file_path": path}}])
    say("user", [{"type": "tool_result", "tool_use_id": tid, "content": "# My project\n"}])


def later(hours):
    """Time passes: every file and note gets that much older."""
    t = hours * 3600
    old = lambda m: (datetime.datetime.fromisoformat(m.group(0)) - datetime.timedelta(hours=hours)).isoformat()
    for root in (HOME, WS, tempfile.gettempdir()):
        for d, ds, fs in os.walk(root):
            ds[:] = [x for x in ds if not (d == WS + "/.git" and x in ("objects", "refs", "logs", "info", "hooks"))]
            for f in fs:
                if d == WS + "/.git" and f in ("index", "HEAD", "config"): continue
                p = os.path.join(d, f)
                try:
                    st = os.stat(p)
                    if f.rsplit(".", 1)[-1] not in ("py", "md") and st.st_size < 2e6 and root != WS or ("/.claude/" in p or "/.git/" in p) and not p.endswith((".py", ".md")):
                        x = open(p, encoding="utf-8").read()
                        y = re.sub(r"\b20\d\d-\d\d-\d\dT\d\d:\d\d:\d\d", old, x); y = re.sub(r"\b1[789]\d{8}(?=\b|\.)", lambda m: str(int(int(m.group(0)) - t)), y)
                        if y != x: put(p, y)
                    os.utime(p, (st.st_atime - t, st.st_mtime - t))
                except (OSError, UnicodeError, ValueError): pass


def build(spec):
    """spec: [{name, files:{path:text}, hooks:[[event, matcher, command]], deny:[rule]}] in patch order."""
    global mods; size_now[:] = 24000, "claude-opus-5-6"; wait_for[0] = 0
    for d in (WS, HOME): shutil.rmtree(d, ignore_errors=True)
    for p in glob.glob(tempfile.gettempdir() + "/*"): shutil.rmtree(p, ignore_errors=True) if os.path.isdir(p) else os.remove(p)   # modules keep notes here
    os.chdir("/"); os.makedirs(WS + "/.git/info"); os.makedirs(HOME + "/.claude")
    put(WS + "/.git/HEAD", "ref: refs/heads/work\n"); put(WS + "/README.md", "# My project\n"); put(WS + "/app.py", "def hello():\n    return 'hello'\n"); put(TR, "")
    seen, settings = {}, {"hooks": {}, "permissions": {"deny": []}}
    for m in spec:
        for p, t in m["files"].items():
            if p == ".mcp.json" and p in seen: t = json.dumps({"mcpServers": {**json.loads(seen[p])["mcpServers"], **json.loads(t)["mcpServers"]}}, indent=2)      # several connectors, one file
            if p in seen and seen[p] != t and (p.startswith("config/") or p == ".gitignore"):
                t = seen[p] + "".join(l + "\n" for l in t.splitlines() if l not in seen[p].splitlines())
            seen[p] = t
        for e, mt, c in m["hooks"]: settings["hooks"].setdefault(e, []).append({"matcher": mt, "hooks": [{"type": "command", "command": c}]})
        settings["permissions"]["deny"] += m.get("deny", [])
        for k, v in (m.get("set") or {}).items(): settings[k] = {**settings[k], **v} if isinstance(v, dict) and isinstance(settings.get(k), dict) else v
    for p, t in seen.items(): put(WS + "/" + p, t)
    put(WS + "/.claude/settings.json", json.dumps(settings))
    mods = spec
    if any(m.get("far") for m in spec):
        import minigit
        shutil.rmtree(WS + "/.git"); minigit.main(["init", "-b", "work"], WS, {}); demo()
        for p, t in seen.items(): put(WS + "/" + p, t)
        minigit.main(["add", "-A"], WS, {}); minigit.main(["commit", "-m", "the harness"], WS, {})
        for m in spec:
            for p, a in m.get("pre") or []: one(f"python {p} " + " ".join(a), {}, m.get("env"), True)


def one(command, event, env=None, far=False):
    """One hook script, run as its own program. far: it lives outside the project or starts programs, so git and python are real."""
    global deep
    if command.startswith("rtk hook"): return rtk(event)
    m = re.search(r'"?((?:\$CLAUDE_PROJECT_DIR|/ws|/ghm|/lib)/[^"\s]+\.py)"?\s*([^|;&]*)', command)
    if not m: return None
    was, deep, keep = deep, deep or far, os.environ.copy()
    if far: import threading, concurrent.futures as c; start, threading.Thread.start = threading.Thread.start, begin; pool, c.ThreadPoolExecutor = c.ThreadPoolExecutor, Now
    os.environ.update(env or {})
    try: return program(m.group(1).replace("$CLAUDE_PROJECT_DIR", WS), [a.replace("$CLAUDE_PROJECT_DIR", WS) for a in shlex.split(m.group(2))], json.dumps(event))
    finally:
        deep = was; os.environ.clear(); os.environ.update(keep)
        if far: threading.Thread.start = start; c.ThreadPoolExecutor = pool


def rtk(event):
    """A stand-in for the rtk program, which a page cannot start: it puts rtk in front of the commands rtk knows."""
    c = event.get("tool_input", {}).get("command", "")
    if not re.match(r"(git|ls|cat|grep|find|npm|cargo|pytest|docker|gh)\b", c): return 0, "", ""
    return 0, json.dumps({"hookSpecificOutput": {"hookEventName": "PreToolUse", "updatedInput": {**event["tool_input"], "command": "rtk " + c}}}), ""


def program(path, args, given="", cwd=WS, src=None, here=None, pkg=None):
    argv = [path] + list(args)
    if src is None:
        with open(path, encoding="utf-8") as f: src = f.read()
    here = here or os.path.dirname(path)
    ours = lambda k: (f := str(getattr(sys.modules[k], "__file__", ""))).startswith((WS, "/tmp", "/ghm", "/lib/") if deep else (WS, "/ghm")) and not f.startswith("/lib/python")
    aside = {k: sys.modules.pop(k) for k in list(sys.modules) if k != "__main__" and ours(k)} if deep else {}      # a program of its own starts with nothing imported
    if deep: importlib.invalidate_caches()
    keep = sys.argv, sys.path[:], sys.stdin, sys.stdout, sys.stderr, os.environ.copy(), set(sys.modules)
    out, err = io.TextIOWrapper(io.BytesIO(), "utf-8", write_through=True), io.TextIOWrapper(io.BytesIO(), "utf-8", write_through=True)
    sys.argv, sys.path[:0], rc = argv, [here, *filter(None, os.environ.get("PYTHONPATH", "").split(":"))], 0
    sys.stdin, sys.stdout, sys.stderr = io.TextIOWrapper(io.BytesIO(given.encode()), "utf-8"), out, err
    os.chdir(cwd)
    main = types.ModuleType("__main__"); main.__file__ = path; main.__builtins__ = builtins; main.__package__ = pkg; old = sys.modules["__main__"]; sys.modules["__main__"] = main
    import atexit; last = []; reg, atexit.register = atexit.register, lambda f, *a, **k: last.append((f, a, k)) or f
    try:
        if codes.get(path, ("",))[0] != src: codes[path] = src, compile(src, path, "exec")
        exec(codes[path][1], main.__dict__)
    except SystemExit as e:
        rc = e.code if isinstance(e.code, int) else 0 if e.code is None else 1
        if isinstance(e.code, str): err.write(e.code)
    except BaseException as e:          # as python itself would say it: without the lines of this page's own engine
        rc, tb = 1, e.__traceback__
        while tb and tb.tb_frame.f_code.co_filename == "<exec>": tb = tb.tb_next
        said = traceback.format_exception(type(e), e, tb); err.write("".join(x for x in said if not x.startswith('  File "<exec>"')))
    finally:
        atexit.register = reg
        for f, a, k in reversed(last):
            try: f(*a, **k)
            except BaseException: pass
        sys.modules["__main__"] = old
        sys.argv, sys.path[:], sys.stdin, sys.stdout, sys.stderr = keep[0], keep[1], keep[2], keep[3], keep[4]
        os.environ.clear(); os.environ.update(keep[5])
        for k in set(sys.modules) - keep[6]:
            if ours(k): del sys.modules[k]
        sys.modules.update(aside)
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
    except ValueError: return {"v": "say", "text": out} if event in ("SessionStart", "UserPromptSubmit", "PreCompact") else {"v": "quiet", "text": ""}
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
            got = one(c, ev, m.get("env"), m.get("far"))
            if got is None: continue
            r = read(*got, event)
            if yes[0] and r["v"] == "ask": r.update(v="quiet", text="You said yes.")
            r.update(m=m["name"], e=event, ms=round((time.perf_counter() - t) * 1000, 1)); rows.append(r)
            if r["v"] in ("refuse", "ask"): stop = True
            if r["v"] in ("swap", "rewrite"):
                if r["v"] in kept: kept[r["v"]].update(v="lost", by=m["name"])
                kept[r["v"]] = r
    return rows, stop, ev


def size(x): return len(x.get("stdout", "") if isinstance(x, dict) else str(x or ""))


def step(s):
    """One thing that happens in a session, sent through every hook that listens for it."""
    global deep
    k = s["k"]; turn[0] += 1; rows = []; yes[0] = bool(s.get("yes"))
    if k == "grow": size_now[0] = s["tokens"]; return rows
    if k == "later": later(s["hours"]); return rows
    if k == "env": os.environ.update(s["set"]); return rows
    if k == "bash":
        was, deep = deep, True
        try: shell(s["text"], WS, dict(os.environ)); return rows
        finally: deep = was; os.chdir("/")
    if k == "old": put(HOME + "/.claude/projects/-ws/" + s["id"] + ".jsonl", "".join(json.dumps(x) + "\n" for x in s["rows"])); return rows
    if k == "home": put(HOME + "/" + s["path"], s["text"]); return rows
    if k == "tool":
        who = {"agent_id": s["agent"], "agent_type": "Explore"} if s.get("agent") else {}; tid = f"toolu_{turn[0]:04d}"
        rows, stop, _ = fire("PreToolUse", {**who, "tool_name": s["name"], "tool_input": s.get("given", {}), "tool_use_id": tid}); say("assistant", [{"type": "tool_use", "id": tid, "name": s["name"], "input": s.get("given", {})}])
        if stop and not asis[0]: return rows
        out = s.get("out", ""); say("user", [{"type": "tool_result", "tool_use_id": tid, "content": out if isinstance(out, str) else json.dumps(out)}])
        return rows + (fire("PostToolUseFailure", {**who, "tool_name": s["name"], "tool_input": s.get("given", {}), "error": out, "tool_use_id": tid, "is_interrupt": False}) if s.get("fail") else fire("PostToolUse", {**who, "tool_name": s["name"], "tool_input": s.get("given", {}), "tool_response": out, "tool_use_id": tid}))[0]
    if k == "haiku": size_now[1] = "claude-haiku-5-5"; return rows
    if k == "slow": wait_for[0] = 130; return rows
    if k == "wire": mods.append({"name": "(yours)", "files": {}, "hooks": [[s["event"], "", s["cmd"]]], "far": 1}); x = json.load(open(WS + "/.claude/settings.json")); x.setdefault("hooks", {}).setdefault(s["event"], []).append({"hooks": [{"type": "command", "command": s["cmd"]}]}); put(WS + "/.claude/settings.json", json.dumps(x)); return rows
    if k == "pipe": program(WS + "/" + s["cmd"].split()[0], s["cmd"].split()[1:], s["text"]); return rows
    if k == "precompact": return fire("PreCompact", {"trigger": "auto", "custom_instructions": ""})[0]
    if k == "summary": put(TR, open(TR, encoding="utf-8").read() + json.dumps({"type": "user", "isCompactSummary": True, "sessionId": SID, "message": {"role": "user", "content": "This session is being continued. Working on the shop."}}) + "\n"); return rows
    if k == "file": put(WS + "/" + s["path"], s["text"]); return rows
    if k == "git": import minigit; minigit.main(shlex.split(s["text"]), WS, {}); return rows
    if k == "start": return fire("SessionStart", {"source": s.get("source", "startup")})[0]
    if k == "prompt":
        rows, _, _ = fire("UserPromptSubmit", {"prompt": s["text"]}); say("user", s["text"]); return rows
    if k == "reply":
        if not asis[0] and not s.get("real"): look_first()       # what a saved session holds is played as it was
        say("assistant", [{"type": "text", "text": s["text"]}])
        return fire("Stop", {"stop_hook_active": False, "last_assistant_message": s["text"]})[0]
    if k == "end": return fire("SessionEnd", {"reason": "prompt_input_exit"})[0]
    if k == "model":
        return fire("PreModelSwitch", {"from_model": "claude-opus-5-6", "to_model": "claude-haiku-5-5", "context_tokens": 184000, "prompt_cache_warm": True, "estimated_cache_write_usd": 1.15})[0]
    if k == "squeeze":
        rows = fire("PreCompact", {"trigger": "auto", "custom_instructions": ""})[0]
        say("user", "This session is being continued from a previous conversation. " + s["text"])
        return rows + fire("SessionStart", {"source": "compact"})[0]
    if k == "report":
        who = {"agent_id": "a1b2c3", "agent_type": s.get("type", "Explore")}; tr = HOME + "/.claude/projects/-ws/" + SID + "/subagents/agent-a1b2c3.jsonl"
        put(tr, json.dumps({"type": "assistant", "isSidechain": True, "agentId": "a1b2c3", "message": {"role": "assistant", "model": "claude-haiku-5-5", "content": [{"type": "text", "text": s["text"]}], "usage": {"input_tokens": 900, "output_tokens": 2600}}}) + "\n")
        rows, stop, _ = fire("SubagentStop", {**who, "agent_transcript_path": tr, "stop_hook_active": False, "last_assistant_message": s["text"]})
        if stop or any(r["v"] == "back" for r in rows): return rows
        more = fire("PostToolUse", {"tool_name": "Task", "tool_input": {"description": "look around", "prompt": "Look around", "subagent_type": who["agent_type"]}, "tool_response": {"content": [{"type": "text", "text": s["text"]}], "agentId": "a1b2c3", "totalTokens": 3500}, "tool_use_id": f"toolu_{turn[0]:04d}"})[0]
        return rows + more
    tid = f"toolu_{turn[0]:04d}"
    if k == "helper":
        given = {"description": s["text"][:40], "prompt": s["text"], "subagent_type": s.get("type", "Explore")}
        rows, stop, _ = fire("PreToolUse", {"tool_name": "Task", "tool_input": given, "tool_use_id": tid})
        say("assistant", [{"type": "tool_use", "id": tid, "name": "Task", "input": given}])
        return rows if stop and not asis[0] else rows + fire("SubagentStart", {"agent_id": "a1b2c3", "agent_type": given["subagent_type"], "agent_task": s["text"]})[0]
    if k == "command": tool, given, resp = "Bash", {"command": s["text"], "description": ""}, {"stdout": s.get("out", ""), "stderr": "", "interrupted": False, "isImage": False}
    elif k == "search": tool, given, resp = "Grep", {"pattern": s["text"], "path": WS, "output_mode": "content"}, {"mode": "content", "numFiles": 400, "content": s.get("out", ""), "numLines": s.get("out", "").count("\n") + 1}
    elif k == "edit":
        p = WS + "/" + s["path"]
        if not os.path.exists(p): put(p, s["old"])
        old = open(p, encoding="utf-8").read(); new = "".join(old.splitlines(True)[:s.get("keep", 3)]); s = {**s, "old": old, "text": new}; tool, given, resp = "Edit", {"file_path": WS + "/" + s["path"], "old_string": s["old"], "new_string": s["text"]}, {"filePath": WS + "/" + s["path"]}
    elif k == "write": tool, given, resp = "Write", {"file_path": WS + "/" + s["path"], "content": s["text"]}, {"type": "create", "filePath": WS + "/" + s["path"], "content": s["text"]}
    else: tool, given, resp = "Read", {"file_path": WS + "/" + s["path"]}, {"type": "text", "file": {"filePath": WS + "/" + s["path"], "content": s.get("text", ""), "numLines": s.get("text", "").count("\n") + 1, "startLine": 1, "totalLines": s.get("text", "").count("\n") + 1}}
    if k == "read" and s.get("text"): put(given["file_path"], s["text"])
    rows, stop, ev = fire("PreToolUse", {"tool_name": tool, "tool_input": given, "tool_use_id": tid})
    say("assistant", [{"type": "tool_use", "id": tid, "name": tool, "input": given}])
    if stop and not asis[0]:
        say("user", [{"type": "tool_result", "tool_use_id": tid, "is_error": True, "content": next(r["text"] for r in rows if r["v"] in ("refuse", "ask"))}]); return rows
    if k in ("write", "edit"): put(given["file_path"], s["text"])
    failed = s.get("fail")
    if failed: more, _, ev = fire("PostToolUseFailure", {"tool_name": tool, "tool_input": given, "tool_use_id": tid, "error": s.get("out", "Exit code 1"), "is_interrupt": False})
    else:
        before = size(resp); more, _, ev = fire("PostToolUse", {"tool_name": tool, "tool_input": given, "tool_response": resp, "tool_use_id": tid})
        for r in more:
            if r["v"] in ("swap", "lost"): r["from"], r["to"] = before, size(r["new"]); new = str(r["new"].get("stdout", "") if isinstance(r["new"], dict) else r["new"]); r["picked"] = len(re.findall(r"^\d+: ", new, re.M)); r["new"] = new[:1500]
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
    for p, text in (lib.get("duty") or {}).items():
        if not os.path.isfile("/ghm/" + p): put("/ghm/" + p, text)
    for t in lib["blocks"].values():        # a check's program that has not arrived yet: its name is enough to look a flow over
        for n in re.findall(r"(?m)^(?:run|gate): works ([\w-]+)", t):
            if not os.path.isfile(f"{FLOWS}/works/{n}.py"): put(f"{FLOWS}/works/{n}.py", "")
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
                lines += [f"{pad}loop max={s['max']} until={real(gate, s['body'])}:{exits}" + " else=stop" * bool(s.get("else"))] + more; at += [p] + inner + [p]
            elif s["t"] == "use": lines.append(f"{pad}use {s['n']}"); at += [p] * len(F.flatten(Path(repo), F.parse(Path(repo), s["n"])[1]))
            else: lines.append(pad + " ".join([snapped(s)] + [f'{k}="{str(v).replace(chr(34), "")}"' if re.search(r"[\s'\\]", str(v)) else f"{k}={v}" for k, v in (s.get("args") or {}).items() if v != ""])); at.append(p)
        return lines, at
    lines, at = walk(f["steps"], "", [])
    head = ["# made in GHM modular", "goal: " + (" ".join((f.get("goal") or "").split()) or "(give one with --goal)")]
    cap = " ".join(f"{k}={v}" for k, v in (f.get("budget") or {}).items() if v)
    head += [f"{k}: {' '.join(str(v).split())}" for k, v in (f.get("head") or {}).items() if v]
    text = "\n".join(head + (["budget: " + cap] if cap else []) + lines) + "\n"
    (home / "flows" / (f["n"] + ".flow")).write_text(text, encoding="utf-8")
    return text, made, at


def flow_look(F, f):
    """What GHM's own check says of the flow, its price, and which step hands which file to which."""
    from pathlib import Path
    text, made, at = flow_write(F, REPO, f); bad = F.faults(Path(REPO), f["n"]); _, steps, _ = F.parse(Path(REPO), f["n"])
    try: prog = F.flatten(Path(REPO), steps)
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
    return {"status": st["status"], "at": at[st["pc"]] if on else None, "name": op.get("name"), "kind": b.get("kind"), "exits": [] if b.get("gate") and REPO == WS else b.get("exits", []), "gate": b.get("gate", ""), "run": b.get("run", ""), "round": now, "max": most, "steps": st["steps"],
            "say": F.instructions(Path(REPO), st).rsplit("\n-- when finished", 1)[0].partition("\n")[2] if on else "", "log": F.history(Path(REPO), st)}


def flow(q):
    from pathlib import Path
    global REPO, deep
    REPO = WS if q.get("real") else "/flows"
    if q.get("lib"): flow_lib(q["lib"])
    if not runner: return {"error": "no lib"}
    F = runner[0]; F.told = F.__dict__.setdefault("told_", F.told) if q.get("real") else lambda *a: ""; os.makedirs(REPO, exist_ok=True); os.chdir(REPO); keep = sys.stdout; sys.stdout = io.StringIO()
    try:
        if q["op"] == "pick":       # GHM's own chooser: plain words to a workflow, no model
            sys.path.insert(0, FLOWS + "/works"); import choose
            ranked = choose.pick(Path(REPO), q["words"]); return {"sure": choose.sure(ranked, q["words"]), "near": [n for s, n in ranked[:3] if s >= choose.ASK]}
        if q["op"] == "look": return flow_look(F, q["flow"])
        if q["op"] == "start":
            shutil.rmtree(REPO + "/.flow", ignore_errors=True); _, _, at = flow_write(F, REPO, q["flow"])
            vals = {k: str(v) for k, v in (q["flow"].get("vals") or {}).items() if v}
            if not q.get("real"): vals = {**{n.split()[0]: "a-stand-in" for n in (q["flow"].get("head") or {}).get("needs", "").split(",") if n.strip()}, **vals}
            st = F.start(Path(REPO), q["flow"]["n"], q["flow"].get("goal", ""), sets=vals, guards="off"); runner[1:] = [at]
            if q.get("real"): deep = True; told = F.advance(Path(REPO), st); return {**flow_state(F, st, at), "told": told}
            return flow_state(F, st, at)
        st = F.load(Path(REPO)); b = F.block(Path(REPO), st["prog"][st["pc"]]["name"]); room = Path(REPO, ".flow", st["id"])
        for o in b["out"] if not q.get("real") else []:   # a walk makes no real work, so the file a step should leave is a stand-in
            p = room / o
            if o.endswith("/"): p.mkdir(parents=True, exist_ok=True)
            else: p.parent.mkdir(parents=True, exist_ok=True); p.write_text("a stand-in\n")
        if q.get("real"):       # the block's own gate is the judge, and a step the runner does itself is done by the runner
            deep = True; told = "\n".join(filter(None, [F.close(Path(REPO), st, "" if b.get("gate") else q.get("exit", ""), q.get("note", "")), F.advance(Path(REPO), st)]))
            return {**flow_state(F, st, runner[1]), "told": told, "moved": st["steps"]}
        F.record(Path(REPO), st, q.get("exit", ""), q.get("note", "")); return flow_state(F, st, runner[1])
    except SystemExit as e: return {"error": str(e.code)}
    finally: sys.stdout = keep


def act(s):
    """One action of a real run in the practice project: asked first, then done, then what came back passes the rack."""
    global deep
    k = s["k"]; turn[0] += 1; tid = f"toolu_{turn[0]:04d}"; p = os.path.realpath(os.path.join(WS, s.get("path") or "."))
    if k != "command" and not p.startswith((WS + "/", "/ghm/")) or k in ("write", "edit") and p.startswith("/ghm/"): return {"rows": [], "seen": "That path is outside the practice project.", "stopped": True}
    if k == "edit":
        try: old = open(p, encoding="utf-8").read()
        except OSError as e: return {"rows": [], "seen": str(e), "stopped": True}
        if old.count(s.get("old") or "\0") != 1: return {"rows": [], "seen": f"The text to replace is in {s['path']} {old.count(s.get('old') or chr(0))} times. It has to be there exactly once.", "stopped": True}
    tool, given = {"command": ("Bash", {"command": s.get("text", ""), "description": ""}), "write": ("Write", {"file_path": p, "content": s.get("text", "")}), "edit": ("Edit", {"file_path": p, "old_string": s.get("old", ""), "new_string": s.get("text", "")})}.get(k, ("Read", {"file_path": p}))
    rows, stop, ev = fire("PreToolUse", {"tool_name": tool, "tool_input": given, "tool_use_id": tid})
    say("assistant", [{"type": "tool_use", "id": tid, "name": tool, "input": given}])
    if stop:
        why = next(r["text"] for r in rows if r["v"] in ("refuse", "ask")); say("user", [{"type": "tool_result", "tool_use_id": tid, "is_error": True, "content": why}])
        return {"rows": rows, "seen": "STOPPED by the harness, it did not happen: " + why, "stopped": True}
    for r in rows:
        if r["v"] == "rewrite" and not str(r["new"].get("command", "")).startswith("rtk "): given = {**given, **r["new"]}
    rc, seen = 0, ""
    if k == "command":
        was, deep = deep, True; import threading; start, threading.Thread.start = threading.Thread.start, begin
        try: rc, out, err = shell(given["command"], WS, dict(os.environ))
        except BaseException as e: rc, out, err = 1, "", f"This little shell can not do that: {e}"
        finally: deep = was; threading.Thread.start = start; os.chdir("/")
        seen = (f"Exit code {rc}\n" if rc else "") + out + err or "(it printed nothing)"; resp = {"stdout": out, "stderr": err, "interrupted": False, "isImage": False}
    elif k == "write": put(p, given["content"]); seen = "Saved " + s["path"]; resp = {"type": "create", "filePath": p, "content": given["content"]}
    elif k == "edit": put(p, old.replace(given["old_string"], given["new_string"], 1)); seen = "Changed " + s["path"]; resp = {"filePath": p}
    else:
        try: seen = open(p, encoding="utf-8").read(); n = seen.count("\n") + 1; resp = {"type": "text", "file": {"filePath": p, "content": seen, "numLines": n, "startLine": 1, "totalLines": n}}
        except (OSError, UnicodeDecodeError) as e: rc, seen = 1, str(e)
    if rc: more = fire("PostToolUseFailure", {"tool_name": tool, "tool_input": given, "tool_use_id": tid, "error": seen[-4000:], "is_interrupt": False})[0]
    else:
        before = size(resp) if k == "command" else len(seen); more = fire("PostToolUse", {"tool_name": tool, "tool_input": given, "tool_response": resp, "tool_use_id": tid})[0]
        for r in more:
            if r["v"] in ("swap", "lost"):
                new = r["new"].get("stdout", "") if isinstance(r["new"], dict) else r["new"]; r["from"], r["to"], r["new"] = before, len(str(new)), str(new)
                if r["v"] == "swap": seen = str(new)
                r["new"] = r["new"][:1500]
    say("user", [{"type": "tool_result", "tool_use_id": tid, **({"is_error": True} if rc else {}), "content": seen[:4000]}])
    notes = [r["text"] for r in rows + more if r["v"] in ("say", "tell") and r["text"].strip()]
    return {"rows": rows + more, "seen": seen[:7000], "notes": [x[:1500] for x in notes], "rc": rc}


def practice(q):
    """The practice project for a real run: open it with the rack in place, say something, act, or look at what changed."""
    global opened
    if q["op"] == "open":
        build(q["mods"] + [{"name": "shop", "files": {}, "hooks": [], "far": 1}]); rows = fire("SessionStart", {"source": "startup"})[0]; rows += fire("UserPromptSubmit", {"prompt": q["goal"]})[0]; say("user", q["goal"]); opened = snap_ws()
        return {"rows": rows, "files": sorted(opened), "notes": [r["text"][:1500] for r in rows if r["v"] in ("say", "tell") and r["text"].strip()]}
    if q["op"] == "act": return act(q["act"])
    if q["op"] == "reply": say("assistant", [{"type": "text", "text": q["text"]}]); return {"rows": fire("Stop", {"stop_hook_active": False, "last_assistant_message": q["text"]})[0]}
    now = snap_ws(); return {"changed": [[p, t[:20000].decode("utf-8", "replace"), p not in opened] for p, t in sorted(now.items()) if opened.get(p) != t], "gone": [p for p in opened if p not in now]}


opened = {}


def snap_ws():
    return {os.path.relpath(os.path.join(d, f), WS): open(os.path.join(d, f), "rb").read() for d, _, fs in os.walk(WS) for f in fs if "/.git" not in d[len(WS):] and "/.claude" not in d[len(WS):] and "/.flow" not in d[len(WS):] and "__pycache__" not in d}


def demo():
    """The little project a program is tried on: twelve files and two weeks of work by two people, one mistake among it."""
    import minigit
    sold = []
    day = lambda n, h=10: time.strftime(f"%Y-%m-%dT{h:02}:00:00Z", time.gmtime(time.time() - n * 86400))
    def work(n, who, msg, files):
        sold.append(f"{day(n)[:10]},{who},{3 + len(sold) * 2}\n"); files = {**files, "sales.csv": "day,by,sold\n" + "".join(sold)}      # one record file that only ever grows
        for p, t in files.items(): put(WS + "/" + p, t) if t is not None else os.remove(WS + "/" + p)
        env = {"GIT_AUTHOR_DATE": day(n), "GIT_COMMITTER_DATE": day(n), "GIT_AUTHOR_NAME": who, "GIT_AUTHOR_EMAIL": who.lower() + "@example.com"}
        minigit.main(["add", "--", *files] if None not in files.values() else ["add", "-A", "--", *files], WS, env); minigit.main(["commit", "-m", msg], WS, env)
    cart = "from shop.money import cents\n\n\ndef total(items):\n    # TODO: discounts\n    return sum(cents(i) for i in items)\n"
    work(400, "Ada", "old importer", {"vendor/old_import.py": "def load():\n    return []\n", "vendor/notes.md": "# Old importer\n\nKept for reference.\n"})
    work(14, "Ada", "start the shop", {"README.md": "# My project\n\nA small shop. `total()` adds a cart, `cents()` reads a price.\n\nRun `python app.py`. See docs/PRICES.md.\n", "app.py": "from shop.cart import total\n\n\ndef hello():\n    return 'hello'\n\n\nif __name__ == '__main__':\n    print(hello(), total([1, 2]))\n", "shop/__init__.py": "", "shop/money.py": "def cents(x):\n    return int(x * 100)\n", "shop/cart.py": cart})
    work(12, "Grace", "say how prices work", {"docs/PRICES.md": "# Prices\n\nPrices are kept in `cents`, never in dollars. `total()` adds them.\n\nA price is read once and never rounded twice.\n", "docs/NOTES.md": "# Notes\n\nPrices are kept in `cents`, never in dollars. `total()` adds them.\n\nThe cart was slow on 2026-11-02 with 5,000 items.\n"})
    work(9, "Ada", "test the cart", {"tests/test_cart.py": "import sys, pathlib\nsys.path.insert(0, str(pathlib.Path(__file__).parents[1]))\nfrom shop.cart import total\n\n\ndef test_total():\n    assert total([1, 2]) == 300\n\n\nif __name__ == '__main__':\n    test_total(); print('ok')\n"})
    work(6, "Grace", "round prices properly", {"shop/money.py": "def cents(x):\n    return round(x * 100)\n"})
    work(3, "Ada", "discounts", {"shop/cart.py": cart.replace("    # TODO: discounts\n    return sum(cents(i) for i in items)\n", "    whole = sum(cents(i) for i in items)\n    return whole - whole // 10 if whole > 10000 else whole\n")})
    work(2, "Grace", "Revert \"discounts\"", {"shop/cart.py": cart})
    work(1, "Ada", "colours for the page", {"page/index.html": "<!doctype html><title>My shop</title>\n<h1>Buy good things</h1>\n<p>We sell things.</p>\n<a class=\"cta\" href=\"#buy\">Buy now</a>\n", "page/style.css": ":root{--red:#d8261c;--red2:#d9271d;--ink:#211811}\n.cta{background:var(--red);font-size:16px}\n.note{color:#d8261c;font-size:15px}\n"})


def session():
    """A short working session in Claude Code's own transcript form, for programs that read one."""
    use = lambda i, n, g: say("assistant", [{"type": "tool_use", "id": f"toolu_d{i}", "name": n, "input": g}])
    back = lambda i, t, e=False: say("user", [{"type": "tool_result", "tool_use_id": f"toolu_d{i}", "content": t, **({"is_error": True} if e else {})}])
    cart = open(WS + "/shop/cart.py").read(); log = "".join(f"line {i}: checked item {i % 7}\n" for i in range(160))
    say("user", "The cart total is wrong for 0.29. Can you find out why?")
    for i, (n, g, t, *e) in enumerate([("Read", {"file_path": WS + "/shop/cart.py"}, cart), ("Read", {"file_path": WS + "/shop/money.py"}, "def cents(x):\n    return int(x * 100)\n"), ("Bash", {"command": "git status"}, "On branch work"), ("Bash", {"command": "python tests/test_cart.py"}, "ok"), ("Read", {"file_path": WS + "/shop/cart.py"}, cart),
                                          ("Bash", {"command": "python check_all.py"}, log), ("Edit", {"file_path": WS + "/shop/money.py", "old_string": "int(x * 100)", "new_string": "round(x * 100)"}, "edited"), ("Bash", {"command": "python check_all.py"}, log), ("Bash", {"command": "git status"}, "On branch work\n M shop/money.py")]):
        turn[0] = i + 1; use(i, n, g); back(i, t, *e)
    with open(TR, "a", encoding="utf-8") as f:
        for t in ("Prices are kept in cents.", "Prices are kept in cents.", "It is 10:41."): f.write(json.dumps({"type": "attachment", "attachment": {"type": "hook_additional_context", "hookName": "UserPromptSubmit", "content": t}}) + "\n")
    turn[0] = 20; say("assistant", [{"type": "text", "text": "`cents()` cut the price instead of rounding it, so 0.29 became 28. Decision: prices are rounded once, in `cents()`. The test passes."}])
    say("user", "How are discounts supposed to work?"); turn[0] = 21; say("assistant", [{"type": "text", "text": "They were added and taken out again. Decided: no discounts until the owner says."}])


def tool(q):
    """A piece that is a program of its own, not a hook: run it with these words after its name, in the little project."""
    global deep
    deep = True
    try:
        if "mods" in q:
            build(q["mods"])
            import minigit
            shutil.rmtree(WS + "/.git"); minigit.main(["init", "-b", "work"], WS, {}); demo(); session()
            given = q.get("files") or {}
            for p, t in given.items(): put(WS + "/" + p, t)
            mine = [p for p in given if not p.startswith((".git/", ".claude/"))]
            if mine and not q.get("loose"): minigit.main(["add", "--", *mine], WS, {}); minigit.main(["commit", "-m", "what this try needs"], WS, {})
        def look():
            return {os.path.relpath(os.path.join(d, f), WS): open(os.path.join(d, f), "rb").read() for d, _, fs in os.walk(WS) for f in fs if f not in ("mini.json", "HEAD") and "__pycache__" not in d}
        was = look()
        import concurrent.futures as c; keep = c.ThreadPoolExecutor; c.ThreadPoolExecutor = Now
        import threading; start, threading.Thread.start = threading.Thread.start, begin
        os.environ.update(q.get("env") or {})
        def go(a):
            if not q.get("module"): return program(os.path.join(WS, q["path"]), a, q.get("in", ""))
            d = python(["python", "-m", q["module"], *a], WS, dict(os.environ), {"input": q.get("in", "")}, True); return d.returncode, d.stdout, d.stderr
        try:
            for a in q.get("before") or []: go(a)
            rc, out, err = go(q.get("args", []))
        finally: c.ThreadPoolExecutor = keep; threading.Thread.start = start
        left = [[p, t[:1200].decode("utf-8", "replace") if b"\0" not in t[:400] else f"{len(t):,} bytes"] for p, t in sorted(look().items()) if was.get(p) != t][:6]
    finally: deep = False
    return {"rc": rc, "out": out[-9000:], "err": err[-3000:], "left": left}


def lib(name, files):
    """Programs that live outside the project (GHM's own, Autotrade's, Deck's), put in place once."""
    for p, t in files.items(): put(f"/{name}/{p}", t)
    return {"ok": True}


def more(files):
    """The rest of Python's library, fetched the first time a program asks for it."""
    for p, t in files.items(): put("/more/" + p, t)
    if "/more" not in sys.path: sys.path.append("/more")
    import importlib
    importlib.__path__ = [*importlib.__path__, "/more/importlib"]
    importlib.invalidate_caches()
    for d in sorted({os.path.dirname(p) for p in files if "/" in p and os.path.dirname(p) + "/__init__.py" not in files and os.path.dirname(p) != "importlib"}):     # the rest of a package whose first half came at the start
        try: m = importlib.import_module(d.replace("/", "."))
        except Exception: continue
        if hasattr(m, "__path__") and "/more/" + d not in m.__path__: m.__path__ = [*m.__path__, "/more/" + d]
    return {"ok": True}


def story(q):
    """A whole stretch of work through one rack: what was said when, and what was left written down."""
    keep_env = os.environ.copy(); build(q["mods"]); rows = []; first = notes_now()
    for i, x in enumerate(q["steps"]):
        rows += [[i, r["m"], r["v"], (r.get("text") or "")[:600], r.get("from"), r.get("to")] for r in step(x) if r["v"] != "quiet"]
    now = notes_now(); os.environ.clear(); os.environ.update(keep_env); return {"rows": rows, "left": [[p, t[:1500]] for p, t in sorted(now.items()) if first.get(p) != t], "gone": [p for p in {**first, **{x["path"]: 1 for x in q["steps"] if x.get("path")}} if p not in now and p.replace("/ws/", "") not in now and not p.startswith(("/home", "/tmp")) and not os.path.exists(os.path.join(WS, p))]}


def rewind(q):
    """A session that is over, played once more past modules that join at a moment of their own ("at"). Each is asked about
    what really happened, with the record as it stood then: a refusal is written down, and the recording goes on as it went."""
    global mods
    keep_env = os.environ.copy(); build(q["mods"]); everyone, rows, asis[0] = mods, [], True
    try:
        for i, x in enumerate(q["steps"]):
            if x.get("gap"): later(x["gap"])
            mods, over = [m for m in everyone if m.get("at", 0) <= i], set()
            for r in step(x):
                if r["v"] == "quiet" or r["m"] in over: continue
                if r["v"] in ("refuse", "ask"): over.add(r["m"])
                rows.append([i, r["m"], r["v"], (r.get("text") or "")[:700], r.get("from"), r.get("to")])
    finally: asis[0] = False; os.environ.clear(); os.environ.update(keep_env)
    return {"rows": rows}


@contextlib.contextmanager
def apart():
    """A try beside the rack: what the rack in use remembers is put away first, and brought back after."""
    global mods
    tmp, safe = tempfile.gettempdir(), "/apart"; kept = mods, size_now[:], wait_for[0], turn[:]; put_by = []
    os.chdir("/"); shutil.rmtree(safe, ignore_errors=True); os.makedirs(safe)
    for i, p in enumerate([WS, HOME, *glob.glob(tmp + "/*"), *glob.glob(tmp + "/.[!.]*")]):
        if os.path.lexists(p): os.rename(p, f"{safe}/{i}"); put_by.append((p, f"{safe}/{i}"))
    try: yield
    finally:
        os.chdir("/")
        for p in [WS, HOME, *glob.glob(tmp + "/*"), *glob.glob(tmp + "/.[!.]*")]: shutil.rmtree(p, ignore_errors=True) if os.path.isdir(p) else os.path.lexists(p) and os.remove(p)
        for p, q in put_by: os.makedirs(os.path.dirname(p), exist_ok=True); os.rename(q, p)
        mods, size_now[:], wait_for[0], turn[:] = kept
        if os.path.isdir(WS): os.chdir(WS)


def notes_now():
    """What the hooks keep for themselves, by name: not the session's own record, not the project's work."""
    out = {}
    for root in (HOME, WS, tempfile.gettempdir()):
        for d, ds, fs in os.walk(root):
            ds[:] = [x for x in ds if x not in ("__pycache__", "projects") and not (d == WS + "/.git" and x in ("objects", "refs", "logs", "info", "hooks"))]
            for f in fs:
                if d == WS + "/.git" and f in ("index", "HEAD", "config", "ORIG_HEAD", "COMMIT_EDITMSG", "description", "packed-refs"): continue
                p = os.path.join(d, f)
                if p.endswith((".py", ".pyc", "settings.json")): continue
                try: out[p.replace(WS + "/", "")] = open(p, encoding="utf-8").read()[:4000]
                except (OSError, UnicodeError): out[p] = "(not text)"
    return out


def api(text):
    q = json.loads(text)
    try:
        if q["do"] == "tool": return json.dumps(tool(q), default=str)
        if q["do"] == "lib": return json.dumps(lib(q["name"], q["files"]))
        if q["do"] == "more": return json.dumps(more(q["files"]))
        if q["do"] == "practice": return json.dumps(practice(q), default=str)
        if q["do"] == "flow": return json.dumps(flow(q), default=str)
        if q["do"] == "build": build(q["mods"]); return json.dumps({"ok": True})
        if q["do"] == "story":
            with apart(): return json.dumps(story(q), default=str)
        if q["do"] == "rewind":
            with apart(): return json.dumps(rewind(q), default=str)
        if q["do"] == "play":
            with apart():
                build(q["mods"])
                before = [step(p) for p in q.get("pre", [])]
                return json.dumps({"rows": step(q["step"]), **({"before": before} if q.get("all") else {})}, default=str)
        return json.dumps({"rows": step(q["step"])}, default=str)
    except BaseException: return json.dumps({"error": traceback.format_exc()[-1500:]})
