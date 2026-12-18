"""page.ship: says whether a static site is ready to ship, and what stops it.

    python -S -B .claude/hooks/page_ship.py [site folder]      exit 1 when anything FAILs; WARNs do not stop it
    python page_ship.py --selftest

The last step before a link goes to people is the one most often done by eye. This reads every HTML page under the
folder (dependencies and .git skipped) with page.stranger's Page and checks what a visitor or a link preview meets:
  FAIL  no index.html; a page without <title>; placeholder text left in (lorem ipsum, TODO, TBD, "your headline");
        a link or asset at localhost or 127.0.0.1; a local link or asset whose file is not there
  WARN  no meta description, viewport or lang; no og:title or og:image (the link preview); no favicon; an asset of
        BIG bytes or more
"""

from __future__ import annotations

import re
import sys
from pathlib import Path
from urllib.parse import unquote, urlparse

HERE = Path(__file__).resolve().parent
KITS = [p for p in HERE.parents if p.name == "kits"][:1]
sys.path[:0] = [str(HERE)] + [str(p) for p in KITS] + [str(p / "test" / "page" / "page.stranger") for p in KITS]
import hookkit as kit  # noqa: E402
import page_stranger as stranger  # noqa: E402   Page, read: one reading of a page, shared with page.stranger

BIG = 2_000_000
SKIP = {"node_modules", ".git", ".vercel", ".next", "vendor"}
PLACEHOLDER = re.compile(r"lorem ipsum|\bTODO\b|\bTBD\b|\bFIXME\b|your (headline|tagline|company|name) here|"
                         r"placeholder text|\[insert [^\]]+\]", re.I)
LOCAL = re.compile(r"\b(localhost|127\.0\.0\.1|0\.0\.0\.0)(:\d+)?\b")


def findings(folder: Path) -> list:
    """(level, where, what) for each problem, FAILs first."""
    out = []
    pages = [p for p in sorted(folder.rglob("*.htm*")) if p.is_file() and not SKIP & set(p.relative_to(folder).parts)]
    if not (folder / "index.html").is_file():
        out.append(("FAIL", folder.name + "/", "no index.html: the site's address opens nothing"))
    icon = (folder / "favicon.ico").is_file()
    for path in pages:
        rel, page = path.relative_to(folder).as_posix(), stranger.read(path)
        text = " ".join(page.words)
        out += [("FAIL", rel, "no <title>")] * (not page.title)
        out += [("FAIL", rel, f"placeholder left in: \"{m.group(0)}\"") for m in list(PLACEHOLDER.finditer(text))[:3]]
        for link in dict.fromkeys(page.links):
            if LOCAL.search(link):
                out.append(("FAIL", rel, f"points at this computer: {link}"))
                continue
            url = urlparse(link)
            if url.scheme or link.startswith(("//", "#", "data:", "mailto:", "tel:", "javascript:")) or not url.path:
                continue
            target = (folder / unquote(url.path).lstrip("/")) if url.path.startswith("/") else (path.parent / unquote(url.path))
            if target.is_dir():
                target = target / "index.html"
            if not target.exists():
                out.append(("FAIL", rel, f"links to a file that is not there: {link}"))
        icon = icon or any(re.search(r"(fav)?icon[\w-]*\.(ico|png|svg)", x, re.I) for x in page.links)
        for key, why in (("description", "no meta description (search results show a guess)"),
                         ("viewport", "no meta viewport (phones show it zoomed out)"),
                         ("og:title", "no og:title (a shared link has no preview title)"),
                         ("og:image", "no og:image (a shared link has no picture)")):
            out += [("WARN", rel, why)] * (key not in page.metas)
        out += [("WARN", rel, "no lang on <html>")] * (not page.lang)
    out += [("WARN", folder.name + "/", "no favicon")] * (bool(pages) and not icon)
    for path in folder.rglob("*"):
        if path.is_file() and not SKIP & set(path.relative_to(folder).parts) and path.stat().st_size >= BIG:
            out.append(("WARN", path.relative_to(folder).as_posix(), f"{path.stat().st_size // 1_000_000} MB: slow on a phone"))
    return sorted(out, key=lambda row: row[0] != "FAIL")


def main(argv: list) -> int:
    folder = Path(argv[0] if argv else ".").resolve()
    rows = findings(folder)
    fails = sum(level == "FAIL" for level, _, _ in rows)
    for level, where, what in rows:
        print(f"  {level} {where}: {what}")
    print(f"{folder.name}: " + (f"NOT READY, {fails} fail(s)" if fails else "ready to ship")
          + f", {len(rows) - fails} warning(s)")
    return 1 if fails else 0


def selftest() -> int:
    top = kit.sandbox()
    site = top / "site"
    (site / "img").mkdir(parents=True)
    (site / "img" / "a.png").write_bytes(b"x")
    (site / "favicon.ico").write_bytes(b"x")
    head = ("<html lang=en><head><title>Infra</title><meta name=description content=d><meta name=viewport content=w>"
            "<meta property=og:title content=t><meta property=og:image content=/img/a.png></head>")
    (site / "index.html").write_text(head + "<body><img src='img/a.png' alt=a><a href='/about/'>About</a>"
                                     "<a href='https://x.example'>x</a><a href='#top'>top</a></body></html>", encoding="utf-8")
    (site / "about").mkdir()
    (site / "about" / "index.html").write_text(head + "<body><a href='../index.html'>home</a></body>", encoding="utf-8")
    bad = [f"clean site found: {r}" for r in findings(site)]
    (site / "about" / "index.html").write_text("<body><p>Lorem ipsum dolor. TODO copy</p><img src='http://localhost:3000/b.png'>"
                                               "<a href='../missing.html'>m</a></body>", encoding="utf-8")
    said = [f"{lvl} {what}" for lvl, _, what in findings(site)]
    for want in ("FAIL no <title>", "FAIL placeholder left in: \"Lorem ipsum\"", "FAIL placeholder left in: \"TODO\"",
                 "FAIL points at this computer", "FAIL links to a file that is not there: ../missing.html",
                 "WARN no og:image"):
        bad += [f"missed: {want}"] * (not any(s.startswith(want) for s in said))
    bad += ["FAILs not first"] * (not said[0].startswith("FAIL"))
    return kit.report("page.ship", bad)


if __name__ == "__main__":
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else main(sys.argv[1:])
