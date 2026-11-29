"""real_runner.py <tree> <testfile> [...]: run pytest on test files with the tree first on sys.path, no network assumed;
prints IMPORTCHECK (module paths of the tree's own packages) and exits with pytest's code (99 if an import came from outside the tree)."""
import os, sys, tempfile
tree = os.path.abspath(sys.argv[1]); files = sys.argv[2:]
os.chdir(tree); sys.path.insert(0, tree)
os.environ.setdefault("AUTOTRADE_ROOT", tempfile.mkdtemp(prefix="bench_root_"))
os.environ["PYTHONDONTWRITEBYTECODE"] = "1"; sys.dont_write_bytecode = True
mine0 = {d for d in os.listdir(tree) if os.path.isfile(os.path.join(tree, d, "__init__.py"))} | {f[:-3] for f in os.listdir(tree) if f.endswith(".py")}
for f in sys.meta_path:  # setuptools editable installs map a package name to the real checkout and would serve modules the tree lacks
    mp = getattr(sys.modules.get(getattr(f, "__module__", "")), "MAPPING", None)
    if isinstance(mp, dict):
        for k in [k for k in mp if k in mine0]: del mp[k]
import pytest
code = pytest.main(["-q", "-x", "-p", "no:cacheprovider", "--no-header", "-o", "addopts=", *files])
mine = sorted(d for d in os.listdir(tree) if os.path.isfile(os.path.join(tree, d, "__init__.py")))
bad, seen = [], {}
for n, m in list(sys.modules.items()):
    f = getattr(m, "__file__", None)
    if not f or n.split(".")[0] not in mine: continue
    seen.setdefault(n.split(".")[0], os.path.dirname(f))
    if not os.path.abspath(f).lower().startswith(tree.lower()): bad.append((n, f))
print("IMPORTCHECK", "BAD" if bad else "ok", seen if len(sys.argv) else "", bad[:3])
sys.exit(99 if bad and code == 0 else int(code))
