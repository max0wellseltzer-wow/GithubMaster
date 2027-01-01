"""Runs what was built in the workshop, in the page's own Python: a hook with its event on stdin, a tool with its
arguments, a status line. Nothing here touches a computer: a program the script starts is noted and answered for."""
import contextlib, io, json, os, subprocess, sys, traceback

ROOT = "/proj"


def pretend_programs():
    """The page's worker calls this once. The shims for programs are set for each run, because the answers differ."""
    os.makedirs(ROOT, exist_ok=True)


@contextlib.contextmanager
def no_programs(started, code, says):
    """subprocess and os.system answer with what the person chose, and what would have run is noted."""
    def words(args):
        return args if isinstance(args, str) else " ".join(map(str, args))

    def run(args, *rest, check=False, text=None, encoding=None, universal_newlines=None, **more):
        started.append(words(args))
        plain = bool(text or encoding or universal_newlines)
        out = says if plain else says.encode()
        if check and code:
            raise subprocess.CalledProcessError(code, args, out, out[:0])
        return subprocess.CompletedProcess(args, code, out, out[:0])

    def system(line):
        started.append(line)
        return code

    was = subprocess.run, subprocess.check_output, subprocess.call, os.system
    subprocess.run, os.system = run, system
    subprocess.check_output = lambda a, *r, **k: run(a, *r, **{**k, "check": True}).stdout
    subprocess.call = lambda a, *r, **k: run(a, *r, **k).returncode
    try:
        yield
    finally:
        subprocess.run, subprocess.check_output, subprocess.call, os.system = was


def last_line(why):
    at = [f.lineno for f in traceback.extract_tb(why.__traceback__) if f.filename == "your script"]
    at = at or [getattr(why, "lineno", None)]
    return f"{type(why).__name__}: {why.msg if isinstance(why, SyntaxError) else why}" + (f" (line {at[-1]})" if at[-1] else "")


def script(source, given, files, code, says, env):
    """What the script printed, said on stderr and ended with, as Claude Code would see it."""
    out, err, started, broke, end = io.StringIO(), io.StringIO(), [], "", 0
    for name, text in files.items():
        path = os.path.join(ROOT, name)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            f.write(text)
    was_in, was_env, was_at = sys.stdin, dict(os.environ), os.getcwd()
    raw = io.TextIOWrapper(io.BytesIO(given.encode()), encoding="utf-8")
    try:
        os.chdir(ROOT)
        os.environ.update({"CLAUDE_PROJECT_DIR": ROOT, **env})
        sys.stdin = raw
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err), no_programs(started, code, says):
            exec(compile(source, "your script", "exec"), {"__name__": "__main__", "__file__": ROOT + "/.claude/hooks/hook.py"})
    except SystemExit as stop:
        end = stop.code if isinstance(stop.code, int) else 0 if stop.code is None else 1
        if isinstance(stop.code, str):
            err.write(stop.code + "\n")
    except BaseException as why:
        broke, end = last_line(why), 1
    finally:
        sys.stdin = was_in
        os.environ.clear()
        os.environ.update(was_env)
        os.chdir(was_at)
    return {"out": out.getvalue()[:20000], "err": err.getvalue()[:20000], "code": end, "broke": broke, "started": started[:20]}


def call(source, args, code, says):
    """One tool, called the way server.py calls it."""
    started, out = [], io.StringIO()
    try:
        space = {"__name__": "tool"}
        with contextlib.redirect_stdout(out), no_programs(started, code, says):
            exec(compile(source, "your script", "exec"), space)
            got = space["run"](args)
        return {"answer": got if isinstance(got, str) else json.dumps(got, default=str), "started": started}
    except BaseException as why:
        return {"broke": last_line(why), "started": started}


def api(text):
    q = json.loads(text)
    code, says = int(q.get("code", 0)), str(q.get("says", ""))
    if q["do"] == "script":
        return json.dumps(script(q["source"], q.get("given", ""), q.get("files", {}), code, says, q.get("env", {})))
    if q["do"] == "call":
        return json.dumps(call(q["source"], q.get("args", {}), code, says))
    try:
        compile(q["source"], "your script", "exec")
        return json.dumps({"ok": True})
    except SyntaxError as why:
        return json.dumps({"ok": False, "broke": last_line(why)})
