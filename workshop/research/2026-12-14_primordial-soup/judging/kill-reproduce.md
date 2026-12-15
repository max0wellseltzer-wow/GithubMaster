# KILL / REPRODUCE: primordial-soup claims C1-C4 (2026-12-14)

Skeptic lens: recompute each claim with my own stdlib scripts in /tmp/kill-repro/ (sources at the end), on the
worktree `.claude/worktrees/primordial` at HEAD 2b30dedd. 1432 non-merge commits, 147 of them fix commits
(subject matches `fix|revert|repair|broke|restore|regression`, case-insensitive).

## Verdicts

| Claim | Verdict | Numbers |
|---|---|---|
| C1 re-edited files 8x-16x likelier to be fixed soon | WEAKENED (signal real, range overstated for recent history) | older 70%: P(hot)=0.133, P(cold)=0.0082, base=0.0119 -> 11.2x base, 16.3x cold. newer 30%: P(hot)=0.117, P(cold)=0.017, base=0.021 -> 5.5x base, 6.9x cold. Confound-controlled: 9.2-9.5x (older), 6.0-7.0x (newer) vs base |
| C2 relative churn AUC 0.30, absolute 0.74 | WEAKENED: abs 0.74 reproduces, relative is 0.375 not 0.30, and size alone beats both (0.83) | absolute churn is largely a size proxy |
| C3 claims.files flags `path:N` past end | HOLDS for the claimed behaviour; false positives found | selftest CLAIMS.FILES OK; 5/5 core cases right; FPs on old-revision pointers, backticked pointers inside fenced blocks, wrong-folder bare names, `host.tld:port` |
| C4 watch.churn prints re-edited section | HOLDS (literally) with a caveat | list = matter.py 4, watch_churn.py 2, primordial.py 2 = `git log -10` exactly; 2 of the 10 "commits" are merges that list no files |

## C1 detail

Ran `python3 -I /tmp/kill-repro/hist.py <worktree>` and `python3 -I /tmp/kill-repro/c1b.py <worktree>`.
Rows = (commit i, file f in i), i from 10 to N-9; streak = number of the previous 10 commits containing f;
outcome = a fix commit in i+1..i+8 touches f. Split by commit index: older 70% (i < 1002) / newer 30%.

```
RAW older70%: rows=19263 hot=578 P(out|hot)=0.1332 P(out|cold)=0.0082 base=0.0119 lift_vs_base=11.16 hot/cold=16.27
RAW newer30%: rows=4487 hot=196 P(out|hot)=0.1173 P(out|cold)=0.0170 base=0.0214 lift_vs_base=5.48 hot/cold=6.90
CONFOUND A (streak counts only non-fix commits; outcome window i+2..i+8):
  older70%: hot=494 P(hot)=0.1012 P(cold)=0.0083 base=0.0107 lift_vs_base=9.46 hot/cold=12.18
  newer30%: hot=165 P(hot)=0.1030 P(cold)=0.0139 base=0.0172 lift_vs_base=6.00 hot/cold=7.42
CONFOUND B (drop rows whose streak contains any fix commit; outcome window i+2..i+8; --name-only parse):
  older70%: hot n=429 pos=33 P=0.0769 cold P=0.0068 base=0.0083 hot/base=9.21 hot/cold=11.36
  newer30%: hot n=147 pos=17 P=0.1156 cold P=0.0131 base=0.0166 hot/base=6.98 hot/cold=8.80
```

The lift survives both confound controls; it is not just "fix followed by fix-of-the-fix". But on the newer 30%
(the held-out part, which is what "commits the soup never saw" should mean) lift vs base is 5.5x raw, 6.0-7.0x
controlled: below the low end of "8x-16x". 16x is the older-history hot/cold ratio, not lift vs base. Held-out
positives are few (17-23 hot rows with an outcome), so the newer-period ratio has wide error.

## C2 detail

Last 400 non-merge commits: older 200 = train, newer 200 = test. Per file touched in train and present at the end
of train: absolute churn = added+deleted lines in train; size = lines at end of train; relative = churn/size.
Label = touched by a fix commit in test. 750 files, 26 positives (17 fix commits in test). Rank AUC, ties averaged.

```
AUC absolute churn      0.738
AUC relative churn      0.375
AUC size alone (lines)  0.829
AUC touches in train    0.808
size tertile small: n=250 pos=3  AUC abs churn=0.388 AUC size=0.259
size tertile mid:   n=250 pos=1  AUC abs churn=0.335 AUC size=0.582
size tertile large: n=250 pos=22 AUC abs churn=0.691 AUC size=0.819
spearman(abs churn, size) 0.364
```

Absolute churn 0.74 reproduces. Relative churn is below chance (0.375), but not 0.30. Size alone (0.83) beats
absolute churn; 22 of 26 positives are in the largest tertile, and within it size still beats churn (0.82 vs
0.69). Absolute churn's edge is mostly size. Relative churn = churn/size is anti-size, which explains why it scores
under 0.5; that is no evidence that "relative churn is wrong" in general, only that size dominates on 26 positives.
Note: watch_churn.py's `reedited()` docstring says re-editing "beat plain size 8x"; the 8x was lift vs base rate
(C1), not a comparison with size, and here size alone is the strongest single ranker. Its table comment
"AUC 0.30" also does not reproduce on this split (0.375).

## C3 detail

Piece: `loadout/checks/claims/claims.files/claims_files.py` (`past_end()`, regex POINTER). `--selftest` ->
`CLAIMS.FILES OK`. Then `python3 -I /tmp/kill-repro/c3.py <hook>` drives the hook as a subprocess on my own git
sandbox (src/a.py has 10 lines):

```
past end, claimed                blocked=True   (src/a.py:12)       correct
past end, no claim               blocked=True   (src/a.py:11)       correct
inside, last line                blocked=False  (src/a.py:10)       correct
inside, col suffix               blocked=False  (src/a.py:3:7)      correct
range 9-40 (end past end)        blocked=False  only the start of a range is checked
past end inside fenced block     blocked=True   (backticked `src/a.py:99` inside ``` ) - no fence awareness
bare in fenced block             blocked=False  (needs inline backticks)
inline traceback in backticks    blocked=False
URL with :99                     blocked=False  (':' in https: stops the match)
URL #L99                         blocked=False
host:port `example.com:8080`     blocked=True   when a file named example.com exists (contrived)
old revision pointer             blocked=True   "Before my edit it was at `src/a.py:50` (HEAD~3)"
line 0                           blocked=False
```
`python3 -I /tmp/kill-repro/c3b.py <hook>`: top README.md (2 lines) and docs/README.md (300 lines); text "In
docs, see `README.md:200`." -> blocked ("it has 2 lines"). missing() resolves bare names to deeper tracked files;
past_end() does not, so a correct pointer to a same-named deeper file is sent back.

The claim holds. No false positive on URLs. False positives: a backticked pointer quoted inside a fenced block,
a pointer to an older revision of a file (line numbers before an edit that shrank it), and a bare name meant for a
deeper folder. Only one block per stop (stop_hook_active), so the cost of an FP is one wasted turn.

## C4 detail

`python -B loadout/kits/watch/watch/watch.churn/watch_churn.py .` printed:
```
[watch.churn] re-edited: in 2+ of the last 10 commits (likely next to change)
    4 of 10  workshop/research/2026-12-14_primordial-soup/matter.py
    2 of 10  loadout/kits/watch/watch/watch.churn/watch_churn.py
    2 of 10  workshop/research/2026-12-14_primordial-soup/primordial.py
```
`python3 -I /tmp/kill-repro/c4.py .` counted `git log -10 --name-only` myself: same three files, same counts.
Caveat: the default log's last 10 include merges d44159dd and d3379d0b, which list no files, so the window is 8
real commits. With `--no-merges` (C1's definition) a fourth file joins:
workshop/vaults/sessions/cards/2026-12-12_hdtESZis.md (2). With `--first-parent` (merge diffs counted) three
bench files join (usage.txt, exams.txt, PROOF.md). The printed section matches C1's evidence only loosely.

## Scripts (all run with `python3 -I`, from /tmp/kill-repro)

### /tmp/kill-repro/hist.py

```python
"""C1/C2 recompute from git log, stdlib only. Usage: python hist.py REPO"""
import re, subprocess, sys, math
repo = sys.argv[1]
FIX = re.compile(r"fix|revert|repair|broke|restore|regression", re.I)
raw = subprocess.run(["git", "-C", repo, "log", "--no-merges", "--reverse", "--format=\x01%H\x02%s", "--numstat"],
                     capture_output=True, text=True).stdout
commits = []  # oldest first: (sha, subject, isfix, {file: lines_changed})
for block in raw.split("\x01")[1:]:
    head, _, body = block.partition("\n")
    sha, subj = head.split("\x02", 1)
    files = {}
    for ln in body.splitlines():
        p = ln.split("\t")
        if len(p) == 3:
            a, d, f = p
            if "=>" in f:  # rename: take new name
                f = re.sub(r"\{[^}]*=> ([^}]*)\}", r"\1", f) if "{" in f else f.split(" => ")[1]
                f = f.replace("//", "/")
            files[f] = (int(a) if a != "-" else 0) + (int(d) if d != "-" else 0)
    commits.append((sha, subj, bool(FIX.search(subj)), files))
N = len(commits)
print("commits", N, "fix commits", sum(c[2] for c in commits))

def c1(lo, hi, confound=False):
    # rows (i, f) for i in [lo, hi); outcome window i+1..i+8 must exist
    s = {True: [0, 0], False: [0, 0]}
    for i in range(max(lo, 10), min(hi, N - 8)):
        for f in commits[i][3]:
            prev = [j for j in range(i - 10, i) if f in commits[j][3]]
            if confound:
                prev = [j for j in prev if not commits[j][2]]  # streak counted from non-fix commits only
            hot = len(prev) >= 2
            start = i + 2 if confound else i + 1             # skip the fix right after i
            out = any(commits[k][2] and f in commits[k][3] for k in range(start, i + 9))
            s[hot][0] += 1; s[hot][1] += out
    tot = s[True][0] + s[False][0]; pos = s[True][1] + s[False][1]
    ph = s[True][1] / max(1, s[True][0]); pc = s[False][1] / max(1, s[False][0]); base = pos / max(1, tot)
    return f"rows={tot} hot={s[True][0]} P(out|hot)={ph:.4f} P(out|cold)={pc:.4f} base={base:.4f} lift_vs_base={ph/base if base else 0:.2f} hot/cold={ph/pc if pc else float('inf'):.2f}"

cut = int(N * 0.7)
for conf in (False, True):
    print(("CONFOUND-CONTROLLED " if conf else "RAW ") + "older70%:", c1(0, cut, conf))
    print(("CONFOUND-CONTROLLED " if conf else "RAW ") + "newer30%:", c1(cut, N, conf))

# also: does a "random file in commit i" with streak>=2 differ from simply being touched by any commit soon?
# C2: last 400 commits; per file, features from window, label = touched by a fix commit in the later window
def size_at(sha, f):
    r = subprocess.run(["git", "-C", repo, "cat-file", "-s", f"{sha}:{f}"], capture_output=True, text=True)
    return int(r.stdout) if r.returncode == 0 else None
def lines_at(sha, f):
    r = subprocess.run(["git", "-C", repo, "show", f"{sha}:{f}"], capture_output=True)
    return r.stdout.count(b"\n") + 1 if r.returncode == 0 else None

def auc(scores, labels):
    pairs = sorted(zip(scores, labels))
    # rank-based AUC with ties averaged
    ranks = {}; i = 0
    while i < len(pairs):
        j = i
        while j < len(pairs) and pairs[j][0] == pairs[i][0]: j += 1
        for k in range(i, j): ranks[k] = (i + j + 1) / 2
        i = j
    P = sum(l for _, l in pairs); Nn = len(pairs) - P
    if not P or not Nn: return float("nan")
    rs = sum(ranks[k] for k, (_, l) in enumerate(pairs) if l)
    return (rs - P * (P + 1) / 2) / (P * Nn)

last = commits[-400:]
train, test = last[:200], last[200:]
endsha = train[-1][0]
churn = {}
for c in train:
    for f, n in c[3].items(): churn[f] = churn.get(f, 0) + n
fixed = set()
for c in test:
    if c[2]: fixed |= set(c[3])
rows = []
for f, ch in churn.items():
    L = lines_at(endsha, f)
    if L is None: continue   # file not present at end of train window
    rows.append((f, ch, L, ch / max(1, L), int(f in fixed)))
lab = [r[4] for r in rows]
print(f"C2 files={len(rows)} positives={sum(lab)} (fix commits in test: {sum(c[2] for c in test)})")
print("AUC absolute churn", round(auc([r[1] for r in rows], lab), 3))
print("AUC relative churn", round(auc([r[3] for r in rows], lab), 3))
print("AUC size alone (lines)", round(auc([r[2] for r in rows], lab), 3))
print("AUC touches in train", round(auc([sum(1 for c in train if r[0] in c[3]) for r in rows], lab), 3))
# partial: within size tertiles, AUC of absolute churn
rs = sorted(rows, key=lambda r: r[2]); t = len(rs) // 3
for name, grp in (("small", rs[:t]), ("mid", rs[t:2*t]), ("large", rs[2*t:])):
    print(f"  size tertile {name}: n={len(grp)} pos={sum(r[4] for r in grp)} AUC abs churn={auc([r[1] for r in grp],[r[4] for r in grp]):.3f}  AUC size={auc([r[2] for r in grp],[r[4] for r in grp]):.3f}")
# Spearman between size and abs churn
def rank(v):
    o = sorted(range(len(v)), key=lambda i: v[i]); r = [0]*len(v)
    for k, i in enumerate(o): r[i] = k
    return r
a, b = rank([r[1] for r in rows]), rank([r[2] for r in rows]); n = len(a)
ma, mb = sum(a)/n, sum(b)/n
rho = sum((x-ma)*(y-mb) for x, y in zip(a, b)) / math.sqrt(sum((x-ma)**2 for x in a) * sum((y-mb)**2 for y in b))
print("spearman(abs churn, size)", round(rho, 3))
```

### /tmp/kill-repro/c1b.py

```python
"""C1 variant: drop rows whose streak includes any fix commit (instead of not counting them); fix window i+2..i+8."""
import re, subprocess, sys
repo = sys.argv[1]; FIX = re.compile(r"fix|revert|repair|broke|restore|regression", re.I)
raw = subprocess.run(["git", "-C", repo, "log", "--no-merges", "--reverse", "--format=\x01%s", "--name-only"], capture_output=True, text=True).stdout
C = []
for b in raw.split("\x01")[1:]:
    s, _, body = b.partition("\n"); C.append((bool(FIX.search(s)), set(x for x in body.splitlines() if x.strip())))
N = len(C); cut = int(N * .7)
def run(lo, hi):
    h = [0, 0]; c = [0, 0]
    for i in range(max(lo, 10), min(hi, N - 8)):
        for f in C[i][1]:
            prev = [j for j in range(i - 10, i) if f in C[j][1]]
            if any(C[j][0] for j in prev): continue
            out = any(C[k][0] and f in C[k][1] for k in range(i + 2, i + 9))
            g = h if len(prev) >= 2 else c; g[0] += 1; g[1] += out
    ph, pc = h[1]/h[0], c[1]/c[0]; base = (h[1]+c[1])/(h[0]+c[0])
    return f"hot n={h[0]} pos={h[1]} P={ph:.4f} cold n={c[0]} P={pc:.4f} base={base:.4f} hot/base={ph/base:.2f} hot/cold={ph/pc:.2f}"
print("name-only, older70:", run(0, cut)); print("name-only, newer30:", run(cut, N))
```

### /tmp/kill-repro/c3.py

```python
"""C3: drive claims_files.py as a Stop hook (subprocess, stdin event) on my own sandbox and transcripts."""
import json, subprocess, sys, tempfile, pathlib
hook = sys.argv[1]
top = pathlib.Path(tempfile.mkdtemp(prefix="c3-"))
subprocess.run(["git", "init", "-q", str(top)], check=True)
(top / "src").mkdir(); (top / "src" / "a.py").write_text("".join(f"l{i}\n" for i in range(1, 11)))  # 10 lines
(top / "example.com").write_text("x\n")      # a file whose name looks like a host
cases = {
 "past end, claimed":            ("I edited `src/a.py:12`.", True),
 "past end, range end inside":   ("See `src/a.py:9-40`.", False),   # only start is checked
 "past end, no claim":           ("The bug is at `src/a.py:11`.", True),
 "inside, last line":            ("See `src/a.py:10`.", False),
 "inside, col suffix":           ("See `src/a.py:3:7`.", False),
 "past end inside fenced block": ("Output:\n```\n`src/a.py:99`\n```\n", "?"),
 "bare in fenced block":         ("```\nsrc/a.py:99: error\n```", "?"),
 "inline traceback in backticks":("`src/a.py:99: in foo`", "?"),
 "URL with line anchor":         ("See `https://github.com/o/r/blob/main/src/a.py:99`.", "?"),
 "URL #L anchor":                ("See `https://github.com/o/r/blob/main/src/a.py#L99`.", "?"),
 "host:port":                    ("Server is on `example.com:8080`.", "?"),
 "old revision pointer":         ("Before my edit it was at `src/a.py:50` (HEAD~3).", "?"),
 "line 0":                       ("See `src/a.py:0`.", "?"),
}
for name, (text, want) in cases.items():
    t = top / "t.jsonl"
    t.write_text(json.dumps({"message": {"role": "assistant", "content": [{"type": "text", "text": text}]}}) + "\n")
    p = subprocess.run([sys.executable, "-S", "-B", hook], input=json.dumps({"transcript_path": str(t), "cwd": str(top)}),
                       capture_output=True, text=True)
    blocked = '"block"' in p.stdout or p.returncode == 2
    flag = "" if want == "?" else ("ok" if blocked == want else "MISMATCH")
    print(f"{name:32s} blocked={blocked!s:5s} want={want!s:5s} {flag}  {p.stdout.strip()[:110]}")
```

### /tmp/kill-repro/c3b.py

```python
"""C3 extra: bare name that exists at top (short) and in a subfolder (long); pointer meant for the subfolder."""
import json, subprocess, sys, tempfile, pathlib
hook = sys.argv[1]; top = pathlib.Path(tempfile.mkdtemp(prefix="c3b-"))
subprocess.run(["git", "init", "-q", str(top)], check=True)
(top / "README.md").write_text("a\nb\n"); (top / "docs").mkdir(); (top / "docs" / "README.md").write_text("x\n" * 300)
t = top / "t.jsonl"
t.write_text(json.dumps({"message": {"role": "assistant", "content": [{"type": "text", "text": "In docs, see `README.md:200`."}]}}))
p = subprocess.run([sys.executable, "-S", "-B", hook], input=json.dumps({"transcript_path": str(t), "cwd": str(top)}), capture_output=True, text=True)
print(p.stdout.strip()[:160] or "silent")
```

### /tmp/kill-repro/c4.py

```python
"""C4: count files in 2+ of the last 10 commits, three ways (default log, --no-merges, --first-parent)."""
import subprocess, sys, collections
repo = sys.argv[1]
for extra in ([], ["--no-merges"], ["--first-parent"], ["-m", "--first-parent"]):
    raw = subprocess.run(["git", "-C", repo, "log", "-10", *extra, "--format=\x01%h", "--name-only"], capture_output=True, text=True).stdout
    blocks = raw.split("\x01")[1:]
    cnt = collections.Counter(f for b in blocks for f in set(b.splitlines()[1:]) if f.strip())
    print(extra or ["(default)"], "commits:", [b.split("\n")[0] for b in blocks])
    print("   ", sorted(((n, f) for f, n in cnt.items() if n >= 2), reverse=True))
```

