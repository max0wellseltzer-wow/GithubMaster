"""page.cta: names each section of a page that leads nowhere near its main action.

    python -S -B .claude/hooks/page_cta.py <page.html> [--goal "#reserve"] [--strict]
    python page_cta.py --selftest

Every section and every visual should point a visitor at the one action the page is for. The main action is the
one named with --goal (an href), or else the href the page's actions point at most. Each top-level section (header,
section, main, footer, article, aside; nav is skipped) is then one of:
  holds it     it has an action that goes to the goal
  is the goal  no such action, but the goal's own #id is in it: this is where the others lead
  points on    it has an action, but to somewhere else
  dead end     no action at all: a visitor who stops reading here has nowhere to go
An in-page goal (#id) that no element carries is named too: a button that scrolls nowhere. --strict exits 1 on a
dead end or a missing target. Pages are read with page.stranger's Page, so both read a page the same way.
"""

from __future__ import annotations

import contextlib
import io
import subprocess
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
KITS = [p for p in HERE.parents if p.name == "kits"][:1]
sys.path[:0] = [str(HERE)] + [str(p) for p in KITS] + [str(p / "test" / "page" / "page.stranger") for p in KITS]
import hookkit as kit  # noqa: E402
import page_stranger as stranger  # noqa: E402   Page, read: one reading of a page, shared with page.stranger


def goal(page, given: str = "") -> str:
    if given:
        return given
    hrefs = Counter(a["href"] for a in page.actions if a["href"] and a["href"] != "#")
    return hrefs.most_common(1)[0][0] if hrefs else ""


def verdicts(page, target: str) -> list:
    """(verdict, section label, words) for each top-level section, in page order."""
    out = []
    for sec in page.sections:
        if sec["depth"] or sec["tag"] == "nav":
            continue
        label = f"<{sec['tag']}{' id=' + sec['id'] if sec['id'] else ''}> \"{' '.join(sec['words'][:8])}\""
        if any(a["href"] == target for a in sec["actions"]):
            out.append(("holds it", label, len(sec["words"])))
        elif target.startswith("#") and target[1:] in sec["ids"]:
            out.append(("is the goal", label, len(sec["words"])))
        else:
            out.append(("points on" if sec["actions"] else "dead end", label, len(sec["words"])))
    return out


def main(argv: list) -> int:
    names = [a for a in argv if not a.startswith("--") and (argv.index(a) == 0 or argv[argv.index(a) - 1] != "--goal")]
    if not names or not Path(names[0]).is_file():
        print("Name a page: page_cta.py <page.html> [--goal \"#reserve\"] [--strict]")
        return 2
    page = stranger.read(Path(names[0]))
    target = goal(page, argv[argv.index("--goal") + 1] if "--goal" in argv[:-1] else "")
    if not target and page.actions:
        print(f"{names[0]}: its buttons name no address, so which one the page is for cannot be told: --goal \"#id\"")
        return 0
    if not target:
        print(f"{names[0]}: no action to point at. Add the one the page is for (a button: Reserve, Buy, Book...).")
        return 1
    rows = verdicts(page, target)
    ids = {i for s in page.sections for i in s["ids"] if i}
    lost = target.startswith("#") and len(target) > 1 and target[1:] not in ids and f'id="{target[1:]}"' not in \
        Path(names[0]).read_text(encoding="utf-8", errors="replace").replace("'", '"')
    print(f"{names[0]}: main action -> {target}" + (" (NO element has that id: it scrolls nowhere)" if lost else ""))
    for verdict, label, words in rows:
        print(f"  {verdict.upper() if verdict == 'dead end' else verdict:11} {label} ({words} words)")
    held = sum(v in ("holds it", "is the goal") for v, _, _ in rows)
    print(f"  {held} of {len(rows)} section(s) hold the action or are its goal; {sum(v == 'dead end' for v, _, _ in rows)} dead end(s)")
    return 1 if "--strict" in argv and (lost or any(v == "dead end" for v, _, _ in rows)) else 0


def selftest() -> int:
    top = kit.sandbox()
    path = top / "p.html"
    path.write_text("<nav><a href='/about'>About</a></nav><header><h1>Infra</h1><a href='#reserve'>Reserve yours</a></header>"
                    "<section id=how><p>How it works</p><a href='/science'>See how it works</a></section>"
                    "<section id=story><p>Long story, no button</p><div><p>more</p></div></section>"
                    "<section id=reserve><p>Ready?</p><button>Reserve</button><a href='#reserve'>Get yours</a></section>",
                    encoding="utf-8")
    page = stranger.read(path)
    target = goal(page)
    rows = [(v, label.split(">")[0]) for v, label, _ in verdicts(page, target)]
    bad = ["goal not found"] * (target != "#reserve")
    want = [("holds it", "<header"), ("points on", "<section id=how"), ("dead end", "<section id=story"),
            ("holds it", "<section id=reserve")]
    bad += [f"verdicts wrong: {rows}"] * (rows != want)
    with contextlib.redirect_stdout(io.StringIO()) as said:
        bad += ["strict passed a dead end"] * (main([str(path), "--strict"]) != 1)
        bad += ["missing target not failed"] * (main([str(path), "--goal", "#nowhere"]) != 0 or
                                                main([str(path), "--goal", "#nowhere", "--strict"]) != 1)
    bad += ["missing target not said"] * ("scrolls nowhere" not in said.getvalue())
    path.write_text("<main><section><a href='/buy'>Buy</a></section><section><p>inner</p></section></main>", encoding="utf-8")
    bad += ["nested sections judged alone"] * (len(verdicts(stranger.read(path), "/buy")) != 1)
    path.write_text("<header><a href='#book'>Book a table</a></header><section id=menu><p>Soup</p></section>"
                    "<section><div id=book><form><input type=submit value='Send'></form></div></section>"
                    "<footer><a href='#book'>Book</a></footer>", encoding="utf-8")
    rows = [v for v, _, _ in verdicts(stranger.read(path), "#book")]
    bad += [f"the section every button leads to is not called the goal: {rows}"] * (rows != ["holds it", "dead end", "is the goal", "holds it"])
    ran = lambda *words: subprocess.run([sys.executable, "-B", __file__, str(path), *words], capture_output=True, text=True)  # noqa: E731
    bad += ["exit code: a dead end passed --strict, or failed without it"] * (ran("--strict").returncode != 1 or ran().returncode != 0)
    path.write_text("<section><form action='/join'><button>Join</button></form></section>", encoding="utf-8")
    bad += ["a page whose action is a form's button was told it has none"] * ("--goal" not in ran().stdout or ran().returncode != 0)
    return kit.report("page.cta", bad)


if __name__ == "__main__":
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else sys.exit(main(sys.argv[1:]))
