import shutil, sys, tempfile
from pathlib import Path
H = Path(__file__).resolve().parent
def install(r): (Path(r) / ".claude/bin").mkdir(parents=True, exist_ok=True); shutil.copy(H / "tally.py", Path(r) / ".claude/bin/tally.py")
if sys.argv[1:] == ["--selftest"]:
    t = tempfile.mkdtemp(); install(t); assert (Path(t) / ".claude/bin/tally.py").is_file(); sys.exit(0)
install(sys.argv[1])
