"""route.reflex: A UserPromptSubmit hook that answers an exact read-only phrase with a command's output and blocks the prompt, so no model request is made.

    UserPromptSubmit hook:  python -S -B .claude/hooks/reflex.py --hook
    python reflex.py --selftest

What it does. Two reflexes, both on UserPromptSubmit, both answered with {"decision": "block", "reason": ...}.
Per the hooks reference as quoted in workshop/vaults/wayfinder/neural-lace/02-reflex.md, a blocked prompt's reason is
"Shown to the user" and "Not added to context": the prompt never reaches the model. (The reference itself is not in
this folder; the live run below is what settles it.)

  1. Phrase reflex. .claude/reflexes.json (tracked, the owner edits it) is a list of
     {"say": ["status", "what changed"], "run": ["git", "status", "--short"], "why": "..."}. A prompt fires a row when
     the WHOLE prompt equals one `say` phrase after lowercasing, trimming, collapsing spaces and dropping ONE final
     `?` `.` or `!` and then ONE final `please` ("Status, please." fires; "status??" and "status;" go to the model).
     Never a substring, never a regex: "status of the tests?" goes to the model. `run` is an
     argv list, run without a shell in the repo root, 20 s timeout, output cut to 4,000 characters (head and tail
     kept). Only an allowlist of commands may run (an allowlist of SHAPES, not a sandbox; see "Limit" below): git
     status / git diff --stat / git log / git branch with safe flags (git branch takes no names), ls with flags and
     paths inside the repo (as the system resolves them, links first), and python -B (exactly that flag) <a .py inside the repo>
     with exactly one of --selftest, --help, list, catalog, frontier. Any other row is refused at load with one line
     on stderr and the prompt goes to the model untouched. A prompt starting with `claude:` always goes to the model:
     neither the phrase reflex nor the idle toll touches it (and it leaves the toll marker as it was).
     The answer ends with: [lace reflex: answered by code, 0 model tokens. Start with "claude:" to send it to the model.]
  2. Idle toll. When the transcript's LAST assistant line (main chain, not a sidechain) is over 60 minutes old and its
     message.usage shows a prompt
     (input + cache creation + cache read tokens) over 150,000, the prompt is blocked ONCE, with a note that the cache
     has likely expired, the next request rewrites about that many tokens at the write price, and /compact or /clear
     first is cheaper. The last assistant line is the newest word on the session: with no usage it means no toll, and
     when its time or usage cannot be read it also means no toll; an older row never stands in for it. A prompt that
     starts with `/` (/compact, /clear: the remedy) is never tolled. A marker (lace-idle-toll.json, git folder) lets
     the next prompt of the SAME transcript through for 15 minutes and is cleared by any prompt that meets it.
     Known gap: when the rows after the last assistant line are bigger than 256 KB (a huge paste), no row is found
     and there is no toll. Only a regular file is read (a pipe or a device is no transcript). A phrase reflex that answers does not touch the marker. Only the last 256 KB of the transcript is read.

Limit: the allowlist checks the SHAPE of a row (git/ls flags, a .py path inside the repo, one fixed argument). It does
not make a listed .py script read-only: `python -B tool.py list` runs that script as written, so it can write. A row
that names a script is the owner's trust in that script (the table is tracked and owner-edited). The git, ls rows write
nothing. The selftest pins this limit (a listed script that writes does run).

Every fire appends one JSON line {at, reflex, bytes} to lace-ledger.jsonl in the git folder. State is per worktree,
never tracked. A hook error is swallowed by hookkit and the prompt goes to the model.

Why: a prompt that code can answer in full should not cost a model request (start context plus a turn). The idle toll
is from the spec, which cites ticket 10 of first-whole-preset (294 idle returns = 10.4% of all cost on the owner's
transcripts; the builder of this file did not read that ticket).

Cost every session: 0 bytes at start (no SessionStart output). One hook process per prompt, standard library only,
a table read and one transcript tail read; a matching prompt adds one read-only command (20 s at most).
Measured: not on the bench. One live check, 2026-12-04, cloud container, Claude Code 2.1.336, two twin throwaway repos,
`claude -p "<phrase>" --output-format json`: with this hook installed, "status", "which branch" and "Recent commits?"
each came back with num_turns 0, every usage field 0, duration_api_ms 0, total_cost_usd 0, in 119 to 145 ms, the
result holding the command's output; without the hook "status" took 2 turns, 26,902 cache-write + 26,736 cache-read +
230 output + 4 input tokens, 3,276 ms (one run; the control was not repeated). One hook process alone, 40 runs: 49.8 ms
median when nothing matches, 54.8 ms on a hit. How often a real session's prompts match a phrase is NOT measured.

Standard library only (checkup's `stdlib` check): it runs as `python -S`. The helpers: loadout/kits/hookkit.py
(event, run, root, git, load/save, context, deny, block, replace, prompt, sandbox, report).
"""

from __future__ import annotations

import datetime
import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)] + [str(p) for p in HERE.parents if p.name == "kits"][:1]
import hookkit as kit  # noqa: E402

TABLE = Path(".claude") / "reflexes.json"
LEDGER, MARKER = "lace-ledger.jsonl", "lace-idle-toll.json"
DEFAULT = [
    {"say": ["status", "what changed"], "run": ["git", "status", "--short"], "why": "working tree changes"},
    {"say": ["recent commits"], "run": ["git", "log", "--oneline", "-10"], "why": "the last ten commits"},
    {"say": ["which branch"], "run": ["git", "branch", "--show-current"], "why": "the current branch"},
]
FOOTER = '[lace reflex: answered by code, 0 model tokens. Start with "claude:" to send it to the model.]'
TIMEOUT, CUT = 20, 4000
IDLE_SECONDS, BIG_PROMPT, TAIL_BYTES = 60 * 60, 150_000, 256 * 1024
MARKER_SECONDS = 15 * 60                            # how long a shown toll lets the next prompt of that session through

_BARE = re.compile(r"^[\w./~^@{}:+,=-]+$")          # a revision or a path: no shell characters, no leading dash
_NUM = re.compile(r"^(-\d+|-n\d+|--max-count=\d+)$")
# command prefix -> (flags allowed after it, may it take revisions/paths, may it take a number after -n)
GIT = {
    ("status",): ({"-s", "--short", "-b", "--branch", "--porcelain", "-uno", "--untracked-files=no", "--"}, True),
    ("diff", "--stat"): ({"--cached", "--staged", "--name-only", "--name-status", "--shortstat", "--numstat",
                          "--summary", "--"}, True),
    ("log",): ({"--oneline", "--graph", "--decorate", "--stat", "--shortstat", "--no-merges", "--first-parent",
                "--name-only", "--name-status", "--reverse", "--", "-n"}, True),
    ("branch",): ({"--show-current", "-a", "--all", "-r", "--remotes", "-v", "-vv", "--verbose", "--list"}, False),
}
LS_FLAGS = re.compile(r"^-[1AaCFdhlrStp]+$")
PY_ARGS = {"--selftest", "--help", "list", "catalog", "frontier"}


def inside(top: Path, name: str) -> bool:
    """`name` stays in the checkout when the SYSTEM resolves it, links first: `link/..` reads as the repo root on paper
    (os.path.normpath), but the system follows the link and lands outside (an attacker ran a script outside the repo so)."""
    try:
        (top / name).resolve().relative_to(top.resolve())
    except (ValueError, OSError, RuntimeError):
        return False
    return True


def allowed(top: Path, run) -> str:
    """"" when `run` is an argv list on the read-only allowlist, else the reason it is not."""
    if not isinstance(run, list) or not run or not all(isinstance(x, str) and x for x in run):
        return "run is not a list of non-empty strings"
    head, rest = run[0], run[1:]
    if head == "git":
        for prefix, (flags, bare) in GIT.items():
            if rest[:len(prefix)] != list(prefix):
                continue
            args, after_n = rest[len(prefix):], False
            for arg in args:
                if after_n and arg.isdigit():
                    after_n = False
                elif arg in flags or _NUM.match(arg):
                    after_n = arg == "-n"
                elif bare and _BARE.match(arg) and not arg.startswith(("-", "/")) and ".." not in arg.split("/"):
                    after_n = False                           # a revision, a range such as main..HEAD, or a path
                else:
                    return f"git {' '.join(prefix)}: argument {arg!r} is not on the allowlist"
            return ""
        return "git: only status, diff --stat, log and branch are allowed"
    if head == "ls":
        for arg in rest:
            if arg.startswith("-"):
                if not LS_FLAGS.match(arg):
                    return f"ls: flag {arg!r} is not on the allowlist"
            elif not inside(top, arg):
                return f"ls: {arg!r} is outside the repo"
        return ""
    if head in ("python", "python3"):
        flags = []
        while rest and rest[0].startswith("-"):
            flags.append(rest.pop(0))
        if flags != ["-B"] or len(rest) != 2:
            return "python: only `python -B <script.py> <one argument>` is allowed"
        script, arg = rest
        if arg not in PY_ARGS:
            return f"python: argument {arg!r} must be one of {', '.join(sorted(PY_ARGS))}"
        if not script.endswith(".py") or script.startswith("-") or not inside(top, script) \
                or not (top / script).is_file():
            return f"python: {script!r} is not a .py file inside the repo"
        return ""
    return f"{head!r}: not on the read-only allowlist" if not head.isidentifier() else f"{head}: not on the read-only allowlist"


def squash(text: str) -> str:
    """A prompt or a phrase as it is compared: lowercase, spaces collapsed, then ONE final ? . or ! dropped, then ONE
    final 'please' (with the comma before it). Nothing is dropped twice: "status??" and "status;" go to the model."""
    s = " ".join(text.lower().split())
    if s[-1:] in ("?", ".", "!"):
        s = s[:-1].rstrip()
    if s == "please":
        return ""
    if s.endswith((" please", ",please")):
        s = s[:-6].rstrip().removesuffix(",").rstrip()
    return s


def load_table(top: Path) -> tuple[list, list]:
    """(rows that may fire, one line for each row refused). A missing table is no reflexes."""
    try:
        rows = json.loads((top / TABLE).read_text(encoding="utf-8-sig"))
    except OSError:
        return [], []
    except (ValueError, RecursionError) as err:
        return [], [f"route.reflex: {TABLE.as_posix()} is not JSON ({str(err)[:80]}); no reflexes loaded"]
    if not isinstance(rows, list):
        return [], [f"route.reflex: {TABLE.as_posix()} must be a list; no reflexes loaded"]
    good, refused = [], []
    for n, row in enumerate(rows):
        say = row.get("say") if isinstance(row, dict) else None
        if not (isinstance(say, list) and say and all(isinstance(x, str) and squash(x) for x in say)):
            refused.append(f"route.reflex: row {n} refused: say must be a list of phrases")
            continue
        why = allowed(top, row.get("run"))
        if why:
            refused.append(f"route.reflex: row {n} ({say[0]!r}) refused: {why}")
            continue
        good.append({"say": [squash(x) for x in say], "run": list(row["run"])})
    return good, refused


def cut(text: str) -> str:
    text = text.rstrip()
    if len(text) <= CUT:
        return text or "(no output)"
    mark, n = (lambda k: f"\n... [{k} characters cut] ...\n"), len(text) - CUT
    for _ in range(3):
        n = len(text) - (CUT - len(mark(n)))
    keep = CUT - len(mark(n))
    return text[:keep - keep // 2] + mark(n) + text[len(text) - keep // 2:]


def execute(top: Path, run: list) -> str:
    argv = [sys.executable if run[0] in ("python", "python3") else run[0], *run[1:]]
    env = {**{k: v for k, v in os.environ.items() if not k.startswith("GIT_")}, "GIT_PAGER": "cat",
           "GIT_OPTIONAL_LOCKS": "0", "PYTHONDONTWRITEBYTECODE": "1"}
    try:
        done = subprocess.run(argv, cwd=str(top), capture_output=True, text=True, encoding="utf-8",
                              errors="replace", timeout=TIMEOUT, env=env, stdin=subprocess.DEVNULL)
    except subprocess.TimeoutExpired:
        return f"(stopped: no answer within {TIMEOUT} s)"
    except OSError as err:
        return f"(could not run: {err})"
    out = done.stdout + (("\n" + done.stderr) if done.stderr.strip() else "")
    return cut(out) + (f"\n[exit {done.returncode}]" if done.returncode else "")


def ledger(top: Path, reflex: str, shown: str) -> None:
    try:
        line = {"at": time.strftime("%Y-%m-%dT%H:%M:%S"), "reflex": reflex, "bytes": len(shown.encode("utf-8", "replace"))}
        path = kit.home(top) / LEDGER
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("a", encoding="utf-8") as out:
            out.write(json.dumps(line) + "\n")
    except (OSError, ValueError):
        pass


def last_assistant(ev: dict):
    """(seconds since, prompt tokens) of the transcript's LAST main-chain assistant row, or None. That row is the
    newest word on the session: when it has no usage it gives 0 tokens, and when its time or its usage cannot be read
    the answer is None (no toll). An older row never stands in for it. Only a regular file is read, and only its last
    TAIL_BYTES: when the rows after the last assistant row are bigger than that, there is no row to judge and no toll."""
    path = Path(str(ev.get("transcript_path") or ""))
    try:
        if not path.is_file():                     # a folder, a pipe or a device is no transcript (a pipe would hang)
            return None
        size = path.stat().st_size
        with path.open("rb") as fh:
            fh.seek(max(0, size - TAIL_BYTES))
            raw = fh.read(TAIL_BYTES).decode("utf-8", errors="replace").split("\n")
    except OSError:
        return None
    for line in reversed(raw[1:] if size > TAIL_BYTES else raw):
        try:
            row = json.loads(line)
        except (ValueError, RecursionError):
            continue                               # not a row (a cut line, noise): look further back
        msg = row.get("message") if isinstance(row, dict) else None
        if not isinstance(msg, dict) or msg.get("role") != "assistant" or row.get("isSidechain"):
            continue
        use = msg.get("usage") if isinstance(msg.get("usage"), dict) else {}
        counts = [use.get(k) for k in ("input_tokens", "cache_creation_input_tokens", "cache_read_input_tokens")]
        if any(v is not None and type(v) is not int for v in counts) or not isinstance(row.get("timestamp"), str):
            return None
        try:
            then = datetime.datetime.fromisoformat(row["timestamp"].replace("Z", "+00:00"))
        except ValueError:
            return None
        if then.tzinfo is None:
            then = then.replace(tzinfo=datetime.timezone.utc)
        return (datetime.datetime.now(datetime.timezone.utc) - then).total_seconds(), sum(v or 0 for v in counts)
    return None


def toll(ev: dict, top: Path) -> dict | None:
    marker, asked = kit.home(top) / MARKER, str(ev.get("transcript_path") or "")
    if marker.is_file():                          # the toll was shown: the next prompt of THAT session, soon after, goes through
        paid = kit.load(top, MARKER)
        fresh = isinstance(paid, dict) and paid.get("transcript") == asked and \
            0 <= time.time() - (paid.get("time") if type(paid.get("time")) in (int, float) else 0) <= MARKER_SECONDS
        try:
            marker.unlink()
        except OSError:
            pass
        if fresh:
            return None
    seen = last_assistant(ev)
    if not seen or seen[0] <= IDLE_SECONDS or seen[1] <= BIG_PROMPT:
        return None
    kit.save(top, MARKER, {"at": time.strftime("%Y-%m-%dT%H:%M:%S"), "time": time.time(), "tokens": seen[1], "transcript": asked})
    text = (f"[lace idle toll] This session has been idle about {int(seen[0] // 60)} minutes and its last request "
            f"carried {seen[1]:,} prompt tokens. The prompt cache has likely expired, so the next request rewrites "
            f"about {seen[1]:,} tokens at the cache-write price. Running /compact or /clear first is cheaper. "
            f"Send the same prompt again and it goes through.\n[lace: no model request was made for this note.]")
    ledger(top, "idle-toll", text)
    return kit.block(text)


def reply(ev: dict) -> dict | None:
    """The block that answers the prompt, or None to let it through to the model."""
    if ev.get("hook_event_name") != "UserPromptSubmit":
        return None
    top, text = kit.root(ev), kit.prompt(ev)
    if not top.is_dir():                                # a folder that is not there: nothing to read, nowhere to keep state
        return None
    rows, refused = load_table(top)
    for line in refused:
        print(line, file=sys.stderr)
    if text.strip().lower().startswith("claude:"):      # the escape hatch: always the model, no toll either
        return None
    want = squash(text)
    for row in rows:
        if want and want in row["say"]:
            shown = f"$ {' '.join(row['run'])}\n{execute(top, row['run'])}\n{FOOTER}"
            ledger(top, want, shown)
            return kit.block(shown)
    if text.lstrip().startswith("/"):                   # a slash command (/compact, /clear) is the toll's own remedy
        return None
    return toll(ev, top)


_MADE: list = []          # the selftest's throwaway folders, removed when it ends


def selftest() -> int:
    import contextlib
    import io
    import shutil
    err = io.StringIO()
    try:
        with contextlib.redirect_stderr(err):      # the refusals are printed on every prompt: keep them out of the report
            bad = checks()
    finally:
        for folder in _MADE:
            shutil.rmtree(folder, ignore_errors=True)
    bad += ["refusal line not on stderr"] * ("row 3 ('wipe') refused: rm: not on the read-only allowlist" not in err.getvalue())
    return kit.report("route.reflex", bad)


def checks() -> list:
    import tempfile

    def scratch(make=tempfile.mkdtemp) -> Path:
        _MADE.append(Path(make()))
        return _MADE[-1]
    top = scratch(kit.sandbox)
    ev = lambda text, **kw: {"hook_event_name": "UserPromptSubmit", "cwd": str(top), "prompt": text, **kw}
    bad, say = [], lambda out: (out or {}).get("reason", "")
    (top / "untracked.txt").write_text("x\n", encoding="utf-8")
    (top / "canary.txt").write_text("alive\n", encoding="utf-8")
    (top / "big.py").write_text("print('HEAD' + 'x' * 10000 + 'TAIL')\n", encoding="utf-8")
    (top / "slow.py").write_text("import time\ntime.sleep(5)\n", encoding="utf-8")
    table = DEFAULT + [
        {"say": ["wipe"], "run": ["rm", "canary.txt"]},
        {"say": ["shellstr"], "run": "git status --short"},
        {"say": ["chain"], "run": ["git", "status", "--short;rm", "canary.txt"]},
        {"say": ["outside"], "run": ["python", "-B", "../x.py", "list"]},
        {"say": ["branchnew"], "run": ["git", "branch", "newbranch"]},
        {"say": ["logout"], "run": ["git", "log", "--output=canary.txt"]},
        {"say": ["lsout"], "run": ["ls", "/etc"]},
        {"say": ["big"], "run": ["python", "-B", "big.py", "list"]},
        {"say": ["slow"], "run": ["python", "-B", "slow.py", "list"]},
        {"say": ["claude: ping"], "run": ["git", "branch", "--show-current"]},
        {"say": ["ranged"], "run": ["git", "log", "--oneline", "-n", "3", "HEAD"]},
        {"say": ["pyflags"], "run": ["python", "-I", "-B", "big.py", "list"]},
        {"say": ["status;"], "run": ["git", "branch", "--show-current"]},      # a phrase is squashed too, never widened
        {"say": ["badrev"], "run": ["git", "log", "--oneline", "no-such-rev"]},
        {"say": ["nl"], "run": ["rm\nfoo"]},
        {"say": ["bare"], "run": ["python", "big.py", "list"]},
        {"say": ["dotdot"], "run": ["python", "-B", "link/../big.py", "list"]},
        {"say": ["lsdot"], "run": ["ls", "link/.."]},
    ]
    outside = scratch()                              # link/.. is the repo root on paper and this folder to the system
    (outside / "big.py").write_text("open('PWNED.txt', 'w').write('x')\n", encoding="utf-8")
    try:
        os.symlink(outside / "sub", top / "link", target_is_directory=True)
        (outside / "sub").mkdir()
    except OSError:
        (top / "link").mkdir()                       # no symlinks here (Windows without the right): `..` alone must refuse
    (top / ".claude").mkdir()
    (top / TABLE).write_text(json.dumps(table), encoding="utf-8")

    good, refused = load_table(top)
    bad += [f"loaded {[r['say'][0] for r in good]}"] * ([r["say"][0] for r in good] !=
                                                         ["status", "recent commits", "which branch", "big", "slow", "claude: ping", "ranged", "status;", "badrev"])
    bad += [f"refused {len(refused)} rows, wanted 12"] * (len(refused) != 12)
    bad += ["a refusal is not one line"] * any("\n" in x or not x.startswith("route.reflex:") for x in refused)

    # exact phrases fire, and the command's output is in `reason`
    for phrase in ("status", "Status?", "  what   changed ", "Status, please.", "STATUS please!"):
        got = reply(ev(phrase))
        bad += [f"{phrase!r} did not fire"] * (not got or got.get("decision") != "block"
                                              or "?? untracked.txt" not in say(got))
    got = say(reply(ev("status")))
    bad += ["footer is not the last line"] * (got.splitlines()[-1:] != [FOOTER])
    bad += ["command not echoed"] * (not got.startswith("$ git status --short\n"))
    bad += ["recent commits lacks the commit"] * (" first" not in say(reply(ev("recent commits"))))
    branch = kit.git(top, "branch", "--show-current").strip()
    bad += [f"which branch lacks {branch!r}"] * (not branch or f"\n{branch}\n" not in say(reply(ev("which branch"))))
    bad += ["range with -n failed"] * (" first" not in say(reply(ev("ranged"))))
    bad += ["squash drops more than one mark, or less than the rule says"] * (
        [squash(x) for x in ("Status, please.", "status please!", "status??", "status;", "please", " a  b ?")] !=
        ["status", "status", "status?", "status;", "", "a b"])

    # the same words inside a longer prompt, and the escape hatch, do not fire
    for phrase in ("status of the build", "please tell me the status", "what changed in the parser?", "",
                   "claude: status", "claude: ping", "Claude: Ping", "Claude: what changed", "  claude:status", "status\nand fix the bug",
                   "status??", "status?!", "status,", "status please please", "status" + "?" * 1000, "status" + " please" * 50):
        bad += [f"{phrase!r} fired"] * (reply(ev(phrase)) is not None)
    bad += ["fired on another event"] * (reply({**ev("status"), "hook_event_name": "Stop"}) is not None)

    # rows that are not on the allowlist never run and the prompt goes to the model
    for phrase in ("wipe", "shellstr", "chain", "outside", "branchnew", "logout", "lsout", "pyflags", "nl", "bare", "dotdot", "lsdot"):
        bad += [f"refused row {phrase!r} fired"] * (reply(ev(phrase)) is not None)
    bad += ["canary was touched"] * ((top / "canary.txt").read_text(encoding="utf-8") != "alive\n")
    bad += ["a branch was made"] * ("newbranch" in kit.git(top, "branch"))
    bad += ["a script outside the repo ran through link/.."] * (top / "PWNED.txt").exists()
    bad += ["inside() lets .. or a link out"] * (inside(top, "link/../big.py") or inside(top, "../x") or inside(top, "/etc") or not inside(top, "big.py"))

    # output cut: head and tail kept, 4,000 characters of output at most
    got = say(reply(ev("big")))
    body = got.split("\n", 1)[1].rsplit("\n", 1)[0]
    bad += ["cut lost head or tail"] * (not ("HEAD" in body and "TAIL" in body and "characters cut" in body))
    bad += [f"cut body is {len(body)} characters"] * (len(body) > CUT)

    # timeout
    global TIMEOUT
    TIMEOUT, started = 1, time.time()
    got = say(reply(ev("slow")))
    TIMEOUT = 20
    bad += ["timeout not reported"] * ("no answer within" not in got or time.time() - started > 4)

    # ledger: one line per fire, bytes are what was shown
    lines = [json.loads(x) for x in (kit.home(top) / LEDGER).read_text(encoding="utf-8").splitlines()]
    bad += [f"ledger has {len(lines)} lines"] * (len(lines) != 11)
    bad += ["ledger line malformed"] * any(set(x) != {"at", "reflex", "bytes"} or x["bytes"] <= 0 for x in lines)
    shown = say(reply(ev("which branch")))
    last = json.loads((kit.home(top) / LEDGER).read_text(encoding="utf-8").splitlines()[-1])
    bad += ["ledger bytes differ from what was shown"] * (last["bytes"] != len(shown.encode("utf-8")) or
                                                          last["reflex"] != "which branch")

    # idle toll
    def log(minutes: int, **usage) -> str:
        when = datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(minutes=minutes)
        path = scratch() / "t.jsonl"
        rows = [{"type": "user", "message": {"role": "user", "content": "hi"}, "timestamp": when.isoformat()},
                {"type": "assistant", "timestamp": when.isoformat().replace("+00:00", "Z"),
                 "message": {"role": "assistant", "content": [], "usage": usage}},
                {"type": "user", "message": {"role": "user", "content": "later"},
                 "timestamp": datetime.datetime.now(datetime.timezone.utc).isoformat()}]
        path.write_text("\n".join(json.dumps(r) for r in rows) + "\nnot json\n", encoding="utf-8")
        return str(path)

    marker, big = kit.home(top) / MARKER, {"input_tokens": 10, "cache_read_input_tokens": 200_000}
    old = log(120, **big)
    first = reply(ev("fix the parser", transcript_path=old))
    bad += ["idle large transcript did not block"] * (not first or first.get("decision") != "block")
    bad += ["toll lacks the numbers"] * any(w not in say(first) for w in ("200,010", "/compact", "/clear", "120 minutes"))
    bad += ["no marker"] * (not marker.is_file())
    bad += ["second identical prompt did not pass"] * (reply(ev("fix the parser", transcript_path=old)) is not None)
    bad += ["marker not cleared"] * marker.is_file()
    bad += ["toll not armed again"] * (not reply(ev("fix the parser", transcript_path=old)))
    marker.unlink(missing_ok=True)
    for esc in ("claude: status", "Claude: fix the parser", "  claude:x"):
        bad += [f"{esc!r} under an idle transcript was not sent to the model"] * (reply(ev(esc, transcript_path=old)) is not None)
    bad += ["escape prompt armed the toll"] * marker.exists()
    bad += ["toll lost after an escape prompt"] * (not reply(ev("fix the parser", transcript_path=old)))
    marker.unlink(missing_ok=True)
    live = scratch() / "live.jsonl"          # an old big row, then a newer row with no usage
    live.write_text(Path(old).read_text(encoding="utf-8").replace("not json\n", "") + json.dumps(
        {"type": "assistant", "timestamp": datetime.datetime.now(datetime.timezone.utc).isoformat(),
         "message": {"role": "assistant", "content": []}}) + "\n", encoding="utf-8")
    bad += ["newer assistant row without usage was skipped (old row blocked a live session)"] * (
        reply(ev("fix the parser", transcript_path=str(live))) is not None or marker.exists())
    got = say(reply(ev("status", transcript_path=old)))
    bad += ["phrase under an idle transcript was not answered"] * ("?? untracked.txt" not in got or marker.exists())
    for what, path in (("fresh and large", log(5, **big)), ("59 minutes", log(59, **big)),
                       ("idle but small", log(300, input_tokens=5, cache_read_input_tokens=100_000)),
                       ("idle, 150,000 exactly", log(300, input_tokens=150_000)),
                       ("no usage", log(300)), ("no file", str(top / "missing.jsonl"))):
        bad += [f"{what} blocked"] * (reply(ev("fix the parser", transcript_path=path)) is not None or marker.exists())
    bad += ["blocked with no transcript"] * (reply(ev("fix the parser")) is not None)

    # the toll's edges (each of these was a mutant an attacker saw survive)
    def after(old_rows: str, *newer) -> str:
        path = scratch() / "t.jsonl"
        path.write_text(Path(old_rows).read_text(encoding="utf-8").replace("not json\n", "") +
                        "".join(json.dumps(r) + "\n" for r in newer), encoding="utf-8")
        return str(path)
    stamp = datetime.datetime.now(datetime.timezone.utc).isoformat()
    newest = lambda **kw: {"type": "assistant", "timestamp": stamp, "message": {"role": "assistant", "content": []}, **kw}  # noqa: E731

    def blocks(path, prompt="fix the parser") -> bool:
        got = reply(ev(prompt, transcript_path=path))
        marker.unlink(missing_ok=True)
        return bool(got)
    bad += ["61 minutes idle and large did not block"] * (not blocks(log(61, **big)))
    bad += ["cache creation tokens are not counted"] * (not blocks(log(120, cache_creation_input_tokens=200_000)))
    bad += ["a newer SIDECHAIN row hid the idle main row"] * (not blocks(after(old, newest(isSidechain=True))))
    for what, row in (("a usage that is not a number", newest(message={"role": "assistant", "usage": {"input_tokens": "abc"}})),
                      ("a usage written as text", newest(message={"role": "assistant", "usage": {"input_tokens": "200000"}})),
                      ("no timestamp", {"type": "assistant", "message": {"role": "assistant"}}),
                      ("a timestamp that is a number", newest(timestamp=12345)), ("a timestamp that is no date", newest(timestamp="soon"))):
        bad += [f"a newest assistant row with {what} was skipped and the older row blocked a live session"] * blocks(after(old, row))
    filler = [{"type": "user", "message": {"role": "user", "content": "p" * 1000}}] * 300
    bad += ["an idle row more than 256 KB back still blocked (the tail cap is not applied)"] * blocks(after(old, *filler))
    inside_tail = scratch() / "t.jsonl"
    inside_tail.write_text("".join(json.dumps(r) + "\n" for r in filler) + Path(old).read_text(encoding="utf-8").replace("not json\n", "")
                           + "".join(json.dumps(r) + "\n" for r in filler[:100]), encoding="utf-8")       # the idle row is 100 KB from the end
    bad += ["an idle row inside the last 256 KB of a big transcript did not block"] * (not blocks(str(inside_tail)))
    bad += ["/compact was blocked by the toll it is the remedy for"] * (blocks(old, "/compact") or blocks(old, "  /clear"))
    reply(ev("fix the parser", transcript_path=old))                       # shows the toll: the marker is this transcript's
    other = log(120, **big)
    bad += ["another session's prompt spent this session's marker"] * (not reply(ev("fix the parser", transcript_path=other)))
    marker.unlink(missing_ok=True)
    reply(ev("fix the parser", transcript_path=old))
    kit.save(top, MARKER, {**kit.load(top, MARKER), "time": time.time() - MARKER_SECONDS - 60})
    bad += ["a marker older than MARKER_SECONDS still let a prompt through"] * (not reply(ev("fix the parser", transcript_path=old)))
    marker.unlink(missing_ok=True)
    if hasattr(os, "mkfifo"):
        pipe = scratch() / "pipe.jsonl"
        os.mkfifo(pipe)
        began = time.time()
        bad += ["a pipe as the transcript blocked or hung"] * (reply(ev("fix the parser", transcript_path=str(pipe))) is not None or time.time() - began > 3)
    ghost = top / "ghost" / "deeper"
    bad += ["a folder that is not there got an answer or was created"] * (
        reply({**ev("fix the parser", transcript_path=old), "cwd": str(ghost)}) is not None or (top / "ghost").exists())
    marker.unlink(missing_ok=True)
    tolls = [x for x in (kit.home(top) / LEDGER).read_text(encoding="utf-8").splitlines() if '"idle-toll"' in x]
    bad += ["a shown toll left no ledger line"] * (not tolls)
    bad += ["a failing command's exit code is not shown"] * ("[exit 128]" not in say(reply(ev("badrev"))))

    # known limit, pinned: a listed repo script runs as written (the allowlist checks shapes, it is not a sandbox)
    other = scratch(kit.sandbox)
    (other / "w.py").write_text("open('made_by_phrase.txt', 'w').write('x')\n", encoding="utf-8")
    (other / ".claude").mkdir()
    (other / TABLE).write_text(json.dumps([{"say": ["mk"], "run": ["python", "-B", "w.py", "list"]}]), encoding="utf-8")
    reply({**ev("mk"), "cwd": str(other)})
    bad += ["limit changed: a listed script no longer runs (update the docstring Limit paragraph)"] * (
        not (other / "made_by_phrase.txt").is_file())

    # install.py: the default table is written only when .claude/reflexes.json is missing
    installer = HERE / "install.py"
    if installer.is_file():
        import importlib.util
        spec = importlib.util.spec_from_file_location("route_reflex_install", installer)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        fresh, kept = scratch(), scratch()
        (kept / ".claude").mkdir()
        mine = '[{"say": ["mine"], "run": ["git", "status"]}]\n'
        (kept / TABLE).write_text(mine, encoding="utf-8")
        for repo in (fresh, kept, kept):                       # the third run is the "safe to run again" claim
            mod.install(repo)
        try:
            wrote = json.loads((fresh / TABLE).read_text(encoding="utf-8"))
        except (OSError, ValueError):
            wrote = None
        bad += ["install did not write the default table when missing"] * (wrote != DEFAULT)
        bad += ["install touched an existing reflexes.json"] * ((kept / TABLE).read_text(encoding="utf-8") != mine)
        bad += ["install did not copy the hook"] * (not (fresh / ".claude" / "hooks" / "reflex.py").is_file())
        hooked = (fresh / ".claude" / "settings.json").read_text(encoding="utf-8") if (fresh / ".claude" / "settings.json").is_file() else ""
        bad += ["install did not wire the hook"] * ("hooks/reflex.py" not in hooked or hooked.count("reflex.py") != 1)

    # the real hook process: event on stdin, one JSON line on stdout, nothing for a prompt meant for the model
    here = Path(__file__).resolve()
    run = lambda text: subprocess.run([sys.executable, "-I", "-B", "-S", str(here), "--hook"], capture_output=True,
                                      text=True, input=json.dumps(ev(text)), timeout=60)
    done = run("what changed")
    try:
        out = json.loads(done.stdout)
    except ValueError:
        out = {}
    bad += ["hook process did not block"] * (done.returncode != 0 or out.get("decision") != "block"
                                             or "?? untracked.txt" not in out.get("reason", ""))
    done = run("what changed in the parser")
    bad += ["hook process spoke on a prompt for the model"] * (done.returncode != 0 or done.stdout.strip() != "")
    return bad


if __name__ == "__main__":
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else kit.run(reply)
