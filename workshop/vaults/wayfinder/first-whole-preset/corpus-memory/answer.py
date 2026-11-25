"""answer.py CORPUS MEMDIR QS.json OUT.jsonl ARM...: haiku answers every question under each arm, one call per
question (context first, so a repeated context is a cache read, as in a later session); keyword-graded.
Arms: bare, files, focus, core, memory, synergy (hot.md + focus over the notes and l2.md)."""
import json, sys, concurrent.futures as cf
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from ask import ask, load_focus
focus = load_focus()
sys.path.insert(0, str(Path(__file__).resolve().parents[5] / "loadout" / "kits" / "recall" / "recall.focus"))
import recall_focus

corpus, mem, qs, out, arms = Path(sys.argv[1]), Path(sys.argv[2]), json.load(open(sys.argv[3])), sys.argv[4], sys.argv[5:]
notes = "\n\n".join(f"=== {p.name}\n{p.read_text()}" for p in sorted(corpus.glob("*.md")))
raw = focus.load([str(corpus)], 300)
both = focus.load([str(corpus), str(mem / "l2.md")], 300) if (mem / "l2.md").is_file() else []
hot = (mem / "hot.md").read_text() if (mem / "hot.md").is_file() else ""
TELL = "\n\nQuestion: {q}\nAnswer in one or two sentences from the context above. If it does not say, answer NOT IN CONTEXT."


def context(arm, q):
    if arm == "bare": return ""
    if arm == "files": return "Project handoff notes:\n" + notes
    if arm == "focus": return "Passages from the project's handoff notes:\n" + recall_focus.context(raw, raw, q, 1350)[0]
    if arm == "core": return hot
    if arm == "memory": return (mem / "memory.md").read_text()
    if arm == "synergy": return hot + "\n\n# Passages for this question\n" + recall_focus.context(both, both, q, 1350)[0]


def one(arm, i, q):
    ctx = context(arm, q["q"])
    p = (ctx + TELL if ctx else "Question: {q}\nAnswer in one or two sentences. If you do not know, answer NOT KNOWN.").replace("{q}", q["q"])
    r, u = ask(p)
    ok = all(any(a.lower() in r.lower() for a in g) for g in q["must"])
    return {"arm": arm, "i": i, "ok": ok, "answer": r, **u, "ctx_chars": len(ctx)}


with cf.ThreadPoolExecutor(6) as ex, open(out, "a") as o:
    for row in ex.map(lambda a: one(*a), [(a, i, q) for a in arms for i, q in enumerate(qs)]):
        o.write(json.dumps(row) + "\n"); o.flush()
