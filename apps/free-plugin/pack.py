"""Zip the ghm-free plugin for claude.ai's Add > Upload plugin: apps/free-plugin/dist/ghm-free.zip, the folder's
.claude-plugin/, skills/ and README.md under one top-level ghm-free/ directory.

    python -B apps/free-plugin/pack.py            build it
    python -B apps/free-plugin/pack.py --check    exit 1 when the zip is missing or differs from the folder
    python -B apps/free-plugin/pack.py --selftest
"""
from __future__ import annotations

import io
import re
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
            if path.is_file() and "__pycache__" not in path.parts:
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
    router = found.get("ghm-free/skills/ghm/SKILL.md", b"").decode("utf-8")
    bad += ["no ghm start skill (skills/ghm/SKILL.md) to route to the others"] * (not router)
    chars = 0
    for n in skills:
        folder = n.split("/")[-2]
        if router and folder != "ghm" and not re.search(rf"(?<![\w-]){re.escape(folder)}(?![\w-])", router.split("## Playbooks")[-1]):
            bad.append(f"{folder}: not in ghm's routing table, so it would only load by chance")
        desc = [ln for ln in found[n].decode("utf-8").split("---")[1].splitlines() if ln.startswith("description:")]
        chars += len(desc[0]) if desc else 0
        bad += [f"{folder}: description over 330 characters (every chat pays for it)"] * (bool(desc) and len(desc[0]) > 330)
    rooms = sorted({n.split("/")[-2] for n in found if n.startswith("ghm-free/skills/ghm/rooms/") and n.endswith("/ROOM.md")})
    routes = found.get("ghm-free/skills/ghm/routes.md", b"").decode("utf-8")
    for r in rooms:
        bad += [f"room {r}: not in ghm's table"] * (not re.search(rf"(?<![\w-]){re.escape(r)}(?![\w-])", router.split("## Playbooks")[-1]))
        bad += [f"room {r}: no line in routes.md"] * (f"**{r}**" not in routes)
        text = found[f"ghm-free/skills/ghm/rooms/{r}/ROOM.md"].decode("utf-8")
        for ref in set(re.findall(r"SKILL_DIR/(scripts/[\w./-]+\.py)", text)):
            bad += [f"room {r}: names {ref}, which is not in its folder"] * (f"ghm-free/skills/ghm/rooms/{r}/{ref}" not in found)
    bad += ["build is not repeatable"] * (build(found) != build(files()))
    print("\n".join(bad) or f"PACK OK ({len(skills)} skills, {len(rooms)} rooms, {chars} description characters, all routed from ghm)")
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
