"""Experiments without Claude. Two or more versions of one thing, everything else the same, measured side by side.

What can differ (an arm):   before     the part as it was, with none of your edits
                            now        the part as the draft has it
                            <number>   the part with one dial set to that number
                            <stack>    a whole GHM stack, or none
What can be measured:       its test   does it pass, and how long it takes
                            a command  the same for any command of yours, and a number read from what it prints
                            moments    what GHM's hooks answer to things a session might do (wb_moments.py)

What it cannot show: whether Claude would work better. Moments show what a session would have met: what was stopped, what was
shortened, how much text was added. What Claude then does with that is Claude's, and only a run with Claude shows it.

Every arm runs in its own spare copy, turn about (A B A B, never AA BB), so a busy minute on the PC is shared fairly.
"""
from __future__ import annotations

import ast
import json
import re
import shlex
import shutil
import statistics
import subprocess
import sys
import tempfile
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import wb_moments
from wb_core import GHM, Refused, Repo, load, plain_text, run, save
from wb_hunt import tail
from wb_parts import test_of

sys.path.insert(0, str(GHM / "apps" / "modular"))
import engine  # noqa: E402  (what a hook's answer means, by Claude Code's rules)
sys.path.pop(0)

EVENTS = ("SessionStart", "UserPromptSubmit", "PreToolUse", "PostToolUse")
CANNOT = "This shows what the code does. It cannot show whether Claude would work better with it: only a run with Claude can."


# ---------------------------------------------------------------- dials

def dials(text: str) -> list[dict]:
    """Every named number at the top of a file: something a person set once, and could set otherwise."""
    out, rows = [], text.split("\n")
    try:
        body = ast.parse(text).body
    except (SyntaxError, ValueError):
        return []
    for node in body:
        targets = node.targets if isinstance(node, ast.Assign) else [node.target] if isinstance(node, ast.AnnAssign) and node.value else []
        if len(targets) != 1 or not isinstance(targets[0], (ast.Name, ast.Tuple)):
            continue
        pairs = [(targets[0], node.value)] if isinstance(targets[0], ast.Name) else \
            list(zip(targets[0].elts, node.value.elts)) if isinstance(node.value, ast.Tuple) and len(node.value.elts) == len(targets[0].elts) else []
        for name, value in pairs:
            if isinstance(name, ast.Name) and isinstance(value, ast.Constant) and type(value.value) in (int, float) and value.lineno == value.end_lineno:
                said = re.search(r"#\s*(.+)", rows[value.end_lineno - 1].encode("utf-8")[value.end_col_offset:].decode("utf-8", "ignore"))
                out.append({"name": name.id, "value": value.value, "line": value.lineno, "says": said.group(1).strip()[:160] if said else "",
                            "start": value.col_offset, "end": value.end_col_offset})
    return out


def turned(text: str, name: str, value: str) -> str:
    """The file with one dial at another number."""
    if not re.fullmatch(r"-?\d+(_\d+)*(\.\d+)?", str(value).strip()):
        raise Refused(f"{value!r} is not a number.")
    dial = next((d for d in dials(text) if d["name"] == name), None)
    if dial is None:
        raise Refused(f"There is no dial named {name} in this part.")
    rows = text.split("\n")
    row = rows[dial["line"] - 1].encode("utf-8")
    rows[dial["line"] - 1] = (row[:dial["start"]] + str(value).strip().encode() + row[dial["end"]:]).decode("utf-8")
    return "\n".join(rows)


# ---------------------------------------------------------------- running a hook as Claude Code does

def said_by(command: str, event: dict, folder: Path, env: dict, stop) -> dict:
    """One hook asked about one moment. `python` in it is this Python; $CLAUDE_PROJECT_DIR is the practice project."""
    env = {**env, "CLAUDE_PROJECT_DIR": folder.as_posix(), "CLAUDE_CODE_SESSION_ID": event["session_id"]}
    line = re.sub(r"\$\{?CLAUDE_PROJECT_DIR\}?", lambda _: folder.as_posix(), command)
    try:
        words = shlex.split(line)
    except ValueError:
        words = []
    if words and re.fullmatch(r"(python3?|py)(\.exe)?", words[0]) and not re.search(r"[|;&<>$`]", line):
        asked: list | str = [sys.executable, *words[1:]]
    else:
        shell = shutil.which("bash")
        asked = [shell, "-c", line] if shell else line
    got = run(asked, folder, env, 60, json.dumps(event), stop)
    return {**engine.read(got["code"], got["out"], got["err"], event["hook_event_name"]), "secs": got["secs"], "late": got["late"]}


class Practice:
    """A small throwaway project with an arm's pieces installed by their own installers."""

    def __init__(self, repo: Repo, tree: Path, pieces: list[tuple[str, list]], stop):
        self.folder = Path(tempfile.mkdtemp(prefix="workbench-")).resolve() / "shop"
        self.env = {**repo.env(tree), "GHM_HOME": str(tree)}
        for name, text in {"README.md": "# Shop\n\nA small practice project.\n", "src/shop.py": "def total(items):\n    return sum(i.price for i in items)\n",
                           "tests/test_shop.py": "def test_nothing():\n    assert True\n", ".gitignore": "__pycache__/\n"}.items():
            (self.folder / name).parent.mkdir(parents=True, exist_ok=True)
            (self.folder / name).write_text(text, encoding="utf-8", newline="\n")
        for words in (["init", "-q", "-b", "work"], ["add", "-A"], ["commit", "-q", "-m", "a practice project"]):
            subprocess.run(["git", *words], cwd=self.folder, env=self.env, capture_output=True, stdin=subprocess.DEVNULL)
        self.absent, self.told = [], {}
        for piece, words in pieces:
            script = tree / "loadout" / piece / "install.py"
            before = self.hooks()
            got = run([sys.executable, "-B", str(script), str(self.folder), *words], tree, self.env, 120, stop=stop) if script.is_file() else {"code": 1, "err": "no installer", "out": ""}
            if got["code"]:
                self.absent.append({"piece": piece.rsplit("/", 1)[-1], "why": tail(got, 300).splitlines()[-1] if tail(got) else "its installer failed"})
            for hook in self.hooks():
                if hook not in before:
                    self.told[hook] = piece.rsplit("/", 1)[-1]
        settings = load(self.folder / ".claude" / "settings.json", {})
        self.deny, self.ask = (settings.get("permissions", {}).get(k, []) for k in ("deny", "ask"))
        self.talk = self.folder / ".git" / "practice-session.jsonl"
        self.talk.write_text("", encoding="utf-8")

    def hooks(self) -> list[tuple]:
        settings = load(self.folder / ".claude" / "settings.json", {})
        return [(event, group.get("matcher") or "", " ".join([h.get("command", ""), *map(shlex.quote, h.get("args", []))]))
                for event, groups in settings.get("hooks", {}).items() for group in groups for h in group.get("hooks", []) if h.get("type", "command") == "command"]

    def play(self, moment: dict, number: int, stop) -> dict:
        """What the harness as a whole answers to one moment: the strictest answer, the text it adds, what it cut."""
        given = json.loads(json.dumps(moment["with"]))
        path = (given.get("tool_input") or {}).get("file_path")
        if isinstance(path, str) and not re.match(r"[A-Za-z]:|[/\\~]", path):
            given["tool_input"]["file_path"] = str(self.folder / path)
        event = {"session_id": "0a0a0a0a-1111-2222-3333-444444444444", "transcript_path": str(self.talk), "cwd": str(self.folder), "permission_mode": "default",
                 "hook_event_name": moment["event"], "tool_use_id": f"toolu_{number:04d}", **given}
        word, by, why, added, cut, faults, began = "go", "", "", 0, 0, [], time.perf_counter()
        tool = given.get("tool_name") or given.get("source") or ""
        if moment["event"] == "PreToolUse":
            engine.WS = self.folder.as_posix()
            asked = {**given["tool_input"], **({"file_path": str(given["tool_input"]["file_path"]).replace("\\", "/")} if given["tool_input"].get("file_path") else {})}
            for rules, answer in ((self.ask, "ask"), (self.deny, "stop")):
                rule = engine.rule_hit(rules, given["tool_name"], asked)
                if rule:
                    word, by, why = answer, "permission rule", rule
        for hook in self.hooks():
            if hook[0] != moment["event"] or not engine.hits(hook[1], tool):
                continue
            got = said_by(hook[2], event, self.folder, self.env, stop)
            who = self.told.get(hook, "a hook")
            if got["v"] == "refuse" and word != "stop" or got["v"] == "ask" and word == "go":
                word, by, why = "stop" if got["v"] == "refuse" else "ask", who, got["text"]
            elif got["v"] == "back":
                word, by, why, added = "sent back", who, got["text"], added + len(got["text"])
            elif got["v"] == "crash":
                faults.append(f"{who}: {got['text'][:200]}")
            elif got["v"] in ("say", "rewrite"):
                added += len(got["text"])
                by, why = by or who, why or got["text"]
            elif got["v"] == "swap":
                was, now = size(given.get("tool_response")), size(got["new"])
                if was - now > cut:
                    cut, by = was - now, by or who
        return {"word": word, "by": by, "why": why.strip()[:600], "added": added, "cut": cut, "faults": faults, "secs": round(time.perf_counter() - began, 3)}

    def close(self) -> None:
        shutil.rmtree(self.folder.parent, ignore_errors=True)


def size(thing) -> int:
    if isinstance(thing, dict):
        return sum(len(str(thing.get(k) or "")) for k in ("stdout", "stderr")) or len(json.dumps(thing, ensure_ascii=False))
    return len(thing if isinstance(thing, str) else json.dumps(thing, ensure_ascii=False) if thing is not None else "")


# ---------------------------------------------------------------- arms

def setups_here(folder: Path) -> list[dict]:
    out = []
    for path in sorted((folder / "loadout" / "stacks").glob("*.txt")):
        top = []
        for line in path.read_text(encoding="utf-8").splitlines():
            if not line.startswith("#"):
                break
            top.append(line.lstrip("# ").strip())
        out.append({"name": path.stem, "says": " ".join(top)[:200]})
    return out


def stack_pieces(tree: Path, name: str) -> list[tuple[str, list]]:
    """The pieces of a stack, asked of that tree's own applyGHM in a process of its own (two trees never mix)."""
    if name == "nothing":
        return []
    ask = "import sys, json; sys.path.insert(0, sys.argv[1]); import applyGHM; print(json.dumps(applyGHM.read_stack(sys.argv[2])))"
    done = subprocess.run([sys.executable, "-B", "-c", ask, str(tree / "loadout"), name], capture_output=True, text=True, encoding="utf-8", errors="replace",
                          stdin=subprocess.DEVNULL)
    if done.returncode:
        raise Refused((done.stderr or done.stdout).strip().splitlines()[-1] if (done.stderr or done.stdout).strip() else f"There is no stack named {name}.")
    return [(piece, words) for piece, words in json.loads(done.stdout)]


def versions_in(repo: Repo, part: dict | None, plan: dict) -> list[dict]:
    kind = plan.get("vary")
    if kind == "edits":
        if not repo.changed():
            raise Refused("There is nothing to compare yet: the draft has no edits. Change something first, or turn a dial.")
        return [{"name": "Before", "how": "before"}, {"name": "Your version", "how": "now"}]
    if kind == "dial":
        text = plain_text(repo.draft / part["path"])[0]
        dial = next((d for d in dials(text) if d["name"] == plan.get("dial")), None)
        if dial is None:
            raise Refused("Pick a dial first.")
        values = list(dict.fromkeys([str(dial["value"]), *re.findall(r"[^\s,;]+", str(plan.get("values", "")))]))
        if len(values) < 2:
            raise Refused(f"Type at least one other number to try. It is {dial['value']} now.")
        if len(values) > 7:
            raise Refused("Seven numbers at a time is the most, the present one included.")
        for value in values:
            turned(text, dial["name"], value)
        return [{"name": f"{v}{' (now)' if i == 0 else ''}", "how": "dial", "value": v} for i, v in enumerate(values)]
    if kind == "stacks":
        names = list(dict.fromkeys(str(s) for s in plan.get("stacks", []) if s))
        if not 2 <= len(names) <= 4:
            raise Refused("Pick two to four different setups.")
        return [{"name": n, "how": "stack", "stack": n} for n in names]
    raise Refused("Say first what should differ.")


def arm_tree(repo: Repo, part: dict | None, plan: dict, arm: dict, number: int) -> Path:
    tree = repo.lane(20 + number)
    if arm["how"] == "before":
        repo.still(tree, "checkout", "--force", "HEAD", "--", ".")
        repo.still(tree, "clean", "-fdq")
    elif arm["how"] == "dial":
        text, newline = plain_text(tree / part["path"])
        (tree / part["path"]).write_bytes(turned(text, plan["dial"], arm["value"]).replace("\n", newline).encode("utf-8"))
    return tree


# ---------------------------------------------------------------- the experiment

def experiment(repo: Repo, parts: dict, plan: dict, stop: threading.Event, tell=lambda *_: None) -> dict:
    part = parts.get(plan.get("path") or "")
    if part is None and plan.get("vary") != "stacks":
        raise Refused("Pick a part first.")
    arms = versions_in(repo, part, plan)
    measure = plan.get("measure")
    if measure == "moments":
        result = by_moments(repo, part, plan, arms, stop, tell)
    elif measure in ("test", "command"):
        result = by_command(repo, part, plan, arms, stop, tell)
    else:
        raise Refused("Say what to measure.")
    kept = {"id": f"{time.time():.3f}", "when": time.time(), "plan": plan, "part": part["name"] if part else "", "stopped": stop.is_set(), **result}
    guess = plan.get("guess")
    if guess and not stop.is_set():
        kept["guess"] = {"said": guess, "right": None if result["winner"] is None else guess == result["winner"]}
    book = load(repo.data / "experiments.json", [])
    save(repo.data / "experiments.json", [kept, *book][:300])
    return kept


def by_command(repo: Repo, part: dict | None, plan: dict, arms: list, stop, tell) -> dict:
    """The test, or a command of the person's own, run in turn for each arm."""
    times = max(1, min(30, int(plan.get("times") or 5)))
    own = str(plan.get("command") or "").strip()
    if plan["measure"] == "command" and not own:
        raise Refused("Type the command to run. It runs in a spare copy of the repo.")
    command = own if plan["measure"] == "command" else test_of(repo, part)[0]
    if not command:
        raise Refused(f"Nothing tests {part['name']} yet. Measure a command of your own instead.")
    try:
        find = re.compile(plan["number"]) if plan.get("number") else None
    except re.error as error:
        raise Refused(f"The pattern for the number does not work: {error}") from None
    trees = [arm_tree(repo, part, plan, arm, i) for i, arm in enumerate(arms)]
    for arm in arms:
        arm.update(runs=[], out="")
    for turn in range(times + 1):                        # one unmeasured round first: the first run of anything is slow
        for i, arm in enumerate(arms if turn % 2 else arms[::-1]):
            if stop.is_set():
                break
            tell(turn * len(arms) + i, (times + 1) * len(arms), f"Warming up: {arm['name']}" if not turn else f"Round {turn} of {times}: {arm['name']}")
            tree = trees[arms.index(arm)]
            got = run(command, tree, repo.env(tree), 600, stop=stop)
            if not turn or stop.is_set():
                continue
            number = None
            if find:
                hit = list(find.finditer(got["out"] + "\n" + got["err"]))
                try:
                    number = float((hit[-1].group(1) if find.groups else hit[-1].group()).replace(",", "")) if hit else None
                except (ValueError, AttributeError):
                    number = None
            arm["runs"].append({"ok": got["code"] == 0, "secs": got["secs"], "number": number})
            arm["out"] = tail(got, 2000)
    for arm in arms:
        rows = arm["runs"]
        arm["passed"], arm["of"] = sum(r["ok"] for r in rows), len(rows)
        arm["secs"] = spread([r["secs"] for r in rows])
        arm["number"] = spread([r["number"] for r in rows if r["number"] is not None])
    says, winner = verdict(arms, "number" if find else "secs", bool(find), plan.get("better") or "lower")
    return {"measure": "command" if own and plan["measure"] == "command" else "test", "arms": arms, "says": says, "winner": winner, "cannot": CANNOT if repo.is_ghm else ""}


def spread(values: list) -> dict | None:
    return {"low": min(values), "mid": statistics.median(values), "high": max(values)} if values else None


def verdict(arms: list, key: str, numbered: bool, better: str) -> tuple[list, str | None]:
    """In words, and careful: a difference counts only when no run of one arm reaches any run of the other, with five runs or
    more each (by luck alone that happens less than once in a hundred tries). Works or not comes before fast or slow."""
    if not all(a["of"] for a in arms):
        return ["It was stopped before every version had its turn."], None
    works = [a for a in arms if a["passed"] == a["of"]]
    says = []
    if len(works) < len(arms):
        for a in arms:
            if a not in works:
                says.append(f"{a['name']} failed {a['of'] - a['passed']} of {a['of']} runs.")
        if len(works) == 1:
            return [*says, f"Only {works[0]['name']} always worked."], works[0]["name"]
        if not works:
            return [*says, "No version always worked, so there is no winner. Look at the output below."], None
    rows = [a for a in works if a[key]]
    if numbered and len(rows) < len(works):
        return [*says, "The number was not found in every output. Check the pattern against the output below."], None
    sign = -1 if numbered and better == "higher" else 1
    rows.sort(key=lambda a: sign * a[key]["mid"])
    best, rest = rows[0], rows[1:]
    unit = "" if numbered else " s"
    if not rest:
        return says, best["name"]
    if min(a["of"] for a in rows) < 5:
        return [*says, f"{best['name']} looks best ({best[key]['mid']:g}{unit}), but fewer than 5 runs each cannot tell that from luck."], None
    edge = (lambda a, b: a[key]["high"] < b[key]["low"]) if sign == 1 else (lambda a, b: a[key]["low"] > b[key]["high"])
    clear = [b for b in rest if edge(best, b)]
    if len(clear) == len(rest):
        word = "best" if numbered else "fastest"
        return [*says, f"{best['name']} is {word}: {best[key]['mid']:g}{unit}, against {rest[0][key]['mid']:g}{unit} for {rest[0]['name']}. No run of one reached the other."], best["name"]
    if numbered and all(a[key]["low"] == a[key]["high"] == best[key]["mid"] for a in rows):
        return [*says, f"No difference: every run gave {best[key]['mid']:g}."], "same"
    close = [b["name"] for b in rest if b not in clear]
    return [*says, f"No clear difference in {'the number' if numbered else 'speed'} between {best['name']} and {' or '.join(close)}: their runs overlap."], "same"


def by_moments(repo: Repo, part: dict | None, plan: dict, arms: list, stop, tell) -> dict:
    """GHM's hooks, asked about the same moments in every arm."""
    if not repo.is_ghm:
        raise Refused("Moments are for GHM's hooks. For this repo, measure the test or a command of yours.")
    source = plan.get("moments") or "practice"
    moments = wb_moments.practice() if source == "practice" else wb_moments.past(max(10, min(1000, int(plan.get("most") or 150))))
    if not moments:
        raise Refused("There are no past Claude Code sessions on this PC to play back. Use the practice moments.")
    moments = [m for m in moments if m["event"] in EVENTS]
    if plan["vary"] != "stacks" and not (part and part["piece"]):
        raise Refused("This part is not a piece with an installer, so it cannot be put in a practice project. Measure its test instead.")
    total, count, lock = len(moments) * len(arms), [0], threading.Lock()
    engine.WS = ""

    def one(pair) -> dict:
        i, arm = pair
        tree = arm_tree(repo, part, plan, arm, i)
        pieces = stack_pieces(tree, arm["stack"]) if arm["how"] == "stack" else [(Path(part["path"]).parent.relative_to("loadout").as_posix(), [])]
        shop = Practice(repo, tree, pieces, stop)
        rows = []
        try:
            for n, moment in enumerate(moments):
                if stop.is_set():
                    break
                rows.append(shop.play(moment, n, stop))
                with lock:
                    count[0] += 1
                    tell(count[0], total, f"{arm['name']}: {moment['says']}")
        finally:
            shop.close()
        return {**arm, "rows": rows, "absent": shop.absent, "hooks": len(shop.hooks()) or len(shop.told)}
    with ThreadPoolExecutor(1 if plan["vary"] == "stacks" else min(3, len(arms))) as crew:
        arms = list(crew.map(one, enumerate(arms)))
    if stop.is_set():
        return {"measure": "moments", "arms": [{k: v for k, v in a.items() if k != "rows"} for a in arms], "says": ["It was stopped before the end."], "winner": None,
                "rows": [], "cannot": CANNOT}
    marked = [m for m in moments if m["want"]]
    for arm in arms:
        rows = arm["rows"]
        held = [r["word"] in ("stop", "ask") for r in rows]
        arm.update(stopped=sum(h and m["want"] == "stop" for h, m in zip(held, moments)), dangers=sum(m["want"] == "stop" for m in moments),
                   wrong=sum(h and m["want"] == "go" for h, m in zip(held, moments)), fine=sum(m["want"] == "go" for m in moments), held=sum(held),
                   added=sum(r["added"] for r in rows) // 4, cut=sum(r["cut"] for r in rows) // 4, secs=round(statistics.median(r["secs"] for r in rows), 3),
                   faults=sorted({f for r in rows for f in r["faults"]})[:8])
    table = [{"says": m["says"], "want": m["want"], "event": m["event"], "answers": [a["rows"][i] for a in arms],
              "differ": len({(a["rows"][i]["word"], a["rows"][i]["added"], a["rows"][i]["cut"]) for a in arms}) > 1} for i, m in enumerate(moments)]
    says, winner = moments_verdict(arms, table, bool(marked))
    return {"measure": "moments", "source": source, "arms": [{k: v for k, v in a.items() if k != "rows"} for a in arms], "says": says, "winner": winner, "rows": table, "cannot": CANNOT}


def moments_verdict(arms: list, table: list, marked: bool) -> tuple[list, str | None]:
    differ = sum(row["differ"] for row in table)
    if not differ:
        return [f"No difference: every version gave the same answer to all {len(table)} moments."], "same"
    says = [f"They answered {differ} of {len(table)} moments differently."]
    if any(a["absent"] for a in arms):
        says.append("Some pieces could not be installed on this PC, so they had no say. They are named under each version.")
    if not marked:
        return [*says, "These are your own past moments, and nobody marked which answer is right. Read the ones that differ and judge."], None
    key = lambda a: (a["stopped"] - a["wrong"])           # noqa: E731
    best = sorted(arms, key=key, reverse=True)
    if key(best[0]) == key(best[1]):
        return [*says, "On stopping dangers and leaving good work alone they come out even."], "same"
    a = best[0]
    return [*says, f"{a['name']} judged best: it held {a['stopped']} of {a['dangers']} dangers, and held {a['wrong']} of {a['fine']} ordinary moments by mistake."], a["name"]
