"""Ask the brain's own free search (brain/ask.py) the 23 ablation questions, twice: as the tool is, and with the pasted transcript
and the machine-made idea drafts left out of its index. Reports where each question's source passage ranked, whether the known
wrong (stale) answer surfaced, and how the index is made up. No model calls. Writes only its two index caches in the temp folder.
Run: python -I -B brain/ideas/2026-11-05_poking-the-brain/lookup_replay.py [--with-self]"""
import collections
import importlib.util
import json
import re
import sys
import tempfile
from pathlib import Path

BRAIN = Path(__file__).resolve().parents[2]
BULK = {"Planvibes", "ideas/2026-11-01_protocol-skills", "ideas/2026-11-01_primordial-soup", "ideas/2026-11-02_slop-mining"}


def load_ask():
    spec = importlib.util.spec_from_file_location("ask", BRAIN / "ask.py")
    ask = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(ask)
    ask.ROOT = BRAIN
    return ask


def replay(ask, label, skip, questions):
    ask.SKIP = set(skip)
    ask.CACHE = Path(tempfile.gettempdir()) / f"brain_ask_poke_{len(skip)}.json"
    passages = ask.load(rebuild=True)
    folders = collections.Counter(p["f"].split("/")[0] for p in passages)
    print(f"\n== {label}: {len(passages)} passages from {len({p['f'] for p in passages})} files")
    print("passages by top folder:", folders.most_common(8))
    found = stale = outside_right = outside = 0
    for q in questions:
        words = re.sub(r"Answer in one or two short sentences\.?", "", q["prompt"])
        hits = ask.search(re.sub(r"[`\"']", " ", words), passages, 5)
        base = Path(q["source"]).name
        rank = next((i + 1 for i, (_, p) in enumerate(hits) if Path(p["f"]).name == base and abs(p["l"] - q["line"]) <= 6), None)
        is_stale = any(q["wrong_re"] and re.search(q["wrong_re"], p["t"], re.IGNORECASE | re.DOTALL) for _, p in hits)
        in_brain = q["source"].startswith("brain/")
        top = f"{hits[0][1]['f']}:{hits[0][1]['l']}" if hits else "NOT IN THE BRAIN"
        found += bool(rank)
        stale += is_stale
        outside += not in_brain
        outside_right += (not in_brain) and not hits
        print(f"  {q['id']:22} {q['kind']:8} truth {'in brain ' if in_brain else 'outside  '} source rank {rank or '-':>2}  {'STALE ' if is_stale else ''}top: {top}")
    mem = [q for q in questions if q["kind"] == "memory"]
    print(f"memory sources in the top 5: {found}/{len(mem)}; truth-outside questions answered NOT IN THE BRAIN: {outside_right}/{outside}; stale passage in any top 5: {stale}")


def main():
    questions = json.loads((BRAIN / "library" / "ablation" / "questions.json").read_text(encoding="utf8"))
    ask = load_ask()
    with_self = "--with-self" in sys.argv[1:]  # keep this study's own files in the index, to show what that does
    own = set() if with_self else {"ideas/2026-11-05_poking-the-brain"}
    base = set(ask.SKIP) | own
    print("study folder indexed" if with_self else "study folder skipped (pass --with-self to index it)")
    replay(ask, "A. ask.py as it is", base, questions)
    print("\nfolders left out in B:", sorted(BULK))
    replay(ask, "B. without the pasted transcript and the machine-made drafts", base | BULK, questions)
    return 0


if __name__ == "__main__":
    sys.exit(main())
