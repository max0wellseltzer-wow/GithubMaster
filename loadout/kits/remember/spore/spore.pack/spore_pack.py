"""spore.pack: one JSON file that carries a thread, a state file and listed files, each with its sha256.

    python -S -B spore_pack.py write OUT.json --thread THREAD.md --state STATE.json FILE...
    python -S -B spore_pack.py read PACK.json DEST_FOLDER
    python -S -B spore_pack.py --selftest

Card 245, bred from `spore-handoff` x `packet.state` (symbiogenesis: the spore carries files byte-exact but no state;
the state packet has state but no files; fused they are one JSON). `write` stores the thread, the state and each
listed file as base64 with its sha256. `read` checks every hash before it writes anything, and refuses when one does
not match, when a path is absolute or leaves the folder, or when a destination file already exists. Floor (card): the
round trip returns the same bytes on 100 files, CRLF and binary included; not re-run here. Dies if plain `git stash` or
a branch carries the same state at the same size.
Cost every session: 0 at start; the JSON is read once, by the next session that asks for it.
Measured: not measured. Standard library only; it is a plain script, placed by install.py.
"""

from __future__ import annotations

import base64
import hashlib
import json
import sys
from pathlib import Path, PurePosixPath

FORMAT = 1


def entry_of(data: bytes) -> dict:
    return {"sha256": hashlib.sha256(data).hexdigest(), "b64": base64.b64encode(data).decode("ascii")}


def write_pack(out: Path, thread: Path, state: Path, files: list[str], base: Path = Path(".")) -> int:
    parts = {"thread.txt": thread.read_bytes(), "state.txt": state.read_bytes()}
    for name in files:
        if PurePosixPath(name.replace("\\", "/")).is_absolute() or ".." in Path(name).parts:
            print(f"REFUSED: {name} is absolute or leaves the folder. Nothing was written.")
            return 2
    pack = {"format": FORMAT, "parts": {k: entry_of(v) for k, v in parts.items()},
            "files": {name.replace("\\", "/"): entry_of((base / name).read_bytes()) for name in files}}
    out.write_text(json.dumps(pack, indent=1), encoding="utf-8")
    print(f"packed {len(files)} files, thread and state into {out}")
    return 0


def read_pack(pack_file: Path, dest: Path) -> int:
    pack = json.loads(pack_file.read_text(encoding="utf-8"))
    items = {**pack.get("parts", {}), **pack.get("files", {})}
    bad = [name for name, row in items.items()
           if hashlib.sha256(base64.b64decode(row["b64"])).hexdigest() != row["sha256"]]
    if bad:
        print("REFUSED: hash mismatch in " + ", ".join(bad) + ". Nothing was written.")
        return 1
    for name in pack.get("files", {}):
        if PurePosixPath(name).is_absolute() or ".." in PurePosixPath(name).parts:
            print(f"REFUSED: {name} is absolute or leaves the folder. Nothing was written.")
            return 1
    targets = {name: dest / name for name in items}
    clash = [name for name, path in targets.items() if path.exists()]
    if clash:
        print("REFUSED: already there: " + ", ".join(clash) + ". Nothing was written.")
        return 1
    for name, path in targets.items():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(base64.b64decode(items[name]["b64"]))
    print(f"restored {len(targets)} files into {dest}")
    return 0


def main(argv: list[str]) -> int:
    if argv[1:2] == ["--selftest"]:
        return selftest()
    if argv[1:2] == ["write"] and "--thread" in argv and "--state" in argv:
        thread, state = Path(argv[argv.index("--thread") + 1]), Path(argv[argv.index("--state") + 1])
        skip = {argv.index("--thread") + 1, argv.index("--state") + 1, argv.index("--thread"), argv.index("--state")}
        files = [a for i, a in enumerate(argv) if i > 2 and i not in skip]
        return write_pack(Path(argv[2]), thread, state, files)
    if argv[1:2] == ["read"] and len(argv) == 4:
        return read_pack(Path(argv[2]), Path(argv[3]))
    print(__doc__.split("\n\n")[1].strip())
    return 2


def selftest() -> int:
    import tempfile
    root = Path(tempfile.mkdtemp())
    src, dest = root / "src", root / "dest"
    (src / "sub").mkdir(parents=True)
    (src / "crlf.txt").write_bytes(b"a\r\nb\r\n")
    (src / "bin.dat").write_bytes(bytes(range(256)))
    (src / "sub" / "notes.md").write_text("notes\n", encoding="utf-8")
    (src / "thread.md").write_text("the thread so far\n", encoding="utf-8")
    (src / "state.json").write_text('{"step": 3}\n', encoding="utf-8")
    names = ["crlf.txt", "bin.dat", "sub/notes.md"]
    pack = root / "spore.json"
    bad = []
    bad += ["a file was refused at write"] * (write_pack(pack, src / "thread.md", src / "state.json", names, src) != 0)
    bad += ["a path that leaves the folder was packed"] * (
        write_pack(root / "bad.json", src / "thread.md", src / "state.json", ["../x"], src) != 2)
    bad += ["the round trip is not byte-exact"] * (read_pack(pack, dest) != 0 or any(
        (dest / name).read_bytes() != (src / name).read_bytes() for name in names))
    bad += ["the thread or state did not come back"] * (
        (dest / "thread.txt").read_bytes() != (src / "thread.md").read_bytes()
        or (dest / "state.txt").read_bytes() != (src / "state.json").read_bytes())
    tampered = json.loads(pack.read_text(encoding="utf-8"))
    tampered["files"]["bin.dat"]["b64"] = base64.b64encode(b"not the same bytes").decode("ascii")
    fake = root / "tampered.json"
    fake.write_text(json.dumps(tampered), encoding="utf-8")
    bad += ["a hash mismatch was accepted"] * (read_pack(fake, root / "fresh") != 1)
    bad += ["a refused pack wrote files"] * (root / "fresh").exists()
    escaped = json.loads(pack.read_text(encoding="utf-8"))
    escaped["files"] = {"../outside.txt": entry_of(b"x")}
    leaving = root / "leaving.json"
    leaving.write_text(json.dumps(escaped), encoding="utf-8")
    bad += ["a pack path that leaves the folder was restored"] * (read_pack(leaving, root / "leave") != 1)
    bad += ["a restore over existing files was allowed"] * (read_pack(pack, dest) != 1)
    for item in bad:
        print("  " + item)
    print("SPORE PACK FAILED" if bad else f"SPORE PACK OK ({len(names)} files, thread, state)")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
