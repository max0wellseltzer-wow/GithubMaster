"""Runs a command as it is, then under changed environments, and reports which change flips its exit code.

    python -S -B .claude/hooks/chaos_env.py -- <command>
    python chaos_env.py --selftest

Perturbations, one at a time: TZ=Pacific/Kiritimati; LANG=C with LC_ALL=C; a random PYTHONHASHSEED; the working
folder an empty temp folder (the repo's absolute path is in $REPO for the command); HOME an empty temp folder.
A command that passes normally and fails under one of them depends on it without saying so. Exit 0 when every
run agrees with the normal one, 1 when one differs, 2 on bad usage.
"""

from __future__ import annotations

import os
import random
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)] + [str(p) for p in HERE.parents if p.name == "kits"][:1]   # installed, then in GithubMaster
import hookkit as kit  # noqa: E402


def far_zone() -> str:
    """A time zone this machine is not in: on a machine already set to the first, that one would change nothing
    and a TZ dependence would pass unseen (found 2026-12-04)."""
    return "Pacific/Pago_Pago" if os.environ.get("TZ") == "Pacific/Kiritimati" else "Pacific/Kiritimati"


def shake(command: str, repo: Path) -> dict:
    """{perturbation: exit code}, 'normal' first."""
    base = {**os.environ, "REPO": str(repo)}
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
    return kit.report("CHAOS ENV", bad)


def main() -> int:
    if "--" not in sys.argv or not sys.argv[sys.argv.index("--") + 1:]:
        print("usage: chaos_env.py -- <command>")
        return 2
    codes = shake(" ".join(sys.argv[sys.argv.index("--") + 1:]), Path.cwd().resolve())
    normal = codes["normal"]
    odd = [label for label, code in codes.items() if code != normal]
    print("\n".join(f"  {label}: exit {code}" + ("   <- differs from normal" * (code != normal)) for label, code in codes.items()))
    print("changes the exit code: " + ", ".join(odd) if odd else "no perturbation changed the exit code")
    return 1 if odd else 0


if __name__ == "__main__":
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else sys.exit(main())
