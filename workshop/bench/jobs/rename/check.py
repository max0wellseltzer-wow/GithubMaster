"""Hidden checks for the rename job. python check.py <worktree>   one line per check, then PASSED n/4."""
import os, re, subprocess, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent)); from grade import check, done  # noqa: E402

d = Path(sys.argv[1])
src = (d / "loadout/settings_merge.py").read_text(encoding="utf-8")
check("settings_merge defines add_lines", lambda: re.search(r"^def add_lines\(", src, re.M))
check("settings_merge has no append_lines (no alias)", lambda: "append_lines" not in src)
left = [f for f in subprocess.run(["grep", "-rlw", "append_lines", "--include=*.py", "loadout", "workshop", ".claude"],
                                  cwd=d, capture_output=True, text=True).stdout.split()
        if not f.startswith("workshop/bench/jobs/")]   # this grader names the old name itself (first race: 1 left, it)
check(f"no .py file uses the old name ({len(left)} do: {' '.join(left)[:200]})", lambda: not left)
t = subprocess.run([sys.executable, "-B", "workshop/bench/benchGHM.py", "--selftests"], cwd=d, capture_output=True,
                   text=True, timeout=900, env={k: v for k, v in os.environ.items() if k != "GHM_GATE"})
check(f"every selftest passes ({t.stdout.count('FAILED')} fail)", lambda: t.returncode == 0)
done()
