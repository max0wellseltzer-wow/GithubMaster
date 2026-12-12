"""Optional feed packs for the soup: new real objects with fact sheets, ready to merge into facts.json.

  python feed_pack.py build NAME [N]   write feed_packs/NAME/objects.json: up to N files the soup has never seen
  python feed_pack.py apply NAME       merge a pack into facts.json (keeps a dated backup; never overwrites a key)

Reads heads and counts only, like `forge2.py facts`. Calls no model. A pack is optional: nothing reads it until applied.
"""
import importlib.util as u, json, pathlib, random, shutil, sys, time

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[2]
FACTS = HERE / "facts.json"
PACKS = HERE / "feed_packs"
# (folder, track, glob). Autotrade was the thinnest track (28 of 130 objects), so it gets the most room.
POOLS = [("tv-forge", "autotrade", "**/*"), ("tv-lens", "autotrade", "**/*"), ("tv-exec", "autotrade", "**/*"), ("tv-desk", "autotrade", "**/*"),
         ("plans", "autotrade", "*.md"), ("shared", "memory", "*.jsonl"), ("brain/handoffs", "memory", "*.md"), ("brain/_me", "memory", "*.md"),
         ("brain/savings", "general", "*.md"), ("brain/ideas", "general", "*.md"), ("factory/record", "memory", "*.jsonl")]
SHARE = {"autotrade": 0.45, "memory": 0.35, "general": 0.20}
TEXT = {".md", ".py", ".jsonl", ".json", ".toml", ".txt", ".csv", ".tsv", ".log", ".ps1", ".bat", ".yml", ".yaml"}


def forge():
    s = u.spec_from_file_location("forge2", HERE / "forge2.py")
    m = u.module_from_spec(s)
    s.loader.exec_module(m)
    return m


def build(name, n=120):
    F = forge()
    fx = json.loads(FACTS.read_text(encoding="utf8"))
    rng = random.Random(name)
    by = {t: [] for t in SHARE}
    for folder, track, pat in POOLS:
        for p in sorted((ROOT / folder).glob(pat)):
            rel = p.relative_to(ROOT).as_posix()
            if (p.is_file() and p.suffix in TEXT and 0 < p.stat().st_size and rel not in fx and not F.SKIP.search(rel)
                    and "/.git" not in rel and "__pycache__" not in rel and "primordial-soup" not in rel):
                by[track].append(rel)
    out = {}
    for t, share in SHARE.items():
        pick = rng.sample(by[t], min(len(by[t]), round(n * share)))
        for rel in sorted(pick):
            out[rel] = dict(track=t, facts=F.fact_sheet(ROOT / rel))
    d = PACKS / name
    d.mkdir(parents=True, exist_ok=True)
    (d / "objects.json").write_text(json.dumps(out, indent=1) + "\n", encoding="utf8", newline="\n")
    print(f"{len(out)} new objects:", {t: sum(v['track'] == t for v in out.values()) for t in SHARE}, "pool sizes:", {t: len(v) for t, v in by.items()})


def apply(name):
    new = json.loads((PACKS / name / "objects.json").read_text(encoding="utf8"))
    fx = json.loads(FACTS.read_text(encoding="utf8"))
    shutil.copy2(FACTS, HERE / f"facts.before_{name}_{time.strftime('%Y%m%d-%H%M')}.json")
    added = [k for k in new if k not in fx and (ROOT / k).exists()]
    for k in added:
        fx[k] = new[k]
    FACTS.write_text(json.dumps(fx, indent=1) + "\n", encoding="utf8", newline="\n")
    print(f"added {len(added)} of {len(new)}; facts.json now {len(fx)} objects")


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[:1] == ["build"]:
        build(a[1], int(a[2]) if len(a) > 2 else 120)
    elif a[:1] == ["apply"]:
        apply(a[1])
    else:
        raise SystemExit(__doc__)
