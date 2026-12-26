"""workkit: what every works/<name>.py engine shares. A step is a function `step(job)`; flow.py runs it as

    python works/<name>.py <step>          (a block's `run:` or `gate:` line: `works <name> <step>`)
    python works/<name>.py --selftest      the engine on a good case and on planted bad ones

    job.dir / job.repo / job.goal / job.vars    the run's folder, the repo, the goal, the flow's variables
    job.load(name) / job.save(name, value)      a JSON file in the run's folder (load: BROKEN when it is not JSON)
    job.sh(command, cwd)                        (exit code, output, seconds) of a shell command
    job.hand(flow, goal, why, **vars)           this check found work for another flow: it starts when this run ends well
    job.freeze(paths)                           from now on a changed one turns every gate red
    job.hold(*names)                            the same for files of the run itself that the work wrote and is judged by
    proves(command, shows, cwd, without)        "" when the command shows it, and only because of what is there
    copy_of(repo)                               a throwaway copy of the files git knows, uncommitted edits included
    done(exit, *lines)                          print, then `EXIT: <exit>`, and leave
    broken(why)                                 the check itself could not judge: exit 2, never a pass

The kernel of Max's SLOPprotocols, as code: no claim without its gate; a check is trusted once it has been seen to
fail; three tries, then stop; the evidence stays where it was written.
"""

from __future__ import annotations

import contextlib
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from time import perf_counter

HERE = Path(__file__).resolve().parent
GHM = HERE.parents[4]
SKILLS = GHM / ".claude" / "skills"
sys.path[:0] = [str(HERE.parent)]
import flow  # noqa: E402  the runner beside this folder: sha(), split()

SECONDS = 600


class Left(SystemExit):
    """A step's end: its exit name and what it said (a selftest catches it)."""

    def __init__(self, exit: str, text: str, code: int):
        super().__init__(code)
        self.exit, self.text = exit, text


def done(exit: str, *lines: str) -> None:
    raise Left(exit, "\n".join(map(str, lines)), 0)


def broken(why: str) -> None:
    raise Left("", f"BROKEN: {why}", 2)


class Job:
    def __init__(self, dir: Path, repo: Path, goal: str = "", vars: dict | None = None):
        self.dir, self.repo, self.goal, self.vars = Path(dir), Path(repo), goal, vars or {}
        self.dir.mkdir(parents=True, exist_ok=True)

    def var(self, name: str, default=None):
        value = self.vars.get(name, default)
        if value is None:
            broken(f"no `{name}` given (--set {name}=...)")
        return type(default)(value) if isinstance(default, (int, float)) and not isinstance(default, bool) else value

    def text(self, name: str) -> str:
        path = self.dir / name
        if not path.is_file():
            broken(f"{name} is not in {self.dir.as_posix()}")
        return path.read_text(encoding="utf-8").replace("\r\n", "\n")

    def load(self, name: str):
        try:
            return json.loads(self.text(name))
        except ValueError as why:
            broken(f"{name} is not JSON: {why}")

    def rows(self, name: str, *keys: str) -> list[dict]:
        """A JSON list of objects, each holding every key; anything else is named, not guessed at."""
        got = self.load(name)
        if not isinstance(got, list) or not all(isinstance(r, dict) for r in got):
            broken(f"{name} must be a list of objects")
        for number, row in enumerate(got, 1):
            lacks = [k for k in keys if row.get(k) in (None, "")]
            if lacks:
                broken(f"{name}, row {number}: no {', '.join(lacks)}")
        return got

    def save(self, name: str, value) -> Path:
        path = self.dir / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(value if isinstance(value, str) else json.dumps(value, indent=1, ensure_ascii=False) + "\n",
                        encoding="utf-8", newline="\n")
        return path

    def sh(self, command: str, cwd: Path | None = None, timeout: float = SECONDS, env: dict | None = None):
        return sh(command, cwd or self.repo, timeout, env)

    def hand(self, flow_name: str, goal: str, why: str, repo: str = "", **vars) -> None:
        """This check found work another flow is for: it starts when this run ends well (flow.py, onward())."""
        path = self.dir / "next.json"
        rows = json.loads(path.read_text(encoding="utf-8")) if path.is_file() else []
        row = {"flow": flow_name, "goal": goal[:300], "why": why[:160], "vars": {k: str(v) for k, v in vars.items()}, "repo": repo}
        self.save("next.json", rows + [row] * (row not in rows))

    def hold(self, *names: str) -> None:
        """Freeze files of the run itself that the work wrote: from here on they judge it."""
        if self.dir.is_relative_to(self.repo):
            self.freeze([(self.dir / n).relative_to(self.repo).as_posix() for n in names])

    def freeze(self, paths: list[str]) -> None:
        held = self.load("frozen.json") if (self.dir / "frozen.json").is_file() else {}
        for name in paths:
            file = self.repo / name
            if not file.is_file():
                broken(f"cannot freeze {name}: no such file in the repo")
            if name not in held:
                held[name] = flow.sha(file.read_bytes())
                kept = self.dir / "frozen" / name
                kept.parent.mkdir(parents=True, exist_ok=True)
                kept.write_bytes(file.read_bytes())           # an edited check can be put back
        self.save("frozen.json", held)


def sh(command: str, cwd: Path, timeout: float = SECONDS, env: dict | None = None) -> tuple[int, str, float]:
    """A command as the person would type it. `python` and `python3` are both this Python, whatever the PC calls it."""
    command = re.sub(r"(?<![\w./\\-])python3?(?=\s)", lambda _: '"' + Path(sys.executable).as_posix() + '"', command)
    clean = {k: v for k, v in os.environ.items() if not k.startswith(("GIT_", "FLOW_"))}
    clean.update({"PYTHONDONTWRITEBYTECODE": "1", "PYTHONIOENCODING": "utf-8"}, **(env or {}))
    begun = perf_counter()
    try:
        ran = subprocess.run(command, cwd=str(cwd), shell=True, capture_output=True, text=True, encoding="utf-8",
                             errors="replace", stdin=subprocess.DEVNULL, timeout=timeout, env=clean)
        return ran.returncode, (ran.stdout + ran.stderr).strip(), perf_counter() - begun
    except subprocess.TimeoutExpired:
        return 124, f"timed out after {timeout:.0f} s", perf_counter() - begun


def git(repo: Path, *args: str) -> str:
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    return subprocess.run(["git", "-c", "core.quotepath=false", *args], cwd=str(repo), capture_output=True, text=True,
                          encoding="utf-8", errors="replace", env=env).stdout


def beside(repo: Path) -> list[Path]:
    """The other git clones in the folder this repo is in; a worktree or a second clone of this same repo is not another one."""
    def who(at: Path) -> tuple[str, str]:
        return (at / git(at, "rev-parse", "--git-common-dir").strip()).resolve().as_posix(), git(at, "config", "remote.origin.url").strip()
    mine = who(repo)
    found = [(p, who(p)) for p in sorted(repo.parent.iterdir()) if p != repo and (p / ".git").exists()]
    return [p for p, (home, url) in found if home != mine[0] and (not url or url != mine[1])]


def known_files(repo: Path) -> list[str]:
    names = git(repo, "ls-files", "-co", "--exclude-standard").splitlines()
    return sorted({n for n in names if (repo / n).is_file()})


@contextlib.contextmanager
def copy_of(repo: Path, at: str = ""):
    """The repo in a throwaway folder: as it stands (uncommitted edits included), or as commit `at` had it. It is a git clone
    where that can be, so a command that asks git answers there as it does here."""
    with tempfile.TemporaryDirectory(prefix="works-") as folder:
        top = Path(folder) / "repo"
        if cloned(repo, top, at):
            pass
        elif at:
            top.mkdir()
            tar = subprocess.run(["git", "archive", at], cwd=str(repo), capture_output=True)
            if tar.returncode:
                broken(f"no commit {at}: {tar.stderr.decode('utf-8', 'replace').strip()[:200]}")
            import tarfile
            with tarfile.open(fileobj=io.BytesIO(tar.stdout)) as pack:
                pack.extractall(top, filter="data")
        else:
            for name in known_files(repo):
                (top / name).parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(repo / name, top / name)
        yield top


def cloned(repo: Path, top: Path, at: str) -> bool:
    """A clone that shares this repo's history, at `at` or as the repo stands: a command that asks git gets its true answer."""
    if not (repo / ".git").exists():
        return False
    say = lambda *a, where=top: subprocess.run(["git", *a], cwd=str(where), capture_output=True, env={k: v for k, v in os.environ.items() if not k.startswith("GIT_")})  # noqa: E731
    head = git(repo, "rev-parse", "--verify", "-q", f"{at or 'HEAD'}^{{commit}}").strip()
    if not head or say("clone", "-q", "--shared", "--no-checkout", repo.as_posix(), top.as_posix(), where=repo).returncode or say("checkout", "-q", "--detach", head).returncode:
        shutil.rmtree(top, ignore_errors=True)
        return False
    url = git(repo, "config", "remote.origin.url").strip()
    if url:
        say("config", "remote.origin.url", url)
    if not at:                                     # the edits nobody committed, the deletions too
        for name in git(repo, "diff", "--name-only", "--no-renames", "HEAD").splitlines() + git(repo, "ls-files", "-o", "--exclude-standard").splitlines():
            if (repo / name).is_file():
                (top / name).parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(repo / name, top / name)
            elif (top / name).is_file():
                (top / name).unlink()
        # and the line ends the files here have: with core.autocrlf on, as Git for Windows sets it, the checkout writes \r\n
        # where a tool here wrote \n, so a hash of the file differed and a patch made there did not apply here (2026-12-26)
        ends = [dict(row.split("\t")[::-1] for row in git(r, "ls-files", "--eol").splitlines() if "\t" in row) for r in (repo, top)]
        for name, end in ends[0].items():
            if name in ends[1] and end.split()[1] != ends[1][name].split()[1] and (repo / name).is_file():
                shutil.copy2(repo / name, top / name)
    return True


def tail(text: str, lines: int = 6) -> str:
    return "\n".join([x for x in text.splitlines() if x.strip()][-lines:])


def shape(text: str) -> str:
    """A failure's last line without its numbers and paths, to say whether two failures are the same one."""
    return re.sub(r"0x[0-9a-f]+|\d+(\.\d+)?|/\S+|[A-Z]:\\\S+", "#", tail(text, 1))


def proves(command: str, shows: str, cwd: Path, without: Path | None = None) -> str:
    """"" when the command, run in `cwd`, prints `shows` because of the file `without`; else why it proves nothing."""
    code, said, _ = sh(command, cwd)
    if shows not in said:
        return f"`{command}` does not show {shows!r}: {tail(said, 1)[:140]}"
    if hollow(command, shows):
        return f"`{command}` prints {shows!r} in an empty folder too: it says its own words, not what is here"
    if without and without.is_file():              # the same command with the accused file away: a proof that needs no culprit is none
        kept = without.read_bytes()
        without.unlink()
        try:
            again = sh(command, cwd)[1]
        finally:
            without.write_bytes(kept)
        if shows in again:
            return f"`{command}` prints {shows!r} with {without.name} taken away too, so it says nothing about that file"
    return ""


def hollow(command: str, shows: str) -> bool:
    """A command that holds the very words it is to show, and shows them with nothing to look at: `echo all green`."""
    if not shows or shows not in command:
        return False
    with tempfile.TemporaryDirectory(prefix="works-") as empty:
        return shows in sh(command, Path(empty), 60)[1]


def reason(text) -> bool:
    """A reason another person could check: four words or more."""
    return len(re.findall(r"[^\W\d_]{2,}", str(text or ""))) >= 4


def word_list(text: str) -> list[str]:
    return re.findall(r"[^\W\d_]\w{2,}", text.lower())


def main(steps: dict, selftest) -> None:
    """The engine's command line."""
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="replace")
    name = sys.argv[1] if len(sys.argv) > 1 else ""
    if name == "--selftest":
        sys.exit(selftest())
    if name not in steps:
        print(f"steps: {', '.join(steps)}; --selftest")
        sys.exit(2)
    if "FLOW_DIR" not in os.environ:
        print("a step runs inside a flow: python flow.py run <flow>")
        sys.exit(2)
    job = Job(Path(os.environ["FLOW_DIR"]), Path(os.environ["FLOW_REPO"]), os.environ.get("FLOW_GOAL", ""),
              json.loads(os.environ.get("FLOW_VARS", "{}")))
    try:
        steps[name](job)
    except Left as end:
        print(end.text)
        if end.exit:
            print(f"EXIT: {end.exit}")
        sys.exit(end.code)
    except Exception as why:                       # a crash is no verdict: exit 1 would be read as the step's second exit
        import traceback
        at = traceback.extract_tb(why.__traceback__)[-1]
        print(f"BROKEN: {type(why).__name__}: {str(why)[:300]} ({Path(at.filename).name}:{at.lineno})")
        sys.exit(2)
    print("BROKEN: the step came to no verdict")
    sys.exit(2)


# ---- for the engines' selftests ------------------------------------------------------------------------------

class Bench:
    """A throwaway git repo and run folder; expect() runs a step and keeps what went otherwise than it should."""

    def __init__(self, name: str, files: dict, vars: dict | None = None, goal: str = ""):
        self.name, self.bad, self.tried = name, [], 0
        self.top = Path(tempfile.mkdtemp(prefix=f"{name} "))
        self.repo = self.top / "repo"
        self.repo.mkdir()
        git(self.repo, "init", "-q")
        self.write(files)
        self.commit("start")
        self.job = Job(self.top / "run", self.repo, goal, vars)

    def write(self, files: dict) -> None:
        for name, text in files.items():
            path = self.repo / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text, encoding="utf-8", newline="\n")

    def commit(self, message: str) -> str:
        git(self.repo, "add", "-A")
        git(self.repo, "-c", "user.name=works", "-c", "user.email=works@example.com", "commit", "-qm", message, "--no-gpg-sign")
        return git(self.repo, "rev-parse", "HEAD").strip()

    def expect(self, what: str, step, exit: str, says: str = "") -> str:
        """exit "" means the step must call the check broken."""
        self.tried += 1
        try:
            step(self.job)
            got, text = "(no verdict)", ""
        except Left as end:
            got, text = end.exit, end.text
        if got != exit or says not in text:
            self.bad.append(f"{what}: wanted {exit or 'BROKEN'} {says!r}, got {got or 'BROKEN'}: {text[-400:]}")
        return text

    def check(self, what: str, held: bool) -> None:
        self.tried += 1
        self.bad += [what] * (not held)

    def end(self) -> int:
        shutil.rmtree(self.top, ignore_errors=True)
        for line in self.bad:
            print("  " + line)
        print(f"{self.name.upper()} {'FAILED' if self.bad else 'OK'} ({self.tried} cases)")
        return 1 if self.bad else 0


def selftest() -> int:
    bench = Bench("workkit", {"a.py": "x = 1\n", "b.txt": "b\n"}, {"n": "3"})
    job = bench.job
    bench.check("a var is not read as its default's kind", job.var("n", 7) == 3 and job.var("m", 0.5) == 0.5)
    bench.expect("a var nobody gave", lambda j: j.var("target"), "", "--set target")
    job.save("x.json", "{")
    bench.expect("a file that is not JSON", lambda j: j.load("x.json"), "", "not JSON")
    job.save("x.json", [{"a": 1}, {"a": ""}])
    bench.expect("a row that lacks a key", lambda j: j.rows("x.json", "a"), "", "row 2: no a")
    bench.expect("freezing what is not there", lambda j: j.freeze(["none.py"]), "", "no such file")
    bench.write({"a.py": "x = 2\n"})
    with copy_of(bench.repo) as now, copy_of(bench.repo, "HEAD") as then:
        bench.check("a copy lost the uncommitted edit", (now / "a.py").read_text() == "x = 2\n")
        bench.check("a copy of HEAD has the uncommitted edit", (then / "a.py").read_text() == "x = 1\n")
    with tempfile.TemporaryDirectory(prefix="works-") as home:          # a machine whose git turns line ends, as Git for Windows does
        Path(home, ".gitconfig").write_text("[core]\n\tautocrlf = true\n", encoding="utf-8")
        kept = {k: os.environ.get(k) for k in ("HOME", "XDG_CONFIG_HOME")}
        os.environ.update(HOME=home, XDG_CONFIG_HOME=home)
        try:
            with copy_of(bench.repo) as now:
                bench.check("a copy's line ends are not the repo's", (now / "b.txt").read_bytes() == b"b\n")
        finally:
            for k, v in kept.items():
                os.environ.pop(k) if v is None else os.environ.__setitem__(k, v)
    bench.check("python3 is not run as this Python", sh("python3 -c \"print(41 + 1)\"", bench.repo)[1] == "42")
    bench.check("a slow command is not cut", sh("python -c \"import time; time.sleep(9)\"", bench.repo, 1)[0] == 124)
    bench.check("a command that only says its words is taken for a proof", hollow("echo all green", "all green") and not hollow("grep x a.py", "x"))
    bench.check("a word that is not English is lost", word_list("Почему dätä x") == ["почему", "dätä"])
    bench.check("two failures that differ in a number are called different", shape("Error at 0x7f: 12 of 40") == shape("Error at 0x99: 13 of 41"))
    return bench.end()


if __name__ == "__main__":
    main({}, selftest)
