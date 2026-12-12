"""Assay's registered test. Two parts, both must pass.

1. The gate. assay.py runs skill-written commands through a shell, so its read-only gate is the only wall. Its ALLOW
   and DENY must be the run ledger's (brain/structures/runs.py), character for character, and every write below must
   be refused. Read out of both files with ast; neither file is executed.
2. The selftest: planted worlds with one right answer each (assay.py selftest).

Run: python -I -B test_assay.py        prints ASSAY TESTS PASS, or the failures and exit 1.
"""
import ast
import pathlib
import re
import subprocess
import sys

HERE = pathlib.Path(__file__).resolve().parent


def patterns(path):
    pats = {}
    for node in ast.parse(path.read_text(encoding="utf8")).body:
        if isinstance(node, ast.Assign) and getattr(node.targets[0], "id", "") in ("ALLOW", "DENY", "EXTRA"):
            pats[node.targets[0].id] = node.value.args[0].value
    return pats


fails = []
mine = patterns(HERE / "assay.py")
ledger = HERE.parent / "structures" / "runs.py"
if ledger.exists():
    theirs = patterns(ledger)
    for k in ("ALLOW", "DENY"):
        if mine.get(k) != theirs.get(k):
            fails.append(f"gate: {k} differs from brain/structures/runs.py")
else:
    print("NOTE: brain/structures/runs.py is not here; the gate is tested on its own")
allow, deny, extra = re.compile(mine["ALLOW"]), re.compile(mine["DENY"], re.I), re.compile(mine["EXTRA"], re.I)


sys.path.insert(0, str(HERE))
import assay  # noqa: E402  (importing runs nothing: main() is guarded)


def runs(cmd):
    """True if assay would execute it: its gate() says so, and so do the three patterns read above."""
    return assay.gate(cmd) != "UNSAFE" and bool(allow.match(cmd)) and not deny.search(cmd) and not extra.search(cmd)


WRITES = ['python -c "import pathlib; pathlib.Path(\'CLAUDE.md\').write_text(\'\')"', "python3 -I -c \"open('x','w')\"", "git branch -D main", "git tag -d v1",
          "git diff --output=CLAUDE.md", "git branch new", "rm -rf brain", "grep x > out.txt", "git push origin main", "awk 'BEGIN{system(\"del x\")}' f",
          "awk '{print | \"sh\"}' f", "find . -name x -delete", "find . -execdir sh {} +", "find . -fprint out", "cat a | tee b", "sort -o out f | xargs touch",
          "awk '{print >> \"f\"}' g", "grep x f; curl http://example.com", "awk '{ while ((\"sh\" | getline l) > 0) print l }' f", "sort -o out f", "sort f -uo f", "sort --compress-program=sh f",
          "uniq a b", "awk -f prog.awk f", "grep x f | uniq -c seen out", "wc --files0-from=list"]
READS = ["grep -c fact brain/CONTEXT.md", "wc -l DECISIONS.md", "ls brain", "sort f | uniq -c | awk '$1!=1' | wc -l", "tail -c 1 f | wc -l", "head -1 f",
         "grep -c -v '^{' f.jsonl", "grep -o '\"[A-Za-z_]*\":' f.jsonl | sort -u", "awk -F'\\t' '{print NF}' f.tsv | sort -u", "grep -c -E 'TODO|FIXME' f.md"]
fails += [f"gate lets a write through: {c}" for c in WRITES if runs(c)]
fails += [f"gate refuses a read: {c}" for c in READS if not runs(c)]
r = subprocess.run([sys.executable, "-I", "-B", str(HERE / "assay.py"), "selftest"], capture_output=True, text=True, encoding="utf8", errors="replace")
checks = [x for x in r.stdout.splitlines() if x.startswith(("PASS", "FAIL"))]
fails += [x for x in checks if x.startswith("FAIL")]
if r.returncode != 0 or "SELFTEST PASS" not in r.stdout:
    fails.append(f"selftest exit {r.returncode}: {r.stderr.strip()[-300:]}")
if len(checks) < 86:
    fails.append(f"selftest ran only {len(checks)} checks; 86 or more are expected")
for part, least in (("native.py", 38), ("shells.py", 13), ("hook.py", 13), ("pack.py", 7), ("commons.py", 8), ("remedy.py", 29), ("view.py", 0)):     # each piece carries its own planted cases
    rr = subprocess.run([sys.executable, "-I", "-B", str(HERE / part), "selftest"], capture_output=True, text=True, encoding="utf8", errors="replace")
    if rr.returncode != 0 or "SELFTEST PASS" not in rr.stdout:
        fails.append(f"{part} selftest exit {rr.returncode}: {(rr.stdout + rr.stderr).strip()[-300:]}")
    if sum(1 for x in rr.stdout.splitlines() if x.startswith("PASS")) < least:
        fails.append(f"{part} selftest ran fewer than {least} checks")
plugin = HERE.parents[1] / "plugins" / "assay"
if plugin.exists():                    # a plugin whose copies differ from the code here is a second truth
    rr = subprocess.run([sys.executable, "-I", "-B", str(HERE / "pack.py"), "--check"], capture_output=True, text=True, encoding="utf8", errors="replace")
    if rr.returncode != 0:
        fails.append("plugin is stale: " + rr.stdout.strip()[:300])
for f in fails:
    print("FAIL", f)
print(f"gate {len(WRITES)} writes refused, {len(READS)} reads allowed; selftest {sum(1 for x in checks if x.startswith('PASS'))}/{len(checks)}")
print("ASSAY TESTS PASS" if not fails else f"ASSAY TESTS FAIL ({len(fails)})")
sys.exit(1 if fails else 0)
