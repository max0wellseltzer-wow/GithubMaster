"""build.py CORPUS OUTDIR [--model sonnet]: indra-corpus's procedure, built once, every call's usage logged.
Step 1 runs corpus.py as the language page holds it; step 2 one L2 reader per batch; step 3 one core reader
(all of L2 + the latest note) writes hot.md; memory.md = hot + L2. Writes OUTDIR/build_usage.json."""
import json, subprocess, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from ask import ask

PAGE = Path(__file__).resolve().parents[3] / "languages" / "indra-corpus.md"
page = PAGE.read_text(encoding="utf-8")
corpus, out = Path(sys.argv[1]), Path(sys.argv[2]); model = sys.argv[sys.argv.index("--model") + 1] if "--model" in sys.argv else "sonnet"
out.mkdir(parents=True, exist_ok=True)
(out / "corpus.py").write_text(page.split("## corpus.py", 1)[1].split("```python\n", 1)[1].rsplit("\n```", 1)[0] + "\n")
files = sorted(str(p) for p in corpus.glob("*.md"))
print(subprocess.run([sys.executable, str(out / "corpus.py"), str(out / "prep"), *files], capture_output=True, text=True, check=True).stdout)
step2 = page.split("## 2 Detail layer L2", 1)[1].split("## 3", 1)[0]
step3 = page.split("## 3 Core L0 + L1", 1)[1].split("## 4", 1)[0]
log, l2 = [], []
def read(docs, name):
    """One L2 reader over docs; a refused reply (API Error, or an entry missing) is logged and the docs are read again in halves."""
    body = "\n\n".join(f"=== document d{Path(p).name.split('_')[0]} ({v.strip()}) file {Path(p).name}\n{Path(p).read_text()}" for p, v in docs)
    r, u = ask(f"You are an L2 reader in this procedure:\n{step2}\nRead every document below fully and write one entry "
               f"per document, nothing else.\n\n{body}", model); u["step"] = name; log.append(u)
    u["refused"] = r.startswith("API Error") or any(f"[d{Path(p).name.split('_')[0]}]" not in r for p, _ in docs)  # refused, or an entry left out
    print(name, u)
    if not u["refused"]: return [r.strip()]
    if len(docs) == 1: return [f"[d{Path(docs[0][0]).name.split('_')[0]}] (reader refused; not in L2)"]
    h = len(docs) // 2
    return read(docs[:h], name + "a") + read(docs[h:], name + "b")


redo = "--redo" in sys.argv
if redo: log = json.load(open(out / "build_usage.json"))
for man in sorted((out / "prep" / "manifests").glob("batch*.txt")):
    if redo and (out / f"l2_{man.stem}.md").is_file(): l2.append((out / f"l2_{man.stem}.md").read_text()); continue
    part = "\n\n".join(read([l.split("\t") for l in man.read_text().splitlines() if l.strip()], man.name))
    (out / f"l2_{man.stem}.md").write_text(part); l2.append(part)
(out / "l2.md").write_text("\n\n".join(l2) + "\n")
latest = files[-1]
r, u = ask(f"You are the core reader in this procedure:\n{step3}\nWrite hot.md now (markdown, nothing else) from all of "
           f"L2 below plus the latest note. The material is a project's session handoff notes.\n\n=== L2\n{(out / 'l2.md').read_text()}"
           f"\n\n=== latest note {Path(latest).name}\n{Path(latest).read_text()}", model); u["step"] = "core"; log.append(u)
(out / "hot.md").write_text(r.strip() + "\n"); print("core", u)
(out / "memory.md").write_text((out / "hot.md").read_text() + "\n# L2\n\n" + (out / "l2.md").read_text())
json.dump(log, open(out / "build_usage.json", "w"), indent=1)
print("build $%.4f" % sum(x["usd"] for x in log))
