"""index.seal: Writes one sealed file of hashes for every index and checks them all in one pass, at session start.

    python -S -B .claude/hooks/index_seal.py write <file> ... [--query <script> ...]   seal the named files now
    python -S -B .claude/hooks/index_seal.py check                                    names the changed ones, exit 1
    python -S -B .claude/hooks/index_seal.py --hook                                    SessionStart: one line on a mismatch
    python index_seal.py --selftest

The seal is index.seal.json in the git folder, so it is never tracked: {"files": {path: sha256}, "queries": [names]}.
Paths are relative to the checkout's top folder. "queries" lists the query scripts that index.fence guards (--query).
A sealed file that is gone counts as changed. With no seal, every mode says nothing.
Why: card 195 (index.hash x forward-spec-hash-verify, crossover): one sealed file for every index, checked in one pass,
so "were any of my indexes changed behind my back?" has one answer. Parents: index.hash (the digest) and
forward-spec-hash-verify (the frozen spec, here the seal and its one-line warning).
Cost every session: at SessionStart it hashes each sealed file (card bar: under 30 ms with 20 indexes; not measured).
One line of context on a mismatch, nothing otherwise.
Quality floor (card 195): no false alarm over 50 sessions (not measured).
Measured: not measured.
Builds the core only: sha256 of the file bytes stands in for index.hash's digest; the seal carries no signature.
"""

from __future__ import annotations

import hashlib
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)] + [str(p) for p in HERE.parents if p.name == "kits"][:1]
import hookkit as kit  # noqa: E402

RECORD = "index.seal.json"


def seal_digest_of(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def seal_changed(top: Path, record: dict) -> list:
    """The sealed files that are gone or whose bytes differ from the seal, in seal order."""
    out = []
    for rel, want in record.get("files", {}).items():
        if not (top / rel).is_file() or seal_digest_of(top / rel) != want:
            out.append(rel)
    return out


def seal_write(top: Path, names: list, queries: list) -> int:
    missing = [name for name in names if not (top / name).is_file()]
    if missing:
        print("index.seal: not a file: " + ", ".join(missing))
        return 2
    record = {"files": {name: seal_digest_of(top / name) for name in names}, "queries": sorted(set(queries))}
    kit.save(top, RECORD, record)
    print(f"index.seal: sealed {len(names)} file(s)")
    return 0


def seal_check(top: Path) -> int:
    changed = seal_changed(top, kit.load(top, RECORD))
    if changed:
        print("index.seal: changed since sealed: " + ", ".join(changed))
    return 1 if changed else 0


def seal_cli(top: Path, argv: list) -> int:
    args = argv[1:]
    cut = args.index("--query") if "--query" in args else len(args)
    if argv[0] == "write":
        return seal_write(top, args[:cut], args[cut + 1:])
    return seal_check(top)


def reply(ev: dict) -> dict | None:
    top = kit.root(ev)
    changed = seal_changed(top, kit.load(top, RECORD))
    if not changed:
        return None
    return kit.context("SessionStart", "index.seal: changed since sealed: " + ", ".join(changed)
                       + ". Restore them, or re-seal with index_seal.py write.")


def selftest() -> int:
    top, bad = kit.sandbox().resolve(), []
    (top / "idx.md").write_text("alpha\n", encoding="utf-8")
    seal_write(top, ["idx.md"], ["find.py"])
    if seal_changed(top, kit.load(top, RECORD)):
        bad.append("an unchanged sealed file was named as changed")
    if reply({"cwd": str(top)}) is not None:
        bad.append("the hook spoke about an unchanged seal")
    (top / "idx.md").write_text("alpha!\n", encoding="utf-8")
    if seal_changed(top, kit.load(top, RECORD)) != ["idx.md"]:
        bad.append("a one-byte change was not named")
    said = (reply({"cwd": str(top)}) or {}).get("hookSpecificOutput", {}).get("additionalContext", "")
    if "idx.md" not in said:
        bad.append("the hook did not name the changed file")
    (top / "idx.md").unlink()
    if seal_check(top) != 1:
        bad.append("a deleted sealed file did not fail the check")
    if reply({"cwd": str(kit.sandbox())}) is not None:
        bad.append("a checkout with no seal spoke")
    return kit.report("index.seal", bad)


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    if sys.argv[1:2] and sys.argv[1] in ("write", "check"):
        sys.exit(seal_cli(kit.root({"cwd": str(Path.cwd())}), sys.argv[1:]))
    kit.run(reply)
