"""List the unread videos from GUIDE.md; keep those whose title is about token use; pull captions one at a time, 15 s apart, stop at any block."""
import re
import subprocess
import sys
import time
from pathlib import Path

GUIDE = Path("C:/Autotrade/brain/library/lean-study/GUIDE.md")
YT = "C:/Autotrade/brain/library/lean-study/pipeline/yt.py"
SP = Path(sys.argv[1])  # scratch folder; needs PYTHONPATH to a pip --target with youtube-transcript-api
KEY = re.compile(r"claude|token|context|prompt|cach|agent|llm|cost|usage|limit|compact|subagent", re.I)

rows = []
for line in GUIDE.read_text(encoding="utf-8").splitlines():
    m = re.match(r"- \[(.+?)\]\(https://www\.youtube\.com/watch\?v=([\w-]{11})[^)]*\)(.*)", line)
    if not m or re.search(r"\|\s*read\b", m.group(3)):
        continue
    rows.append((m.group(2), m.group(1)))
picked = [r for r in rows if KEY.search(r[1])]
print("unread", len(rows), "picked by title", len(picked), flush=True)
(SP / "caps_picked.txt").write_text("\n".join(f"{i} {t}" for i, t in picked), encoding="utf-8")
if "--pull" not in sys.argv:
    for i, t in picked:
        print(i, t[:90])
    sys.exit()
for vid, _ in picked:
    if (SP / "caps" / f"{vid}.txt").exists():
        continue
    out = subprocess.run([sys.executable, "-B", YT, "caps", str(SP / "caps"), vid], capture_output=True, text=True).stdout
    print(out.strip().splitlines()[0] if out.strip() else "no output", flush=True)
    if "BLOCKED" in out:
        print("stopped at the block", flush=True)
        break
    time.sleep(15)
print("end", flush=True)
