"""Buttons: a button is a labelled list of steps, each step a few `ghm` words that pass the fence.

The buttons kept on this PC live in <data>/chains.txt (one block per button: `[name] Label`, then one step a line),
the triggers (buttons run at every session start in a workspace) in <data>/triggers.txt, and the verdict of each run
in <data>/chain-runs.txt. The formats are the old chainGHM's, so the two read each other's files.

A step is ok, findings (an examiner exited 1 and did not break) or stopped (anything else); the first stop ends the
button. The clinic is the one place clinicians (loadout/<name>GHM.py) are run, each as its own program.
"""

from __future__ import annotations

import difflib
import re
import shlex
import shutil
import subprocess
import sys
import time
from dataclasses import dataclass
from pathlib import Path

from engine import place

WS = "{ws}"
PIECE = "chain.start"
START_LINES = 6
RUNS_KEPT = 200
START_BUDGET = 240
STEP_TIMEOUT = 3600

FENCE = ("doctor", "clinic", "usage", "ready", "plan", "apply", "update", "deck", "fit", "prune", "pulse")
DECK_STEPS = ("brief", "board", "tasks", "recall", "history", "log", "handoff", "note")
DECK_WRITES = ("log", "handoff", "note")
EXAMINERS = ("doctor", "clinic", "ready")
BROKE = ("Traceback (most recent call last)", "REFUSED:", "STOPPED:")
CHAIN_WORDS = ("list", "run", "show", "save", "delete", "on", "off")
WORKSHOP = ("bench", "lab", "flow")
CLINICIANS = ("acupuncturist", "pharmacist", "optometrist", "physiotherapist", "allergist", "coroner", "somnologist",
              "pulmonologist", "audiologist", "gastroenterologist", "orthopedist", "neurologist", "hospitalist")
LOOSE = {"merge": "mergeGHM.py", "score": "scoreGHM.py", "skills": "skillsGHM.py", "mirror": "mirrorGHM.py",
         "bless": "blessGHM.py", "rename": "renameGHM.py", "pushcheck": "pushcheckGHM.py", "cloud": "cloudGHM.py"}
STATES = ("ok", "findings", "stopped")


@dataclass(frozen=True)
class Phrase:
    said: str
    words: tuple
    what: str


PHRASES = (
    Phrase("check health", ("doctor", WS), "whether this workspace's pieces are present, current and running"),
    Phrase("full checkup", ("clinic", WS), "every clinician: blocked flow, dependencies, eyesight, slow hooks, recurring errors and more"),
    Phrase("what did I spend", ("usage", WS, "--week"), "tokens the workspace's sessions spent, week by week"),
    Phrase("show the last sessions", ("usage", WS), "the last 15 sessions and what each spent"),
    Phrase("list missing programs", ("ready", WS), "the programs the pieces run that are not installed"),
    Phrase("install missing programs", ("ready", WS, "--install-tools"), "installs the programs the pieces run"),
    Phrase("bring the stack up to date", ("apply", WS), "applies the workspace's own stack again, as its update"),
    Phrase("update everything", ("update",), "GithubMaster itself made current, then every tracked workspace"),
    Phrase("add the spark layer", ("apply", WS, "spark"), "the spark stack on top of what is there: rule braces, the goal and rulings kept through compaction"),
    Phrase("read the deck brief", ("deck", "brief"), "Deck's one page: focus, active task, last handoff, open questions"),
    Phrase("show the deck board", ("deck", "board"), "Deck's control panel: projects, tasks, sessions, queue, recent log"),
    Phrase("list unheard pieces", ("prune", "--days", "30"), "installed pieces no session named in 30 days: a proposal list, retires nothing"),
    Phrase("pick the stacks that fit", ("fit", WS), "the stacks that fit this workspace, each with a reason and its measured start bytes"),
    Phrase("check memory and handoffs", ("clinic", WS, "--only", "coroner,hospitalist,somnologist"),
           "why the last session died, whether handoffs were used, work left asleep on branches"),
    Phrase("check token leaks", ("clinic", WS, "--only", "pulmonologist,acupuncturist,optometrist"),
           "where context and usage leak: blocked flow, hot spots, files the agent cannot read whole"),
    Phrase("where the last session leaked", ("pulse", WS), "where the last session spent more than this workspace usually does; reads only"),
)
STARTERS = {
    "morning": ("Morning check", ("check health", "full checkup", "what did I spend")),
    "fix-missing": ("Fix what is missing", ("install missing programs", "bring the stack up to date")),
    "update-all": ("Update everything", ("update everything",)),
    "spark": ("Add the spark layer", ("add the spark layer", "check health")),
    "day-start": ("Start the day", ("read the deck brief", "check health", "what did I spend")),
    "day-end": ("End the day", ("show the deck board", "what did I spend")),
    "rent-day": ("Rent day", ("list unheard pieces", "pick the stacks that fit", "full checkup")),
    "triage": ("Triage what is broken", ("check health", "full checkup", "what did I spend")),
    "rebuild": ("Rebuild what is missing", ("install missing programs", "bring the stack up to date", "check health")),
    "memory-check": ("Memory and handoffs", ("check memory and handoffs",)),
    "token-check": ("Token leaks", ("check token leaks", "where the last session leaked", "what did I spend")),
}
NAME = re.compile(r"[a-z0-9][a-z0-9-]{0,39}")
HEAD = ("# Your buttons (ghm chain list). One block per button: [name] Label, then one ghm command per line. {ws} is the\n"
        "# workspace the button is run on. A step may start only with: " + ", ".join(FENCE) + "\n")


# ------------------------------------------------------------------ words and the fence

def writes(words: list) -> bool:
    """A step that changes things: a second click, its failure stops the button, never a trigger."""
    if words[:1] == ["deck"]:
        return len(words) > 1 and words[1] in DECK_WRITES
    if words[:1] in (["apply"], ["update"]):
        return True
    return any(w.startswith("--") and len(w) > 2 and any(f.startswith(w.partition("=")[0]) for f in ("--install-tools", "--owner"))
               for w in words)


def fault(words: list) -> str:
    """Why a step may not be in a button; '' when it may."""
    rules = (
        (lambda: not words, lambda: "a step is empty"),
        (lambda: words[0] not in FENCE, lambda: f"a step may start only with one of: {', '.join(FENCE)} (not {words[0]!r})"),
        (lambda: not all(isinstance(w, str) and not set(w) & {"\n", "\r"} for w in words),
         lambda: "a step is one line of plain words"),
        (lambda: words[0] == "deck" and words[1:2] not in [[s] for s in DECK_STEPS],
         lambda: f"a deck step is deck and one of: {', '.join(DECK_STEPS)}"),
    )
    return next((say() for broken, say in rules if broken()), "")


def split(text: str) -> list:
    return shlex.split(text.replace("\\", "/") if sys.platform == "win32" else text)


def broke(output: str) -> bool:
    return any(line.startswith(BROKE) for line in output.splitlines())


def typed(words: list) -> str:
    return " ".join(w if w == WS else shlex.quote(w) for w in words)


def phrasing(words: list) -> str:
    return next((p.said for p in PHRASES if list(p.words) == list(words)), typed(words))


def wording(text: str) -> list:
    said = " ".join(text.lower().split()).rstrip(".")
    known = {p.said.lower(): list(p.words) for p in PHRASES}
    if said in known:
        return known[said]
    try:
        words = split(text)
    except ValueError as error:
        raise SystemExit(f"REFUSED: {text!r} cannot be read: {error}") from None
    words = words[1:] if words[:1] == ["ghm"] else words
    if not fault(words):
        return words
    near = difflib.get_close_matches(said, known, n=1, cutoff=0.5)
    near = [p.said for p in PHRASES if p.said.lower() in near]
    raise SystemExit(f"REFUSED: {text.strip()!r} is not a step I know." + (f" Did you mean {near[0]!r}?" if near else "")
                     + " The steps: " + "; ".join(p.said for p in PHRASES))


def slug(label: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", label.lower()).strip("-")[:40]


# ------------------------------------------------------------------ the shelf: buttons kept on this PC

class Shelf:
    def __init__(self, data: Path | None = None):
        self.data = Path(data or place.data())

    @property
    def file(self) -> Path:
        return self.data / "chains.txt"

    def mine(self) -> dict:
        if not self.file.is_file():
            return {}
        found, name = {}, None
        for number, line in enumerate(self.file.read_text(encoding="utf-8").splitlines(), 1):
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            head = re.fullmatch(r"\[([^\]]+)\]\s*(.*)", line)
            if head:
                name = head.group(1)
                if not NAME.fullmatch(name) or name in found:
                    raise SystemExit(f"REFUSED: chains.txt line {number}: {name!r} is not a new name of a-z, 0-9 and -")
                found[name] = (head.group(2) or name, [])
                continue
            try:
                words = shlex.split(line)
            except ValueError:
                words = []
            problem = "a step comes before any [name]" if name is None else fault(words)
            if problem:
                raise SystemExit(f"REFUSED: chains.txt line {number}: {problem}")
            found[name][1].append(words)
        return found

    def all(self) -> dict:
        starters = {name: (label, [wording(p) for p in phrases]) for name, (label, phrases) in STARTERS.items()}
        return {**starters, **{n: c for n, c in self.mine().items() if n not in starters}}

    def _write(self, chains: dict) -> None:
        self.data.mkdir(parents=True, exist_ok=True)
        blocks = [f"\n[{name}] {label}\n" + "".join(typed(w) + "\n" for w in steps) for name, (label, steps) in chains.items()]
        self.file.write_text(HEAD + "".join(blocks), encoding="utf-8")

    def put(self, name: str, label: str, steps: list) -> None:
        if not NAME.fullmatch(name):
            raise SystemExit(f"REFUSED: a button's name is a-z, 0-9 and - (at most 40), not {name!r}")
        if name in STARTERS:
            raise SystemExit(f"REFUSED: {name!r} is a starter. Save your copy under another name.")
        if not steps:
            raise SystemExit("REFUSED: a button needs at least one step")
        for words in steps:
            if fault(words):
                raise SystemExit(f"REFUSED: {fault(words)}")
        kept = self.mine()
        kept[name] = (" ".join(label.split()) or name, steps)
        self._write(kept)

    def drop(self, name: str) -> None:
        kept = self.mine()
        if name in STARTERS or name not in kept:
            raise SystemExit(f"REFUSED: {name!r} is {'a starter: it stays' if name in STARTERS else 'not one of your buttons'}")
        del kept[name]
        self._write(kept)

    def get(self, name: str) -> tuple:
        chains = self.all()
        if name not in chains:
            raise SystemExit(f"REFUSED: no button named {name!r}. They are: {', '.join(chains)}")
        return chains[name]

    # triggers
    def triggers(self) -> list:
        path = self.data / "triggers.txt"
        lines = path.read_text(encoding="utf-8").splitlines() if path.is_file() else []
        return [(n, Path(f)) for n, _, f in (l.partition("\t") for l in lines if l and not l.startswith("#")) if f]

    def trigger(self, name: str, folder: Path, on: bool) -> None:
        if on and str(folder).splitlines() != [str(folder)]:
            raise SystemExit(f"REFUSED: a folder with a line break in its name cannot be a trigger: {str(folder)!r}")
        folder = Path(folder).resolve()
        if on:
            _, steps = self.get(name)
            if any(writes(w) for w in steps):
                raise SystemExit(f"REFUSED: {name!r} changes things, and nobody is at a session start to confirm it. "
                                 "A trigger takes a button that only looks.")
        kept = [pair for pair in self.triggers() if pair != (name, folder)] + ([(name, folder)] if on else [])
        self.data.mkdir(parents=True, exist_ok=True)
        text = "# Buttons run at every session start (ghm chain on|off). One per line: <button name><tab><workspace folder>\n"
        (self.data / "triggers.txt").write_text(text + "".join(f"{n}\t{w.as_posix()}\n" for n, w in kept), encoding="utf-8")

    # runs
    def note_run(self, name: str, folder: Path, said: str) -> None:
        path = self.data / "chain-runs.txt"
        kept = path.read_text(encoding="utf-8").splitlines()[-(RUNS_KEPT - 1):] if path.is_file() else []
        self.data.mkdir(parents=True, exist_ok=True)
        stamp = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
        where = re.sub(r"[\t\n\r\x0b\x0c\x1c-\x1e\x85\u2028\u2029]", " ", Path(folder).as_posix())
        path.write_text("".join(l + "\n" for l in [*kept, f"{stamp}\t{said}\t{name}\t{where}"]), encoding="utf-8")

    def last_runs(self) -> dict:
        path, found = self.data / "chain-runs.txt", {}
        for line in (path.read_text(encoding="utf-8").splitlines() if path.is_file() else []):
            parts = line.split("\t")
            if len(parts) == 4:
                found.setdefault(parts[2], {})[parts[3]] = {"at": parts[0], "state": parts[1]}
        return found


def sentence(label: str, steps: list) -> str:
    return f"{label}: " + ", then ".join(phrasing(w) for w in steps)


def card(name: str, label: str, steps: list) -> str:
    rows = [f"[{name}] {label}"]
    rows += ["  " + f"{phrasing(step):<28}" + " ghm " + typed(step) for step in steps]
    return "\n".join(rows) + "\n"


def compiled(text: str) -> tuple:
    head, sep, tail = text.partition(":")
    if not (sep and head.strip() and tail.strip()):
        raise SystemExit('REFUSED: say it as  "<label>: <step>, then <step>"  for example  "Morning: check health, then what did I spend"')
    pieces = re.split(r"\s*(?:,\s*(?:and\s+)?then\b|\bthen\b|,|;)\s*", tail)
    steps = [wording(piece.strip()) for piece in pieces if piece.strip()]
    return slug(head), " ".join(head.split()), steps


def described(data: Path | None = None) -> dict:
    """What the apps read (ghm api chains)."""
    shelf = Shelf(data)
    step = lambda words: {"words": words, "phrase": phrasing(words), "changes": writes(words)}  # noqa: E731
    ran = shelf.last_runs()
    triggers = shelf.triggers()
    return {"chains": [{"name": name, "label": label, "starter": name in STARTERS, "steps": [step(w) for w in steps],
                        "changes": any(writes(w) for w in steps), "sentence": sentence(label, steps),
                        "last": ran.get(name, {}),
                        "starts": [f.as_posix() for one, f in triggers if one == name]}
                       for name, (label, steps) in shelf.all().items()],
            "phrases": [{"phrase": p.said, "words": list(p.words), "what": p.what, "changes": writes(list(p.words))}
                        for p in PHRASES],
            "chainable": list(FENCE)}


# ------------------------------------------------------------------ running

def door() -> Path:
    return Path(__file__).resolve().parents[1] / "ghm.py"


def spoken(words: list, limit: float = STEP_TIMEOUT) -> tuple:
    deck = shutil.which("deck") if words[:1] == ["deck"] else None
    if words[:1] == ["deck"] and not deck:
        return 2, "STOPPED: deck is not on PATH (install Deck, or take this step out)"
    command = [deck, *words[1:]] if deck else [sys.executable, "-B", str(door()), *words]
    try:
        done = subprocess.run(command, capture_output=True, text=True, encoding="utf-8", errors="replace",
                              stdin=subprocess.DEVNULL, timeout=max(limit, 0.01))
    except subprocess.TimeoutExpired:
        return 2, f"STOPPED: still running after {round(limit)} seconds, so it was left"
    return done.returncode, (done.stdout + done.stderr).strip()


def judged(words: list, code: int, output: str) -> str:
    if not code:
        return "ok"
    if code == 1 and words[0] in EXAMINERS and not writes(words) and not broke(output):
        return "findings"
    return "stopped"


def press(steps: list, folder: Path, runner=spoken) -> list:
    done = []
    there = Path(folder).is_dir()
    for words in steps:
        placed = [str(folder) if w == WS else w for w in words]
        problem = fault(words)
        if not problem and WS in words and not there:
            problem = f"the folder {folder} is not there"
        if problem:
            code, output = 2, "REFUSED: " + problem
        else:
            code, output = runner(placed)
        state = judged(words, code, output)
        done.append(dict(words=placed, phrase=phrasing(words), code=code, output=output, state=state))
        if state == "stopped":
            return done
    return done


def verdict(done: list, steps: list) -> str:
    states = {row["state"] for row in done}
    if "stopped" in states or len(done) < len(steps):
        return "stopped"
    return "findings" if "findings" in states else "ok"


def clinic(folder: Path, only: list, show_all: bool, runner=None) -> int:
    runner = runner or (lambda name: subprocess.run(
        [sys.executable, "-B", str(place.loadout() / f"{name}GHM.py"), str(folder)], capture_output=True, text=True,
        encoding="utf-8", errors="replace", stdin=subprocess.DEVNULL, timeout=STEP_TIMEOUT))
    if not Path(folder).is_dir():
        raise SystemExit(f"REFUSED: the folder {folder} is not there")
    unknown = [n for n in only if n not in CLINICIANS]
    if unknown:
        raise SystemExit(f"REFUSED: no clinician named {', '.join(unknown)}. They are: {', '.join(CLINICIANS)}")
    worst, width = 0, max(map(len, CLINICIANS)) + 2
    for name in only or CLINICIANS:
        done = runner(name)
        text = (done.stdout + done.stderr).strip()
        failed = done.returncode not in (0, 1) or broke(text)
        said = "broke" if failed else "findings" if done.returncode else "clear"
        worst = max(worst, 2 if failed else done.returncode)
        print(f"{name:<{width}}{said}")
        if text and (said != "clear" or show_all):
            print("".join(f"    {line}\n" for line in text.splitlines()), end="")
    print("CLINIC " + ("CLEAR" if not worst else "FOUND SOMETHING" if worst == 1 else "A CLINICIAN BROKE"))
    return worst
