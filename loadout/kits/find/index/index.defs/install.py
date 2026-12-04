"""A map of the definitions most referred to, cut to a token budget: what code is used most, found by code, no model.

    python <GithubMaster>/loadout/kits/find/index/index.defs/install.py <repo>
    python install.py --selftest

Needs dupes.graph installed first: the definitions are its index (graphify's graph, then a scan). Copies defs_map.py
beside its dupes_guard.py in <repo>/.claude/hooks/ (its docstring is how it ranks and cuts); refuses, before writing,
a repo without it. `python .claude/hooks/defs_map.py --tokens N` prints the map. Why: a session that knows which
definitions the rest of the code leans on finds the right file without reading many (card 37; S21, aider's repo
map: definitions ranked by references, cut to a budget).
Cost every session: nothing. No hook, nothing read at start; a preset or a person has it printed.
Quality floor (card 37): finds what graphify's start map (graphify.base+map) finds, on 20 names. Kill test: more
start tokens than that map for the same finds.
Seen on real data, 2026-11-24, on a clone of this repo with its graphify graph built: the 20 names were the names
defined here that this cloud session's real transcripts searched for with grep or Grep, most searched first (home,
root, planted, index, quiet, transcript, unused, exam, first, ledger, packet, piece, state, add, allow_new, apply,
find, presets, prompt, rebuild). A find is the name listed on a line of its own file. graphify's map: 20 of 20 in
6,471 tokens (15,861 bytes). This map: 20 of 20 in 2,375 tokens (5,205 bytes), 37% of it; at the default 2,000
tokens it was 2,005 tokens counted and found 18. Tokens counted by index.count (`real`, haiku). The kill test did
not fire. What the start map has and this has not: what each file is for. On /home/user/brain (3,594 definitions,
6.5 s) the top of the map is weak: small scripts define common words (tool, line, key) that other scripts call as
their own, which a count of references without scopes cannot tell apart. Safe to run again.
"""

import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
G = next(p for p in HERE.parents if p.name == "loadout")   # loadout/, at any depth
sys.path[:0] = [str(G), str(HERE)]
import defs_map  # noqa: E402
import settings_merge  # noqa: E402,F401  (every installer resolves the one library; this piece wires no setting)


def install(repo: Path) -> Path:
    repo = Path(repo).resolve()
    if not (repo / ".claude" / "hooks" / "dupes_guard.py").is_file():
        raise SystemExit("REFUSED: index.defs needs dupes.graph installed first (its index is the definitions). Nothing was written.")
    dest = repo / ".claude" / "hooks" / "defs_map.py"
    dest.write_bytes((HERE / "defs_map.py").read_bytes())
    return dest


def selftest() -> int:
    bad, repo = [], Path(tempfile.mkdtemp())
    try:
        install(repo)
        bad.append("a repo without dupes.graph was accepted")
    except SystemExit:
        bad += ["a refused install wrote something"] * any(repo.iterdir())
    entries = defs_map.ranked(G.parent)
    names = [name for _, name, _ in entries]
    # Every installer calls settings_merge's merge() or kit() (kit() calls merge()). Which of the two has more
    # references moves with the repo: on 2026-11-30, merge() led in the full repo and kit() in a copy with
    # folders hidden (an exam's copy, where the old merge-only check sent a session fixing it for 9 minutes), so the
    # test asks for the pair, not one name, and the 300-token map must hold the leader. Since 2026-12-04 every
    # installer also reads its repo through repo_arg(), so the three of them lead.
    top = [name for _, name, file in entries if file == "loadout/settings_merge.py"][:3]
    bad += [f"settings_merge's repo_arg, merge and kit, which every installer calls, are not its file's top three: {top}"] * (
        set(top) != {"repo_arg", "merge", "kit"})
    bad += ["a name defined in three files or more was ranked"] * bool({"install", "selftest", "main"} & set(names))
    for tokens in (300, 2000):
        text = defs_map.build(G.parent, tokens)
        bad += [f"the map at {tokens} tokens ran to {len(text.encode())} bytes"] * (len(text.encode()) > tokens * defs_map.BYTES_A_TOKEN)
    bad += [f"the 300-token map does not hold {top[:1]}"] * (not top or top[0] not in defs_map.build(G.parent, 300))
    (repo / ".git").mkdir()
    (repo / ".claude" / "hooks").mkdir(parents=True)
    (repo / ".claude" / "hooks" / "dupes_guard.py").write_bytes((G / "guards" / "dupes" / "dupes.graph" / "dupes_guard.py").read_bytes())
    (repo / "prices.py").write_text("def load_prices():\n    pass\n\ndef loads():\n    pass\n\ndef unused_helper():\n    pass\n", encoding="utf-8")
    (repo / "a.py").write_text("import prices as p\np.load_prices()\n", encoding="utf-8")
    (repo / "b.py").write_text("from prices import load_prices\nimport json\njson.loads('1')\n", encoding="utf-8")
    (repo / "c.md").write_text("Call `load_prices()`. A plain word: unused_helper.\n", encoding="utf-8")
    tool = install(repo)
    counts = {name: n for n, name, _ in defs_map.ranked(repo)}
    bad += [f"references not counted by the rules: {counts}"] * (counts != {"load_prices": 3, "loads": 0, "unused_helper": 0})
    ran = subprocess.run([sys.executable, "-S", "-B", str(tool), "--tokens", "200"], cwd=repo, capture_output=True, text=True)
    bad += ["the installed tool did not print the map"] * (ran.returncode != 0 or "prices.py: load_prices, loads, unused_helper" not in ran.stdout)
    for item in bad:
        print("  " + item)
    print("INDEX DEFS FAILED" if bad else f"INDEX DEFS OK ({len(entries)} definitions of this repo ranked; budgets kept; module, alias and import references counted, json.loads and plain words not)")
    return 1 if bad else 0


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("repo", nargs="?", type=Path)
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        sys.exit(selftest())
    if a.repo is None:
        ap.error("a repo is required (or --selftest)")
    install(a.repo)
    print("index.defs installed")
