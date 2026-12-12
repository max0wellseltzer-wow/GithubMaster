"""VERIFY gate: run a skill's backticked commands for real, under a read-only allowlist. Stores exit codes and counts, never command output.

  verify.py selftest
  verify.py sweep NAMES.json OUT.jsonl     test named skills in skill-library/
  import: check_text(text) -> dict(status, runs)

status: PASS (a command ran and printed something), EMPTY (ran, printed nothing), FAIL (a command broke), NONE (no runnable command).
Refused commands are never run; a skill with only refused commands is NONE, with the reason kept.
"""
import json, os, pathlib, re, shutil, signal, subprocess, sys, tempfile, time

ROOT = pathlib.Path(__file__).resolve().parents[3]
BASH = shutil.which("bash") or "bash"
READ = {"grep", "egrep", "wc", "head", "tail", "sort", "uniq", "cut", "awk", "ls", "tr", "tac", "date", "cat", "jq", "sha256sum", "stat", "du", "comm", "find", "sed", "git", "python", "python3", "test", "basename", "dirname"}
GIT = {"log", "show", "status", "diff", "rev-list", "ls-files", "shortlog", "rev-parse", "blame", "cat-file"}
PY_BAD = re.compile(r"\b(subprocess|shutil|socket|urllib|requests|eval|exec|__import__|unlink|rmdir|remove|rename|replace\(|mkdir|system|popen|write|chmod|touch)\b|open\([^)]*['\"][wax+]", re.I)
BAD = re.compile(r"private|\.env\b|\.ssh|wallet|signing|credential|~/|\$\(|`|<[a-zA-Z]|\{[a-z_]+\}|\.\.\.", re.I)
PLACEHOLDER = re.compile(r"(?<![-\w])(NAME|FILE|PATH)(?![-\w])")
LOOKS = re.compile(r"^(grep|egrep|wc|head|tail|sort|uniq|cut|awk|ls|tr|tac|cat|jq|sha256sum|stat|du|comm|find|sed|git|python3?|test)\s")


def strip_quotes(c):
    return re.sub(r"'[^']*'|\"[^\"]*\"", "Q", c)


def refuse(cmd):
    """Reason this command may not run, or None."""
    if BAD.search(cmd) or PLACEHOLDER.search(cmd):
        return "placeholder or private path"
    bare = strip_quotes(cmd)
    if re.search(r"(?<![0-9&])>|&(?!&)|;\s*rm\b|\bxargs\b|\btee\b", bare.replace("2>/dev/null", "").replace("2>&1", "")):
        return "redirect, background or xargs"
    for seg in re.split(r"\|\||&&|\||;", bare):
        w = seg.split()
        if not w:
            continue
        if w[0] not in READ:
            return f"not on the read-only list: {w[0][:20]}"
        args = [x for x in w[1:] if not x.startswith("-")]
        if w[0] in ("grep", "egrep") and any(x.startswith("-") and not x.startswith("--") and "r" in x.lower() for x in w[1:]) and (len(args) < 2 or args[-1] in (".", "./", "*")):
            return "recursive search over the whole repo"
        if w[0] in ("find", "du") and (not args or args[0] in (".", "./", "/", "C:/Autotrade")):
            return "walks the whole repo"
        if w[0] == "git" and (len(w) < 2 or w[1] not in GIT):
            return "git subcommand not read-only"
        if w[0] == "sed" and any(x.startswith("-i") for x in w):
            return "sed in place"
        if w[0] == "find" and any(x in ("-delete", "-exec", "-execdir", "-fprint", "-ok") for x in w):
            return "find can change things"
        if w[0] in ("python", "python3"):
            if "-c" in w:
                if PY_BAD.search(cmd):
                    return "python one-liner can change things"
            elif not (len(w) > 1 and re.match(r"(python\S* )?(-\S+ )*(skill-library|\.\./)[^ ]*scripts/|skill-library/", " ".join(w[1:]).replace("-I ", "").replace("-B ", ""))):
                return "python only as a one-liner or a skill-library script"
    return None


def commands(text):
    return [c.strip() for c in re.findall(r"`([^`\n]+)`", text) if LOOKS.match(c.strip())]


def run_one(cmd, timeout=45):
    """Output goes to temp files, not pipes: a surviving child can't hang us. On timeout the whole process tree is killed."""
    t = time.time()
    with tempfile.TemporaryFile() as out, tempfile.TemporaryFile() as err:
        p = subprocess.Popen([BASH, "-c", cmd], cwd=ROOT, stdout=out, stderr=err, stdin=subprocess.DEVNULL, start_new_session=os.name != "nt")
        try:
            p.wait(timeout=timeout)
        except subprocess.TimeoutExpired:
            if os.name == "nt":
                subprocess.run(["taskkill", "/T", "/F", "/PID", str(p.pid)], capture_output=True, stdin=subprocess.DEVNULL)
            else:  # 2026-11-05: the soup also runs in Linux sandboxes, where taskkill does not exist
                try:
                    os.killpg(os.getpgid(p.pid), signal.SIGKILL)
                except OSError:
                    p.kill()
            try:
                p.wait(timeout=10)
            except subprocess.TimeoutExpired:
                pass
            return dict(code="timeout", lines=0, secs=timeout)
        out.seek(0)
        lines = out.read().count(b"\n")
        err.seek(0)
        e = err.read().decode("utf8", "replace")[-160:] if p.returncode else ""
    return dict(code=p.returncode, lines=lines, err=e, secs=round(time.time() - t, 1))


def check_text(text):
    runs, refused = [], []
    for c in commands(text)[:6]:
        why = refuse(c)
        if why:
            refused.append(why)
            continue
        runs.append(dict(run_one(c), cmd=c[:200]))
    if not runs:
        return dict(status="NONE", runs=[], refused=refused)
    broke = [r for r in runs if r["code"] not in (0, 1) or (r["code"] == 1 and r["err"])]
    status = "FAIL" if broke else "PASS" if any(r["lines"] > 0 for r in runs) else "EMPTY"
    return dict(status=status, runs=runs, refused=refused)


def selftest():
    assert refuse("rm -rf x")
    assert refuse("cat a > b")
    assert refuse("git push")
    assert refuse("sed -i s/a/b/ x")
    assert refuse("find . -delete")
    assert refuse("cat ~/Private/x")
    assert refuse("cat C:/Users/Max/Private/seed.txt")
    assert refuse("python -c 'import os;os.remove(1)'")
    assert refuse("python -c \"open('x','w')\"")
    assert refuse("wc -l <file>")
    assert refuse("grep x f | xargs rm")
    assert refuse("python evil.py")
    assert refuse("grep a f; curl x")
    assert refuse("cat $(echo x)")
    assert refuse("grep -rn 'def term'")
    assert refuse("find . -name x")
    assert not refuse("grep -rn 'def term' brain/ideas")
    assert not refuse("find brain/ideas -name x")
    assert not refuse("wc -l brain/ideas/2026-11-01_primordial-soup/verify.py")
    assert not refuse("git log -3 --format=%h -- brain/ideas/2026-11-01_primordial-soup/verify.py")
    assert not refuse("grep -c '>' brain/ideas/2026-11-01_primordial-soup/verify.py 2>/dev/null")
    assert not refuse("python -c \"print(1)\"")
    assert check_text("run `wc -l brain/ideas/2026-11-01_primordial-soup/verify.py` now")["status"] == "PASS"
    assert check_text("run `wc -l no_such_file_here.md`")["status"] == "FAIL"
    assert check_text("run `grep -c zzzqqqzzz brain/ideas/2026-11-01_primordial-soup/verify.py`")["status"] in ("PASS", "EMPTY")
    assert check_text("just words and `rm -rf x`")["status"] == "NONE"
    t0 = time.time()
    assert run_one("python -c \"import time; time.sleep(30)\"", timeout=2)["code"] == "timeout" and time.time() - t0 < 15
    print("selftest passed")


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[0] == "selftest":
        selftest()
    else:
        names = json.loads(pathlib.Path(a[1]).read_text(encoding="utf8"))
        done = {json.loads(x)["name"] for x in open(a[2], encoding="utf8") if x.strip()} if pathlib.Path(a[2]).exists() else set()
        with open(a[2], "a", encoding="utf8", newline="\n") as f:
            for n in names:
                p = ROOT / "skill-library" / n / "SKILL.md"
                if p.exists() and n not in done:
                    r = check_text(p.read_text(encoding="utf8", errors="replace"))
                    for x in r["runs"]:
                        x.pop("err", None) if x["code"] == 0 else None
                    f.write(json.dumps(dict(name=n, **r)) + "\n")
                    f.flush()
