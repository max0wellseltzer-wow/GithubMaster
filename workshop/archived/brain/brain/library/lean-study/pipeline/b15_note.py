"""b15_note.py: is the free note good enough? For recent sessions that ended with a model-written handoff, build the auto note from the transcript up to just before that handoff, give it to a fresh Sonnet, ask for the job and next step, and print that beside the real "Exact next step"."""
import glob, json, os, re, subprocess, sys, tempfile
from pathlib import Path
root = Path.home() / ".claude/projects"
hand = sorted(glob.glob(r"C:\Autotrade\brain\handoffs\2026-10-3*.md"), reverse=True)
done = 0
for h in hand:
    if done >= 6:
        break
    sid8 = re.search(r"_([0-9a-f]{8})\.md$", h)
    if not sid8:
        continue
    t = next(iter(root.rglob(sid8.group(1) + "*.jsonl")), None)
    if t is None or "subagents" in str(t):
        continue
    text = open(h, encoding="utf-8").read()
    m = re.search(r"## Exact next step\s*\n(.*?)(?:\n## |\Z)", text, re.S)
    if not m:
        continue
    name = os.path.basename(h)
    lines = open(t, encoding="utf-8", errors="replace").readlines()
    cut = next((i for i, l in reversed(list(enumerate(lines))) if name in l), len(lines))
    while cut > 0 and '"type":"user"' not in lines[cut - 1][:300]:
        cut -= 1
    tmpd = tempfile.mkdtemp()
    trunc = os.path.join(tmpd, t.name)
    open(trunc, "w", encoding="utf-8").writelines(lines[:max(cut - 1, 1)])
    outd = os.path.join(tmpd, "notes")
    os.makedirs(outd)
    sys.path.insert(0, r"C:\Autotrade\tools")
    import auto_note
    built = auto_note.build(Path(trunc))
    note = max(built, key=len)
    if len(note) < 200:
        print("== ", name, "auto_note gave", len(note), "chars")
        done += 1
        continue
    q = ("A session was cut off. Below is an automatic note about it, made with no model. From it alone, say in at most 3 sentences what the job was and exactly what the next step is. If the note does not tell you, say what is missing.\n\n" + note)
    r = subprocess.run(["claude", "-p", q, "--model", "sonnet", "--effort", "low", "--tools", "", "--output-format", "json", "--no-session-persistence"], cwd=tmpd, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=240, stdin=subprocess.DEVNULL)
    try:
        ans = json.loads(r.stdout).get("result", "")
    except ValueError:
        ans = "NO JSON " + r.stdout[:100]
    print(f"== {name}  note {len(note)} chars, about {len(note)//4} tok")
    print("  REAL:", re.sub(r"\s+", " ", m.group(1))[:300])
    print("  FROM FREE NOTE:", re.sub(r"\s+", " ", ans)[:420])
    done += 1
