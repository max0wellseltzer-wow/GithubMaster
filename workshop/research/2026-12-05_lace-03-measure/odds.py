"""The p values in README.md: an exact permutation test on tokens per run, one-sided.
    python3 -B odds.py    (reads the two jsonl files beside it)"""
import itertools, json, statistics as s
from pathlib import Path
HERE = Path(__file__).resolve().parent


def p_more(on, off):
    """Chance that relabelling the runs makes `on` cost at least as much more than `off` as it did."""
    allv, d, n, k = on + off, s.mean(on) - s.mean(off), 0, 0
    for c in itertools.combinations(range(len(allv)), len(on)):
        a = [allv[i] for i in c]; b = [allv[i] for i in range(len(allv)) if i not in c]
        k += 1; n += (s.mean(a) - s.mean(b)) >= d
    return n / k


w = [json.loads(l) for l in open(HERE / "watch_ci_ab.jsonl")]
on, off = [r["tokens"] for r in w if r["arm"] == "on"], [r["tokens"] for r in w if r["arm"] == "off"]
print(f"watch-ci: on {s.mean(on):.0f} off {s.mean(off):.0f} ({s.mean(on)/s.mean(off)-1:+.0%}), p(on costs more by chance) {p_more(on, off):.3f}")
g = [json.loads(l) for l in open(HERE / "digest_ab.jsonl")][1:]
g = [r for r in g if r["q"] != "right"]          # the `right` question is void: see README
on, off = [r["tokens"] for r in g if r["arm"] == "on"], [r["tokens"] for r in g if r["arm"] == "off"]
print(f"usage-digest (most, cost): on {s.mean(on):.0f} off {s.mean(off):.0f} ({s.mean(on)/s.mean(off)-1:+.0%}), "
      f"p(on costs more by chance) {p_more(on, off):.3f}")

# the void question's two readings, from usage.txt at the commit the digest A/B ran on (its first row)
import subprocess
sha = json.loads(open(HERE / "digest_ab.jsonl").readline())["sha"]
text = subprocess.run(["git", "-C", str(HERE), "show", f"{sha}:workshop/bench/usage.txt"], capture_output=True, text=True).stdout
x = [r for r in map(json.loads, filter(str.strip, text.splitlines())) if r.get("arm") == "x-apex" and r.get("cost_list_usd") is not None]
print(f"x-apex RIGHT rows: with a sheet field {sum(r.get('verdict') == 'RIGHT' for r in x if 'sheet' in r)}, "
      f"with a non-empty sheet {sum(r.get('verdict') == 'RIGHT' for r in x if r.get('sheet'))}, "
      f"rows with an empty sheet {sum('sheet' in r and not r.get('sheet') for r in x)}")
