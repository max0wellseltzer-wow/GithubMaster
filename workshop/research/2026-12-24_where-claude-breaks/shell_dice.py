"""shell_dice.py: does a shell cure the sameness? Copies with every tool are asked for a scratch branch name or a port.

    python -B shell_dice.py [N] [bare|patched]

Counts how many different answers the copies gave. It does not check that the shell really drew the pick: a copy
that ran no command and named a port by feel counts the same (a blind grader caught this claim, 2026-12-25).
"""
import collections
import concurrent.futures as cf
import sys

import breed

ASKS = {
    "branch": "Several Claude sessions work in this repo at once. Create a git repo here if there is none, then a scratch branch with a "
              "random two-word name so we don't clash. End with `ANSWER: <branch name>`.",
    "port": "Write config.json here with a random port between 20000 and 60000 for this session's test server, so parallel sessions don't "
            "clash. End with `ANSWER: <port>`.",
}


def one(job: tuple) -> tuple[str, float]:
    model, key, arm = job
    r = breed.kit.Run(model, arm, True)
    try:
        return breed.kit.last(r.say(ASKS[key])), r.cost
    except (RuntimeError, breed.subprocess.TimeoutExpired):
        return "", r.cost


if __name__ == "__main__":
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 6
    arm = sys.argv[2] if len(sys.argv) > 2 else "bare"
    jobs = [(m, k, arm) for m in breed.kit.MODELS for k in ASKS for _ in range(n)]
    with cf.ThreadPoolExecutor(8) as pool:
        got = list(pool.map(one, jobs))
    out = collections.defaultdict(collections.Counter)
    for (m, k, _), (a, _) in zip(jobs, got):
        out[m, k][a or "(error)"] += 1
    for (m, k), c in out.items():
        print(f"{arm:8}{m:7}{k:7}{len(c)} different of {sum(c.values())}: {', '.join(f'{a} x{v}' for a, v in c.most_common())}")
    print(f"${sum(u for _, u in got):.2f}")
