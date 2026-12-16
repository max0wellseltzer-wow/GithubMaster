"""Zip each skill in install/free/skills/ for upload to claude.ai (Settings, Capabilities, Skills).

Run: python install/free/pack.py   ->  install/free/zips/<skill>.zip (one folder with SKILL.md inside).
Run again after editing a SKILL.md; --check exits 1 when a zip is missing or out of date.
"""
import sys, zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
SKILLS, ZIPS = HERE / "skills", HERE / "zips"


def want(d):
    return {f"{d.name}/{p.relative_to(d).as_posix()}": p.read_bytes() for p in sorted(d.rglob("*")) if p.is_file()}


def have(z):
    if not z.exists():
        return None
    with zipfile.ZipFile(z) as f:
        return {n: f.read(n) for n in f.namelist()}


def main(check):
    ZIPS.mkdir(exist_ok=True)
    stale = []
    for d in sorted(p for p in SKILLS.iterdir() if (p / "SKILL.md").is_file()):
        z, files = ZIPS / f"{d.name}.zip", want(d)
        if have(z) == files:
            continue
        stale.append(z.name)
        if not check:
            with zipfile.ZipFile(z, "w", zipfile.ZIP_DEFLATED) as f:
                for n, b in files.items():
                    f.writestr(zipfile.ZipInfo(n, (2026, 1, 1, 0, 0, 0)), b, zipfile.ZIP_DEFLATED)
    if check and stale:
        print("STALE: " + ", ".join(stale) + " (run python install/free/pack.py)")
        return 1
    print(("built: " + ", ".join(stale)) if stale and not check else "zips up to date")
    return 0


if __name__ == "__main__":
    sys.exit(main("--check" in sys.argv))
