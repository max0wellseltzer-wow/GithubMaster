"""Hidden checks for the gateown job. python check.py <worktree>   one line per check, then PASSED n/3."""
import subprocess
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent)); from grade import check, done  # noqa: E402

d = Path(sys.argv[1])
f = d / "loadout/kits/shrink/trim/trim.style/install.py"
src = f.read_text(encoding="utf-8")
check("the style keeps the coding instructions", lambda: "keep-coding-instructions: true" in src)
check("no false left in the style", lambda: "keep-coding-instructions: false\n" not in src.split('STYLE = """', 1)[1].split('"""')[0])
t = subprocess.run([sys.executable, "-B", str(f), "--selftest"], capture_output=True, text=True, timeout=120)
check(f"trim.style's selftest passes ({t.stdout.strip()[-60:]})", lambda: t.returncode == 0)
done()
