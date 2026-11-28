#!/usr/bin/env python3
"""fz.py - pack notes into .fzm (fractal zip memory) and pick .brace thinking scaffolds.

Commands (run from repo root):
  pack SRC... -o OUT.fzm   build a .fzm from markdown/text files (lossless)
  peek F.fzm               print core only (L0 + L1): the cheap always-load part
  find F.fzm WORDS...      list L2 keys that match (search before load)
  get  F.fzm KEY...        print chosen L2 nodes, decoded
  unpack F.fzm DIR         rebuild every source file in DIR (round-trip)
  verify F.fzm             rebuild in memory, compare sha256 with stored
  measure F.fzm            bytes + est. tokens: all sources vs core load
  brace "TASK TEXT"        print best-matching .brace from braces/
  cards DIR -o OUT.fzm     one-line index of every SKILL.md under DIR (name: description)
  repack                   rebuild every pack listed in fractal-memory/packs.txt (no Claude needed)
Token counts are ESTIMATES (chars/4); count real ones with the API before quoting them.
"""
import hashlib, os, re, sys, collections

HERE = os.path.dirname(os.path.abspath(__file__))
TOK = lambda s: (len(s) + 3) // 4  # estimate only

def sha(s): return hashlib.sha256(s.encode()).hexdigest()[:16]

# ---------- split a file into sections (context-prefix-chunks: key = file>heading) ----------
def sections(path, text):
    parts, cur, head = [], [], "top"
    for line in text.splitlines(keepends=True):
        m = re.match(r"#{1,3} +(.+)", line)
        if m and cur:
            parts.append((head, "".join(cur))); cur = []
        if m: head = m.group(1).strip()
        cur.append(line)
    if cur: parts.append((head, "".join(cur)))
    base = os.path.basename(path)
    out, seen = [], collections.Counter()
    for h, body in parts:
        k = re.sub(r"[^a-z0-9]+", "-", f"{base}>{h}".lower()).strip("-")[:40]
        seen[k] += 1
        if seen[k] > 1: k += f"-{seen[k]}"
        out.append((k, body))
    return out

# ---------- zip layer: repeated phrases -> §n dictionary ----------
def build_dict(bodies, n=5, min_count=2, max_entries=400):
    cnt = collections.Counter()
    for b in bodies:
        w = b.split(" ")
        for i in range(len(w) - n + 1):
            g = " ".join(w[i:i + n])
            if "\n" not in g and "§" not in g and len(g) > 24: cnt[g] += 1
    picks, text = [], "\x00".join(bodies)
    for g, _ in sorted(cnt.items(), key=lambda x: -(len(x[0]) * x[1])):
        if len(picks) >= max_entries: break
        c = text.count(g); code = len(f"§{len(picks)}§")
        if c >= min_count and (len(g) - code) * c > len(g) + 8:  # keep only real byte wins
            picks.append(g); text = text.replace(g, "\x01")
    return picks

def enc(s, d):
    s = s.replace("§", "§§")
    for i, g in enumerate(d): s = s.replace(g, f"§{i}§")  # same order as build_dict
    return s

def dec(s, d):
    return re.sub(r"§(\d*)§", lambda m: d[int(m.group(1))] if m.group(1) else "§", s)

def esc(s): return s.replace("\\", "\\\\").replace("\n", "\\n")
def unesc(s): return re.sub(r"\\(.)", lambda m: "\n" if m.group(1) == "n" else m.group(1), s)

def first_line(body):
    for l in body.splitlines():
        l = l.strip("# -*>\t")
        if len(l) > 3: return l[:110]
    return ""

# ---------- pack ----------
def pack(srcs, out):
    files, store, alias = [], {}, {}
    for p in srcs:
        t = open(p, encoding="utf-8", newline="").read()
        keys = []
        for k, body in sections(p, t):
            h = sha(body)
            if h in alias:            # consolidation: identical section stored once
                keys.append(alias[h]); continue
            base, n = k, 1
            while k in store: n += 1; k = f"{base}~{n}"  # same file name + heading in another folder
            alias[h] = k; store[k] = body; keys.append(k)
        files.append((p, sha(t), keys))
    d = build_dict(list(store.values()))
    L = ["#FZM 1", "@L0 " + f"{len(files)} files, {len(store)} nodes. Load @L1; fetch @L2 by key with fz.py get."]
    for p, _, keys in files:
        L.append(f"@L1 {os.path.basename(p)}: " + " | ".join(first_line(store[k]) for k in keys[:6] if first_line(store[k])))
    for i, g in enumerate(d): L.append(f"@D {i} {esc(g)}")
    idx = {k: i for i, k in enumerate(store)}
    for p, h, keys in files: L.append(f"@SRC {h} {p} :: {' '.join(str(idx[k]) for k in keys)}")
    txt = "\n".join(L) + "\n"
    for k, body in store.items():  # raw block, length-prefixed: no escaping cost
        e = enc(body, d); txt += f"@L2 {k} {len(e)}\n{e}\n"
    open(out, "w", encoding="utf-8", newline="").write(txt)
    print(f"packed {len(files)} files -> {out}  nodes={len(store)} dict={len(d)}")

# ---------- read ----------
def load(f):
    r = {"L0": [], "L1": [], "D": [], "SRC": [], "L2": {}}
    t = open(f, encoding="utf-8", newline="").read(); i = 0
    while i < len(t):
        j = t.find("\n", i); j = len(t) if j < 0 else j; line = t[i:j]; i = j + 1
        if line.startswith("@L2 "):
            k, n = line[4:].rsplit(" ", 1); n = int(n)
            r["L2"][k] = t[i:i + n]; i += n + 1; continue
        if line.startswith("@L0 "): r["L0"].append(line[4:])
        elif line.startswith("@L1 "): r["L1"].append(line[4:])
        elif line.startswith("@D "): r["D"].append(unesc(line[3:].split(" ", 1)[1]))
        elif line.startswith("@SRC "):
            h, rest = line[5:].split(" ", 1); p, ks = rest.split(" :: ")
            r["SRC"].append((h, p, ks.split()))
    return r

def node(r, k): return dec(r["L2"][k], r["D"])
def rebuild(r):
    ks_all = list(r["L2"])
    return [(p, h, "".join(node(r, ks_all[int(k)]) for k in ks)) for h, p, ks in r["SRC"]]

def main(a):
    if not a or a[0] in ("-h", "--help"): print(__doc__); return 0
    c = a[0]
    if c == "pack":
        i = a.index("-o"); o = a[i + 1]; srcs = a[1:i] + a[i + 2:]  # files may sit on either side of -o
        pack(srcs, o); return 0
    if c == "brace": return brace(" ".join(a[1:]))
    if c == "cards": return cards(a[1], a[a.index("-o") + 1])
    if c == "repack": return repack()
    r = load(a[1])
    if c == "peek": print("\n".join(r["L0"] + r["L1"]))
    elif c == "find":
        w = [x.lower() for x in a[2:]]
        hits = sorted(((sum(2 * (x in k.lower()) + (x in node(r, k).lower()) for x in w), k) for k in r["L2"]), reverse=True)
        for s, k in hits[:10]:
            if s: print(f"{s}  {k}")
    elif c == "get":
        for k in a[2:]: print(node(r, k) if k in r["L2"] else f"NO KEY {k}")
    elif c == "unpack":
        for p, _, t in rebuild(r):
            dst = os.path.join(a[2], p); os.makedirs(os.path.dirname(dst) or ".", exist_ok=True)
            open(dst, "w", encoding="utf-8").write(t)
        print("unpacked to", a[2])
    elif c == "verify" and not r["SRC"]: print("INDEX (cards, no sources to verify)")
    elif c == "verify":
        bad = [p for p, h, t in rebuild(r) if sha(t) != h]
        print("VERIFY OK" if not bad else "VERIFY FAIL: " + ", ".join(bad)); return 2 if bad else 0
    elif c == "measure" and not r["SRC"]:
        print(f"index   : {os.path.getsize(a[1]):>8} bytes, {len(r['L2'])} cards. Load with find+get, never whole.")
    elif c == "measure":
        full = "".join(t for _, _, t in rebuild(r)); core = "\n".join(r["L0"] + r["L1"])
        fz = open(a[1], encoding="utf-8").read()
        print(f"sources : {len(full):>8} bytes ~{TOK(full):>7} tok (est)")
        print(f".fzm all: {len(fz):>8} bytes ~{TOK(fz):>7} tok (est)  {100-100*len(fz)//max(1,len(full))}% smaller")
        print(f"core    : {len(core):>8} bytes ~{TOK(core):>7} tok (est)  {100-100*len(core)//max(1,len(full))}% smaller")
    else: print(__doc__); return 1
    return 0

# ---------- skill cards: search 1000s of skills without opening folders ----------
def cards(root, out):
    rows = []
    for dp, dn, fn in os.walk(root):
        dn[:] = [d for d in dn if not d.startswith((".", "_", "2026-"))]
        if "SKILL.md" not in fn: continue
        t = open(os.path.join(dp, "SKILL.md"), encoding="utf-8", errors="replace").read(4000)
        m = re.search(r"^description:\s*(.+)$", t, re.M)
        name = os.path.basename(dp); desc = (m.group(1).strip() if m else first_line(t))[:220]
        rows.append((name, f"{desc}\n  -> {os.path.relpath(dp)}/SKILL.md\n"))
    rows.sort()
    txt = "#FZM 1\n@L0 skill cards: " + f"{len(rows)} skills from {root}. Index only (not lossless). fz.py find THIS.fzm WORDS, then open the -> path.\n"
    txt += "".join(f"@L2 {k} {len(v)}\n{v}\n" for k, v in rows)
    open(out, "w", encoding="utf-8", newline="").write(txt)
    print(f"cards: {len(rows)} skills -> {out}"); return 0

def repack():
    cfg = os.path.join(HERE, "packs.txt"); root = os.path.dirname(HERE); import glob
    for line in open(cfg, encoding="utf-8"):
        line = line.split("#", 1)[0].split()
        if not line: continue
        out, kind, pats = os.path.join(HERE, "packs", line[0]), line[1], line[2:]
        os.makedirs(os.path.dirname(out), exist_ok=True)
        if kind == "cards": cards(os.path.join(root, pats[0]), out); continue
        srcs = sorted({f for p in pats for f in glob.glob(os.path.join(root, p), recursive=True) if os.path.isfile(f)})
        cwd = os.getcwd(); os.chdir(root)
        try: pack([os.path.relpath(f, root) for f in srcs], out)
        finally: os.chdir(cwd)
    return 0

# ---------- .brace: thinking scaffolds ----------
def brace(task):
    d = os.path.join(HERE, "braces"); t = set(re.findall(r"[a-z]+", task.lower())); best = (0, None, "")
    for f in sorted(os.listdir(d)):
        if not f.endswith(".brace"): continue
        txt = open(os.path.join(d, f), encoding="utf-8").read()
        m = re.search(r"^@when (.+)$", txt, re.M)
        s = len(t & set(m.group(1).lower().split())) if m else 0
        if s > best[0]: best = (s, f, txt)
    if not best[1]: print("NO BRACE - think normally, then write one if the task repeats."); return 1
    print(f"# {best[1]} (score {best[0]})\n{best[2]}"); return 0

if __name__ == "__main__": sys.exit(main(sys.argv[1:]))
