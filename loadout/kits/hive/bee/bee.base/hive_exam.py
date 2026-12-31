"""hive_exam: may this bee be trusted with this job? Questions with known answers, a free rival, a licence.

    python hive_exam.py write <job> [--n 48] [--repo R]     write the sheet once (a bigger model, sheets/<job>.jsonl)
    python hive_exam.py sit   <bot> [--part dev|held] [--repo R]   examine a bot of hive-bots.json; `held` writes its licence
    python hive_exam.py race  <seek|sift> [--n 8] [--model opus]   the same held-out questions to a whole session with
                                                            its own tools, to one that may call the bee, and to the bee alone
    python hive_exam.py race  <table|rot> [--n 24] [--model opus]  one batch job: every held-out text as a file, one session
                                                            for all of them, three times over
    python hive_exam.py --selftest

The sheet: a target is drawn by chance from the repo, and a bigger model that sees it WITHOUT its docstring, and is told
to use none of the words in its name, writes what a person who needs it would say. So the target is known and the
question is not copied from the index the bee reads. ripple's answers come from git: the other files of a real commit.
sort's are the folders the memory notes were filed in; table's are rows drawn by code, hidden in a message by the bigger model.
rot's come from planted lies: one line of code changed so that its docstring is false, mixed with untouched functions.
Odd questions are dev (tune on them), even ones held out (only they license). ALIEN questions have no answer here.

The free rivals, graded alike and given as many answers: BM25 over the same index, BM25 over the files' whole text, and
for ripple the files that changed together before that commit; for sort the label of the most similar other note; for table
a pattern for names, amounts and dates. The best of them on the same half is the one to beat.
A licence needs all three: RIGHT on at least NEED of the held-out questions; better than the rival by a one-sided exact
sign test at 5%; an answer to at most ALARM of the alien questions (for rot: of the untouched functions).
A copy of a target under the same file name (an installed hook) counts as the target, for the bee and for its rivals.
"""
from __future__ import annotations

import ast
import json
import math
import random
import re
import subprocess
import sys
import tempfile
import time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)]
import hive  # noqa: E402

AUTHOR = "sonnet"
NEED, ALARM = 0.7, 0.25
LABELS = {"facts": "fact", "failures": "failure", "decisions": "decision", "procedures": "procedure", "working": "work in progress"}
# What Opus paid a question to find out by itself (2026-12-25): race on 8 questions each, and a batch of 24 texts three times.
MISS = {"seek": 0.26, "sift": 0.078, "table": 0.0102, "rot": 0.0093}
GUESS = 0.26, 0.078                       # jobs not raced: an index question is priced as seek, a one-text one as sift
ALIEN = ["decode the pixel data of a DICOM medical scan", "work out sales tax for a shopping basket by country",
         "drive a stepper motor over a serial port", "translate subtitles from Korean to Spanish",
         "match a fingerprint image against a database", "simulate the orbit of a satellite around Mars",
         "book a hotel room through a travel agency", "tune a guitar from microphone input",
         "forecast tomorrow's rainfall from radar images", "render a 3D protein structure in the browser"]


# ---- the free rivals --------------------------------------------------------------------------------------------

def pattern(text: str) -> list[list[str]]:
    """What a person's quick regex makes of a message: a name, an amount and a date that share a line."""
    out = []
    for line in re.split(r"\n|(?<=[.;]) ", text):
        cell = [re.findall(x, line) for x in (r"\b(?=([A-Z][a-z]+ [A-Z][a-z]+))", r"\$[\d,.]*\d", r"\d{4}-\d\d-\d\d")]
        if all(cell):
            out.append([c[-1] for c in cell])               # the last amount on a line: a correction comes second
    return out


# ---- writing a sheet --------------------------------------------------------------------------------------------

def author(brief: str, body: str) -> dict | None:
    out = hive.kit.ask(body[:9000], brief + " Reply with only one JSON object.", model=AUTHOR)
    hit = re.search(r"\{.*\}", out or "", re.S)
    try:
        return json.loads(hit[0]) if hit else None
    except ValueError:
        return None


def undocumented(src: str) -> str:
    """Python source without its first docstring."""
    try:
        node = ast.parse(src)
        node = node if ast.get_docstring(node) else node.body[0]
        doc = node.body[0]
        if ast.get_docstring(node):
            lines = src.splitlines()
            return "\n".join(lines[:doc.lineno - 1] + lines[doc.end_lineno:])
    except (SyntaxError, ValueError, IndexError, AttributeError, TypeError):
        pass
    return src


SAY = ("You see {what}. Write what a colleague who needs exactly this, but does not know it exists, would type: one plain "
       "sentence of 8 to 20 words about the need, not the mechanism. Use none of the words in its name: {name}. "
       'JSON: {{"q": "..."}}.')


def one(job: str, repo: Path, pick, rng: random.Random) -> dict | None:
    if job in ("seek", "kin"):
        body = undocumented(hive.read(repo / pick[0]))
        got = author(SAY.format(what="a source file" if job == "seek" else "a saved note; the colleague is about to do "
                                "something it should change", name=pick[0]), body)
        return got and {"q": str(got.get("q", "")), "want": [pick[0]]}
    if job == "twin":
        got = author(SAY.format(what="a function; the colleague is about to write it again", name=pick[0]), undocumented(pick[1]))
        return got and {"q": str(got.get("q", "")), "want": [pick[0]]}
    if job in ("ripple", "sort"):
        return pick
    if job == "table":
        got = author("You are given payments and withdrawn values as JSON. Write one messy, chatty e-mail that contains every "
                     "payment (name, amount, date copied exactly) in a natural order, not as a list, with small talk, one "
                     "total, one person who is mentioned but paid nothing, and each withdrawn value given first and then "
                     'corrected to the real one. JSON: {"q": "the e-mail"}.', json.dumps(pick))
        text = str((got or {}).get("q", ""))
        return {"q": text, "want": pick["payments"]} if text and all(c in text for row in pick["payments"] for c in row) else None
    if job == "sift":
        lines = hive.read(repo / pick).splitlines()
        at = rng.randrange(0, len(lines) - 30)
        got = author("You see 30 numbered lines out of a long file. Write one question that a few adjacent lines of them "
                     "answer and that the rest of such a file would not, in words that differ from the lines' own. JSON: "
                     '{"q": "...", "first": n, "last": n}, the lines that answer.',
                     "\n".join(f"{n + 1}| {lines[n]}" for n in range(at, at + 30)))
        ok = got and type(got.get("first")) is int and type(got.get("last")) is int and at < got["first"] <= got["last"] <= at + 30
        return {"q": str(got["q"]), "file": pick, "text": "\n".join(lines[got["first"] - 1:got["last"]])} if ok else None
    where, src = pick                                                           # rot
    got = author("You see a Python function. Change ONE line of its code (not its docstring), so that it still parses but a "
                 "specific statement in the docstring becomes false. Change behaviour, not names, and leave no comment. JSON: "
                 '{"old": "the exact line", "new": "the changed line"}.', src)
    if not got or src.count(str(got.get("old"))) != 1 or not str(got.get("old")).strip() or got["old"] == got.get("new"):
        return None
    lied = src.replace(got["old"], str(got["new"]))
    try:
        same = ast.dump(ast.parse(undocumented(lied))) == ast.dump(ast.parse(undocumented(src)))
        same = same or ast.get_docstring(ast.parse(lied).body[0]) != ast.get_docstring(ast.parse(src).body[0])
    except (SyntaxError, IndexError, TypeError):
        return None
    return None if same else {"where": where, "src": lied, "lie": got["new"].strip()}


def draw(job: str, repo: Path, rng: random.Random) -> list:
    """Candidates in a random order, more than are needed."""
    if job == "ripple":
        have = {f for f, _ in hive.catalogue(repo, "files")}
        log = subprocess.run(["git", "log", "--no-merges", "-n", "1500", "--format=@%H %s", "--name-only"], cwd=repo,
                             capture_output=True, text=True, encoding="utf-8", errors="replace").stdout
        out = []
        for block in re.split(r"^@(?=[0-9a-f]{40} )", log, flags=re.M)[1:]:
            head, _, rest = block.partition("\n")
            files = [f for f in rest.split("\n") if f in have]
            if 2 <= len(files) <= 8:
                pick = rng.choice(files)
                out.append({"q": head[41:], "file": pick, "commit": head[:40], "want": [f for f in files if f != pick]})
        rng.shuffle(out)
        return out
    if job == "sort":
        out = []
        for folder, label in LABELS.items():
            for f in hive.tracked(repo):
                if f.startswith(f"memory/{folder}/"):
                    body = re.sub(r"\A---\n.*?\n---\n", "", hive.read(repo / f), flags=re.S)
                    out.append({"q": hive.flat(body.strip().lstrip("# "), 500), "want": label})
        rng.shuffle(out)
        return out
    if job == "table":
        first, last = "Ada Ben Cleo Dov Elif Finn Gita Hugo Ines Jude Kofi Lena".split(), "Marsh Okoro Petrov Quist Reyes Sato Tan Ueda Voss Weber".split()
        out = []
        for _ in range(200):
            rows = [[f"{rng.choice(first)} {rng.choice(last)}", f"${rng.randrange(20, 4000)}.{rng.randrange(10, 99)}",
                     f"2026-{rng.randrange(1, 13):02}-{rng.randrange(1, 29):02}"] for _ in range(rng.randrange(4, 8))]
            wrong = [{"name": r[0], "withdrawn amount": f"${rng.randrange(20, 4000)}.{rng.randrange(10, 99)}"} for r in rng.sample(rows, 2)]
            out.append({"payments": rows, "withdrawn": wrong})
        return out
    if job in ("seek", "kin"):
        out = [r for r in hive.catalogue(repo, hive.BEES[job]["index"]) if r[1] and Path(r[0]).name not in ("install.py", "__init__.py")
               and not Path(r[0]).name.startswith("test_") and hive.read(repo / r[0]).count("\n") > 25 * (job == "seek")]
    elif job == "sift":
        out = [f for f in hive.tracked(repo) if Path(f).suffix in (".py", ".md") and 300 < hive.read(repo / f).count("\n") < 2500]
    else:
        files = [f for f in hive.tracked(repo) if f.endswith(".py") and not Path(f).name.startswith("test_")]
        rng.shuffle(files)
        out = [(w, s) for f in files[:300] for w, s in hive.documented(repo, f) if 8 <= s.count("\n") <= 45 and s[:4] == "def "]
        if job == "twin":
            sign = {re.sub(r"\(.*", "", where): where for where, _ in hive.catalogue(repo, "functions")}
            out = [(sign[w], s) for w, s in out if w in sign]
    rng.shuffle(out)
    return out


def write(job: str, repo: Path, n: int) -> int:
    rng, sheet = random.Random(f"hive {job}"), []
    picks = draw(job, repo, rng)
    clean = [{"where": w, "src": s, "lie": ""} for w, s in picks[2 * n:2 * n + n // 2]] if job == "rot" else []
    need = n - len(clean)
    with ThreadPoolExecutor(12) as pool:
        for at in range(0, len(picks), need):
            sheet += [r for r in pool.map(lambda p: one(job, repo, p, random.Random(str(p))), picks[at:at + need]) if r]
            if len(sheet) >= need or at > 3 * need:
                break
    sheet = sheet[:need]
    if clean:
        sheet = [r for pair in zip(sheet[0::2], sheet[1::2], clean[0::2], clean[1::2]) for r in pair]   # each half gets both
    path = HERE / "sheets" / f"{job}.jsonl"
    path.parent.mkdir(exist_ok=True)
    path.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in sheet), encoding="utf-8")
    print(f"{job}: {len(sheet)} questions in {path.name}")
    return 0 if sheet else 1


# ---- sitting it -------------------------------------------------------------------------------------------------

def same(got: str, want: str) -> bool:
    """The target, or a copy of it: the same file name (and, for a function, the same function)."""
    def key(where: str) -> tuple:
        path, _, rest = where.partition(":")
        name = Path(path).name
        return (path if name in ("install.py", "README.md", "SKILL.md", "__init__.py") else name, re.sub(r"^\d+ |\(.*", "", rest))
    return key(got) == key(want)


def chance(wins: int, losses: int) -> float:
    """One-sided exact sign test: how likely at least this many wins are when bee and rival are equally good."""
    n = wins + losses
    return sum(math.comb(n, k) for k in range(wins, n + 1)) / 2 ** n


class Room:
    """One job's half of a sheet, with everything that is the same for every bot that sits it."""

    def __init__(self, job: str, repo: Path, part: str):
        self.job, self.repo, self.top = job, repo, hive.BEES[job]["top"]
        sheet = [json.loads(x) for x in (HERE / "sheets" / f"{job}.jsonl").read_text(encoding="utf-8").splitlines()]
        self.sheet = sheet[0 if part == "dev" else 1::2]
        self.miss = MISS.get(job, GUESS[not hive.BEES[job]["index"]])
        self.pool = ThreadPoolExecutor(10)
        if hive.BEES[job]["index"]:
            self.rows = hive.catalogue(repo, hive.BEES[job]["index"])
            hive.bm25(hive.row_texts(self.rows), "warm", 1)
            self.about = dict(self.rows)
            self.near = [hive.relatives(repo, self.rows, r["file"], r["commit"] + "~1") if job == "ripple" else [] for r in self.sheet]
        if job == "sift":
            self.texts = [hive.read(repo / r["file"]) for r in self.sheet]
            self.want = []
            for r, text in zip(self.sheet, self.texts):
                at = text.count("\n", 0, text.find(r["text"])) + 1
                self.want.append(set(range(at, at + r["text"].count("\n") + 1)))

    def asked(self, r: dict) -> str:
        return f"Changed file: {r['file']} ({self.about.get(r['file'], '')})\nThe change: {r['q']}" if self.job == "ripple" else r["q"]

    def hit(self, got: list, r: dict) -> bool:
        got = [g for g in got if g != r.get("file")][:self.top]
        return any(same(g, w) for g in got for w in r["want"])

    def answers(self, genes: dict, some: range | None = None) -> tuple[list[bool], float, int]:
        """(right or not for each question, dollars a question as if nothing was cached, false alarms among them)."""
        nums = list(some if some is not None else range(len(self.sheet)))
        sheet, alarms = [self.sheet[n] for n in nums], 0
        if self.job == "rot":
            packs = [nums[a:a + 8] for a in range(0, len(nums), 8)]
            said = list(self.pool.map(lambda pack: hive.rot([(self.sheet[n]["where"], self.sheet[n]["src"]) for n in pack], genes), packs))
            named = {pack[f["n"] - 1] for pack, (found, _) in zip(packs, said) for f in found or []}
            lost = {n for pack, (found, _) in zip(packs, said) if found is None for n in pack}
            alarms = sum(n in named and not self.sheet[n]["lie"] for n in nums)
            return [n not in lost and (n in named) == bool(self.sheet[n]["lie"]) for n in nums], sum(c for _, c in said) / len(nums), alarms
        if self.job == "sort":
            found, cost = hive.sort(list(LABELS.values()), [r["q"] for r in sheet], genes)
            return [a == r["want"] for a, r in zip(found or [""] * len(sheet), sheet)], cost / len(sheet), 0
        if self.job == "table":
            said = list(self.pool.map(lambda r: hive.table(["name", "amount", "date"], r["q"], genes), sheet))
            return [sorted(found or []) == sorted(r["want"]) for (found, _), r in zip(said, sheet)], sum(c for _, c in said) / len(sheet), 0
        if self.job == "sift":
            said = list(self.pool.map(lambda n: hive.sift(self.sheet[n]["q"], self.texts[n], 0, genes), nums))
            got = [{x for a, b in found or [] for x in range(a, b + 1)} for found, _ in said]
            return [2 * len(self.want[n] & g) >= len(self.want[n]) for n, g in zip(nums, got)], sum(c for _, c in said) / len(nums), 0
        said = list(self.pool.map(lambda n: hive.point(self.job, self.rows, self.asked(self.sheet[n]), 0, genes, self.near[n], self.repo), nums))
        return [self.hit([self.rows[x][0] for x in found or []], r) for (found, _), r in zip(said, sheet)], sum(c for _, c in said) / len(nums), 0

    def aliens(self, genes: dict) -> tuple[int, int]:
        """(questions that have no answer here, how many got one all the same)."""
        if self.job == "sift":
            return len(ALIEN), sum(self.pool.map(lambda n: bool(hive.sift(ALIEN[n], self.texts[n], 0, genes)[0]), range(len(ALIEN))))
        if self.job in ("seek", "twin", "kin"):
            return len(ALIEN), sum(self.pool.map(lambda q: bool(hive.point(self.job, self.rows, q, 0, genes, (), self.repo)[0]), ALIEN))
        return 0, 0

    def rivals(self) -> dict:
        """Each method that needs no model, graded on the same questions."""
        s, bm = self.sheet, hive.bm25
        if self.job == "rot":
            def numbers(r):                                # a number the docstring says and the code does not
                doc = ast.get_docstring(ast.parse(r["src"]).body[0]) or ""
                return any(x not in re.findall(r"\d+", undocumented(r["src"])) for x in re.findall(r"\b\d+\b", doc))
            return {"never": [not r["lie"] for r in s], "numbers": [numbers(r) == bool(r["lie"]) for r in s]}
        if self.job == "sort":
            most = Counter(r["want"] for r in s).most_common(1)[0][0]
            texts = [r["q"] for r in s]
            like = [next((s[n]["want"] for n in bm(texts, r["q"], 2) if s[n] is not r), "") for r in s]
            return {"commonest": [r["want"] == most for r in s], "nearest": [a == r["want"] for a, r in zip(like, s)]}
        if self.job == "table":
            return {"pattern": [sorted(pattern(r["q"])) == sorted(r["want"]) for r in s]}
        if self.job == "sift":
            out = []
            for r, text, want in zip(s, self.texts, self.want):
                lines = text.splitlines()
                blocks = ["\n".join(lines[a:a + 25]) for a in range(0, len(lines), 25)]
                out.append(2 * len(want & {n for b in bm(blocks, r["q"], self.top) for n in range(b * 25 + 1, b * 25 + 26)}) >= len(want))
            return {"bm25": out}
        index = hive.row_texts(self.rows)
        out = {"bm25": [self.hit([self.rows[n][0] for n in bm(index, r["q"] + " " + r.get("file", ""), self.top + 1)], r) for r in s]}
        if self.job in ("seek", "kin"):
            whole = [f"{w} {hive.read(self.repo / w)}" for w, _ in self.rows]
            out["fulltext"] = [self.hit([self.rows[n][0] for n in bm(whole, r["q"], self.top)], r) for r in s]
        if self.job == "ripple":
            out["history"] = [self.hit(hive.together(self.repo, r["file"], r["commit"] + "~1"), r) for r in s]
            out["relatives"] = [self.hit([self.rows[n][0] for n in near], r) for r, near in zip(s, self.near)]
        return out


def sit(job: str, genes: dict, room: Room, rivals: dict) -> dict:
    """A whole exam on this room's questions: the row a licence is made of."""
    began = time.time()
    bee, cost, alarms = room.answers(genes)
    aliens = sum(not r["lie"] for r in room.sheet) if job == "rot" else 0
    if job != "rot":
        aliens, alarms = room.aliens(genes)
    free = max(rivals, key=lambda k: sum(rivals[k]))
    wins = sum(b and not f for b, f in zip(bee, rivals[free]))
    losses = sum(f and not b for b, f in zip(bee, rivals[free]))
    row = {"stamp": hive.stamp(job, genes), "date": time.strftime("%Y-%m-%d"), "right": sum(bee), "of": len(bee), "free": free,
           "free_right": sum(rivals[free]), "p": round(chance(wins, losses), 5), "alarms": alarms, "aliens": aliens,
           "cost": round(cost, 6), "spend": round(cost + (1 - sum(bee) / len(bee)) * room.miss, 5), "seconds": round(time.time() - began)}
    row["passed"] = verdict(row)
    return row


def verdict(row: dict) -> bool:
    return bool(row["right"] >= NEED * row["of"] and row["p"] < 0.05 and row["alarms"] <= ALARM * row["aliens"])


def session(task: str, repo: Path, model: str) -> tuple[str, float, int]:
    """(answer, dollars, turns) of a headless session with read tools and no settings, so both arms start alike."""
    done = subprocess.run(["claude", "-p", "--model", model, "--output-format", "json", "--setting-sources", "",
                           "--strict-mcp-config", "--disable-slash-commands", "--tools", "Bash,Read,Grep,Glob",
                           "--allowedTools", "Bash,Read,Grep,Glob", "--no-session-persistence", "--max-budget-usd", "1.5"],
                          input=task, cwd=repo, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=600)
    try:
        got = json.loads(done.stdout)
        return str(got.get("result", "")), float(got.get("total_cost_usd", 0)), int(got.get("num_turns", 0))
    except ValueError:
        return "", 0.0, 0


def race(job: str, repo: Path, n: int, model: str) -> int:
    """Money for each right answer, three ways. Graded by the last line of the answer. repo: a clone with bee.base
    installed and without these sheets, or the session greps its answers out of them."""
    if (repo / HERE.relative_to(HERE.parents[4]) / "sheets").exists():
        print("REFUSED: this repo holds the answer sheets; race in a clean clone")
        return 1
    name, bot = hive.choose(job)
    if not bot:
        print(f"REFUSED: no licensed {job} bot to race")
        return 1
    sheet = [json.loads(x) for x in (HERE / "sheets" / f"{job}.jsonl").read_text(encoding="utf-8").splitlines()][1::2][:n]
    rows, tool = hive.catalogue(repo, "files"), f"python -B .claude/hooks/hive.py {job}"

    def right(answer: str, r: dict) -> bool:
        last = (answer.strip().splitlines() or [""])[-1].strip("`* ")
        if job == "seek":
            return any(same(last.removeprefix("./"), w) for w in r["want"])
        text = hive.read(repo / r["file"])
        at = text.count("\n", 0, text.find(r["text"])) + 1
        nums = [int(x) for x in re.findall(r"\d+", last)][:2]
        want = set(range(at, at + r["text"].count("\n") + 1))
        return len(nums) == 2 and nums[1] - nums[0] < 60 and 2 * len(want & set(range(nums[0], nums[1] + 1))) >= len(want)

    def ask(r: dict, arm: str) -> tuple[bool, float, int]:
        if arm == "bee":
            if job == "seek":
                found, cost = hive.point(job, rows, r["q"], 1, bot["genes"], (), repo)
                return bool(found) and right(rows[found[0]][0], r), cost, 1
            found, cost = hive.sift(r["q"], hive.read(repo / r["file"]), 1, bot["genes"])
            return bool(found) and right(f"{found[0][0]}-{found[0][1]}", r), cost, 1
        if job == "seek":
            task = f"Which one file in this repo does this? {r['q']}\nEnd with its path alone on the last line."
            how = f'{tool} "<the need, in your words>"'
        else:
            task = f"Which lines of {r['file']} answer this? {r['q']}\nEnd with the range alone on the last line, as 12-20."
            how = f'{tool} "<question>" {r["file"]}'
        if arm == "helped":
            task += f"\nRun this first; it prints the best candidates and is usually right: {how}"
        answer, cost, turns = session(task, repo, model)
        return right(answer, r), cost, turns
    table = {}
    print("bot:", name, bot["exam"]["cost"])
    with ThreadPoolExecutor(4) as pool:
        for arm in ("alone", "helped", "bee"):
            got = list(pool.map(lambda r: ask(r, arm), sheet))
            own = 0.0 if arm != "helped" else bot["exam"]["cost"] * len(sheet)                # the bee's own bill, added
            hits, cost = sum(ok for ok, _, _ in got), sum(c for _, c, _ in got) + own
            table[arm] = {"right": hits, "of": len(got), "usd": round(cost, 4), "usd_per_right": round(cost / hits, 5) if hits else None,
                          "turns": round(sum(t for _, _, t in got) / len(got), 1)}
            print(f"{job} {model} {arm}: {json.dumps(table[arm])}", flush=True)
    base = table["alone"]["usd_per_right"]
    print("cheaper per right answer: " + ", ".join(f"{a} {base / table[a]['usd_per_right']:.1f}x" for a in ("helped", "bee") if base and table[a]["usd_per_right"]))
    return 0


def batch(job: str, repo: Path, n: int, model: str, times: int = 3) -> int:
    """A whole batch as one session, so the session's start is paid once and not once a text. The files hold no answers."""
    name, bot = hive.choose(job)
    if not bot:
        print(f"REFUSED: no licensed {job} bot to race")
        return 1
    sheet = [json.loads(x) for x in (HERE / "sheets" / f"{job}.jsonl").read_text(encoding="utf-8").splitlines()][1::2][:n]
    files = {f"t{k:02}.{'py' if job == 'rot' else 'txt'}": r for k, r in enumerate(sheet, 1)}
    tool = f"python -B {repo / '.claude/hooks/hive.py'}"           # the installed copy, so no path leads to the sheets
    if job == "table":
        task = ("Each t*.txt here is a message that mentions payments. Write rows.tsv: for each payment that was made one line, tab "
                "separated: file name, person's name, amount, date, the last three copied exactly as they stand in the message.")
        how = f'for f in t*.txt; do {tool} table "name,amount,date" $f | tail -n +2 | sed "s/^/$f\\t/"; done > rows.tsv'
    else:
        task = ("Each t*.py here is one function. Some docstrings say something their own code clearly does not do. Write rows.tsv: "
                "the file names of those, one a line. Missing detail does not count.")
        how = f"{tool} rot t*.py"

    def grade(text: str) -> int:
        rows = [line.split("\t") for line in text.splitlines() if line.strip()]
        if job == "rot":
            return sum((f in {r[0].strip() for r in rows}) == bool(r["lie"]) for f, r in files.items())
        return sum(sorted(x[1:] for x in rows if x[0] == f) == sorted(r["want"]) for f, r in files.items())

    def run(arm: str) -> tuple[int, float, int]:
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as spot:
            for f, r in files.items():
                (Path(spot) / f).write_text(r["src"] if job == "rot" else r["q"], encoding="utf-8")
            hint = f"\nA small model does the reading for you and is usually right; do not read the files yourself: {how}" if arm == "helped" else ""
            _, cost, turns = session(task + hint, Path(spot), model)
            return grade(hive.read(Path(spot) / "rows.tsv")), cost, turns
    own, base = bot["exam"]["cost"] * len(sheet), 0.0
    print("bot:", name, f"${own:.4f} for the batch, {bot['exam']['right']}/{bot['exam']['of']} right in its exam", flush=True)
    with ThreadPoolExecutor(times) as pool:
        for arm in ("alone", "helped"):
            got = list(pool.map(run, [arm] * times))
            usd = sum(c for _, c, _ in got) / times + (own if arm == "helped" else 0)
            base = base or usd
            print(f"{job} {model} {arm}: right {[h for h, _, _ in got]} of {len(sheet)}, ${usd:.4f} a batch, turns {[t for _, _, t in got]}, "
                  f"{base / usd:.1f}x", flush=True)
    print(f"{job} bee, called by a person or a script: {base / own:.0f}x cheaper than {model} alone")
    return 0


def main(argv: list[str]) -> int:
    def opt(name, default):
        return argv[argv.index(name) + 1] if name in argv[:-1] else default
    repo = Path(opt("--repo", ".")).resolve()
    if len(argv) < 2 or argv[0] not in ("write", "sit", "race") or argv[1] not in (hive.bots() if argv[0] == "sit" else hive.BEES):
        print(__doc__.split("\n\n")[1])
        return 2
    if argv[0] == "write":
        return write(argv[1], repo, int(opt("--n", "48")))
    if argv[0] == "race":
        return race(argv[1], repo, int(opt("--n", "8")), opt("--model", "opus")) if argv[1] in ("seek", "sift") else \
            batch(argv[1], repo, int(opt("--n", "24")), opt("--model", "opus")) if argv[1] in ("table", "rot") else 2
    file, part = HERE / hive.BOTS, opt("--part", "held")
    have = json.loads(file.read_text(encoding="utf-8"))
    bot = have[argv[1]]
    room = Room(bot["job"], repo, part)
    row = sit(bot["job"], bot.get("genes", {}), room, room.rivals())
    print(argv[1], part, json.dumps(row))
    if part == "held":
        bot["exam"] = row
        file.write_text(json.dumps(have, indent=1) + "\n", encoding="utf-8")
    return 0


def selftest() -> int:
    bad = []
    bad += ["the pattern rival reads no plain row"] * (pattern("Paid Ada Marsh $12.50 on 2026-01-02") != [["Ada Marsh", "$12.50", "2026-01-02"]])
    bad += ["the sign test is off"] * (abs(chance(5, 0) - 1 / 32) > 1e-9 or abs(chance(0, 0) - 1) > 1e-9)
    good = {"right": 20, "of": 24, "p": 0.01, "alarms": 1, "aliens": 10}
    for change in ({"right": 12}, {"p": 0.2}, {"alarms": 5}):
        bad += [f"licensed in spite of {change}"] * verdict({**good, **change})
    bad += ["a good bee was refused"] * (not verdict(good))
    bad += ["an installed copy is not the target"] * (not same("a/x.py", "b/x.py")) + ["any install.py is the target"] * same("a/install.py", "b/install.py")
    bad += ["another function of the file is the target"] * same("a/x.py:3 f(a)", "a/x.py:9 g(a)")
    bad += ["the docstring was left in"] * ("Says" in undocumented('def f():\n    """Says."""\n    return 1'))
    for line in bad:
        print("FAIL", line)
    print("selftest " + ("failed" if bad else "ok"))
    return bool(bad)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(selftest() if sys.argv[1:] == ["--selftest"] else main(sys.argv[1:]))
