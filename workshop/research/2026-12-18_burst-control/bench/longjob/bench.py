"""bench.py ARM N REP: run the first N steps of the long job, print one JSON line (cost, tokens, score).

ARM live  = one leanp session, every message sent to it (leanp --job).
ARM fresh = one fresh leanp session per message; the only state carried over is inv.py on disk.
Runs in /tmp/lj/<arm>_<n>_<rep>. Needs `claude` on PATH. Scores with hidden.py (one check per step).
"""
import json
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[4] / "loadout/kits/limit/run/run.lean"))
import leanp  # noqa: E402
from steps import STEPS  # noqa: E402


def tokens(ev: dict) -> int:
    u = (ev or {}).get("usage", {})
    return sum(u.get(k, 0) for k in ("input_tokens", "cache_creation_input_tokens", "cache_read_input_tokens", "output_tokens"))


def main(arm: str, n: int, rep: int) -> None:
    d = Path("/tmp/lj") / f"{arm}_{n}_{rep}"
    subprocess.run(["rm", "-rf", str(d)])
    d.mkdir(parents=True)
    subprocess.run(["git", "init", "-q"], cwd=d)
    usd, tok = 0.0, 0
    if arm == "live":
        chat = leanp.Chat(d, "haiku", "edit")
        for s in STEPS[:n]:
            r = chat.say(s)
            tok += tokens(r)
        usd = chat.usd
        chat.close()
    else:
        for s in STEPS[:n]:
            r = leanp.once(s, d, "haiku", "edit") or {}
            usd += r.get("total_cost_usd", 0)
            tok += tokens(r)
    score = subprocess.run([sys.executable, "-I", str(HERE / "hidden.py"), str(d), str(n)],
                           capture_output=True, text=True).stdout.strip()
    print(json.dumps({"arm": arm, "n": n, "rep": rep, "usd": round(usd, 4), "tokens": tok, "score": score}), flush=True)


if __name__ == "__main__":
    main(sys.argv[1], int(sys.argv[2]), int(sys.argv[3]))
