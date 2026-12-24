"""What conflict_markers.py --selftest would never have noticed (14 of 61 planted bugs, 2026-12-24).

    python -B loadout/checks/conflict/conflict.markers/test_conflict_markers.py

The check is run the way the gate runs it: a script, from the repo's folder, with no argument.
"""

import os
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import conflict_markers as check  # noqa: E402

KIT = Path(check.kit.__file__)
CONFLICT = "<<<<<<< HEAD\nx\n=======\ny\n>>>>>>> other\n"
bad: list = []


def ran(*args: str, cwd: Path) -> tuple:
    done = subprocess.run([sys.executable, *args], cwd=cwd, capture_output=True, text=True, encoding="utf-8", errors="replace",
                          env={**os.environ, "PYTHONIOENCODING": "utf-8"})
    return done.returncode, done.stdout, done.stderr


# what counts as a conflict
bad += ["an opening and a middle with no close were flagged"] * bool(check.markers("<<<<<<< a\nx\n=======\ntext\n"))
bad += ["a stray close after a conflict was told as a second one"] * (check.markers("t\n" + CONFLICT + ">>>>>>> again\n") != [2])
bad += ["the second conflict in a file was missed"] * (check.markers(CONFLICT + CONFLICT) != [1, 6])
bad += ["Windows line ends hid a conflict"] * (check.markers(CONFLICT.replace("\n", "\r\n")) != [1])

# what the session is told, run as the gate runs it
top = check.kit.sandbox()
script = str(HERE / "conflict_markers.py")
code, out, err = ran("-S", "-B", script, cwd=top)
bad += [f"a clean repo was not silent: exit {code}, {(out + err)[-200:]!r}"] * (code != 0 or bool(out + err))
(top / "not tracked.txt").write_text(CONFLICT, encoding="utf-8")
bad += ["a file git does not track was flagged"] * (ran("-S", "-B", script, cwd=top)[0] != 0)
(top / "gone.txt").write_text("x\n", encoding="utf-8")
(top / "two words.txt").write_text("title\n" + CONFLICT, encoding="utf-8")
check.kit.git(top, "add", "gone.txt", "two words.txt")
(top / "gone.txt").unlink()                  # tracked, deleted from disk: passed over, and the rest is still read
code, out, err = ran("-S", "-B", script, cwd=top)
bad += [f"the file and line were not named: exit {code}, {(out + err)[-200:]!r}"] * (code != 1 or "two words.txt:2" not in out)
(top / "many.txt").write_text(CONFLICT * 30, encoding="utf-8")
check.kit.git(top, "add", "many.txt")
code, out, err = ran("-S", "-B", script, cwd=top)
bad += ["a long list was not cut at 20 names"] * (code != 1 or out.count(".txt:") != 20)

# where it finds hookkit.py
hooks = top / "loadout" / "repo" / ".claude" / "hooks"
hooks.mkdir(parents=True)
shutil.copy(script, hooks)
(top / "loadout" / "kits").mkdir()
shutil.copy(KIT, top / "loadout" / "kits")
bad += ["a half-made install borrowed a hookkit.py from outside its repo"] * (ran("-B", str(hooks / "conflict_markers.py"), cwd=hooks)[0] == 0)
shutil.copy(KIT, hooks)
code, out, err = ran("-I", "-B", str(hooks / "conflict_markers.py"), str(hooks), cwd=top)
bad += [f"under python -I the hookkit.py beside it was not found: {err[-200:]!r}"] * (code != 0)
user = top / "user"
user.mkdir()
(user / "mine.py").write_text("", encoding="utf-8")
(user / "tool.py").write_text("import importlib.util, sys\nspec = importlib.util.spec_from_file_location('cm', sys.argv[1])\n"
                              "spec.loader.exec_module(importlib.util.module_from_spec(spec))\nimport mine\n", encoding="utf-8")
code, out, err = ran("-B", str(user / "tool.py"), script, cwd=top)
bad += [f"a script that imports it can no longer import its own neighbours: {err[-200:]!r}"] * (code != 0)

shutil.rmtree(top, ignore_errors=True)
sys.exit(check.kit.report("CONFLICT.MARKERS CASES", bad))
