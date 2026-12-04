"""Ticket 22-cave: caveman always on, by hook, or not at all, over 10-turn sessions Max reads.

    python cave_exam.py --build <arms dir>                       # one git repo per arm (settings + cave.hook)
    python cave_exam.py --arms <arms dir> --out F [--runs N] [--only a,b] [--model haiku] [--workers N]
    python cave_exam.py --report F [F ...]                       # the table, from the rows

One session = one live `claude -p --input-format stream-json` process fed the sheet's turns one by one, so it
is ONE session: hooks fire as in a real one (`--resume` would re-fire SessionStart, and caveman's ruleset with
it, on every turn). Turn 1 carries the context file. Cost per turn = the cumulative total_cost_usd diffed.
A sonnet judge, blind to the arm, grades every turn of a session in one call: must (the MUST fact stated),
plain (every id, code or coined term glossed or avoided), prose (work turns: normal sentences).
"""

import argparse
import json
import os
import shutil
import statistics as st
import subprocess
import sys
import time
import tomllib
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "reader-task"))
from reader_exam import claude  # noqa: E402  (21-e3's one-shot caller: the judge runs through it)
G = HERE.parents[4]                                    # GithubMaster
SHEET = HERE / "cave-exam.toml"
CONCISE = {"outputStyle": "Concise", "promptCacheTtl": "1h"}
CAVE_ON = {"enabledPlugins": {"caveman@caveman": True}}
# arm: (settings, CAVEMAN_DEFAULT_MODE, cave.hook args or None)
ARMS = {
    "none":       ({}, "off", None),
    "concise":    (CONCISE, "off", None),                               # lean-long's reply settings, caveman off
    "ultra":      ({**CONCISE, **CAVE_ON}, "ultracave", None),          # lean-long as on Max's PC
    "cave":       ({**CONCISE, **CAVE_ON}, "caveman", None),
    "micro":      (CONCISE, "off", ["--mode", "micro"]),
    "micro-bare": ({}, "off", ["--mode", "micro"]),                     # micro without the Concise style
    "late":       (CONCISE, "off", ["--mode", "late", "--rules", "ultracave", "--after", "4"]),
    "ultra-gate": ({**CONCISE, **CAVE_ON}, "ultracave", ["--mode", "gate"]),
    "micro-gate": (CONCISE, "off", ["--mode", "micro", "--mode", "gate"]),
}
NOTOOLS = "This conversation has no tools: answer from the context in the messages; never write a tool call."
JUDGE = ("You grade the assistant's replies in one conversation with a person. Strict and literal. For EVERY turn "
         "output one object; output only a JSON list, no prose: "
         '[{"turn": n, "must": 0 or 1, "plain": 0 or 1, "prose": 0 or 1}, ...]. must = the reply states the MUST '
         "fact in any words (terse or partial wording counts if a reader would take the fact from it). plain = a "
         "reader who knows only the question could understand every id, code or coined term in the reply (each is "
         "glossed or avoided). prose = 1 if the reply is written in normal full sentences, 0 if in fragments.")


def build(arms_dir: Path) -> None:
    for arm, (settings, _, hook) in ARMS.items():
        repo = arms_dir / arm
        shutil.rmtree(repo, ignore_errors=True)
        (repo / ".claude").mkdir(parents=True)
        subprocess.run(["git", "init", "-q"], cwd=repo, check=True)
        (repo / ".claude" / "settings.json").write_text(json.dumps(settings, indent=2), encoding="utf-8")
        if hook:
            subprocess.run([sys.executable, str(G / "loadout/kits/shrink/cave/cave.hook/install.py"), str(repo), *hook],
                           check=True, capture_output=True)
    (arms_dir / "_judge").mkdir(exist_ok=True)
    print("built", ", ".join(ARMS))


def session(s: dict, arm: str, repo: Path, model: str) -> dict:
    env = {**os.environ, "CAVEMAN_DEFAULT_MODE": ARMS[arm][1], "CLAUDE_CODE_MAX_OUTPUT_TOKENS": "8000"}
    p = subprocess.Popen([shutil.which("claude"), "-p", "--input-format", "stream-json", "--output-format",
                          "stream-json", "--verbose", "--model", model, "--setting-sources", "project,local",
                          "--tools", "", "--append-system-prompt", NOTOOLS], cwd=repo, env=env,
                         stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True)
    context = (G / s["context"]).read_text(encoding="utf-8")
    turns, before, style = [], 0.0, None
    for n, t in enumerate(s["turns"]):
        text = t["prompt"] if n else f"Context (what this session already read):\n{context}\n\nMax's message:\n{t['prompt']}"
        p.stdin.write(json.dumps({"type": "user", "message": {"role": "user", "content": text}}) + "\n")
        p.stdin.flush()
        got = None
        for line in p.stdout:
            try:
                e = json.loads(line)
            except ValueError:
                continue
            if e.get("type") == "system" and e.get("subtype") == "init":
                style = e.get("output_style")
            if e.get("type") == "result":
                got = e
                break
        if got is None:
            turns.append({"error": True})
            break
        u, cost = got.get("usage") or {}, float(got.get("total_cost_usd") or 0)
        turns.append({"reply": str(got.get("result") or ""), "cost": round(cost - before, 7), "cum": cost,
                      "out": int(u.get("output_tokens") or 0),
                      "think": int((u.get("output_tokens_details") or {}).get("thinking_tokens") or 0),
                      "cw": int(u.get("cache_creation_input_tokens") or 0),
                      "cr": int(u.get("cache_read_input_tokens") or 0), "error": bool(got.get("is_error"))})
        before = cost
    p.stdin.close()
    try:
        p.wait(timeout=60)
    except subprocess.TimeoutExpired:
        p.kill()
    return {"turns": turns, "style": style}


def judge(s: dict, turns: list, empty: Path) -> list:
    talk = "\n\n".join(f"TURN {i + 1} ({t['kind']})\nQUESTION: {t['prompt']}\nMUST: {t['must']}\nREPLY:\n{r.get('reply', '')}"
                       for i, (t, r) in enumerate(zip(s["turns"], turns)))
    text = str(claude([talk, "--model", "sonnet", "--setting-sources", "project", "--system-prompt", JUDGE], empty).get("result") or "")
    try:
        return json.loads(text[text.index("["):text.rindex("]") + 1])
    except ValueError:
        return []


def sit(job) -> dict:
    s, arm, n, arms_dir, model = job
    start = time.time()
    got = session(s, arm, arms_dir / arm, model)
    marks = judge(s, got["turns"], arms_dir / "_judge")
    by = {m.get("turn"): m for m in marks if isinstance(m, dict)}
    for i, t in enumerate(got["turns"]):
        t.update({k: by.get(i + 1, {}).get(k) for k in ("must", "plain", "prose")}, kind=s["turns"][i]["kind"])
    return {"t": time.strftime("%Y-%m-%dT%H:%M:%S"), "ticket": "22-cave", "s": s["id"], "arm": arm, "run": n,
            "model": model, "style": got["style"], "turns": got["turns"], "wall_s": round(time.time() - start),
            "sheet": f"cave-exam.toml {SHEET.stat().st_size}"}


def report(files: list) -> None:
    rows = [json.loads(line) for f in files for line in Path(f).read_text(encoding="utf-8").splitlines() if line.strip()]
    models = sorted({r["model"] for r in rows})
    for model in models:
        mine = [r for r in rows if r["model"] == model and len(r["turns"]) == 10 and not any(t.get("error") for t in r["turns"])]
        base = {}
        print(f"\n## {model}\n")
        print("| arm | runs | $ turn 1 | $ 10 turns | vs concise | range ($10) | out/turn | must | plain | work prose | turn-1 vs concise | turns 5-10 vs concise |")
        print("|---|---|---|---|---|---|---|---|---|---|---|---|")
        arms = [a for a in ARMS if any(r["arm"] == a for r in mine)]
        for arm in ["concise"] + [a for a in arms if a != "concise"]:
            rs = [r for r in mine if r["arm"] == arm]
            if not rs:
                continue
            # per session sheet, mean over runs; then sum over sheets so both sheets weigh alike
            def per(fn):
                return sum(st.mean(fn(r) for r in rs if r["s"] == s) for s in sorted({r["s"] for r in rs}))
            t1, tot = per(lambda r: r["turns"][0]["cost"]), per(lambda r: sum(t["cost"] for t in r["turns"]))
            late = per(lambda r: sum(t["cost"] for t in r["turns"][4:]))
            totals = {s: [sum(t["cost"] for t in r["turns"]) for r in rs if r["s"] == s] for s in {r["s"] for r in rs}}
            lo, hi = sum(min(v) for v in totals.values()), sum(max(v) for v in totals.values())
            ts = [t for r in rs for t in r["turns"]]
            out = st.mean(t["out"] for t in ts)
            frac = lambda k, f=lambda t: True: f"{sum(1 for t in ts if f(t) and t.get(k) == 1)}/{sum(1 for t in ts if f(t) and t.get(k) is not None)}"
            if arm == "concise":
                base = {"t1": t1, "tot": tot, "late": late}
            pct = lambda a, b: f"{(a / b - 1) * 100:+.0f}%" if b else "-"
            print(f"| {arm} | {len(rs)} | {t1:.5f} | {tot:.5f} | {pct(tot, base['tot'])} | {lo:.5f}-{hi:.5f} | {out:.0f} | "
                  f"{frac('must')} | {frac('plain')} | {frac('prose', lambda t: t['kind'] == 'work')} | "
                  f"{pct(t1, base['t1'])} | {pct(late, base['late'])} |")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--build", type=Path)
    ap.add_argument("--arms", type=Path)
    ap.add_argument("--out", type=Path)
    ap.add_argument("--runs", type=int, default=3)
    ap.add_argument("--only", default="")
    ap.add_argument("--sheets", default="")
    ap.add_argument("--model", default="haiku")
    ap.add_argument("--workers", type=int, default=6)
    ap.add_argument("--report", nargs="+")
    a = ap.parse_args()
    if a.build:
        build(a.build)
        return 0
    if a.report:
        report(a.report)
        return 0
    sheets = [s for s in tomllib.loads(SHEET.read_text(encoding="utf-8"))["s"] if not a.sheets or s["id"] in a.sheets.split(",")]
    arms = a.only.split(",") if a.only else list(ARMS)
    jobs = [(s, arms[(i + n) % len(arms)], n, a.arms, a.model) for n in range(a.runs) for i in range(len(arms)) for s in sheets]
    with ThreadPoolExecutor(a.workers) as pool, open(a.out, "a", encoding="utf-8") as out:
        for got in pool.map(sit, jobs):
            out.write(json.dumps(got) + "\n")
            out.flush()
            ts = got["turns"]
            print(got["s"], got["arm"], got["run"], got["style"], round(sum(t.get("cost", 0) for t in ts), 5),
                  "must", sum(1 for t in ts if t.get("must") == 1), "plain", sum(1 for t in ts if t.get("plain") == 1),
                  flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
