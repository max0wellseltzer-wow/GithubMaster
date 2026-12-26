"""How well situations.router knows Max's own words: it picks a job for each quote in the session cards. No model is asked.

    python -B workshop/research/2026-12-25_job-switcher/count_jobs.py            jobs, and how many it could not place
    python -B workshop/research/2026-12-25_job-switcher/count_jobs.py --unsure   the quotes it could not place, to label

The cards quote Max, often cut short, so this is a hint of the router's cover on real prompts, not a measurement of it.
"""

import re
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "loadout/kits/limit/situations/situations.router"))
import situation  # noqa: E402

QUOTE = re.compile(r'"([^"\n]{12,})"')


def main() -> None:
    placed, unsure, cards = Counter(), [], 0
    for card in sorted((ROOT / "workshop/vaults/sessions/cards").glob("2*.md")):
        asked = re.search(r"## Asked\n(.*?)(?=\n## |\Z)", card.read_text(encoding="utf-8"), re.S)
        quotes = QUOTE.findall(asked.group(1)) if asked else []
        cards += bool(quotes)
        for quote in quotes:
            job = situation.pick(quote)
            if job:
                placed[job] += 1
            else:
                unsure.append(f"{card.stem}\t{quote}")
    if "--unsure" in sys.argv[1:]:
        print("\n".join(unsure))
        return
    total = sum(placed.values()) + len(unsure)
    print(f"{total} quotes in {cards} cards: {sum(placed.values())} placed, {len(unsure)} not")
    for job, count in placed.most_common():
        print(f"  {job} {count}")


if __name__ == "__main__":
    main()
