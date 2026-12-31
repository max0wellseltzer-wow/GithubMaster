"""Count a text's real tokens, as the model's own side counts them; estimate only with a fit whose error is known.

    python <GithubMaster>/loadout/kits/find/index/index.count/install.py <repo>
    python install.py --selftest

Copies count.py to <repo>/.claude/hooks/. `count.py real <file>` makes one small call a file (no tools, no
settings, a one-line system prompt) and reads the input tokens the reply reports, less the same for a
one-character message. `count.py fit <files>` keeps a fit of those counts on what code can count; `count.py
estimate <file>` makes no call and refuses unless the kept fit's worst miss, each file left out in turn, was
within 3 percent. Why: proxy tokenizers overstate what a notation saves (sutra: 38% real where proxies said 43%),
so a piece that claims a saving in tokens counts with this.
Needs the `claude` program for `real` and `fit`; refuses without it.
Cost every session: nothing at start, no hook wired. A real count costs one small-model call of about 1,420
tokens plus the text (2026-11-24, haiku: $0.0002 for a 600-byte text).
Quality floor (written before the test): an estimate is within 3% of the real count, or it is refused.
Kill test: the fit misses by more than 3%. It did: 2026-11-24, 40 files of this repo drawn at random (.py, .md,
.json, .toml, .txt; 1,500 to 24,000 bytes), haiku: worst miss 30.45%, median miss 3.08%. So here `estimate`
refuses and only `real` counts. Also seen in that run: 1.87 to 3.23 bytes a token, median 2.445; the same
one-character message counted three times lay 5 tokens apart, so a real count is good to about 5 tokens.
Not measured: whether another model counts the same text the same. Safe to run again.
"""

import os
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
G = next(p for p in HERE.parents if p.name == "loadout")   # loadout/, at any depth
sys.path.insert(0, str(G))
import settings_merge  # noqa: E402


def install(repo: Path) -> Path:
    repo = settings_merge.repo_folder(repo).resolve()
    dest = repo / ".claude" / "hooks" / "count.py"
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(HERE / "count.py", dest)
    settings_merge.place(settings_merge.LOADOUT / "kits", repo, "hookkit.py")   # its one small-model call
    settings_merge.ignore(repo, [".claude/count-fit.json"], "index.count: this clone's own fit, made by `count.py fit`")
    return dest


def selftest() -> int:
    import subprocess
    import tempfile
    sys.path.insert(0, str(HERE))
    import count
    bad, repo = [], Path(tempfile.mkdtemp())
    tool = install(repo)
    install(repo)
    bad += ["the fit file is ignored twice"] * ((repo / ".gitignore").read_text(encoding="utf-8").count("count-fit.json") != 1)
    calls = iter([1420, 1425, 1418, 1420 - 1 + 200, 1420 - 1 + 7])       # three one-character counts, then two texts
    counts, noise = count.real(["a text", "another"], "none", send=lambda text, model: next(calls))
    bad += [f"real counts {counts}, noise {noise}: not [200, 7] and 7"] * ((counts, noise) != ([200, 7], 7))
    texts = [("word " * (300 + 40 * i)) + ("7" * (30 * (i % 4))) + (";\n" * (40 * (i % 5))) + ("é" * (25 * (i % 3))) for i in range(30)]
    truth = [1.3, 0.5, 1.0, 1.0, 2.0]
    exact = [round(sum(w * x for w, x in zip(truth, count.traits(text)))) for text in texts]
    kept = count.fit(texts, exact)
    bad += [f"counts made from known weights were fitted with a worst miss of {kept['worst_pct']}%"] * (kept["worst_pct"] > 3)
    bad += ["an estimate from that fit is off"] * (abs(count.estimate(texts[7], kept) - exact[7]) > 1)
    skewed = count.fit(texts, [c * (3 if i == 4 else 1) for i, c in enumerate(exact)])
    bad += ["a file that counts three times the others did not raise the worst miss"] * (skewed["worst_pct"] <= 3)

    kinds = [f"# Part {i}\n\n" + "".join(f"The {'very ' * (n % 4)}long-winded {w} costs {n * i},00 (see `{w}_{n}`).\n" for n in range(9 + i))
             for i, w in enumerate(("tokenisation", "of", "internationalisation", "a", "row", "misunderstandings", "ab", "store", "x", "counter", "it", "responsibilities"))]
    quarter = count.fit(kinds + ["ok\n", "a b\n"], [round(len(t) / 4) for t in kinds + ["ok\n", "a b\n"]])
    bad += [f"files that count one token for four bytes were fitted with a worst miss of {quarter['worst_pct']}%"] * (quarter["worst_pct"] > 3)
    bad += ["texts too short to tell anything were counted into the fit"] * (quarter["files"] != 12)

    def estimate(*args: str) -> subprocess.CompletedProcess:
        return subprocess.run([sys.executable, "-S", "-B", str(tool), "estimate", "a.txt", *args], cwd=repo, capture_output=True, text=True)

    (repo / "a.txt").write_text(texts[7], encoding="utf-8")
    bad += ["an estimate was given with no fit kept"] * (estimate().returncode == 0)
    (repo / ".claude" / "count-fit.json").write_text(__import__("json").dumps({**skewed, "model": "none"}), encoding="utf-8")
    bad += ["an estimate was given from a fit that missed by more than 3%"] * (estimate().returncode == 0)
    bad += ["--within did not let a looser fit answer"] * (estimate("--within", "99999").returncode != 0)
    # what `sent` reads: the three input kinds of usage added; no claude program, or a reply with no usage, refused
    import json
    real_run, real_which = count.ask, count.shutil.which       # the call itself is hookkit.ask
    count.shutil.which = lambda name: "/bin/claude"
    count.ask = lambda *a, **k: json.dumps({"usage": {
        "input_tokens": 5, "cache_creation_input_tokens": 70, "cache_read_input_tokens": 900}})
    bad += ["sent did not add the three input kinds"] * (count.sent("x", "m") != 975)
    count.ask = lambda *a, **k: json.dumps({"usage": {"input_tokens": 5}})
    bad += ["sent did not take a missing kind as 0"] * (count.sent("x", "m") != 5)
    count.ask = lambda *a, **k: None                           # hookkit.ask's answer when the call failed
    try:
        count.sent("x", "m")
        bad += ["a reply with no usage was counted"]
    except SystemExit as stop:
        bad += ["a reply with no usage was refused without saying so"] * ("no usage" not in str(stop))
    count.shutil.which = lambda name: None
    try:
        count.sent("x", "m")
        bad += ["a count was made without the claude program"]
    except SystemExit as stop:
        bad += ["no claude program was refused without saying so"] * ("not on PATH" not in str(stop))
    count.ask, count.shutil.which = real_run, real_which
    bad += ["the worst miss is not given to 2 decimals"] * (skewed["worst_pct"] != round(skewed["worst_pct"], 2))
    bad += ["the median miss is not given to 2 decimals"] * (skewed["median_pct"] != round(skewed["median_pct"], 2))
    bad += [f"the skewed fit's worst miss is {skewed['worst_pct']}%, not the 66.67% worked out"] * (abs(skewed["worst_pct"] - 66.67) > 0.1)
    import tempfile
    root = Path(tempfile.mkdtemp())
    (root / "big").mkdir()
    (root / "big" / "a.txt").write_bytes(b"x" * 3000)
    (root / "small").mkdir()
    (root / "small" / "s.txt").write_bytes(b"z" * 10)
    old = 1_000_000_000
    os.utime(root / "big" / "a.txt", (old, old))
    rows = {r[3]: r for r in count.folders(root, now=old + 5 * 86400)}
    bad += [f"folders rows {rows}"] * (rows.get("big", (0, 0, 0))[:3] != (3000, 1, 5.0))
    bad += ["folders: small folder is missing"] * ("small" not in rows)
    bad += ["atime_works did not answer a bool"] * (not isinstance(count.atime_works(root), bool))
    bad += ["folders printed on an empty root"] * bool(count.folders(Path(tempfile.mkdtemp())))
    for item in bad:
        print("  " + item)
    print("INDEX COUNT FAILED" if bad else "INDEX COUNT OK (real by difference, a fit that knows its worst miss, estimates refused past it)")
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
    print("index.count installed")
