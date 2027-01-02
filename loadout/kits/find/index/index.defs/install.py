"""A map of the definitions most referred to, cut to a token budget: what code is used most, found by code, no model.

    python <GithubMaster>/loadout/kits/find/index/index.defs/install.py <repo>
    python install.py --selftest

The definitions are dupes.graph's index (graphify's graph where there is one, then a scan). Copies defs_map.py,
kits/hookkit.py and, where dupes.graph is not installed, its dupes_guard.py as a library (none of its hooks) into
<repo>/.claude/hooks/, and wires one UserPromptSubmit hook (`defs_map.py --hook`). It needed dupes.graph, and so
graphify, installed first, and so nothing ever woke it: the scan answers without either. `python .claude/hooks/defs_map.py --tokens N` prints the map;
`--where NAME` prints "NAME: file" when exactly one live file defines NAME (its docstring says how). Why: a session
that knows which definitions the rest of the code leans on finds the right file without reading many (card 37; S21,
aider's repo map: definitions ranked by references, cut to a budget). The hook: a prompt that asks where a name is
defined gets one line naming its file, so the model answers without a search.
Cost every session: a hook process on each prompt (about 40 ms, no output), and one line of context on a prompt that
names one live definition. The map itself is printed by hand, never at start. Benched 2026-12-05 to
2026-12-19 on recall-exam (haiku, 80 answers a side): 80 of 80 right with it and without it, $0.0030 against $0.0037 for the
median answer, 19% less.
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

import json
import os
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
    if not (repo / ".claude" / "hooks" / "dupes_guard.py").is_file():    # the library alone: dupes.graph's hooks stay off
        settings_merge.place(G / "guards" / "dupes" / "dupes.graph", repo, "dupes_guard.py")
    return settings_merge.kit(HERE, repo, "defs_map.py", {"UserPromptSubmit": ""}, "--hook")


def selftest() -> int:
    bad, repo = [], Path(tempfile.mkdtemp())
    alone = Path(tempfile.mkdtemp())
    install(alone)
    (alone / "only_here.py").write_text("def only_here():\n    pass\n", encoding="utf-8")
    ran = subprocess.run([sys.executable, "-S", "-B", str(alone / ".claude" / "hooks" / "defs_map.py"), "--hook"], cwd=alone, capture_output=True,
                         text=True, encoding="utf-8", input=json.dumps({"prompt": "where is only_here defined", "cwd": str(alone)}),
                         env={k: v for k, v in os.environ.items() if k != "CLAUDE_PROJECT_DIR"})
    bad += [f"installed with no dupes.graph, the hook said {ran.stdout!r} {ran.stderr[-200:]!r}"] * ("only_here.py" not in ran.stdout)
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
        text = defs_map.build(G.parent, tokens, entries)
        bad += [f"the map at {tokens} tokens ran to {len(text.encode())} bytes"] * (len(text.encode()) > tokens * defs_map.BYTES_A_TOKEN)
    bad += [f"the 300-token map does not hold {top[:1]}"] * (not top or top[0] not in defs_map.build(G.parent, 300))   # build() ranking for itself, as the CLI does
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
    # --where and the hook, on a fixture: one def, one constant, two defs of one name, and a name no file defines.
    # A where() that is missing, or answers any of these differently, fails the selftest.
    fix = Path(tempfile.mkdtemp())
    (fix / ".git").mkdir()
    (fix / ".claude" / "hooks").mkdir(parents=True)
    (fix / ".claude" / "hooks" / "dupes_guard.py").write_bytes((G / "guards" / "dupes" / "dupes.graph" / "dupes_guard.py").read_bytes())
    (fix / "only_once.py").write_text("def only_once():\n    pass\n", encoding="utf-8")
    (fix / "const.py").write_text("LIMIT_ONE: int = 3\n", encoding="utf-8")
    (fix / "twin_a.py").write_text("def twice():\n    pass\n", encoding="utf-8")
    (fix / "twin_b.py").write_text("class twice:\n    pass\n", encoding="utf-8")
    fix_tool = install(fix)
    found = {name: defs_map.where(fix, name) for name in ("only_once", "LIMIT_ONE", "twice", "no_such_name")}
    want = {"only_once": ["only_once.py"], "LIMIT_ONE": ["const.py"], "twice": ["twin_a.py", "twin_b.py"], "no_such_name": []}
    bad += [f"where() on the fixture answered {found}"] * (found != want)
    bad += ["where() answered a lone name that has two definitions"] * bool(defs_map.lone(fix, "twice"))
    bad += ["the --where line for a lone name is not 'name: file'"] * (
        subprocess.run([sys.executable, "-S", "-B", str(fix_tool), "--where", "only_once"], cwd=fix, capture_output=True,
                       text=True, encoding="utf-8").stdout != "only_once: only_once.py\n")
    bad += ["--where printed something for a name with two definitions or none"] * any(
        subprocess.run([sys.executable, "-S", "-B", str(fix_tool), "--where", name], cwd=fix, capture_output=True,
                       text=True, encoding="utf-8").stdout for name in ("twice", "no_such_name"))
    hooked = json.loads((fix / ".claude" / "settings.json").read_text(encoding="utf-8")).get("hooks", {})
    bad += ["the UserPromptSubmit hook is not wired"] * (not any(
        "defs_map.py" in hook.get("command", "") and "--hook" in hook.get("command", "")
        for group in hooked.get("UserPromptSubmit", []) for hook in group.get("hooks", [])))
    for prompt, answer in (("where is LIMIT_ONE defined", "defs.where: LIMIT_ONE is defined in const.py"),
                           ("which file defines `only_once`", "defs.where: only_once is defined in only_once.py"),
                           ("Which file defines the function `only_once`?", "defs.where: only_once is defined in only_once.py"),
                           ("where is the constant LIMIT_ONE", "defs.where: LIMIT_ONE is defined in const.py"),
                           ("where does only_once live?", "defs.where: only_once is defined in only_once.py"),
                           ("find the definition of `only_once`", "defs.where: only_once is defined in only_once.py"),
                           ("where does this live", ""), ("where does twice live", ""),
                           ("where is twice defined", ""), ("fix the bug in twice", ""), ("", "")):
        ran = subprocess.run([sys.executable, "-S", "-B", str(fix_tool), "--hook"], cwd=fix, capture_output=True,
                             text=True, encoding="utf-8", input=json.dumps({"prompt": prompt, "cwd": str(fix)}))
        bad += [f"the hook answered {ran.stdout.strip()!r} to {prompt!r}, wanted {answer!r}"] * (
            ran.returncode != 0 or (answer not in ran.stdout if answer else ran.stdout.strip() != ""))
    # a graph lists a helper nested in a function too: it is no definition of the file, with a graph or without one
    (fix / "outer.py").write_text("def outer():\n    def nested_one():\n        pass\n", encoding="utf-8")
    (fix / "graphify-out").mkdir()
    (fix / "graphify-out" / "graph.json").write_text(json.dumps({"nodes": [
        {"label": f"{name}()", "source_file": "outer.py", "file_type": "code"} for name in ("outer", "nested_one")]}), encoding="utf-8")
    bad += ["with a graph, a nested helper was given as a definition"] * (
        [defs_map.where(fix, name) for name in ("outer", "nested_one")] != [["outer.py"], []])
    # The checks that the piece's own doneCheck names, on this repo: forms is one live file, replay is silent.
    bad += ["--where forms is not loadout/settings_merge.py"] * (defs_map.where(G.parent, "forms") != ["loadout/settings_merge.py"])
    bad += ["--where replay answered on two live files"] * bool(defs_map.lone(G.parent, "replay"))
    # indexed(name) is guard.index().get(name) for one name (6x faster): the same files, on this repo's own names
    defs_map.guard.ROOT = G.parent.resolve()
    full = defs_map.guard.index()
    same = [n for n in sorted(full)[::97] + ["forms", "replay", "no_such_name"] if set(full.get(n, ())) != defs_map.indexed(n)]
    bad += [f"indexed() differs from guard.index() on {same}"] * bool(same)
    rk = Path(tempfile.mkdtemp())
    (rk / "mod.py").write_text("def public_one():\n    pass\n\ndef _private_two():\n    pass\n\ndef public_three():\n    pass\n", encoding="utf-8")
    (rk / "notes.py").write_text("public_three is used here\n", encoding="utf-8")
    (rk / "broken.py").write_text("def f(:\n  x\n", encoding="utf-8")
    bad += ["--order without a log did not list 3 defs"] * (len(defs_map.order_file(rk, rk / "mod.py")) != 3)
    defs_map.read_hits(rk, rk / "notes.py")
    bad += ["--order did not put the read-log def first"] * (not defs_map.order_file(rk, rk / "mod.py")[0].endswith("def public_three():"))
    bad += ["--order did not cut at the budget"] * (len(defs_map.order_file(rk, rk / "mod.py", 5)) >= 3)
    bad += ["--order on a syntax error was not one line"] * (len(defs_map.order_file(rk, rk / "broken.py")) != 1)
    (rk / ".claude" / "defs_reads.json").unlink()                 # what recall.ledger saw the session read counts too
    (rk / ".claude" / "ledger").mkdir()
    (rk / ".claude" / "ledger" / "s.tsv").write_text(f"#forgot\n{rk / 'notes.py'}\tread whole\n", encoding="utf-8")
    bad += ["--order did not read recall.ledger's list"] * (not defs_map.order_file(rk, rk / "mod.py")[0].endswith("def public_three():"))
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
