"""How the brain folder grew, and which of its files get rewritten, from git history. Reads git only; writes nothing.
Run: python -I -B brain/ideas/2026-11-05_poking-the-brain/brain_history.py
Needs history back to 2026-10-27: a shallow clone must be deepened first (git fetch --deepen=500 origin main)."""
import collections
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
WATCH = ("CLAUDE.md", "brain/CLAUDE.md", "brain/CONTEXT.md", "brain/_me/global-CLAUDE.md", "brain/_lineage.md")


def git(*args):
    r = subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True, encoding="utf8", errors="replace", check=False)
    return r.returncode, r.stdout


def sizes_at(sha):
    out = {}
    for line in git("ls-tree", "-r", "-l", sha, "--", "brain")[1].splitlines():
        meta, path = line.split("\t", 1)
        kind, size = meta.split()[1], meta.split()[3]
        if kind == "blob":
            out[path] = int(size) if size != "-" else 0
    return out


def main():
    log = git("log", "--format=%H %ad", "--date=short", "--", "brain")[1].splitlines()
    if not log:
        print("no brain history in this clone")
        return 1
    by_day = collections.OrderedDict()
    for line in log:
        sha, day = line.split()
        by_day.setdefault(day, []).append(sha)
    print(f"{len(log)} commits touched brain/ between {min(by_day)} and {max(by_day)}")
    print("day | commits | files | bytes | handoffs | ideas | library | _archive   (the tree at that day's last commit)")
    for day in sorted(by_day):
        s = sizes_at(by_day[day][0])
        per = collections.Counter()
        for k, v in s.items():
            per[k.split("/")[1]] += v
        print(f"{day} | {len(by_day[day])} | {len(s)} | {sum(s.values()):,} | {per['handoffs']:,} | {per['ideas']:,} | {per['library']:,} | {per['_archive']:,}")
    names = collections.Counter(p for p in git("log", "--format=", "--name-only", "--", "brain")[1].splitlines() if p.startswith("brain/"))
    print("\nmost rewritten brain files (commits that changed the file):")
    for p, n in names.most_common(15):
        print(f"{n:4}  {p}")
    for f in WATCH:
        hist = git("log", "--format=%h %ad %s", "--date=short", "--", f)[1].splitlines()
        print(f"\n{f}: {len(hist)} commits (newest first; size of the file after each)")
        for h in hist[:14]:
            rc, text = git("show", f"{h.split()[0]}:{f}")
            size = len(text.encode("utf8")) if rc == 0 else 0
            print(f"  {h[:110]}  -> {size:,} bytes")
    return 0


if __name__ == "__main__":
    sys.exit(main())
