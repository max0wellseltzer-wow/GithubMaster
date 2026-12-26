"""Zip the ghm-free plugin for claude.ai's Add > Upload plugin: apps/free-plugin/dist/ghm-free.zip, the folder's
.claude-plugin/, skills/ and README.md under one top-level ghm-free/ directory.

    python -B apps/free-plugin/pack.py            build it
    python -B apps/free-plugin/pack.py --check    exit 1 when the zip is missing or differs from the folder
    python -B apps/free-plugin/pack.py --selftest  routing, index, sizes, doc numbers, evals, room script selftests
"""
from __future__ import annotations

import io
import json
import re
import subprocess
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
            if path.is_file() and "__pycache__" not in path.parts and path.suffix != ".pyc" and path.name != ".DS_Store":
                out[f"ghm-free/{path.relative_to(root).as_posix()}"] = path.read_bytes()
    return out


def build(found: dict[str, bytes]) -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        for name, data in found.items():
            z.writestr(zipfile.ZipInfo(name, (2026, 1, 1, 0, 0, 0)), data, zipfile.ZIP_DEFLATED)
    return buf.getvalue()


def hygiene(found: dict[str, bytes]) -> list[str]:
    """What a first user would trip on: a script the chat sandbox's older Python cannot parse, a door that names a
    different version than the manifest, a zip too big to upload comfortably."""
    import ast
    bad = []
    for name, data in found.items():
        if name.endswith(".py"):
            try:
                ast.parse(data.decode("utf-8"), name, feature_version=(3, 9))
            except SyntaxError as e:
                bad.append(f"{name}: not Python 3.9 syntax (line {e.lineno}): {e.msg}")
    version = json.loads(found["ghm-free/.claude-plugin/plugin.json"])["version"]
    door = (found["ghm-free/skills/ghm/SKILL.md"] + found["ghm-free/skills/ghm/help.md"]).decode("utf-8")
    said = re.findall(r"ghm-free (\d+\.\d+\.\d+)", door)
    bad += [f"the door says ghm-free {s}; plugin.json is {version}" for s in said if s != version]
    size = len(build(found))
    bad += [f"zip is {size // 1024} KB; keep it under 1024 KB"] * (size > 1024 * 1024)
    # every command the help promises must be routed by the door, or "ghm help" advertises a dead command
    only_door = found["ghm-free/skills/ghm/SKILL.md"].decode("utf-8")
    helps = found["ghm-free/skills/ghm/help.md"].decode("utf-8")
    for cmd in sorted(set(re.findall(r"`ghm ([a-z]+(?: to)?)", helps))):
        bad += [f"help.md offers `ghm {cmd}` but the door never routes it"] * (cmd not in only_door)
    return bad


def drift(found: dict[str, bytes], rooms: int) -> list[str]:
    """Numbers the docs state about the plugin must match the plugin: room count, door size, version, headline."""
    bad = []
    manifest = json.loads(found["ghm-free/.claude-plugin/plugin.json"])
    market_file = HERE.parent.parent / ".claude-plugin" / "marketplace.json"
    market = next((p for p in json.loads(market_file.read_text(encoding="utf-8"))["plugins"]
                   if p["name"] == manifest["name"]), {})
    readme = (HERE / "README.md").read_text(encoding="utf-8")
    arch = (HERE / "ARCHITECTURE.md").read_text(encoding="utf-8")
    for where, text in (("README.md", readme), ("ARCHITECTURE.md", arch), ("plugin.json", manifest["description"]),
                        ("marketplace.json", market.get("description", ""))):
        for n in re.findall(r"(?<!up to )\b(\d+) (?:job )?(?:playbooks|rooms)\b|Rooms \((\d+)\)", text):
            got = int(n[0] or n[1])
            bad += [f"{where} says {got} rooms; there are {rooms}"] * (got != rooms)
    kb = round(len(found["ghm-free/skills/ghm/SKILL.md"]) / 1024, 1)
    for where, text in (("README.md", readme), ("ARCHITECTURE.md", arch)):
        for said in re.findall(r"`ghm` skill \(([\d.]+) KB|`ghm` \(always on, ([\d.]+) KB", text):
            said = float(said[0] or said[1])
            bad += [f"{where} says the ghm door is {said} KB; it is {kb} KB"] * (said != kb)
    bad += [f"marketplace.json: {k} differs from plugin.json" for k in ("version", "description")
            if market.get(k) != manifest[k]]
    major_minor = ".".join(manifest["version"].split(".")[:2])
    bad += [f"README.md title is not version {major_minor}"] * (f"(ghm-free) {major_minor}" not in readme.splitlines()[0])
    head = re.search(r"\*\*Measured[^*\n]*\*\*[^\n]*?(\d+)% fewer tokens", readme)
    if not head:
        return bad + ["README.md has no '**Measured...**' line with an 'N% fewer tokens' headline"]
    for where, text in (("plugin.json", manifest["description"]), ("ARCHITECTURE.md", arch)):
        for pct in re.findall(r"(\d+)% (?:less|fewer tokens)", text):
            if pct != head.group(1):
                bad.append(f"{where} says {pct}% fewer; README's Measured line says {head.group(1)}%")
    return bad


def evals() -> list[str]:
    bad = [f"{d.name}/: a second eval folder; keep one (evals/)" for d in HERE.iterdir()
           if d.is_dir() and d.name.startswith("evals") and d.name != "evals"]
    for case in sorted((HERE / "evals").iterdir()) if (HERE / "evals").is_dir() else []:
        if case.is_dir() and case.name != "results":  # results/ is what `claude plugin eval` writes (ignored by git)
            bad += [f"evals/{case.name}: no prompt.md"] * (not (case / "prompt.md").is_file())
            bad += [f"evals/{case.name}: no graders"] * (not list((case / "graders").glob("*.md")))
    return bad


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
        if router and folder != "ghm" and not re.search(rf"(?<![\w-]){re.escape(folder)}(?![\w-])", router):
            bad.append(f"{folder}: not in ghm's routing table, so it would only load by chance")
        desc = [ln for ln in found[n].decode("utf-8").split("---")[1].splitlines() if ln.startswith("description:")]
        chars += len(desc[0]) if desc else 0
        bad += [f"{folder}: description over 330 characters (every chat pays for it)"] * (bool(desc) and len(desc[0]) > 330)
    rooms = sorted({n.split("/")[-2] for n in found if n.startswith("ghm-free/skills/ghm/rooms/") and n.endswith("/ROOM.md")})
    routes = found.get("ghm-free/skills/ghm/routes.md", b"").decode("utf-8")
    for r in rooms:
        bad += [f"room {r}: no line in routes.md"] * (f"**{r}**" not in routes)
        text = found[f"ghm-free/skills/ghm/rooms/{r}/ROOM.md"].decode("utf-8")
        for ref in set(re.findall(r"SKILL_DIR/(scripts/[\w./-]+\.py)", text)):
            bad += [f"room {r}: names {ref}, which is not in its folder"] * (f"ghm-free/skills/ghm/rooms/{r}/{ref}" not in found)
    index = found.get("ghm-free/skills/ghm/index.md", b"").decode("utf-8")
    bad += ["no index.md: the door reads it to pick a room"] * (not index)
    bad += [f"index.md is {len(index.encode())} bytes: keep it under 3,000 (read on every room pick)"] * (len(index.encode()) > 3000)
    listed = set(re.findall(r"^- ([\w-]+):", index, re.M))
    bad += [f"room {r}: no line in index.md" for r in rooms if r not in listed]
    bad += [f"index.md names {r}, which is not a shipped room" for r in sorted(listed - set(rooms))]
    routed = set(re.findall(r"^- \*\*([\w-]+)\*\*", routes, re.M)) - {"code-map"}
    bad += [f"routes.md names {r}, which is not a shipped room" for r in sorted(routed - set(rooms))]
    bad += drift(found, len(rooms))
    bad += hygiene(found)
    bad += evals()
    for n in sorted(found):
        if n.endswith(".py") and b"def selftest" in found[n]:
            run = subprocess.run([sys.executable, "-B", str(HERE / n.split("/", 1)[1]), "--selftest"],
                                 capture_output=True, text=True, timeout=60)
            bad += [f"{n}: --selftest failed: {(run.stdout + run.stderr).strip()[-200:]}"] * (run.returncode != 0)
        if n.endswith(".py") and "/scripts/" in n:  # a user or Claude asking for help never sees a traceback
            run = subprocess.run([sys.executable, "-I", "-B", str(HERE / n.split("/", 1)[1]), "--help"],
                                 capture_output=True, text=True, timeout=60, stdin=subprocess.DEVNULL)
            bad += [f"{n}: --help crashes"] * ("Traceback" in run.stdout + run.stderr)
    for test in sorted(HERE.glob("test_*.py")):  # checks that are not shipped in the zip
        run = subprocess.run([sys.executable, "-B", str(test)], capture_output=True, text=True, timeout=60)
        bad += [f"{test.name} failed: {(run.stdout + run.stderr).strip()[-200:]}"] * (run.returncode != 0)
    bad += ["build is not repeatable"] * (build(found) != build(files()))
    bad += [f"STALE: dist/{ZIP.name} differs from the sources (run python -B apps/free-plugin/pack.py)"] * (
        not ZIP.is_file() or ZIP.read_bytes() != build(found))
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
