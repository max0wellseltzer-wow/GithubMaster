"""index.design: reads a site's design tokens and finds the near-twins that drift, and draws them as one page.

Why: Max's notes of 2026-12-02 (the shipping video): "getting your design consistent is the best way to build a
brand"; the design system page (colours, glows, fonts, motion) became what every later asset was made from. A
system written once and not read back drifts: each prompt adds a colour a shade off. This reads what the code
uses, names the drift, and draws the system as a page the owner can open.
What it adds: index_design.py and hookkit.py in .claude/hooks/. No hook: run on demand.
Cost every session: 0 bytes at start, no hooks. Measured: not measured.

    python -B install.py <repo>          copies index_design.py and hookkit.py to .claude/hooks/
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.place(HERE, repo, "index_design.py")
    settings_merge.place(settings_merge.LOADOUT / "kits", repo, "hookkit.py")


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("index.design installed")
