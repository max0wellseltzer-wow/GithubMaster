"""v8c (argv[1] = maestro.py): skill cards and task cards (PREREG Amendment 9). Cards live beside the tool in
cards/cards.jsonl (one JSON object per skill, written by agents that read each SKILL.md). `card_rank` orders a
candidate list by card score (2 per shared question + 1 for a matching input kind), the fused rank breaking ties
inside a score level, uncarded skills after. Whether it may replace the ranking is decided by bench E29; until then
CARDS_RANK is False and the sheet shows each pick's card beside the ranking."""
import sys
from pathlib import Path

p = Path(sys.argv[1])
t = p.read_text(encoding="utf-8")


def rep(a: str, b: str) -> None:
    global t
    assert t.count(a) == 1, f"{t.count(a)}: {a[:70]}"
    t = t.replace(a, b)


rep('''def fit_of(rows: list[dict], run: str, skill: str) -> str | None:''', '''CARDS_RANK = False   # set only after bench E29 shows card ranking is at least as good as the fused ranking


def load_cards(path: Path | None = None) -> dict[str, dict]:
    f = path or (HERE / "cards" / "cards.jsonl")
    if not f.is_file():
        return {}
    out = {}
    for ln in f.read_text(encoding="utf-8").splitlines():
        if ln.strip():
            c = json.loads(ln)
            out[c["name"]] = c
    return out


def card_score(task: dict, card: dict | None) -> int:
    """2 per question the task and the skill share, 1 when the skill takes the subject's kind (PREREG Amendment 9)."""
    if not card:
        return -1
    s = 2 * len(set(task.get("questions", [])) & set(card.get("questions", [])))
    return s + (1 if task.get("kind") and task.get("kind") == card.get("input", {}).get("kind") else 0)


def card_rank(names: list[str], task: dict, cards: dict[str, dict]) -> list[str]:
    """Carded skills with score >= 2 first, by score then by their place in `names` (the fused order); then the
    remaining carded skills; uncarded skills last, in their fused order."""
    pos = {n: i for i, n in enumerate(names)}
    sc = {n: card_score(task, cards.get(n)) for n in names}
    return sorted(names, key=lambda n: (0 if sc[n] >= 2 else 1 if sc[n] >= 0 else 2, -sc[n], pos[n]))


def fit_of(rows: list[dict], run: str, skill: str) -> str | None:''')
rep('''    wf = water_fill({"a": 30, "b": 200, "c": 120}, 240)''', '''    cd = {"a": {"questions": ["FIND_GAPS"], "input": {"kind": "PLAN"}}, "b": {"questions": ["MEASURE"], "input": {"kind": "SERIES"}},
          "c": {"questions": ["FIND_GAPS", "ORDER"], "input": {"kind": "LOG"}}}
    ok.append(card_rank(["b", "x", "a", "c"], {"kind": "PLAN", "questions": ["FIND_GAPS"]}, cd) == ["a", "c", "b", "x"]
              and card_score({"kind": "PLAN", "questions": ["ORDER", "FIND_GAPS"]}, cd["c"]) == 4)
    wf = water_fill({"a": 30, "b": 200, "c": 120}, 240)''')
p.write_text(t, encoding="utf-8", newline="\n")
print("v8c patched")
