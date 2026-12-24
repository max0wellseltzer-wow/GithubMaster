"""page_check.py: pre-launch check of one uploaded HTML or Markdown page.

    python3 page_check.py PAGE.html|PAGE.md      stdlib only; exit 1 when anything FAILs
    python3 page_check.py --selftest

FAIL: placeholder text (lorem ipsum, TODO, TBD, "your headline"), localhost links, no title.
WARN: no meta description, viewport, og:title, og:image, favicon; no lang; images without alt.
Also prints the first 80 words a stranger reads, and whether an action word appears in them.
"""
import re
import sys
from html.parser import HTMLParser
from pathlib import Path

PLACEHOLDER = re.compile(r"lorem ipsum|\bTODO\b|\bTBD\b|\bFIXME\b|your (headline|tagline|company|name) here|"
                         r"placeholder text|\[insert [^\]]+\]", re.I)
LOCAL = re.compile(r"\b(localhost|127\.0\.0\.1|0\.0\.0\.0)(:\d+)?\b")
ACTION = re.compile(r"\b(buy|get|start|try|reserve|book|join|sign ?up|subscribe|order|download|shop|claim|"
                    r"request|contact|apply|register|learn how|see how|watch|call|donate|add to cart)\b", re.I)


class Page(HTMLParser):
    def __init__(self):
        super().__init__()
        self.title = ""
        self.metas, self.links, self.words = set(), [], []
        self.lang = False
        self.noalt = 0
        self.h1 = 0
        self.icon = False
        self._in, self._quiet = "", 0

    def handle_starttag(self, tag, attrs):
        a = {k: (v or "") for k, v in attrs}
        self._in = tag
        if tag in ("script", "style"):
            self._quiet += 1
        if tag == "html" and a.get("lang"):
            self.lang = True
        if tag == "meta":
            key = a.get("name") or a.get("property")
            if key and a.get("content", "x").strip():
                self.metas.add(key.lower())
        if tag == "link" and "icon" in a.get("rel", "").lower():
            self.icon = True
        if tag == "h1":
            self.h1 += 1
        if tag == "img" and not a.get("alt", "").strip():
            self.noalt += 1
        for k in ("href", "src"):
            if a.get(k):
                self.links.append(a[k])

    def handle_endtag(self, tag):
        if tag in ("script", "style"):
            self._quiet = max(0, self._quiet - 1)
        self._in = ""

    def handle_data(self, data):
        if self._in == "title":
            self.title += data.strip()
        elif not self._quiet:
            self.words += data.split()


def check(text, is_md):
    out = []
    if is_md:
        for m in re.finditer(r"\]\(([^)\s]+)", text):
            if LOCAL.search(m.group(1)):
                out.append(("FAIL", f"link points at this computer: {m.group(1)}"))
        words = re.sub(r"[#*_`>\[\]()]", " ", text).split()
        if not re.search(r"^#\s+\S", text, re.M):
            out.append(("FAIL", "no top-level heading"))
        meta_note = "Markdown has no meta tags; check them in the final HTML."
    else:
        p = Page()
        p.feed(text)
        words, meta_note = p.words, ""
        if not p.title:
            out.append(("FAIL", "no <title>"))
        for link in dict.fromkeys(p.links):
            if LOCAL.search(link):
                out.append(("FAIL", f"link points at this computer: {link}"))
        for key, why in (("description", "no meta description (search results show a guess)"),
                         ("viewport", "no meta viewport (phones show it zoomed out)"),
                         ("og:title", "no og:title (a shared link has no preview title)"),
                         ("og:image", "no og:image (a shared link has no picture)")):
            if key not in p.metas:
                out.append(("WARN", why))
        if not p.icon:
            out.append(("WARN", "no favicon <link rel=icon>"))
        if not p.lang:
            out.append(("WARN", "no lang on <html>"))
        if p.noalt:
            out.append(("WARN", f"{p.noalt} image(s) without alt text"))
        if p.h1 != 1:
            out.append(("WARN", f"{p.h1} <h1> headings (want exactly 1)"))
    joined = " ".join(words)
    for m in list(PLACEHOLDER.finditer(joined))[:3]:
        out.append(("FAIL", f'placeholder left in: "{m.group(0)}"'))
    fold = " ".join(words[:80])
    out.append(("INFO", "first 80 words a stranger reads: " + fold))
    out.append(("INFO" if ACTION.search(fold) else "WARN",
                "action word in the first 80 words" if ACTION.search(fold) else "no action word in the first 80 words"))
    if meta_note:
        out.append(("INFO", meta_note))
    return sorted(out, key=lambda r: ("FAIL", "WARN", "INFO").index(r[0]))


def main(argv):
    if argv[:1] == ["--selftest"]:
        bad = check("<html><head></head><body><h1>Lorem ipsum</h1><a href='http://localhost:3000/x'>Go</a></body></html>", False)
        fails = [r for r in bad if r[0] == "FAIL"]
        assert len(fails) == 3, fails
        print("selftest: ok")
        return 0
    if not argv:
        print(__doc__)
        return 2
    path = Path(argv[0])
    rows = check(path.read_text(encoding="utf-8", errors="replace"), path.suffix.lower() in (".md", ".markdown", ".txt"))
    for level, what in rows:
        print(f"  {level} {what}")
    fails = sum(r[0] == "FAIL" for r in rows)
    print(f"{path.name}: " + (f"NOT READY, {fails} fail(s)" if fails else "ready to ship"))
    return 1 if fails else 0


if __name__ == "__main__":
    if {"-h", "--help"} & set(sys.argv[1:]):
        sys.exit(print(__doc__))
    try:
        sys.exit(main(sys.argv[1:]))
    except OSError as e:
        sys.exit(f"page_check: {e.strerror}: {e.filename}\nusage: python3 page_check.py PAGE.html|PAGE.md")
