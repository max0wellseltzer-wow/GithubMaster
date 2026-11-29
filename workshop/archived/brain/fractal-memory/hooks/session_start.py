#!/usr/bin/env python3
"""SessionStart hook: print the cheap core so Claude never opens the big notes first.
Repacks stale packs first (pure Python, costs no Claude usage). Output capped at ~4 KB."""
import os, subprocess, sys
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FZ = os.path.join(HERE, "fz.py"); PK = os.path.join(HERE, "packs")
def newest(globs):
    import glob; root = os.path.dirname(HERE)
    return max((os.path.getmtime(f) for g in globs for f in glob.glob(os.path.join(root, g))), default=0)
try:
    srcs = [l.split()[2:] for l in open(os.path.join(HERE, "packs.txt")) if l.strip() and not l.startswith("#")]
    stale = any(not os.path.exists(os.path.join(PK, l[0])) for l in
                [x.split() for x in open(os.path.join(HERE, "packs.txt")) if x.strip() and not x.startswith("#")])
    if stale or newest([g for s in srcs for g in s if "*" in g or g.endswith(".md")]) > min(
            os.path.getmtime(os.path.join(PK, f)) for f in os.listdir(PK)):
        subprocess.run([sys.executable, "-B", FZ, "repack"], capture_output=True, timeout=60)
except Exception as e:
    print(f"[fractal-memory] repack skipped: {e}")
out = ["[fractal-memory] SAVE MODE ON. Core below; fetch more only by key. Never cat a .fzm or big file.",
       "Rules: answer first | no unasked work | grep/offset reads | fz.py find before opening files | ask Max before saving memory/rules."]
core = subprocess.run([sys.executable, "-B", FZ, "peek", os.path.join(PK, "brain-core.fzm")], capture_output=True, text=True).stdout
out.append(core.strip()[:2500])
out.append("Packs: brain-core | handoffs | skills (2.5k skill cards). Cmd: python3 fractal-memory/fz.py find fractal-memory/packs/<pack>.fzm WORDS -> get KEY")
br = sorted(f[:-6] for f in os.listdir(os.path.join(HERE, "braces")) if f.endswith(".brace"))
out.append("Braces (auto-injected per prompt when they match): " + ", ".join(br))
print("\n".join(out)[:4000])
