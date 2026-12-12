"""build_arms.py: build the four ablation arms by COPYING. The real brain and the real repo are only read.
usage: python build_arms.py [--out DIR] [--canary TEXT]
Writes under OUT (default C:\\Users\\Max\\AppData\\Local\\Temp\\claude\\ablation):
  brains/<arm>/      the brain variant for full, pruned, minimal (none has no brain)
  arms/<arm>/        the set-B working dir: project files + ./brain (not for none) + CLAUDE.md
  manifest.json      sizes and what each rule kept
The pruning rule is fixed here and in PREREG.md, written before any scored run:
  pruned = CLAUDE.md, CONTEXT.md, _decisions.md, _lineage.md, savings/savings.md, everything under _me/,
           the 10 newest handoffs (entries of handoffs/ whose name starts with a date: .md files and folders, newest 10 by name),
           and every idea file that note_reads.json lists as an "ideas/..." key and that exists.
  minimal = brain/CLAUDE.md and the first 20 lines of brain/CONTEXT.md.
Excluded from every variant (bulk data): library/texts, any _cache or __pycache__ folder, catalog.jsonl, raw_output files (the soup),
  archives and binaries (.zip .tgz .gz .pyc .png .jpg .pdf ...), and any file over 2 MB."""
import json, os, re, shutil, sys

REAL = r"C:\Autotrade"
DEFAULT_OUT = r"C:\Users\Max\AppData\Local\Temp\claude\ablation"
ROOT_DOCS = ["DECISIONS.md", "ARCHITECTURE.md", "LIVE_DATA_STATUS.md", "PLANS_IN_USE.md", "GRAVEYARD.md"]
SRC_PROJECTS = ["tv-exec", "tv-forward"]
MAX_BYTES = 2 * 1024 * 1024
BIN_EXT = {".zip", ".tgz", ".gz", ".7z", ".pyc", ".png", ".jpg", ".jpeg", ".gif", ".pdf", ".exe", ".dll", ".db", ".sqlite", ".parquet", ".pkl", ".bak"}
POINTER = {  # mirrors the line the user's global CLAUDE.md gives every real session; none gets nothing
    "full": "`./brain` is the living memory (charter: `brain/_me/charter.md`). Ideas go in `brain/ideas/`, token lessons in `brain/savings/`.",
    "pruned": "`./brain` is the living memory (charter: `brain/_me/charter.md`). Ideas go in `brain/ideas/`, token lessons in `brain/savings/`.",
    "minimal": "`./brain/CLAUDE.md` is the map of the brain (the living memory).",
}
BRAIN_SENTENCE = re.compile(r"\s*Online session: read `brain/savings/2026-11-02_online-sessions\.md` first\.")


def skip_brain(rel, size):
    parts = rel.replace("\\", "/").split("/")
    low = rel.replace("\\", "/").lower()
    if low.startswith("library/texts") or "_cache" in parts or "__pycache__" in parts or ".git" in parts:
        return True
    name = parts[-1].lower()
    if name == "catalog.jsonl" or "raw_output" in name:
        return True
    if os.path.splitext(name)[1] in BIN_EXT or size > MAX_BYTES:
        return True
    return False


def walk_brain(src):
    for a, ds, fs in os.walk(src):
        rel_dir = os.path.relpath(a, src).replace("\\", "/")
        rel_dir = "" if rel_dir == "." else rel_dir
        ds[:] = [d for d in ds if not (rel_dir + "/" + d).lstrip("/").lower().startswith("library/texts") and d not in ("_cache", "__pycache__", ".git")]
        for f in fs:
            p = os.path.join(a, f)
            try:
                size = os.path.getsize(p)
            except OSError:
                continue
            rel = (rel_dir + "/" + f).lstrip("/")
            if not skip_brain(rel, size):
                yield rel, p, size


def newest_handoffs(src, n=10):
    h = os.path.join(src, "handoffs")
    names = [x for x in os.listdir(h) if re.match(r"\d{4}-\d\d-\d\d", x) and (x.endswith(".md") or os.path.isdir(os.path.join(h, x)))]
    return sorted(names, reverse=True)[:n]


def note_read_ideas(src):
    keep = set()
    d = json.load(open(os.path.join(src, "note_reads.json"), encoding="utf-8"))
    for k in d:
        k2 = k.replace("//", "/")
        if k2.startswith("ideas/") and not any(c in k2 for c in "*{}\\\"") and os.path.isfile(os.path.join(src, k2)):
            keep.add(k2)
    return sorted(keep)


def pruned_keep(rel, handoffs, ideas):
    if rel in ("CLAUDE.md", "CONTEXT.md", "_decisions.md", "_lineage.md", "savings/savings.md"):
        return True
    if rel.startswith("_me/"):
        return True
    if rel.startswith("handoffs/"):
        top = rel.split("/")[1]
        return top in handoffs
    return rel in ideas


def build_brain(variant, src, dest):
    if os.path.isdir(dest):
        shutil.rmtree(dest)
    os.makedirs(dest)
    handoffs = newest_handoffs(src) if variant == "pruned" else []
    ideas = note_read_ideas(src) if variant == "pruned" else []
    n = tot = 0
    kept = []
    if variant == "minimal":
        shutil.copyfile(os.path.join(src, "CLAUDE.md"), os.path.join(dest, "CLAUDE.md"))
        with open(os.path.join(src, "CONTEXT.md"), encoding="utf-8", errors="replace") as f:
            first = [next(f, "") for _ in range(20)]
        open(os.path.join(dest, "CONTEXT.md"), "w", encoding="utf-8", newline="\n").write("".join(first))
        return {"files": 2, "bytes": sum(os.path.getsize(os.path.join(dest, x)) for x in ("CLAUDE.md", "CONTEXT.md")), "kept": ["CLAUDE.md", "CONTEXT.md (first 20 lines)"]}
    for rel, p, size in walk_brain(src):
        if variant == "pruned" and not pruned_keep(rel, handoffs, ideas):
            continue
        q = os.path.join(dest, rel.replace("/", os.sep))
        os.makedirs(os.path.dirname(q), exist_ok=True)
        shutil.copyfile(p, q)
        n += 1
        tot += size
    return {"files": n, "bytes": tot, "handoffs_kept": handoffs, "ideas_kept": ideas}


def copy_tree_filtered(src, dest, skip_dirs=("data", ".git", "__pycache__", ".pytest_cache", "node_modules", ".venv"), max_bytes=400000):
    n = 0
    for a, ds, fs in os.walk(src):
        ds[:] = [d for d in ds if d not in skip_dirs and not d.endswith(".egg-info")]
        for f in fs:
            p = os.path.join(a, f)
            if os.path.splitext(f)[1] in BIN_EXT or os.path.getsize(p) > max_bytes:
                continue
            rel = os.path.relpath(p, src)
            q = os.path.join(dest, rel)
            os.makedirs(os.path.dirname(q), exist_ok=True)
            shutil.copyfile(p, q)
            n += 1
    return n


def root_claude(arm):
    t = open(os.path.join(REAL, "CLAUDE.md"), encoding="utf-8").read()
    t = BRAIN_SENTENCE.sub("", t) if arm == "none" else t
    if arm != "none":
        t = t.rstrip("\n") + "\n" + POINTER[arm] + "\n"
    return t


def build_arm(arm, out, brains):
    d = os.path.join(out, "arms", arm)
    if os.path.isdir(d):
        shutil.rmtree(d)
    os.makedirs(d)
    for f in ROOT_DOCS:
        shutil.copyfile(os.path.join(REAL, f), os.path.join(d, f))
    open(os.path.join(d, "CLAUDE.md"), "w", encoding="utf-8", newline="\n").write(root_claude(arm))
    nsrc = sum(copy_tree_filtered(os.path.join(REAL, p), os.path.join(d, p)) for p in SRC_PROJECTS)
    if arm != "none":
        shutil.copytree(os.path.join(brains, arm), os.path.join(d, "brain"))
    return nsrc


def make_task_dir(arm, tree, dest, out):
    """set-A run dir: the prepared task tree + the arm's brain variant at ./brain + the arm's brain pointer in CLAUDE.md."""
    shutil.copytree(tree, dest, dirs_exist_ok=True)
    cm = os.path.join(dest, "CLAUDE.md")
    base = open(cm, encoding="utf-8").read() if os.path.exists(cm) else ""
    if arm != "none":
        shutil.copytree(os.path.join(out, "brains", arm), os.path.join(dest, "brain"))
        open(cm, "w", encoding="utf-8", newline="\n").write(base.rstrip("\n") + "\n\n" + POINTER[arm] + "\n")


def main():
    a = sys.argv[1:]
    out = a[a.index("--out") + 1] if "--out" in a else DEFAULT_OUT
    canary = a[a.index("--canary") + 1] if "--canary" in a else None
    src = os.path.join(REAL, "brain")
    brains = os.path.join(out, "brains")
    man = {"rule": __doc__, "arms": {}}
    for v in ("full", "pruned", "minimal"):
        man["arms"][v] = {"brain": build_brain(v, src, os.path.join(brains, v))}
        if canary:  # pilot only: a planted string that exists in the arm copy and nowhere in the real brain
            for sub in ("ideas",):
                p = os.path.join(brains, v, sub)
                os.makedirs(p, exist_ok=True)
                open(os.path.join(p, "ZZ_canary_note.md"), "w", encoding="utf-8").write("Canary note for the isolation pilot. The planted string is: " + canary + "\n")
    for arm in ("full", "pruned", "minimal", "none"):
        man["arms"].setdefault(arm, {})["project_source_files"] = build_arm(arm, out, brains)
        tot = nf = 0
        for aa, ds, fs in os.walk(os.path.join(out, "arms", arm)):
            for f in fs:
                tot += os.path.getsize(os.path.join(aa, f)); nf += 1
        man["arms"][arm]["arm_dir_files"] = nf
        man["arms"][arm]["arm_dir_bytes"] = tot
    man["rule"] = __doc__.split("\n")[0]
    json.dump(man, open(os.path.join(out, "manifest.json"), "w", encoding="utf-8"), indent=1)
    print(json.dumps({k: {kk: vv for kk, vv in v.items() if kk != "brain"} | ({"brain_files": v["brain"]["files"], "brain_bytes": v["brain"]["bytes"]} if "brain" in v else {}) for k, v in man["arms"].items()}, indent=1))


if __name__ == "__main__":
    main()
