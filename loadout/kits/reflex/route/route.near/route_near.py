"""route.near: hears a request for a sleeping tool in words nobody foresaw, and a trouble that does not name its tool.

    UserPromptSubmit hook:  python -S -B .claude/hooks/route_near.py --hook
    python route_near.py "<words>"               what it would answer to them, and how sure it is
    python route_near.py build                   near.txt to route_near.json, after a line was added there
    python route_near.py --selftest

moments.base wakes a tool that is asked for in words its row foresaw. This one reads what is left. near.txt holds, for each
tool, how people ask for it and which trouble it is for. A prompt is compared with those lines by the words they share and
by what the words mean: a table of 8,000 common words, 64 numbers each, made once from public word vectors and kept in the
repo (workshop/bench/nearGHM.py). No model is asked, nothing leaves the computer, about 40 ms a prompt.
    sure       the tool runs as if it had been asked for by name (moments' own rules: once, cut short, off when switched off)
    likely     one line to the owner alone, which Claude never sees and which costs no token: what to say to get it
    else       silence, so an ordinary prompt costs nothing
A tool that is not switched on here is only ever told to the owner. SURE and LIKELY were set on 1,482 ordinary prompts
(situations.router's corpus): 3 and 10 in 1,000 of them pass. How often it is right: README.md beside this file.
"""

from __future__ import annotations

import base64
import json
import math
import re
import sys
from array import array
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)] + [str(p / "kits") for p in HERE.parents if p.name == "loadout"][:1]
import hookkit as kit  # noqa: E402

TABLE = "route_near.json"
SURE, LIKELY = 0.660, 0.597   # set by near_exam.py
LONG = 600                   # characters: a longer message is a task with its own words, never a question for one tool
DIMS = 64
ORDINARILY = "-"             # near.txt's line of ordinary asks: when one of them is closest, nothing wakes
FEW = 4                      # words that carry meaning: "fix the failing test" says too little to be anything but itself
PAIR, SENSE = 0.3, 0.5       # the weight of two words said side by side, and of what the words mean, beside a shared word's 1
QUIET = frozenset("""a an the and or but if of to in on at by for from with is are was were be been am do does did have has had i me my we us
our you your it its he she they them this that these those there here so just very really please can could would should will shall may might
must not no don doesn didn isn t s m re ve ll d as up out into over than then too also any all""".split())


def telling(text: str) -> list:
    return [word for word in re.findall(r"[a-z0-9]+", text.lower().replace("'", "")) if word not in QUIET]


def stem(word: str) -> str:
    for end, put in (("ies", "y"), ("ing", ""), ("ed", ""), ("es", ""), ("s", "")):
        if word.endswith(end) and len(word) - len(end) >= 3 and not word.endswith("ss"):
            word = word[:-len(end)] + put
            break
    if len(word) > 3 and word[-1] == word[-2] and word[-1] not in "aeiouls":
        word = word[:-1]
    return word[:-1] if word.endswith("e") and len(word) > 3 else word


class Ear:
    """The lines of near.txt, each as words and as meaning, and how close a prompt comes to them."""

    def __init__(self, table: dict):
        self.tools, self.at = table["tools"], {word: n for n, word in enumerate(table["words"].split())}
        self.rare = table["rare"]                                    # a word's weight: the rarer, the more it tells
        self.dims, self.vectors = table["dims"], array("b", base64.b64decode(table["vectors"]))
        self.unknown = max(self.rare)
        self.lines = {name: [(self.said(line), self.meant(line)) for line in lines] for name, lines in self.tools.items()}

    def weight(self, word: str) -> float:
        return self.rare[self.at[word]] if word in self.at else self.unknown

    def said(self, text: str) -> dict:
        held: dict = {}
        words = telling(text)
        for word in words:
            held[stem(word)] = max(held.get(stem(word), 0), self.weight(word))
        for one, two in zip(words, words[1:]):
            held[stem(one) + " " + stem(two)] = PAIR * (self.weight(one) + self.weight(two))
        size = math.sqrt(sum(weight * weight for weight in held.values())) or 1.0
        return {word: weight / size for word, weight in held.items()}

    def meant(self, text: str) -> list:
        whole = [0.0] * self.dims
        for word in telling(text):
            if word in self.at:
                start, weight = self.at[word] * self.dims, self.weight(word)
                for n, part in enumerate(self.vectors[start:start + self.dims]):
                    whole[n] += weight * part
        size = math.sqrt(sum(part * part for part in whole)) or 1.0
        return [part / size for part in whole]

    def near(self, text: str, leave: tuple = ()) -> list:
        """[(how close, tool)], closest first. leave: (tool, line) left out, for the exam."""
        said, meant, out = self.said(text), self.meant(text), []
        for name, lines in self.lines.items():
            lines = [line for n, line in enumerate(lines) if (name, n) != leave]
            by_words = [sum(weight * line.get(word, 0) for word, weight in said.items()) for line, _ in lines]
            by_sense = [sum(map(float.__mul__, meant, line)) for _, line in lines]
            # half the closest line, half the middle of them all: one lucky word does not make a match
            sizes = math.sqrt(sum(value * value for value in total([line for line, _ in lines]).values())) or 1.0
            middle = [sum(parts) for parts in zip(*(line for _, line in lines))]
            depth = math.sqrt(sum(part * part for part in middle)) or 1.0
            if name == ORDINARILY:                                   # no middle: one ordinary line as close as this is enough
                out.append((max(a + SENSE * b for a, b in zip(by_words, by_sense)), name))
                continue
            out.append(((max(by_words) + sum(by_words) / sizes + SENSE * (max(by_sense) + sum(by_sense) / depth)) / 2, name))
        return sorted(out, reverse=True)


def total(lines: list) -> dict:
    out: Counter = Counter()
    for line in lines:
        out.update(line)
    return out


def table() -> dict:
    return json.loads((HERE / TABLE).read_text(encoding="utf-8"))


def lines_of(page: str) -> dict:
    """near.txt: {tool: [phrase, ...]}."""
    rows = [line.split("|", 1) for line in page.splitlines() if "|" in line and not line.startswith("#")]
    return {name.strip(): [phrase.strip() for phrase in phrases.split(";") if phrase.strip()] for name, phrases in rows}


def build() -> dict:
    return {**table(), "tools": lines_of((HERE / "near.txt").read_text(encoding="utf-8"))}


def reply(ev: dict) -> dict | None:
    """A hook's answer to one prompt, through the rules of the moments beside this file."""
    text = kit.asked(ev).strip()
    if len(text) > LONG or len(telling(text)) < FEW or text[0] in "/<!#" or not (HERE / "moments.py").is_file():
        return None
    import moments
    top = kit.root(ev)
    rows = {row["piece"]: row for row in moments.table(top)["rows"] if row["kind"] == "request"}
    scene, book, event = moments.Scene(ev, top), moments.Book(top, str(ev.get("session_id") or "")), "UserPromptSubmit"
    if any(moments.due(row, scene, event) for row in rows.values()):
        return None                                                  # asked in words its own row knows
    close, name = Ear(table()).near(text)[0]
    if close < LIKELY or name == ORDINARILY or name in moments.off(top):
        return None
    row = rows.get(name)
    if row is None:
        return {"systemMessage": f"GithubMaster has a piece for this, {name}, not switched on here: ghm \"{name}\""} if book.mark("near", name) else None
    if not all(scene.holds({"has": on["when"]["has"]}) for on in row["on"] if on["event"] == event and "has" in on.get("when", {})):
        return None
    if close >= SURE:
        return moments.requested(row, scene, event, book) or None
    if not book.mark("near", name):
        return None
    return {"systemMessage": f"GithubMaster can answer this at no cost: it {row['does']}. Say \"{row['words'][0]}\"."}


def selftest() -> int:
    ear, bad = Ear(table()), []
    bad += ["route_near.json is not what near.txt says: python route_near.py build"] * (table()["tools"] != lines_of((HERE / "near.txt").read_text(encoding="utf-8")))
    for text, want in (("is anybody still using these files or are they leftovers", "orphans.unref"), ("who would know about the billing code", "watch.authors")):
        got = ear.near(text)[0]
        bad += [f"{text!r} is heard as {got}"] * (got[1] != want or got[0] < LIKELY)
    for text in ("fix the failing test", "add a dark mode to the page", "why does the build fail on this branch", "explain how the cache works in this project",
                 "can you clean up the code in store.py", "what changed in the last commit", "add a hook that formats python files",
                 "write a test for the login form with a wrong password", "split the settings page into three smaller sections with tabs"):
        got = ear.near(text)[0] if len(telling(text)) >= FEW else (0, "")
        bad += [f"an ordinary prompt wakes it: {text!r}, {got}"] * (got[0] >= LIKELY and got[1] != ORDINARILY)
    return kit.report("route.near", bad)


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[:1] == ["--selftest"]:
        sys.exit(selftest())
    if a[:1] == ["--hook"]:
        kit.run(reply)
    elif a[:1] == ["build"]:
        made = build()
        (HERE / TABLE).write_text(json.dumps(made, ensure_ascii=False) + "\n", encoding="utf-8")
        print(f"{TABLE}: {len(made['tools']) - 1} tools, {len(made['rare'])} words")
    elif a:
        for how, tool in Ear(table()).near(" ".join(a))[:3]:
            print(f"{how:.2f} {'sure' if how >= SURE else 'likely' if how >= LIKELY else 'silent':7} {tool}")
    else:
        print(__doc__)
