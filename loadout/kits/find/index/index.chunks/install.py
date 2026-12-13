"""index.chunks: Content-defined chunk store: each chunk kept once by SHA-256 under scratch/chunks/; put, get, has.

Card 023 (bred from restic's design document and system 2). Copies chunks.py and index.chunk's chunk_store.py to
.claude/hooks/ (no hook, no setting). Cost every session: 0 at start; disk only. Measured: not measured.

    python -B install.py <repo>          adds; safe to run twice
    python -B install.py --selftest      proves it on a temp folder; exit 0 means it works
"""

import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
G = next(p for p in HERE.parents if p.name == "loadout")   # loadout/, at any depth
sys.path.insert(0, str(G))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.place(HERE, repo, "chunks.py")
    settings_merge.place(settings_merge.find_piece("index.chunk"), repo, "chunk_store.py")


def selftest() -> int:
    repo = Path(tempfile.mkdtemp())
    install(repo)
    install(repo)
    hooks = repo / ".claude" / "hooks"
    bad = [f"{n} not copied" for n in ("chunks.py", "chunk_store.py") if not (hooks / n).is_file()]
    if not bad:
        (repo / "f.txt").write_text("a\nb\nc\n", encoding="utf-8")
        run = lambda *a: subprocess.run([sys.executable, "-S", "-B", str(hooks / "chunks.py"), *a, "--store", str(repo / "s")],  # noqa: E731
                                        capture_output=True, text=True, cwd=repo)
        ident = run("put", str(repo / "f.txt")).stdout.split()[0]
        bad += ["installed copy cannot put then get"] * (run("get", ident).stdout.replace("\r", "") != "a\nb\nc\n")
    for item in bad:
        print("  " + item)
    print("index.chunks FAILED" if bad else "index.chunks OK")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("index.chunks installed")
