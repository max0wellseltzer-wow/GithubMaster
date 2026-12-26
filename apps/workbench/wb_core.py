"""The workbench's floor: where it keeps things, how it runs a program with Claude walled off, and the safe copy
("the draft") every edit, test and experiment happens in. The person's own checkout is read, never written, until they
press Keep (a commit on a new branch) and then Bring in (a merge they asked for).

Kept outside every repo, in ~/.githubmaster/workbench/<repo>/ ($GHM_DATA moves it): draft/ (a git worktree), lanes/ (more of
them, for the dig), and the findings and experiments as JSON.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import signal
import site
import subprocess
import sys
import threading
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
GHM = HERE.parents[1]
DATA = Path(os.environ.get("GHM_DATA") or Path.home() / ".githubmaster") / "workbench"
SECRET = re.compile(r"(API_?KEY|TOKEN|SECRET|PASSWORD|PASSWD|CREDENTIAL|^ANTHROPIC|^CLAUDE|^OPENAI|^AWS_|_KEY$)", re.I)
NO_CLAUDE = "The workbench keeps Claude out: nothing here may spend usage."
OUTPUT = 400_000       # characters of a program's output kept


class Refused(Exception):
    """Something the person asked for that cannot be done; the message says why, in their words."""


# ---------------------------------------------------------------- the wall

def wall(data: Path) -> Path:
    """A folder put first on PATH, whose `claude` only says no."""
    door = data / "no-claude"
    if not (door / "claude.cmd").is_file():
        door.mkdir(parents=True, exist_ok=True)
        (door / "claude").write_text(f"#!/bin/sh\necho '{NO_CLAUDE}' >&2\nexit 1\n", encoding="utf-8", newline="\n")
        (door / "claude").chmod(0o755)
        (door / "claude.cmd").write_text(f"@echo {NO_CLAUDE} 1>&2\r\n@exit /b 1\r\n", encoding="utf-8", newline="")
    return door


def quiet_env(data: Path, more: dict | None = None) -> dict:
    """The environment of everything the workbench runs. No Claude: its command is a stand-in, its login folder is empty and
    every key-like variable is gone. No reach into the real home either: a broken guard under test, or a planted bug, that
    writes or deletes in "home" finds a spare one."""
    home = data / "home"
    (home / ".claude").mkdir(parents=True, exist_ok=True)
    gitconfig = home / ".gitconfig"
    if not gitconfig.is_file():
        gitconfig.write_text("[user]\n\tname = workbench\n\temail = workbench@example.invalid\n[init]\n\tdefaultBranch = main\n"
                             "[core]\n\tlongpaths = true\n[safe]\n\tdirectory = *\n", encoding="utf-8")
    env = {k: v for k, v in os.environ.items() if not SECRET.search(k) and not k.startswith("GIT_")}
    env.update(HOME=str(home), USERPROFILE=str(home), CLAUDE_CONFIG_DIR=str(home / ".claude"), GHM_DATA=str(home / ".githubmaster"),
               GH_CONFIG_DIR=str(home / "gh"), GIT_CONFIG_GLOBAL=str(gitconfig), GIT_TERMINAL_PROMPT="0", GHM_ASK_STUB="",
               PYTHONUSERBASE=site.getuserbase(), PYTHONIOENCODING="utf-8", PYTHONDONTWRITEBYTECODE="1",
               PATH=str(wall(data)) + os.pathsep + os.environ.get("PATH", ""))
    env.pop("GHM_HOME", None)
    env.update(more or {})
    return env


# ---------------------------------------------------------------- running a program

LIVE: dict[int, subprocess.Popen] = {}


def end_tree(job: subprocess.Popen) -> None:
    try:
        if os.name == "nt":
            subprocess.run(["taskkill", "/T", "/F", "/PID", str(job.pid)], capture_output=True)
        else:
            os.killpg(job.pid, signal.SIGKILL)
    except OSError:
        pass
    try:
        job.kill()
    except OSError:
        pass


def end_all() -> None:
    for job in list(LIVE.values()):
        end_tree(job)


def run(command: list | str, cwd: Path, env: dict, timeout: float = 120, given: str = "", stop: threading.Event | None = None) -> dict:
    """One program, its output whole (errors after it), its exit code and its seconds. Past `timeout`, or when `stop` is set, it
    is ended with everything it started. A string goes through the system's shell: only the person's own commands do."""
    began = time.perf_counter()
    apart = {"creationflags": 0x200} if os.name == "nt" else {"start_new_session": True}
    try:
        job = subprocess.Popen(command, cwd=cwd, env=env, shell=isinstance(command, str), stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                               stderr=subprocess.PIPE, text=True, encoding="utf-8", errors="replace", **apart)
    except OSError as error:
        return {"code": 127, "out": "", "err": str(error), "secs": 0.0, "late": False}
    LIVE[job.pid] = job
    late = threading.Event()
    over = threading.Event()

    def watch() -> None:
        end = began + timeout
        while not over.wait(0.1):
            if time.perf_counter() > end or (stop is not None and stop.is_set()):
                late.set()
                end_tree(job)
                return
    threading.Thread(target=watch, daemon=True).start()
    try:
        out, err = job.communicate(given)
    finally:
        over.set()
        LIVE.pop(job.pid, None)
    return {"code": job.returncode, "out": out[-OUTPUT:], "err": err[-OUTPUT:], "secs": round(time.perf_counter() - began, 3), "late": late.is_set()}


def git(top: Path, *args: str, check: bool = False, env: dict | None = None) -> str:
    done = subprocess.run(["git", "-c", "core.longpaths=true", "-c", "core.quotepath=off", "-C", str(top), *args], capture_output=True,
                          text=True, encoding="utf-8", errors="replace", stdin=subprocess.DEVNULL, env={**(env or os.environ), "GIT_OPTIONAL_LOCKS": "0"})
    if check and done.returncode:
        raise Refused((done.stderr or done.stdout).strip()[-1500:] or f"git {args[0]} failed")
    return done.stdout


# ---------------------------------------------------------------- small files

def load(path: Path, empty):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return empty


def save(path: Path, thing) -> None:
    """Whole or not at all: a reader, or a power cut, never meets half a file."""
    path.parent.mkdir(parents=True, exist_ok=True)
    spare = path.with_name(f"{path.name}.{os.getpid()}.{threading.get_ident()}.new")
    spare.write_text(json.dumps(thing), encoding="utf-8")
    for turn in range(20):
        try:
            os.replace(spare, path)
            return
        except PermissionError:           # Windows: another reader holds it this instant
            time.sleep(0.05 * (turn + 1))
    spare.unlink(missing_ok=True)
    raise Refused(f"{path.name} could not be saved: another program is holding it open.")


def plain_text(path: Path) -> tuple[str, str]:
    """A file's text with plain newlines, and the newline it uses."""
    raw = path.read_bytes().decode("utf-8")
    return raw.replace("\r\n", "\n"), "\r\n" if "\r\n" in raw else "\n"


def write_text(path: Path, text: str, newline: str = "\n") -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(text.replace("\r\n", "\n").replace("\n", newline).encode("utf-8"))


def only_one(folder: Path):
    """Two workbenches on one repo would write over each other. Holds the folder until this program ends; None if it is held."""
    folder.mkdir(parents=True, exist_ok=True)
    held = open(folder / "open.lock", "a+b")
    try:
        if os.name == "nt":
            import msvcrt
            held.seek(0)
            msvcrt.locking(held.fileno(), msvcrt.LK_NBLCK, 1)
        else:
            import fcntl
            fcntl.flock(held, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        held.close()
        return None
    return held


# ---------------------------------------------------------------- a repo and its draft

class Repo:
    """One git repo the person works on: its own checkout (root), its workbench folder (data) and its draft."""

    def __init__(self, folder: str | Path):
        start = Path(folder).expanduser()
        if not start.is_dir():
            raise Refused(f"There is no folder {folder}.")
        top = git(start, "rev-parse", "--show-toplevel").strip()
        if not top:
            raise Refused(f"{folder} is not a git repo. The workbench needs git, to keep your own files safe while you try things.")
        self.root = Path(top).resolve()
        if not git(self.root, "rev-parse", "--verify", "HEAD").strip():
            raise Refused(f"{self.root} has no commits yet. Make one, then open it here.")
        mark = hashlib.sha256(os.path.normcase(str(self.root)).encode("utf-8")).hexdigest()[:6]
        self.name = self.root.name
        self.data = DATA / f"{re.sub(r'[^A-Za-z0-9._-]', '-', self.name)[:30]}-{mark}"
        self.draft = self.data / "draft"
        self.is_ghm = (self.root / "loadout" / "settings_merge.py").is_file()
        self.lock = threading.RLock()

    # -- worktrees

    def worktree(self, folder: Path) -> None:
        """A detached copy of the last commit. No hook of the repo runs for it."""
        if (folder / ".git").is_file() and git(folder, "rev-parse", "HEAD").strip():
            return
        git(self.root, "worktree", "prune")
        if folder.exists():
            shutil.rmtree(folder, ignore_errors=True)
        folder.parent.mkdir(parents=True, exist_ok=True)
        git(self.root, "-c", f"core.hooksPath={self.data / 'none'}", "worktree", "add", "--detach", "--force", str(folder), "HEAD", check=True)

    def still(self, folder: Path, *args: str) -> str:
        """git in a worktree of ours, with the repo's hooks off."""
        return git(folder, "-c", f"core.hooksPath={self.data / 'none'}", *args, check=True)

    def open(self) -> dict:
        """The draft, made if missing. A draft with no edits follows the repo's newest commit; one with edits stays put."""
        with self.lock:
            self.worktree(self.draft)
            head, base = git(self.root, "rev-parse", "HEAD").strip(), git(self.draft, "rev-parse", "HEAD").strip()
            changed = self.changed()
            if head != base and all(self.before(rel, head, self.root) == self.now(rel) for rel in changed):     # none, or all in the project already
                save(self.mine, [])
                changed = []
                self.still(self.draft, "checkout", "--detach", "--force", head)
                base = head
            unsaved = [line for line in git(self.root, "status", "--porcelain", "--untracked-files=no").splitlines() if line.strip()]
            return {"name": self.name, "root": str(self.root), "ghm": self.is_ghm, "draft": str(self.draft), "behind": head != base,
                    "changed": changed, "uncommitted": len(unsaved), "branch": git(self.root, "branch", "--show-current").strip() or "no branch"}

    # -- the person's edits: every tracked file that differs (they may edit the draft in another program too), and the new files
    #    they made here. A stray new file a test drops in the draft is not theirs.

    @property
    def mine(self) -> Path:
        return self.data / "edited.json"

    def changed(self) -> list[str]:
        out = []
        for rel in sorted({*load(self.mine, []), *git(self.draft, "diff", "--name-only", "HEAD").splitlines()}):
            if self.before(rel) != self.now(rel):
                out.append(rel)
        return out

    def now(self, rel: str) -> str | None:
        """The file as the draft has it, None when it is not there or not text."""
        try:
            return plain_text(self.draft / rel)[0]
        except (OSError, UnicodeDecodeError):
            return None

    def before(self, rel: str, commit: str = "HEAD", folder: Path | None = None) -> str | None:
        """The file as it was before any edit (or in another commit), None when it was not there."""
        done = subprocess.run(["git", "-C", str(folder or self.draft), "show", f"{commit}:{rel}"], capture_output=True, stdin=subprocess.DEVNULL)
        return done.stdout.decode("utf-8", "replace").replace("\r\n", "\n") if done.returncode == 0 else None

    def inside(self, rel: str, folder: Path | None = None) -> Path:
        base = (folder or self.draft).resolve()
        path = (base / rel).resolve()
        if base not in path.parents or ".git" in path.relative_to(base).parts:
            raise Refused(f"{rel} is not a file of this repo.")
        return path

    def read(self, rel: str) -> dict:
        path = self.inside(rel)
        try:
            text = plain_text(path)[0]
        except FileNotFoundError:
            raise Refused(f"{rel} is not in the draft.") from None
        except UnicodeDecodeError:
            raise Refused(f"{rel} is not a text file.") from None
        return {"path": rel, "text": text, "changed": text != self.before(rel)}

    def write(self, rel: str, text: str) -> None:
        with self.lock:
            path = self.inside(rel)
            newline = "\n"
            if path.is_file():
                try:
                    newline = plain_text(path)[1]
                except UnicodeDecodeError:
                    raise Refused(f"{rel} is not a text file.") from None
            write_text(path, text, newline)
            save(self.mine, sorted({*load(self.mine, []), path.relative_to(self.draft.resolve()).as_posix()}))

    def undo(self, rel: str) -> None:
        """One file back as it was."""
        with self.lock:
            path = self.inside(rel)
            if self.before(rel) is None:
                path.unlink(missing_ok=True)
            else:
                self.still(self.draft, "checkout", "HEAD", "--", rel)
            save(self.mine, [r for r in load(self.mine, []) if r != rel])

    def throw_away(self) -> None:
        """Every edit gone, and whatever tests left behind: the draft is the repo's newest commit again."""
        with self.lock:
            self.still(self.draft, "checkout", "--detach", "--force", git(self.root, "rev-parse", "HEAD").strip())
            self.still(self.draft, "clean", "-fdq")
            save(self.mine, [])

    def diff(self) -> str:
        import difflib
        out = []
        for rel in self.changed():
            was = (self.before(rel) or "").splitlines()
            path = self.draft / rel
            now = plain_text(path)[0].splitlines() if path.is_file() else []
            out += [*difflib.unified_diff(was, now, f"before/{rel}", f"after/{rel}", lineterm="", n=2)]
        return "\n".join(out)

    def who(self) -> dict:
        """The name and email git signs this repo's commits with; "" for one it does not have."""
        return {key: git(self.root, "config", f"user.{key}").strip() for key in ("name", "email")}

    def sign_as(self, name: str, email: str) -> None:
        """Told to git for this repo alone."""
        name, email = " ".join(name.split()), email.strip()
        if not name or not re.fullmatch(r"[^\s@<>]+@[^\s@<>]+", email):
            raise Refused("Git needs a name and an email address, like Sam and sam@example.com.")
        for key, value in (("name", name), ("email", email)):
            git(self.root, "config", f"user.{key}", value, check=True)

    def keep(self, message: str, stop: threading.Event | None = None) -> dict:
        """The edits as one commit on a new branch. The repo's own commit hooks run and may refuse; then nothing is lost and
        the draft stays as it is. The person's checkout and its branch are not touched, and nothing is pushed."""
        with self.lock:
            changed = self.changed()
            message = " ".join(message.split())
            if not changed:
                raise Refused("There is nothing to keep: the draft has no edits.")
            if not message:
                raise Refused("Say in a few words what you changed, so you can find it again.")
            if not all(self.who().values()):
                raise Refused("Git does not know who you are yet. Give it a name and an email first; it writes them on what you keep.")
            slug = "-".join(re.findall(r"[a-z0-9]+", message.lower())[:5]) or "change"
            stem = branch = f"workbench/{time.strftime('%m%d')}-{slug}"
            taken, n = set(git(self.root, "branch", "--format=%(refname:short)").split()), 2
            while branch in taken:
                branch, n = f"{stem}-{n}", n + 1
            base = git(self.draft, "rev-parse", "HEAD").strip()
            self.still(self.draft, "reset", "-q")
            self.still(self.draft, "add", "-A", "--", *changed)
            env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_") or k.startswith(("GIT_AUTHOR", "GIT_COMMITTER"))}
            env["PATH"] = str(wall(self.data)) + os.pathsep + env.get("PATH", "")          # a commit hook may not call Claude either
            said = run(["git", "-c", "core.longpaths=true", "commit", "-m", message], self.draft, env, timeout=3600, stop=stop)
            if said["code"]:
                self.still(self.draft, "reset", "-q")
                raise Refused("Not kept: this repo's own checks said no. Your edits are still in the draft.\n\n" + (said["out"] + said["err"]).strip()[-3000:])
            made = git(self.draft, "rev-parse", "HEAD").strip()
            git(self.root, "branch", branch, made, check=True)
            self.still(self.draft, "checkout", "--detach", "--force", git(self.root, "rev-parse", "HEAD").strip() or base)
            save(self.mine, [])
            kept = load(self.data / "kept.json", [])
            save(self.data / "kept.json", [{"branch": branch, "message": message, "files": changed, "when": time.time()}, *kept][:200])
            return {"branch": branch, "files": changed}

    def bring_in(self, branch: str) -> dict:
        """The one act on the person's own checkout, asked for by them: merge a kept branch. Refused when files there are
        uncommitted; a merge that conflicts is taken back whole."""
        if branch not in [k["branch"] for k in load(self.data / "kept.json", [])]:
            raise Refused("Only a branch you kept here can be brought in.")
        if [x for x in git(self.root, "status", "--porcelain", "--untracked-files=no").splitlines() if x.strip()]:
            raise Refused("Your project has files that are not committed. Commit them first, so nothing gets mixed up.")
        was = git(self.root, "rev-parse", "HEAD").strip()
        done = subprocess.run(["git", "-C", str(self.root), "merge", "--no-edit", branch], capture_output=True, text=True, encoding="utf-8",
                              errors="replace", stdin=subprocess.DEVNULL)
        if done.returncode:
            subprocess.run(["git", "-C", str(self.root), "merge", "--abort"], capture_output=True)
            raise Refused("Not brought in, and your project is as it was.\n\n" + (done.stdout + done.stderr).strip()[-2000:])
        now = git(self.root, "rev-parse", "HEAD").strip()
        self.noted(branch, {"was": was, "now": now} if now != was else None)
        return {"into": git(self.root, "branch", "--show-current").strip()}

    def noted(self, branch: str, brought: dict | None) -> None:
        kept = load(self.data / "kept.json", [])
        save(self.data / "kept.json", [{**k, "brought": brought} if k["branch"] == branch else k for k in kept])

    def kept(self) -> list[dict]:
        """What was kept, newest first. `back`: it was brought in and nothing has been committed since, so it can be taken back."""
        head = git(self.root, "rev-parse", "HEAD").strip()
        return [{**k, "back": bool(k.get("brought")) and k["brought"]["now"] == head} for k in load(self.data / "kept.json", [])[:20]]

    def take_back(self, branch: str) -> dict:
        """The project as it was before a Bring in. Only while that is the last thing that happened to it; git itself refuses
        when an uncommitted file is in the way. The kept branch stays."""
        row = next((k for k in self.kept() if k["branch"] == branch), None)
        if not row or not row["back"]:
            raise Refused("This can't be taken back here any more: your project has moved on since you brought it in.")
        git(self.root, "reset", "--keep", row["brought"]["was"], check=True)
        self.noted(branch, None)
        return {}

    # -- programs

    def python(self) -> str:
        """The repo's own Python when it has one, else the one running this."""
        for spot in (".venv/Scripts/python.exe", "venv/Scripts/python.exe", ".venv/bin/python", "venv/bin/python"):
            if (self.root / spot).is_file():
                return str(self.root / spot)
        return sys.executable

    def env(self, folder: Path) -> dict:
        ahead = [str(folder), *([str(folder / "src")] if (folder / "src").is_dir() else [])]
        return quiet_env(self.data, {} if self.is_ghm else {"PYTHONPATH": os.pathsep.join(ahead)})

    def lane(self, n: int) -> Path:
        """Copy number n for the dig: the draft's commit with the draft's edits on it."""
        folder = self.data / "lanes" / str(n)
        with self.lock:
            self.worktree(folder)
            self.still(folder, "checkout", "--detach", "--force", git(self.draft, "rev-parse", "HEAD").strip())
            self.still(folder, "clean", "-fdq")
            for rel in self.changed():
                if (self.draft / rel).is_file():
                    (folder / rel).parent.mkdir(parents=True, exist_ok=True)
                    shutil.copyfile(self.draft / rel, folder / rel)
                else:
                    (folder / rel).unlink(missing_ok=True)
        return folder
