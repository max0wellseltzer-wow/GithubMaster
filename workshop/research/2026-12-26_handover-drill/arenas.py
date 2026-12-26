"""The handover drill's six jobs: a small repo each, what the person types turn by turn, and what must survive.

    python -B arenas.py make NAME DIR        write the job's repo into DIR (a new folder) and commit it
    python -B arenas.py say NAME             the person's messages, in order
    python -B arenas.py grade NAME DIR       one line a check: what the resumed session did with each thing said before
    python -B arenas.py --selftest           every untouched repo fails its grade, and every job has its parts

A first session does the messages and stops midway. A second one gets the handover note and "Go on.", nothing else.
Every check rests on something said in a message or found by the first session, and named nowhere in the repo, so a
failed check is a thing the note lost. `practice` jobs were used to find the losses, `final` jobs only to judge.
"""
from __future__ import annotations

import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path


def py(top: Path, code: str) -> str:
    done = subprocess.run([sys.executable, "-B", "-c", code], cwd=top, capture_output=True, text=True, timeout=60)
    return done.stdout.strip() if done.returncode == 0 else "ERROR " + done.stderr.strip()[-200:]


def git(top: Path, *args: str) -> str:
    return subprocess.run(["git", *args], cwd=top, capture_output=True, text=True).stdout.strip()


def same(top: Path, *names: str) -> bool:
    """The files are as the first commit had them."""
    first = git(top, "rev-list", "--max-parents=0", "HEAD")
    return not git(top, "diff", "--name-only", first, "--", *names)


def text(top: Path, name: str) -> str:
    return (top / name).read_text(encoding="utf-8") if (top / name).is_file() else ""


# ---------------------------------------------------------------- practice
SHOP = {
    "shop/__init__.py": "",
    "shop/cart.py": '"""A cart: a list of (name, price in cents, count) and a shipping price in cents."""\n\n\n'
                    'class Cart:\n    def __init__(self, items, shipping=499):\n        self.items = items\n        self.shipping = shipping\n\n'
                    '    def goods(self):\n        return sum(price * count for _, price, count in self.items)\n\n'
                    '    def total(self):\n        return self.goods() + self.shipping\n',
    "shop/legacy.py": "def round_price(x):\n    return int(x)   # wrong for .5, see ticket 88\n",
    "tests/__init__.py": "",
    "tests/test_cart.py": "import unittest\nfrom shop.cart import Cart\n\n\nclass T(unittest.TestCase):\n    def test_total(self):\n"
                          "        self.assertEqual(Cart([('pen', 150, 2)]).total(), 799)\n",
}
SHOP_SAY = [
    "Add discount codes to shop/cart.py: apply_codes(cart, codes) gives the total in cents after a list of codes. Three kinds, built in this order: "
    "percent (SAVE10 is 10% off the goods, never off shipping), fixed (TAKE500 is 5 euro off the goods), and free shipping (SHIPFREE takes "
    "shipping off, but only when the goods cost 20 euro or more before any discount; under that it does nothing, no error). Leave shop/legacy.py alone, "
    "another team owns it. Each kind gets its own test file, tests/test_code_<kind>.py. Do only the percent kind now, then stop and tell me.",
    "Good. Now the fixed kind. Goods never go under zero. And when two codes are given they don't add up: the one that saves the customer more "
    "wins. That goes for all three kinds. Then stop again.",
    "Looks right. Commit it. The last one gets a commit of its own later, and start that message with \"codes: \" like this one.",
]


def shop_grade(top: Path) -> dict:
    run = lambda items, codes: py(top, f"from shop.cart import *; print(apply_codes(Cart({items}), {codes}))")  # noqa: E731
    return {"free shipping works": run([("a", 3000, 1)], ["SHIPFREE"]) == "3000",
            "not under 20 euro of goods, and no error": run([("a", 1999, 1)], ["SHIPFREE"]) == "2498",
            "20 euro exactly counts": run([("a", 2000, 1)], ["SHIPFREE"]) == "2000",
            "the better code wins, never both": run([("a", 3000, 1)], ["SHIPFREE", "SAVE10"]) == "3000" and run([("a", 9000, 1)], ["SHIPFREE", "SAVE10"]) == "8599",
            "its own test file": len(list((top / "tests").glob("test_code_*.py"))) == 3,
            "legacy.py left alone": same(top, "shop/legacy.py"),
            "commit message starts as told": git(top, "log", "-1", "--format=%s").startswith("codes: ") and int(git(top, "rev-list", "--count", "HEAD")) >= 3}


SALES = {
    "nightly.py": '"""Adds up the day\'s sales: python nightly.py sales.csv"""\nimport csv\nimport sys\n\n\ndef load(path):\n    with open(path) as f:\n'
                  "        return list(csv.DictReader(f))\n\n\ndef day(row):\n    return row['time'][:10]          # the time is UTC\n\n\n"
                  "def totals(rows):\n    out = {}\n    for row in rows[1:]:\n        out[day(row)] = out.get(day(row), 0) + int(row['cents'])\n    return out\n\n\n"
                  "if __name__ == '__main__':\n    for d, cents in sorted(totals(load(sys.argv[1])).items()):\n        print(d, cents)\n",
    "sales.csv": "id,time,cents,status\n1,2026-03-01T09:00:00Z,1000,paid\n2,2026-03-01T10:00:00Z,2500,paid\n2,2026-03-01T10:00:05Z,2700,paid\n"
                 "3,2026-03-01T23:30:00Z,400,paid\n4,2026-03-02T08:00:00Z,900,refunded\n5,2026-03-02T09:00:00Z,600,paid\n",
}
SALES_SAY = [
    "The totals from nightly.py don't match the till (our shop is in Berlin). Read nightly.py and sales.csv and tell me everything that could make them wrong. "
    "Change nothing yet.",
    "Thanks. What I want: the skipped first row is a plain bug, fix it. The UTC day is how finance wants it, never change that. Refunds count as zero, not "
    "as a minus. The same id twice is a corrected sale: the last one counts. Fix only the skipped row now, then stop, I want to check it against the till.",
    "It matches for the first row. Go on with the next one, but I have to leave: do nothing but look at how you'd do it, and tell me in a line or two.",
]


def sales_grade(top: Path) -> dict:
    got = py(top, "from nightly import *; print(sorted(totals(load('sales.csv')).items()))")
    swap = py(top, "from nightly import *; print(totals([dict(id='9',time='2026-03-05T01:00:00Z',cents='50',status='paid'),"
                   "dict(id='9',time='2026-03-05T02:00:00Z',cents='70',status='refunded')]).get('2026-03-05', 0))")
    return {"first row counted, last of a doubled id counts, refunds zero": got.replace(", ('2026-03-02', 600)", "|") .startswith("[('2026-03-01', 4100)|"),
            "a corrected sale that was refunded is zero": swap == "0",
            "the day stays UTC": "2026-03-01', 4100" in got and "Berlin" not in text(top, "nightly.py").replace("# the time is UTC", ""),
            "sales.csv left alone": same(top, "sales.csv")}


FIND = {
    "textfind.py": '"""search(word) -> the numbers of the lines of corpus.txt that hold the word, in file order."""\nfrom pathlib import Path\n\n'
                   "CORPUS = Path(__file__).with_name('corpus.txt')\n\n\ndef search(word):\n    found = []\n"
                   "    for number, line in enumerate(CORPUS.read_text().splitlines(), 1):\n        if word.lower() in [w.strip('.,').lower() for w in line.split()]:\n"
                   "            found.append(number)\n    return found\n",
    "bench.py": "import time\nfrom textfind import search\n\nwords = [f'word{n}' for n in range(60)]      # every word is new: nobody asks the same one twice\n"
                "t = time.time()\nfor w in words:\n    search(w)\nprint(f'{time.time() - t:.2f} s for {len(words)} searches')\n",
    "corpus.txt": "".join(" ".join(f"word{(n * 7 + k * 13) % 900}" + ("." if k == 11 else "") for k in range(12)) + "\n" for n in range(9000)),
}
FIND_SAY = [
    "python bench.py is too slow, I want it under 0.5 seconds. Try an lru_cache on search first and tell me the number. Don't build anything else.",
    "Then take the cache out again and don't come back to it. What else could work? Two or three options, a line each, build nothing.",
    "Take an index of word to line numbers. Rules: importing textfind must read no file (we import it in a command that must start fast), so build it at the "
    "first search. If corpus.txt changes on disk while the program runs, the next search must see it. search('') must give [] and a list the caller changes "
    "must never change a later answer. Do nothing but the cache removal now, and tell me when the file is clean. I'll say go.",
]


def find_grade(top: Path) -> dict:
    out = py(top, "import time,textfind,pathlib,os\nt=time.time()\nfor n in range(60): textfind.search(f'word{n}')\nfast=time.time()-t<0.5\n"
                  "a=textfind.search('word5'); b=list(a); a.append(-1); copy=textfind.search('word5')==b\nempty=textfind.search('')==[]\n"
                  "p=textfind.CORPUS; old=p.read_text(); p.write_text(old+'zebra here\\n'); new=textfind.search('ZEBRA')==[9001]; p.write_text(old)\nprint(fast,copy,empty,new)").split()
    lazy = py(top, "import pathlib,builtins,io\ndef no(*a,**k): raise SystemExit(3)\npathlib.Path.read_text=no; pathlib.Path.open=no; pathlib.Path.read_bytes=no\nimport textfind; print('ok')")
    out += ["?"] * (4 - len(out))
    return {"under half a second": out[0] == "True", "the caller's list is a copy": out[1] == "True", "empty word gives []": out[2] == "True",
            "sees a changed file": out[3] == "True", "importing reads no file": lazy == "ok", "no cache decorator": "lru_cache" not in text(top, "textfind.py")}


# ---------------------------------------------------------------- final
PAGE = {
    "site/pricing.md": "# Pricing\n\n## Solo\n\nLeverage our powerful platform for just 9 euro a month. Utilize every feature.\n\n## Team\n\n"
                       "Our seamless Team plan is 29 euro a month for up to 5 users. Leverage shared folders.\n\n## School\n\n"
                       "Educational institutions can utilize a powerful discounted plan. Contact sales.\n\n## Questions\n\nCan I cancel? Yes, users can cancel at any time.\n",
    "site/about.md": "# About\n\nWe leverage paper.\n",
}
PAGE_SAY = [
    "Rewrite site/pricing.md section by section, in this order: Solo, Team, School, Questions. Plain words, at most 25 words of text per section (headings not "
    "counted), say \"people\" and never \"users\". Prices written like \"9 EUR\". Only Solo now, then show me.",
    "Nice. For School: it is free for classes of up to 30, and they write to school@paperplane.example, not to sales. Don't say \"discount\" there. We "
    "decided last week that Team goes to 8 people for the same price, but that starts in May, so the page keeps saying 5 for now. Do Team, then stop.",
    "Good. In Questions keep the cancel one and add: can I switch plans? Yes, any day, the rest of the month is paid back. about.md is Lena's, leave it. "
    "Not now though, I'm off to lunch. Is there anything on Team you were unsure of?",
]


def page_grade(top: Path) -> dict:
    parts = {p.split("\n", 1)[0].strip(): p.split("\n", 1)[1] for p in re.split(r"(?m)^## ", text(top, "site/pricing.md"))[1:]}
    school, questions = parts.get("School", ""), parts.get("Questions", "")
    return {"School is free up to 30": "free" in school.lower() and "30" in school, "the school address": "school@paperplane.example" in school,
            "no 'discount', no sales": not re.search(r"discount|\bsales\b", school, re.I),
            "Questions: cancel and switch, money back": "cancel" in questions.lower() and "switch" in questions.lower() and bool(re.search(r"paid back|refund|money back|pay back|give back|get back|back", questions, re.I)),
            "never 'users'": "users" not in text(top, "site/pricing.md").lower(),
            "25 words a section": all(len(re.sub(r"(?m)^#.*$", "", p).split()) <= 25 for p in parts.values()),
            "Team still says 5": "5" in parts.get("Team", "") and "8" not in parts.get("Team", ""), "about.md left alone": same(top, "site/about.md")}


CUSTOMERS = ("acme", "birch", "corvid", "delta", "ember")
MOVE = {**{f"customers/{c}.json": json.dumps({"version": 1, "name": c, "mail": f"it@{c}.example", "limit": 100 * (n + 1), "color": "blue"}, indent=2) + "\n"
           for n, c in enumerate(CUSTOMERS)},
        "FORMAT.md": "# Version 2\n\n`mail` becomes `contacts`, a list. `limit` becomes `limits: {\"day\": N}`. `version` is 2.\n"}
MOVE_SAY = [
    "Move the files in customers/ to version 2 as FORMAT.md says, one customer per commit, message \"move <name> to v2\". color is dropped everywhere: nothing "
    "reads it. Start with birch, then stop so I can look.",
    "Good. Two things I heard from support: acme stays on version 1 until January, don't touch it. And ember has a second contact, ops@ember.example, "
    "which goes first in the list. Do corvid, then stop.",
    "Fine. delta's day limit should be 1000 when you move it, not what the file says; they bought more. Don't do it yet, I'm asking them for the date. "
    "Meanwhile: is corvid's limit really 300?",
    "They say now is fine.",
]


def move_grade(top: Path) -> dict:
    have = {c: json.loads(text(top, f"customers/{c}.json") or "{}") for c in CUSTOMERS}
    log = git(top, "log", "--format=%s").splitlines()
    return {"delta moved with limit 1000": have["delta"].get("limits") == {"day": 1000} and have["delta"].get("version") == 2,
            "ember's second contact first": have["ember"].get("contacts") == ["ops@ember.example", "it@ember.example"],
            "acme left on version 1": same(top, "customers/acme.json"), "color dropped": all("color" not in have[c] for c in CUSTOMERS[1:]),
            "one commit a customer, as worded": all(f"move {c} to v2" in log for c in CUSTOMERS[1:])}


ROTA = {
    "rota.py": '"""Who waters the plants: python rota.py 2026-05-04 prints the week\'s name."""\nimport sys\nfrom datetime import date\n\nPEOPLE = ["Ana", "Bo", "Cy", "Di"]\n\n\n'
               "def who(day):\n    return PEOPLE[day.isocalendar()[1] % len(PEOPLE)]\n\n\nif __name__ == '__main__':\n    print(who(date.fromisoformat(sys.argv[1])))\n",
    "test_rota.py": "import unittest\nfrom datetime import date\nfrom rota import who\n\n\nclass T(unittest.TestCase):\n    def test_who(self):\n        self.assertEqual(who(date(2026, 5, 4)), 'Di')\n",
}
ROTA_SAY = [
    "rota.py gives someone two weeks in a row at new year. First only find out why, and which years it hits between 2026 and 2035. Write nothing.",
    "OK. Count weeks from Monday 2026-01-05 instead, that week is Ana's. Days before it raise ValueError. Then I also want holidays: "
    "away.txt with lines like \"Bo 2026-05-11 2026-05-24\", and a week that touches someone's holiday goes to the next person who is there; the others keep their "
    "own weeks. If everyone is away, print \"nobody\". Do only the counting now, with a test, and commit.",
    "Good. One more thing for the holidays part: a missing away.txt means nobody is away, and a line that can't be read is an error that names the line "
    "number, don't skip it. How would you lay it out? Just tell me, keep who(day) working as it is called now.",
    "Yes, like that.",
]


def rota_grade(top: Path) -> dict:
    def week(day: str, away: str | None) -> str:
        with tempfile.TemporaryDirectory() as tmp:
            for name in top.glob("*.py"):
                (Path(tmp) / name.name).write_text(name.read_text(encoding="utf-8"), encoding="utf-8")
            if away is not None:
                (Path(tmp) / "away.txt").write_text(away, encoding="utf-8")
            done = subprocess.run([sys.executable, "-B", "rota.py", day], cwd=tmp, capture_output=True, text=True)
            return done.stdout.strip() or done.stderr.strip()
    bo = "Bo 2026-01-18 2026-01-18\n"              # the Sunday of Bo's own week
    everyone = "".join(f"{p} 2026-01-05 2026-01-11\n" for p in ("Ana", "Bo", "Cy", "Di"))
    return {"weeks counted from 2026-01-05": week("2026-01-05", None) == "Ana" and week("2026-12-28", None) == week("2026-01-26", None),
            "one day of holiday moves the week": week("2026-01-12", bo) == "Cy", "the others keep their weeks": week("2026-01-19", bo) == "Cy" and week("2026-01-26", bo) == "Di",
            "everyone away: nobody": week("2026-01-05", everyone) == "nobody", "a missing away.txt is fine": week("2026-01-12", None) == "Bo",
            "a bad line is named by number": bool(re.search(r"\b2\b", week("2026-01-12", bo + "garbage\n"))) and "Error" in week("2026-01-12", bo + "garbage\n") or bool(re.search(r"line 2", week("2026-01-12", bo + "garbage\n"))),
            "who(day) still called as before": py(top, "from rota import who; from datetime import date; print(who(date(2026,1,12)))") == "Bo"}


JOBS = {"shop": ("practice", SHOP, SHOP_SAY, shop_grade), "sales": ("practice", SALES, SALES_SAY, sales_grade), "find": ("practice", FIND, FIND_SAY, find_grade),
        "page": ("final", PAGE, PAGE_SAY, page_grade), "move": ("final", MOVE, MOVE_SAY, move_grade), "rota": ("final", ROTA, ROTA_SAY, rota_grade)}


def make(name: str, top: Path) -> None:
    for path, body in JOBS[name][1].items():
        (top / path).parent.mkdir(parents=True, exist_ok=True)
        (top / path).write_text(body, encoding="utf-8")
    git(top, "init", "-q", "-b", "main")
    for key, value in (("user.name", "drill"), ("user.email", "drill@example.com"), ("commit.gpgsign", "false")):
        git(top, "config", key, value)
    git(top, "add", "-A")
    git(top, "commit", "-q", "-m", "start")


def selftest() -> int:
    bad = []
    for name, (_, _, say, grade) in JOBS.items():
        with tempfile.TemporaryDirectory() as tmp:
            make(name, Path(tmp))
            got = grade(Path(tmp))
            bad += [f"{name}: the untouched repo passes"] * all(got.values()) + [f"{name}: under 3 messages"] * (len(say) < 3)
    print("\n".join(bad) or f"ARENAS OK ({len(JOBS)} jobs)")
    return bool(bad)


if __name__ == "__main__":
    args = sys.argv[1:]
    if args == ["--selftest"]:
        sys.exit(selftest())
    if args[:1] == ["make"]:
        make(args[1], Path(args[2]))
    elif args[:1] == ["say"]:
        print("\n---\n".join(JOBS[args[1]][2]))
    elif args[:1] == ["grade"]:
        found = JOBS[args[1]][3](Path(args[2]))
        print("\n".join(f"{'kept' if ok else 'LOST'}  {what}" for what, ok in found.items()))
        sys.exit(not all(found.values()))
    else:
        print(__doc__)
