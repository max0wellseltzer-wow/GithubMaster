"""The workbench: deep work on a repo by hand, in the browser, with no Claude usage at all.

    python apps/workbench/workbench.py [<folder>]                  open it on a git repo (default: this one)
    python apps/workbench/workbench.py dig <folder> --minutes 480  the long hunt alone, no page: for a night
                                                                   (a folder inside a repo: only the parts in it)
    python apps/workbench/workbench.py itself --minutes 480        the same hunt in the workbench's own code; what its tests
                                                                   miss goes on its front page (missed.json)
    python apps/workbench/workbench.py forget <folder> [--yes]     take away its copies and notes of a repo (never the repo, nor kept branches)
    python apps/workbench/workbench.py --selftest

Hunt finds problems, Change edits a part in a safe copy and tests it, Experiment runs two versions side by side. Everything is
Python's standard library and git. The page is served to this PC only (127.0.0.1), and every call needs the key in its address.
"""
from __future__ import annotations

import argparse
import http.server
import json
import os
import secrets
import shutil
import subprocess
import sys
import threading
import time
import traceback
import urllib.error
import urllib.request
import webbrowser
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import wb_core  # noqa: E402
import wb_hunt  # noqa: E402
import wb_itself  # noqa: E402
import wb_lab  # noqa: E402
import wb_parts  # noqa: E402
from wb_core import GHM, HERE, Refused, Repo, load, run, save  # noqa: E402

PORT = 8777
KINDS = {".html": "text/html; charset=utf-8", ".js": "text/javascript; charset=utf-8", ".css": "text/css; charset=utf-8", ".svg": "image/svg+xml"}
LONG = ("open", "quick", "dig", "experiment")            # one of these at a time: two would spoil each other's timing


class Job:
    def __init__(self, kind: str, work):
        self.id, self.kind, self.stop, self.began = secrets.token_hex(6), kind, threading.Event(), time.time()
        self.at, self.of, self.says, self.sums, self.result, self.error, self.done = 0, 0, "", {}, None, "", False
        self.thread = threading.Thread(target=self.go, args=(work,), daemon=True)
        self.thread.start()

    def tell(self, at: int, of: int, says: str, sums: dict | None = None) -> None:
        self.at, self.of, self.says, self.sums = at, of, says, sums or self.sums

    def go(self, work) -> None:
        try:
            self.result = work(self)
        except Refused as no:
            self.error = str(no)
        except Exception as fault:                       # shown on the page and in the window it was started from
            traceback.print_exc()
            self.error = f"Something broke in the workbench itself: {type(fault).__name__}: {fault}"
        self.done = True

    def told(self) -> dict:
        return {"id": self.id, "kind": self.kind, "at": self.at, "of": self.of, "says": self.says, "sums": self.sums, "done": self.done, "error": self.error,
                "stopping": self.stop.is_set(), "secs": round(time.time() - self.began, 1), "result": self.result if self.done else None}


class Bench:
    """What the page can ask for. Each public method is one call: /api/<name>, its arguments the JSON sent."""

    def __init__(self, folder: Path):
        self.first, self.repo, self.held, self.parts, self.book, self.stale = str(folder), None, None, {}, None, False
        self.jobs: dict[str, Job] = {}

    # -- one repo open at a time

    def hello(self) -> dict:
        recent = [r for r in load(wb_core.DATA / "recent.json", []) if Path(r).is_dir()]
        for line in self.tracked():
            if line not in recent:
                recent.append(line)
        return {"first": str(self.repo.root) if self.repo else self.first, "recent": recent[:20], "running": [j.told() for j in self.jobs.values() if not j.done]}

    @staticmethod
    def tracked() -> list[str]:
        """The folders `ghm list` knows."""
        try:
            rows = (wb_core.DATA.parent / "workspaces.txt").read_text(encoding="utf-8").splitlines()
        except OSError:
            return []
        return [r.strip() for r in rows if r.strip() and Path(r.strip()).is_dir()]

    def open(self, folder: str) -> dict:
        def work(job: Job) -> dict:
            job.tell(0, 0, "Opening")
            repo = Repo(folder)
            if not self.repo or repo.root != self.repo.root:
                held = wb_core.only_one(repo.data)
                if held is None:
                    raise Refused(f"{repo.name} is already open in another workbench on this PC, or a dig is running on it.")
                if self.held:
                    self.held.close()
                self.held = held
            else:
                repo = self.repo
            job.tell(0, 0, "Making your safe copy" if not repo.draft.is_dir() else "Checking your safe copy")
            repo.open()
            job.tell(0, 0, "Reading every part. The first time takes a while.")
            parts = wb_parts.scan(repo)
            self.repo, self.parts, self.book, self.stale = repo, parts, wb_hunt.Book(repo), False
            wb_itself.take_in(self.book, repo)
            root = str(repo.root)
            save(wb_core.DATA / "recent.json", [root, *(r for r in load(wb_core.DATA / "recent.json", []) if r != root)][:12])
            return self.state()
        if self.repo and os.path.normcase(str(self.repo.root)) == os.path.normcase(str(Path(folder).expanduser())) and any(not j.done and j.kind in LONG for j in self.jobs.values()):
            return self.start("again", lambda job: self.state())         # the page was loaded anew while a dig goes on
        return self.start("open", work)

    def state(self) -> dict:
        repo = self.need()
        info = repo.open()
        slim = ("path", "name", "block", "does", "heat", "test", "changes", "fixes", "last", "lines", "stacks", "is_test", "kind", "piece", "broken")
        return {**info, "parts": [{k: p[k] for k in slim} for p in sorted(self.parts.values(), key=lambda p: -p["heat"])], "looked": bool(self.book.found or self.book.said),
                "kept": repo.kept(), "who": repo.who(), "editor": bool(shutil.which("code"))}

    def need(self) -> Repo:
        if not self.repo:
            raise Refused("Open a repo first.")
        return self.repo

    def fresh(self) -> dict:
        if self.stale:
            self.stale = False
            self.parts = wb_parts.scan(self.need())
        return self.parts

    def one(self, path: str) -> dict:
        self.need()
        part = self.parts.get(path) or self.fresh().get(path)
        if part is None:
            raise Refused(f"{path} is not one of the parts.")
        return part

    # -- jobs

    def start(self, kind: str, work) -> dict:
        busy = next((j for j in self.jobs.values() if not j.done and j.kind in LONG), None)
        if kind in LONG and busy:
            raise Refused({"dig": "The dig is running", "experiment": "An experiment is running", "quick": "The quick look is running", "open": "A repo is being opened"}[busy.kind]
                          + ". Stop it, or wait for it to end.")
        for old in [j for j in self.jobs.values() if j.done and time.time() - j.began > 3600]:
            self.jobs.pop(old.id, None)
        job = Job(kind, work)
        self.jobs[job.id] = job
        return {"job": job.id}

    def job(self, id: str, stop: bool = False) -> dict:
        found = self.jobs.get(id)
        if not found:
            raise Refused("That run is over and gone.")
        if stop:
            found.stop.set()
        return found.told()

    # -- Change

    def part(self, path: str) -> dict:
        part, repo = self.one(path), self.need()
        file = repo.read(path)
        named = lambda rows: [[p, self.parts[p]["name"], how, self.parts[p]["does"]] for p, how in rows if p in self.parts]      # noqa: E731
        return {**part, **file, "uses": named(part["uses"]), "used_by": named(part["used_by"]), "dials": wb_lab.dials(file["text"]) if part["kind"] == "python" else [],
                "findings": [f for f in self.book.rows(self.parts) if f["path"] == path and not f["said"]], "changed_files": repo.changed()}

    def write(self, path: str, text: str, new: bool = False) -> dict:
        repo = self.need()
        if new and repo.inside(path).exists():
            raise Refused(f"{path} is there already.")
        repo.write(path, text)
        self.stale = True
        if new:
            self.fresh()
            if path not in self.parts:
                raise Refused(f"{path} was made, but it is not a kind of file the workbench lists as a part.")
        return {"changed": repo.changed()}

    def undo(self, path: str) -> dict:
        self.need().undo(path)
        self.stale = True
        return {"changed": self.repo.changed()}

    def throw_away(self) -> dict:
        self.need().throw_away()
        self.stale = True
        self.fresh()
        return self.state()

    def diff(self) -> dict:
        return {"text": self.need().diff()}

    def keep(self, message: str) -> dict:
        def work(job: Job) -> dict:
            job.tell(0, 0, "Saving it. This repo's own checks may take a while.")
            return self.need().keep(message, job.stop)
        return self.start("keep", work)

    def bring_in(self, branch: str) -> dict:
        return self.need().bring_in(branch)

    def take_back(self, branch: str) -> dict:
        return self.need().take_back(branch)

    def sign_as(self, name: str, email: str) -> dict:
        self.need().sign_as(name, email)
        return self.need().who()

    def editor(self, path: str, line: int = 1) -> dict:
        """The draft's file in VS Code when it is here, else in whatever Windows opens it with."""
        file, code = self.need().inside(path), shutil.which("code")
        if code:
            subprocess.Popen([code, "-g", f"{file}:{int(line)}"], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        else:
            raise Refused(f"VS Code's `code` command is not on this PC. The file is here: {file}")
        return {"opened": str(file)}

    def test(self, path: str) -> dict:
        self.one(path)

        def work(job: Job) -> dict:
            part = self.fresh().get(path) or self.one(path)
            job.tell(0, 0, f"Running {part['test'] or 'nothing'}")
            got = wb_hunt.run_its_test(self.repo, part, self.repo.draft, 900, job.stop)
            return {"ok": got["code"] == 0, "secs": got["secs"], "output": wb_hunt.tail(got, 20000), "late": got["late"], "test": part["test"]}
        return self.start("test", work)

    def watch(self, path: str) -> dict:
        """The part's test, with what went into each of its functions and what came out."""
        def work(job: Job) -> dict:
            part, repo = self.fresh().get(path) or self.one(path), self.repo
            command, name = wb_parts.test_of(repo, part)
            if not command:
                raise Refused("Nothing tests this part yet, so there is nothing to watch. You can still try a line of your own.")
            job.tell(0, 0, f"Running {name}")
            out = repo.data / "watched.json"
            out.unlink(missing_ok=True)
            words = command[3:] if command[2] == path else command[2:]
            got = run([command[0], "-B", str(HERE / "wb_watch.py"), "run", str(out), path, "--", *words], repo.draft, repo.env(repo.draft), 300, stop=job.stop)
            seen = load(out, None)
            if seen is None:
                raise Refused("It ended before anything could be written down.\n\n" + wb_hunt.tail(got, 1500))
            return {**seen, "secs": got["secs"], "output": wb_hunt.tail(got, 4000)}
        return self.start("watch", work)

    def line(self, path: str, line: str) -> dict:
        """One line of the person's own, asked of the part as the draft has it."""
        def work(job: Job) -> dict:
            repo = self.repo
            self.one(path)
            if not path.endswith(".py"):
                raise Refused("Only Python parts can be asked a line.")
            out = repo.data / "line.json"
            out.unlink(missing_ok=True)
            got = run([repo.python(), "-B", str(HERE / "wb_watch.py"), "line", str(out), path, line], repo.draft, repo.env(repo.draft), 120, stop=job.stop)
            return {"answer": load(out, None), "printed": got["out"][-5000:], "error": got["err"][-3000:] if got["code"] else "", "secs": got["secs"]}
        return self.start("line", work)

    # -- Hunt

    def findings(self) -> dict:
        self.need()
        return {"rows": self.book.rows(self.parts), "dug": self.dug(), "tested": sum(1 for p in self.parts.values() if p["test"] and not p["is_test"])}

    def dug(self) -> dict:
        rows = [d for p, d in self.book.dug.items() if p in self.parts]
        return {"parts": len(rows), "tried": sum(d["tried"] for d in rows), "caught": sum(d["caught"] for d in rows)}

    def quick(self) -> dict:
        def work(job: Job) -> dict:
            rows = wb_hunt.quick(self.need(), self.fresh(), job.tell)
            self.book.sweep(wb_hunt.QUICK, rows)
            return {"found": len(rows)}
        return self.start("quick", work)

    def dig(self, minutes: float, path: str = "") -> dict:
        self.need()
        minutes = max(1.0, min(1440.0, float(minutes)))
        return self.start("dig", lambda job: wb_hunt.dig(self.repo, self.fresh(), self.book, minutes, job.stop, job.tell, path, 40 if path in self.parts else wb_hunt.AT_ONCE))

    def itself(self) -> dict:
        """What the workbench's own tests missed in the workbench, for the front page of whatever repo is open."""
        self.need()
        return wb_itself.told(self.book, self.parts)

    def mark(self, id: str, word: str) -> dict:
        self.need()
        self.book.mark(id, word)
        return {}

    def again(self, id: str) -> dict:
        return self.start("again", lambda job: wb_hunt.again(self.need(), self.fresh(), self.book, id, job.stop))

    # -- Experiment

    def lab(self) -> dict:
        repo = self.need()
        return {"stacks": wb_lab.setups_here(repo.draft) if repo.is_ghm else [], "past": load(repo.data / "experiments.json", [])[:60], "changed": repo.changed()}

    def experiment(self, plan: dict) -> dict:
        self.need()
        return self.start("experiment", lambda job: wb_lab.experiment(self.repo, self.fresh(), plan, job.stop, job.tell))

    def forget(self, id: str) -> dict:
        path = self.need().data / "experiments.json"
        save(path, [e for e in load(path, []) if e["id"] != id])
        return {}


CALLS = {n for n in vars(Bench) if not n.startswith("_")} - {"start", "need", "fresh", "one", "dug", "tracked"}


# ---------------------------------------------------------------- the door

def door(bench: Bench, key: str):
    class Door(http.server.BaseHTTPRequestHandler):
        timeout = 60
        log_message = staticmethod(lambda *_: None)      # quiet: the window shows the address, not every request

        def answer(self, code: int, body: bytes, kind: str = "application/json") -> None:
            self.send_response(code)
            for name, value in (("Content-Type", kind), ("Content-Length", str(len(body))), ("Cache-Control", "no-store"), ("X-Content-Type-Options", "nosniff"),
                                ("Referrer-Policy", "no-referrer"), ("X-Frame-Options", "DENY"), ("Content-Security-Policy", "default-src 'self'; style-src 'self' 'unsafe-inline'")):
                self.send_header(name, value)
            self.end_headers()
            self.wfile.write(body)

        def here(self) -> bool:
            """Asked for by this PC's own name: a web page elsewhere that points its name at this PC is not let in."""
            return (self.headers.get("Host") or "").rsplit(":", 1)[0] in ("127.0.0.1", "localhost")

        def page(self) -> None:
            name = self.path.split("?")[0].lstrip("/") or "index.html"
            file = HERE / "page" / name
            if not self.here() or "/" in name or "\\" in name or file.suffix not in KINDS or not file.is_file():
                return self.answer(404, b"{}")
            self.answer(200, file.read_bytes(), KINDS[file.suffix])

        def call(self) -> None:
            name = self.path.removeprefix("/api/")
            if not self.here() or not secrets.compare_digest((self.headers.get("X-Workbench") or "").encode("utf-8", "replace"), key.encode()):
                return self.answer(401, json.dumps({"error": "Open the workbench from its own window: this page has no key."}).encode())
            try:
                size = int(self.headers.get("Content-Length") or 0)
                if not 0 <= size <= 8_000_000:
                    return self.answer(413, json.dumps({"error": "That is too big to send."}).encode())
                given = json.loads(self.rfile.read(size) or b"{}")
                if name not in CALLS or not isinstance(given, dict):
                    return self.answer(404, json.dumps({"error": f"There is no {name}."}).encode())
                body, code = getattr(bench, name)(**given), 200
            except Refused as no:
                body, code = {"error": str(no)}, 400
            except (TypeError, ValueError) as wrong:
                body, code = {"error": f"The page asked in a way the workbench does not know: {wrong}"}, 400
            except Exception as fault:
                traceback.print_exc()
                body, code = {"error": f"Something broke in the workbench itself: {type(fault).__name__}: {fault}"}, 500
            self.answer(code, json.dumps(body, default=str).encode())

        do_GET = page
        do_POST = call
    return Door


def ask(port: int, key: str, name: str, **given) -> dict:
    request = urllib.request.Request(f"http://127.0.0.1:{port}/api/{name}", json.dumps(given).encode(), {"X-Workbench": key})
    try:
        with urllib.request.build_opener(urllib.request.ProxyHandler({})).open(request, timeout=30) as got:
            return json.loads(got.read())
    except urllib.error.HTTPError as no:
        return {**json.loads(no.read() or b"{}"), "status": no.code}


def serve(folder: Path, port: int, show: bool) -> int:
    note = wb_core.DATA / "running.json"
    there = load(note, {})
    if there:
        try:                                             # it is open already: show that one
            if "first" in ask(there["port"], there["key"], "hello"):
                address = f"http://127.0.0.1:{there['port']}/#key={there['key']}"
                print(f"The workbench is already open: {address}")
                if show:
                    webbrowser.open(address)
                return 0
        except (OSError, KeyError, ValueError):
            pass
    key, bench = secrets.token_urlsafe(24), Bench(folder)
    for spot in (port, 0):
        try:
            server = http.server.ThreadingHTTPServer(("127.0.0.1", spot), door(bench, key))
            break
        except OSError:
            if not spot:
                raise
    port = server.server_address[1]
    save(note, {"port": port, "key": key})
    if os.name != "nt":
        note.chmod(0o600)
    address = f"http://127.0.0.1:{port}/#key={key}"
    print(f"The workbench is open in your browser. If it is not, go to:\n\n  {address}\n\nNothing here uses Claude. Keep this window open while you work; closing it stops everything.", flush=True)
    if show:
        webbrowser.open(address)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        for job in bench.jobs.values():
            job.stop.set()
        for job in list(bench.jobs.values()):            # a dig puts its planted bug back and saves before it goes
            job.thread.join(10)
        wb_core.end_all()
        note.unlink(missing_ok=True)
    return 0


def dig_alone(folder: Path, minutes: float, itself: bool = False) -> int:
    repo = Repo(folder)
    inside = folder.expanduser().resolve()
    only = inside.relative_to(repo.root).as_posix() if inside != repo.root else ""
    held = wb_core.only_one(repo.data)
    if held is None:
        raise Refused(f"{repo.name} is open in the workbench. Start the dig there, or close it first.")
    repo.open()
    print(f"Reading {repo.name}...", flush=True)
    parts, stop = wb_parts.scan(repo), threading.Event()
    book = wb_hunt.Book(repo)
    if itself:
        wb_itself.take_in(book, repo)
    if not only:
        book.sweep(wb_hunt.QUICK, wb_hunt.quick(repo, parts))
    done: list = []

    def work() -> None:
        try:
            done.append(wb_hunt.dig(repo, parts, book, minutes, stop, lambda at, of, says, *_: print(f"  {at}/{of}  {says}", flush=True), only))
        except Exception as fault:
            done.append(fault)
    crew = threading.Thread(target=work)
    crew.start()
    try:
        while crew.is_alive():
            crew.join(0.5)
    except KeyboardInterrupt:
        print("Stopping. What was found is kept.", flush=True)
        stop.set()
        crew.join()
    if isinstance(done[0], Exception):
        raise done[0]
    got = done[0]
    print(f"\n{got['parts']} parts dug, {got['tried']} bugs planted, {got['caught']} caught, {got['found']} new findings. Open the workbench to see them.")
    if itself:
        all_told = wb_itself.write(book)
        print(f"In all, {all_told['found']} of {all_told['tried']} bugs planted in the workbench got past its own tests. They are on its front page now, from {wb_itself.RECORD}.")
    return 0


def forget(folder: Path, sure: bool) -> int:
    repo = Repo(folder)
    if not repo.data.is_dir():
        print(f"The workbench keeps nothing of {repo.name}.")
        return 0
    held = wb_core.only_one(repo.data)
    if held is None:
        raise Refused(f"{repo.name} is open in the workbench. Close it first.")
    edits = repo.changed() if (repo.draft / ".git").is_file() else []
    print(f"{'Taking away' if sure else 'Would take away'} {repo.data}: the draft{f' with {len(edits)} unkept edits' if edits else ''}, the spare copies, the findings and the experiments.")
    if not sure:
        print("Nothing was changed. Add --yes to do it.")
        return 0
    held.close()
    shutil.rmtree(repo.data, ignore_errors=True)
    wb_core.git(repo.root, "worktree", "prune")
    print("Done. Your project and every branch you kept are as they were.")
    return 0


def main(argv: list | None = None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    if argv[:1] == ["--selftest"]:
        import wb_selftest
        return wb_selftest.main()
    ap = argparse.ArgumentParser(prog="workbench", description=__doc__.split("\n\n")[0], epilog="dig <folder> --minutes N | itself --minutes N | forget <folder> [--yes] | --selftest")
    verb = argv.pop(0) if argv[:1] in (["dig"], ["itself"], ["forget"]) else ""
    if verb != "itself":
        ap.add_argument("folder", nargs="?", default=str(GHM))
    if verb in ("dig", "itself"):
        ap.add_argument("--minutes", type=float, default=60)
    elif verb == "forget":
        ap.add_argument("--yes", action="store_true")
    else:
        ap.add_argument("--port", type=int, default=PORT)
        ap.add_argument("--no-browser", action="store_true", help="print the address and open nothing")
    given = ap.parse_args(argv)
    try:
        if not shutil.which("git"):
            raise Refused("The workbench needs git, and it is not on this PC.")
        if verb == "dig":
            return dig_alone(Path(given.folder), given.minutes)
        if verb == "itself":
            return dig_alone(HERE, given.minutes, itself=True)
        if verb == "forget":
            return forget(Path(given.folder), given.yes)
        return serve(Path(given.folder).resolve(), given.port, not given.no_browser)
    except Refused as no:
        print(f"REFUSED: {no}")
        return 1


if __name__ == "__main__":
    sys.exit(main())
