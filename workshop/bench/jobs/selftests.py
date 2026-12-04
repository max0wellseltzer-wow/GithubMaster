"""A floor grader for any job (a replayed session's first): did the work leave every selftest passing?
python selftests.py <worktree>   PASSED 1/1 or PASSED 0/1. An untouched repo passes too: add the job's own checks."""
import os
import subprocess
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent)); from grade import check, done  # noqa: E402

d = Path(sys.argv[1])
t = subprocess.run([sys.executable, "-B", "workshop/bench/benchGHM.py", "--selftests"], cwd=d, capture_output=True,
                   text=True, timeout=900, env={k: v for k, v in os.environ.items() if k != "GHM_GATE"})
check(f"every selftest passes ({t.stdout.count('FAILED')} fail)", lambda: t.returncode == 0)
done()
