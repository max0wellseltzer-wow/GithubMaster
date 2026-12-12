"""working.py: is it working? Proof against a definition of "working" written and confirmed BEFORE anything runs.

    python -B working.py new <file.toml> --name <name> --target "<what is checked>"   a definition to fill in
    python -B working.py lint <file.toml>                     is the definition testable? (exit 0 / 1)
    python -B working.py confirm <file.toml> --by "<who>" --words "<their words>"   lock it, after the owner said yes
    python -B working.py run <file.toml>                      run every claim; WORKING / NOT WORKING (exit 0 / 1)
    python -B working.py --selftest

Rules the code holds, so a session cannot skip them:
- `run` refuses (exit 2) when the definition is not confirmed, or was edited after it was confirmed: what "working"
  means is settled before the evidence comes in, never fitted to it afterwards.
- `lint` refuses a definition with a placeholder (ASK, DRAFT, TODO), no `must` claim, or a claim without a command
  and a pass rule. A claim nobody can fail proves nothing.
- Pass rules: `exit N`, `prints: TEXT`, `not prints: TEXT`, joined by ` and `. A claim past its `seconds` fails.
- Limits, said plainly: `confirm` cannot tell who typed it. The skill makes the session ask the owner first and
  `run` prints whose words locked it, so a stamp the owner never gave is visible on every run. The lock covers the
  definition, not the scripts its claims call: those are held by their own selftests and the commit gate.
- Every run appends one receipt line to `<file>.receipts.jsonl`: when, the definition's hash, each claim's result.

The definition (TOML):
    name = "githubmaster"
    target = "the GithubMaster repo"
    working_means = "Max's own words: what must be true for this to count as working"
    where = "."                       # folder the commands run in, from this file's folder
    [[claim]]
    id = "verify"
    says = "gate, checkup and surface all pass"
    run = "python -B workshop/bench/verifyGHM.py"
    pass = "exit 0 and prints: VERIFY OK"
    must = true                       # false: reported, never decides the verdict
    seconds = 3600
"""
from __future__ import annotations

import hashlib
import json
import subprocess
import sys
import tempfile
import time
from pathlib import Path

sys.dont_write_bytecode = True
PLACEHOLDERS = ("ASK ", "ASK:", "DRAFT", "TODO", "<", "FILL")


def toml(path: Path) -> dict:
    try:
        import tomllib
    except ImportError:                 # Python before 3.11
        sys.exit("working.py needs Python 3.11 or newer (tomllib)")
    with path.open("rb") as f:
        return tomllib.load(f)


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes().replace(b"\r\n", b"\n")).hexdigest()[:16]


def stamp_of(path: Path) -> Path:
    return path.with_name(path.name + ".confirmed.json")


def lint(path: Path) -> list:
    """Problems that make the definition untestable; [] when it is fine."""
    try:
        d = toml(path)
    except Exception as e:
        return [f"not readable TOML: {e}"]
    out = []
    for key in ("name", "target", "working_means"):
        text = str(d.get(key, "")).strip()
        if not text:
            out.append(f"{key} is empty")
        elif any(p in text.upper() for p in PLACEHOLDERS):
            out.append(f"{key} still holds a placeholder: {text[:60]!r}")
    claims = d.get("claim", [])
    if not any(c.get("must", True) for c in claims):
        out.append("no `must` claim: a definition nothing can fail proves nothing")
    seen = set()
    for n, c in enumerate(claims, 1):
        cid = c.get("id") or f"#{n}"
        if cid in seen:
            out.append(f"claim {cid}: id used twice")
        seen.add(cid)
        for key in ("says", "run"):
            if any(p in str(c.get(key, "")).upper() for p in PLACEHOLDERS if p != "<"):
                out.append(f"claim {cid}: {key} still holds a placeholder")
        if not str(c.get("run", "")).strip():
            out.append(f"claim {cid}: no command (`run`)")
        if not str(c.get("says", "")).strip():
            out.append(f"claim {cid}: no `says` (what it proves, in words)")
        try:
            rules(c.get("pass", ""))
        except ValueError as e:
            out.append(f"claim {cid}: {e}")
    return out


def rules(text: str) -> list:
    """`exit 0 and prints: OK` -> [("exit", 0), ("prints", "OK")]."""
    out = []
    import re
    for part in [p.strip() for p in re.split(r" and (?=exit |prints:|not prints:)", str(text)) if p.strip()]:
        if part.startswith("exit "):
            out.append(("exit", int(part[5:])))
        elif part.startswith(("not prints:", "prints:")):
            kind, _, want = part.partition(":")
            if not want.strip():
                raise ValueError(f"{part!r} names no text: an empty `prints:` passes everything")
            out.append(("not" if kind == "not prints" else "prints", want.strip()))
        else:
            raise ValueError(f"pass rule not understood: {part!r} (use `exit N`, `prints: X`, `not prints: X`)")
    if not out:
        raise ValueError("no pass rule")
    return out


def confirm(path: Path, by: str, words: str) -> int:
    problems = lint(path)
    if problems:
        print("NOT CONFIRMED, the definition is not testable yet:\n" + "\n".join("  " + p for p in problems))
        return 1
    if not by.strip() or not words.strip():
        print("NOT CONFIRMED: --by and --words are required (who said yes, and what they said)")
        return 1
    stamp_of(path).write_text(json.dumps({"sha": sha(path), "by": by, "words": words,
                                          "when": time.strftime("%Y-%m-%d %H:%M")}, indent=1) + "\n", encoding="utf-8")
    print(f"CONFIRMED {path.name} at {sha(path)} by {by}")
    return 0


def check(claim: dict, where: Path) -> dict:
    began = time.time()
    import os
    import signal
    group = {"creationflags": subprocess.CREATE_NEW_PROCESS_GROUP} if os.name == "nt" else {"start_new_session": True}
    proc = subprocess.Popen(claim["run"], shell=True, cwd=where, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                            stdin=subprocess.DEVNULL, text=True, encoding="utf-8", errors="replace", **group)
    try:
        said, _ = proc.communicate(timeout=claim.get("seconds", 600))
        rc, said = proc.returncode, said or ""
    except subprocess.TimeoutExpired:      # the shell AND what it started: a killed shell alone leaves its child
        if os.name == "nt":                # holding the pipe, and communicate() would wait on it forever
            subprocess.run(["taskkill", "/F", "/T", "/PID", str(proc.pid)], capture_output=True)
        else:
            os.killpg(proc.pid, signal.SIGKILL)
        proc.communicate()
        return {"id": claim.get("id"), "ok": False, "why": f"still running after {claim.get('seconds', 600)} s",
                "seconds": round(time.time() - began)}
    why = []
    for kind, want in rules(claim["pass"]):
        if kind == "exit" and rc != want:
            why.append(f"exit {rc}, wanted {want}")
        elif kind == "prints" and want not in said:
            why.append(f"did not print {want!r}")
        elif kind == "not" and want in said:
            why.append(f"printed {want!r}")
    return {"id": claim.get("id"), "ok": not why, "why": "; ".join(why), "seconds": round(time.time() - began),
            "tail": said.strip().splitlines()[-3:]}


def run(path: Path) -> int:
    stamp = stamp_of(path)
    if not stamp.is_file():
        print(f"REFUSED: {path.name} is not confirmed. Get the owner's definition of working first, then "
              f"`working.py confirm {path.name} --by ... --words ...`.")
        return 2
    locked = json.loads(stamp.read_text(encoding="utf-8"))
    if locked.get("sha") != sha(path):
        print(f"REFUSED: {path.name} changed after it was confirmed ({locked.get('sha')} -> {sha(path)}). "
              "A definition is never changed to fit the result: confirm the new one with the owner first.")
        return 2
    problems = lint(path)
    if problems:
        print("REFUSED, the definition is not testable:\n" + "\n".join("  " + p for p in problems))
        return 2
    d = toml(path)
    where = (path.parent / d.get("where", ".")).resolve()
    print(f"{d['name']}: {d['target']}\nWORKING MEANS: {d['working_means']}\n(confirmed by {locked['by']}, {locked['when']})\n")
    results = []
    for c in d["claim"]:
        r = check(c, where)
        r["must"] = c.get("must", True)
        results.append(r)
        print(f"{'ok  ' if r['ok'] else 'FAIL'} {'must' if r['must'] else 'nice'} {r['id']}: {c['says']} ({r['seconds']} s)"
              + ("" if r["ok"] else f"\n       {r['why']}" + "".join(f"\n       | {t}" for t in r.get("tail", []))))
    broken = [r["id"] for r in results if r["must"] and not r["ok"]]
    soft = [r["id"] for r in results if not r["must"] and not r["ok"]]
    with path.with_name(path.name + ".receipts.jsonl").open("a", encoding="utf-8") as f:
        f.write(json.dumps({"when": time.strftime("%Y-%m-%d %H:%M:%S"), "sha": sha(path), "working": not broken,
                            "results": [{k: r[k] for k in ("id", "ok", "why", "seconds", "must")} for r in results]}) + "\n")
    print("\n" + ("WORKING" if not broken else "NOT WORKING: " + ", ".join(broken))
          + (f"  (nice-to-have failing: {', '.join(soft)})" if soft else ""))
    return 0 if not broken else 1


def new(path: Path, name: str, target: str) -> int:
    if path.exists():
        print(f"{path} exists; not overwritten")
        return 1
    path.write_text(f'''name = "{name}"
target = "{target}"
working_means = "ASK the owner: what must be true for this to count as working? Their words, here."
where = "."

[[claim]]
id = "first"
says = "ASK: one thing that must be true"
run = "ASK: a command that shows it"
pass = "exit 0"
must = true
seconds = 600
''', encoding="utf-8")
    print(f"wrote {path}: fill it with the owner's words, `lint`, then `confirm`")
    return 0


def selftest() -> int:
    problems = []
    py = f'"{sys.executable}"'
    with tempfile.TemporaryDirectory() as tmp:
        f = Path(tmp) / "thing.toml"
        said = []

        def quiet(fn, *a):
            import contextlib
            import io
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                rc = fn(*a)
            said.append(buf.getvalue())
            return rc
        quiet(new, f, "thing", "a test thing")
        if not lint(f):
            problems.append("a fresh template passed lint (it holds ASK placeholders)")
        good = f'''name = "thing"
target = "a test thing"
working_means = "it prints hello and does not crash"
[[claim]]
id = "hello"
says = "prints hello"
run = '{py} hello.py'
pass = "exit 0 and prints: hello"
[[claim]]
id = "slow"
says = "answers fast"
run = '{py} slow.py'
pass = "exit 0"
must = false
seconds = 1
'''
        (Path(tmp) / "hello.py").write_text("print('hello')\n", encoding="utf-8")
        (Path(tmp) / "slow.py").write_text("import time\ntime.sleep(5)\n", encoding="utf-8")
        f.write_text(good, encoding="utf-8")
        if lint(f):
            problems.append(f"a good definition failed lint: {lint(f)}")
        if quiet(run, f) != 2:
            problems.append("run did not refuse an unconfirmed definition")
        if quiet(confirm, f, "Max", "") != 1:
            problems.append("confirm took no words")
        if quiet(confirm, f, "Max", "yes that is what working means") != 0:
            problems.append("confirm failed on a good definition")
        if quiet(run, f) != 0:
            problems.append("a passing must-claim (with a failing nice one) was not WORKING: " + said[-1][-300:])
        if problems:
            print("\n---\n".join(said[-4:]))
        receipts = f.with_name(f.name + ".receipts.jsonl").read_text(encoding="utf-8").splitlines()
        if len(receipts) != 1 or json.loads(receipts[0])["results"][1]["ok"]:
            problems.append("the receipt is missing, or the 1-second claim that sleeps 5 s passed")
        f.write_text(good.replace("prints: hello", "prints: goodbye"), encoding="utf-8")
        if quiet(run, f) != 2:
            problems.append("run did not refuse a definition edited after confirming")
        quiet(confirm, f, "Max", "goodbye now")
        if quiet(run, f) != 1:
            problems.append("a failing must-claim was not NOT WORKING")
        f.write_text(good.replace("must = false", "must = false\n").replace('pass = "exit 0 and prints: hello"\n',
                                                                            'pass = "exit 0"\nmust = false\n'), encoding="utf-8")
        if not any("no `must` claim" in p for p in lint(f)):
            problems.append("a definition with no must claim passed lint")
        if not any("not understood" in p for p in lint_text(f, good.replace("exit 0 and prints", "maybe"))):
            problems.append("a bad pass rule passed lint")
        if not any("empty" in p for p in lint_text(f, good.replace("prints: hello", "prints:"))):
            problems.append("an empty prints: passed lint")
        if rules("exit 0 and prints: salt and pepper") != [("exit", 0), ("prints", "salt and pepper")]:
            problems.append("a prints: text holding ' and ' was split")
        if not any("placeholder" in p for p in lint_text(f, good.replace("hello.py", "ASK: a command"))):
            problems.append("ASK inside a claim passed lint")
    print("\n".join("  " + p for p in problems) + ("\n" if problems else "") + "WORKING SELFTEST " + ("FAILED" if problems else "OK"))
    return 1 if problems else 0


def lint_text(f: Path, text: str) -> list:
    f.write_text(text, encoding="utf-8")
    return lint(f)


def main(argv: list) -> int:
    if "--selftest" in argv:
        return selftest()
    if len(argv) < 2 or argv[0] not in ("new", "lint", "confirm", "run"):
        print(__doc__)
        return 2
    path, opt = Path(argv[1]), (lambda k: argv[argv.index(k) + 1] if k in argv and argv.index(k) + 1 < len(argv) else "")
    if argv[0] == "new":
        return new(path, opt("--name") or path.stem, opt("--target") or "ASK")
    if argv[0] == "lint":
        problems = lint(path)
        print("\n".join(problems) or "TESTABLE")
        return 1 if problems else 0
    if argv[0] == "confirm":
        return confirm(path, opt("--by"), opt("--words"))
    return run(path)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
