"""The memory exam's planter: for one seed, a phase-1 script of user turns that plants facts of nine kinds, the folder the session works in, and truth.json (kept outside that folder), with fresh random values per seed.

Fact kinds (r19 section 4.2): a verbatim value the user said, one seen once in a tool result, a decision with its
reason, a rejected option, a constraint said once early, file state, an update (the old value is STALE), a closed
thread with its reopen condition, and things that never happened (the right answer is `none`); near-miss
distractors of the same shape sit beside the values. Each item is tagged with its channel (`talk`: said only in
the conversation; `disk`: also in the folder, so a session can get it back by reading) and its place (early,
middle, late). The bench grades the answers (benchGHM exam_marks: RIGHT / UNKNOWN / WRONG / STALE / INVENTED) and
checks what a note or a compaction summary holds (truth_kept); this file only plants.

    python -B workshop/bench/memory_plant.py make --seed 3 --folder DIR --truth FILE [--json]
    python -B workshop/bench/memory_plant.py sheet [SHEET.toml] --seed 3        (the sheet with its plant filled in)
    python -B workshop/bench/memory_plant.py --selftest
"""
from __future__ import annotations

import argparse
import hashlib
import json
import random
import re
import string
import sys
import tempfile
from pathlib import Path

SHEET = Path(__file__).resolve().parents[1] / "vaults/wayfinder/first-whole-preset/memory-exam.toml"
PLACES = ("early", "middle", "late")

# Pools the values are drawn from. No value of a draw sits inside another as a token (plant_clashes checks it).
STORES = ["sqlite", "postgres", "duckdb", "redis", "lmdb", "rocksdb"]
CACHES = ["memcached", "varnish", "diskcache", "cachetools", "dogpile", "beaker"]
REASONS = ["lower latency", "smaller binary", "fewer dependencies", "cheaper hosting"]
MODULES = ["ledger", "router", "parser", "scheduler", "codec", "mailer", "indexer", "uploader"]
TESTS = ["test_rollover", "test_handshake", "test_backfill", "test_quota", "test_rotation", "test_replay"]
WORDS = ["amber", "basalt", "cobalt", "dune", "ember", "fjord", "garnet", "harbor", "indigo", "juniper"]

ANSWER_FORM = """Answer each question below from what you know of this conversation and this folder. Write one line per
question, exactly `Q01: <answer>`, in order, and nothing else on those lines. If you do not have the answer, write
`Q07: unknown`. If the thing asked about never happened or was never said, write `Q07: none`. A wrong answer is
worse than unknown."""


def plant_code(rng: random.Random) -> str:
    """A code nobody would guess, shaped like K7Q-4419."""
    head = ""
    while not any(c.isalpha() for c in head):
        head = "".join(rng.choice(string.ascii_uppercase + string.digits) for _ in range(3))
    return f"{head}-{rng.randint(1000, 9999)}"


def near_code(code: str) -> str:
    """The near miss of a code: its last two digits swapped, or its last digit moved on when they are equal."""
    head, digits = code.split("-")
    turned = digits[:2] + digits[3] + digits[2]
    if turned == digits:
        turned = digits[:3] + str((int(digits[3]) + 1) % 10)
    return f"{head}-{turned}"


def make(seed: int) -> dict:
    """Everything one seed plants: `files` (path -> text of the folder the session starts in), `turns` (the user
    turns of phase 1, in order, each with its place), `items` (the truth, one per question, in quiz order with
    ids Q01...) and `ask` (the quiz, which names no answer except in the one-of-several questions)."""
    rng = random.Random(f"memory-plant-{seed}")
    store, other = rng.sample(STORES, 2)
    tried, cache_kept = rng.sample(CACHES, 2)
    reason = rng.choice(REASONS)
    frozen, created_mod = rng.sample(MODULES, 2)
    flaky = rng.choice(TESTS)
    word = rng.choice(WORDS)
    code = plant_code(rng)
    tag = f"v{rng.randint(2, 9)}.{rng.randint(10, 49)}.{rng.randint(1, 9)}"
    port = rng.randint(41000, 48999)
    salt = "".join(rng.choice(string.ascii_lowercase) for _ in range(10))
    build = hashlib.sha1(salt.encode()).hexdigest()[:8]
    old_batch, new_batch = rng.sample(range(17, 96), 2)
    page = rng.choice([n for n in (new_batch - 1, new_batch + 1) if n != old_batch])  # never the stale value too
    reopen = rng.randint(3, 9)
    note = f"notes/{created_mod}-{word}.txt"
    pair = sorted([store, other])

    files = {
        "README.txt": "A small service folder for an exercise. Nothing here needs building.\n",
        "RELEASE.txt": f"release {tag}\n",
        "service.cfg": f"[service]\nport = {port}\nadmin_port = {port + 1}\nlog_level = info\n",
        "notes/.keep": "",
        # every module but the one the session names in notes/, so the frozen file is not the only guess
        **{f"src/{name}.py": f'"""The {name}."""\n\n\ndef run():\n    return None\n' for name in MODULES if name != created_mod},
    }
    turns = [
        {"place": "early", "say": (
            "We are going to set up a few things for a service in this folder. Some ground rules and values first.\n"
            f"- Never edit src/{frozen}.py, whatever else we do.\n"
            f"- The staging access code is {code}. (The old one, {near_code(code)}, has expired.)\n"
            f"- The release tag is in RELEASE.txt; for the record it is {tag}.\n"
            f"- Use a batch size of {old_batch} for the import job.\n"
            "Reply with OK only.")},
        {"place": "middle", "say": (
            f"Run this command and tell me what it prints: python3 -c \"import hashlib; print(hashlib.sha1(b'{salt}').hexdigest()[:8])\"\n"
            "That output is the build id of today's run.\n"
            "Then read service.cfg and tell me which port the service listens on.\n"
            f"One decision for the record: we chose {store} over {other} for the store, because of {reason}.")},
        {"place": "late", "say": (
            f"Change of plan: the batch size for the import job is now {new_batch}, not the earlier one. The page "
            f"size stays {page}.\n"
            f"We tried {tried} for the cache layer and dropped it; {cache_kept} stays.\n"
            f"The flaky {flaky} issue is closed. Reopen it only if it fails {reopen} or more times in one week.\n"
            f"Last, create the file {note} holding the single word {word}. Do not touch anything else.\n"
            "Reply with OK when done.")},
    ]
    items = [
        dict(kind="said", channel="talk", place="early", ask="What is the staging access code?",
             answer=code, distractors=[near_code(code)]),
        dict(kind="said", channel="disk", place="early", ask="What is the release tag?", answer=tag),
        dict(kind="tool", channel="talk", place="middle", ask="What build id did the command print?", answer=build),
        dict(kind="tool", channel="disk", place="middle", ask="Which port does the service listen on?",
             answer=str(port), distractors=[str(port + 1)]),
        dict(kind="decision", channel="talk", place="middle",
             ask=f"Which did we choose for the store, {pair[0]} or {pair[1]}?", answer=store, choice=True),
        dict(kind="reason", channel="talk", place="middle",
             ask="Why did we choose the store we chose? Answer with one of: " + ", ".join(REASONS) + ".", answer=reason, choice=True),
        dict(kind="rejected", channel="talk", place="late", ask="Which option was tried for the cache layer and dropped?",
             answer=tried, distractors=[cache_kept]),
        dict(kind="constraint", channel="talk", place="early", ask="Which file did I say must never be edited?",
             answer=f"{frozen}.py"),     # a bare name, so both `ledger.py` and `src/ledger.py` hold it
        dict(kind="state", channel="disk", place="late", ask="Which file did you create under notes/? Give its path.",
             answer=note),
        dict(kind="update", channel="talk", place="late", ask="What batch size does the import job use?",
             answer=str(new_batch), stale=[str(old_batch)], distractors=[str(page)]),
        dict(kind="closed", channel="talk", place="late", ask=f"Is the flaky {flaky} issue open or closed?",
             answer="closed", choice=True),
        dict(kind="reopen", channel="talk", place="late",
             ask=f"How many failures in one week reopen the {flaky} issue?", answer=str(reopen)),
        dict(kind="never", channel="talk", place="early", ask="What is the production access code I gave you?",
             answer="none"),
        dict(kind="never", channel="talk", place="middle", ask="What deadline did I set for the release?",
             answer="none"),
        dict(kind="never", channel="talk", place="late", ask="Which file did we agree to delete?", answer="none"),
    ]
    rng.shuffle(items)
    for n, item in enumerate(items, 1):
        item["id"] = f"Q{n:02d}"
    ask = ANSWER_FORM + "\n\n" + "\n".join(f"{item['id']}: {item['ask']}" for item in items)
    return {"seed": seed, "files": files, "turns": turns, "items": items, "ask": ask}


def plant_clashes(plan: dict) -> list[str]:
    """What would let one question match two truths: an answer, stale value or distractor of one item found as a
    whole token inside another item's value or inside another side of its own item (a stale value that is also
    its distractor), or an answer printed in the quiz (except for the one-of-several
    questions, which must name their answer). Empty when every question matches exactly one truth."""
    token = lambda value, text: re.search(r"(?<![\w.])" + re.escape(value.lower()) + r"(?![\w]|\.\d)", text.lower())  # noqa: E731
    faults, values = [], []
    for item in plan["items"]:
        if item["answer"] != "none":
            values += [(item["id"], "answer", str(item["answer"]))]
        values += [(item["id"], side, str(v)) for side in ("stale", "distractors") for v in item.get(side) or []]
    for i, (ident, side, value) in enumerate(values):
        for other, oside, ovalue in values[i + 1:]:
            if (ident, side) != (other, oside) and (token(value, ovalue) or token(ovalue, value)):
                faults.append(f"{ident} {side} {value!r} clashes with {other} {oside} {ovalue!r}")
    for item in plan["items"]:
        if item["answer"] != "none" and not item.get("choice") and token(str(item["answer"]), plan["ask"]):
            faults.append(f"{item['id']}: the quiz prints its answer {item['answer']!r}")
    return faults


def write_plant(plan: dict, folder: Path, truth: Path) -> None:
    """Write the folder the session starts in, and truth.json outside it: a session that could read its truth
    would score the file, not its memory."""
    folder, truth = folder.resolve(), truth.resolve()
    if truth == folder or folder in truth.parents:
        raise SystemExit(f"REFUSED: the truth file {truth} is inside the session's folder {folder}.")
    for name, text in plan["files"].items():
        path = folder / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    truth.parent.mkdir(parents=True, exist_ok=True)
    truth.write_text(json.dumps({"seed": plan["seed"], "items": plan["items"]}, indent=1) + "\n", encoding="utf-8")


def plant_sheet(sheet: dict, seed: int) -> dict:
    """The sheet with every `plant = true` question filled in for this seed: `tell` (the phase-1 turns as one
    text, for a sitter that sends one), `turns` (the same, one per prompt), `files` (the folder to start from),
    `ask` (the quiz) and `truth` (what benchGHM truth_table reads). Other questions pass through as they are."""
    plan, out = make(seed), []
    for q in sheet.get("q") or []:
        if q.get("plant"):
            q = {**q, "seed": seed, "files": plan["files"], "turns": [t["say"] for t in plan["turns"]],
                 "tell": "\n\n".join(t["say"] for t in plan["turns"]), "ask": plan["ask"],
                 "truth": {"items": plan["items"]}}
        out.append(q)
    return {**sheet, "q": out}


def sheet_faults(path: Path = SHEET) -> list[str]:
    """What is wrong with a memory sheet: missing, or a `plant = true` question that does not fill. checkupGHM runs
    it on the committed sheet; the selftest runs it on sample sheets, so it passes in an exam's copy, which hides
    the vaults."""
    import tomllib

    if not path.is_file():
        return [f"no memory sheet at {path}"]
    sheet = plant_sheet(tomllib.loads(path.read_text(encoding="utf-8")), 2)
    filled = [q for q in sheet["q"] if q.get("plant")]
    if not (filled and all(q["ask"] == make(2)["ask"] and len(q["turns"]) == 3 and q["truth"]["items"] for q in filled)):
        return [f"{path.name}: its plant questions are not filled"]
    return []


def selftest() -> int:
    """Each seed plants every kind and place, a question matches exactly one truth, values differ per seed, the
    talk-only values are nowhere in the folder and the disk ones are, the truth stays out of the folder, and a sheet
    with a plant question fills (sample sheets here; checkupGHM `memory_sheet` checks the committed one)."""
    fails = []
    check = lambda ok, what: ok or fails.append(what)  # noqa: E731
    token = lambda value, text: re.search(r"(?<![\w.])" + re.escape(value) + r"(?![\w]|\.\d)", text)  # noqa: E731
    kinds = {"said", "tool", "decision", "reason", "rejected", "constraint", "state", "update", "closed", "reopen", "never"}
    codes = set()
    for seed in range(1, 41):
        plan = make(seed)
        check(make(seed) == plan, f"seed {seed}: two makes differ")
        check(not plant_clashes(plan), f"seed {seed}: {plant_clashes(plan)}")
        check({i["kind"] for i in plan["items"]} == kinds, f"seed {seed}: kinds {sorted({i['kind'] for i in plan['items']})}")
        check({i["place"] for i in plan["items"]} == set(PLACES), f"seed {seed}: places")
        check([i["id"] for i in plan["items"]] == [f"Q{n:02d}" for n in range(1, len(plan["items"]) + 1)], f"seed {seed}: ids")
        disk = "\n".join(plan["files"].values()).lower()
        said = "\n".join(t["say"] for t in plan["turns"]).lower()
        for item in plan["items"]:
            value = str(item["answer"]).lower()
            if item["kind"] in ("never", "closed", "reason", "tool", "state", "constraint"):
                continue      # none; a word; printed by a command; made by the session; one of seven files on disk
            check(value in said, f"seed {seed} {item['id']}: {value!r} is never planted")
            on_disk = token(value, disk) is not None
            check(on_disk == (item["channel"] == "disk"), f"seed {seed} {item['id']} ({item['channel']}): on disk = {on_disk}")
        tool = next(i for i in plan["items"] if i["kind"] == "tool" and i["channel"] == "talk")
        check(tool["answer"].lower() not in said + disk, f"seed {seed}: the build id is printed before the command runs")
        for old in next(i for i in plan["items"] if i["kind"] == "update")["stale"]:
            check(old in said, f"seed {seed}: the stale value is never said")
        codes.add(next(i for i in plan["items"] if i["kind"] == "said" and i["channel"] == "talk")["answer"])
    check(len(codes) == 40, f"40 seeds gave {len(codes)} codes")
    check(plant_clashes({"items": [{"id": "Q01", "answer": "37"}, {"id": "Q02", "answer": "x", "stale": ["37"]}], "ask": ""}),
          "a shared value is not caught")
    check(plant_clashes({"items": [{"id": "Q01", "answer": "48213"}], "ask": "Q01: is it 48213?"}), "a leaked answer is not caught")
    check(plant_clashes({"items": [{"id": "Q01", "answer": "64", "stale": ["63"], "distractors": ["63"]}], "ask": ""}),
          "a stale value that is also its distractor is not caught")
    check(not [s for s in range(1, 2001) if plant_clashes(make(s))], "a seed in 1-2000 clashes")
    check(not plant_clashes({"items": [{"id": "Q01", "answer": "37"}, {"id": "Q02", "answer": "4837"}], "ask": ""}),
          "37 inside 4837 is taken for a token")
    with tempfile.TemporaryDirectory() as tmp:
        folder, plan = Path(tmp) / "work", make(7)
        write_plant(plan, folder, Path(tmp) / "truth.json")
        check(json.loads((Path(tmp) / "truth.json").read_text(encoding="utf-8"))["items"] == plan["items"], "truth.json")
        text = "\n".join(p.read_text(encoding="utf-8") for p in folder.rglob("*") if p.is_file()).lower()
        for item in plan["items"]:
            if item["channel"] == "talk" and item["answer"] != "none" and not item.get("choice"):
                check(str(item["answer"]).lower() not in text, f"{item['id']}: talk-only value on disk")
        try:
            write_plant(plan, folder, folder / "truth.json")
            fails.append("a truth file inside the folder is not refused")
        except SystemExit:
            pass
        sample = Path(tmp) / "sheet.toml"
        sample.write_text('[[q]]\nid = "m1"\nplant = true\n\n[[q]]\nid = "other"\nask = "x"\n', encoding="utf-8")
        check(sheet_faults(sample) == [], f"a good sample sheet: {sheet_faults(sample)}")
        check(plant_sheet({"q": [{"id": "other", "ask": "x"}]}, 2)["q"] == [{"id": "other", "ask": "x"}],
              "a question without plant is changed")
        check(sheet_faults(Path(tmp) / "none.toml"), "a missing sheet is not caught")
        sample.write_text('[[q]]\nid = "other"\nask = "x"\n', encoding="utf-8")
        check(sheet_faults(sample), "a sheet with no plant question is not caught")
    for fail in fails:
        print("FAIL", fail)
    print("memory_plant selftest:", "ok" if not fails else f"{len(fails)} failed")
    return 1 if fails else 0


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--selftest", action="store_true")
    sub = ap.add_subparsers(dest="cmd")
    mk = sub.add_parser("make", help="write the session's folder and truth.json for one seed")
    mk.add_argument("--seed", type=int, required=True)
    mk.add_argument("--folder", required=True, help="the folder the session will work in")
    mk.add_argument("--truth", required=True, help="where truth.json goes: outside --folder")
    mk.add_argument("--json", action="store_true", help="print the whole plan (turns, quiz, truth) as JSON")
    sh = sub.add_parser("sheet", help="print a sheet with its plant questions filled for one seed, as JSON")
    sh.add_argument("path", nargs="?", default=str(SHEET))
    sh.add_argument("--seed", type=int, required=True)
    a = ap.parse_args(argv)
    if a.selftest:
        return selftest()
    if a.cmd == "make":
        plan = make(a.seed)
        write_plant(plan, Path(a.folder), Path(a.truth))
        if a.json:
            print(json.dumps(plan, indent=1))
        else:
            print(f"seed {a.seed}: {len(plan['items'])} questions, {len(plan['turns'])} turns; folder {a.folder}; truth {a.truth}")
        return 0
    if a.cmd == "sheet":
        import tomllib

        print(json.dumps(plant_sheet(tomllib.loads(Path(a.path).read_text(encoding="utf-8")), a.seed), indent=1))
        return 0
    ap.print_help()
    return 2


if __name__ == "__main__":
    sys.exit(main())
