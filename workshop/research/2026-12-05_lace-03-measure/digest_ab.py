"""A/B: the usage-digest strand. The same bench questions about workshop/bench/usage.txt, asked with and without
the one line the neural-lace Survey gives its agent (run armsGHM.py --digest; do not aggregate usage.txt by hand).
Fresh clone per run, .claude removed in both arms, read-only tools. Truth computed here from usage.txt."""
import json, re, shutil, subprocess, sys, time
from collections import Counter
from pathlib import Path
G = Path("/home/user/GithubMaster"); OUT = Path("/tmp/dg"); OUT.mkdir(exist_ok=True)
SHA = subprocess.run(["git", "-C", str(G), "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
LINE = ("Run `python -B workshop/bench/armsGHM.py --digest` for the bench's arms in one line each "
        "(do not aggregate usage.txt by hand).")
SCOPE = "Count only the rows of workshop/bench/usage.txt that have an `arm`, a `sheet` and a `cost_list_usd` field."
QS = {
    "most": "Which arm other than bare has the most such rows? Answer with the arm's name only.",
    "right": "How many such rows of the arm `x-apex` have the verdict RIGHT? Answer with the number only.",
    "cost": "What is the sum of `cost_list_usd` over such rows of the arm `lean-bone`, in dollars to the cent? Answer with the number only.",
}


def truth() -> dict:
    text = subprocess.run(["git", "-C", str(G), "show", f"{SHA}:workshop/bench/usage.txt"], capture_output=True, text=True).stdout
    rows = []
    for line in text.splitlines():
        try:
            r = json.loads(line)
        except ValueError:
            continue
        if r.get("arm") and r.get("sheet") and r.get("cost_list_usd") is not None:
            rows.append(r)
    most = Counter(r["arm"] for r in rows if r["arm"] != "bare").most_common(1)[0][0]
    right = sum(r.get("verdict") == "RIGHT" for r in rows if r["arm"] == "x-apex")
    cost = round(sum(r["cost_list_usd"] for r in rows if r["arm"] == "lean-bone"), 2)
    return {"most": most, "right": str(right), "cost": f"{cost:.2f}"}


def graded(q: str, answer: str, key: str) -> bool:
    last = answer.strip().splitlines()[-1] if answer.strip() else ""
    if q == "cost":
        nums = re.findall(r"\d+\.\d+|\d+", last.replace(",", ""))
        return any(abs(float(n) - float(key)) < 0.006 for n in nums)
    return re.search(rf"(?<![\w-]){re.escape(key)}(?![\w-])", last) is not None


KEY = truth()
print(json.dumps({"sha": SHA[:12], "truth": KEY}), flush=True)
for i in range(int(sys.argv[1])):
    for q, ask in QS.items():
        for arm in ("on", "off"):
            wt = OUT / f"c-{arm}"
            shutil.rmtree(wt, ignore_errors=True)
            subprocess.run(["git", "clone", "-q", "--shared", "--no-checkout", str(G), str(wt)], check=True, capture_output=True)
            subprocess.run(["git", "-C", str(wt), "checkout", "-q", "--detach", SHA], check=True, capture_output=True)
            shutil.rmtree(wt / ".claude", ignore_errors=True)
            prompt = (SCOPE + " " + ask + ("\n\n" + LINE if arm == "on" else "")
                      + "\n\nEnd with one line that holds only the answer.")
            t = time.time()
            p = subprocess.run(["claude", "-p", prompt, "--model", "haiku", "--output-format", "json",
                                "--setting-sources", "project,local", "--strict-mcp-config", "--max-turns", "20",
                                "--allowedTools", "Bash(python:*)", "Bash(python3:*)", "Read", "Grep", "Glob"],
                               cwd=wt, stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=900)
            try:
                j = json.loads(p.stdout)
            except ValueError:
                j = {"result": "RAW " + p.stdout[:800] + " ERR " + p.stderr[:800]}
            u = j.get("usage") or {}
            ans = str(j.get("result", ""))
            print(json.dumps({"q": q, "arm": arm, "right": graded(q, ans, KEY[q]), "turns": j.get("num_turns"),
                              "cost": j.get("total_cost_usd"),
                              "tokens": sum(u.get(k, 0) or 0 for k in ("input_tokens", "output_tokens",
                                            "cache_read_input_tokens", "cache_creation_input_tokens")),
                              "s": round(time.time() - t, 1), "answer": ans}), flush=True)
for c in ("c-on", "c-off"):
    shutil.rmtree(OUT / c, ignore_errors=True)
