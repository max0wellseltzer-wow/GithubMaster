"""page.stranger: reads a page the way a stranger does, and says what they cannot tell from it.

    python -S -B .claude/hooks/page_stranger.py <page.html> [--strict]     --strict: exit 1 when a question fails
    python page_stranger.py --selftest

The builder knows the product; a visitor knows nothing. This reads one HTML page as text, the way they meet it,
and answers five questions from what is on the page, not from intent:
  what is it      a headline (h1) that exists, is one, and is short enough to read at a glance (HEADLINE words)
  first screen    the first FOLD words a visitor reads, printed, so the owner reads exactly that
  what do I do    an action (a button or a link whose words ask for one) within the first FOLD words
  why believe     a number, a quote, a review or a name a stranger can check
  can everyone    every image has an alt (empty for decoration); the page has a title and a description
Page, the parser, is shared: page.cta and page.ship read pages with it.
"""

from __future__ import annotations

import re
import subprocess
import sys
from html.parser import HTMLParser
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)] + [str(p) for p in HERE.parents if p.name == "kits"][:1]
import hookkit as kit  # noqa: E402

HEADLINE = 12
FOLD = 80
VERBS = re.compile(r"\b(buy|get|start|try|reserve|book|join|sign ?up|subscribe|order|pre-?order|download|shop|claim|"
                   r"request|contact|apply|register|learn how|see how|watch|call|donate|add to cart)\b", re.I)
PROOF = re.compile(r"\d+\s*(%|x\b|×|k\b|\+)|\b(review|rated|testimonial|study|trusted by|customers|athletes|"
                   r"stars?)\b|[“\"][^”\"]{12,}[”\"]", re.I)
QUIET = {"script", "style", "noscript", "template", "svg"}
BLOCKS = {"section", "header", "footer", "main", "article", "aside", "nav"}


class Page(HTMLParser):
    """One page, read once: words in order, headings, actions, images, links, metas, sections."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.words, self.h1, self.actions, self.images, self.links = [], [], [], [], []
        self.metas, self.title, self.lang, self.sections = {}, "", "", []
        self.open, self.quiet, self.grab = [], 0, None

    def handle_starttag(self, tag, attrs):
        a = {k: (v or "") for k, v in attrs}
        self.quiet += tag in QUIET
        if tag == "html":
            self.lang = a.get("lang", "")
        if tag == "meta":
            key = (a.get("name") or a.get("property") or "").lower()
            if key:
                self.metas[key] = a.get("content", "")
            self.metas.update({"charset": a["charset"]} if "charset" in a else {})
        if tag == "img":
            self.images.append(a)
        for attr in ("href", "src"):
            if a.get(attr) and tag in ("a", "link", "img", "script", "source", "video", "audio", "iframe"):
                self.links.append(a[attr])
        if tag in BLOCKS:
            self.sections.append({"tag": tag, "id": a.get("id", ""), "words": [], "actions": [], "ids": [a.get("id", "")],
                                  "depth": len(self.open)})
            self.open.append(len(self.sections) - 1)
        elif a.get("id") and self.open:
            self.sections[self.open[-1]]["ids"].append(a["id"])
        if tag == "input" and a.get("type") in ("submit", "button"):     # no end tag: whole as it stands
            self.act("input", a.get("value") or ("Submit" if a["type"] == "submit" else ""), "", len(self.words))
        elif tag in ("a", "button", "h1", "title") and not self.quiet:   # an icon's own <title> is not the page's
            self.grab = {"tag": tag, "href": a.get("href", ""), "text": "", "at": len(self.words)}

    def handle_endtag(self, tag):
        self.quiet -= tag in QUIET and self.quiet > 0
        if tag in BLOCKS and self.open:
            self.open.pop()
        if self.grab and tag == self.grab["tag"]:
            self.close()

    def close(self) -> None:
        g, self.grab = self.grab, None
        self.act(g["tag"], g["text"], g["href"], g["at"])

    def act(self, tag: str, text: str, href: str, at: int) -> None:
        text = " ".join(text.split())
        if tag == "h1":
            self.h1.append(text)
        elif tag == "title":
            self.title = text
        elif text and (tag in ("button", "input") or VERBS.search(text)):
            act = {"text": text, "href": href, "at": at}
            self.actions.append(act)
            for i in self.open:
                self.sections[i]["actions"].append(act)

    def handle_data(self, data):
        if self.quiet:
            return
        if self.grab:
            self.grab["text"] += " " + data
        if self.grab and self.grab["tag"] == "title":
            return
        found = data.split()
        self.words += found
        for i in self.open:
            self.sections[i]["words"] += found


def read(path: Path) -> Page:
    page = Page()
    page.feed(path.read_text(encoding="utf-8", errors="replace"))
    return page


def questions(page: Page) -> list:
    """(passed, question, what the page shows) for each of the five questions."""
    head = page.h1[0] if page.h1 else ""
    fold = " ".join(page.words[:FOLD])
    first = next((a for a in page.actions if a["at"] < FOLD), None)
    proof = PROOF.search(" ".join(page.words))
    no_alt = [i.get("src", "?") for i in page.images if "alt" not in i]       # alt="" says "decoration": right
    return [
        (bool(head) and len(page.h1) == 1 and len(head.split()) <= HEADLINE, "what is it",
         f"h1: \"{head}\"" + (f" ({len(head.split())} words; {HEADLINE} or fewer reads at a glance)" if head else "none")
         + (f"; {len(page.h1)} h1s compete" if len(page.h1) > 1 else "")),
        (bool(fold), "first screen", f"\"{fold[:400]}\""),
        (bool(first), "what do I do", f"first action: \"{first['text']}\" -> {first['href'] or '(button)'}" if first else
         (f"first action only at word {page.actions[0]['at']}: \"{page.actions[0]['text']}\"" if page.actions else
          "no action anywhere: no button, no link that asks")),
        (bool(proof), "why believe", f"first proof: \"{proof.group(0)}\"" if proof else
         "nothing to check: no number, quote, review or name"),
        (not no_alt and bool(page.title) and bool(page.metas.get("description")), "can everyone",
         ", ".join(x for x in [f"{len(no_alt)} image(s) without alt: {', '.join(no_alt[:4])}" if no_alt else "",
                               "" if page.title else "no <title>",
                               "" if page.metas.get("description") else "no meta description"] if x) or "yes"),
    ]


def main(argv: list) -> int:
    names = [a for a in argv if not a.startswith("--")]
    if not names or not Path(names[0]).is_file():
        print("Name a page: page_stranger.py <page.html> [--strict]")
        return 2
    rows = questions(read(Path(names[0])))
    print(f"A stranger reads {names[0]}:")
    for ok, question, shows in rows:
        print(f"  {'ok  ' if ok else 'MISS'} {question}: {shows}")
    return 1 if "--strict" in argv and not all(ok for ok, _, _ in rows) else 0


def selftest() -> int:
    top = kit.sandbox()
    good = top / "good.html"
    good.write_text("<html lang=en><head><title>Infra</title><meta name=description content='A band'>"
                    "<style>h1{color:red}</style></head><body><header><h1>Run longer on the same breath</h1>"
                    "<p>Infra is a band for endurance athletes.</p><a href='#reserve'>Reserve yours</a></header>"
                    "<section id=proof><p>Trusted by 2,000 athletes. 12% longer runs.</p><img src=a.png alt='band'></section>"
                    "</body></html>", encoding="utf-8")
    page = read(good)
    rows = {q: (ok, shows) for ok, q, shows in questions(page)}
    bad = [f"good page failed {q}: {s}" for q, (ok, s) in rows.items() if not ok]
    bad += ["read the style"] * ("color:red" in " ".join(page.words))
    bad += ["sections not read"] * ([s["tag"] for s in page.sections] != ["header", "section"])
    poor = top / "poor.html"
    poor.write_text("<h1>Welcome</h1><h1>To the future of human potential and performance optimisation today</h1>"
                    + "<p>" + "words " * 120 + "</p><a href=/buy>Buy now</a><img src=x.png>", encoding="utf-8")
    rows = {q: (ok, shows) for ok, q, shows in questions(read(poor))}
    bad += [f"poor page passed {q}" for q in ("what is it", "what do I do", "why believe", "can everyone") if rows[q][0]]
    bad += ["late action not named"] * ("only at word" not in rows["what do I do"][1])
    form = top / "form.html"                       # an <input> has no end tag; an icon's <title> is not the page's
    form.write_text("<title>Book</title><section><form><input type=submit value='Book a table'></form></section>"
                    "<footer><button><svg><title>arrow</title></svg>Go up</button><input type=submit></footer>", encoding="utf-8")
    page = read(form)
    bad += [f"a submit button was lost: {page.actions}"] * ([a["text"] for a in page.actions] != ["Book a table", "Go up", "Submit"])
    bad += ["the submit button is not its section's"] * ([len(s["actions"]) for s in page.sections] != [1, 2])
    bad += [f"an icon's title was read as the page's: {page.title}"] * (page.title != "Book")
    for path, words, want in ((good, [], 0), (good, ["--strict"], 0), (poor, [], 0), (poor, ["--strict"], 1)):
        got = subprocess.run([sys.executable, "-B", __file__, str(path), *words], capture_output=True).returncode
        bad += [f"{path.name} {words}: exit code {got}, not {want}"] * (got != want)
    return kit.report("page.stranger", bad)


if __name__ == "__main__":
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else sys.exit(main(sys.argv[1:]))
