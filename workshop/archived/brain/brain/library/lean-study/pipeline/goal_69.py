"""Goal 69: survival of added lines within 7 days. Method: git log --numstat, FIFO matching of later deletions in the same file
within 7 days against earlier additions. PROXY: a deletion is assumed to remove the oldest still-young added line."""
import subprocess, time, collections, re
from pathlib import Path
R = Path("C:/Autotrade")
SUBS = "tv-core tv-screener tv-harvest tv-ledger tv-forward tv-tests tv-lab tv-guard tv-shapes quality-kit tv-blend".split()
NOW = time.time()
OUT = []
def log(*a):
    s = " ".join(str(x) for x in a); print(s); OUT.append(s)

def analyse(name, path):
    t0 = time.time()
    p = subprocess.Popen(["git", "-C", str(path), "log", "--since=37.days", "--no-merges", "--reverse", "--numstat", "--format=@%H|%ct|%s"],
                         stdout=subprocess.PIPE, text=True, encoding="utf-8", errors="replace")
    commits = []; cur = None
    for line in p.stdout:
        if time.time() - t0 > 120:
            p.kill(); log(name, "TIME CAP hit, partial"); break
        line = line.rstrip("\n")
        if line.startswith("@"):
            h, ts, subj = line[1:].split("|", 2); cur = dict(h=h, ts=int(ts), subj=subj, files=[]); commits.append(cur)
        elif line and cur is not None:
            a, d, f = line.split("\t", 2)
            if a != "-":
                cur["files"].append((f, int(a), int(d)))
    cutoff = NOW - 30 * 86400
    q = collections.defaultdict(list)   # file -> [[ts, remaining, commit_in_window]]
    added = rew = 0; rew_big = added_big = 0; reverts = 0; n = 0
    for c in commits:
        inwin = c["ts"] >= cutoff
        if inwin:
            n += 1
            if re.match(r"(?i)revert", c["subj"]): reverts += 1
        for f, a, d in c["files"]:
            lst = q[f]
            lst[:] = [x for x in lst if x[0] >= c["ts"] - 7 * 86400 and x[1] > 0]
            rem = d
            for x in lst:
                if rem <= 0: break
                take = min(rem, x[1]); x[1] -= take; rem -= take
                if x[2]: rew += take
                if x[2] and x[3]: rew_big += take
            if inwin:
                big = a > 3000   # likely bulk/generated import
                added += a
                if big: added_big += a
                lst.append([c["ts"], a, True, big])
    # rew counted the matched lines among window commits' additions
    log(f"{name}: commits30d={n} added_lines={added} rewritten_or_deleted_within7d={rew} share={rew/added:.1%}" if added else f"{name}: commits30d={n} no added lines",
        f"| excluding single-file adds>3000 lines: added={added-added_big} rewritten={rew-rew_big} share={(rew-rew_big)/max(added-added_big,1):.1%} | revert commits={reverts} | {time.time()-t0:.0f}s")
    return n, added, rew, added - added_big, rew - rew_big, reverts

log("Goal 69 survival. Method: git log --numstat, FIFO matching of later same-file deletions within 7d to earlier adds (proxy, not blame).")
log("Weakness: any deletion counts (formatting, moves, data regeneration); a line removed after 7d or in another file is missed; renames not followed; late-window commits (<7d old) have a shorter observation window, biasing share down.")
tot = [0] * 6
for nm, pth in [("root", R)] + [(s, R / s) for s in SUBS]:
    if not (pth / ".git").exists():
        log(nm, "no .git (not a submodule checkout here)"); continue
    r = analyse(nm, pth); tot = [x + y for x, y in zip(tot, r)]
log(f"TOTAL commits={tot[0]} added={tot[1]} rewritten={tot[2]} share={tot[2]/max(tot[1],1):.1%}; excl-bulk added={tot[3]} rewritten={tot[4]} share={tot[4]/max(tot[3],1):.1%}; reverts={tot[5]}")
Path("C:/Autotrade/brain/library/lean-study/evidence/goal_69.txt").write_text("\n".join(OUT) + "\n", encoding="utf-8")
