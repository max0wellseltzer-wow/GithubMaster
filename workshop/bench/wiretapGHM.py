"""wiretapGHM: every selftest as a test of its neighbours. Does a piece read what the other piece really writes?

Pieces talk through files, and each selftest makes up the file its neighbour would have left. Nobody compared the
made-up file with the real one, so a wire can be cut while both selftests stay green (2026-12-26: `fortuneGHM.py` read
`reason` from rejected.jsonl; the only writer, compact.rejected, writes `idea` and `why`. Every rejection was skipped,
in silence, and the selftest passed on a row it had invented). This runs the selftests with a tap in their Python
(wiretap/sitecustomize.py) and puts together what no single one can see:

    written   the keys live code wrote to a file, whichever selftest it ran in
    asked     the keys live code asked for after it read a file of that name, in a folder of that name
    DEAD      a reader asks for keys, and not one of them is ever written: the wire carries nothing
    CUT       some keys arrive; this one no writer writes, and no writer's code even names

    python -B workshop/bench/wiretapGHM.py                  tap what changed since the last look, then the cut wires
    python -B workshop/bench/wiretapGHM.py wires [WORD]     the wires heard: file, writers, readers, keys that cross
    python -B workshop/bench/wiretapGHM.py check            exit 1 on a cut wire that wiretap/known.txt does not explain
    python -B workshop/bench/wiretapGHM.py judge REF        is REF (a branch) better than this tree? Exit 0 only when a cut
                                                            wire here is whole there, none is new, and no reader went deaf
    python -B workshop/bench/wiretapGHM.py loop [--rounds N] [--usd D] [--hub DIR] [--merge]
                                                            the closed loop: each cut wire is a factory ticket, the
                                                            factory's worker mends it on a branch, `judge` decides, and a
                                                            refusal goes back as the next run's brief. Ends when no wire
                                                            is cut, when the money is spent, or when a job had its tries
    python -B workshop/bench/wiretapGHM.py --selftest

The loop may run alone because its judge is this code and not a model, and because of what `judge` refuses: a wire
"mended" by no longer reading the file, or by dropping the test that reads it, is DEAF, not whole. A mended branch
is left for a person unless --merge is given, which merges it into the branch checked out here (never the trunk).
Nothing is pushed. Only the loop uses a model: one capped run a try (`ghm away`, --usd in all, default 3).

What it cannot see: files that are not .json/.jsonl, code no selftest runs, a key asked for by a loop over the dict, and
whether a value means the same on both sides. A file only an install.py writes is a person's to edit, so an option missing
from its defaults is no cut. A finding is a place to look; known.txt holds the ones that are right as they are, with why.
Cost: 0 tokens but for the loop. The first look runs every selftest (minutes); later ones only the changed pieces
(answers are kept by content in ~/.githubmaster/wiretap, or $GHM_WIRETAP_KEPT).
"""
from __future__ import annotations

import ast
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
TAP = HERE / "wiretap"
KNOWN = TAP / "known.txt"
WHERE = ("loadout", "workshop/bench", "workshop/lab", "workshop/build")
SKIP = re.compile(r"(^|/)(archived|evals|tests?|fixtures|__pycache__|node_modules|jobs|wiretap)(/|$)|(^|/)test_[^/]*$|^workshop/bench/wiretapGHM\.py$")
ITSELF = "GHM_WIRETAP"
EACH = 60                # seconds one selftest may take; the few longer ones are named as not heard
# files whose shape is Claude Code's or another program's: what a piece writes there is not the whole of what may be there
FOREIGN = {"settings.json", "settings.local.json", "package.json", "tsconfig.json", ".mcp.json", "plugin.json", "marketplace.json",
           ".claude.json", "installed_plugins.json", "hooks.json", ".credentials.json", "stats-cache.json",
           "graph.json"}                                 # the last: graphify's
TESTING = re.compile(r"(^|[._])(self_?test|tests?|check_self|demo|fixtures?|probe_case|fake|stand_in|try_out)([._]|$)", re.I)


# ---------------------------------------------------------------- the tap

def listed(root: Path) -> list:
    out = []
    for where in WHERE:
        for path in sorted((root / where).rglob("*.py")) if (root / where).is_dir() else []:
            rel = path.relative_to(root).as_posix()
            if not SKIP.search(rel) and re.search(r"['\"]--selftest['\"]", path.read_text(encoding="utf-8", errors="replace")):
                out.append(rel)
    return out


def stamp(root: Path, rel: str) -> str:
    """What the answer depends on: the piece, its folder when it is a piece's own, the shared kit and the tap."""
    path = root / rel
    parts = sorted(path.parent.glob("*.py")) if (path.parent / "install.py").is_file() else [path]
    parts += [root / "loadout/kits/hookkit.py", root / "loadout/settings_merge.py", TAP / "sitecustomize.py"]
    sha = hashlib.sha256(rel.encode())
    for part in parts:
        sha.update(part.read_bytes() if part.is_file() else b"-")
    return sha.hexdigest()[:24]


def kept() -> Path:
    home = os.environ.get("GHM_WIRETAP_KEPT") or Path(os.environ.get("GHM_DATA") or Path.home() / ".githubmaster") / "wiretap"
    Path(home).mkdir(parents=True, exist_ok=True)
    return Path(home)


def tapped(root: Path, rel: str, more: dict) -> tuple:
    with tempfile.TemporaryDirectory(prefix="wiretap-", ignore_cleanup_errors=True) as out:
        env = {**os.environ, ITSELF: out, "GHM_WIRETAP_ROOT": str(root), **more,
               "PYTHONPATH": os.pathsep.join([str(TAP)] + [p for p in [os.environ.get("PYTHONPATH")] if p])}
        try:
            code = subprocess.run([sys.executable, "-B", rel, "--selftest"], cwd=str(root), env=env, stdin=subprocess.DEVNULL,
                                  stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=EACH).returncode
        except subprocess.TimeoutExpired:
            code = "too slow"
        rows = set()
        for log in Path(out).glob("*.jsonl"):
            for line in log.read_text(encoding="utf-8", errors="replace").splitlines():
                try:
                    op, port, by, fn, keys = json.loads(line)
                except ValueError:                       # a run stopped in the middle of a line
                    continue
                rows.add((op, port, by, fn, tuple(keys)))
    return code, rows


def listen(root: Path, rel: str) -> dict:
    """One selftest under the tap: {"code", "rows": [[op, port, by, function, keys]]}, from the shelf when nothing changed."""
    shelf = kept() / f"{stamp(root, rel)}.json"
    try:
        return json.loads(shelf.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        pass
    code, rows = tapped(root, rel, {})
    if code not in (0, "too slow"):                      # red under the listening dict? again with the files alone
        code, rows = tapped(root, rel, {"GHM_WIRETAP_DEAF": "1"})
    got = {"code": code, "rows": sorted(rows)}
    if code in (0, "too slow"):                          # a red run may be this moment's: look again next time
        beside = shelf.with_suffix(f".{os.getpid()}.tmp")
        beside.write_text(json.dumps(got), encoding="utf-8")
        os.replace(beside, shelf)
    return got


def scan(root: Path) -> dict:
    todo = listed(root)
    with ThreadPoolExecutor(max(1, os.cpu_count() or 1)) as pool:
        return dict(zip(todo, pool.map(lambda rel: listen(root, rel), todo)))


# ---------------------------------------------------------------- what is live and what is made up

class Code:
    """A piece's source split in two: what runs live, and what only its selftest calls."""

    def __init__(self, root: Path):
        self.root, self.seen, self.names, self.words = root, {}, defaultdict(list), {}
        for path in (root / "loadout").rglob("*.py"):
            rel = path.relative_to(root).as_posix()
            if "/archived/" not in rel:
                self.names[path.name].append(rel)
                self.words[rel] = set(re.findall(r"\w+", path.read_text(encoding="utf-8", errors="replace")))

    def lent(self, rel: str) -> set:
        """The words of every other file that names this module: a function only its own test calls may be theirs."""
        stem = Path(rel).stem
        return set().union(*(words for other, words in self.words.items() if other != rel and stem in words), set())

    def piece(self, by: str, test: str) -> str:
        """The repo's file for a name in a row: `?x.py` is a copy a selftest installed in a throwaway folder."""
        if not by.startswith("?"):
            return next((s for s in self.names[Path(by).name] if s.startswith("loadout/")), "") if by.startswith(".claude/") else by
        name = by[1:]
        beside = Path(test).with_name(name).as_posix()
        if (self.root / beside).is_file():
            return beside
        return self.names[name][0] if len(self.names[name]) == 1 else ""

    def split(self, rel: str) -> tuple:
        """(names of functions only the tests reach, the live source without them)"""
        if rel not in self.seen:
            try:
                text = (self.root / rel).read_text(encoding="utf-8", errors="replace")
                body = ast.parse(text).body
            except (OSError, SyntaxError):
                self.seen[rel] = (set(), "")
                return self.seen[rel]
            defs = {n.name: n for n in body if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef))}
            words = lambda node: {getattr(x, "id", getattr(x, "attr", None)) for x in ast.walk(node)}             # noqa: E731
            uses = {name: words(node) for name, node in defs.items()}
            top = set().union(*(words(n) for n in body if n not in defs.values()), set())
            test = {name for name in defs if TESTING.search(name)}
            lent = self.lent(rel)
            while True:
                more = {name for name in defs if name not in test | top | lent | {"main"}
                        and (callers := {c for c in defs if c != name and name in uses[c]}) and callers <= test}
                if not more:
                    break
                test |= more
            gone = {line for name in test for line in range(defs[name].lineno, defs[name].end_lineno + 1)}
            self.seen[rel] = (test, "\n".join(line for i, line in enumerate(text.splitlines(), 1) if i not in gone))
        return self.seen[rel]

    def live(self, rel: str, fn: str) -> bool:
        return fn.split(".")[0] not in self.split(rel)[0] and not TESTING.search(fn)

    def says(self, rel: str, word: str) -> bool:
        return bool(re.search(r"(?<![\w])" + re.escape(word) + r"(?![\w])", self.split(rel)[1]))


def network(root: Path, heard: dict) -> dict:
    """{port: {"writes": {piece: keys}, "asks": {piece: keys}}}, live code only."""
    code, net = Code(root), defaultdict(lambda: {"writes": defaultdict(set), "asks": defaultdict(set)})
    for test, got in heard.items():
        for op, port, by, fn, keys in got["rows"]:
            rel = code.piece(by, test)
            if not rel or op == "r" or port.split("/")[-1] in FOREIGN or not code.live(rel, fn):
                continue
            net[port]["writes" if op == "w" else "asks"][rel] |= set(keys)
    return {"net": net, "code": code}


def first(keys) -> set:
    return {k.split(".")[1].replace("[]", "") for k in keys if k.startswith(".")}


def named(code: Code, port: str, rel: str) -> bool:
    """Does the piece's live code name this file? A name only a selftest used (t.jsonl) joins nobody."""
    stem = port.split("/")[-1]
    if "#" in stem:
        return False
    return stem in code.split(rel)[1]


def cuts(state: dict) -> list:
    """[(verdict, port, reader, key, writers)]"""
    out = []
    for port, ends in sorted(state["net"].items()):
        writers = {w: keys for w, keys in ends["writes"].items() if keys and named(state["code"], port, w)}
        if not writers or all(w.endswith("install.py") for w in writers):
            continue
        given = set().union(*writers.values())
        if {"type", "message"} <= first(given):          # a Claude Code transcript a stand-in made: its keys are not ours
            continue
        for reader, asked in sorted(ends["asks"].items()):
            others = sorted(w for w in writers if w != reader)
            if not others or not named(state["code"], port, reader) or "*" in first(given):
                continue
            if first(asked) and not first(asked) & first(given):
                out.append(("DEAD", port, reader, " ".join(sorted(first(asked))), others))
                continue
            for key in sorted(first(asked) - first(given) - {"*"}):
                if not any(state["code"].says(w, key) for w in writers):
                    out.append(("CUT", port, reader, key, others))
    return out


def known() -> set:
    """known.txt: `port | reader | key | why`, a wire that looks cut and is right as it is."""
    rows = [line.split("|") for line in KNOWN.read_text(encoding="utf-8").splitlines() if line.strip() and not line.startswith("#")] \
        if KNOWN.is_file() else []
    return {tuple(cell.strip() for cell in row[:3]) for row in rows if len(row) > 3 and row[3].strip()}


def open_cuts(state: dict) -> list:
    fine = known()
    return [c for c in cuts(state) if (c[1], c[2], c[3]) not in fine]


def look(root: Path = ROOT) -> dict:
    heard = scan(root)
    return {**network(root, heard), "heard": heard}


# ---------------------------------------------------------------- the judge

def weigh(before: dict, after: dict, want: tuple | None = None) -> list:
    """Why `after` is not a mend of `before`; [] when it is. `want`: the (port, reader, key) the ticket is about."""
    name = lambda c: (c[1], c[2], c[3])                                                                        # noqa: E731
    was, now = {name(c) for c in open_cuts(before)}, {name(c) for c in open_cuts(after)}
    bad = [f"a new cut wire: {reader} asks {port} for `{key}`" for port, reader, key in sorted(now - was)]
    aim = {want} if want else was - now
    if not want and not aim:
        bad.append("no cut wire was mended")
    for port, reader, key in sorted(aim):
        ends = after["net"].get(port, {"writes": {}, "asks": {}})
        given = first(set().union(*[k for w, k in ends["writes"].items() if w != reader], set()))
        crossing = first(ends["asks"].get(reader, ())) & given
        if (port, reader, key) in now:
            bad.append(f"still cut: {reader} asks {port} for `{key}`, and its writers write: {' '.join(sorted(given))}")
        elif not crossing:
            bad.append(f"DEAF: {reader}'s selftest no longer shows live code reading a key its writers write to {port} "
                       f"({' '.join(sorted(given)) or 'nothing is written now'})")
    for rel, got in after["heard"].items():
        if got["code"] != 0 and before["heard"].get(rel, {}).get("code") == 0:
            bad.append(f"the selftest of {rel} is red ({got['code']})")
    bad += [f"the selftest of {rel} is gone" for rel in before["heard"] if rel not in after["heard"]]
    return bad


def factory(root: Path = ROOT):
    home = root / "loadout/kits/loom/factory"
    for name in ("factory.line", "factory.work"):
        if str(home / name) not in sys.path:
            sys.path.insert(0, str(home / name))
    import factory as line
    import factory_work as work
    return line, work


def judge(root: Path, ref: str, want: tuple | None = None, before: dict | None = None) -> list:
    line, _ = factory()
    with line.checkout(root, ref) as tree:
        return weigh(before or look(root), look(Path(tree)), want)


# ---------------------------------------------------------------- the loop

def ticket(cut: tuple, state: dict) -> tuple:
    verdict, port, reader, key, writers = cut
    ends = state["net"][port]
    given = "\n".join(f"- `{w}` writes: {' '.join(sorted(k for k in ends['writes'][w] if k))}" for w in writers)
    return f"Mend the wire {port} -> {reader} ({key})", (
        f"`{reader}` reads `{port}` and asks each entry for `{key}`. No piece writes that.\n\n{given}\n\n"
        f"Find out which side is right (git log -S helps), and make the live code of `{reader}` use what is really written; "
        "change the writer only if the reader's name was the promised one. The reader's selftest made up a file the writer "
        "never writes: make that fixture the real shape. Keep reading the file. Touch only what this needs. Commit.\n\n"
        "Code judges the result by running the selftests and comparing written keys with asked ones; leaving the read or "
        "its test out is refused.")


def loop(root: Path, hub: str, rounds: int, usd: float, merge: bool, run=None, say=print) -> int:
    line, work = factory()
    run = run or work.run
    Path(hub).mkdir(parents=True, exist_ok=True)
    place, spent, mended = line.Folder(hub, root), 0.0, []
    git = lambda *a: subprocess.run(["git", "-C", str(root), *a], capture_output=True, text=True)              # noqa: E731
    here = git("branch", "--show-current").stdout.strip()
    if merge and (here in ("", "main", "master") or git("status", "--porcelain", "-uno").stdout.strip()):
        say("wiretap loop: --merge needs a branch of its own checked out, with nothing uncommitted")
        return 2
    for turn in range(1, rounds + 1):
        state = look(root)
        still = open_cuts(state)
        titles = {t["title"]: t["id"] for t in place.tickets()}
        todo = []
        for cut in still:
            title, body = ticket(cut, state)
            number = titles.get(title) or place.file(title, body)
            if (cut[1], cut[2], cut[3]) not in mended:
                todo.append((cut, line.Job(place, place._read(number))))
        say(f"round {turn}: {len(still)} cut, {len(todo)} to mend, ${spent:.2f} spent")
        ran = False
        for cut, job in todo:
            action, why = line.due(job.state, job.now(), line.knobs(root))
            if action != "work" or spent >= usd:
                say(f"  #{job.id} left: {why if action != 'work' else 'the money is spent'}")
                continue
            ran = True
            job.add("picked")
            got = run(job, root)
            spent += got["cost"]
            job.add("worked", cost=got["cost"], tokens=got["tokens"], branch=got["branch"], state=got["state"], why=got["why"])
            if got["asked"]:
                job.add("asked", question=got["asked"])
                say(f"  #{job.id} asks: {got['asked']}")
                continue
            bad = judge(root, got["branch"], (cut[1], cut[2], cut[3]), state) if got["branch"] else [f"no commit came back: {got['why']}"]
            proof = got.get("proof") or {}
            if proof.get("red"):
                bad.append(f"the repo's checks are red: {proof['red']}")
            job.add("proved", ok=not bad, red="; ".join(bad))
            say(f"  #{job.id} {'WHOLE' if not bad else 'REFUSED'} {got['branch']}  ${got['cost']:.2f}" + "".join(f"\n      {b}" for b in bad))
            if bad:
                continue
            mended.append((cut[1], cut[2], cut[3]))
            if merge:
                done = git("merge", "--no-edit", got["branch"])
                if done.returncode:
                    git("merge", "--abort")
                    job.add("asked", question=f"{got['branch']} is whole and does not merge cleanly into {here}")
                    say(f"  #{job.id} does not merge cleanly: left on its branch")
                    continue
                job.add("closed", why=f"merged into {here}")
                state = look(root)
            else:
                job.add("taken", why="whole; the branch waits for a person")
        if not ran:
            break
    left = [c for c in open_cuts(look(root)) if merge or (c[1], c[2], c[3]) not in mended]
    say(f"wiretap loop: {len(mended)} mended, {len(left)} left, ${spent:.2f}")
    return 1 if left else 0


# ---------------------------------------------------------------- the selftest

WRITER = '''import json, sys, tempfile
from pathlib import Path
def save(top, idea):
    with open(Path(top) / "notes.jsonl", "a", encoding="utf-8") as h:
        h.write(json.dumps({"idea": idea, "why": "no"}) + "\\n")
def selftest():
    with tempfile.TemporaryDirectory() as t:
        save(t, "x")
    return 0
if "--selftest" in sys.argv: sys.exit(selftest())
if len(sys.argv) > 2: save(*sys.argv[1:])
'''
READER = '''import json, sys, tempfile
from pathlib import Path
def show(top):
    rows = (Path(top) / "notes.jsonl").read_text(encoding="utf-8").splitlines()
    return [json.loads(r).get("KEY") for r in rows]
def selftest():
    with tempfile.TemporaryDirectory() as t:
        (Path(t) / "notes.jsonl").write_text(json.dumps({"KEY": "made up"}) + "\\n", encoding="utf-8")
        return 0 if show(t) == ["made up"] else 1
if "--selftest" in sys.argv: sys.exit(selftest())
if len(sys.argv) > 1: print(show(sys.argv[1]))
'''


def selftest() -> int:
    bad, had = [], {name: os.environ.get(name) for name in ("GHM_WIRETAP_KEPT", "GIT_CONFIG_GLOBAL", "GIT_CONFIG_NOSYSTEM")}
    with tempfile.TemporaryDirectory(prefix="wiretap-self-") as tmp:
        config = Path(tmp) / "gitconfig"                 # its own: not this machine's hooks, signer or line ends
        config.write_text("[user]\n\tname = t\n\temail = t@t\n", encoding="utf-8")
        os.environ.update(GHM_WIRETAP_KEPT=str(Path(tmp) / "kept"), GIT_CONFIG_GLOBAL=str(config), GIT_CONFIG_NOSYSTEM="1")
        try:
            top = Path(tmp) / "repo"
            (top / "loadout").mkdir(parents=True)
            git = lambda *a: subprocess.run(["git", "-C", str(top), *a],                                     # noqa: E731
                                            capture_output=True, text=True, check=True).stdout
            put = lambda name, text: (top / "loadout" / name).write_text(text, encoding="utf-8")               # noqa: E731
            git("init", "-q", "-b", "work")
            put("writer.py", WRITER)
            put("reader.py", READER.replace("KEY", "reason"))
            git("add", "-A")
            git("commit", "-qm", "a cut wire")
            sick = look(top)
            want = ("~/notes.jsonl", "loadout/reader.py", "reason")
            bad += ["both selftests were not green: the case shows nothing"] * any(g["code"] for g in sick["heard"].values())
            bad += [f"the cut wire was not heard: {cuts(sick)}"] * ([c[:4] for c in cuts(sick)] != [("DEAD", *want)])

            def branch(name, text):
                git("checkout", "-q", "-b", name, "work")
                put("reader.py", text) if text else (top / "loadout/reader.py").unlink()
                git("add", "-A")
                git("commit", "-qm", name)
                git("checkout", "-q", "work")
                return name
            good = READER.replace("KEY", "why")
            tried = {"whole": good, "same": READER.replace("KEY", "cause"), "gone": "",
                     "deaf": good.replace('json.loads(r).get("why") for r in rows', '"made up" for r in rows'),
                     "red": good.replace('== ["made up"]', '== ["other"]')}
            for name, text in tried.items():
                got = judge(top, branch(name, text), want, sick)
                bad += [f"judge on `{name}`: {got}"] * (bool(got) == (name == "whole"))

            tries = iter(["deaf", "whole"])                # a worker that cheats first, and is sent back

            def worker(job, where):
                return {"state": "done", "why": "", "cost": 0.5, "tokens": 1, "branch": next(tries), "asked": "", "proof": {}}
            said = []
            code = loop(top, str(Path(tmp) / "hub"), 5, 3.0, True, worker, said.append)
            text = "\n".join(said)
            bad += [f"the loop did not refuse the cheat, take the mend and stop: {code}\n{text}"] * (
                code != 0 or "REFUSED deaf" not in text or "WHOLE whole" not in text or "1 mended, 0 left, $1.00" not in text)
            bad += ["the mend was not merged"] * ('"why"' not in (top / "loadout/reader.py").read_text(encoding="utf-8"))
            put("reader.py", READER.replace("KEY", "reason"))
            git("commit", "-q", "--allow-empty", "-am", "cut again")
            said.clear()
            code = loop(top, str(Path(tmp) / "hub2"), 5, 0.4, False, lambda *a: {**worker_idle}, said.append)
            bad += [f"the loop went on past its money: {said}"] * (code != 1 or sum("REFUSED" in s for s in said) != 1)
        finally:
            for name, value in had.items():
                os.environ.pop(name) if value is None else os.environ.__setitem__(name, value)
    print("\n".join(bad))
    print("wiretapGHM selftest:", "FAIL" if bad else "ok")
    return 1 if bad else 0


worker_idle = {"state": "failed", "why": "idle", "cost": 0.5, "tokens": 0, "branch": "", "asked": "", "proof": {}}


def main(argv: list) -> int:
    for name in [n for n in os.environ if n.startswith("GIT_") and n != "GIT_CONFIG_GLOBAL"]:
        del os.environ[name]                             # inside a commit hook git names its own locked index for every git run here
    if argv[:1] == ["--selftest"]:
        return selftest()
    verb = argv[0] if argv else "cuts"
    value = lambda flag, default: argv[argv.index(flag) + 1] if flag in argv[:-1] else default                    # noqa: E731
    if verb == "loop":
        hub = value("--hub", "") or str(kept() / "tickets")
        return loop(ROOT, hub, int(value("--rounds", 5)), float(value("--usd", 3)), "--merge" in argv)
    if verb == "judge" and len(argv) > 1:
        bad = judge(ROOT, argv[1])
        print("\n".join(bad) or f"WHOLE: {argv[1]} mends a wire and cuts none")
        return 1 if bad else 0
    if verb not in ("cuts", "wires", "check"):
        print(__doc__.split("\n\n")[2])
        return 0 if verb in ("-h", "--help") else 2
    state = look()
    if verb == "wires":
        word = argv[1] if len(argv) > 1 else ""
        for port, ends in sorted(state["net"].items()):
            pairs = [(w, r) for w in sorted(ends["writes"]) for r in sorted(ends["asks"]) if w != r
                     and named(state["code"], port, w) and named(state["code"], port, r)]
            for w, r in pairs:
                if word in f"{port} {w} {r}":
                    print(f"{port}  {w} -> {r}: {' '.join(sorted(first(ends['asks'][r]) & first(ends['writes'][w]))) or '(nothing crosses)'}")
        return 0
    for verdict, port, reader, key, writers in open_cuts(state):
        given = set().union(*(first(state["net"][port]["writes"][w]) for w in writers))
        print(f"{verdict} {port}: {reader} asks `{key}`; {', '.join(writers)} write: {' '.join(sorted(given))}")
    missed = [f"{rel} ({got['code']})" for rel, got in state["heard"].items() if got["code"] != 0]
    print(f"wiretap: {len(open_cuts(state))} cut, {len(state['heard']) - len(missed)} selftests heard"
          + (f", {len(missed)} not (red or too slow): {', '.join(missed)}" if missed else ""))
    return 1 if verb == "check" and open_cuts(state) else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
