"""v6c (argv[1] = maestro.py): Max's TOPIC metrics count in the skill's record (stats), not only in memory.

Bench E13 run 1 (2026-10-18): a simulated Max teaching with `rate useful/unused` lifted reworded-DEV @1 12 -> 17;
the same teaching given as METRIC rows LOWERED it to 7, because metrics fed only the opening book while the novelty
bonus (which falls each time a skill is chosen) kept punishing the skills that had been right. Max's topic mean now
maps onto the record: >= 4 useful, <= 1 wrong, below 3 unused, exactly 3 neutral; a menu rated >= 4 counts useful
for each member. Claude's metrics still never count."""
import sys
from pathlib import Path

p = Path(sys.argv[1])
t = p.read_text(encoding="utf-8")


def rep(a: str, b: str) -> None:
    global t
    assert t.count(a) == 1, f"{t.count(a)}: {a[:70]}"
    t = t.replace(a, b)


rep('''            elif r.get("kind") == "RATE":
                s.setdefault(r["skill"], {}).setdefault(r["rating"], 0)
                s[r["skill"]][r["rating"]] += 1
        return s''', '''            elif r.get("kind") == "RATE":
                s.setdefault(r["skill"], {}).setdefault(r["rating"], 0)
                s[r["skill"]][r["rating"]] += 1
        rows = self.rows()
        menus_of = {r["run"]: r.get("menus", {}) for r in rows if r.get("kind") == "SCORE"}
        for r in latest_metrics(rows):               # Max's topic metrics join the record (v6c, bench E13)
            tm = group_mean(r["scores"], METRICS_TOPIC)
            if r["by"] != "max" or tm is None:
                continue
            tg = r["target"]
            if tg.startswith("menu:"):
                pairs = [(m, "useful") for m in menus_of.get(r["run"], {}).get(tg[5:], [])] if tm >= 4 else []
            else:
                lab = "useful" if tm >= 4 else "wrong" if tm <= 1 else "unused" if tm < 3 else None
                pairs = [(tg, lab)] if lab else []
            for name, lab in pairs:
                s.setdefault(name, {}).setdefault(lab, 0)
                s[name][lab] += 1
        return s''')
rep('''    ok.append(({"w"}, "a", "useful") in mem and''', '''    with _tf.TemporaryDirectory() as td3:
        s3 = State(Path(td3))
        for r in mr:
            s3.append(r)
        stt = s3.stats()
    ok.append(stt["a"].get("useful") == 1 and stt["b"].get("useful") == 1 and stt["d"].get("wrong") == 1
              and "c" not in stt)
    ok.append(({"w"}, "a", "useful") in mem and''')
p.write_text(t, encoding="utf-8", newline="\n")
print("v6c patched")
