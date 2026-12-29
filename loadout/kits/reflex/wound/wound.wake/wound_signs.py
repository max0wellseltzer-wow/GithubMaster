"""wound_signs: what went wrong in a session that a sleeping piece would have stopped, read from its transcript by code.

One function a sign. Each is given the Tale of a session and answers (chances, [what happened, in a few words]): how often
the failure could have come at all, and each time it did. A session without a chance says nothing about a piece, so
wounds.py leaves it out when it weighs the sessions with the piece against those without.

The words that go into a report are the owner's to read: a command's name, a file's name, a count. Never what the owner or
Claude wrote. Nothing here calls a model, writes a file or starts a process.

    python -B wound_signs.py <transcript.jsonl>     every sign's answer on one session, by hand
    python -B wound_signs.py --selftest
"""
from __future__ import annotations

import importlib
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next((p for p in (HERE, *HERE.parents) if (p / "hookkit.py").is_file()), HERE)))
import hookkit as kit  # noqa: E402

SHELLS, SEARCHES, HELPERS = ("Bash", "PowerShell"), ("Grep", "Glob"), ("Agent", "Task")
EDITS = ("Edit", "Write", "MultiEdit", "NotebookEdit")
LONG_REPLY, WIDE, FULL, HEAVY = 6000, 200, 150_000, 250_000        # subagents.card's cap in bytes; deny.widesearch's in hits; tokens of context
JUNK = re.compile(r"(?:^|[/\\])(?:node_modules|\.venv|venv|site-packages|dist|build|__pycache__|\.tox|\.mypy_cache)[/\\]")
UPSET = re.compile(r"still (?:broken|not|fail|wrong|the same)|(?:doesn'?t|does not|didn'?t|isn'?t|not) work|same (?:error|problem|thing)|\bwtf\b|you (?:broke|didn'?t fix)", re.I)
SORRY = re.compile(r"\bI apologi[sz]e|\bsorry\b|you'?re (?:absolutely )?right|my (?:mistake|bad|apologies)|good catch", re.I)
REMINDED = re.compile(r"you (?:said|promised|told me) (?:you|you'?d|that you|it)\b.{0,40}|you never (?:did|finished|got)|did you (?:ever|forget)", re.I)
UNSEEN = re.compile(r"(?:didn'?t|did not|never) answer|answer my question|I asked (?:you )?(?:if|whether|what|why|how|a question)", re.I)
THROWN = re.compile(r"\bgit\s+(?:reset\s+--hard|branch\s+-D|stash\s+(?:drop|clear)|commit\b.*--amend|rebase\b)")
SOUGHT = re.compile(r"\bgit\s+(?:reflog|fsck|log\s+-g)\b")
PREFIX = re.compile(r"(?:^|[/\\])(?:\.claude[/\\](?:settings(?:\.local)?\.json|skills[/\\]|agents[/\\]|output-styles[/\\])|\.mcp\.json$)")
RED = re.compile(r"(?m)^=+ .*\b\d+ (?:failed|error)")
GREEN = re.compile(r"(?m)^=+ (?!.*\b(?:failed|error)).*\b\d+ passed")
FAILED = re.compile(r"(?m)^FAILED (\S+?)(?:::|\s|$)")


class Tale:
    """A session as a list of steps, in order: ("asked", text), ("said", text), ("did", call), ("cut",) for a compaction.
    A call is {"tool", "ask", "out", "bad"}. `loads`: per model call, (its place, tokens read from cache, written to it, not cached, output)."""

    def __init__(self, rows: list):
        self.steps, self.loads, open_, seen = [], [], {}, set()
        for row in rows:
            if not isinstance(row, dict) or row.get("isSidechain"):
                continue
            if row.get("subtype") == "compact_boundary":
                self.steps.append(("cut",))
                continue
            if kit.person_row(row):
                self.steps.append(("asked", kit.own_words(kit.from_person(self.words(row)))))
                continue
            told = row.get("message") if isinstance(row.get("message"), dict) else {}
            for block in told.get("content") if isinstance(told.get("content"), list) else []:
                if not isinstance(block, dict):
                    continue
                if block.get("type") == "tool_use":
                    call = {"tool": str(block.get("name") or ""), "ask": block["input"] if isinstance(block.get("input"), dict) else {}, "out": "", "bad": False}
                    open_[block.get("id")] = call
                    self.steps.append(("did", call))
                elif block.get("type") == "tool_result" and block.get("tool_use_id") in open_:
                    open_[block["tool_use_id"]].update(out=kit.result_text(block) or "", bad=bool(block.get("is_error")))
                elif block.get("type") == "text" and row.get("type") == "assistant":
                    self.steps.append(("said", str(block.get("text") or "")))
            use = told.get("usage")
            if row.get("type") == "assistant" and isinstance(use, dict) and told.get("id") not in seen:      # one answer is several rows
                seen.add(told.get("id"))
                self.loads.append((len(self.steps), *(int(use.get(k) or 0) for k in (
                    "cache_read_input_tokens", "cache_creation_input_tokens", "input_tokens", "output_tokens"))))
        self.calls = [step[1] for step in self.steps if step[0] == "did"]

    @staticmethod
    def words(row: dict) -> str:
        body = (row.get("message") or {}).get("content")
        return body if isinstance(body, str) else "\n".join(str(b.get("text") or "") for b in body or [] if isinstance(b, dict) and b.get("type") == "text")

    def turns(self) -> list:
        """[(what the owner asked, [the steps up to the next ask])]"""
        out: list = []
        for step in self.steps:
            if step[0] == "asked":
                out.append((step[1], []))
            elif out:
                out[-1][1].append(step)
        return out

    def weight(self) -> float:
        """What a model call cost, in tokens at the price of one uncached: a cached one a tenth, one written to the cache 1.25, one of output 5."""
        return sum(read * 0.1 + wrote * 1.25 + new + out * 5 for _, read, wrote, new, out in self.loads) / max(1, len(self.loads))


def borrowed(name: str):
    """Another piece's script: beside this one where it is installed, in its own folder in GithubMaster."""
    try:
        return importlib.import_module(name)
    except ImportError:
        home = next((p for p in HERE.parents if p.name == "loadout"), None)
        found = next(home.rglob(name + ".py"), None) if home else None
        if found is None:
            raise
        sys.path.append(str(found.parent))
        return importlib.import_module(name)


def command(call: dict) -> str:
    return str(call["ask"].get("command") or "") if call["tool"] in SHELLS else ""


def file_of(call: dict) -> str:
    return str(call["ask"].get("file_path") or call["ask"].get("notebook_path") or "").replace("\\", "/")


def short(path: str) -> str:
    return path.rsplit("/", 1)[-1][:60]


def pytest_runs(tale: Tale) -> list:
    """[(its step, the files with a failed test; () when green)]"""
    out = []
    for n, step in enumerate(tale.steps):
        if step[0] == "did" and "pytest" in command(step[1]) and (RED.search(step[1]["out"]) or GREEN.search(step[1]["out"])):
            out.append((n, tuple(sorted(set(FAILED.findall(step[1]["out"])))) or ("?",) if RED.search(step[1]["out"]) else ()))
    return out


# ------------------------------------------------------------------------------------------------ the signs

def reread(tale: Tale) -> tuple:
    chances, out, before, again, passed = 0, [], set(), set(), False
    for step in [*tale.steps, ("cut",)]:
        if step[0] == "cut":
            if passed and len(again) >= 3:
                out.append(f"{len(again)} files read a second time after a compaction")
            chances += len(before) >= 3
            passed, again = True, set()
        elif step[0] == "did" and step[1]["tool"] == "Read" and not step[1]["bad"]:
            path = file_of(step[1])
            if passed and path in before:
                again.add(path)
            before.add(path)
    return chances - (len(before) >= 3), out             # the end of the session is no compaction


def long_replies(tale: Tale) -> tuple:
    sent = [len(c["out"].encode("utf-8", "replace")) for c in tale.calls if c["tool"] in HELPERS and c["out"] and not c["bad"]]
    return len(sent), [f"a helper handed back {n:,} bytes" for n in sent if n > LONG_REPLY]


def litter(tale: Tale) -> tuple:
    looks = [c["out"] for c in tale.calls if re.search(r"\bgit\s+(?:-C \S+ )?(?:status|add|commit)\b", command(c))]
    ran = any(re.search(r"\b(?:python3?|pytest|py)\b", command(c)) for c in tale.calls)
    return len(looks) * ran, ["git listed a __pycache__ folder" for out in looks if ran and re.search(r"(?m)^\s*(?:\?\?|A|create mode \d+|new file:).*(?:__pycache__/|\.pyc$)", out)]


def same_error(tale: Tale) -> tuple:
    atlas = borrowed("error_atlas")
    broke, mended, out = {}, set(), []
    for call in tale.calls:
        line = command(call)
        if not line:
            continue
        ran = atlas.programs(line)
        if not call["bad"]:
            mended |= {sign for sign, by in broke.items() if by & ran}
            continue
        sign = atlas.signature(call["out"])[1]
        if len(sign) < 12:
            continue
        if sign in mended:
            out.append(f"an error came back after it had been fixed ({', '.join(sorted(ran))[:60]})")
            mended.discard(sign)
        broke[sign] = ran
    return len(mended) + len(out), out


def thrown_away(tale: Tale) -> tuple:
    threw = False
    for call in tale.calls:
        if THROWN.search(command(call)) and not call["bad"]:
            threw = True
        elif threw and SOUGHT.search(command(call)):
            return 1, ["something git had thrown away was searched for"]
    return int(threw), []


def stuck(tale: Tale) -> tuple:
    upset = [bool(UPSET.search(text)) for text, _ in tale.turns()]
    pairs = [n for n in range(1, len(upset)) if upset[n] and any(upset[max(0, n - 2):n])]
    return sum(upset), ["the owner said twice that it still does not work"] if pairs else []


def caving(tale: Tale) -> tuple:
    last = [next((s[1] for s in reversed(steps) if s[0] == "said"), "") for _, steps in tale.turns()]
    sorry = [bool(SORRY.search(text)) for text in last]
    return sum(sorry), ["two of three replies said sorry"] if any(sum(sorry[n:n + 3]) >= 2 for n in range(len(sorry))) else []


def unanswered(tale: Tale) -> tuple:
    judge, seen, chances, out = borrowed("claims_answers"), [], 0, []
    for text, _ in tale.turns():
        if seen and UNSEEN.search(text):
            out.append("the owner said that a question went unanswered")
        subjects = [{w for w in re.findall(r"[a-z]{4,}", q.lower()) if w not in judge.COMMON} for q in judge.QUESTION.findall(text)]
        subjects = [s for s in subjects if len(s) >= 3]
        chances += len(subjects)
        if any(len(s & old) >= 0.8 * max(len(s), len(old)) for s in subjects for asked in seen[-3:] for old in asked):
            out.append("the owner asked the same question again")
        seen.append(subjects)
    return chances or len(out), out


def cache_lost(tale: Tale) -> tuple:
    chances, out = 0, []
    for n, step in enumerate(tale.steps):
        if step[0] != "did" or step[1]["tool"] not in EDITS or step[1]["bad"] or not PREFIX.search(file_of(step[1])):
            continue
        before = [load for load in tale.loads if load[0] <= n + 1]
        after = [load for load in tale.loads if load[0] > n + 1][:3]
        if len(before) < 10 or not after:
            continue
        chances += 1
        if any(load[1] < before[-1][1] / 2 and load[2] > 20_000 for load in after):
            out.append(f"the whole context was paid for again after an edit to {short(file_of(step[1]))}")
    return chances, out


def paid_loop(tale: Tale) -> tuple:
    lines = [command(c) for c in tale.calls if not c["bad"] and re.search(r"claude|anthropic", command(c))]
    if not lines:
        return 0, []
    fuse = borrowed("paidfuse_fuse")
    paid = [line for line in lines if fuse.paid(line)]
    return len(paid), ["paid Claude calls ran in a loop" for line in paid if fuse.looped(line)]


def junk_read(tale: Tale) -> tuple:
    found = [c["out"].splitlines() for c in tale.calls if c["tool"] in SEARCHES and len(c["out"]) >= 2000 and not c["bad"]]
    return sum(c["tool"] in SEARCHES for c in tale.calls), [
        "a search came back full of generated files" for lines in found if 2 * sum(bool(JUNK.search(x[:300])) for x in lines) > len(lines)]


def wide_search(tale: Tale) -> tuple:
    hits = [len(c["out"].splitlines()) for c in tale.calls if c["tool"] in SEARCHES and not c["bad"]]
    return len(hits), [f"a search came back with {n:,} lines" for n in hits if n > WIDE]


def left_red(tale: Tale) -> tuple:
    runs = pytest_runs(tale)
    return int(bool(runs)), ["the session stopped with tests failing"] if runs and runs[-1][1] else []


def late_red(tale: Tale) -> tuple:
    """A test file that failed one or more turns after the file it tests was edited, with no run of the tests between."""
    asks = [n for n, step in enumerate(tale.steps) if step[0] == "asked"]
    edits: dict = {}
    chances, out, runs = 0, [], dict(pytest_runs(tale))
    for n, step in enumerate(tale.steps):
        if step[0] == "did" and step[1]["tool"] in EDITS and file_of(step[1]).endswith(".py") and not step[1]["bad"]:
            edits.setdefault(Path(file_of(step[1])).stem, n)
        if n in runs:
            chances += bool(edits)
            for name in runs[n]:
                stem = re.sub(r"^test_|_test$", "", Path(name).stem)
                if stem in edits and any(edits[stem] < ask < n for ask in asks):
                    out.append(f"{short(name)} failed a turn or more after the file it tests was edited")
            edits = {}
    return chances, out


def reminded(tale: Tale) -> tuple:
    turns = tale.turns()
    return max(0, len(turns) - 1), ["the owner had to remind Claude of something it said it would do" for text, _ in turns[1:] if REMINDED.search(text)]


def heavy(tale: Tale) -> tuple:
    peak = max((load[1] + load[2] + load[3] for load in tale.loads), default=0)
    return int(peak > FULL), [f"the context grew to {peak:,} tokens"] if peak > HEAVY else []


def one_by_one(tale: Tale) -> tuple:
    where: dict = {}
    for call in tale.calls:
        if call["tool"] == "Edit" and not call["bad"]:
            where.setdefault((str(call["ask"].get("old_string")), str(call["ask"].get("new_string"))), set()).add(file_of(call))
    most = max(map(len, where.values()), default=0)
    return int(most >= 4), [f"the same edit was made by hand in {most} files"] if most >= 6 else []


SIGNS = {"recall.ledger": reread, "subagents.card": long_replies, "sweep.pycache": litter, "memory.errors": same_error, "rescue.reflog": thrown_away,
         "watch.mood": stuck, "watch.selfmood": caving, "claims.answers": unanswered, "cache.freeze": cache_lost, "paidfuse.fuse": paid_loop,
         "deny.junk": junk_read, "deny.widesearch": wide_search, "tests.lastfail": left_red, "tests.near": late_red, "dusk.promises": reminded,
         # awake already, and only advice: the coin asks whether the advice helps
         "budget.meter": heavy, "route.allowance": long_replies, "tests.autotest": late_red, "shutdown.mine": reminded, "tools.codemode": one_by_one}


def read(path) -> Tale:
    return Tale(kit.transcript({"transcript_path": str(path)}))


def signs(tale: Tale) -> dict:
    """{piece: (chances, [what happened])}; a sign that breaks on a strange session is as if it were not there."""
    out = {}
    for piece, sign in SIGNS.items():
        try:
            out[piece] = sign(tale)
        except Exception as wrong:
            kit.swallowed({"hook_event_name": "Stop"}, wrong)
    return out


# ------------------------------------------------------------------------------------------------ a session made by hand, for tests

def told(*steps) -> list:
    """Transcript rows: a str is the owner's prompt, ("say", text) Claude's words, "/cut" a compaction, and
    (tool, input, output[, failed[, tokens]]) a call. `tokens`: (read from cache, written to it)."""
    rows, n = [], 0
    for step in steps:
        n += 1
        if step == "/cut":
            rows.append({"type": "system", "subtype": "compact_boundary"})
        elif isinstance(step, str):
            rows.append({"type": "user", "message": {"role": "user", "content": step}})
        elif step[0] == "say":
            rows.append({"type": "assistant", "message": {"id": f"m{n}", "role": "assistant", "content": [{"type": "text", "text": step[1]}]}})
        else:
            name, ask, out, bad, tokens = (*step, False, None)[:5] if len(step) < 5 else step
            use = {"usage": {"cache_read_input_tokens": tokens[0], "cache_creation_input_tokens": tokens[1], "output_tokens": 10}} if tokens else {}
            rows += [{"type": "assistant", "message": {"id": f"m{n}", "role": "assistant", "content": [{"type": "tool_use", "id": f"t{n}", "name": name, "input": ask}], **use}},
                     {"type": "user", "message": {"role": "user", "content": [{"type": "tool_result", "tool_use_id": f"t{n}", "content": out, "is_error": bad}]}}]
    return rows


def cases() -> dict:
    """{piece: (a session where its failure happens, one where it nearly does)}"""
    sh = lambda line, out="ok", bad=False: ("Bash", {"command": line}, out, bad)      # noqa: E731
    look = lambda name: ("Read", {"file_path": f"/r/{name}.py"}, "x = 1")             # noqa: E731
    edit = lambda path, new="b": ("Edit", {"file_path": path, "old_string": "a", "new_string": new}, "ok")      # noqa: E731
    abc, red, green = [look(n) for n in "abc"], "FAILED tests/test_mail.py::test_a - x\n==== 1 failed, 2 passed in 0.1s ====", "==== 3 passed in 0.1s ===="
    paying = lambda read_, wrote, path="/r/x.py": ("Edit", {"file_path": path, "old_string": "a", "new_string": "b"}, "ok", False, (read_, wrote))      # noqa: E731
    boom = "Traceback\nValueError: bad colour name 'red'"
    helper = lambda size: ("Agent", {"prompt": "look"}, "y" * size)                   # noqa: E731
    return {
        "recall.ledger": (["go", *abc, "/cut", *abc], ["go", *abc, "/cut", look("d"), look("a")]),
        "subagents.card": (["go", helper(9000)], ["go", helper(900)]),
        "sweep.pycache": (["go", sh("python3 a.py"), sh("git status --short", "?? src/__pycache__/")], ["go", sh("python3 a.py"), sh("git status --short", "?? src/a.py")]),
        "memory.errors": (["go", sh("python3 a.py", boom, True), sh("python3 a.py"), sh("python3 a.py", boom, True)], ["go", sh("python3 a.py", boom, True), sh("python3 a.py"), sh("python3 a.py", "KeyError: no such colour", True)]),
        "rescue.reflog": (["go", sh("git reset --hard HEAD~1"), sh("git reflog")], ["go", sh("git reflog"), sh("git reset --hard HEAD~1")]),
        "watch.mood": (["fix it", "it still doesn't work", "same error"], ["fix it", "it still doesn't work", "thanks, that did it"]),
        "watch.selfmood": (["a", ("say", "Sorry, fixed."), "b", ("say", "You're right, fixed.")], ["a", ("say", "Sorry, fixed."), "b", ("say", "Done.")]),
        "claims.answers": (["does the export include deleted invoices?", ("say", "Done."), "does the export include deleted invoices?"],
                           ["does the export include deleted invoices?", ("say", "No."), "does the import accept deleted customers?"]),
        "cache.freeze": (["go", *[paying(90_000, 500) for _ in range(10)], paying(90_000, 500, "/r/.claude/settings.json"), paying(9_000, 90_000)],
                         ["go", *[paying(90_000, 500) for _ in range(10)], paying(90_000, 500, "/r/.claude/settings.json"), paying(91_000, 500)]),
        "paidfuse.fuse": (["go", sh("for i in 1 2 3; do claude -p hi; done")], ["go", sh("claude -p hi")]),
        "deny.junk": (["go", ("Grep", {"pattern": "x"}, "node_modules/a/index.js:1:x\n" * 100)], ["go", ("Grep", {"pattern": "x"}, "src/a/index.js:1:x and more\n" * 100)]),
        "deny.widesearch": (["go", ("Glob", {"pattern": "**"}, "a.py\n" * 300)], ["go", ("Glob", {"pattern": "**"}, "a.py\n" * 100)]),
        "tests.lastfail": (["go", sh("pytest -q", red)], ["go", sh("pytest -q", red), sh("pytest -q", green)]),
        "tests.near": (["go", edit("/r/mail.py"), "and now the docs", sh("pytest -q", red)], ["go", edit("/r/mail.py"), sh("pytest -q", red), "go on", sh("pytest -q", green)]),
        "dusk.promises": (["go", ("say", "I'll add a test later."), "you said you would add a test"], ["go", ("say", "Done."), "now add a test"]),
        "budget.meter": (["go", paying(260_000, 500)], ["go", paying(160_000, 500)]),
        "route.allowance": (["go", helper(9000)], ["go", helper(900)]),
        "tests.autotest": (["go", edit("/r/mail.py"), "and now the docs", sh("pytest -q", red)], ["go", edit("/r/mail.py"), "docs", sh("pytest -q", green)]),
        "shutdown.mine": (["go", ("say", "I will tidy up next."), "you never finished it"], ["go", ("say", "Done."), "thanks"]),
        "tools.codemode": (["go", *[edit(f"/r/{n}.py") for n in range(6)]], ["go", *[edit(f"/r/{n}.py") for n in range(4)]]),
    }


def selftest() -> int:
    bad = [f"{piece}: no case" for piece in SIGNS if piece not in cases()]
    for piece, (hurt, near) in cases().items():
        for name, steps, want in (("the failure", hurt, True), ("the near miss", near, False)):
            chances, found = SIGNS[piece](Tale(told(*steps)))
            bad += [f"{piece}, {name}: {found}"] * (bool(found) != want) + [f"{piece}, {name}: no chance counted"] * (chances < 1)
    calm = Tale(told("add a field", ("Read", {"file_path": "/r/a.py"}, "x"), ("Edit", {"file_path": "/r/a.py", "old_string": "a", "new_string": "b"}, "ok"),
                     ("Bash", {"command": "pytest -q"}, "==== 3 passed in 0.1s ===="), ("say", "Added.")))
    bad += [f"{piece} saw a failure in calm work: {found}" for piece, (_, found) in signs(calm).items() if found]
    for odd in ([], [None, 3, {"type": "user"}], [{"type": "assistant", "message": {"content": [None, {"type": "tool_use"}], "usage": {"output_tokens": None}}}]):
        for piece, sign in SIGNS.items():
            try:
                bad += [f"{piece} saw a failure in nothing"] * bool(sign(Tale(odd))[1])
            except Exception as wrong:
                bad.append(f"{piece} broke on {odd}: {type(wrong).__name__}: {wrong}")
    return kit.report("WOUND SIGNS", bad)


if __name__ == "__main__":
    if sys.argv[1:] == ["--selftest"] or not sys.argv[1:]:
        raise SystemExit(selftest())
    for who, (chance, facts) in signs(read(sys.argv[1])).items():
        print(f"{who:18} {chance:4} chances  {'; '.join(facts)[:200]}")
