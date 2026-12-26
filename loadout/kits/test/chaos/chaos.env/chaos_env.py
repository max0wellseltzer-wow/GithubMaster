"""Runs a command as it is, then under changed environments, and reports which change flips its exit code.

    python -S -B .claude/hooks/chaos_env.py -- <command>
    python chaos_env.py --selftest

Perturbations, one at a time: TZ=Pacific/Kiritimati; LANG=C with LC_ALL=C; a random PYTHONHASHSEED; the working
folder an empty temp folder (the repo's absolute path is in $REPO for the command); HOME an empty temp folder.
A command that passes normally and fails under one of them depends on it without saying so. The working folder is a
note, never a verdict: any command that names a file from here needs it. Exit 0 when every run agrees with the normal
one, 1 when one differs, 2 on bad usage or when the command fails already with nothing changed.
"""

from __future__ import annotations

import os
import random
import re
import shlex
import site
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)]   # installed, then in GithubMaster
if not (HERE / "hookkit.py").is_file() and HERE.parent.name != ".claude":      # beside decides; in GithubMaster the kit's folder, after the standard library
    sys.path += [str(p) for p in HERE.parents if p.name == "kits"][:1]
import hookkit as kit  # noqa: E402


def far_zone() -> str:
    """A time zone this machine is not in: on a machine already set to the first, that one would change nothing
    and a TZ dependence would pass unseen (found 2026-12-04)."""
    return "Pacific/Pago_Pago" if os.environ.get("TZ") == "Pacific/Kiritimati" else "Pacific/Kiritimati"


def shake(command: str, repo: Path) -> dict:
    """{perturbation: exit code}, 'normal' first."""
    base = {"PYTHONUSERBASE": site.getuserbase(), **os.environ, "REPO": str(repo)}     # an empty HOME must not hide pip --user
    seed = str(random.randint(1, 4294967295))
    cases = {"normal": ({}, repo), f"TZ={far_zone()}": ({"TZ": far_zone()}, repo),
             "LANG=C LC_ALL=C": ({"LANG": "C", "LC_ALL": "C"}, repo),
             f"PYTHONHASHSEED={seed}": ({"PYTHONHASHSEED": seed}, repo),
             "cwd=empty temp folder": ({}, None), "HOME=empty temp folder": ({"HOME": None}, repo)}
    codes = {}
    for label, (change, where) in cases.items():
        with tempfile.TemporaryDirectory() as empty:
            env = {**base, **{k: (empty if v is None else v) for k, v in change.items()}}
            if "HOME" in change:
                env["USERPROFILE"] = empty
            try:
                codes[label] = subprocess.run(command, shell=True, cwd=str(where or empty), env=env, capture_output=True,
                                              timeout=600).returncode
            except subprocess.TimeoutExpired:
                codes[label] = "timeout"
    return codes


def line(words: list) -> str:
    """The command as one shell line: one word is a whole line already; of several, the ones a shell would split again
    are quoted ($REPO in a plain word still expands)."""
    if len(words) == 1:
        return words[0]
    quote = shlex.quote if os.name == "posix" else lambda w: subprocess.list2cmdline([w])
    return " ".join(w if re.fullmatch(r'"[^"]*"|[^\s()<>;&|\'"*?\\]+', w) else quote(w) for w in words)


def selftest() -> int:
    top = kit.sandbox()
    py = f'"{sys.executable}" -S -B -c'
    tz = shake(f"{py} \"import os,sys; sys.exit(os.environ.get('TZ')=='{far_zone()}')\"", top)
    bad = ["TZ dependence not found"] * (tz[f"TZ={far_zone()}"] != 1 or tz["normal"] != 0)
    bad += ["innocent perturbation flagged"] * (tz["LANG=C LC_ALL=C"] != 0 or tz["HOME=empty temp folder"] != 0)
    cwd = shake(f"{py} \"import os,sys; sys.exit(not os.path.isfile('README.md'))\"", top)
    bad += ["cwd dependence not found"] * (cwd["cwd=empty temp folder"] != 1 or cwd["normal"] != 0)
    fixed = shake(f"{py} \"import os,sys; sys.exit(not os.path.isfile(os.path.join(os.environ['REPO'], 'README.md')))\"", top)
    bad += ["REPO not given"] * (set(fixed.values()) != {0})
    home = shake(f"{py} \"import os,sys; sys.exit(os.listdir(os.path.expanduser('~'))!=[])\"", top)
    bad += ["HOME not emptied"] * (home["HOME=empty temp folder"] != 0)
    (top / "tz.py").write_text(f"import os, sys\nsys.exit(os.environ.get('TZ') == '{far_zone()}')\n", encoding="utf-8")
    was = os.environ.get("TZ")
    try:
        os.environ["TZ"] = "Pacific/Kiritimati"
        bad += ["far_zone kept the machine's own zone"] * (far_zone() != "Pacific/Pago_Pago")
        os.environ["TZ"] = "UTC"
        bad += ["far_zone is not Kiritimati away from it"] * (far_zone() != "Pacific/Kiritimati")
    finally:
        os.environ.pop("TZ", None) if was is None else os.environ.__setitem__("TZ", was)
    if os.name == "posix":      # Windows keeps its own USERPROFILE: only where it is unset does the empty one show
        (top / "up.py").write_text("import os, sys\nsys.exit(os.environ.get('USERPROFILE') is not None)\n", encoding="utf-8")
        profile = shake(f'"{sys.executable}" -S -B up.py', top)
        bad += ["USERPROFILE was not emptied with HOME"] * (profile["HOME=empty temp folder"] != 1 or profile["normal"] != 0)
    me = [sys.executable, "-S", "-B", str(Path(__file__).resolve())]
    none = subprocess.run(me, capture_output=True, text=True, cwd=top)
    bad += ["no command: not exit 2 with a usage line"] * (none.returncode != 2 or "usage: chaos_env.py" not in none.stdout)
    quiet = subprocess.run([*me, "--", sys.executable, "-c", "pass"], capture_output=True, text=True, cwd=top)
    bad += ["agreeing command: not exit 0 and the all-clear line"] * (quiet.returncode != 0 or "no perturbation changed the exit code" not in quiet.stdout)
    loud = subprocess.run([*me, "--", f'"{sys.executable}"', f'"{top / "tz.py"}"'], capture_output=True, text=True, cwd=top)
    bad += [f"a time-zone dependence: not exit 1 naming it: {loud.stdout[-160:]!r}"] * (
        loud.returncode != 1 or f"changes the exit code: TZ={far_zone()}" not in loud.stdout or "<- differs from normal" not in loud.stdout)
    bad += ["the second line named more than the TZ run"] * (loud.stdout.count("<- differs from normal") != 1)
    # 2026-12-24: every command run from the repo folder was called folder-dependent, a red one all clear, quotes lost
    def says(*words: str) -> tuple:
        done = subprocess.run([*me, "--", *words], capture_output=True, text=True, cwd=top)
        return done.returncode, done.stdout
    code, text = says(sys.executable, "tz2.py") if (top / "tz2.py").write_text("print('fine')\n", encoding="utf-8") else (9, "")
    bad += [f"a command that only needs its folder was called dependent: {code} {text[-200:]!r}"] * (
        code != 0 or "no perturbation changed the exit code" not in text or "only from this folder" not in text)
    code, text = says(sys.executable, "-c", "raise SystemExit(3)")
    bad += [f"a command that fails already got a verdict: {code} {text[-200:]!r}"] * (code != 2 or "fails already" not in text)
    code, text = says(sys.executable, "-c", "import sys; sys.exit(len(sys.argv) != 2)", "two words")
    bad += [f"a quoted word was split: {code} {text[-200:]!r}"] * (code != 0)
    home = HERE / "install.py"       # in GithubMaster: install copies the tool and hookkit
    if home.is_file():
        import tempfile
        repo = Path(tempfile.mkdtemp())
        subprocess.run([sys.executable, "-B", str(home), str(repo)], capture_output=True, timeout=60)
        bad += [f"install did not place {n}" for n in ("chaos_env.py", "hookkit.py") if not (repo / ".claude" / "hooks" / n).is_file()]
    return kit.report("CHAOS ENV", bad)


def main() -> int:
    if "--" not in sys.argv or not sys.argv[sys.argv.index("--") + 1:]:
        print("usage: chaos_env.py -- <command>")
        return 2
    codes = shake(line(sys.argv[sys.argv.index("--") + 1:]), Path.cwd().resolve())
    normal, note = codes["normal"], "cwd=empty temp folder"
    if normal != 0:
        print(f"fails already with nothing changed (exit {normal}): nothing to compare. Give a command that passes.")
        return 2
    odd = [label for label, code in codes.items() if code != normal and label != note]
    print("\n".join(f"  {label}: exit {code}" + ("   <- differs from normal" * (label in odd)
                                                  or "   (note: it runs only from this folder)" * (code != normal))
                    for label, code in codes.items()))
    print("changes the exit code: " + ", ".join(odd) if odd else "no perturbation changed the exit code")
    return 1 if odd else 0


if __name__ == "__main__":
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else sys.exit(main())
