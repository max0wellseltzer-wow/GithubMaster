"""knuth-plass-split: cut a long text into reader chunks the way TeX breaks a paragraph - optimally, not greedily.

Every line end is a possible break. A break costs a penalty by what follows it:
  before a markdown heading 0, after a blank line 10, after a line ending a JSON record / sentence 40, else 200.
A chunk's badness = 1000 * ((size - target) / target)^2, sizes in characters; a chunk over --max is forbidden
(unless one line alone is bigger). Dynamic programming over all break points (O(n * w) with a window cap) finds the
split with the least total badness + penalty. The greedy splitter (fill to target, cut at the next line) is scored
the same way for comparison.

python kp_split.py FILE [--target 40000] [--max 60000] [--json]      (prints the chunk plan: line ranges, sizes)
python kp_split.py --selftest
Read-only: it prints a plan; it does not write chunk files.
"""
import argparse, json, re, sys

HEADING = re.compile(r"^\s{0,3}#{1,6}\s")


def penalties(lines):
    pen = []
    for i in range(len(lines)):
        nxt = lines[i + 1] if i + 1 < len(lines) else ""
        cur = lines[i].rstrip("\r\n")
        if i + 1 == len(lines):
            pen.append(0)
        elif HEADING.match(nxt):
            pen.append(0)
        elif not cur.strip():
            pen.append(10)
        elif cur.rstrip().endswith(("}", ".", "!", "?", ":")):
            pen.append(40)
        else:
            pen.append(200)
    return pen


def badness(size, target):
    return 1000.0 * ((size - target) / target) ** 2


def plan(lines, target=40000, max_size=60000):
    n = len(lines)
    size = [0]
    for ln in lines:
        size.append(size[-1] + len(ln))
    pen = penalties(lines)
    INF = float("inf")
    best, back = [0.0] + [INF] * n, [0] * (n + 1)
    for j in range(1, n + 1):                      # chunk = lines[i:j]
        i = j - 1
        while i >= 0:
            s = size[j] - size[i]
            if s > max_size and j - i > 1:
                break
            c = best[i] + badness(s, target) + pen[j - 1]
            if c < best[j]:
                best[j], back[j] = c, i
            i -= 1
    cuts, j = [], n
    while j > 0:
        cuts.append((back[j], j))
        j = back[j]
    cuts.reverse()
    return cuts, best[n]


def greedy(lines, target=40000):
    cuts, start, s = [], 0, 0
    for j, ln in enumerate(lines, 1):
        s += len(ln)
        if s >= target:
            cuts.append((start, j))
            start, s = j, 0
    if start < len(lines):
        cuts.append((start, len(lines)))
    return cuts


def cost(lines, cuts, target):
    pen = penalties(lines)
    return sum(badness(sum(len(x) for x in lines[a:b]), target) + pen[b - 1] for a, b in cuts)


def _selftest():
    ok = True

    def ck(name, cond):
        nonlocal ok
        ok &= bool(cond)
        print(("PASS " if cond else "FAIL ") + name)

    sec = lambda k: [f"# Section {k}\n"] + [f"line {k}.{i} of some text that goes on\n" for i in range(4 + 3 * k)]
    lines = sum((sec(k) for k in range(6)), [])
    sz = sum(len(x) for x in lines)
    cuts, c = plan(lines, target=sz // 3, max_size=sz)
    ck("chunks cover every line exactly once", cuts[0][0] == 0 and cuts[-1][1] == len(lines) and all(a[1] == b[0] for a, b in zip(cuts, cuts[1:])))
    ck("every cut lands right before a heading", all(HEADING.match(lines[b]) for _, b in cuts[:-1]))
    ck("three chunks for target = 1/3", len(cuts) == 3)
    g = greedy(lines, target=sz // 3)
    ck("optimal plan costs no more than greedy", c <= cost(lines, g, sz // 3) + 1e-9)
    ck("greedy here cuts mid-section (the reason to use DP)", any(not HEADING.match(lines[b]) for _, b in g[:-1]))
    big = ["x" * 100 + "\n"] * 50
    cuts2, _ = plan(big, target=1000, max_size=1500)
    ck("max size respected", all(sum(len(x) for x in big[a:b]) <= 1500 for a, b in cuts2))
    ck("one oversized line still gets its own chunk", plan(["y" * 5000 + "\n", "z\n"], target=100, max_size=200)[0][0] == (0, 1))
    return ok


def main(argv=None):
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("file", nargs="?")
    ap.add_argument("--target", type=int, default=40000)
    ap.add_argument("--max", type=int, default=60000)
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args(argv)
    if a.selftest:
        return 0 if _selftest() else 1
    if not a.file:
        ap.error("FILE is required")
    with open(a.file, encoding="utf-8", errors="replace", newline="") as f:
        lines = f.readlines()
    cuts, c = plan(lines, a.target, a.max)
    g = greedy(lines, a.target)
    rows = [{"chunk": i + 1, "lines": f"{s + 1}-{e}", "chars": sum(len(x) for x in lines[s:e]),
             "starts_with": lines[s].strip()[:60]} for i, (s, e) in enumerate(cuts)]
    if a.json:
        print(json.dumps({"chunks": rows, "cost": c, "greedy_cost": cost(lines, g, a.target)}, indent=1))
        return 0
    for r in rows:
        print(f"chunk {r['chunk']:>3}  lines {r['lines']:<14} {r['chars']:>8} chars  | {r['starts_with']}")
    print(f"{len(cuts)} chunks, cost {c:.1f} (greedy would cost {cost(lines, g, a.target):.1f} in {len(g)} chunks)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
