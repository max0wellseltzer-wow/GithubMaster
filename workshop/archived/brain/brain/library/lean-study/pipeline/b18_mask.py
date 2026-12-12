"""b18_mask.py: price free compaction on real sessions. Instead of a model-written summary, at a threshold replace tool results older than the last K replies with short stubs, keeping all conversation text. No model call; a re-write of the smaller context at the next reply. Compared with today's real bill, with no restarts at all, and with a note and /clear."""
import sys
from collections import defaultdict
sys.path.insert(0, r"C:\Autotrade\tools")
from cost_truth import ROOT, TS, finish, scan_file, simulate, PRICE, OTHER
since = TS("2026-10-24T00:00:00+00:00")
files = []
for f in ROOT.rglob("*.jsonl"):
    if f.stat().st_mtime < since:
        continue
    sub = "subagents" in str(f)
    reps = scan_file(f, since, 1e12)
    if reps:
        finish(reps, sub)
        files.append({"reps": reps, "sub": sub, "sid": f.stem})
TOOLISH = lambda k: not (k in ("user", "reminder", "notice", "agent-msg") or k.startswith("att:"))
def price(r, sub, base_w_real=True):
    p = PRICE.get(r.model, OTHER)
    return p, (p[2] if r.w1 >= r.w5 else p[1])
def run(T, K, refetch, stub=25, keep=None):
    """Main sessions never compact by model; above T, mask. Subagents as billed. refetch: share of masked tokens that must be read again later."""
    total = 0.0
    n_mask = 0
    for f in files:
        reps = f["reps"]
        if f["sub"]:
            total += sum(r.cost for r in reps if not keep or keep(r))
            continue
        ctx, last = 0, 0
        live = []      # [reply index, tool tokens still unmasked]
        for i, r in enumerate(reps):
            if keep and not keep(r):
                continue
            p, w = price(r, False)
            out = r.o * p[4]
            if i == 0 or ctx == 0:
                ctx = r.ctx
                total += (ctx * w + r.i * p[0] + out) / 1e6
                last = r.ts
                continue
            gap = r.ts - last
            last = r.ts
            if r.first:          # a real compaction or /clear happened here: in this world it did not
                total += (ctx * p[3] + r.i * p[0] + out) / 1e6
                continue
            new = r.new
            tot = sum(it[1] for it in r.items) or 1
            q = reps[i - 1]
            shared = max(new - (q.o - q.th) * 1.05 - q.th * .48, 0)
            tools = shared * sum(it[1] for it in r.items if TOOLISH(it[0])) / tot
            old = [e for e in live if e[0] < i - K and e[1] > 0]
            masked = sum(e[1] for e in old)
            if T and ctx > T and masked >= 30000:     # only when it frees enough to pay for the re-write
                for e in old:
                    e[1] = 0
                ctx = ctx - masked + stub * len(old)
                total += ctx * w / 1e6          # one re-write at the smaller size
                n_mask += 1
                new += masked * refetch         # what must be fetched again comes back in as new content
            elif r.cold or r.bust or gap > 3300:
                total += ctx * w / 1e6
            else:
                total += ctx * p[3] / 1e6
            total += (new * w + r.i * p[0] + out) / 1e6
            ctx += new
            if tools > 0:
                live.append([i, tools])
    return total, n_mask
cut = TS("2026-10-29T00:00:00+00:00")
wins = [("all", None), ("since 10-29", lambda r: r.ts >= cut)]
bill = {n: sum(r.cost for f in files for r in f["reps"] if not k or k(r)) for n, k in wins}
print("list $:  all history / since 10-29. The billed line is real; the rest are simulated, which alone adds about 6%.")
print("  real bill".ljust(62) + "".join(f"{bill[n]:9.0f}" for n, k in wins))
print("  simulator, no change".ljust(62) + "".join(f"{simulate(files, keep=k):9.0f}" for n, k in wins))
print("  masking simulator, no masking, never restarting".ljust(62) + "".join(f"{run(None, 10, 0, keep=k)[0]:9.0f}" for n, k in wins))
for name, kw in (("no restarts at all", dict(nocompact=True)), ("note and /clear above 175k, 20k re-learning", dict(nocompact=True, T=175e3, pen=20000)), ("note and /clear above 150k, 20k re-learning", dict(nocompact=True, T=150e3, pen=20000))):
    print(f"  {name}".ljust(62) + "".join(f"{simulate(files, keep=k, **kw):9.0f}" for n, k in wins))
print("FREE COMPACTION, main sessions never restart")
for T in (100e3, 150e3, 200e3, 300e3):
    for K in (5, 10, 20):
        for refetch in (0.1, 0.3):
            row, ms = "", 0
            for n, k in wins:
                c, m = run(T, K, refetch, keep=k)
                row += f"{c:9.0f}"
                ms = max(ms, m)
            print(f"  above {int(T/1000):3}k, keep last {K:2} replies' results, {int(refetch*100):2}% re-read".ljust(62) + row + f"  ({ms} maskings)")
