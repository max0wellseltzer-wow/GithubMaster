"""Freeze the soup as it stood when Max stopped it (2026-11-02): automated judges ruled out.

  python make_fossil.py      writes fossil_2026-11-02/ (never edit it afterwards)

Copies the ledger, shuffle state, report and engine, and lists every skill-library skill
whose status line says it was judged by the automated Sonnet judges, so each can be
re-judged by a living Claude (Max's word in STOP) or dropped.
"""
import collections as C, hashlib, json, pathlib, shutil, subprocess

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[2]
LIB = ROOT / "skill-library"
OUT = HERE / "fossil_2026-11-02"
MARK = "judged by two blind Sonnet judges"
COPY = ["ledger.jsonl", "shuffle.json", "shuffle_log.jsonl", "REPORT.md", "STOP", "brainstorm_pile.md", "forge2.py", "repair.jsonl", "verify_results.jsonl"]


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def main():
    if OUT.exists():
        raise SystemExit(f"{OUT.name} exists; a fossil is never rewritten")
    OUT.mkdir()
    files = {}
    for n in COPY:
        p = HERE / n
        if p.exists():
            shutil.copy2(p, OUT / n)
            files[n] = sha(p)
    rows = [json.loads(l) for l in (HERE / "ledger.jsonl").open(encoding="utf8") if l.strip()]
    cands = [r for r in rows if r.get("kind") != "cost"]
    cost = sum(r["cost"] for r in rows if r.get("kind") == "cost")
    fates = C.Counter(r.get("fate") for r in cands)
    by_name = {r["name"]: r for r in cands if r.get("name")}
    auto = []
    for d in sorted(LIB.iterdir()):
        s = d / "SKILL.md"
        if s.is_file() and MARK in s.read_text(encoding="utf8", errors="replace"):
            r = by_name.get(d.name, {})
            auto.append({"name": d.name, "reactor": r.get("reactor"), "track": r.get("track"), "fas": r.get("fas"), "use": r.get("use"),
                         "in_ledger": d.name in by_name, "sha256": sha(s)})
    with (OUT / "auto_judged_skills.jsonl").open("w", encoding="utf8", newline="\n") as f:
        for a in auto:
            f.write(json.dumps(a) + "\n")
    head = subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True, text=True).stdout.strip()
    windows = []
    kept = [r.get("fate") == "kept" for r in cands]
    for i in range(0, len(kept), 200):
        w = kept[i:i + 200]
        windows.append(f"{i + 1}-{i + len(w)}: {sum(w)}/{len(w)} ({100 * sum(w) / len(w):.1f}%)")
    manifest = {"frozen": "2026-11-02", "why": (HERE / "STOP").read_text(encoding="utf8").strip(), "git_head_at_freeze": head,
                "candidates_decided": len(cands), "fates": dict(fates), "ledger_cost_usd_list": round(cost, 2),
                "auto_judged_skills_in_library": len(auto), "files_sha256": files, "keep_by_200_window": windows}
    (OUT / "MANIFEST.json").write_text(json.dumps(manifest, indent=1) + "\n", encoding="utf8", newline="\n")
    print(json.dumps(manifest, indent=1))


if __name__ == "__main__":
    main()
