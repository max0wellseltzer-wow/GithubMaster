"""ci_windows_leg.py - does the GitHub CI meet Windows on every push, or only when someone asks?

    python ci_windows_leg.py WORKFLOW_DIR_OR_FILE [...]     # per workflow: WINDOWS_ON_PUSH / WINDOWS_ON_DEMAND_ONLY / NO_WINDOWS
    python ci_windows_leg.py --snippet                     # the matrix lines that add a Windows leg
    python ci_windows_leg.py --selftest

Text-only reading (stdlib has no YAML): the `on:` triggers, each job's `runs-on:` and any matrix `os:` list, and the
workflow_dispatch input options. `runs-on: ${{ inputs.os || 'ubuntu-24.04' }}` runs the default on push and
schedule, so a Windows option there is ON DEMAND ONLY. Exit 0 when some workflow runs Windows automatically
(push / pull_request / schedule), else 1.
"""
from __future__ import annotations

import re
import sys
import tempfile
from pathlib import Path

AUTO = ("push", "pull_request", "pull_request_target", "schedule", "merge_group")
WIN = re.compile(r"windows-[\w.]+", re.I)


def triggers(text: str) -> set[str]:
    m = re.search(r"^(?:on|\"on\"|'on'|true):[ \t]*(.*)$", text, re.M)     # [ \t], never \s: it eats the newline
    if not m:
        return set()
    inline = m.group(1).strip()
    if inline:
        return set(re.findall(r"[a-z_]+", inline))
    out, indent = set(), None
    for line in text[m.end():].splitlines():
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        if not line.startswith((" ", "\t")):
            break
        depth = len(line) - len(line.lstrip())
        indent = depth if indent is None else indent
        k = re.match(r"^\s*([a-z_]+):", line)
        if k and depth == indent:                      # only the trigger names, not their branches/paths/cron
            out.add(k.group(1))
    return out


def dispatch_options(text: str) -> list[str]:
    m = re.search(r"workflow_dispatch:(.*?)(?=^\S|\Z)", text, re.S | re.M)
    return WIN.findall(m.group(1)) if m else []


def auto_runners(text: str) -> list[str]:
    """Runner labels that run WITHOUT a person choosing them."""
    out = []
    matrix_os = []
    for m in re.finditer(r"^\s*os:\s*\[([^\]]*)\]", text, re.M):
        matrix_os += [x.strip().strip("'\"") for x in m.group(1).split(",")]
    for m in re.finditer(r"^\s*os:\s*\n((?:\s*-\s*.+\n?)+)", text, re.M):
        matrix_os += [x.strip()[1:].strip().strip("'\"") for x in m.group(1).splitlines() if x.strip()]
    for m in re.finditer(r"runs-on:\s*(.+)$", text, re.M):
        v = m.group(1).split("#")[0].strip()
        if "matrix.os" in v:
            out += matrix_os
        elif "${{" in v:
            out += re.findall(r"'([^']+)'", v)            # the || 'default' a push gets
        else:
            out += [x.strip().strip("[]'\"") for x in v.split(",")]
    return out


def judge(text: str) -> tuple[str, str]:
    trig = triggers(text)
    auto = bool(trig & set(AUTO))
    runners = auto_runners(text)
    if auto and any(WIN.match(r) for r in runners):
        return "WINDOWS_ON_PUSH", f"triggers {sorted(trig & set(AUTO))}; runners {runners}"
    if dispatch_options(text) or (not auto and any(WIN.match(r) for r in runners)):
        return "WINDOWS_ON_DEMAND_ONLY", f"windows only via workflow_dispatch ({dispatch_options(text) or runners}); " \
                                         f"automatic runs use {[r for r in runners if not WIN.match(r)] or runners}"
    return "NO_WINDOWS", f"runners {runners}"


SNIPPET = """# Add a Windows leg that runs on every push (cloud branches meet Windows before the PC landing):
jobs:
  check_all:
    strategy:
      fail-fast: false
      matrix:
        os: [ubuntu-24.04, windows-2025]       # pin both; never *-latest (ubuntu-latest moves on 2026-10-19)
    runs-on: ${{ inputs.os || matrix.os }}
    defaults:
      run:
        shell: bash                           # Git Bash on the Windows runner; keep scripts POSIX
# Cost: a Windows minute bills 2x a Linux minute on private repos; scope it with
#   on: push: branches: ["claude/**", main]   if the budget matters.
"""


# ----------------------------------------------------------------------------------------------------- selftest
ON_DEMAND = """name: check
on:
  push:
    branches: [main]
  schedule:
    - cron: "17 9 * * 1"
  workflow_dispatch:
    inputs:
      os:
        type: choice
        options: [ubuntu-24.04, windows-2025]
        default: ubuntu-24.04
jobs:
  check_all:
    runs-on: ${{ inputs.os || 'ubuntu-24.04' }}     # pinned
"""
MATRIX = """on: [push, pull_request]
jobs:
  t:
    strategy:
      matrix:
        os:
          - ubuntu-24.04
          - windows-2025
    runs-on: ${{ matrix.os }}
"""
LINUX = """on:
  push:
jobs:
  t:
    runs-on: ubuntu-24.04
"""


def _selftest() -> bool:
    ok = True

    def check(name: str, cond: bool) -> None:
        nonlocal ok
        ok &= bool(cond)
        print(("PASS " if cond else "FAIL ") + name)

    check("the real check.yml shape (windows only as a dispatch option) is WINDOWS_ON_DEMAND_ONLY",
          judge(ON_DEMAND)[0] == "WINDOWS_ON_DEMAND_ONLY")
    check("a push matrix with windows-2025 (block list) is WINDOWS_ON_PUSH", judge(MATRIX)[0] == "WINDOWS_ON_PUSH")
    check("inline matrix [ubuntu, windows] on push is WINDOWS_ON_PUSH",
          judge(MATRIX.replace("        os:\n          - ubuntu-24.04\n          - windows-2025\n",
                               "        os: [ubuntu-24.04, windows-2025]\n"))[0] == "WINDOWS_ON_PUSH")
    check("linux only is NO_WINDOWS", judge(LINUX)[0] == "NO_WINDOWS")
    check("a weekly schedule on windows-2025 counts as automatic",
          judge("on:\n  schedule:\n    - cron: '0 3 * * 1'\njobs:\n  w:\n    runs-on: windows-2025\n")[0]
          == "WINDOWS_ON_PUSH")
    check("triggers: push+schedule+workflow_dispatch read from the block form",
          triggers(ON_DEMAND) == {"push", "schedule", "workflow_dispatch"})
    with tempfile.TemporaryDirectory() as td:
        (Path(td) / "a.yml").write_text(ON_DEMAND, encoding="utf-8")
        check("exit 1 when no workflow runs Windows automatically", main([td]) == 1)
        (Path(td) / "b.yaml").write_text(MATRIX, encoding="utf-8")
        check("exit 0 once one does", main([td]) == 0)
    print("SELFTEST", "PASS" if ok else "FAIL")
    return ok


def main(argv: list[str]) -> int:
    if not argv or argv[0] in ("-h", "--help"):
        print(__doc__)
        return 2
    if argv[0] == "--selftest":
        return 0 if _selftest() else 1
    if argv[0] == "--snippet":
        print(SNIPPET)
        return 0
    files = []
    for a in argv:
        p = Path(a)
        files += sorted(list(p.glob("*.yml")) + list(p.glob("*.yaml"))) if p.is_dir() else [p]
    any_push = False
    for f in files:
        verdict, why = judge(f.read_text(encoding="utf-8", errors="replace"))
        any_push |= verdict == "WINDOWS_ON_PUSH"
        print(f"{verdict:24} {f.name}: {why}")
    if not any_push:
        print("No workflow meets Windows on push: Linux-built branches first meet Windows at the PC landing. "
              "See --snippet.")
    return 0 if any_push else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
