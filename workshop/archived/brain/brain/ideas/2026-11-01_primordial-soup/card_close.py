"""Card-closing loop: a card born from a skill's finding is closed by the same skill, not by a claim.

  python card_close.py            for every plan card that names a soup skill in backticks: rerun the skill, compare with its
                                  first recorded output, and read git log for a landing commit; prints OPEN / CHANGED / LANDED

CHANGED means the skill's output moved since the finding (someone acted, or the subject drifted): open the two outputs.
LANDED means a commit subject starts with the card id. Both together close the card; either alone is a question.
"""
import json, pathlib, re, subprocess, sys

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[2]
RUNS = HERE / "harvest_runs.jsonl"
PLAN = ROOT / "plans/PLANactive.md"


def jl(p):
    return [json.loads(x) for x in p.read_text(encoding="utf8").splitlines() if x.strip()] if p.exists() else []


def main():
    text = PLAN.read_text(encoding="utf8", errors="replace")
    skills = {p.name for p in (ROOT / "skill-library").iterdir() if (p / "SKILL.md").is_file()}
    cards = []
    for m in re.finditer(r"^### (GT\d+):(.*?)(?=^### |^## |\Z)", text, re.S | re.M):
        named = [s for s in re.findall(r"`([a-z0-9-]+)`", m.group(2)) if s in skills]
        if named:
            cards.append((m.group(1), named))
    log = subprocess.run(["git", "log", "--format=%s", "-n", "400"], cwd=ROOT, capture_output=True, text=True).stdout
    for gt, named in cards:
        landed = any(re.match(rf"{gt}\b", s) for s in log.splitlines())
        for sk in named:
            runs = [r for r in jl(RUNS) if r["name"] == sk and r.get("status") == "RAN"]
            first = runs[0]["out_sha"] if runs else None
            subprocess.run([sys.executable, str(HERE / "harvest.py"), "run", sk], cwd=ROOT, capture_output=True, text=True)
            runs = [r for r in jl(RUNS) if r["name"] == sk and r.get("status") == "RAN"]
            now = runs[-1]["out_sha"] if runs else None
            state = "LANDED+CHANGED (closed)" if landed and first and now != first else "LANDED, output unchanged (claim without effect?)" if landed else "CHANGED, not landed (who acted?)" if first and now != first else "OPEN"
            print(f"{gt} via {sk}: {state}")
    if not cards:
        print("no card names a skill in backticks")


if __name__ == "__main__":
    main()
