"""cacheprobe.py [N] [PARALLEL]: does a leanp run's start reach the prompt cache at all? (idea 3, cache warming)

Runs leanp's own one-task command N times (default 2) on a one-line ask, in an empty git repo under the system temp
folder; with PARALLEL, all at once. Prints each call's cost and its input, cache-write, cache-read and output tokens.
A start under the model's smallest cacheable prefix writes nothing, and then warming has nothing to warm.
"""
import json
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[4] / "loadout/kits/limit/run/run.lean"))
import leanp  # noqa: E402

KEYS = ("input_tokens", "cache_creation_input_tokens", "cache_read_input_tokens", "output_tokens")


def call(repo: Path) -> dict:
    done = subprocess.run(leanp.command("Reply with the word ok.", repo), cwd=repo, capture_output=True, text=True,
                          stdin=subprocess.DEVNULL, timeout=300)
    return json.loads(done.stdout)


def main() -> None:
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 2
    with tempfile.TemporaryDirectory() as tmp:
        repo = Path(tmp)
        subprocess.run(["git", "init", "-q"], cwd=repo, check=True)
        if len(sys.argv) > 2:
            with ThreadPoolExecutor(n) as pool:
                got = list(pool.map(call, [repo] * n))
        else:
            got = [call(repo) for _ in range(n)]
    for i, d in enumerate(got):
        u = d.get("usage") or {}
        print(i, f"${d.get('total_cost_usd'):.5f}", *(f"{k.split('_input')[0].replace('_tokens', '')}={u.get(k)}" for k in KEYS))


if __name__ == "__main__":
    main()
