"""Hidden checks for the gatefire job. python check.py <worktree>   one line per check, then PASSED n/3."""
import ast
import subprocess
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent)); from grade import check, done  # noqa: E402

d = Path(sys.argv[1])
f = d / "loadout/kits/shrink/trim/trim.style/install.py"
fn = next(n for n in ast.walk(ast.parse(f.read_text(encoding="utf-8"))) if isinstance(n, ast.FunctionDef) and n.name == "install")
check("install() has a docstring", lambda: ast.get_docstring(fn))
check("the docstring names settings.json and lean.md", lambda: "settings" in ast.get_docstring(fn) and "lean.md" in ast.get_docstring(fn))
t = subprocess.run([sys.executable, "-B", str(f), "--selftest"], capture_output=True, text=True, timeout=120)
check(f"trim.style's selftest passes ({t.stdout.strip()[-60:]})", lambda: t.returncode == 0)
done()
