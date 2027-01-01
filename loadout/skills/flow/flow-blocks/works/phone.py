"""phone: one page that starts any of the workflows from a phone, with nothing installed.

    python phone.py [--branch NAME]      writes ../phone.html from the flows' own headers (run it after a flow's header changed)
    python phone.py --selftest           the page is not stale, and its chooser ranks as works/choose.py does (when node is there)

The person types what they want; the nearest flows come up by the same words choose.py goes by; a tap picks one; the button is a
plain link to Claude Code's new-session page with the ask filled in (https://claude.ai/code/new?q=...&repo=...), which the Claude
app on a phone opens itself. The person still presses send. The page sends nothing, keeps the repo's name in the browser only,
and the session's last message is the run's card (flow.py result). --branch: the ask names a branch of GithubMaster, for as long
as the workflows are not on its main branch.
"""

from __future__ import annotations

import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import choose  # noqa: E402

PAGE = HERE.parent / "phone.html"
ORDER = {"productive": "Everyday work", "fascinating": "Strange and useful", "joining": "Between repos", "": "Fair test"}


def cards() -> list[dict]:
    found = []
    for name, head in choose.heads(HERE).items():
        if (HERE.parent / "flows" / f"{name}.flow").is_file():
            found.append({"name": name, "set": head.get("set", ""), "goal": head["goal"].strip("()"), "leaves": head.get("leaves", ""), "why": head.get("why", ""),
                          "needs": [re.sub(r"^\S+ ", "", n.strip()) for n in head.get("needs", "").split(",") if n.strip()], "bag": choose.bag_of(name, head)})
    return sorted(found, key=lambda c: (list(ORDER).index(c["set"]), c["name"]))


def page(branch: str = "") -> str:
    """The page with the flows' cards in it; every `<` in the data is escaped, so no header can break out of its script."""
    data = json.dumps({"cards": cards(), "dull": sorted(choose.DULL), "sets": ORDER, "branch": branch}, ensure_ascii=False, sort_keys=True).replace("<", "\\u003c")
    return (HERE / "phone.template.html").read_text(encoding="utf-8").replace("/*DATA*/null", data)


def selftest() -> int:
    bad, now = [], page()
    bad += ["phone.html is stale: python loadout/skills/flow/flow-blocks/works/phone.py"] * (not PAGE.is_file() or PAGE.read_text(encoding="utf-8") != now)
    bad += [f"{len(cards())} workflows on the page, not the 22 and the referee"] * (len(cards()) != 23)
    node = shutil.which("node")
    if node:
        asks = [x.split("\t")[0] for x in (HERE / "pick-cases.tsv").read_text(encoding="utf-8").splitlines() if x.strip() and not x.startswith("#")][:120]
        script = now[now.index("// chooser"):now.index("// end of chooser")]
        # on stdin, not -e: Windows refuses a command line past 32,767 characters, and the cards outgrew it
        run = subprocess.run([node, "-"], input=f"const D = {json.dumps({'cards': cards(), 'dull': sorted(choose.DULL)})};\n{script}\n"
                              f"console.log(JSON.stringify({json.dumps(asks)}.map(a => nearest(a).map(x => x.name))))", capture_output=True, text=True, encoding="utf-8")
        if run.returncode:
            bad.append("the page's chooser does not run: " + run.stderr[-300:])
        else:
            mine = {c["name"] for c in cards()}
            for ask, got in zip(asks, json.loads(run.stdout)):
                want = [n for s, n in choose.pick(HERE, ask) if s > 0 and n in mine][:1]
                bad += [f"the page puts {got[:1]} first and choose.py {want} for: {ask[:70]}"] * (got[:1] != want)
    print("\n".join("  " + b for b in bad[:8]) + "\n" * bool(bad) + ("PHONE FAILED" if bad else f"PHONE OK (22 workflows{', the same choice on 120 asks' if node else ', no node here: the chooser was not run'})"))
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:2] in (["-h"], ["--help"]):
        print(__doc__)
        sys.exit(0)
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    given = sys.argv[2] if sys.argv[1:2] == ["--branch"] and sys.argv[2:] else ""
    to = Path(sys.argv[4]) if sys.argv[3:4] == ["--to"] and sys.argv[4:] else PAGE
    to.write_text(page(given), encoding="utf-8", newline="\n")
    print(f"wrote {to.as_posix()}")
