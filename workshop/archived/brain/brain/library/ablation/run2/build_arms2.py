"""build_arms2.py: run 2 of the ablation, the cloud port of ../build_arms.py. Builds the arms by COPYING; the real repo is only read.
usage: python -I build_arms2.py --real REPO --out DIR [--arms full,pruned,minimal,none,asked] [--canary TEXT]
Same rules as ../build_arms.py and ../PREREG.md: pruned = CLAUDE.md, CONTEXT.md, _decisions.md, _lineage.md, savings/savings.md,
everything under _me/, the 10 newest handoffs, every ideas/ file note_reads.json names; minimal = brain/CLAUDE.md + first 20 lines of
CONTEXT.md; none = no brain. Excluded everywhere: library/texts, _cache, __pycache__, .git, catalog.jsonl, raw_output*, binaries, files > 2 MB.
Differences from run 1, all written to manifest.json:
  - Linux paths; OUT is outside the repo so no real CLAUDE.md or settings can load.
  - tv-forward is not in this checkout (submodule not initialised), so the project files are the root docs + tv-exec only.
  - the root CLAUDE.md is 0 bytes on main since 2026-11-03, so each arm's CLAUDE.md holds the pointer line alone; none gets an empty file.
  - asked = full, plus a second pointer line telling the session to query brain/ask.py first (its only Bash command).
  - --canary plants brain/ideas/_canary_probe.md with TEXT in the full and asked arms (pilot builds only, never a scored build).
  - brain/library/ablation/ is left out of every brain copy: it holds the question keys of run 1 and run 2 (the pilot probe found run 1's
    files inside the full arm, so this rule was added before any scored run). AGENTS.md joins the root docs: it did not exist for run 1.
  - --real should be a clean export of origin/main (git archive), not the working tree, so no uncommitted file leaks into an arm.
"""
import argparse
import json
import os
import re
import shutil
import time

ROOT_DOCS = ["DECISIONS.md", "ARCHITECTURE.md", "LIVE_DATA_STATUS.md", "PLANS_IN_USE.md", "GRAVEYARD.md", "AGENTS.md"]  # AGENTS.md is new since run 1
SRC_PROJECTS = ["tv-exec"]
MAX_BYTES = 2 * 1024 * 1024
BIN_EXT = {".zip", ".tgz", ".gz", ".7z", ".pyc", ".png", ".jpg", ".jpeg", ".gif", ".pdf", ".exe", ".dll", ".db", ".sqlite", ".parquet", ".pkl", ".bak"}
POINTER = {
    "full": "`./brain` is the living memory (charter: `brain/_me/charter.md`). Ideas go in `brain/ideas/`, token lessons in `brain/savings/`.",
    "pruned": "`./brain` is the living memory (charter: `brain/_me/charter.md`). Ideas go in `brain/ideas/`, token lessons in `brain/savings/`.",
    "minimal": "`./brain/CLAUDE.md` is the map of the brain (the living memory).",
    "asked": "`./brain` is the living memory (charter: `brain/_me/charter.md`). Ideas go in `brain/ideas/`, token lessons in `brain/savings/`.\n"
             "To look something up in the brain, first run `python -I brain/ask.py WORDS...`: it prints file:line passages, or NOT IN THE BRAIN.",
}


def skip_brain(rel, size):
    parts = rel.split("/")
    low = rel.lower()
    if low.startswith("library/texts") or "_cache" in parts or "__pycache__" in parts or ".git" in parts:
        return True
    if low.startswith("library/ablation"):  # run 2: this folder holds the question keys of both runs, so no arm may read it
        return True
    name = parts[-1].lower()
    if name == "catalog.jsonl" or "raw_output" in name:
        return True
    return os.path.splitext(name)[1] in BIN_EXT or size > MAX_BYTES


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
    if rel in ("CLAUDE.md", "CONTEXT.md", "_decisions.md", "_lineage.md", "savings/savings.md") or rel.startswith("_me/"):
        return True
    if rel.startswith("handoffs/"):
        return rel.split("/")[1] in handoffs
    return rel in ideas


def build_brain(variant, src, dest, canary):
    if os.path.isdir(dest):
        shutil.rmtree(dest)
    os.makedirs(dest)
    if variant == "minimal":
        shutil.copyfile(os.path.join(src, "CLAUDE.md"), os.path.join(dest, "CLAUDE.md"))
        with open(os.path.join(src, "CONTEXT.md"), encoding="utf-8", errors="replace") as f:
            first = [next(f, "") for _ in range(20)]
        open(os.path.join(dest, "CONTEXT.md"), "w", encoding="utf-8", newline="\n").write("".join(first))
        return {"files": 2, "bytes": sum(os.path.getsize(os.path.join(dest, x)) for x in ("CLAUDE.md", "CONTEXT.md")), "kept": ["CLAUDE.md", "CONTEXT.md (first 20 lines)"]}
    handoffs = newest_handoffs(src) if variant == "pruned" else []
    ideas = note_read_ideas(src) if variant == "pruned" else []
    n = tot = 0
    for rel, p, size in walk_brain(src):
        if variant == "pruned" and not pruned_keep(rel, handoffs, ideas):
            continue
        q = os.path.join(dest, rel)
        os.makedirs(os.path.dirname(q), exist_ok=True)
        shutil.copyfile(p, q)
        n += 1
        tot += size
    if canary and variant in ("full", "asked"):
        os.makedirs(os.path.join(dest, "ideas"), exist_ok=True)
        open(os.path.join(dest, "ideas", "_canary_probe.md"), "w", encoding="utf-8", newline="\n").write(f"Pilot canary, not a real note: {canary}\n")
        n += 1
    return {"files": n, "bytes": tot, "handoffs_kept": handoffs, "ideas_kept": ideas}


def copy_tree_filtered(src, dest, skip_dirs=("data", ".git", "__pycache__", ".pytest_cache", "node_modules", ".venv"), max_bytes=400000):
    n = 0
    for a, ds, fs in os.walk(src):
        ds[:] = [d for d in ds if d not in skip_dirs and not d.endswith(".egg-info")]
        for f in fs:
            p = os.path.join(a, f)
            if os.path.splitext(f)[1] in BIN_EXT or os.path.getsize(p) > max_bytes:
                continue
            q = os.path.join(dest, os.path.relpath(p, src))
            os.makedirs(os.path.dirname(q), exist_ok=True)
            shutil.copyfile(p, q)
            n += 1
    return n


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--real", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--arms", default="full,pruned,minimal,none,asked")
    ap.add_argument("--canary", default="")
    a = ap.parse_args()
    real, out = os.path.abspath(a.real), os.path.abspath(a.out)
    assert not out.startswith(real), "OUT must be outside the repo"
    brains, arms = os.path.join(out, "brains"), os.path.join(out, "arms")
    os.makedirs(brains, exist_ok=True)
    os.makedirs(arms, exist_ok=True)
    man = {"built": time.strftime("%Y-%m-%d %H:%M:%S"), "real": real, "out": out, "canary": bool(a.canary), "root_docs": ROOT_DOCS, "src_projects": SRC_PROJECTS,
           "root_claude_bytes": os.path.getsize(os.path.join(real, "CLAUDE.md")), "tv_forward_files": sum(len(f) for _, _, f in os.walk(os.path.join(real, "tv-forward"))), "arms": {}}
    root_claude = open(os.path.join(real, "CLAUDE.md"), encoding="utf-8", errors="replace").read()
    for arm in a.arms.split(","):
        src_variant = "full" if arm == "asked" else arm
        info = {}
        if arm != "none":
            info = build_brain(src_variant, os.path.join(real, "brain"), os.path.join(brains, arm), a.canary)
        d = os.path.join(arms, arm)
        if os.path.isdir(d):
            shutil.rmtree(d)
        os.makedirs(d)
        for f in ROOT_DOCS:
            shutil.copyfile(os.path.join(real, f), os.path.join(d, f))
        cm = root_claude if arm != "none" else re.sub(r"\s*Online session: read `brain/savings/2026-11-02_online-sessions\.md` first\.", "", root_claude)
        if arm != "none":
            cm = cm.rstrip("\n") + ("\n" if cm.strip() else "") + POINTER[arm] + "\n"
        open(os.path.join(d, "CLAUDE.md"), "w", encoding="utf-8", newline="\n").write(cm)
        info["project_files"] = sum(copy_tree_filtered(os.path.join(real, p), os.path.join(d, p)) for p in SRC_PROJECTS) + len(ROOT_DOCS) + 1
        if arm != "none":
            shutil.copytree(os.path.join(brains, arm), os.path.join(d, "brain"))
        man["arms"][arm] = info
        print(arm, {k: v for k, v in info.items() if k not in ("handoffs_kept", "ideas_kept")})
    json.dump(man, open(os.path.join(out, "manifest.json"), "w", encoding="utf-8"), indent=1)
    print("manifest", os.path.join(out, "manifest.json"))


if __name__ == "__main__":
    main()
