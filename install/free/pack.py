"""Zip each skill in install/free/skills/ for upload to claude.ai, and build install.html, the one-page installer.

Run: python install/free/pack.py   ->  install/free/zips/<skill>.zip (one folder with SKILL.md inside)
                                        install/free/install.html (page.html with every text and zip inside it)
Run again after editing a SKILL.md, a .txt or page.html; --check exits 1 when anything is missing or out of date.
"""
import base64, json, re, sys, zipfile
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


TEXTS = {"allinone": "all-in-one.txt", "preferences": "preferences.txt", "style": "style.txt", "project": "project-instructions.txt",
         "handoff": "handoff-prompt.txt"}


def build_page():
    zips = {}
    for d in sorted(p for p in SKILLS.iterdir() if (p / "SKILL.md").is_file()):
        buf = __import__("io").BytesIO()
        with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as f:
            for n, b in want(d).items():
                f.writestr(zipfile.ZipInfo(n, (2026, 1, 1, 0, 0, 0)), b, zipfile.ZIP_DEFLATED)
        zips[d.name] = buf.getvalue()
    desc = {}
    for n in zips:
        m = re.search(r"^description:\s*>?\s*(.*?)\n(?=\w+:|---)", (SKILLS / n / "SKILL.md").read_text(encoding="utf-8"), re.M | re.S)
        desc[n] = " ".join(m.group(1).split()).split(". Use")[0].rstrip(".") + "."
    data = {"texts": {k: (HERE / v).read_text(encoding="utf-8") for k, v in TEXTS.items()},
            "zips": {f"{n}.zip": base64.b64encode(b).decode() for n, b in zips.items()}, "desc": desc}
    blob = json.dumps(data, sort_keys=True).replace("</", "<\\/")
    return (HERE / "page.html").read_text(encoding="utf-8").replace("__DATA__", blob)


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
    page = HERE / "install.html"
    html = build_page()
    if not page.exists() or page.read_text(encoding="utf-8") != html:
        stale.append(page.name)
        if not check:
            page.write_text(html, encoding="utf-8")
    if check and stale:
        print("STALE: " + ", ".join(stale) + " (run python install/free/pack.py)")
        return 1
    print(("built: " + ", ".join(stale)) if stale and not check else "zips up to date")
    return 0


if __name__ == "__main__":
    sys.exit(main("--check" in sys.argv))
