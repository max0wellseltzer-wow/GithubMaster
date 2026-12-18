"""spend.receipt: one line per session, appended to scratch/spend/receipts.csv at Stop (card 140).

    python <GithubMaster>/loadout/kits/limit/spend/spend.receipt/install.py <repo>
    python <GithubMaster>/loadout/kits/limit/spend/spend.receipt/install.py <repo> --to <tracked/file.csv>

Copies spend_receipt.py, hookkit.py and budget.bill's bill.py and prices.json to .claude/hooks/, adds one Stop hook, and allows the new
file (scratch/spend/receipts.csv, or the --to file). --to: a path relative to the repo, no spaces, kept by git, so a
cloud session's row survives the container; mark it `merge=union` in .gitattributes. Cost every session: 0 at start,
one hook run a turn. Measured: not measured. Safe to run again.
"""

import sys
from pathlib import Path, PurePosixPath

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def target(args: list) -> str | None:
    """The --to path, refused unless it is relative, inside the repo and free of spaces."""
    if "--to" not in args:
        return None
    at = args.index("--to") + 1
    to = args[at] if at < len(args) else ""
    path = PurePosixPath(to)
    if not to or to.startswith("-") or path.is_absolute() or ".." in path.parts or " " in to or ":" in to:
        raise SystemExit(f"REFUSED: --to needs a relative path inside the repo with no spaces, not {to!r}. Nothing was written.")
    return to


def install(repo: Path, to: str | None = None) -> None:
    settings_merge.place(HERE.parents[1] / "budget" / "budget.bill", repo, "bill.py", "prices.json")
    settings_merge.kit(HERE, repo, "spend_receipt.py", {"Stop": ""}, "--hook" + (f" --to {to}" if to else ""))
    settings_merge.allow_new(repo, [to or "scratch/spend/receipts.csv"], "spend.receipt")


if __name__ == "__main__":
    args = sys.argv[1:]
    to = target(args)
    rest = [a for i, a in enumerate(args) if a != "--to" and (i == 0 or args[i - 1] != "--to")]
    install(settings_merge.repo_arg(rest, __doc__, ()), to)
    print("spend.receipt installed" + (f", rows to {to}" if to else ""))
