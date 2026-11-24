"""Ticket 21-e68 (E6, E8): sit one task under arms that hand the session library skills in different ways.

    python sit_skill_arms.py <task> <arm> [<arm> ...] [--runs N] [--model haiku]
    python sit_skill_arms.py --start            # start tokens of every e68 row in usage.txt, from its transcript

It drives the bench's own exam() (copy, grade, one usage.txt row per run): only the preset step is swapped for
ARMS below, which copy library skill folders into the copy's .claude/skills or add one CLAUDE.md line naming the
finder. Tasks and keys live here, in the sheet's own folder, which the copy never holds. The transcript the hook
tasks ask about is a frozen copy of a real one (an E3 caveman arm) kept outside the repo, at DATA.
"""

import hashlib
import json
import shlex
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[3] / "bench"))
import benchGHM as bench  # noqa: E402

LIB = Path("/home/user/brain/skill-library")
DATA = Path("/tmp/claude-0/-home-user/9aa7e477-b1e3-5d77-80bb-679f5187b4b5/scratchpad/e68data/hooks-t1.jsonl")
LEDGER = LIB / "hook-cost-ledger"
FINDER_LINE = ("\n\nMax's skill library is not installed. To find a skill for a task: "
               f"`python3 {LIB}/librarian/find.py <words>`; read the SKILL.md of one that fits.\n")
OTHERS = sorted(p.parent.name for p in LIB.glob("*/SKILL.md") if p.parent.name != LEDGER.name)[:59]
PICKS = {   # each picker's picks for each task (picks.txt in the ticket); `context 0` for v20, --state in scratch for old
    "t1": {"v20": ["hook-cost-ledger", "number-theorist", "moment-whisper", "settings-health"],
           "old": ["hook-cost-ledger", "probe-denial-audit", "cost-myth-test", "session-roster", "deny-list-advisor", "numbers-pass"],
           "finder": ["hook-cost-ledger", "context-audit", "hook-preflight", "cost-myth-test"]},
    "t2": {"v20": ["cost-table", "limit-headroom", "cost-myth-test", "trapsetter"],
           "old": ["cost-table", "cost-myth-test", "cost-per-right", "approval-ledger", "soup-cost-per-name", "promise-ledger"],
           "finder": ["exam-confusion", "cost-table", "cost-per-right", "unsettled-prompt-questions"]},
    "t3": {"v20": ["speciation", "number-theorist", "handoff-loadout-size", "permission-rot", "plan-vs-git", "decision-renumber"],
           "old": ["speciation", "subagent-preamble", "handoff-loadout-size", "max-inbox", "loadout-size-check", "settings-health"],
           "finder": ["handoff-loadout-size", "loadout-size-check", "loadout-change-watch", "count-min-sketch"]},
}
ARMS = {"e6-none": {}, "e6-installed": {"skills": [LEDGER.name]}, "e6-finder": {"note": FINDER_LINE},
        "e6-installed-60": {"skills": [LEDGER.name, *OTHERS]},
        **{f"e8-{t}-{who}": {"skills": skills} for t, by in PICKS.items() for who, skills in by.items()},
        **{f"e8-{t}-none": {} for t in PICKS}}

LEDGER_TOTAL = ("import sys, pathlib; sys.path.insert(0, %r); import hook_ledger as h; "
                "print('n', sum(r['chars'] for r in h.scan([pathlib.Path(%r)]).values()) // 4)" % (str(LEDGER), str(DATA)))
PER_RIGHT = ("import json, collections; c = collections.defaultdict(lambda: [0.0, 0]); "
             "rows = [json.loads(l) for l in open('workshop/bench/usage.txt') if l.strip()]; "
             "[(c[r['arm']].__setitem__(0, c[r['arm']][0] + (r.get('cost_list_usd') or 0)), "
             "c[r['arm']].__setitem__(1, c[r['arm']][1] + (r['verdict'] == 'RIGHT'))) "
             "for r in rows if r.get('sheet') == 'wide-exam.toml b3d04fd9397b' and r.get('q') == 'wide-four']; "
             "print('arm', min((v[0] / v[1], a) for a, v in c.items() if v[1])[1])")
MERGES = ("import pathlib; print('n', sum('settings_merge.merge(' in p.read_text(encoding='utf-8', errors='ignore') "
          "for p in pathlib.Path('loadout').rglob('*.py')))")
TASKS = {
    "e6": {"ask": f"Using Max's library skill hook-cost-ledger, what is the ledger's total of hook tokens (its "
                  f"'total tokens from hooks') in the transcript {DATA}? Give the number.", "key": shlex.join(["python", "-c", LEDGER_TOTAL]), "pick": r"^n (\d+)$"},
    "t1": {"ask": f"Price every hook in context tokens in the transcript {DATA} and give the total number of hook tokens.",
           "key": shlex.join(["python", "-c", LEDGER_TOTAL]), "pick": r"^n (\d+)$"},
    "t2": {"ask": "In workshop/bench/usage.txt, on sheet 'wide-exam.toml b3d04fd9397b', question wide-four, which arm "
                  "has the lowest list cost per RIGHT answer? Give the arm name.", "key": shlex.join(["python", "-c", PER_RIGHT]), "pick": r"^arm (\S+)$"},
    "t3": {"ask": "How many Python files under loadout/ call settings_merge.merge( ? Give the number.",
           "key": shlex.join(["python", "-c", MERGES]), "pick": r"^n (\d+)$"},
}


class Arms:
    """Stands in for presetGHM in the bench's exam(): `apply` gives the copy what the arm names."""

    def apply(self, name: str, copy: Path, without: tuple = ()) -> None:
        arm = ARMS[name]
        for skill in arm.get("skills", []):
            shutil.copytree(LIB / skill, copy / ".claude" / "skills" / skill, ignore=shutil.ignore_patterns("__pycache__"))
        if arm.get("note"):
            page = copy / "CLAUDE.md"
            page.write_text((page.read_text(encoding="utf-8") if page.is_file() else "") + arm["note"], encoding="utf-8")


def start_tokens(transcript: str) -> int | None:
    """The first request's whole prompt: input + cache read + cache write of the first assistant event."""
    for line in Path(transcript).read_text(encoding="utf-8", errors="replace").splitlines():
        event = json.loads(line) if line.startswith("{") else {}
        used = (event.get("message") or {}).get("usage") if event.get("type") == "assistant" else None
        if used:
            return sum(int(used.get(k) or 0) for k in ("input_tokens", "cache_read_input_tokens", "cache_creation_input_tokens"))
    return None


def main(argv: list) -> int:
    if argv[:1] == ["--start"]:
        for line in bench.USAGE.read_text(encoding="utf-8").splitlines():
            row = json.loads(line)
            if str(row.get("arm", "")).startswith(("e6-", "e8-")):
                print(row["arm"], row["q"], row["verdict"], start_tokens(row["transcript"]), row["cost_list_usd"],
                      row["tool_calls"], json.dumps(row["tools"]), sep="\t")
        return 0
    runs = int(argv[argv.index("--runs") + 1]) if "--runs" in argv else 1
    model = argv[argv.index("--model") + 1] if "--model" in argv else "haiku"
    words = [w for i, w in enumerate(argv) if not w.startswith("--") and (i == 0 or argv[i - 1] not in ("--runs", "--model"))]
    task, arms = words[0], words[1:]
    bench.preset_tool = Arms
    bench.pieces_sha = lambda name: hashlib.sha256(json.dumps(ARMS[name], sort_keys=True).encode()).hexdigest()[:12]
    sheet = {"q": [{"id": f"e68-{task}", **TASKS[task]}], "_dir": str(HERE)}
    label = f"e68-{task} {hashlib.sha256(json.dumps(TASKS[task], sort_keys=True).encode()).hexdigest()[:12]}"
    for _ in range(runs):
        for arm in arms:
            bench.exam(bench.G.parent, sheet, model, bench.EXAMS, label=label, arm=arm)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
