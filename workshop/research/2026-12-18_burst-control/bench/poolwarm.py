"""poolwarm.py [FOLDERS] [KB]: route.pool with real helpers, all started together against the first one run alone.

Each trial gives its helpers a system prompt nobody has cached (a fresh random first line, then KB kilobytes of
filler, default 20: a helper brief's size), so the first writer really is cold. Helpers: haiku, no tools, no setting
sources, one short answer. Prints each arm's summed cost and wall seconds (default 4 folders).
"""
import re
import sys
import tempfile
import time
import uuid
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[4] / "loadout/kits/find/route/route.pool"))
import pool  # noqa: E402


def trial(repo: Path, warm: bool, kb: int) -> tuple[float, float]:
    brief = repo.parent / f"brief-{warm}.txt"
    line = "A helper reads one folder and answers in one word. Rule {n}: say only what you saw in the folder.\n"
    brief.write_text(f"run {uuid.uuid4()}\n" + "".join(line.format(n=n) for n in range(kb * 1000 // len(line))),
                     encoding="utf-8")
    command = (f'claude -p "Reply with the one word: $GHM_FOLDER" --model haiku --output-format json --tools "" '
               f'--setting-sources "" --strict-mcp-config --disable-slash-commands --system-prompt "$(cat {brief})"')
    t0 = time.monotonic()
    out = pool.pool_run(repo, "q", command, warm)
    return float(re.search(r"summed cost \$([0-9.]+)", out).group(1)), time.monotonic() - t0


def main() -> None:
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 4
    kb = int(sys.argv[2]) if len(sys.argv) > 2 else 20
    with tempfile.TemporaryDirectory() as tmp:
        repo = Path(tmp) / "repo"
        for i in range(n):
            (repo / f"folder{i}").mkdir(parents=True)
        for warm in (False, True, False, True):
            usd, sec = trial(repo, warm, kb)
            print(f"{'first alone' if warm else 'all together':12} {n} helpers  ${usd:.4f}  {sec:.1f}s", flush=True)


if __name__ == "__main__":
    main()
