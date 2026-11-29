"""build_real.py [name ...]: for each candidate commit build real_trees/<name>/{tree,solution,meta.json} and run the oracle:
(a) tests FAIL at the parent + commit's test changes, (b) tests PASS with the commit's real source changes. Writes oracle.json.
tree = git archive of the project at the parent, plus the commit's test-file changes. Real checkouts are only read."""
import io, json, os, re, shutil, subprocess, sys, tarfile
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(os.path.dirname(HERE), "real_trees")
R = "C:/Autotrade"
# name: (repo dir relative to R, prefix inside repo ('' for a submodule), commit)
C = {
 "tools_after_compact": (".", "tools/", "6f823244"),
 "exec_stale_halt": (".", "tv-exec/", "f3b088d8"),
 "exec_contract_mult": (".", "tv-exec/", "36c0907e"),
 "guard_perl_inplace": ("tv-guard", "", "6cb0d2a"),
 "guard_crash_blocks": ("tv-guard", "", "12f4774"),
 "core_relief_next": ("tv-core", "", "31547a4"),
 "core_signing_chain": ("tv-core", "", "9aedf8c"),
 "core_ties": ("tv-core", "", "7c96ca7"),
 "core_errata_reclass": ("tv-core", "", "beab1ff"),
 "core_capability_reserved": ("tv-core", "", "5179460"),
 "lens_gemini": (".", "tv-lens/", "105bc54a"),
 "screener_jumps": ("tv-screener", "", "5cfe9d3"),
 "screener_diff": ("tv-screener", "", "a588f79"),
 "harvest_update": ("tv-harvest", "", "abcbfc8"),
 "forward_redteam": ("tv-forward", "", "7f1768f"),
 "tools_ctx_pointer": (".", "tools/", "24bc95af"),
 "lens_fracdiff": (".", "tv-lens/", "47c312a5"),
}
def git(repo, *a, raw=False):
    p = subprocess.run(["git", "-C", os.path.join(R, repo), *a], capture_output=True)
    if p.returncode: raise RuntimeError(p.stderr.decode(errors="replace")[:300])
    return p.stdout if raw else p.stdout.decode("utf-8", "replace")
def is_test(rel):
    return bool(re.search(r"(^|/)tests?/", rel) or re.search(r"(^|/)(test_[^/]*|conftest)\.py$", rel))
def extract(repo, rev, prefix, dest):
    data = git(repo, "archive", "--format=tar", rev, *([prefix.rstrip("/")] if prefix else []), raw=True)
    tmp = dest + "_x"; shutil.rmtree(tmp, ignore_errors=True); os.makedirs(tmp)
    tarfile.open(fileobj=io.BytesIO(data)).extractall(tmp, filter="data")
    shutil.rmtree(dest, ignore_errors=True)
    shutil.move(os.path.join(tmp, prefix.rstrip("/")) if prefix else tmp, dest)
    shutil.rmtree(tmp, ignore_errors=True)
def apply_files(repo, rev, prefix, tree, rels, status):
    for rel in rels:
        dst = os.path.join(tree, rel[len(prefix):])
        if status[rel] == "D":
            if os.path.exists(dst): os.remove(dst)
            continue
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        open(dst, "wb").write(git(repo, "show", f"{rev}:{rel}", raw=True))
def run(tree, tests):
    env = {**os.environ, "PYTHONPATH": tree}
    p = subprocess.run([sys.executable, os.path.join(HERE, "real_runner.py"), tree, *tests], capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=300, env=env, stdin=subprocess.DEVNULL)
    tail = (p.stdout.strip().splitlines() or [""])
    imp = [l for l in tail if l.startswith("IMPORTCHECK")]
    return p.returncode, (tail[-3] if len(tail) > 2 else tail[-1]), (imp[-1] if imp else "")
def build(name):
    repo, prefix, sha = C[name]
    parent = git(repo, "rev-parse", sha + "^").strip(); full = git(repo, "rev-parse", sha).strip()
    st = {}
    for l in git(repo, "diff-tree", "--no-commit-id", "--name-status", "-r", "--no-renames", sha).splitlines():
        s, f = l.split("\t"); 
        if f.startswith(prefix): st[f] = s
    tests_rel = [f for f in st if is_test(f)]; src_rel = [f for f in st if not is_test(f)]
    test_files = [f[len(prefix):] for f in tests_rel if re.search(r"(^|/)test_[^/]*\.py$", f) and st[f] != "D"]
    base = os.path.join(OUT, name); shutil.rmtree(base, ignore_errors=True); os.makedirs(base)
    tree = os.path.join(base, "tree")
    extract(repo, parent, prefix, tree); apply_files(repo, full, prefix, tree, tests_rel, st)
    # (a) fail at parent
    ra = run(tree, test_files)
    # (b) pass with real source: scratch copy
    chk = os.path.join(base, "_check"); shutil.copytree(tree, chk)
    apply_files(repo, full, prefix, chk, src_rel, st)
    rb = run(chk, test_files); shutil.rmtree(chk, ignore_errors=True)
    sol = os.path.join(base, "solution")
    for f in src_rel:
        if st[f] != "D":
            os.makedirs(os.path.dirname(os.path.join(sol, f[len(prefix):])), exist_ok=True)
            open(os.path.join(sol, f[len(prefix):]), "wb").write(git(repo, "show", f"{full}:{f}", raw=True))
    size = sum(os.path.getsize(os.path.join(a, b)) for a, _, fs in os.walk(tree) for b in fs)
    subj = git(repo, "log", "-1", "--format=%s%n%n%b", sha).strip()
    meta = dict(name=name, repo=repo, prefix=prefix, commit=full[:10], parent=parent[:10], tests=test_files, src=[f[len(prefix):] for f in src_rel],
                fail_at_parent=ra[0] != 0, pass_with_fix=rb[0] == 0 and "BAD" not in rb[2], a=ra, b=rb, kb=size // 1024, message=subj)
    meta["oracle"] = meta["fail_at_parent"] and meta["pass_with_fix"]
    json.dump(meta, open(os.path.join(base, "meta.json"), "w"), indent=1)
    return meta
if __name__ == "__main__":
    for n in (sys.argv[1:] or list(C)):
        try: m = build(n)
        except Exception as e: print(n, "ERROR", str(e)[:200]); continue
        print(f"{n:26} fail_parent={m['fail_at_parent']} pass_fix={m['pass_with_fix']} kb={m['kb']} src={len(m['src'])} a={m['a'][:2]} b={m['b'][:2]}", flush=True)
