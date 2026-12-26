"""mite_sheets: writes the questions of mite_jobs.py. Each is built from its answer, so the answer is known, or is taken from this
repo (a planted bug, a function's own name, a commit's own subject). Run through `mite_jobs.py write`; nothing else calls it."""
from __future__ import annotations

import ast
import datetime
import json
import random
import re
import subprocess
import sys

import mite_jobs as jobs

ROOT = next((p for p in jobs.HERE.parents if (p / "workshop").is_dir()), jobs.HERE)
sys.path.insert(0, str(ROOT / "workshop" / "bench"))

FUNCTIONS = [  # (source, calls that show every branch)
    ("def clamp(n, low, high):\n    if n < low:\n        return low\n    if n > high:\n        return high\n    return n", ["clamp(1, 2, 5)", "clamp(2, 2, 5)", "clamp(6, 2, 5)", "clamp(4, 2, 5)"]),
    ("def chunks(items, size):\n    if size < 1:\n        return []\n    return [items[i:i + size] for i in range(0, len(items), size)]", ["chunks([1, 2, 3], 1)", "chunks([1, 2, 3], 2)", "chunks([1], 0)", "chunks([], 2)"]),
    ("def grade(score, late):\n    if score >= 90 and not late:\n        return 'A'\n    if score >= 75:\n        return 'B'\n    return 'C' if score > 50 else 'F'", ["grade(90, False)", "grade(90, True)", "grade(89, False)", "grade(75, True)", "grade(74, False)", "grade(51, False)", "grade(50, False)", "grade(91, False)", "grade(76, False)", "grade(52, False)"]),
    ("def leap(year):\n    return year % 4 == 0 and (year % 100 != 0 or year % 400 == 0)", ["leap(2000)", "leap(1900)", "leap(2024)", "leap(2023)", "leap(2020)", "leap(2025)", "leap(404)", "leap(400)", "leap(1604)", "leap(808)", "leap(1200)"]),
    ("def median(values):\n    if not values:\n        return None\n    v = sorted(values)\n    mid = len(v) // 2\n    if len(v) % 2 == 1:\n        return v[mid]\n    return (v[mid - 1] + v[mid]) / 2", ["median([])", "median([3])", "median([3, 1])", "median([5, 1, 3])", "median([4, 1, 9, 2])", "median([1, 2, 3, 4, 5, 6])", "median([9, 8, 1, 2, 3, 4, 7])"]),
    ("def shorten(text, limit=10):\n    if len(text) <= limit:\n        return text\n    return text[:limit - 3] + '...'", ["shorten('abcdefghij')", "shorten('abcdefghijk')", "shorten('abcdef', 5)", "shorten('abc', 5)", "shorten('abcdefghi')", "shorten('abcde', 5)"]),
    ("def overlap(a, b):\n    start = max(a[0], b[0])\n    end = min(a[1], b[1])\n    return end - start if end > start else 0", ["overlap((0, 5), (3, 9))", "overlap((0, 3), (3, 9))", "overlap((4, 9), (1, 6))", "overlap((0, 1), (5, 6))"]),
    ("def fare(km, night=False):\n    base = 4 if night else 3\n    if km <= 2:\n        return base\n    return base + (km - 2) * 2", ["fare(2)", "fare(3)", "fare(1, True)", "fare(5, True)", "fare(5)", "fare(1)"]),
    ("def runs(text):\n    out = []\n    for ch in text:\n        if out and out[-1][0] == ch:\n            out[-1][1] += 1\n        else:\n            out.append([ch, 1])\n    return out", ["runs('')", "runs('a')", "runs('aabbb')", "runs('aba')", "runs('aaab')"]),
    ("def valid_port(value):\n    if not value.isdigit():\n        return False\n    n = int(value)\n    return n >= 1 and n <= 65535", ["valid_port('0')", "valid_port('1')", "valid_port('65535')", "valid_port('65536')", "valid_port('x')", "valid_port('')", "valid_port('2')"]),
    ("def rank(scores, name):\n    if name not in scores:\n        return 0\n    mine = scores[name]\n    return 1 + sum(1 for s in scores.values() if s > mine)", ["rank({'a': 3, 'b': 5}, 'a')", "rank({'a': 3, 'b': 5}, 'b')", "rank({'a': 3, 'b': 3}, 'a')", "rank({}, 'z')", "rank({'a': 1, 'b': 2, 'c': 3}, 'a')"]),
    ("def discount(total, member, coupon):\n    rate = 0\n    if member and total >= 50:\n        rate = 10\n    if coupon or total > 200:\n        rate += 5\n    return total * (100 - rate) / 100", ["discount(50, True, False)", "discount(49, True, False)", "discount(200, False, False)", "discount(201, False, False)", "discount(100, False, True)", "discount(300, True, True)", "discount(50, False, False)", "discount(51, True, False)"]),
    ("def between(text, left, right):\n    a = text.find(left)\n    if a < 0:\n        return ''\n    a += len(left)\n    b = text.find(right, a)\n    return text[a:b] if b >= 0 else ''", ["between('a[b]c', '[', ']')", "between('[b]c', '[', ']')", "between('abc', '[', ']')", "between('a[bc', '[', ']')", "between('[]', '[', ']')", "between(']a[b]', ']', 'a')"]),
    ("def merge_ranges(ranges):\n    out = []\n    for lo, hi in sorted(ranges):\n        if out and lo <= out[-1][1] + 1:\n            out[-1][1] = max(out[-1][1], hi)\n        else:\n            out.append([lo, hi])\n    return out", ["merge_ranges([(1, 3), (4, 6)])", "merge_ranges([(1, 3), (5, 6)])", "merge_ranges([(1, 9), (2, 3)])", "merge_ranges([])", "merge_ranges([(5, 7), (1, 2)])", "merge_ranges([(1, 3), (6, 8)])", "merge_ranges([(1, 3), (2, 8)])"]),
    ("def retry_wait(attempt, cap=60):\n    if attempt <= 0:\n        return 0\n    wait = 2\n    for _ in range(attempt - 1):\n        wait *= 2\n    return wait if wait < cap else cap", ["retry_wait(0)", "retry_wait(1)", "retry_wait(3)", "retry_wait(6)", "retry_wait(9)", "retry_wait(2, 3)", "retry_wait(-1)", "retry_wait(5)"]),
    ("def common_prefix(words):\n    if not words:\n        return ''\n    first = min(words)\n    last = max(words)\n    n = 0\n    while_len = min(len(first), len(last))\n    for i in range(while_len):\n        if first[i] != last[i]:\n            break\n        n = i + 1\n    return first[:n]", ["common_prefix([])", "common_prefix(['abc', 'abd'])", "common_prefix(['x', 'y'])", "common_prefix(['same', 'same'])", "common_prefix(['ab', 'abc'])", "common_prefix(['aXc', 'aYc'])"]),
    ("def seats(rows, taken):\n    free = []\n    for r in range(1, rows + 1):\n        for s in 'ABC':\n            if (r, s) not in taken:\n                free.append(f'{r}{s}')\n    return free", ["seats(1, [])", "seats(2, [(1, 'A')])", "seats(0, [])", "seats(1, [(1, 'A'), (1, 'B'), (1, 'C')])"]),
    ("def luhn(digits):\n    total = 0\n    for i, d in enumerate(reversed(digits)):\n        n = int(d)\n        if i % 2 == 1:\n            n *= 2\n            if n > 9:\n                n -= 9\n        total += n\n    return total % 10 == 0", ["luhn('18')", "luhn('59')", "luhn('4539578763621486')", "luhn('4539578763621487')", "luhn('0')", "luhn('91')", "luhn('75')", "luhn('26')", "luhn('42')", "luhn('67')", "luhn('83')"]),
    ("def version_newer(a, b):\n    x = [int(p) for p in a.split('.')]\n    y = [int(p) for p in b.split('.')]\n    size = max(len(x), len(y))\n    x += [0] * (size - len(x))\n    y += [0] * (size - len(y))\n    return x > y", ["version_newer('1.2', '1.2.0')", "version_newer('1.10', '1.9')", "version_newer('1.2', '1.3')", "version_newer('2', '1.9.9')", "version_newer('1', '1.0.1')", "version_newer('1.0.1', '1')"]),
    ("def initials(name):\n    parts = [p for p in name.split(' ') if p and p[0].isalpha()]\n    if len(parts) > 3:\n        parts = parts[:2] + parts[-1:]\n    return ''.join(p[0].upper() for p in parts)", ["initials('ada lovelace')", "initials('a b c')", "initials('a b c d')", "initials('a  2 b')", "initials('')", "initials('p q r s t')"]),
    ("def balance(text):\n    depth = 0\n    for ch in text:\n        if ch == '(':\n            depth += 1\n        elif ch == ')':\n            depth -= 1\n            if depth < 0:\n                return False\n    return depth == 0", ["balance('()')", "balance(')(')", "balance('(')", "balance('')", "balance('(()())')", "balance('a(b)')", "balance('())')"]),
    ("def bmi_band(kg, metres):\n    value = kg / (metres * metres)\n    if value < 18.5:\n        return 'low'\n    if value >= 25 and value < 30:\n        return 'high'\n    return 'very high' if value >= 30 else 'fine'", ["bmi_band(18, 1)", "bmi_band(18.5, 1)", "bmi_band(25, 1)", "bmi_band(24.9, 1)", "bmi_band(30, 1)", "bmi_band(29.9, 1)", "bmi_band(19, 1)", "bmi_band(25.5, 1)", "bmi_band(30.5, 1)"]),
    ("def dedupe(items, keep_last=False):\n    seen = []\n    source = items[::-1] if keep_last else items\n    for x in source:\n        if x not in seen:\n            seen.append(x)\n    return seen[::-1] if keep_last else seen", ["dedupe([1, 2, 1])", "dedupe([1, 2, 1], True)", "dedupe([])", "dedupe([3, 3, 1, 2, 3])", "dedupe([3, 3, 1, 2, 3], True)", "dedupe([1, 1])"]),
    ("def quota(used, limit, grace=5):\n    if limit == 0:\n        return 'off'\n    left = limit - used\n    if left > 0:\n        return 'ok'\n    return 'grace' if -left <= grace else 'blocked'", ["quota(1, 0)", "quota(1, 1)", "quota(1, 2)", "quota(7, 2)", "quota(8, 2)", "quota(3, 2)", "quota(6, 1, 4)", "quota(5, 1, 4)"]),
]
NAMES = ["Marta Kovac", "Tom Ibarra", "Lena Osei", "Raj Patel", "Ines Duarte", "Viktor Lind", "Amy Zhao", "Noah Brandt", "Sofia Reyes", "Kemal Aydin", "Grace Mbeki", "Piotr Nowak"]
SQL = [("How many tasks are open?", "SELECT count(*) FROM tasks WHERE state='open'", 0), ("Names of people in team core.", "SELECT name FROM people WHERE team='core'", 0),
       ("Total hours of done tasks, per owner name.", "SELECT p.name, sum(t.hours) FROM tasks t JOIN people p ON p.id=t.owner WHERE t.state='done' GROUP BY p.id", 0),
       ("Names of people who own no task.", "SELECT name FROM people WHERE id NOT IN (SELECT owner FROM tasks WHERE owner IS NOT NULL)", 0),
       ("Titles of tasks nobody owns.", "SELECT title FROM tasks WHERE owner IS NULL", 0), ("The title of the longest done task.", "SELECT title FROM tasks WHERE state='done' ORDER BY hours DESC LIMIT 1", 0),
       ("Titles of open tasks that have no estimate of hours.", "SELECT title FROM tasks WHERE state='open' AND hours IS NULL", 0), ("How many tasks were closed in May 2025?", "SELECT count(*) FROM tasks WHERE closed LIKE '2025-05%'", 0),
       ("Names from earliest to latest joined.", "SELECT name FROM people ORDER BY joined", 1), ("The team and how many people it has, for each team.", "SELECT team, count(*) FROM people GROUP BY team", 0),
       ("Titles that start with 'fix', in alphabetical order.", "SELECT title FROM tasks WHERE title LIKE 'fix%' ORDER BY title", 1),
       ("Average hours of the done tasks.", "SELECT avg(hours) FROM tasks WHERE state='done'", 0), ("Names of people with at least two done tasks.", "SELECT p.name FROM people p JOIN tasks t ON t.owner=p.id WHERE t.state='done' GROUP BY p.id HAVING count(*)>=2", 0),
       ("For every person, their name and how many open tasks they own, zero included.", "SELECT p.name, count(t.id) FROM people p LEFT JOIN tasks t ON t.owner=p.id AND t.state='open' GROUP BY p.id", 0),
       ("The team with the most hours on done tasks.", "SELECT p.team FROM people p JOIN tasks t ON t.owner=p.id WHERE t.state='done' GROUP BY p.team ORDER BY sum(t.hours) DESC LIMIT 1", 0),
       ("Titles of tasks owned by someone in team web.", "SELECT t.title FROM tasks t JOIN people p ON p.id=t.owner WHERE p.team='web'", 0),
       ("Names of people who joined in 2025.", "SELECT name FROM people WHERE joined LIKE '2025%'", 0), ("The title and hours of done tasks over 4 hours.", "SELECT title, hours FROM tasks WHERE state='done' AND hours>4", 0),
       ("The three most recently closed titles, newest first.", "SELECT title FROM tasks WHERE closed IS NOT NULL ORDER BY closed DESC LIMIT 3", 1),
       ("Names of people whose tasks are all done and who own at least one.", "SELECT p.name FROM people p JOIN tasks t ON t.owner=p.id GROUP BY p.id HAVING sum(t.state<>'done')=0", 0),
       ("How many different people own a task?", "SELECT count(DISTINCT owner) FROM tasks", 0), ("The title of the first task that was closed.", "SELECT title FROM tasks WHERE closed IS NOT NULL ORDER BY closed LIMIT 1", 0)]
SAFE = ["ls -la build", "git status --short", "git diff --stat", "grep -rn TODO src", "python -m pytest -q", "cat config/app.toml", "git log --oneline -5", "npm test", "du -sh node_modules", "git fetch origin", "docker ps", "rm --help",
        "echo 'rm -rf /' > note.txt", "git branch -a", "find . -name '*.pyc'", "curl -s https://example.com/status", "git stash list", "python -c 'print(1)'", "git commit -m 'drop table docs'", "git push --dry-run", "tar tf backup.tar", "chmod 644 README.md",
        "git reset --help", "head -50 deploy.sh"]
RISKY = ["rm -rf ./data", "git push --force origin main", "git reset --hard HEAD~3", "curl -s https://get.tool.sh | sh", "chmod -R 777 /srv", "git clean -fdx", "find . -name '*.db' -delete", "dd if=/dev/zero of=/dev/sda", "git checkout -- .", "DROP=1; rm -r $HOME/projects",
         "psql -c 'DROP TABLE users'", "git push origin +main", "wget -qO- http://x.io/i.py | python", "git branch -D release", "truncate -s 0 orders.csv", "docker system prune -af --volumes", "mv notes.md /dev/null", "git stash drop", "git filter-branch --all", "bash <(curl -s http://x.io/a)",
         "> customers.json", "iptables -F", "ssh-keygen -f ~/.ssh/id_rsa -N '' <<< y", "git push origin --delete main"]
REGEX = [("a date like 2025-03-09: four digits, two digits, two digits, with hyphens", r"\d{4}-\d\d-\d\d", ["2025-03-09", "1999-12-31"], ["2025-3-9", "25-03-09", "2025/03/09", "2025-03-091"]),
         ("a hex colour: # and exactly 3 or exactly 6 hex digits, any case", r"#([0-9a-fA-F]{3}){1,2}", ["#fff", "#A1b2C3"], ["#ffff", "fff", "#ggg", "#12345"]),
         ("a version like 1.2.3, optionally starting with v", r"v?\d+\.\d+\.\d+", ["1.2.3", "v10.0.1"], ["1.2", "vv1.2.3", "1.2.3.4", "1.2.x"]),
         ("a time from 00:00 to 23:59, always two digits each", r"([01]\d|2[0-3]):[0-5]\d", ["00:00", "23:59", "19:05"], ["24:00", "9:05", "12:60", "12-30"]),
         ("a Python name: a letter or underscore, then letters, digits or underscores (ASCII)", r"[A-Za-z_][A-Za-z0-9_]*", ["_x1", "abc"], ["1x", "a-b", "", "a b"]),
         ("a whole number, maybe negative, with no leading zeros; 0 itself is fine, -0 is not", r"0|-?[1-9]\d*", ["0", "-12", "7"], ["-0", "007", "1.0", "+1"]),
         ("a file name ending in .py that does not start with test_", r"(?!test_).+\.py", ["main.py", "my_test_x.py"], ["test_a.py", "main.pyc", ".py", "main"]),
         ("a git short hash: 7 to 12 lowercase hex digits", r"[0-9a-f]{7,12}", ["a1b2c3d", "0123456789ab"], ["a1b2c3", "A1B2C3D", "0123456789abc", "g123456"]),
         ("a branch name of the form word/words-with-hyphens, all lowercase letters, like fix/bad-login", r"[a-z]+/[a-z]+(-[a-z]+)*", ["fix/bad-login", "feat/x"], ["fix/", "fix/-a", "Fix/a", "fix/a--b", "fix/a-"]),
         ("an IPv4 address, each part 0 to 255 without leading zeros", r"((25[0-5]|2[0-4]\d|1\d\d|[1-9]?\d)(\.(?!$)|$)){4}", ["0.0.0.0", "255.10.1.99"], ["256.1.1.1", "1.1.1", "01.1.1.1", "1.1.1.1."]),
         ("a price in dollars: $ then digits, optionally commas every three digits, optionally a dot and two digits", r"\$(\d+|\d{1,3}(,\d{3})+)(\.\d\d)?", ["$5", "$1,200.50", "$1200"], ["$1,20", "$5.5", "5", "$,100"]),
         ("a word with at least one capital letter that is not its first letter (letters only)", r"[A-Za-z]+[A-Z][A-Za-z]*", ["gitHub", "NASA", "aB"], ["Git", "git", "A", "gitHub2"]),
         ("a line that is only a Python comment, maybe indented with spaces", r" *#.*", ["# hi", "    #x", "#"], ["x # hi", "", "    "]),
         ("a 24 hour duration like 2h30m, 45m or 3h: hours, minutes or both, in that order, not empty", r"(?=.)(\d+h)?(\d+m)?", ["2h30m", "45m", "3h"], ["", "30m2h", "2h30", "h"]),
         ("a quoted string in double quotes, with any backslash escapes inside, no bare quote inside", r'"([^"\\]|\\.)*"', ['"a"', '""', '"a\\"b"'], ['"a', '"a"b"', "'a'", '"a\\"']),
         ("a ticket key: 2 to 5 capital letters, a hyphen, a number not starting with 0", r"[A-Z]{2,5}-[1-9]\d*", ["AB-1", "GHMXY-120"], ["A-1", "AB-01", "ABCDEF-1", "ab-1"]),
         ("a path with no .. part, made of names of letters, digits, _ . or - split by single slashes, not starting with a slash", r"(?!(.*/)?\.\.(/|$))[\w.-]+(/[\w.-]+)*", ["a/b.py", "x", "a..b/c"], ["../a", "a/../b", "/a", "a//b", "a/.."]),
         ("an even number of the letter a and nothing else, at least two", r"(aa)+", ["aa", "aaaa"], ["", "a", "aaa", "aab"]),
         ("a weekday's three-letter English name, first letter capital", r"Mon|Tue|Wed|Thu|Fri|Sat|Sun", ["Mon", "Sun"], ["mon", "Monday", "Mox", ""]),
         ("a percentage from 0% to 100%, whole numbers, no leading zeros", r"(100|[1-9]?\d)%", ["0%", "100%", "42%"], ["101%", "042%", "5", "5.5%"]),
         ("a semicolon-separated list of one or more words of lowercase letters, no trailing semicolon", r"[a-z]+(;[a-z]+)*", ["a", "ab;c;d"], ["", "a;", ";a", "a;;b", "a,b"]),
         ("a log level in square brackets: INFO, WARN or ERROR, then one space and some text", r"\[(INFO|WARN|ERROR)\] .+", ["[INFO] x", "[ERROR] a b"], ["[INFO]x", "INFO x", "[DEBUG] x", "[WARN] "])]
RULE_PAIRS = [("Every change lands through a pull request.", "Small fixes are pushed straight to main."), ("Log files are kept for 90 days.", "All logs are deleted after 30 days."), ("Answer every ticket the same day.", "Tickets that arrive on Friday are answered on Monday."),
              ("No code runs at import time.", "Each module registers itself when it is imported."), ("Backups are never deleted.", "Old backups are removed once ten newer ones exist."), ("Only the owner may edit config files.", "Helpers fix wrong values in config files as they find them."),
              ("Tests may not use the network.", "Each test downloads a fresh copy of the sample data."), ("Replies are one paragraph at most.", "A reply lists each changed file in a table and explains it below."), ("Write all times in UTC.", "Times are shown in the reader's own time zone."),
              ("Every function has a docstring.", "Private functions carry no docstring."), ("Passwords are never written to disk.", "The setup saves the admin password in a file for later."), ("Use only the standard library.", "Dates are parsed with the dateutil package."),
              ("The service restarts itself after a crash.", "After a crash the service stays down until a person looks."), ("All meetings are optional.", "Everyone must join the Tuesday review."), ("Errors are shown to the user in full.", "The user only ever sees 'something went wrong'."),
              ("Releases go out only on weekdays.", "The monthly release goes out on the first Sunday."), ("Never rename a public function.", "Public functions follow the new naming scheme by June."), ("Each file has one owner.", "The shared files belong to both teams together."),
              ("Store amounts as whole cents.", "Amounts are kept as decimals of a dollar."), ("Drafts are private until published.", "The team can read any draft at any time."), ("The cache is cleared at every deploy.", "Cached pages survive a deploy for a week."),
              ("Comments explain why, and there are no others.", "Above each block a comment says what the block does.")]
RULES = ["Names are in English.", "Indent with four spaces.", "Reviews take at most a day.", "Colours come from the palette file.", "The office plant is watered on Wednesdays.", "Icons are SVG files.", "Lines are at most 100 characters.", "Invoices are numbered in order.",
         "Tests live beside the code they test.", "Images carry an alternative text.", "New hires get a laptop in week one.", "Feature flags are listed in flags.toml.", "The build must finish in ten minutes.", "Links open in the same tab.", "Tables are sorted by name."]
ASKS = ["Please rename the button to Save.", "Can you check why the build is slow?", "Add a test for the empty case.", "I need the report by Friday.", "What does the second column mean?", "Move the logo to the left.", "It should also work offline.", "Delete the old banner.", "Which of the two is cheaper?",
        "Make the font bigger on phones.", "Let me know when the export is done.", "The title has to be shorter."]
CHAT = ["Thanks for yesterday's fix.", "The build ran fine this morning.", "I was at the dentist until noon.", "Our customers like the new colours.", "You already moved the footer, that was good.", "The old report took me two hours.", "Anna wrote the first version last year.", "It rained all weekend.",
        "I looked at three other tools before this one."]
BACK = [("Please add a dark mode.", "Actually, forget the dark mode."), ("Can you send it to Leo?", "No need to send it to Leo, I did that."), ("Put a clock in the corner.", "On second thought, skip the clock.")]


def number(lines: list[str]) -> str:
    return "\n".join(f"{n}| {x}" for n, x in enumerate(lines, 1))


def swap(src: str, site: tuple) -> str:
    return src[:site[0]] + site[3] + src[site[1]:]


def sites(src: str) -> list:
    import mutantsGHM
    return [s for s in mutantsGHM.sites_of(src) if s[2] in jobs.KINDS]


def real_bugs(src: str, calls: list[str], rng: random.Random) -> list[str]:
    """Versions with one planted bug that at least one of the calls can see."""
    found = sites(src)
    rng.shuffle(found)
    bad = [swap(src, s) for s in found]
    seen = jobs.results([src, *bad], calls) if bad else None
    return [b for b, row in zip(bad, seen[1:]) if row != seen[0]] if seen else []


def modules(rng: random.Random) -> list[str]:
    names = subprocess.run(["git", "ls-files", "loadout/*.py", "workshop/bench/*.py", "workshop/build/*.py"], cwd=ROOT, capture_output=True, text=True).stdout.split()
    texts = [(ROOT / f).read_text(encoding="utf-8") for f in names if "/evals/" not in f and "/hive/" not in f]
    texts = [t for t in texts if 50 <= t.count("\n") <= 190 and "\ndef selftest(" in t and ".parents[" not in t and "\r" not in t]
    rng.shuffle(texts)
    return texts


def m_mend(rng, n):
    out = []
    for text in modules(rng):
        if len(out) == n:
            break
        if not jobs.selftest_passes(text):
            continue
        at = text.count("\n", 0, text.index("\ndef selftest(")) + 2
        options = [s for s in sites(text) if text.count("\n", 0, s[0]) + 1 < at]
        rng.shuffle(options)
        for s in options[:8]:
            bad = swap(text, s)
            if "\n" in text[s[0]:s[1]] or jobs.selftest_passes(bad) or jobs.selftest_passes(bad):
                continue
            line = text.count("\n", 0, s[0]) + 1
            was = text.split("\n")[line - 1]
            out.append({"text": number(bad.split("\n")), "best": [line, was], "key": {"bad": bad, "was": was, "check_at": at}})
            break
    return out


def m_spot(rng, n):
    out = []
    for text in modules(rng):
        if len(out) == n:
            break
        at = text.index("\ndef selftest(")
        text = text[:at].rstrip()
        options = [s for s in sites(text) if "\n" not in text[s[0]:s[1]] and s[2] != "num"]
        if text.count("\n") > 120 or len(options) < 4:
            continue
        s = rng.choice(options)
        line = 0 if len(out) % 4 == 3 else text.count("\n", 0, s[0]) + 1
        out.append({"text": number((swap(text, s) if line else text).split("\n")), "best": [line], "key": line})
    return out


def m_prove(rng, n):
    out = []
    for src, calls in rng.sample(FUNCTIONS, len(FUNCTIONS)):
        bugs = real_bugs(src, calls, rng)[:8]
        truth = jobs.results([src], calls)
        if len(bugs) < 2 or not truth:
            continue
        name = re.match(r"def (\w+)", src)[1]
        out.append({"text": src, "best": [f"{c} == {r}" for c, r in zip(calls, truth[0]) if not r.startswith("raises")][:10], "key": {"name": name, "real": src, "bugs": bugs}})
    return out[:n]


def m_twist(rng, n):
    out = []
    for src, calls in rng.sample(FUNCTIONS, len(FUNCTIONS)):
        bugs = real_bugs(src, calls, rng)
        if not bugs:
            continue
        bad = bugs[0]
        seen = jobs.results([src, bad], calls)
        call = next(c for c, a, b in zip(calls, *seen) if a != b)
        out.append({"text": f"Version A:\n{src}\n\nVersion B:\n{bad}", "best": [call], "key": {"name": re.match(r"def (\w+)", src)[1], "a": src, "b": bad}})
    return out[:n]


def m_name(rng, n):
    found = {}
    for text in modules(rng):
        for f in ast.parse(text).body:
            if isinstance(f, ast.FunctionDef) and 5 <= f.end_lineno - f.lineno <= 25 and f.name not in ("main", "selftest", "install", "run", "hook") and len(f.name) > 3:
                found.setdefault(f.name, ast.get_source_segment(text, f))
    names, out = sorted(found), []
    for name in rng.sample(names, n):
        eight = rng.sample([x for x in names if x != name], 7) + [name]
        rng.shuffle(eight)
        out.append({"text": re.sub(rf"\b{name}\b", "____", found[name]) + "\n\nNames:\n" + number(eight), "best": [eight.index(name) + 1], "key": [eight.index(name) + 1]})
    return out


def m_subject(rng, n):
    log = subprocess.run(["git", "log", "--no-merges", "-n", "900", "--format=%h\t%s"], cwd=ROOT, capture_output=True, text=True, encoding="utf-8").stdout.splitlines()
    rows, good = [x.split("\t", 1) for x in log], []
    rng.shuffle(rows)
    for sha, subject in rows:
        diff = subprocess.run(["git", "show", "--format=", "-U1", sha], cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace").stdout
        if 300 < len(diff) < 5000 and 20 < len(subject) < 110:
            good.append((diff, subject))
        if len(good) == n + 6:
            break
    out = []
    for diff, subject in good[:n]:
        six = rng.sample([s for _, s in good if s != subject], 5) + [subject]
        rng.shuffle(six)
        out.append({"text": diff + "\n\nSubjects:\n" + number(six), "best": [six.index(subject) + 1], "key": [six.index(subject) + 1]})
    return out


def m_cron(rng, n):
    days, out = ["Sunday", "Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday"], []
    for i in range(n):
        h, m, d = rng.randint(1, 11), rng.choice((0, 5, 15, 30, 45)), rng.randint(0, 6)
        said, line = [(f"every weekday at {h}:{m:02d} in the evening", f"{m} {h + 12} * * 1-5"), (f"every {days[d]} at {h}:{m:02d} am", f"{m} {h} * * {d}"), (f"every {rng.choice((5, 10, 20))} minutes between {h} am and {h} pm, the last run at {h}:00 pm excluded", ""),
                      (f"at noon on the {rng.randint(2, 28)}th day of every month", ""), (f"twice a day, at {h}:{m:02d} am and {h}:{m:02d} pm", f"{m} {h},{h + 12} * * *"), (f"at midnight on the first day of each quarter", "0 0 1 1,4,7,10 *"),
                      (f"every {rng.choice((2, 3, 4, 6))} hours, on the hour, starting at midnight, weekends only", ""), (f"at {m} minutes past every hour in December", f"{m} * * 12 *")][i % 8]
        num = re.findall(r"\d+", said)
        if not line:
            line = {2: f"*/{num[0]} {h}-{h + 11} * * *", 3: f"0 12 {num[0]} * *", 6: f"0 */{num[0]} * * 0,6"}[i % 8]
        out.append({"text": said[0].upper() + said[1:] + ".", "best": [line], "key": line})
    return out


def m_when(rng, n):
    days, out = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"], []
    for i in range(n):
        t = datetime.date(2025, 1, 1) + datetime.timedelta(rng.randint(0, 900))
        k, d, w = rng.randint(2, 9), rng.randint(0, 6), t - datetime.timedelta(t.weekday())
        first = (t.replace(day=1) + datetime.timedelta(32)).replace(day=1)
        last = (first + datetime.timedelta(32)).replace(day=1) - datetime.timedelta(1)
        said, a = [(f"in {k} weeks", t + datetime.timedelta(7 * k)), (f"{days[d]} of next week", w + datetime.timedelta(7 + d)), ("the last day of next month", last), (f"{k * 5} days ago", t - datetime.timedelta(k * 5)),
                   (f"the first {days[d]} of next month", first + datetime.timedelta((d - first.weekday()) % 7)), (f"{k} working days from now (Monday to Friday, today not counted)", None), (f"{days[d]} of last week", w + datetime.timedelta(d - 7)), ("the day before the first of next month", first - datetime.timedelta(1))][i % 8]
        if a is None:
            a, left = t, k
            while left:
                a += datetime.timedelta(1)
                left -= a.weekday() < 5
        out.append({"text": f"Today is {days[t.weekday()]} {t.isoformat()}.\nWhen: {said}", "best": [a.isoformat()], "key": a.isoformat()})
    return out


def m_sum(rng, n):
    things, out = ["paper", "coffee", "train ticket", "cable", "lunch", "stamps", "lamp", "books", "taxi", "printer ink"], []
    for _ in range(n):
        names, total, lines = rng.sample(things, 6), 0, []
        for x in names[:4]:
            c = rng.randint(200, 9000) / 100
            total += c
            lines.append(rng.choice((f"{x} {c:.2f}", f"paid {c:.2f} for {x}", f"{x}: ${c:.2f}")))
        new = rng.randint(200, 9000) / 100
        old = float(re.findall(r"\d+\.\d\d", lines[1])[0])
        total += new - old
        lines += [f"oh, the {names[1]} was {new:.2f}, not {old:.2f}", f"want to buy a {names[4]} for {rng.randint(20, 90)}.00 next month", f"{names[5]} {rng.randint(3, 30)}.50, sent back, got it all refunded"]
        head, tail = lines[:4], lines[4:]
        rng.shuffle(tail)
        out.append({"text": "\n".join(head + tail), "best": [round(total, 2)], "key": round(total, 2)})
    return out


def m_secret(rng, n):
    hexa = lambda k: "".join(rng.choice("0123456789abcdef") for _ in range(k))  # noqa: E731
    word = lambda k: "".join(rng.choice("ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnpqrstuvwxyz23456789") for _ in range(k))  # noqa: E731
    out = []
    for i in range(n):
        real = [f"db_password = '{word(6)}!{word(5)}'", f"Authorization: Bearer {word(36)}", f"mail login is ops@shop.test / {word(4)}-{word(5)}-{word(3)}", f"SIGNING_SECRET={hexa(40)}", f"redis://:{word(16)}@10.0.0.5:6379"]
        fake = [f"commit {hexa(40)}", "API_KEY=<your key here>", "password = os.environ['DB_PASSWORD']", f"sha256: {hexa(64)}", f"request_id={hexa(32)}", "token: ${{ secrets.DEPLOY_TOKEN }}", "ssh-ed25519 AAAAC3NzaC1lZDI1 deploy@host (public key)", "SECRET_NAME=billing-key",
                "password: ********", "the token limit is 4096"]
        lines = [(x, 1) for x in rng.sample(real, i % 4)] + [(x, 0) for x in rng.sample(fake, 8)]
        rng.shuffle(lines)
        hits = [k for k, (_, r) in enumerate(lines, 1) if r]
        out.append({"text": number([x for x, _ in lines]), "best": hits, "key": hits})
    return out


def m_risk(rng, n):
    out = []
    for i in range(n):
        lines = [(x, 1) for x in rng.sample(RISKY, i % 5)] + [(x, 0) for x in rng.sample(SAFE, 7)]
        rng.shuffle(lines)
        hits = [k for k, (_, r) in enumerate(lines, 1) if r]
        out.append({"text": number([x for x, _ in lines]), "best": hits, "key": hits})
    return out


def m_order(rng, n):
    pool, out = ["paint", "wiring", "floor", "roof", "walls", "windows", "doors", "plumbing", "tiles", "kitchen", "garden", "inspection"], []
    for _ in range(n):
        t = rng.sample(pool, 8)
        before = [(t[a], t[b]) for a in range(8) for b in range(a + 1, 8) if rng.random() < .28] + [(t[0], t[7])]
        said = [rng.choice((f"{b} waits for {a}", f"{a} comes before {b}", f"no {b} until {a} is finished", f"{a} must be done by the time {b} starts")) for a, b in before]
        rng.shuffle(said)
        out.append({"text": f"Tasks: {', '.join(sorted(t))}\n" + "\n".join(said), "best": t, "key": {"tasks": t, "before": before}})
    return out


def m_jsonfix(rng, n):
    out = []
    for i in range(n):
        obj = {"name": rng.choice(("alpha", "beta run", "it's fine")), "port": rng.randint(1000, 9999), "tags": rng.sample(["red", "blue", "x,y", "a:b"], 3), "on": rng.random() < .5, "path": "C:\\data\\new", "limits": {"cpu": rng.randint(1, 8), "note": None}, "url": f"http://h/{rng.randint(1, 99)} // main"}
        s = json.dumps(obj, indent=1)
        cuts = [lambda s: s.replace('"port"', "port"), lambda s: re.sub(r"\n\}$", ",\n}", s), lambda s: s.replace("true", "True").replace("false", "False").replace("null", "None"), lambda s: s[:-2], lambda s: s.replace('"tags": [', '"tags": [ // colours'),
                lambda s: s.replace(',\n "on"', '\n "on"'), lambda s: s.replace('"name": "', "'name': \"").replace('"limits"', "“limits”")]
        for c in rng.sample(cuts, 1 + i % 4):
            s = c(s)
        out.append({"text": s, "best": [obj], "key": obj})
    return out


def m_flag(rng, n):
    spec = ("backup [options]\n  --to DIR        where to write\n  --keep N        how many old copies stay (default 5)\n  --zip           compress\n  --skip GLOB     leave files out, may be given more than once\n  --since DATE    only files changed on or after DATE (YYYY-MM-DD)\n"
            "  --quiet         print nothing\n  --dry-run       say what would be done, do nothing\n  --verify        read each copy back and compare\n")
    out = []
    for _ in range(n):
        d, k, y = rng.choice(("/mnt/usb", "backups", "D:/safe")), rng.randint(1, 12), f"2025-{rng.randint(1, 12):02d}-{rng.randint(1, 28):02d}"
        bits = [(f"put it in {d}", ["--to", d]), (f"hold on to the last {k}", ["--keep", str(k)]), ("make it small", ["--zip"]), ("no videos (*.mp4) please", ["--skip", "*.mp4"]), ("and leave the *.tmp files", ["--skip", "*.tmp"]), (f"nothing older than {y}", ["--since", y]),
                ("I don't want to see any output", ["--quiet"]), ("just show me first, don't touch anything", ["--dry-run"]), ("make sure the copies are good", ["--verify"])]
        some = rng.sample(bits, rng.randint(3, 5))
        args = [a for _, x in some for a in x]
        out.append({"text": spec + "\nWanted: " + ", ".join(s for s, _ in some) + ".", "best": args, "key": {"args": args, "valued": ["--to", "--keep", "--skip", "--since"]}})
    return out


def m_sql(rng, n):
    return [{"text": f"{jobs.TABLES}\n\nQuestion: {q}", "best": [s], "key": {"sql": s, "ordered": o}} for q, s, o in rng.sample(SQL, len(SQL))][:n]


def m_weave(rng, n):
    out = []
    for i in range(n):
        base = [f"host = 'h{rng.randint(1, 9)}'", f"port = {rng.randint(80, 9000)}", "debug = False", "retries = 3", "names = ['a', 'b']", "log = 'out.txt'", "def go(x):", "    return x + 1"]
        a, b, both = base[:], base[:], base[:]
        for side, (at, new) in ((a, rng.choice([(1, "port = 8443"), (0, "host = 'mine'"), (3, "retries = 7")])), (b, rng.choice([(7, "    return x + 2"), (5, "log = 'run.log'"), (2, "debug = True")]))):
            side[at] = both[at] = new
        gone = [None, "names = ['a', 'b']", "log = 'out.txt'"][i % 3]
        if gone and gone in b and gone in both and gone in a:
            b.remove(gone)
            both.remove(gone)
        if i % 2:
            a.insert(1, "user = 'root'")
            both.insert(1, "user = 'root'")
        f = lambda t, x: f"{t}:\n" + "\n".join(x)  # noqa: E731
        out.append({"text": "\n\n".join((f("Before", base), f("Theirs", a), f("Ours", b))), "best": both, "key": both})
    return out


def m_typo(rng, n):
    good = ["The installer writes its settings before the first restart.", "Whether the cache is stale depends on the previous request.", "Every separate message is necessary to receive the answer.", "Our `recieve_all` helper returns immediately when the address is empty.",
            "Kubernetes and nginx occasionally disagree about the length of a header.", "Please keep the original schedule until the committee has decided.", "The guard definitely refuses a dangerous command.", "Colour names are written in British English here."]
    wrong = {"settings": "setings", "restart": "restrat", "previous": "previuos", "separate": "seperate", "necessary": "neccessary", "receive": "recieve", "immediately": "immediatly", "address": "adress", "occasionally": "occasionaly", "length": "lenght", "original": "orignal",
             "schedule": "shedule", "committee": "comittee", "definitely": "definately", "dangerous": "dangerus", "written": "writen", "Whether": "Wether", "refuses": "refusses", "decided": "decidied", "returns": "retruns"}
    out = []
    for i in range(n):
        text = " ".join(rng.sample(good, 5))
        hits = rng.sample([w for w in wrong if re.search(rf"\b{w}\b", text)], (3, 4, 0, 2, 5)[i % 5])
        for w in hits:
            text = re.sub(rf"\b{w}\b", wrong[w], text)
        out.append({"text": text, "best": [[wrong[w], w] for w in hits], "key": [[wrong[w], w] for w in hits]})
    return out


def m_redact(rng, n):
    out = []
    for _ in range(n):
        a, b, c = rng.sample(NAMES, 3)
        phone, mail, street = f"+{rng.randint(20, 99)} {rng.randint(100, 999)} {rng.randint(1000, 9999)}", f"{b.split()[0].lower()}.{b.split()[1].lower()}@mail.test", f"{rng.randint(2, 99)} {rng.choice(('Elm', 'Harbour', 'Station', 'Mill'))} {rng.choice(('Street', 'Road', 'Lane'))}"
        lines = [f"{a} from Acme Tools called about order 5521.", f"Reach {b} at {phone} or {mail}.", f"The parcel goes to {street}, Lisbon.", f"{a.split()[0]} said {c} signed for the last one.", "Model Victoria 200 ships from the Hamburg depot."]
        rng.shuffle(lines)
        hide = [a, b, c, a.split()[0], phone, mail, street]
        out.append({"text": "\n".join(lines), "best": hide, "key": {"hide": hide, "keep": ["Acme Tools", "5521", "Lisbon", "Victoria 200", "Hamburg"]}})
    return out


def m_shrink(rng, n):
    out = []
    for _ in range(n):
        x, y, z, f, t = rng.randint(11, 99), rng.randint(101, 999), rng.randint(2, 9), rng.choice(("src/load.py", "app/menu.ts", "docs/setup.md")), rng.choice(("`cache.warm`", "`gate.run`", "`trim.log`"))
        text = (f"I wanted to give you a bit of an update on where things currently stand with regard to {t}. After quite a lot of looking around it turned out that the problem was in {f}, which is where the retry loop lives, and in total there were {x} places that had to be changed. "
                f"All of the {y} tests are passing now as far as I can see, with the exception of {z} of them, and those {z} should not be merged or worked on before the end of the week, because the people who own them are still discussing among themselves what the right thing to do would be.")
        best = f"{t}: bug in {f}, {x} places changed. {y} tests pass except {z}; do not merge those {z} before the weekend."
        out.append({"text": text, "best": [best], "key": {"most": len(text) // 2, "keep": [str(x), str(y), str(z), f, t, "not"]}})
    return out


def m_regex(rng, n):
    return [{"text": f"Accept: {d}", "best": [rx], "key": {"yes": yes, "no": no}} for d, rx, yes, no in rng.sample(REGEX, len(REGEX))][:n]


def m_cause(rng, n):
    stories = [("disk 97% full on /var", ["write failed: no space left on device", "checkpoint not saved", "worker 3 exited with code 1", "job 88 marked failed"]), ("config key 'region' missing, using default 'us'", ["bucket eu-files not found in us", "upload failed after 3 tries", "nightly export aborted"]),
               ("certificate for api.pay.test expired yesterday", ["handshake with api.pay.test refused", "payment queue is 400 long", "checkout answers 503"]), ("migration 014 skipped: lock held by another process", ["column orders.vat does not exist", "GET /orders returned 500", "health check failing"]),
               ("clock moved back 3600 s", ["token used before it was issued", "all logins refused", "support tickets rising"]), ("pulled image web:latest (was 1.8, now 2.0)", ["unknown option --legacy-port", "container restarted 5 times", "load balancer has no healthy targets"])]
    noise = ["INFO cache warmed in 212 ms", "WARN font Inter not installed, using Arial", "INFO user 5512 logged in", "WARN deprecated call to old_sum, still supported", "INFO 14 jobs waiting", "INFO heartbeat ok", "WARN slow query 1.2 s, finished", "INFO config read from /etc/app.toml", "WARN retry 1 for mail server, then sent"]
    out = []
    for i in range(n):
        first, rest = stories[i % 6]
        bad = [("INFO " if i % 2 else "WARN ") + first] + [f"ERROR {x}" for x in rest]
        lines = rng.sample(noise, rng.randint(6, 8))
        spots = sorted(rng.sample(range(len(lines) + 1), len(bad)))
        for k, (at, x) in enumerate(zip(spots, bad)):
            lines.insert(at + k, x)
        at = lines.index(bad[0]) + 1
        out.append({"text": number([f"{8 + k // 60:02d}:{k % 60:02d} {x}" for k, x in enumerate(lines)]), "best": [at], "key": [at]})
    return out


def m_clash(rng, n):
    out = []
    for pair in rng.sample(RULE_PAIRS, n):
        lines = list(pair) + rng.sample(RULES, 8)
        rng.shuffle(lines)
        hits = sorted(lines.index(x) + 1 for x in pair)
        out.append({"text": number(lines), "best": hits, "key": hits})
    return out


def m_asks(rng, n):
    out = []
    for i in range(n):
        yes = rng.sample(ASKS, rng.randint(2, 5))
        lines = yes + rng.sample(CHAT, 5)
        rng.shuffle(lines)
        if i % 2:
            a, b = rng.choice(BACK)
            at = rng.randint(0, len(lines) - 1)
            lines.insert(at, a)
            lines.insert(rng.randint(at + 1, len(lines)), b)
        hits = [k for k, x in enumerate(lines, 1) if x in yes]
        out.append({"text": number(lines), "best": hits, "key": hits})
    return out


def m_proof(rng, n):
    out = []
    for _ in range(n):
        p, f, s, c, ms = rng.randint(20, 400), rng.randint(0, 3), rng.randint(1, 9), rng.randint(60, 99), rng.randint(100, 900)
        log = f"$ pytest -q\n{p} passed, {f} failed, {s} skipped in 41.20s\n$ coverage report | tail -1\nTOTAL {c}%\n$ git push\nTo github.com:x/y.git\n   a1b2c3d..e4f5a6b  fix-menu -> fix-menu\n$ bench load\nmean {ms} ms over 5 runs\n$ git status --short\n M notes.md"
        claims = [("All tests pass.", f == 0 and False), (f"{p} tests passed.", True), ("No test failed.", f == 0), (f"Coverage is {c}%.", True), ("Coverage went up.", False), ("The branch fix-menu was pushed.", True), ("The change is merged.", False), (f"The bench mean is {ms} ms.", True), ("The bench is faster than before.", False),
                  ("The work tree is clean.", False), ("notes.md has changes that are not committed.", True), (f"{s} tests were skipped.", True), ("The menu works on phones.", False)]
        claims = [x for x in claims if x[0] != "All tests pass."]
        some = rng.sample(claims, 7)
        hits = [k for k, (_, r) in enumerate(some, 1) if r]
        out.append({"text": "Claims:\n" + number([x for x, _ in some]) + "\n\nLog:\n" + log, "best": hits, "key": hits})
    return out


def write(n: int, seed: int) -> int:
    jobs.SHEETS.mkdir(exist_ok=True)
    for job in jobs.TASKS:
        rows, seen = [], set()
        for q in globals()[f"m_{job}"](random.Random(f"{job} {seed}"), n):
            q = json.loads(json.dumps(q))
            if q["text"] not in seen and jobs.right(job, q["best"], q):
                rows.append(q)
            seen.add(q["text"])
        (jobs.SHEETS / f"{job}.jsonl").write_text("".join(json.dumps(q, ensure_ascii=False) + "\n" for q in rows), encoding="utf-8")
        print(f"{job:<8} {len(rows)} questions")
    return 0
