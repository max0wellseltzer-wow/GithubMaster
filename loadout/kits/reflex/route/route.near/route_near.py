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
    likely     the two likeliest in one line to the owner alone, which Claude never sees and which costs no token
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
SURE, LIKELY = 0.210, 1.825   # set by nearGHM.py: 3 and 10 in 1,000 ordinary prompts pass
LONG = 600                   # characters: a longer message is a task with its own words, never a question for one tool
DIMS = 64
ORDINARILY = "-"             # near.txt's line of ordinary asks: when one of them is closest, nothing wakes
FEW = 4                      # words that carry meaning: "fix the failing test" says too little to be anything but itself
PAIR, SENSE = 0.15, 0.5      # the weight of two words said side by side, and of what the words mean, beside a shared word's 1
LEAD = 0.7                   # how much of the next tool's closeness is taken off before one is sure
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
        read = table.get("read") or self.read()                      # the lines read once, by `build`, not at every prompt
        self.whose, self.holds, self.sizes = read["whose"], read["holds"], read["sizes"]
        self.senses = array("b", base64.b64decode(read["senses"]))

    def read(self) -> dict:
        """near.txt's lines as `near` needs them: whose each is, which line holds a word, what each means, each tool's size."""
        whose, holds, senses, sizes = [], {}, array("b"), {}
        for name, lines in self.tools.items():
            said, meant = [self.said(line) for line in lines], [self.meant(line) for line in lines]
            for words, sense in zip(said, meant):
                for word, weight in words.items():
                    holds.setdefault(word, []).extend((len(whose), round(weight, 3)))
                whose.append(name)
                senses.extend(round(part * 127) for part in sense)
            sizes[name] = [round(value, 3) for value in spread(said, meant)]
        return {"whose": whose, "holds": holds, "senses": base64.b64encode(senses.tobytes()).decode(), "sizes": sizes}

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

    def near(self, text: str, leave: tuple = ()) -> tuple:
        """(how sure, the tool it is sure of, how likely, the two likeliest): -1 and "" where an ordinary ask lies closer.
        leave: (tool, its line's number) left out, for the exam."""
        meant, dims = self.meant(text), self.dims
        words, tools = [0.0] * len(self.whose), {}
        for word, weight in self.said(text).items():
            held = self.holds.get(word, ())
            for n, there in zip(held[::2], held[1::2]):
                words[n] += weight * there
        for n, name in enumerate(self.whose):
            sense = sum(map(float.__mul__, meant, map(float, self.senses[n * dims:n * dims + dims]))) / 127
            tools.setdefault(name, []).append((words[n], sense))
        sizes = self.sizes
        if leave:
            name, gone = leave
            tools[name].pop(gone)
            rest = [line for n, line in enumerate(self.tools[name]) if n != gone]
            sizes = {**sizes, name: spread([self.said(line) for line in rest], [self.meant(line) for line in rest])}
        plain = max(by_word + SENSE * by_sense for by_word, by_sense in tools.pop(ORDINARILY))
        sure, likely = [], []
        for name, lines in tools.items():
            by_word, by_sense = (sorted(kind, reverse=True) for kind in zip(*lines))
            all_words, all_sense = sum(by_word) / sizes[name][0], sum(by_sense) / sizes[name][1]
            best = lambda kind: sum(kind[:3]) / len(kind[:3])  # noqa: E731
            sure.append((by_word[0] / 4 + all_words / 2 + all_sense / 4, name))                 # does the whole tool sound like it,
            likely.append((by_word[0] + best(by_word) + all_words + (by_sense[0] + best(by_sense) + all_sense) / 2, name))   # or some line of it
        sure.sort(reverse=True)
        likely.sort(reverse=True)
        clear = sure[0][0] - LEAD * sure[1][0] if sure[0][0] > plain * 0.75 else -1.0           # far ahead of the next one, or not sure
        close = likely[0][0] if likely[0][0] > plain * 3 else -1.0
        return clear, sure[0][1] if clear >= 0 else "", close, [name for _, name in likely[:2]] if close >= 0 else []


def spread(said: list, meant: list) -> list:
    """How long a tool's lines are when laid end to end: many lines that agree reach further than lines that scatter."""
    whole: Counter = Counter()
    for words in said:
        whole.update(words)
    middle = [sum(parts) for parts in zip(*meant)]
    return [math.sqrt(sum(part * part for part in parts)) or 1.0 for parts in (whole.values(), middle)]


def table() -> dict:
    return json.loads((HERE / TABLE).read_text(encoding="utf-8"))


def lines_of(page: str) -> dict:
    """near.txt: {tool: [phrase, ...]}."""
    rows = [line.split("|", 1) for line in page.splitlines() if "|" in line and not line.startswith("#")]
    return {name.strip(): [phrase.strip() for phrase in phrases.split(";") if phrase.strip()] for name, phrases in rows}


def build() -> dict:
    made = {key: value for key, value in table().items() if key != "read"} | {"tools": lines_of((HERE / "near.txt").read_text(encoding="utf-8"))}
    return {**made, "read": Ear(made).read()}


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
    clear, name, close, names = Ear(table()).near(text)
    asleep = moments.off(top)
    if clear >= SURE and name in rows and name not in asleep and wakes(rows[name], scene):
        return moments.requested(rows[name], scene, event, book) or None
    names = [name for name in names if name not in asleep and (name not in rows or wakes(rows[name], scene))] if close >= LIKELY else []
    names = [name for name in names if book.mark("near", name)]
    if not names:
        return None
    here = [f"it {rows[name]['does']}: say \"{rows[name]['words'][0]}\"" if name in rows else f"{name}, not switched on here: ghm \"{name}\"" for name in names]
    return {"systemMessage": "GithubMaster may have a tool for this, at no cost. " + "\nOr ".join(line[0].upper() + line[1:] for line in here)}


def wakes(row: dict, scene) -> bool:
    """Whether the workspace holds what the tool needs."""
    return all(scene.holds({"has": on["when"]["has"]}) for on in row["on"] if on["event"] == "UserPromptSubmit" and "has" in on.get("when", {}))


def selftest() -> int:
    ear, bad = Ear(table()), []
    bad += ["route_near.json is not what near.txt says: python route_near.py build"] * (table()["tools"] != lines_of((HERE / "near.txt").read_text(encoding="utf-8")))
    for text, want in (("is anybody still using these files or are they leftovers", "orphans.unref"), ("who would know about the billing code", "watch.authors")):
        clear, name, close, names = ear.near(text)
        bad += [f"{text!r} is heard as {name or names}, {clear:.2f} {close:.2f}"] * (want not in names or close < LIKELY)
    for text in ("fix the failing test", "add a dark mode to the page", "why does the build fail on this branch", "explain how the cache works in this project",
                 "can you clean up the code in store.py", "what changed in the last commit", "add a hook that formats python files",
                 "write a test for the login form with a wrong password", "split the settings page into three smaller sections with tabs"):
        clear, name, close, names = ear.near(text) if len(telling(text)) >= FEW else (-1, "", -1, [])
        bad += [f"an ordinary prompt wakes it: {text!r}, {name or names}"] * (clear >= SURE or close >= LIKELY)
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
        clear, name, close, names = Ear(table()).near(" ".join(a))
        print(f"sure of {name or 'nothing'}: {clear:.2f}, {SURE} needed; likeliest {' or '.join(names) or 'none'}: {close:.2f}, {LIKELY} needed")
    else:
        print(__doc__)
