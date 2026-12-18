"""index.bits: rerank a shortlist of chunks by the popcount distance between bit codes hashed from words and trigrams.

    python <GithubMaster>/loadout/kits/find/index/index.bits/install.py <repo>
    python install.py --selftest

Card 090, bred from index.trigram (the shortlist it ranks) and S17 (bit codes compared by popcount; there the codes come
from real embeddings, here from hashed words and trigrams, which is the experiment) with system 6. Copies bits.py to
<repo>/.claude/hooks/. `python .claude/hooks/bits.py "query" path...` cuts the files into 30-line chunks, makes each a
128-bit simhash and prints the ten nearest to the query's code. No hook, nothing wired.
Why: to learn whether a few bytes a chunk, counted with xor and popcount, can reorder a trigram shortlist without a model.
Cost every session: nothing at start; 16 bytes a chunk, made on the spot. Builds the core only: pure Python, no compiled
popcount (an int.bit_count with a bin().count fallback), codes not stored.
Measured: not measured. Floor not measured: the right chunk stays in the top 10 where trigram ranking had it; dies if
reranking does not move the right chunk up on the frozen questions. Safe to run again.
"""

import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.place(HERE, Path(repo), "bits.py")


def selftest() -> int:
    bad = []
    done = subprocess.run([sys.executable, "-B", str(HERE / "bits.py"), "--selftest"], capture_output=True, text=True)
    bad += ["bits selftest failed: " + done.stdout[-200:]] * (done.returncode != 0)
    repo = Path(tempfile.mkdtemp())
    install(repo)
    install(repo)
    tool = repo / ".claude" / "hooks" / "bits.py"
    bad += ["script not placed"] * (not tool.is_file())
    (repo / "a.txt").write_text("trigram index of files\n" * 40, encoding="utf-8")
    ran = subprocess.run([sys.executable, "-B", str(tool), "trigram index", str(repo / "a.txt")], capture_output=True, text=True)
    bad += [f"no ranking printed: {ran.stderr[-100:]}"] * (ran.returncode != 0 or "a.txt:1-30" not in ran.stdout)
    print("\n".join("  " + b for b in bad) + ("\n" if bad else "") + ("index.bits FAILED" if bad else "index.bits OK"))
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("index.bits installed")
