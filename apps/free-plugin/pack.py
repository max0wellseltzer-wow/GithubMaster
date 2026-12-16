"""Zip the ghm-free plugin for claude.ai's Add > Upload plugin: apps/free-plugin/dist/ghm-free.zip, the folder's
.claude-plugin/, skills/ and README.md under one top-level ghm-free/ directory.

    python -B apps/free-plugin/pack.py            build it
    python -B apps/free-plugin/pack.py --check    exit 1 when the zip is missing or differs from the folder
    python -B apps/free-plugin/pack.py --selftest
"""
from __future__ import annotations

import io
import sys
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ZIP = HERE / "dist" / "ghm-free.zip"
KEEP = (".claude-plugin", "skills", "README.md")


def files(root: Path = HERE) -> dict[str, bytes]:
    out = {}
    for top in KEEP:
        for path in sorted([root / top] if (root / top).is_file() else (root / top).rglob("*")):
            if path.is_file():
                out[f"ghm-free/{path.relative_to(root).as_posix()}"] = path.read_bytes()
    return out


def build(found: dict[str, bytes]) -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        for name, data in found.items():
            z.writestr(zipfile.ZipInfo(name, (2026, 1, 1, 0, 0, 0)), data, zipfile.ZIP_DEFLATED)
    return buf.getvalue()


def selftest() -> int:
    found = files()
    bad = ["no manifest at ghm-free/.claude-plugin/plugin.json"] * ("ghm-free/.claude-plugin/plugin.json" not in found)
    bad += ["a top-level bin/ stops claude.ai installing it"] * any(n.startswith("ghm-free/bin/") for n in found)
    skills = [n for n in found if n.endswith("/SKILL.md")]
    bad += ["no skill"] * (not skills)
    for n in skills:
        head = found[n].decode("utf-8").split("---")[1]
        folder = n.split("/")[-2]
        bad += [f"{n}: name is not its folder {folder}"] * (f"name: {folder}\n" not in head)
    bad += ["build is not repeatable"] * (build(found) != build(files()))
    print("\n".join(bad) or f"PACK OK ({len(skills)} skills)")
    return 1 if bad else 0


if __name__ == "__main__":
    if "--selftest" in sys.argv:
        sys.exit(selftest())
    data = build(files())
    if "--check" in sys.argv:
        ok = ZIP.is_file() and ZIP.read_bytes() == data
        print("ZIP OK" if ok else f"STALE: {ZIP.name} (run python -B apps/free-plugin/pack.py)")
        sys.exit(0 if ok else 1)
    ZIP.parent.mkdir(exist_ok=True)
    ZIP.write_bytes(data)
    print(f"built {ZIP.relative_to(HERE.parent.parent)} ({len(data)} bytes)")
