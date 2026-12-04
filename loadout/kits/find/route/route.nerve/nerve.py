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
a `.git` folder it cannot show git will accept (git would then answer from a repo in a folder above),
a .claude/reflexes.json that differs by one byte from the copy in its table or is not a regular file, no table, a
prompt equal to a phrase,
the idle-toll marker, a transcript path pathlib would rewrite, a transcript whose last assistant row it cannot
read exactly or that is idle and large.
The table (lace-nerve.tab, beside the program, never tracked) is written here in Python, so the allowlist that
decides which rows may fire stays in one place: reflex.py. No table is written (so every prompt is handed off)
when a row's fate depends on more than the bytes of reflexes.json: a refused row, an ls or python row (their
paths can change under them), a file over 64 KB, or a checkout whose git folder git cannot name.
Three rules keep the proof small, each learned from an attacker's finding (2026-12-04) and each with its own test:
the native reader accepts LESS than json.loads, never more (the selftest fuzzes that through a probe build of the
same source); the reflex file is compared byte for byte; a path is used only when pathlib would not rewrite it.
Not defended: someone who can write in .claude/hooks/ or in the git folder. They can replace the hook itself.
Not compared: what the interpreter prints by itself when the environment tells it to (PYTHONVERBOSE and the like).
`--selftest` and `--soak` run from this piece's folder in GithubMaster (they need install.py and nerve.rs), not from
an installed .claude/hooks/.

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
    """The table for the checkout `top`, or None when silence could not be proven from it: see the docstring's list."""
    read = lambda: reflex.table_bytes(top)[0]      # noqa: E731   bounded, a regular file only: the reflex's own reader
    before = read()
    good, refused = reflex.load_table(top)
    home, fallback = kit.home(top), top / ".claude"
    markers = [home / reflex.MARKER, fallback / reflex.MARKER]
    if read() != before or refused or home == fallback:
        return None                # changed while read; a refusal (a file too big or not regular is one) is a stderr line
                                   # on every prompt; git cannot name its folder
    if any(row["run"][0] != "git" for row in good):
        return None                # an ls or python row is judged against files that can change without this file changing
    if any(c in str(x) for x in (top, *markers) for c in "\t\n\r") or str(Path(str(top))) != str(top):
        return None
    phrases = sorted({x for row in good for x in row["say"] if x and x.isascii()})     # an ASCII prompt never equals another
    return "\n".join(["lace-nerve 2", f"top\t{top}"] + [f"marker\t{m}" for m in dict.fromkeys(markers)]
                     + ["table\tabsent" if before is None else f"table\thex\t{before.hex()}"] + [f"phrase\t{x}" for x in phrases]) + "\n"


def compile_table(top: Path, dest: Path = HERE) -> bool:
    """Write dest/lace-nerve.tab for `top` when it differs from what is there. False: no table (the program hands off).
    Written to a new file with a random name and moved into place: never through a link someone left there."""
    import tempfile
    path, text = dest / TAB, table_text(top)
    try:
        if text is None:
            path.unlink(missing_ok=True)
            return False
        if path.is_symlink() or not path.is_file() or path.read_text(encoding="utf-8") != text:
            handle, name = tempfile.mkstemp(dir=dest, prefix="lace-nerve-", suffix=".tmp")
            try:
                with os.fdopen(handle, "w", encoding="utf-8", newline="\n") as out:
                    out.write(text)
                os.replace(name, path)
            except OSError:
                Path(name).unlink(missing_ok=True)
                raise
    except OSError:
        return False
    return True


BUILD_SAID = [""]                  # why the last build() gave None: a failed build must not look like "no rustc here"


def build(dest: Path, source: Path | None = None) -> Path | None:
    """Build the native program into dest/ with rustc. None when there is no rustc, no source or the build fails
    (BUILD_SAID[0] then says which, with the compiler's last lines)."""
    rustc, source = shutil.which("rustc"), source or HERE / "nerve.rs"
    BUILD_SAID[0] = "" if rustc and source.is_file() else "no rustc on PATH" if not rustc else f"no {source.name} beside nerve.py"
    if not rustc or not source.is_file():
        return None
    out, new = dest / PROGRAM, dest / ("lace-nerve-new" + Path(PROGRAM).suffix)
    try:
        if out.is_file() and out.stat().st_mtime >= source.stat().st_mtime:
            return out                                  # already built from this source
        done = subprocess.run([rustc, "-O", "-o", str(new), str(source)], capture_output=True, text=True, timeout=600)
        if done.returncode != 0 or not new.is_file():
            BUILD_SAID[0] = "rustc could not build it: " + " | ".join(done.stderr.strip().splitlines()[:6])[:600]
            return None
        new.replace(out)
    except (OSError, subprocess.SubprocessError) as err:
        BUILD_SAID[0] = f"rustc could not be run: {err}"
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
        "old_200k_back": dump([row(120, big)]) + dump([row(1, None, role="user", pad="p" * 1000)] * 200),   # inside the tail, far from its end
        "idle_150001": dump([row(120, {"input_tokens": 150_001})]),                                         # one token over the line
        # a newest row Python cannot read (a whole number past its 4300-digit limit; a raw control byte) over an idle one
        "bignum_newest": dump([row(120, big)]) + dump([{**row(1, small), "n": 7}]).replace(b'"n": 7', b'"n": ' + b"9" * 5000),
        "bignum_301": dump([row(120, big)]) + dump([{**row(1, small), "n": 7}]).replace(b'"n": 7', b'"n": ' + b"9" * 301),
        "control_newest": dump([row(120, big)]) + dump([{**row(1, small), "n": "a-b"}]).replace(b"a-b", b"a\x01b"),
        "noise_then_idle": dump([row(120, big)]) + b"plain noise, not a row\n\n{\n",
        # the newest row IS idle and large, and only Python can read it (301 digits; a lone surrogate): never skip to the older, fresh one
        "idle_only_python_reads": dump([row(1, small)]) + dump([{**row(120, big), "n": 7}]).replace(b'"n": 7', b'"n": ' + b"9" * 301),
        "idle_lone_surrogate": dump([row(1, small)]) + dump([{**row(120, big), "n": "a-b"}]).replace(b"a-b", b"\\ud800"),
    }
    paths = {}
    for name, data in made.items():
        (folder / f"{name}.jsonl").write_bytes(data)
        paths[name] = str(folder / f"{name}.jsonl")
    (folder / "a_folder").mkdir()
    paths.update(a_folder=str(folder / "a_folder"), missing=str(folder / "missing.jsonl"), slash=paths["idle_big"] + "/", none="",
                 slash_dot=paths["idle_big"] + "/.", dot_inside=str(folder) + "/./idle_big.jsonl",
                 double_slash=str(folder) + "//idle_big.jsonl", dot_dot=str(folder / "a_folder") + "/../idle_big.jsonl",
                 relative="idle_big.jsonl", backslash=paths["idle_big"] + "\\")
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
        # a fresh prompt first clears the last state's marker, so the native program itself has to judge this state
        out += [(f"toll {name}: a fresh prompt before it", event("fix the parser", "fresh_big")),
                (f"toll {name}", event("fix the parser", name)), (f"toll {name} again", event("fix the parser", name)),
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
    return (os.path.lexists(home / reflex.MARKER), [json.loads(x)["reflex"] for x in ledger], (home / kit.ERRORS).is_file())


def _reference(stdin: bytes, top: Path) -> tuple:
    """(stdout, stderr) of `python -S -B reflex.py --hook` for these bytes when run in `top`, computed in this
    process (hookkit.event and run, with the folder and CLAUDE_PROJECT_DIR the hook process would have)."""
    import contextlib
    import io
    was, kept = os.getcwd(), os.environ.get("CLAUDE_PROJECT_DIR")
    os.chdir(top)
    os.environ["CLAUDE_PROJECT_DIR"] = str(top)
    said, ev = io.StringIO(), {}
    try:
        with contextlib.redirect_stderr(said):
            try:                                         # hookkit.event: bytes that are no JSON are an empty event,
                got = json.loads(stdin.decode("utf-8") or "{}")
            except ValueError:                           # and anything else (nesting too deep to read) is an error
                got = {}                                 # the hook swallows and records, as below
            ev = got if isinstance(got, dict) else {}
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
        return [f"no native program was built ({BUILD_SAID[0]})"]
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
    plain = lambda prompt, **more: json.dumps({"hook_event_name": "UserPromptSubmit", "cwd": "{TOP}", "prompt": prompt, **more})  # noqa: E731

    def step(label, prompt, change=None, **more):
        events.append((label, plain(prompt, **more)))
        if change is not None:
            changes[len(events) - 1] = (label, change)
    # rows whose fate hangs on files: the paths change, reflexes.json does not (an attacker's finding)
    hangs = reflex.DEFAULT + [{"say": ["lsdocs"], "run": ["ls", "docs"]}, {"say": ["selfcheck"], "run": ["python", "-B", "tools/check.py", "--selftest"]}]

    def make_docs(tops):
        for top in tops:
            (top / "docs").mkdir(exist_ok=True)
            (top / reflex.TABLE).write_text(json.dumps(hangs), encoding="utf-8")

    def break_paths(tops):
        for top in tops:
            (top / "docs").rmdir()
            if hasattr(os, "symlink"):
                os.symlink(base, top / "docs")           # now it points out of the checkout: the row is refused
            (top / "tools" / "check.py").unlink()
    step("rows that hang on files", "fix the parser", make_docs)
    step("rows that hang on files: a phrase", "lsdocs")
    step("their paths changed under them", "hello there", break_paths)
    step("their paths changed: a phrase", "selfcheck")
    step("their paths changed: an ordinary prompt", "fix the parser")

    # what a clone can put where the table should be: a folder, a link to a device, a pipe, a file too big to read.
    # The table compiled before still says "bytes X" or "absent": the program must see the path changed kind.
    def kind(make):
        def change(tops):
            for top in tops:
                path = top / reflex.TABLE
                path.rmdir() if path.is_dir() and not path.is_symlink() else path.unlink(missing_ok=True)
                make(path)
        return change
    step("no table at all", "fix the parser", kind(lambda path: None))
    step("no table at all: again, now compiled as absent", "fix the parser")
    step("a folder where the table was absent", "fix the parser", kind(lambda path: path.mkdir()))
    step("a folder there: a phrase", "status")
    if hasattr(os, "mkfifo") and os.path.exists("/dev/zero"):
        step("no table again", "fix the parser", kind(lambda path: None))
        step("no table again: compiled as absent", "hello")
        step("a link to /dev/zero where the table was absent", "fix the parser", kind(lambda path: os.symlink("/dev/zero", path)))
        step("a link to /dev/zero: a phrase", "status")
        step("no table once more", "fix the parser", kind(lambda path: None))
        step("no table once more: compiled as absent", "hello")
        step("a pipe where the table was absent", "fix the parser", kind(lambda path: os.mkfifo(path)))
        step("a pipe there: a phrase", "status")
    step("a table too big to read", "fix the parser", kind(lambda path: path.write_text(json.dumps(table) + " " * reflex.MAX_TABLE, encoding="utf-8")))
    step("too big: a phrase", "status")
    step("a good table again", "fix the parser", kind(lambda path: path.write_text(json.dumps(table), encoding="utf-8")))
    step("a good table again: a phrase", "ping")

    # an edit of the same size with the file's time put back (cp -p, rsync -t do this)
    def same_size(tops):
        for top in tops:
            was = (top / reflex.TABLE).stat()
            (top / reflex.TABLE).write_text(json.dumps(table).replace('"ping"', '"pong"'), encoding="utf-8")
            os.utime(top / reflex.TABLE, ns=(was.st_atime_ns, was.st_mtime_ns))
    step("a table to edit in place", "fix the parser", json.dumps(table))
    step("edited in place, same size, same time", "pong", same_size)
    step("the old phrase after that edit", "ping")

    # git cannot name its folder: hookkit.home falls back to .claude/, where a marker then lives
    heads = {}

    def hurt_git(tops):                                   # a config git stops on: it names no folder, and looks no further up
        for top in tops:
            heads[top] = (top / ".git" / "config").read_bytes()
            (top / ".git" / "config").write_bytes(b"garbage[[[\n")
            (top / ".claude" / reflex.MARKER).write_text("{}", encoding="utf-8")

    def heal_git(tops):
        for top in tops:
            (top / ".git" / "config").write_bytes(heads[top])
            (top / ".claude" / reflex.MARKER).unlink(missing_ok=True)
            (top / ".git" / reflex.MARKER).write_text("{}", encoding="utf-8")    # a marker where git's folder is, now that git answers
    step("git damaged, a marker in the fallback place", "hi", hurt_git)
    step("git damaged: again", "hi")
    step("git healed", "fix the parser", heal_git)
    step("git healed: again", "fix the parser")

    # a repo ABOVE the checkout, with its own table: a git folder git does not accept sends git up there
    upstairs = [{"say": ["upstairs"], "run": ["git", "log", "--oneline", "-n", "1"]}]
    kept = {}

    def parent(tops):
        for args in (("init", "-q"), ("config", "user.email", "t@t"), ("config", "user.name", "t"), ("commit", "-q", "--no-verify", "--allow-empty", "-m", "up")):
            kit.git(base, *args)
        (base / ".claude").mkdir(exist_ok=True)
        (base / reflex.TABLE).write_text(json.dumps(upstairs), encoding="utf-8")

    def damage(name, data):
        def change(tops):
            for top in tops:
                kept[top] = (name, (top / ".git" / name).read_bytes())
                (top / ".git" / name).write_bytes(data)
        return change

    def mend(tops):
        for top in tops:
            if (top / ".git-away").exists():
                (top / ".git-away").rename(top / ".git")
            if top in kept:
                (top / ".git" / kept[top][0]).write_bytes(kept.pop(top)[1])
            for name in ("objects", "refs"):
                if (top / ".git" / (name + "-away")).exists():
                    (top / ".git" / (name + "-away")).rename(top / ".git" / name)

    def away(name):
        def change(tops):
            for top in tops:
                (top / ".git" / name).rename(top / ".git" / (name + "-away")) if name else (top / ".git").rename(top / ".git-away")
        return change

    def no_parent(tops):
        mend(tops)
        shutil.rmtree(base / ".git", ignore_errors=True)
        shutil.rmtree(base / ".claude", ignore_errors=True)
    step("a repo above, the checkout healthy: its phrase is not ours", "upstairs", parent)
    step("a repo above: an ordinary prompt", "fix the parser")
    for label, change in (("HEAD is garbage", damage("HEAD", b"garbage\n")), ("HEAD points outside refs", damage("HEAD", b"ref: foo/x\n")),
                          ("objects/ is gone", away("objects")), ("refs/ is gone", away("refs")),
                          ("a commondir that leads nowhere", lambda tops: [(top / ".git" / "commondir").write_text("nowhere\n", encoding="utf-8") for top in tops]),
                          ("the git folder is gone", away(""))):
        step(f"a repo above, {label}: the phrase of the repo above", "upstairs", change)
        step(f"a repo above, {label}: an ordinary prompt", "fix the parser")
        step(f"a repo above, {label}: mended", "fix the parser",
             lambda tops: (mend(tops), [(top / ".git" / "commondir").unlink(missing_ok=True) for top in tops]))
    step("the repo above is gone", "fix the parser", no_parent)
    step("the repo above is gone: again", "upstairs")

    # a marker that is a link to nowhere: Python sees it (lexists) and removes it
    step("a marker that is a dangling link", "fix the parser",
         lambda tops: [os.symlink("nowhere", top / ".git" / reflex.MARKER) for top in tops] if hasattr(os, "symlink") else None)
    step("after the dangling marker", "fix the parser")

    # the edges of the toll, written the moment before they are judged
    def idle(seconds, usage):
        def change(tops):
            import datetime
            when = (datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(seconds=seconds)).isoformat(timespec="milliseconds").replace("+00:00", "Z")
            Path(edge).write_text(json.dumps({"type": "assistant", "timestamp": when, "message": {"role": "assistant", "content": [], "usage": usage}}) + "\n",
                                  encoding="utf-8")
        return change
    edge = str(Path(paths["idle_big"]).with_name("edge.jsonl"))
    step("idle one hour and five seconds, large", "fix the parser", idle(3605, {"input_tokens": 200_000}), transcript_path=edge)
    step("the same gap again (its marker)", "fix the parser", transcript_path=edge)
    step("idle 57 minutes, large", "fix the parser", idle(3420, {"input_tokens": 200_000}), transcript_path=edge)
    step("idle two hours, exactly the line", "fix the parser", idle(7200, {"input_tokens": 150_000}), transcript_path=edge)
    step("idle two hours, one token over the line", "fix the parser", idle(7200, {"input_tokens": 150_001}), transcript_path=edge)
    step("after the edges", "fix the parser")
    events.append(("the default table back", json.dumps({"hook_event_name": "UserPromptSubmit", "cwd": "{TOP}", "prompt": "fix the parser"})))
    changes[len(events) - 1] = ("the default again", json.dumps(reflex.DEFAULT))
    for prompt in ("elsewhere", "fix the parser", "status"):
        events.append((f"another checkout's folder: {prompt!r}", json.dumps({"hook_event_name": "UserPromptSubmit", "cwd": str(other), "prompt": prompt})))
    quiet = {len(events) + n for n in range(2)}          # no prompt event: the native program must not even start Python
    events += [("a Stop event", json.dumps({"hook_event_name": "Stop", "cwd": "{TOP}", "prompt": "status"})),
               ("an event with no name", json.dumps({"cwd": "{TOP}", "prompt": "status"}))]
    # text no person typed (hookkit.from_person): Python's hook reads the prompt without it, so a phrase can stand
    # behind a block the model was sent; the native program reads the whole prompt and must hand these off
    for mark in kit.MACHINE_TAGS:
        for n, shape in enumerate((f"<{mark}>x</{mark}>status", f"<{mark} id=1>\nx\n</{mark}>\nwhat changed?", f"status<{mark}>x</{mark}>",
                                   f"sta<{mark}>x</{mark}>tus", f"<{mark}>x status", f"<{mark}up>x</{mark}up>status",
                                   f"<{mark}>a</{mark}><{mark}>b</{mark}> status ", f"fix the parser <{mark}>status</{mark}>")):
            step(f"machine text <{mark}> shape {n}", shape, transcript_path=paths["fresh_big"])
    for head in kit.MACHINE_HEADS:
        for n, shape in enumerate((head + " status", " \t\r\n\f\v" + head + "]\nstatus", "\x1c" + head + " status", "status " + head, head[:-1])):
            step(f"machine head {head!r} shape {n}", shape, transcript_path=paths["fresh_big"])
    step("machine text behind an idle, large session", f"<{kit.MACHINE_TAGS[0]}>done</{kit.MACHINE_TAGS[0]}>", transcript_path=paths["idle_big"])
    for head in kit.MACHINE_HEADS:                      # nothing a person typed: never tolled, and the marker stays as it was
        step(f"machine head {head!r} behind an idle, large session", head + " a task ended", transcript_path=paths["idle_big"])
    step("a person's prompt in that idle, large session: tolled", "fix the parser", transcript_path=paths["idle_big"])
    step("a machine notice that meets the toll's marker", kit.MACHINE_HEADS[0] + " again", transcript_path=paths["idle_big"])
    step("a machine block that meets the toll's marker", f"<{kit.MACHINE_TAGS[1]}>ci</{kit.MACHINE_TAGS[1]}>", transcript_path=paths["idle_big"])
    step("after the machine text", "fix the parser", transcript_path=paths["fresh_big"])
    # nesting: the native reader stops at 64 levels and hands anything deeper to Python, whose own reader gives up
    # further on, and then writes its error file (a file changed: the native program may never be silent there)
    deep = lambda n: '{"hook_event_name": "Stop", "cwd": "{TOP}", "x": ' + "[" * n + "]" * n + "}"   # noqa: E731
    quiet.add(len(events))
    handed = {len(events) + 1, len(events) + 2}
    events += [("nested 64 deep, the native reader's limit", deep(64)), ("nested 65 deep, one past it", deep(65)),
               ("nested 20,000 deep: past Python's own reader too", deep(20_000))]
    traces, first, expected_head = {}, None, []
    for n, (label, template) in enumerate(events):
        if n in changes and changes[n][1] == "SCRIPT":
            for top in (a, b):                           # not the third twin: its replay of the first events comes after this
                (top / "tools").mkdir(exist_ok=True)
                (top / "tools" / "check.py").write_text("print('checked')\n", encoding="utf-8")
        elif n in changes and callable(changes[n][1]):
            changes[n][1]((a, b))                        # not the third twin: its replay of the first events comes after this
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
        elif n in handed and not trace.startswith("defer"):
            problem = "read natively, though it is nested deeper than the native reader's limit"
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
    subprocess.run([sys.executable, "-S", "-B", str(c / ".claude" / "hooks" / "reflex.py"), "--hook"], capture_output=True, cwd=str(c), timeout=120,
                   input=deep(20_000).replace("{TOP}", json.dumps(str(c))[1:-1]).encode("utf-8"), env={**os.environ, "CLAUDE_PROJECT_DIR": str(c)})
    if _state(c)[2] != _state(b)[2]:
        first = first or f"the reference differs from the real hook process on an event nested 20,000 deep: error file {_state(b)[2]} against {_state(c)[2]}"
        bad.append(1)
    note.append(f"differential: {len(events)} events, {len(bad)} differences; native silent {traces.get('silent', 0)}, handed off {traces.get('defer', 0)}")
    return [f"{len(bad)} of {len(events)} events differ; first: {first}"] if bad else []


def _mirrored() -> list:
    """The lists the native program copies from hookkit.py, compared with hookkit's own: a tag added there and not
    here would leave the native program silent on a prompt Python reads differently."""
    import re
    source, bad = (HERE / "nerve.rs").read_text(encoding="utf-8"), []
    for name, mine in (("MACHINE_TAGS", list(kit.MACHINE_TAGS)),):
        found = re.search(r"const %s: [^=]+= (\[.*?\]);" % name, source)
        theirs = json.loads(found.group(1)) if found else None
        bad += [f"nerve.rs {name} is {theirs}, hookkit.py has {mine}"] * (theirs != mine)
    return bad


def _grammar(base: Path, note: list) -> list:
    """Rule 1, tested directly: a probe build of nerve.rs answers one question per line (its JSON reader, squash,
    its timestamp reader, its path test) and every answer it GIVES must be Python's. What it declines is not judged
    here, except that the plain, well-formed lines must be read (a reader that refuses everything would pass)."""
    import datetime
    import random
    rustc, probe = shutil.which("rustc"), base / ("lace-probe" + Path(PROGRAM).suffix)
    done = subprocess.run([rustc, "-O", "--cfg", "lace_probe", "-o", str(probe), str(HERE / "nerve.rs")], capture_output=True, text=True, timeout=600)
    if done.returncode != 0:
        return [f"the probe build failed: {done.stderr[-300:]}"]
    rng, bad = random.Random(11), []

    def ask(kind: str, payloads: list) -> list:
        sent = b"".join(kind.encode() + x.replace(b"\n", b" ") + b"\n" for x in payloads)
        got = subprocess.run([str(probe)], input=sent, capture_output=True, timeout=300).stdout.decode("utf-8", "replace").split("\n")
        return got[:len(payloads)] if len(got) >= len(payloads) else got + ["?"] * (len(payloads) - len(got))

    def canon(v):
        if isinstance(v, dict):
            return {k: canon(x) for k, x in v.items()}
        if isinstance(v, list):
            return []
        if isinstance(v, bool) or v is None or isinstance(v, str):
            return (type(v).__name__, v)
        return (type(v).__name__, repr(v))

    # --- the JSON reader
    seeds = [json.dumps(x, ensure_ascii=n % 2 == 0).encode("utf-8") for n, x in enumerate([
        {"type": "assistant", "timestamp": "2026-12-04T05:00:00.123Z", "isSidechain": False,
         "message": {"role": "assistant", "content": [{"type": "text", "text": "ok \u00e9 \U0001f600 \"q\" \\ /"}],
                     "usage": {"input_tokens": 12, "cache_creation_input_tokens": 0, "cache_read_input_tokens": 200000}}},
        {"hook_event_name": "UserPromptSubmit", "cwd": "/home/u/repo", "prompt": "status?\t please", "transcript_path": "/t/a.jsonl"},
        {"a": [1, 2.5, -3, 1e5, 1.5E-3, True, None, {"b": {"c": [[], {}]}}], "s": "tab\there\nnewline\u2028x", "z": 0, "n": -0.0},
        "a plain string", 12345678901234567890, -1.25, [], {}, None, True])]
    seeds += [b'{"k": 1, "k": 2, "j": {"k": "x", "k": "y"}}', b' \t{"a" : 1 } \r', b'{"a":"\\ud83d\\ude00 \\u00e9 \\u0041 \\/ \\b\\f\\n\\r\\t"}']
    floor = ask("J", seeds)
    bad += [f"the native reader refused a plain line: {seeds[n][:60]!r}" for n, got in enumerate(floor) if got in ("-", "?")][:3]
    odd = [b"NaN", b"Infinity", b"-Infinity", b"01", b"-", b"1.", b".5", b"+1", b"1e", b"1e+", b"0x10", b"1_0", b"-0", b"-0.0e-0",
           b"1" * 299, b"1" * 300, b"1" * 301, b"9" * 4300, b"9" * 4301, b"9" * 5000, b"1." + b"0" * 5000, b"1e" + b"9" * 400,
           b"[" * 60 + b"]" * 60, b"[" * 65 + b"]" * 65, b"[" * 70 + b"]" * 70, b"[" * 2000 + b"]" * 2000, b'{"a":' * 80 + b"1" + b"}" * 80,
           b'"\\ud800"', b'"\\udc00"', b'"\\ud800\\udc00"', b'"\\ud800\\u0041"', b'"\\u12"', b'"\\x41"', b'"\xff"', b'"\xc3"', b'"\xed\xa0\x80"',
           b'"\x01"', b'"\x1f"', b'"\x7f"', b'"\t"', b"\xef\xbb\xbf{}", b"{}\x0b", b"\x0c{}", b"\xc2\xa0{}", b"{} {}", b"{},", b"[1,]", b'{"a":1,}',
           b"{'a': 1}", b"{a: 1}", b"tru", b"nul", b"True", b"None", b"", b" ", b"\x00", b'{"a"\x00:1}', b'"a\\\n"', b"/* c */ 1", b"1 // c"]
    lines = seeds + odd
    for seed in seeds[:6] + odd[:8]:
        for _ in range(1500):
            x = bytearray(seed)
            for _ in range(rng.randint(1, 3)):
                at, how = rng.randrange(len(x) + 1), rng.random()
                if how < 0.3 and x:
                    x[min(at, len(x) - 1)] = rng.choice(b'"\\{}[],:0123456789-+.eE tfn\x00\x01\x1f\x7f\x80\xff\xc3\xa9u')
                elif how < 0.55:
                    x[at:at] = bytes([rng.choice(b'"\\{}[],:0123456789-+.eE \t\rtfnu\x00\x0b\x80\xed\xa0')]) * rng.choice((1, 1, 1, 2, 400))
                elif how < 0.75 and x:
                    del x[min(at, len(x) - 1):min(at, len(x) - 1) + rng.randint(1, 4)]
                elif how < 0.9:
                    x[at:at] = x[rng.randrange(len(x) + 1):][:rng.randint(1, 12)]
                else:
                    del x[at:]
            lines.append(bytes(x).replace(b"\n", b" "))
    answers, read = ask("J", lines), 0
    for line, got in zip(lines, answers):
        if got == "-":
            continue
        read += 1
        try:
            want = json.loads(line.decode("utf-8"))
        except (ValueError, RecursionError) as err:      # UnicodeDecodeError is a ValueError
            bad.append(f"the native reader read a line Python refuses ({str(err)[:50]}): {line[:80]!r}")
            continue
        try:
            same = canon(json.loads(got)) == canon(want)
        except ValueError:
            same = False
        bad += [f"the native reader read {line[:80]!r} as {got[:80]!r}"] * (not same)
    bad = bad[:5]
    # --- squash, for ASCII text
    alphabet = [chr(c) for c in range(128)] + [" ", " ", "\t", "?", ".", "!", ",", "please", " please", "status", "PLEASE", "/"]
    texts = [w(x) for x in ("status", "what changed", "please", "", "a") for w in WRAPS if w(x).isascii()]
    texts += ["".join(rng.choice(alphabet) for _ in range(rng.randint(0, 12))) for _ in range(6000)]
    for text, got in zip(texts, ask("S", [json.dumps(t).encode() for t in texts])):
        try:
            same = json.loads(got) == reflex.squash(text)
        except ValueError:
            same = False
        if not same:
            bad.append(f"squash differs on {text!r}: native {got[:60]!r}, python {reflex.squash(text)!r}")
            break
    # --- the timestamp reader
    stamps = ["2026-12-04T05:00:00Z", "2026-12-04T05:00:00.123Z", "2026-12-04T05:00:00.123456Z", "2026-12-04T05:00:00+00:00",
              "2024-02-29T23:59:59Z", "1970-01-01T00:00:00Z", "9999-12-31T23:59:59.999999+00:00", "2000-02-29T12:00:00.500Z"]
    floor = ask("T", [json.dumps(t).encode() for t in stamps])
    bad += [f"the native clock refused the usual timestamp {t!r}" for t, got in zip(stamps, floor) if got in ("-", "?")][:2]
    more = stamps + ["2023-02-29T00:00:00Z", "2026-13-01T00:00:00Z", "2026-12-04T24:00:00Z", "2026-12-04T05:00:60Z", "2026-12-04 05:00:00Z",
                     "2026-12-04T05:00:00", "2026-12-04T05:00:00.1Z", "2026-12-04T05:00:00+01:00", "2026-12-04T05:00:00-00:00", "20261204T050000Z",
                     "2026-12-04T05:00:00z", "0000-01-01T00:00:00Z", "1969-12-31T23:59:59Z", "2026-12-04T05:00:00.123+00:00Z"]
    for seed in stamps:
        for _ in range(400):
            x = list(seed)
            for _ in range(rng.randint(1, 2)):
                at = rng.randrange(len(x))
                x[at] = rng.choice("0123456789-:T.Z+ ")
                if rng.random() < 0.2:
                    x.insert(at, rng.choice("0123456789Z+:"))
                if rng.random() < 0.1:
                    del x[rng.randrange(len(x))]
            more.append("".join(x))
    for text, got in zip(more, ask("T", [json.dumps(t).encode() for t in more])):
        if got == "-":
            continue
        try:
            then = datetime.datetime.fromisoformat(text.replace("Z", "+00:00"))
            then = then.replace(tzinfo=datetime.timezone.utc) if then.tzinfo is None else then
            epoch = datetime.datetime(1970, 1, 1, tzinfo=datetime.timezone.utc)
            same = (then - epoch) // datetime.timedelta(seconds=1) == int(got)      # whole seconds, exact (no float)
        except (ValueError, OverflowError):
            same = False
        if not same:
            bad.append(f"the native clock read {text!r} as {got}; Python does not")
            break
    # --- the path test: 1 only where pathlib keeps the text as written
    if os.name == "posix":
        parts = ["a", ".", "..", "", "b.jsonl", " ", "x y", "...", ".hidden", "a\\b"]
        paths = ["/a/b.jsonl", "a/b.jsonl", "/", "", ".", "/.", "a/.", "a//b", "a/", "/a/./b", "./a", "a/..", "//a"]
        paths += [("/" if rng.random() < 0.5 else "") + "/".join(rng.choice(parts) for _ in range(rng.randint(1, 5))) for _ in range(3000)]
        answers = ask("P", [json.dumps(x).encode() for x in paths])
        bad += ["the native path test refuses the usual /a/b.jsonl"] * (answers[0] != "1")
        for text, got in zip(paths, answers):
            if got == "1" and str(Path(text)) != text:
                bad.append(f"the native path test calls {text!r} plain; pathlib rewrites it to {str(Path(text))!r}")
                break
    note.append(f"reader: {len(lines)} damaged JSON lines, {read} read natively, each the same as Python's; "
                f"{len(texts)} squashes, {len(more)} timestamps and 3,013 paths checked the same way")
    return bad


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
    built = mod.install(w)                               # the program is back (the loop above removed it)
    if built:
        hooks, quiet = w / ".claude" / "hooks", json.dumps({"hook_event_name": "UserPromptSubmit", "cwd": str(w), "prompt": "fix the parser"})
        run = lambda value: subprocess.run([str(built)], input=quiet, capture_output=True, text=True, cwd=str(w),  # noqa: E731
                                           env={**env, "LACE_NERVE_TRACE": value}, timeout=120)
        run("1")                                         # the first run hands off and writes the table
        bad += [f"LACE_NERVE_TRACE=1 did not say silent: {run('1').stderr!r}"] * (run("1").stderr.strip() != "silent")
        for value in ("0", "", "yes"):
            bad += [f"LACE_NERVE_TRACE={value!r} wrote to stderr: {run(value).stderr!r}"] * (run(value).stderr != "")
        if hasattr(os, "symlink") and os.name == "posix":
            victim = base / "victim.txt"
            victim.write_text("mine", encoding="utf-8")
            os.symlink(victim, hooks / "lace-nerve.tmp")
            (w / reflex.TABLE).write_text(json.dumps(reflex.DEFAULT) + "\n\n", encoding="utf-8")     # stale: the next run rewrites the table
            run("1")
            bad += ["the table was written through a planted link"] * (victim.read_text(encoding="utf-8") != "mine")
            bad += ["the table was not rewritten after the reflex file changed"] * (run("1").stderr.strip() != "silent")
            left = [x.name for x in hooks.iterdir() if x.name.endswith(".tmp") and x.name != "lace-nerve.tmp"]
            bad += [f"a temporary file was left behind: {left}"] * bool(left)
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

    def refused(repo: Path, why: str) -> None:           # REFUSED before the first write: nothing new in the checkout
        before = sorted(str(x.relative_to(repo)) for x in repo.rglob("*") if ".git/" not in x.as_posix() + "/")
        try:
            mod.install(repo)
            bad.append(f"install did not refuse {why}")
        except SystemExit as stop:
            bad.extend([f"the refusal of {why} does not start with REFUSED: {stop}"] * (not str(stop).startswith("REFUSED")))
        after = sorted(str(x.relative_to(repo)) for x in repo.rglob("*") if ".git/" not in x.as_posix() + "/")
        bad.extend([f"install wrote files before it refused {why}: {sorted(set(after) - set(before))}"] * (after != before))
    for n, text in enumerate(("{bad", "[1]")):           # settings that do not parse, or are no object
        d = _repo(base / f"d{n}")
        (d / ".claude").mkdir()
        (d / ".claude" / "settings.json").write_text(text, encoding="utf-8")
        refused(d, f"settings holding {text!r}")
        bad += ["the damaged settings were written over"] * ((d / ".claude" / "settings.json").read_text(encoding="utf-8") != text)
    if hasattr(os, "symlink") and os.name == "posix":    # links a clone can carry: nothing outside the checkout is written
        outside = base / "outside"
        outside.mkdir()
        mine = outside / "mine.txt"
        mine.write_text("mine", encoding="utf-8")
        k = _repo(base / "k")
        (k / ".claude" / "hooks").mkdir(parents=True)
        for name in ("nerve.py", "reflex.py", "hookkit.py", "lace-nerve", "nerve.py.tmp"):
            os.symlink(mine, k / ".claude" / "hooks" / name)
        mod.install(k)
        bad += ["install wrote through a link at one of its files' names"] * (mine.read_text(encoding="utf-8") != "mine")
        bad += [f"{name} is still a link after install" for name in ("nerve.py", "reflex.py", "hookkit.py") if (k / ".claude" / "hooks" / name).is_symlink()]
        for n, (link, to) in enumerate(((".claude", outside), (".claude/hooks", outside), (".gitignore", mine), (".claude/settings.json", mine))):
            g = _repo(base / f"g{n}")
            (g / link).parent.mkdir(exist_ok=True)
            os.symlink(to, g / link)
            refused(g, f"a link at {link}")
        bad += ["a refused install wrote outside the checkout"] * (mine.read_text(encoding="utf-8") != "mine" or sorted(x.name for x in outside.iterdir()) != ["mine.txt"])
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
    if not (HERE / "install.py").is_file() or not (HERE / "nerve.rs").is_file():
        print("route.nerve: the selftest runs from the piece's folder in GithubMaster (loadout/kits/find/route/route.nerve/): "
              "it needs install.py and nerve.rs, which an installed .claude/hooks/ does not have")
        return 2
    base, bad, note = Path(tempfile.mkdtemp(prefix="nerve-")).resolve(), [], []
    try:
        if not shutil.which("rustc"):
            bad = _wiring(base)
            note = ["python path only: no rustc on this machine, the native program was not built or tested"]
        else:
            bad = _differential(base, count, note)
            if not only_differential:
                bad += _speed(base, note) + _wiring(base) + _grammar(base, note) + _mirrored()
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
