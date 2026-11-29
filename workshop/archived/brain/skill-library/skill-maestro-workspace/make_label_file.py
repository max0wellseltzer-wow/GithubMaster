"""Build LABEL_ME (argv[2]) from Max's real prompts in the transcript index (argv[1]): 60 prompts (seeded sample,
6+ routable words, no pastes, not already a probe), each with 8 candidate skills (Maestro's pool top, shuffled so
the order does not lead) and a box to tick. `python make_label_file.py --read LABEL_ME OUT.tsv` turns the ticks into a
probe file (prompt TAB acceptable skills)."""
import importlib.util
import json
import random
import re
import sys
from pathlib import Path

root = Path.home() / ".claude" / "skills"


def build(index: Path, out: Path, n: int = 60, seed: int = 20261018) -> None:
    spec = importlib.util.spec_from_file_location("maestro", root / "skill-maestro" / "maestro.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    L = m.Library(root, (Path("C:/Autotrade/.claude/skills"),))
    L.cache_dir = Path.home() / ".claude" / "skill-maestro-state"
    seen = set()
    for f in ("probes_real.tsv", "probes_heldout.tsv"):
        for ln in (root / "skill-finder" / f).read_text(encoding="utf-8").splitlines():
            seen.add(ln.split("\t")[0].strip().lower())
    pool = []
    for line in index.read_text(encoding="utf-8").splitlines():
        r = json.loads(line)
        t = r["text"]
        if "<pasted_content" in t or "<agent-message" in t or "session is being continued" in t or "<command-" in t:
            continue
        t = " ".join(t.split())
        if len(L.fs._tokens(t)) < 6 or len(t) > 400 or t.lower() in seen:
            continue
        pool.append(t)
    pool = sorted(set(pool))
    pick = random.Random(seed).sample(pool, min(n, len(pool)))
    lines = ["# Label me: which skills SHOULD answer each of your real prompts?",
             "",
             "For each prompt, put an x in the box of every skill that would be a GOOD pick ([x]). Leave the rest.",
             "None fit? Write the right skill's name on the 'other:' line, or leave it empty. Order means nothing",
             "(it is shuffled). Your ticks become the test set Maestro is judged on from now on.",
             ""]
    rng = random.Random(seed + 1)
    for i, q in enumerate(pick, 1):
        cands = [x["name"] for x in L.fused(q)[:8]]
        rng.shuffle(cands)
        lines += [f"## P{i:02d}", f"> {q}", ""] + [f"- [ ] {c}" for c in cands] + ["- other: ", ""]
    out.write_text("\n".join(lines), encoding="utf-8")
    print(f"{len(pick)} prompts from {len(pool)} eligible -> {out}")


def read(label: Path, out: Path) -> None:
    txt = label.read_text(encoding="utf-8")
    rows = []
    for block in re.split(r"^## P\d+\s*$", txt, flags=re.M)[1:]:
        q = re.search(r"^> (.+)$", block, re.M)
        ticks = re.findall(r"^- \[[xX]\] (\S+)", block, re.M)
        other = re.search(r"^- other:\s*(.+)$", block, re.M)
        good = ticks + ([w.strip() for w in other.group(1).split(",") if w.strip()] if other else [])
        if q and good:
            rows.append(f"{q.group(1)}\t{','.join(good)}")
    out.write_text("# Max's labels (LABEL_ME), prompt TAB acceptable skills\n" + "\n".join(rows) + "\n", encoding="utf-8")
    print(f"{len(rows)} labelled prompts -> {out}")


if __name__ == "__main__":
    if sys.argv[1] == "--read":
        read(Path(sys.argv[2]), Path(sys.argv[3]))
    else:
        build(Path(sys.argv[1]), Path(sys.argv[2]))
