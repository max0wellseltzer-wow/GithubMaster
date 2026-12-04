"""route.nerve: the lace's first layer, native. A small Rust program stands in front of the reflex hook and shows, in about a millisecond, that the hook would do nothing; when it cannot show that, it hands the prompt to the Python hook unchanged.

    UserPromptSubmit hook:  .claude/hooks/lace-nerve            (built per machine by install.py when rustc is there)
                   or:      python -S -B .claude/hooks/nerve.py --hook      (the same answers, no native program)
    python nerve.py compile <repo>      write the table the native program reads (it is also rewritten on every hand-off)
    python nerve.py --selftest          the differential against reflex.py, the fast-path share, the timing
    python nerve.py --soak 5000         the differential alone, with that many events

Why. Max, 2026-12-04: "the neural lace is made at least partially out of lower level code languages if not system
languages because we need close access (we need to hand shake the hardware to actually come anywhere close to our
goals for the neural lace". Measured the same day (cloud container, 40 runs each): the Python reflex hook takes
49.8 ms on a prompt that matches nothing; `python -S -c pass` 9.0 ms; `/bin/true` 1.2 ms. About 40 ms of every prompt
went on finding out there was nothing to do. This layer talks to the operating system directly (a file's size and
time, the tail of a file by seek, the clock, starting a process) and decides before an interpreter starts.
It saves milliseconds, NOT tokens: tokens are saved by what the layers above it decide (route.reflex's answers).
A layer this cheap can later sit on every tool call; that is a later ticket, not this piece.

The one rule (nerve.rs has it line by line). The native program never answers a prompt. It either exits 0 printing
nothing, ONLY when it has shown that reflex.reply would print nothing and change no file, or it runs
`python -S -B nerve.py --hook` with the same bytes and passes the result through. Anything unusual is handed off:
stdin that is not plain ASCII, JSON its strict reader refuses, a folder that is not the one its table was made for,
a table older than .claude/reflexes.json, a table with a refused row, a prompt equal to a phrase, the idle-toll
marker, a transcript whose last assistant row it cannot read exactly or that is idle and large.
The table (lace-nerve.tab, beside the program, never tracked) is written here in Python, so the allowlist that
decides which rows may fire stays in one place: reflex.py.

What a workspace gets: nerve.py, reflex.py (from route.reflex) and hookkit.py in .claude/hooks/; the program
.claude/hooks/lace-nerve when rustc is on PATH (a `.claude/hooks/lace-nerve*` line in .gitignore keeps it and its
table untracked); ONE UserPromptSubmit hook that runs the program when it is there and the Python line when it is not;
the default .claude/reflexes.json when missing. It is wired INSTEAD of route.reflex: install refuses, before writing,
where route.reflex's own hook is wired.

Cost every session: 0 bytes at start. One process per prompt: the program alone when it is silent, the program and
the Python hook when it hands off.
Measured (selftest, this container, 2026-12-04): see the last lines `python nerve.py --selftest` prints; the numbers
are this machine's and are printed, never asserted beyond "native is faster". No bench row: it changes no token.
Not tested on Windows or macOS: there the wiring's `[ -x ... ]` test, the program's name and equal folder spelling
are unproven; where any of them fails the Python line runs, which is the same hook.

Standard library only. The helpers: loadout/kits/hookkit.py; the hook it guards: route.reflex's reflex.py.
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)] + [str(p) for p in HERE.parents if p.name == "kits"][:1] + [str(HERE.parent / "route.reflex")]
import hookkit as kit  # noqa: E402
import reflex  # noqa: E402

TAB = "lace-nerve.tab"
PROGRAM = "lace-nerve" + (".exe" if os.name == "nt" else "")
IGNORE = ".claude/hooks/lace-nerve*"
LINE = ('N="$CLAUDE_PROJECT_DIR/.claude/hooks/lace-nerve"; if [ -x "$N" ]; then "$N"; '
        'else python -S -B "$CLAUDE_PROJECT_DIR/.claude/hooks/nerve.py" --hook; fi')


# ---------------------------------------------------------------- the table the native program reads

def table_text(top: Path) -> str | None:
    """The table for the checkout `top`, or None when one cannot be written safely (the reflex file changed while it
    was read, or a path holds a tab or a line break)."""
    source = top / reflex.TABLE

    def stat() -> str:
        try:
            st = source.stat()
            return f"{st.st_size}\t{st.st_mtime_ns}"
        except OSError:
            return "absent"
    before = stat()
    good, refused = reflex.load_table(top)
    marker = kit.home(top) / reflex.MARKER
    if stat() != before or any(c in str(p) for p in (top, marker) for c in "\t\n\r"):
        return None
    phrases = sorted({p for row in good for p in row["say"] if p and p.isascii()})     # an ASCII prompt never equals another
    return "\n".join(["lace-nerve 1", f"top\t{top}", f"marker\t{marker}", f"table\t{before}", f"refused\t{len(refused)}"]
                     + [f"phrase\t{p}" for p in phrases]) + "\n"


def compile_table(top: Path, dest: Path = HERE) -> bool:
    """Write dest/lace-nerve.tab for `top` when it differs from what is there. False: no table (the program hands off)."""
    path, text = dest / TAB, table_text(top)
    try:
        if text is None:
            path.unlink(missing_ok=True)
            return False
        if not path.is_file() or path.read_text(encoding="utf-8") != text:
            tmp = dest / "lace-nerve.tmp"
            tmp.write_text(text, encoding="utf-8", newline="\n")
            tmp.replace(path)
    except OSError:
        return False
    return True


def build(dest: Path, source: Path | None = None) -> Path | None:
    """Build the native program into dest/ with rustc. None when there is no rustc, no source or the build fails."""
    rustc, source = shutil.which("rustc"), source or HERE / "nerve.rs"
    if not rustc or not source.is_file():
        return None
    out, new = dest / PROGRAM, dest / ("lace-nerve-new" + Path(PROGRAM).suffix)
    try:
        if out.is_file() and out.stat().st_mtime >= source.stat().st_mtime:
            return out                                  # already built from this source
        done = subprocess.run([rustc, "-O", "-o", str(new), str(source)], capture_output=True, text=True, timeout=600)
        if done.returncode != 0 or not new.is_file():
            return None
        new.replace(out)
    except (OSError, subprocess.SubprocessError):
        return None
    return out


def reply(ev: dict) -> dict | None:
    """What the native program hands off to: the reflex hook itself, then the table brought up to date."""
    answer = reflex.reply(ev)
    try:
        if ev.get("hook_event_name") == "UserPromptSubmit" and (HERE / PROGRAM).is_file():
            compile_table(kit.root(ev))
    except Exception:           # the table is a convenience: without it the program hands every prompt off
        pass
    return answer


# ---------------------------------------------------------------- selftest

def _repo(folder: Path) -> Path:
    folder.mkdir(parents=True)
    for args in (("init", "-q"), ("config", "user.email", "t@t"), ("config", "user.name", "t"), ("config", "commit.gpgsign", "false")):
        kit.git(folder, *args)
    (folder / "README.md").write_text("# t\n", encoding="utf-8")
    (folder / "big.py").write_text("print('ok')\n", encoding="utf-8")
    kit.git(folder, "add", "-A")
    kit.git(folder, "commit", "-q", "--no-verify", "-m", "first")
    (folder / "untracked.txt").write_text("x\n", encoding="utf-8")
    return folder


def _installer():
    import importlib.util
    spec = importlib.util.spec_from_file_location("route_nerve_install", HERE / "install.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _transcripts(folder: Path) -> dict:
    """Transcript files for every toll state the hook can meet, by name."""
    import datetime
    folder.mkdir(parents=True)
    now = datetime.datetime.now(datetime.timezone.utc)
    big, small = {"input_tokens": 10, "cache_read_input_tokens": 200_000}, {"input_tokens": 5, "cache_read_input_tokens": 100_000}

    def row(minutes, usage=None, stamp="Z", role="assistant", **more):
        when = (now - datetime.timedelta(minutes=minutes)).isoformat(timespec="milliseconds")
        out = {"type": role, "message": {"role": role, "content": [], **({"usage": usage} if usage is not None else {})}, **more}
        if stamp == "Z":
            out["timestamp"] = when.replace("+00:00", "Z")
        elif stamp == "+00:00":
            out["timestamp"] = when
        elif stamp == "naive":
            out["timestamp"] = when.replace("+00:00", "")
        elif stamp == "short":
            out["timestamp"] = when.replace("+00:00", "")[:-1] + "Z"      # two digits after the point
        elif stamp == "number":
            out["timestamp"] = 5
        return out

    def dump(rows, ascii_only=True):
        return "".join(json.dumps(r, ensure_ascii=ascii_only) + "\n" for r in rows).encode("utf-8")

    made = {
        "fresh_big": dump([row(1, big)]),
        "idle_big": dump([row(120, big), row(119, None, role="user")]),
        "idle_small": dump([row(300, small)]),
        "idle_exact": dump([row(300, {"input_tokens": 150_000})]),
        "edge_58": dump([row(58.5, big)]),
        "edge_61": dump([row(61, big)]),
        "future": dump([row(-120, big)]),
        "idle_then_fresh_no_usage": dump([row(120, big), row(1)]),
        "idle_then_sidechain": dump([row(120, big), row(1, big, isSidechain=True)]),
        "idle_then_sidechain_odd": dump([row(120, big), row(1, big, isSidechain="yes")]),
        "idle_then_bad_usage": dump([row(120, big), row(1, {"input_tokens": "abc"})]),
        "idle_bad_usage": dump([row(120, {"input_tokens": 200_000, "cache_read_input_tokens": "9"})]),
        "idle_bool_usage": dump([row(120, {"input_tokens": 200_000, "cache_read_input_tokens": True})]),
        "idle_negative_usage": dump([row(120, {"input_tokens": 400_000, "cache_read_input_tokens": -5})]),
        "idle_exponent_usage": dump([row(120, big)]).replace(b"200000", b"2e5"),
        "idle_huge_usage": dump([row(120, {"input_tokens": 10 ** 40})]),
        "idle_then_float_usage": dump([row(120, big), row(1, {"input_tokens": 1.5})]),
        "idle_then_no_stamp": dump([row(120, big), row(1, big, stamp=None)]),
        "idle_then_number_stamp": dump([row(120, big), row(1, big, stamp="number")]),
        "idle_then_naive": dump([row(120, big), row(1, big, stamp="naive")]),
        "idle_then_short": dump([row(120, big), row(1, big, stamp="short")]),
        "plus_form_fresh": dump([row(1, big, stamp="+00:00")]),
        "plus_form_idle": dump([row(120, big, stamp="+00:00")]),
        "u2028": dump([row(120, big)]) + dump([{**row(1, big), "note": "a b"}], ascii_only=False),
        "crlf": dump([row(120, big)]).replace(b"\n", b"\r\n"),
        "bad_utf8": dump([row(120, big)]) + b'{"type": "assistant", "x": "\xff\xfe"}\n',
        "escaped_role": dump([row(120, big)]).replace(b'"role": "assistant"', b'"role": "\\u0061ssistant"'),
        "infinity": dump([row(120, big)]) + b'{"type": "assistant", "timestamp": "2026-01-01T00:00:00Z", "message": {"role": "assistant", "usage": {"input_tokens": Infinity}}}\n',
        "not_json_tail": dump([row(120, big)]) + b"not json at all\n{\"type\": \"assist",
        "list_rows": dump([row(120, small)]) + b"[1, 2]\n\"assistant\"\n5\nnull\n",
        "no_message": dump([row(120, big)]) + b'{"type": "assistant", "role": "assistant"}\n{"message": "assistant"}\n{"message": {"role": 7}}\n',
        "dup_keys": dump([row(120, big)]) + b'{"message": {"role": "user", "role": "assistant", "usage": {"input_tokens": 1}}, "timestamp": "2020-01-01T00:00:00Z"}\n',
        "empty": b"",
        "old_outside_tail": dump([row(120, big)]) + dump([row(1, None, role="user", pad="p" * 1000)] * 300),
        "old_inside_tail": dump([row(1, None, role="user", pad="p" * 1000)] * 300) + dump([row(120, big)]),
    }
    paths = {}
    for name, data in made.items():
        (folder / f"{name}.jsonl").write_bytes(data)
        paths[name] = str(folder / f"{name}.jsonl")
    (folder / "a_folder").mkdir()
    paths.update(a_folder=str(folder / "a_folder"), missing=str(folder / "missing.jsonl"), slash=paths["idle_big"] + "/", none="")
    if hasattr(os, "mkfifo"):
        os.mkfifo(folder / "pipe.jsonl")
        paths["pipe"] = str(folder / "pipe.jsonl")
    return paths


ORDINARY = ["fix the parser", "add a test for the login redirect", "why is the build red", "status of the tests?",
            "please tell me the status", "what changed in the parser?", "refactor billing.py to use decimal", "x", "ok",
            "yes", "continue", "status\nand fix the bug", "which branch should I use", "recent commits look odd",
            "", "   ", "?", "please", "run the selftests and tell me which fail", "a" * 300, "/compact", "  /clear", "/"]
WRAPS = [lambda p: p, lambda p: p + "?", lambda p: p + ".", lambda p: p + "!", lambda p: p + " please",
         lambda p: p + ", please.", lambda p: p + "??", lambda p: p + ";", lambda p: p + "?!", lambda p: p.upper(),
         lambda p: "  " + p + "  ", lambda p: p.replace(" ", "\t"), lambda p: p.replace(" ", " \x1c "),
         lambda p: "\x0b" + p + "\x1f", lambda p: "claude: " + p, lambda p: "Claude:" + p, lambda p: " \t claude: " + p,
         lambda p: p + " please please", lambda p: p + ",please", lambda p: p + " ,please", lambda p: "please " + p,
         lambda p: p + "\n", lambda p: p + "\x00", lambda p: p + "\u0085", lambda p: p + " ", lambda p: " " + p,
         lambda p: p.replace("s", "ѕ", 1), lambda p: p + " é", lambda p: p + " " + "z" * 100_000,
         lambda p: p + " " * 5000 + "x", lambda p: p + "?" * 2000]
# stdin that is not the usual event; {TOP} is the checkout's folder as a JSON string body
ODD = ['', ' ', '\n', 'not json at all', '[1, 2]', '"status"', '5', 'null', '{}', '{"prompt": "status"}',
       '{"hook_event_name": "Stop", "cwd": "{TOP}", "prompt": "status"}',
       '{"hook_event_name": "UserPromptSubmit", "prompt": "status"}',
       '{"hook_event_name": "UserPromptSubmit", "cwd": "{TOP}", "prompt": 5}',
       '{"hook_event_name": "UserPromptSubmit", "cwd": "{TOP}", "prompt": ["status"]}',
       '{"hook_event_name": "UserPromptSubmit", "cwd": "{TOP}", "prompt": null}',
       '{"hook_event_name": "UserPromptSubmit", "cwd": "{TOP}", "prompt": false}',
       '{"hook_event_name": "UserPromptSubmit", "cwd": "{TOP}"}',
       '{"hook_event_name": "UserPromptSubmit", "cwd": "{TOP}", "prompt": "x", "prompt": "status"}',
       '{"hook_event_name": "UserPromptSubmit", "cwd": "{TOP}", "prompt": "status", "prompt": "x"}',
       '{"hook_event_name": "Stop", "hook_event_name": "UserPromptSubmit", "cwd": "{TOP}", "prompt": "status"}',
       '{"hook_event_name": "UserPromptSubmit", "cwd": "{TOP}", "prompt": "\\u0073tatus"}',
       '{"hook_event_name": "UserPromptSubmit", "cwd": "{TOP}", "prompt": "st\\u0061tus\\u003f"}',
       '{"hook_event_name": "UserPromptSubmit", "cwd": "{TOP}", "prompt": "status", "n": NaN}',
       '{"hook_event_name": "UserPromptSubmit", "cwd": "{TOP}", "prompt": "status",}',
       '{"hook_event_name": "UserPromptSubmit", "cwd": "{TOP}", "prompt": "status"} trailing',
       '{"hook_event_name": "UserPromptSubmit", "cwd": "{TOP}", "prompt": "status", "deep": ' + "[" * 100 + "]" * 100 + '}',
       '{"hook_event_name": "UserPromptSubmit", "cwd": "{TOP}", "prompt": "status", "n": 01}',
       '{"hook_event_name": "UserPromptSubmit", "cwd": "{TOP}", "prompt": "status", "s": "\\ud800"}',
       '{"hook_event_name": "UserPromptSubmit", "cwd": "{TOP}/", "prompt": "status"}',
       '{"hook_event_name": "UserPromptSubmit", "cwd": "{TOP}/.claude", "prompt": "status"}',
       '{"hook_event_name": "UserPromptSubmit", "cwd": "{TOP}/.claude", "prompt": "fix the parser"}',
       '{"hook_event_name": "UserPromptSubmit", "cwd": "/", "prompt": "status"}',
       '{"hook_event_name": "UserPromptSubmit", "cwd": 7, "prompt": "status"}',
       '{"hook_event_name": "UserPromptSubmit", "cwd": "{TOP}", "prompt": "fix it", "transcript_path": 5}',
       '{"hook_event_name": "UserPromptSubmit", "cwd": "{TOP}", "prompt": "fix it", "transcript_path": null}',
       '﻿{"hook_event_name": "UserPromptSubmit", "cwd": "{TOP}", "prompt": "status"}',
       '{"hook_event_name": "UserPromptSubmit", "cwd": "{TOP}", "prompt": "statüs"}']


def _events(count: int, paths: dict, phrases: list) -> list:
    """`count` (label, stdin template) pairs from a fixed seed: every phrase in every wrap, ordinary prompts, every
    transcript state, then the odd stdin. {TOP} in a template is the checkout."""
    import random
    rng, out, names = random.Random(7), [], sorted(paths)

    def event(prompt, tr, raw_utf8=False):
        ev = {"hook_event_name": "UserPromptSubmit", "cwd": "{TOP}", "prompt": prompt}
        if tr != "none":
            ev["transcript_path"] = paths[tr]
        return json.dumps(ev, ensure_ascii=not raw_utf8)
    for phrase in phrases:
        for n, wrap in enumerate(WRAPS):
            out.append((f"{phrase!r} wrap {n}", event(wrap(phrase), "fresh_big", raw_utf8=n % 2 == 1)))
    for name in names:                                   # each toll state: once plain, once again (the marker), once as a phrase
        out += [(f"toll {name}", event("fix the parser", name)), (f"toll {name} again", event("fix the parser", name)),
                (f"toll {name} phrase", event("status", name)), (f"toll {name} escape", event("claude: go on", name))]
    out += [(f"odd {n}", raw) for n, raw in enumerate(ODD)]
    while len(out) < count:
        prompt = rng.choice(ORDINARY) if rng.random() < 0.7 else rng.choice(WRAPS)(rng.choice(phrases))
        name = rng.choice(names) if rng.random() < 0.5 else "fresh_big"
        out.append((f"mixed {len(out)}", event(prompt, name, raw_utf8=rng.random() < 0.2)))
    return out


def _state(top: Path) -> tuple:
    home = kit.home(top)
    ledger = (home / reflex.LEDGER).read_text(encoding="utf-8").splitlines() if (home / reflex.LEDGER).is_file() else []
    return ((home / reflex.MARKER).is_file(), [json.loads(x)["reflex"] for x in ledger], (home / kit.ERRORS).is_file())


def _reference(stdin: bytes, top: Path) -> tuple:
    """(stdout, stderr) of `python -S -B reflex.py --hook` for these bytes when run in `top`, computed in this
    process (hookkit.event and run, with the folder and CLAUDE_PROJECT_DIR the hook process would have)."""
    import contextlib
    import io
    try:
        got = json.loads(stdin.decode("utf-8") or "{}")
    except (ValueError, RecursionError):
        got = {}
    ev = got if isinstance(got, dict) else {}
    was, kept = os.getcwd(), os.environ.get("CLAUDE_PROJECT_DIR")
    os.chdir(top)
    os.environ["CLAUDE_PROJECT_DIR"] = str(top)
    said = io.StringIO()
    try:
        with contextlib.redirect_stderr(said):
            answer = reflex.reply(ev)
    except Exception as err:
        kit.swallowed(ev, err)
        return "", said.getvalue()
    finally:
        os.chdir(was)
        os.environ.pop("CLAUDE_PROJECT_DIR") if kept is None else os.environ.__setitem__("CLAUDE_PROJECT_DIR", kept)
    return (json.dumps(answer) + "\n" if answer else ""), said.getvalue()


def _differential(base: Path, count: int, note: list) -> list:
    """Twin checkouts: `a` is answered by the native program, `b` by reflex.reply. After every event the bytes printed,
    the exit code and the state files must be equal. A third twin replays the first events through the real hook process."""
    bad, mod = [], _installer()
    a = _repo(base / "a")
    built = mod.install(a)
    if not built:
        return ["no native program was built"]
    for twin in ("b", "c"):
        shutil.copytree(a, base / twin)
    b, c = base / "b", base / "c"
    paths = _transcripts(base / "t")
    table = reflex.DEFAULT + [{"say": ["ping", "/where"], "run": ["git", "branch", "--show-current"]}]   # a phrase may start with /
    events = _events(count, paths, ["status", "what changed", "recent commits", "which branch", "ping", "/where"])
    other = _repo(base / "o")                            # a second checkout with its own table: the event's cwd picks the table
    (other / ".claude").mkdir()
    (other / reflex.TABLE).write_text(json.dumps([{"say": ["elsewhere"], "run": ["git", "log", "--oneline", "-n", "1"]}]), encoding="utf-8")
    env = {**os.environ, "LACE_NERVE_TRACE": "1", "LACE_NERVE_PYTHON": sys.executable, "CLAUDE_PROJECT_DIR": str(a)}
    changes = {len(events) // 5: ("ping added", json.dumps(table)),
               2 * len(events) // 5: ("a refused row", json.dumps(table + [{"say": ["wipe"], "run": ["rm", "x"]}])),
               3 * len(events) // 5: ("the reflex file removed", None), 7 * len(events) // 10: ("the table removed", "TAB"),
               4 * len(events) // 5: ("the default again", json.dumps(reflex.DEFAULT))}
    late = {"say": ["selfcheck"], "run": ["python", "-B", "tools/check.py", "--selftest"]}     # refused until its script exists
    tail = [("a row whose script is missing", "fix the parser", json.dumps(reflex.DEFAULT + [late]), False),
            ("its phrase, script still missing", "selfcheck", None, False),
            ("its phrase, the script now there", "selfcheck", None, True),             # no byte of reflexes.json changed
            ("an ordinary prompt after it", "fix the parser", None, False)]
    for label, prompt, body, script in tail:
        events.append((f"late row: {label}", json.dumps({"hook_event_name": "UserPromptSubmit", "cwd": "{TOP}", "prompt": prompt})))
        if body or script:
            changes[len(events) - 1] = (label, "SCRIPT" if script else body)
    events.append(("a table whose phrase starts with /", json.dumps({"hook_event_name": "UserPromptSubmit", "cwd": "{TOP}", "prompt": "fix the parser"})))
    changes[len(events) - 1] = ("a slash phrase", json.dumps(table))
    for prompt in ("/where", " /where?", "/WHERE please", "/elsewhere", "claude: /where"):   # a phrase wins over "a slash command is never tolled"
        events.append((f"slash phrase: {prompt!r}", json.dumps({"hook_event_name": "UserPromptSubmit", "cwd": "{TOP}", "prompt": prompt, "transcript_path": paths["fresh_big"]})))
    events.append(("the default table back", json.dumps({"hook_event_name": "UserPromptSubmit", "cwd": "{TOP}", "prompt": "fix the parser"})))
    changes[len(events) - 1] = ("the default again", json.dumps(reflex.DEFAULT))
    for prompt in ("elsewhere", "fix the parser", "status"):
        events.append((f"another checkout's folder: {prompt!r}", json.dumps({"hook_event_name": "UserPromptSubmit", "cwd": str(other), "prompt": prompt})))
    quiet = {len(events) + n for n in range(2)}          # no prompt event: the native program must not even start Python
    events += [("a Stop event", json.dumps({"hook_event_name": "Stop", "cwd": "{TOP}", "prompt": "status"})),
               ("an event with no name", json.dumps({"cwd": "{TOP}", "prompt": "status"}))]
    traces, first, expected_head = {}, None, []
    for n, (label, template) in enumerate(events):
        if n in changes and changes[n][1] == "SCRIPT":
            for top in (a, b):                           # not the third twin: its replay of the first events comes after this
                (top / "tools").mkdir(exist_ok=True)
                (top / "tools" / "check.py").write_text("print('checked')\n", encoding="utf-8")
        elif n in changes:
            what, body = changes[n]
            for top in (a, b, c):
                if body == "TAB":
                    (top / ".claude" / "hooks" / TAB).unlink(missing_ok=True)
                elif body is None:
                    (top / reflex.TABLE).unlink(missing_ok=True)
                else:
                    (top / reflex.TABLE).write_text(body, encoding="utf-8")
        stdin = {top: template.replace("{TOP}", json.dumps(str(top))[1:-1]).encode("utf-8") for top in (a, b, c)}
        want, want_err = _reference(stdin[b], b)
        got = subprocess.run([str(built)], input=stdin[a], capture_output=True, cwd=str(a), env=env, timeout=120)
        said = got.stderr.decode("utf-8", "replace").splitlines()
        trace, said = (said or [""])[0], "".join(x + "\n" for x in said[1:])
        traces[trace.split(":")[0]] = traces.get(trace.split(":")[0], 0) + 1
        problem = None
        if got.stdout.decode("utf-8", "replace") != want.replace(str(b), str(a)):
            problem = f"printed {got.stdout[:120]!r}, the hook prints {want[:120]!r}"
        elif got.returncode != 0:
            problem = f"exit {got.returncode}"
        elif said != want_err.replace(str(b), str(a)):
            problem = f"stderr {said[:120]!r}, the hook's stderr {want_err[:120]!r}"
        elif n in quiet and trace != "silent":
            problem = "handed to Python, though no prompt event can ever be answered"
        elif _state(a) != _state(b):
            problem = f"state {_state(a)} against the hook's {_state(b)}"
        if problem and first is None:
            first = f"event {n} ({label}, {trace}): {problem}"
        bad += [1] * bool(problem)
        if n < 40 and n not in changes:
            expected_head.append((stdin[c], want.replace(str(b), str(c))))
    for stdin_c, want in expected_head:                  # the in-process reference against the real hook process
        real = subprocess.run([sys.executable, "-S", "-B", str(c / ".claude" / "hooks" / "reflex.py"), "--hook"],
                              input=stdin_c, capture_output=True, cwd=str(c), timeout=120, env={**os.environ, "CLAUDE_PROJECT_DIR": str(c)})
        if real.stdout.decode("utf-8", "replace") != want:
            first = first or f"the reference differs from the real hook process: {real.stdout[:100]!r} against {want[:100]!r}"
            bad.append(1)
    note.append(f"differential: {len(events)} events, {len(bad)} differences; native silent {traces.get('silent', 0)}, handed off {traces.get('defer', 0)}")
    return [f"{len(bad)} of {len(events)} events differ; first: {first}"] if bad else []


def _wiring(base: Path) -> list:
    """What install promises, native program or not."""
    bad, mod = [], _installer()
    w = _repo(base / "w")
    mod.install(w)
    mod.install(w)                                       # twice: nothing may be added twice
    settings = json.loads((w / ".claude" / "settings.json").read_text(encoding="utf-8"))
    groups = settings.get("hooks", {}).get("UserPromptSubmit", [])
    bad += [f"wired {len(groups)} UserPromptSubmit groups, wanted 1 running the one line"] * (
        len(groups) != 1 or [h.get("command") for h in groups[0].get("hooks", [])] != [LINE])
    for name in ("nerve.py", "reflex.py", "hookkit.py"):
        bad += [f"{name} was not copied"] * (not (w / ".claude" / "hooks" / name).is_file())
    bad += ["the default reflex table was not written"] * (not (w / reflex.TABLE).is_file())
    status = kit.git(w, "status", "--porcelain", "--untracked-files=all")
    bad += [f"a built file shows up in git status: {status!r}"] * ("lace-nerve" in status)
    asked = json.dumps({"hook_event_name": "UserPromptSubmit", "cwd": str(w), "prompt": "what changed"})
    env = {**os.environ, "CLAUDE_PROJECT_DIR": str(w), "LACE_NERVE_PYTHON": sys.executable}
    line = LINE.replace("python -S -B", f'"{sys.executable}" -S -B')
    for label, hide in (("as installed", False), ("with the program taken away", True)):
        if hide:
            (w / ".claude" / "hooks" / PROGRAM).unlink(missing_ok=True)
        done = subprocess.run(["sh", "-c", line], input=asked, capture_output=True, text=True, cwd=str(w), env=env, timeout=120)
        try:
            out = json.loads(done.stdout)
        except ValueError:
            out = {}
        bad += [f"the wired line, {label}, did not answer 'what changed': {done.stdout[:80]!r} {done.stderr[:200]!r}"] * (
            out.get("decision") != "block" or "untracked.txt" not in out.get("reason", ""))
    r = _repo(base / "r")                                # route.reflex's own hook is wired here: refuse before writing
    (r / ".claude").mkdir()
    (r / ".claude" / "settings.json").write_text(json.dumps({"hooks": {"UserPromptSubmit": [{"hooks": [
        {"type": "command", "command": 'python -S -B "$CLAUDE_PROJECT_DIR/.claude/hooks/reflex.py" --hook'}]}]}}), encoding="utf-8")
    try:
        mod.install(r)
        bad.append("install did not refuse where route.reflex is wired")
    except SystemExit as stop:
        bad += [f"the refusal does not say why: {stop}"] * ("route.reflex" not in str(stop))
    bad += ["the refused install wrote files"] * (r / ".claude" / "hooks").exists()
    return bad


def _speed(base: Path, note: list) -> list:
    import statistics
    import time
    a = base / "a"
    program, hook = a / ".claude" / "hooks" / PROGRAM, a / ".claude" / "hooks" / "reflex.py"
    env = {**os.environ, "LACE_NERVE_TRACE": "1", "LACE_NERVE_PYTHON": sys.executable}
    fresh = base / "t" / "fresh_big.jsonl"
    silent = 0
    for n in range(300):
        ask = json.dumps({"hook_event_name": "UserPromptSubmit", "cwd": str(a), "transcript_path": str(fresh),
                          "prompt": f"{ORDINARY[n % 14]} number {n}"})         # the first 14 are ordinary sentences
        got = subprocess.run([str(program)], input=ask.encode(), capture_output=True, cwd=str(a), env=env, timeout=60)
        silent += got.stderr.startswith(b"silent") and got.stdout == b""
    bad = [f"only {silent} of 300 ordinary prompts were answered by the native program alone (95% wanted)"] * (silent < 285)
    one = json.dumps({"hook_event_name": "UserPromptSubmit", "cwd": str(a), "transcript_path": str(fresh),
                      "prompt": "fix the parser in billing.py"}).encode()

    def median(argv) -> float:
        took = []
        for _ in range(40):
            began = time.perf_counter()
            subprocess.run(argv, input=one, capture_output=True, cwd=str(a), env=env, timeout=60)
            took.append((time.perf_counter() - began) * 1000)
        return statistics.median(took)
    native, python = median([str(program)]), median([sys.executable, "-S", "-B", str(hook), "--hook"])
    hit = json.dumps({"hook_event_name": "UserPromptSubmit", "cwd": str(a), "prompt": "which branch"}).encode()
    began = time.perf_counter()
    for _ in range(10):
        subprocess.run([str(program)], input=hit, capture_output=True, cwd=str(a), env=env, timeout=60)
    handoff = (time.perf_counter() - began) * 100
    note.append(f"fast path: {silent} of 300 ordinary prompts silent natively; a prompt that matches nothing: native {native:.1f} ms, "
                f"python hook {python:.1f} ms ({python / native:.0f}x); a phrase handed off: {handoff:.0f} ms (40, 40 and 10 runs, this machine)")
    return bad + [f"native ({native:.1f} ms) is not faster than the python hook ({python:.1f} ms)"] * (native >= python)


def selftest(count: int = 330, only_differential: bool = False) -> int:
    import tempfile
    base, bad, note = Path(tempfile.mkdtemp(prefix="nerve-")).resolve(), [], []
    try:
        if not shutil.which("rustc"):
            bad = _wiring(base)
            note = ["python path only: no rustc on this machine, the native program was not built or tested"]
        else:
            bad = _differential(base, count, note)
            if not only_differential:
                bad += _speed(base, note) + _wiring(base)
    finally:
        shutil.rmtree(base, ignore_errors=True)
    for line in note:
        print("  " + line)
    return kit.report("route.nerve", bad)


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    if sys.argv[1:2] == ["--soak"]:
        sys.exit(selftest(int(sys.argv[2]), only_differential=True))
    if sys.argv[1:2] == ["compile"]:
        top = kit.root({"cwd": sys.argv[2] if len(sys.argv) > 2 else "."})
        print(f"{top}: " + ("table written" if compile_table(top, top / ".claude" / "hooks") else "no table (the program hands every prompt off)"))
        sys.exit(0)
    kit.run(reply)
