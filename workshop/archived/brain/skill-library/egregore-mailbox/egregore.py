"""egregore-mailbox: the graded collective belief of many sessions, one claim at a time.

Input: a JSONL of posts {"session": "...", "claim": "key", "stance": "SUPPORTS"|"REFUTES"|1|-1,
        "grade": "REAL"|"IMAGINED"|"FABRICATED"|0.0-1.0, "source": "optional evidence id", "ts": "sortable"}
   or a text export of mailbox posts: blocks split by lines of '---', a 'FROM: <session>' line, and claim lines
        CLAIM <key>: SUPPORTS|REFUTES [REAL: src] / [IMAGINED] / [0.6]

Rules: a session's LATEST post on a claim replaces its earlier ones (it changed its mind, it did not vote twice);
sessions citing the SAME source are one voice (their weights are averaged, not added);
weight REAL=1, numeric = as given, IMAGINED=0.2, FABRICATED=0. log-odds = sum(stance * weight) * --unit (1.0).
Label BELIEVED (p >= 0.8), DOUBTED (p <= 0.2), CONTESTED (both sides carry >= 1.0 weight), else OPEN;
ECHO when more sessions than independent sources spoke.

python egregore.py posts.jsonl|mailbox.txt [--unit 1.0] [--json]
python egregore.py --selftest
"""
import argparse, json, math, re, sys, tempfile
from pathlib import Path

GRADES = {"REAL": 1.0, "IMAGINED": 0.2, "FABRICATED": 0.0}
CLAIM = re.compile(r"^\s*CLAIM\s+([\w.\-/]+)\s*:\s*(SUPPORTS|REFUTES)\b(.*)$", re.I)


def weight(g):
    if isinstance(g, (int, float)):
        return max(0.0, min(1.0, float(g)))
    g = str(g or "").strip().strip("[]")
    m = re.match(r"([A-Za-z]+)(?::\s*(.*))?", g)
    if m and m.group(1).upper() in GRADES:
        return GRADES[m.group(1).upper()]
    try:
        return max(0.0, min(1.0, float(g)))
    except ValueError:
        return 0.2


def parse_text(text):
    posts = []
    for n, block in enumerate(re.split(r"^\s*---+\s*$", text.replace("\r\n", "\n"), flags=re.M)):
        m = re.search(r"^\s*FROM:\s*(\S+)", block, re.M)
        sess = m.group(1) if m else f"block{n}"
        for ln in block.split("\n"):
            c = CLAIM.match(ln)
            if c:
                tag = re.search(r"\[([^\]]+)\]", c.group(3))
                src = re.search(r"REAL:\s*([^\]]+)", c.group(3))
                posts.append({"session": sess, "claim": c.group(1), "stance": c.group(2).upper(),
                              "grade": tag.group(1) if tag else "IMAGINED",
                              "source": src.group(1).strip() if src else None, "ts": n})
    return posts


def load(p):
    t = Path(p).read_text(encoding="utf-8", errors="replace")
    if t.lstrip().startswith("{"):
        return [json.loads(x) for x in t.splitlines() if x.strip()]
    return parse_text(t)


def believe(posts, unit=1.0):
    latest = {}
    for i, p in enumerate(posts):
        key = (p["claim"], p["session"])
        order = (str(p.get("ts", "")), i)
        if key not in latest or order >= latest[key][0]:
            latest[key] = (order, p)
    claims = {}
    for (c, s), (_, p) in latest.items():
        st = p["stance"]
        sgn = (1 if str(st).upper() == "SUPPORTS" else -1) if isinstance(st, str) else (1 if st > 0 else -1)
        voice = p.get("source") or f"session:{s}"
        claims.setdefault(c, {}).setdefault(voice, []).append((sgn * weight(p.get("grade")), s))
    out = []
    for c, voices in claims.items():
        sup = ref = 0.0
        sessions = set()
        for v, xs in voices.items():
            val = sum(x for x, _ in xs) / len(xs)
            sessions |= {s for _, s in xs}
            if val > 0:
                sup += val
            else:
                ref -= val
        lo = (sup - ref) * unit
        p = 1 / (1 + math.exp(-lo))
        label = "CONTESTED" if sup >= 1 and ref >= 1 else "BELIEVED" if p >= 0.8 else "DOUBTED" if p <= 0.2 else "OPEN"
        out.append({"claim": c, "p": round(p, 3), "support": round(sup, 3), "refute": round(ref, 3),
                    "sessions": len(sessions), "voices": len(voices),
                    "label": label + (" ECHO" if len(sessions) > len(voices) else "")})
    return sorted(out, key=lambda x: -abs(x["p"] - 0.5))


def _selftest():
    ok = True

    def ck(name, cond):
        nonlocal ok
        ok &= bool(cond)
        print(("PASS " if cond else "FAIL ") + name)

    posts = [
        {"session": "pc1", "claim": "trend-crypto", "stance": "SUPPORTS", "grade": "REAL", "source": "run41", "ts": "1"},
        {"session": "cloud2", "claim": "trend-crypto", "stance": "SUPPORTS", "grade": "REAL", "source": "run42", "ts": "1"},
        {"session": "pc3", "claim": "trend-crypto", "stance": "SUPPORTS", "grade": "REAL", "ts": "1"},
        {"session": "pc1", "claim": "pm-bias", "stance": "SUPPORTS", "grade": "IMAGINED", "ts": "1"},
        {"session": "pc1", "claim": "pm-bias", "stance": "REFUTES", "grade": "REAL", "ts": "2"},
        {"session": "a", "claim": "echo", "stance": "SUPPORTS", "grade": "REAL", "source": "same-blog", "ts": "1"},
        {"session": "b", "claim": "echo", "stance": "SUPPORTS", "grade": "REAL", "source": "same-blog", "ts": "1"},
        {"session": "c", "claim": "echo", "stance": "SUPPORTS", "grade": "REAL", "source": "same-blog", "ts": "1"},
        {"session": "x", "claim": "fight", "stance": "SUPPORTS", "grade": "REAL", "ts": "1"},
        {"session": "y", "claim": "fight", "stance": "REFUTES", "grade": "REAL", "ts": "1"},
        {"session": "z", "claim": "fake", "stance": "SUPPORTS", "grade": "FABRICATED", "ts": "1"},
    ]
    r = {x["claim"]: x for x in believe(posts)}
    ck("three independent REAL supports -> BELIEVED", r["trend-crypto"]["label"] == "BELIEVED" and r["trend-crypto"]["p"] > 0.9)
    ck("a session's later REFUTES replaces its earlier support", r["pm-bias"]["support"] == 0 and r["pm-bias"]["label"] == "OPEN")
    ck("three sessions citing one source are one voice (ECHO)", r["echo"]["support"] == 1.0 and "ECHO" in r["echo"]["label"])
    ck("equal REAL support and refute -> CONTESTED p=0.5", r["fight"]["label"] == "CONTESTED" and r["fight"]["p"] == 0.5)
    ck("FABRICATED carries no weight", r["fake"]["p"] == 0.5)
    txt = "FROM: pc-main\nCLAIM pm-calibrated: SUPPORTS [REAL: spine 10-13]\n---\nFROM: cloud-c3\nCLAIM pm-calibrated: SUPPORTS [0.6]\nCLAIM reversion: REFUTES [REAL: costs run]\n"
    tp = parse_text(txt)
    ck("text export parsed (3 claim lines, sources kept)", len(tp) == 3 and tp[0]["source"] == "spine 10-13" and tp[1]["session"] == "cloud-c3")
    tr = {x["claim"]: x for x in believe(tp)}
    ck("text grades weigh 1.0 + 0.6", tr["pm-calibrated"]["support"] == 1.6)
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "p.jsonl"
        p.write_text("\n".join(json.dumps(x) for x in posts), encoding="utf-8")
        ck("jsonl load", len(load(p)) == len(posts))
    return ok


def main(argv=None):
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("posts", nargs="?")
    ap.add_argument("--unit", type=float, default=1.0)
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args(argv)
    if a.selftest:
        return 0 if _selftest() else 1
    if not a.posts:
        ap.error("posts file is required")
    r = believe(load(a.posts), a.unit)
    if a.json:
        print(json.dumps(r, indent=1))
        return 0
    for x in r:
        print(f"{x['p']:.3f} {x['label']:<16} {x['claim']:<30} +{x['support']} -{x['refute']} "
              f"({x['sessions']} sessions, {x['voices']} independent voices)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
