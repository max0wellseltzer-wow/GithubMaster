"""harvest_objects: pour the rest of the brain and Autotrade into the soup as objects, each with a fact sheet.
Max, 2026-11-02: "cross pollinate it with other fascinating and favorite parts of the brain AND autotrade".
Reads heads and counts only (forge2.fact_sheet). Writes soup2/objects2.json beside facts.json, which it never touches.

  python harvest_objects.py          build objects2.json and print the census
"""
import hashlib, importlib.util as u, json, pathlib, re, sys

HERE = pathlib.Path(__file__).resolve().parent          # soup2/
SOUP = HERE.parent
ROOT = SOUP.parents[2]
sys.stdout.reconfigure(encoding="utf8", errors="replace")
s = u.spec_from_file_location("forge2", SOUP / "forge2.py")
F2 = u.module_from_spec(s)
s.loader.exec_module(F2)

BINARY = re.compile(r"\.(png|jpg|jpeg|gif|pdf|zip|tgz|gz|7z|exe|dll|pyc|lock|db|sqlite|parquet|pkl|npz|npy|ico|woff2?|ttf|mp4|wav)$", re.I)
NOISE = re.compile(r"(^|/)(\.git|__pycache__|node_modules|\.ruff_cache|\.mypy_cache|\.pytest_cache|soup2/raw|batches|gate2|gate_exam|pilot)(/|$)")
EXT = {".md", ".jsonl", ".tsv", ".json", ".txt", ".py", ".ps1", ".toml", ".yaml", ".yml", ".csv", ".sh", ".bat", ".cfg", ".ini"}
MAX_BYTES = 3_000_000
# (track, top folder, cap). Memory first: the brain and the records; then Autotrade's code and plans; then the general shelf.
RULES = [("memory", "brain", 520), ("memory", "shared", 40), ("memory", "data", 40), ("memory", "receipts", 80), ("memory", "reports", 30),
         ("memory", "living_prompts", 60), ("memory", "console_agent_notes", 20), ("memory", "SESSION_DUMPS", 30),
         ("autotrade", "tv-forge", 90), ("autotrade", "tv-lens", 60), ("autotrade", "tv-desk", 40), ("autotrade", "tv-exec", 50), ("autotrade", "fleet", 30),
         ("autotrade", "brace", 25), ("autotrade", "rescued", 20), ("autotrade", "experiments", 80), ("autotrade", "nodules", 20), ("autotrade", "blocks", 25),
         ("autotrade", "tools", 60), ("autotrade", "plans", 260), ("autotrade", "ideas", 90), ("autotrade", "briefs", 20), ("autotrade", "research", 20),
         ("autotrade", "research_notes", 20), ("autotrade", "ALL_PLANS_2026-10-28", 20), ("autotrade", "SLOPplans", 20), ("autotrade", "desktop_only_plans", 20),
         ("autotrade", "maestro_harvest_2026-10-23", 15), ("autotrade", "Claude outputs", 15), ("autotrade", "quality-kit", 20),
         ("general", ".", 120), ("general", "skill-library", 120), ("general", "mindpack", 10), ("general", "claude_components", 15), ("general", ".claude", 25), ("general", "skills-archive", 20)]


def eligible(p, top):
    rel = p.relative_to(ROOT).as_posix()
    if top == "." and p.parent != ROOT:
        return False
    if top == "skill-library" and p.suffix != ".py":
        return False
    if p.suffix not in EXT or BINARY.search(rel) or NOISE.search(rel) or F2.SKIP.search(rel):
        return False
    if "brain/library/texts" in rel or "brain/library/_cache" in rel:
        return False
    try:
        return 0 < p.stat().st_size <= MAX_BYTES
    except OSError:
        return False


def spread(items, cap):
    """Take at most cap items, spread evenly over the sorted list so every subfolder is represented."""
    if len(items) <= cap:
        return items
    step = len(items) / cap
    return [items[int(i * step)] for i in range(cap)]


def sha(p):
    h = hashlib.sha256()
    with p.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def main():
    old = json.loads(F2.FACTS.read_text(encoding="utf8"))
    seen = {}  # content hash -> first path counted (2026-11-05, after the adversary found byte-identical twins counted twice)
    for k in old:
        q = ROOT / k
        if q.is_file():
            seen.setdefault(sha(q), k)
    moved = {v["facts"]: k for k, v in old.items() if not (ROOT / k).exists()}  # a file that moved keeps its fact sheet
    dropped = []
    out, census = {}, {}
    for track, top, cap in RULES:
        base = ROOT if top == "." else ROOT / top
        if not base.exists():
            continue
        files = sorted(p for p in (base.iterdir() if top == "." else base.rglob("*")) if p.is_file() and eligible(p, top))
        picked = [p for p in spread(files, cap) if p.relative_to(ROOT).as_posix() not in old]
        for p in picked:
            rel = p.relative_to(ROOT).as_posix()
            try:
                if p.is_file():
                    h = sha(p)
                    if h in seen:
                        dropped.append(dict(path=rel, why="byte-identical to " + seen[h]))
                        continue
                sheet = F2.fact_sheet(p)
                if sheet in moved:
                    dropped.append(dict(path=rel, why="moved copy of " + moved[sheet]))
                    continue
                if p.is_file():
                    seen[h] = rel
                out[rel] = dict(track=track, facts=sheet, via="harvest_objects 2026-11-05")
            except OSError:
                pass
        census[top] = (len(files), len(picked))
    (HERE / "objects2.json").write_text(json.dumps(out, indent=0), encoding="utf8", newline="\n")
    (HERE / "raw/objects_dropped.json").write_text(json.dumps(dropped, indent=0), encoding="utf8", newline="\n")
    print("dropped as duplicates:", len(dropped))
    for top, (n, k) in census.items():
        print(f"{top:28s} eligible {n:5d} taken {k:4d}")
    print("objects2:", len(out), {t: sum(v["track"] == t for v in out.values()) for t in ("memory", "general", "autotrade")}, "already in facts.json:", len(old))


if __name__ == "__main__":
    main()
