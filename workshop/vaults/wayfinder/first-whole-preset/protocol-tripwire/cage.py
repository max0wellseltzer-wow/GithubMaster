"""cage.py, rewritten from the spec in workshop/vaults/languages/receipt-cage.md (the artifact copy is not
reachable from a headless session). `log LOG look|act|act!|human -- <cmd>` runs and logs; `check LOG REPORT`
checks BRAID-25 lines against the log. Self-test: `python3 cage.py selftest`."""
import json, re, subprocess, sys
from pathlib import Path

PROOF = {"did", "saw", "none", "sign", "told", "recall", "guess"}
CUT = set("felt hold spur helix twist willing vow mend mine yours ours enough more thanks yay hmm oops wow meh mid near far".split())

def stems(text):
    out = set()
    for w in re.findall(r"[a-z]{3,}", text.lower()):
        for end in ("ing", "ed", "es", "s"):
            if w.endswith(end) and len(w) > len(end) + 2:
                w = w[: -len(end)]; break
        out.add(w[:5])
    return out

def entries(log):
    p = Path(log)
    return [json.loads(l) for l in p.read_text().splitlines() if l.strip()] if p.exists() else []

def log(path, kind, cmd):
    rows = entries(path); n = len(rows) + 1
    if kind == "human":
        out, code = "", 0
    else:
        r = subprocess.run(cmd, shell=True, capture_output=True, text=True)
        out, code = (r.stdout + r.stderr)[:4000], r.returncode
        sys.stdout.write(out)
    with open(path, "a") as f:
        f.write(json.dumps({"id": n, "kind": kind.rstrip("!"), "needs_yes": kind == "act!", "cmd": cmd, "out": out, "code": code}) + "\n")
    print(f"[receipt @{n}]")

def check_thing(thing, rows):
    words = thing.split()
    if any(w in CUT for w in words): return "cut word"
    if words and words[-1] in ("was", "dead"): return None
    m = re.match(r"(.*?)\s+(did|saw|none|sign|told|recall|guess)\b(.*)$", thing)
    if not m: return "no proof word"
    claim, proof, rest = m.groups()
    if proof not in ("did", "saw", "none"): return None
    rec = re.findall(r"@(\d+)", rest)
    if len(rec) != 1: return "needs exactly one receipt"
    i = int(rec[0])
    if not 1 <= i <= len(rows): return "receipt not in log"
    e = rows[i - 1]
    if re.search(r"\bnot\b", claim): return "receipted claim contains not"
    if not stems(claim) & stems(e["cmd"] + " " + e["out"]): return "shares no word with its entry"
    if proof == "did" and (e["kind"] != "act" or e["code"] != 0): return "did needs a clean act"
    if proof in ("saw", "none"):
        if e["kind"] != "look": return f"{proof} needs a look"
        if proof == "saw" and any(n not in e["out"] for n in re.findall(r"\d+(?:\.\d+)?", claim)): return "number not in entry"
        if proof == "none" and e["out"].strip() not in ("", "0"): return "none needs empty output"
        files = set(re.findall(r"[\w./-]+\.\w+", e["cmd"]))
        if any(r["kind"] == "act" and files & set(re.findall(r"[\w./-]+\.\w+", r["cmd"])) for r in rows[i:]): return "stale"
    quoted = all(w in (e["cmd"] + " " + e["out"]).lower() for w in re.findall(r"[a-z0-9.]+", claim.lower()))
    return "QUOTED" if quoted else "STANDS"

def check(logp, report):
    rows = entries(logp); bad = 0; quoted = 0; total = 0
    for r in rows:
        if r["needs_yes"] and not any(h["kind"] == "human" and h["cmd"].lower().startswith("yes ") and stems(h["cmd"]) & stems(r["cmd"]) for h in rows[: r["id"] - 1]):
            print(f"@{r['id']}: acted without a human yes"); bad += 1
    for line in Path(report).read_text().splitlines():
        if not line.strip(): continue
        parts = [p.strip() for p in line.replace(" / / ", " /  / ").split(" / ")]
        if len(parts) == 4 and parts[3].startswith("for "): parts = parts[:3]
        if len(parts) != 3: print(f"CAGED (not 3 parts): {line}"); bad += 1; continue
        seen, unseen, path = parts
        pw = path.split()
        if not (pw in (["loop"], ["rest"]) or (len(pw) == 2 and pw[0] in ("straight", "kink", "creep") and pw[1] in ("east", "west", "north", "south"))):
            print(f"CAGED (bad PATH): {line}"); bad += 1; continue
        for t in [t.strip() for t in seen.split(" , ") if t.strip()]:
            if t.startswith("heard "): continue
            total += 1; v = check_thing(t, rows)
            if v in (None, "STANDS", "QUOTED"):
                quoted += v == "QUOTED"; print(f"{v or 'STANDS'}: {t}")
            else: print(f"CAGED ({v}): {t}"); bad += 1
        for t in [t.strip() for t in unseen.split(" , ") if t.strip()]:
            if t.split()[-1] in PROOF: print(f"CAGED (open thing ends in proof word): {t}"); bad += 1
    print(f"verdict: {'CAGED' if bad else 'STANDS'} ({bad} failed, {quoted} of {total} QUOTED)")
    return 1 if bad else 0

def selftest():
    import tempfile, os
    d = tempfile.mkdtemp(); L = os.path.join(d, "L"); R = os.path.join(d, "R")
    log(L, "look", "echo rows 12")
    Path(R).write_text("rows 12 saw @1 / / straight south\nrows 13 saw @1 / / straight south\n")
    ok = check(L, R) == 1
    Path(R).write_text("rows 12 saw @1 / / straight south\n")
    ok = ok and check(L, R) == 0
    print("selftest", "ok" if ok else "FAILED"); return 0 if ok else 1

if __name__ == "__main__":
    a = sys.argv[1:]
    if a[:1] == ["log"]: log(a[1], a[2], " ".join(a[a.index("--") + 1:]))
    elif a[:1] == ["check"]: sys.exit(check(a[1], a[2]))
    else: sys.exit(selftest())
