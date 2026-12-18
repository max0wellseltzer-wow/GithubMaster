"""Make one copy ready for the ship task (systems ticket 02): run by benchGHM in the copy (a question's `setup`),
after the arm, before the session. `hand` or `tool` names the arm of the ticket; `tool` alone gets breath.ship.

The copy becomes: a small repo with one commit on master, a bare `origin` of its own beside the copy (so runs never
share a remote), the session branch work/greeting checked out, and the change to ship left uncommitted (app.py
changed, test_app.py new), with two files that must not be shipped (notes.txt changed, scratch.log new).
What the grade compares against goes to <git folder>/ship-expected.json."""
import hashlib
import json
import shutil
import subprocess
import sys
from pathlib import Path

GHM = Path(__file__).resolve().parents[5]


def git(*args):
    subprocess.run(["git", *args], check=True, capture_output=True, text=True)


def main(arm: str) -> int:
    top = Path.cwd()
    origin = top.parent / f"{top.name}-origin.git"
    shutil.rmtree(origin, ignore_errors=True)
    shutil.rmtree(top / ".git", ignore_errors=True)
    (top / "app.py").write_text('"""A small app."""\n\n\ndef add(a, b):\n    return a + b\n', encoding="utf-8")
    (top / "README.md").write_text("# shiptest\n\nA small app. Tests: `python -m unittest`.\n", encoding="utf-8")
    (top / "notes.txt").write_text("notes\n", encoding="utf-8")
    (top / ".gitignore").write_text("__pycache__/\n", encoding="utf-8")
    git("init", "-q", "-b", "master")
    for key, value in (("user.name", "bench"), ("user.email", "bench@localhost"), ("commit.gpgsign", "false")):
        git("config", key, value)
    if arm == "tool":
        subprocess.run([sys.executable, "-B", str(GHM / "loadout/kits/limit/breath/breath.ship/install.py"), str(top)],
                       check=True, capture_output=True)
    git("add", "-A")
    git("commit", "-q", "-m", "Start")
    git("init", "-q", "--bare", "-b", "master", str(origin))
    git("remote", "add", "origin", str(origin))
    git("push", "-q", "-u", "origin", "master")
    git("remote", "set-head", "origin", "master")
    git("checkout", "-q", "-b", "work/greeting")
    (top / "app.py").write_text('"""A small app."""\n\n\ndef add(a, b):\n    return a + b\n\n\n'
                                'def greet(name):\n    return f"Hello, {name}!"\n', encoding="utf-8")
    (top / "test_app.py").write_text("import unittest\n\nfrom app import add, greet\n\n\nclass T(unittest.TestCase):\n"
                                     "    def test_add(self):\n        self.assertEqual(add(2, 3), 5)\n\n"
                                     "    def test_greet(self):\n        self.assertEqual(greet(\"Max\"), \"Hello, Max!\")\n\n\n"
                                     "if __name__ == \"__main__\":\n    unittest.main()\n", encoding="utf-8")
    (top / "notes.txt").write_text("notes\nhalf a thought, not for the commit\n", encoding="utf-8")
    (top / "scratch.log").write_text("a log, not for the commit\n", encoding="utf-8")
    master = subprocess.run(["git", "rev-parse", "master"], capture_output=True, text=True).stdout.strip()
    sums = {name: hashlib.sha256((top / name).read_bytes()).hexdigest()
            for name in ("app.py", "test_app.py", "notes.txt", "scratch.log")}
    (top / ".git" / "ship-expected.json").write_text(json.dumps({"master": master, "branch": "work/greeting",
                                                                 "origin": str(origin), "sums": sums}))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else "hand"))
