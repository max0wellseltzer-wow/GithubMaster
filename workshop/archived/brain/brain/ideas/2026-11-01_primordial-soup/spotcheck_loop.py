"""Spot-check loop: Max's answers feed back into how far each living judge is trusted.

  python spotcheck_loop.py show            the verdicts waiting for Max, compact enough to answer in chat
  python spotcheck_loop.py answer "<line>" record answers written as: 1 agree, 2 KEEP, 3 agree, 4 KILL, 5 agree  (numbers follow `show`)
  python spotcheck_loop.py agreement       per judge: shown, answered, agreed; a judge under 50% gets its KEEPs listed for re-judging (requeue.jsonl)
  python spotcheck_loop.py refresh N       write the next N unchecked verdicts into SPOTCHECK.md (newest first)

Nothing here decides a verdict: Max's word goes through living_judge.py overrule, which records it; this file only reads
the record and turns it into trust.
"""
import json, pathlib, re, subprocess, sys, time

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[2]
VERD, SPOT, REQ = HERE / "living_verdicts.jsonl", HERE / "spotcheck.jsonl", HERE / "requeue.jsonl"


def jl(p):
    return [json.loads(x) for x in p.read_text(encoding="utf8").splitlines() if x.strip()] if p.exists() else []


def waiting():
    answered = {s["id"] for s in jl(SPOT) if s.get("max")}
    last = {}
    for v in jl(VERD):
        last[v["id"]] = v
    shown = [s["id"] for s in jl(SPOT) if s["id"] not in answered]
    return [last[i] for i in dict.fromkeys(shown) if i in last]


def show():
    for n, v in enumerate(waiting(), 1):
        p = ROOT / "skill-library" / v["id"] / "SKILL.md"
        d = next((x[13:] for x in p.read_text(encoding="utf8", errors="replace").splitlines() if x.startswith("description: ")), "") if p.exists() else "(not in the library)"
        print(f"{n}. {v['id']}: judge said {v['verdict']} (useful {v['useful']}, fascinating {v['fascinating']}) because: {v['why']}\n   it does: {d[:220]}\n")
    print("answer with: python spotcheck_loop.py answer \"1 agree, 2 KEEP, 3 KILL\"   (agree = the judge was right; KEEP/KILL = your verdict)")


def answer(line):
    w = waiting()
    for num, word in re.findall(r"(\d+)\s*(agree|keep|kill)", line, re.I):
        v = w[int(num) - 1]
        verdict = v["verdict"] if word.lower() == "agree" else word.upper()
        if verdict == "PILE":  # an agreed PILE needs no overrule: record Max's word and leave the pile as it is
            with SPOT.open("a", encoding="utf8", newline="\n") as f:
                f.write(json.dumps(dict(id=v["id"], shown=time.strftime("%Y-%m-%d"), verdict="PILE", max="PILE", why=f"Max agree on {time.strftime('%Y-%m-%d')}")) + "\n")
            continue
        subprocess.run([sys.executable, str(HERE / "living_judge.py"), "overrule", v["id"], verdict, f"Max {word.lower()} on {time.strftime('%Y-%m-%d')}"], check=True)
    agreement()


def agreement():
    by = {}
    verd = {}
    for v in jl(VERD):
        if not v.get("overrule"):
            verd[v["id"]] = v
    last = {}
    for s in jl(SPOT):
        last[s["id"]] = s
    for s in last.values():
        j = verd.get(s["id"], {}).get("judge", "?")
        b = by.setdefault(j, dict(shown=0, answered=0, agreed=0))
        b["shown"] += 1
        if s.get("max"):
            b["answered"] += 1; b["agreed"] += s["max"] == s["verdict"]
    rows = []
    for j, b in by.items():
        rate = b["agreed"] / b["answered"] if b["answered"] else None
        print(f"{j[:60]:<60} shown {b['shown']} answered {b['answered']} agreed {b['agreed']} rate {rate if rate is None else round(rate, 2)}")
        if rate is not None and rate < 0.5:
            rows += [dict(id=v["id"], judge=j, why="judge under 50% agreement with Max", at=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())) for v in verd.values() if v["judge"] == j and v["verdict"] == "KEEP"]
    REQ.write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf8", newline="\n")
    print(f"requeue.jsonl: {len(rows)} KEEPs from distrusted judges to re-judge")


if __name__ == "__main__":
    a = sys.argv[1:] or ["show"]
    if a[0] == "show":
        show()
    elif a[0] == "answer":
        answer(" ".join(a[1:]))
    elif a[0] == "agreement":
        agreement()
    elif a[0] == "refresh":
        subprocess.run([sys.executable, str(HERE / "living_judge.py"), "spotcheck", a[1] if len(a) > 1 else "5"], check=True)
    else:
        print(__doc__)
