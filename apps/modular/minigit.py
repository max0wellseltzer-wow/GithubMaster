"""A small git, for a page that has none: commits, branches, logs, diffs, blame, worktrees and pushes between folders,
answered in git's own formats. It keeps its history in <git dir>/mini.json. Used only where GHM's programs ask git
something; it covers what they ask, not all of git, and says so with exit code 129 for anything else."""
import calendar, difflib, fnmatch, hashlib, json, os, re, shutil, time

ME = ("you", "you@example.com")


class Fail(Exception):
    def __init__(self, text="", rc=128): super().__init__(text); self.rc = rc


def find(cwd):
    d = os.path.realpath(cwd)
    if not os.path.isdir(d): raise Fail(f"fatal: cannot change to '{cwd}': No such file or directory")
    while True:
        g = os.path.join(d, ".git")
        if os.path.isdir(g): return d, g
        if os.path.isfile(g): return d, open(g).read().split(": ", 1)[1].strip()
        if os.path.isfile(os.path.join(d, "mini.json")): return None, d
        up = os.path.dirname(d)
        if up == d: raise Fail("fatal: not a git repository (or any of the parent directories): .git")
        d = up


def stamp(text):
    """(seconds, zone) from the date forms git takes."""
    text = str(text).strip(); m = re.fullmatch(r"@?(\d{9,})(?:\s*([+-]\d{4}))?", text)
    if m: return int(m.group(1)), m.group(2) or "+0000"
    m = re.match(r"(\d{4})-(\d\d)-(\d\d)(?:[T ](\d\d):(\d\d)(?::(\d\d))?)?(?:\.\d+)?\s*(Z|[+-]\d\d:?\d\d)?", text)
    if not m: return int(time.time()), "+0000"
    z = (m.group(7) or "Z").replace("Z", "+0000").replace(":", "")
    n = calendar.timegm((int(m[1]), int(m[2]), int(m[3]), int(m[4] or 0), int(m[5] or 0), int(m[6] or 0)))
    return n - (1 if z[0] == "+" else -1) * (int(z[1:3]) * 3600 + int(z[3:]) * 60), z


def ago(text):
    m = re.match(r"(\d+)[ .](second|minute|hour|day|week|month|year)s?", str(text))
    if m: return time.time() - int(m[1]) * {"second": 1, "minute": 60, "hour": 3600, "day": 86400, "week": 604800, "month": 2592000, "year": 31536000}[m[2]]
    return stamp(text)[0]


def date(t, z, how):
    off = (1 if z[0] == "+" else -1) * (int(z[1:3]) * 3600 + int(z[3:]) * 60); g = time.gmtime(t + off); iso = z[:3] + ":" + z[3:]
    if how == "short": return time.strftime("%Y-%m-%d", g)
    if how == "iso-strict": return time.strftime("%Y-%m-%dT%H:%M:%S", g) + ("Z" if z == "+0000" else iso)
    if how == "iso": return time.strftime("%Y-%m-%d %H:%M:%S ", g) + z
    if how == "unix": return str(t)
    if how == "relative": d = max(0, int((time.time() - t) / 86400)); return f"{d} days ago"
    if how.startswith("format:"): return time.strftime(how[7:], g)
    return time.strftime("%a %b ", g) + str(g.tm_mday) + time.strftime(" %H:%M:%S %Y ", g) + z


class Git:
    def __init__(self, cwd, env):
        self.cwd, self.env = os.path.realpath(cwd), env
        self.top, self.dir = find(cwd)
        c = os.path.join(self.dir, "commondir"); self.common = open(c).read().strip() if os.path.isfile(c) else self.dir
        try: self.s = json.load(open(os.path.join(self.common, "mini.json")))
        except (OSError, ValueError): self.s = {"commits": {}, "blobs": {}, "refs": {}, "config": {}, "trees": {}}
        self.w = self.s["trees"].setdefault(self.dir, {"index": {}, "last": ""})
        self.other = env.get("GIT_INDEX_FILE", "")      # an index of its own, so the owner's stays as it was
        if self.other:
            try: self.w = json.load(open(os.path.join(cwd, self.other)))
            except (OSError, ValueError): self.w = {"index": {}, "last": ""}
        self.at = cwd

    def save(self):
        if self.other:
            with open(os.path.join(self.at, self.other), "w") as f: json.dump(self.w, f)
        with open(os.path.join(self.common, "mini.json"), "w") as f: json.dump(self.s, f)

    # -- what is where
    def head(self):
        t = open(os.path.join(self.dir, "HEAD")).read().strip()
        return t[5:] if t.startswith("ref: ") else None

    def set_head(self, t):
        with open(os.path.join(self.dir, "HEAD"), "w") as f: f.write(t + "\n")

    def sha(self): 
        h = self.head(); return self.s["refs"].get(h) if h else open(os.path.join(self.dir, "HEAD")).read().strip()

    def move(self, sha):
        h = self.head()
        if h: self.s["refs"][h] = sha
        else: self.set_head(sha)

    def rev(self, name, quiet=False):
        if name.endswith("^{commit}"): name = name[:-9]
        m = re.fullmatch(r"(.+?)((?:[~^]\d*)*)", name); base, ups = m[1], re.findall(r"([~^])(\d*)", m[2]); r = self.s["refs"]
        if base in ("HEAD", "@"): sha = self.sha()
        elif base == "FETCH_HEAD": sha = self.s.get("fetched")
        elif base == "ORIG_HEAD": sha = self.s.get("orig")
        else:
            sha = next((r[p + base] for p in ("", "refs/", "refs/tags/", "refs/heads/", "refs/remotes/") if p + base in r), None)
            if not sha and re.fullmatch(r"[0-9a-f]{4,40}", base): sha = next((c for c in self.s["commits"] if c.startswith(base)), None)
        for k, n in ups:
            n = int(n) if n else 1
            for _ in range(n if k == "~" else 1):
                ps = self.s["commits"][sha]["p"] if sha else []; i = n - 1 if k == "^" else 0; sha = ps[i] if len(ps) > i else None
        if not sha: raise Fail("" if quiet else f"fatal: ambiguous argument '{name}': unknown revision or path not in the working tree.", 1 if quiet else 128)
        return sha

    def tree(self, sha): return self.s["commits"][sha]["t"] if sha else {}

    def text(self, blob): return self.s["blobs"][blob]

    def blob(self, text): h = hashlib.sha1(f"blob {len(text)}\0{text}".encode("utf-8", "surrogateescape")).hexdigest(); self.s["blobs"][h] = text; return h

    def disk(self, p):
        try:
            with open(os.path.join(self.top, p), "rb") as f: return f.read().decode("utf-8", "surrogateescape")
        except (OSError, TypeError): return None

    def ignored(self, p):
        pats = []
        for f, base in [(os.path.join(self.common, "info", "exclude"), "")] + [(os.path.join(self.top, d, ".gitignore"), d) for d in self.ups(p)]:
            try: pats += [(l.strip(), base) for l in open(f, encoding="utf-8") if l.strip() and l[0] != "#"]
            except OSError: pass
        hit = False
        for pat, base in pats:
            no = pat[0] == "!"; pat = pat.lstrip("!"); q = p[len(base) + 1:] if base else p; only = pat.endswith("/"); pat = pat.rstrip("/"); parts = q.split("/")
            if "/" in pat: ok = any(fnmatch.fnmatch("/".join(parts[:i]), pat.lstrip("/")) for i in range(1, len(parts) + (0 if only else 1)))
            else: ok = any(fnmatch.fnmatch(x, pat) for x in (parts[:-1] if only else parts))
            if ok: hit = not no
        return hit

    def ups(self, p): out = [""]; [out.append("/".join(p.split("/")[:i])) for i in range(1, len(p.split("/")))]; return out

    def files(self):
        out = []
        for d, ds, fs in os.walk(self.top):
            ds[:] = sorted(x for x in ds if x != ".git" and not (d != self.top and os.path.exists(os.path.join(d, x, ".git"))) and not os.path.exists(os.path.join(d, x, ".git")))
            out += [os.path.relpath(os.path.join(d, f), self.top) for f in fs if f != ".git"]
        return sorted(out)

    def rel(self, p):
        q = os.path.normpath(os.path.join(self.cwd, p)); t = self.top or ""
        q = os.path.join(os.path.realpath(os.path.dirname(q)), os.path.basename(q)) if q != t else q
        if q != t and not q.startswith(t + "/"): raise Fail(f"fatal: {p}: '{p}' is outside repository at '{t}'")
        return "" if q == t else q[len(t) + 1:]

    def match(self, names, specs):
        if not specs: return list(names)
        out = set()
        for s in specs:
            if s.startswith(":(exclude)") or s.startswith(":!"): out -= set(self.match(names, [s.split(")")[-1] if ")" in s else s[2:]])); continue
            if s.startswith(":(") and ")" in s: s = s.split(")", 1)[1]
            r = self.rel(s) if not any(c in s for c in "*?[") else s
            out |= {n for n in names if r == "" or n == r or n.startswith(r.rstrip("/") + "/") or (any(c in r for c in "*?[") and (fnmatch.fnmatch(n, r) or r.startswith("**/") and fnmatch.fnmatch(n, r[3:])))}
        return [n for n in names if n in out]

    # -- history
    def reach(self, shas):
        seen, todo = set(), [s for s in shas if s]
        while todo:
            s = todo.pop()
            if s not in seen: seen.add(s); todo += self.s["commits"][s]["p"]
        return seen

    def base(self, a, b):
        ra = self.reach([a]); todo = [b]; seen = set()
        while todo:
            todo.sort(key=lambda s: -self.s["commits"][s]["n"]); s = todo.pop(0)
            if s in ra: return s
            if s not in seen: seen.add(s); todo += self.s["commits"][s]["p"]
        return None

    def span(self, revs):
        want, drop = [], []
        for r in revs:
            if r == "--all": want += list(self.s["refs"].values())
            elif "..." in r: a, b = (self.rev(x or "HEAD") for x in r.split("...")); want += [a, b]; drop.append(self.base(a, b))
            elif ".." in r: a, b = r.split(".."); drop.append(self.rev(a or "HEAD")); want.append(self.rev(b or "HEAD"))
            elif r[0] == "^": drop.append(self.rev(r[1:]))
            else: want.append(self.rev(r))
        return want or [self.rev("HEAD")], drop

    def changes(self, a, b, specs=()):
        """[(status, path, old text, new text)] between two trees {path: blob}."""
        out = []
        for p in self.match(sorted(set(a) | set(b)), specs):
            if a.get(p) != b.get(p): out.append(("A" if p not in a else "D" if p not in b else "M", p, self.text(a[p]) if p in a else None, self.text(b[p]) if p in b else None))
        return out

    def patch(self, ch, ctx=3):
        out = []
        for st, p, a, b in ch:
            out.append(f"diff --git a/{p} b/{p}")
            if st == "A": out.append("new file mode 100644")
            if st == "D": out.append("deleted file mode 100644")
            out.append(f"index {hashlib.sha1((a or '').encode('utf-8', 'surrogateescape')).hexdigest()[:7]}..{hashlib.sha1((b or '').encode('utf-8', 'surrogateescape')).hexdigest()[:7]}" + (" 100644" if st == "M" else ""))
            d = list(difflib.unified_diff((a or "").splitlines(), (b or "").splitlines(), "/dev/null" if st == "A" else "a/" + p, "/dev/null" if st == "D" else "b/" + p, n=ctx, lineterm=""))
            out += d
        return out

    def counts(self, a, b):
        add = rem = 0
        for l in list(difflib.unified_diff((a or "").splitlines(), (b or "").splitlines(), lineterm="", n=0))[2:]: add += l[0] == "+"; rem += l[0] == "-"
        return add, rem

    def shown(self, ch, o):
        if o.get("raw"):
            h = lambda t: "0" * 40 if t is None else self.blob(t); w = 40 if o.get("no-abbrev") else 7
            return [f":{'000000' if a is None else '100644'} {'000000' if b is None else '100644'} {h(a)[:w]} {h(b)[:w]} {st}\t{p}" for st, p, a, b in ch]
        if o.get("numstat"): return ["{}\t{}\t{}".format(*self.counts(a, b), p) for _, p, a, b in ch]
        if o.get("shortstat") or o.get("stat"):
            n = [(p, *self.counts(a, b)) for _, p, a, b in ch]; w = max([len(p) for p, *_ in n] or [0])
            rows = [] if o.get("shortstat") else [f" {p.ljust(w)} | {x + y} {'+' * min(x, 30)}{'-' * min(y, 30)}" for p, x, y in n]
            A, D = sum(x for _, x, _ in n), sum(y for _, _, y in n)
            return rows + ([f" {len(n)} file{'s' * (len(n) != 1)} changed" + (f", {A} insertion{'s' * (A != 1)}(+)" if A or not D else "") + (f", {D} deletion{'s' * (D != 1)}(-)" if D else "")] if n else [])
        if o.get("name-status"): return [s + ("\0" if o.get("z") else "\t") + p for s, p, *_ in ch]
        if o.get("name-only"): return [p for _, p, *_ in ch]
        return self.patch(ch, int(o.get("U", 3)))

    def line(self, sha, fmt, how="default"):
        c = self.s["commits"][sha]; subj, _, body = c["m"].partition("\n"); body = body.strip("\n"); names = [n for n, s in self.s["refs"].items() if s == sha]; h = self.head()
        deco = ", ".join((["HEAD -> " + h[11:]] if h in names else ["HEAD"] if sha == self.sha() else []) + [("tag: " + n[10:]) if n.startswith("refs/tags/") else n.split("/", 2)[2] for n in names if n != h])
        a, z = c["a"]; b, y = c["c"]
        d = {"H": sha, "h": sha[:7], "s": subj, "b": body + ("\n" if body else ""), "B": c["m"].rstrip("\n") + "\n", "an": c["who"][0], "ae": c["who"][1], "cn": c["who"][0], "ce": c["who"][1], "at": str(a), "ct": str(b), "as": date(a, z, "short"), "cs": date(b, y, "short"),
             "aI": date(a, z, "iso-strict"), "cI": date(b, y, "iso-strict"), "ai": date(a, z, "iso"), "ci": date(b, y, "iso"), "ad": date(a, z, how), "cd": date(b, y, how), "ar": date(a, z, "relative"), "cr": date(b, y, "relative"), "P": " ".join(c["p"]), "p": " ".join(x[:7] for x in c["p"]),
             "T": hashlib.sha1(json.dumps(c["t"], sort_keys=True).encode()).hexdigest(), "D": deco, "d": f" ({deco})" if deco else "", "n": "\n", "%": "%", "S": "", "N": "", "e": ""}
        def one(m):
            t = m.group(0)[1:]
            if t[0] == "x": return chr(int(t[1:3], 16))
            if t[0] == "C": return ""
            if t.startswith("(trailers"): return ""
            return d.get(t, "%" + t)
        return re.sub(r"%(?:x[0-9a-fA-F]{2}|C\([^)]*\)|C(?:reset|red|green|blue|yellow)|\(trailers[^)]*\)|a[neItdisr]|c[neItdisr]|[HhsbBPpTDdnSNe%])", one, fmt)

    def commit(self, tree, parents, msg):
        now = int(time.time()); a = stamp(self.env.get("GIT_AUTHOR_DATE", now)); c = stamp(self.env.get("GIT_COMMITTER_DATE", now)); n = len(self.s["commits"])
        cfg = self.s["config"]; who = [self.env.get("GIT_AUTHOR_NAME") or cfg.get("user.name") or ME[0], self.env.get("GIT_AUTHOR_EMAIL") or cfg.get("user.email") or ME[1]]
        row = {"t": tree, "p": parents, "m": msg.strip("\n"), "a": a, "c": c, "who": who, "n": n}
        sha = hashlib.sha1(json.dumps(row, sort_keys=True).encode("utf-8", "surrogateescape")).hexdigest(); self.s["commits"][sha] = row; return sha

    def lay(self, new, old):
        """Move the working files from one tree to another."""
        for p in old:
            if p not in new and os.path.exists(os.path.join(self.top, p)):
                os.remove(os.path.join(self.top, p)); d = os.path.dirname(p)
                while d and not os.listdir(os.path.join(self.top, d)): os.rmdir(os.path.join(self.top, d)); d = os.path.dirname(d)
        for p, b in new.items():
            if old.get(p) != b or not os.path.exists(os.path.join(self.top, p)): self.write(p, self.text(b))

    def write(self, p, text):
        q = os.path.join(self.top, p); os.makedirs(os.path.dirname(q), exist_ok=True)
        with open(q, "wb") as f: f.write(text.encode("utf-8", "surrogateescape"))

    # -- commands: each returns text, or (text, code)
    def do_config(self, a):
        a = [x for x in a if x not in ("--local", "--global", "--type=bool", "--bool", "--system")]; c = self.s["config"]
        if a and a[0] in ("--get", "--get-all"): return (c[a[1]] + "\n", 0) if a[1] in c else ("", 1)
        if a and a[0] in ("--unset", "--unset-all"): return "", 0 if c.pop(a[1], None) is not None else 5
        if a and a[0] in ("--list", "-l"): return "".join(f"{k}={v}\n" for k, v in c.items())
        if a and a[0] == "--add": a = a[1:]
        if len(a) == 1: return (c[a[0]] + "\n", 0) if a[0] in c else ("", 1)
        c[a[0]] = a[1]; return ""

    def do_add(self, a):
        every = any(x in ("-A", "--all", "-u") for x in a); force = "-f" in a or "--force" in a; specs = [x for x in a if x[0] != "-"]
        idx, have = self.w["index"], [f for f in self.files() if f in self.w["index"] or force or not self.ignored(f)]
        if not specs and not every: return ""
        for s in specs:
            if not self.match(set(have) | set(idx), [s]) and not os.path.isdir(os.path.join(self.cwd, s)): raise Fail(f"fatal: pathspec '{s}' did not match any files")
        for f in self.match(have, specs):
            if "-u" in a and f not in idx: continue
            idx[f] = self.blob(self.disk(f))
        for f in self.match(list(idx), specs):
            if self.disk(f) is None: del idx[f]
        self.w["conflict"] = [x for x in self.w.get("conflict", []) if x not in self.match(list(idx), specs)]; return ""

    def do_rm(self, a):
        for f in self.match(list(self.w["index"]), [x for x in a if x[0] != "-"]):
            del self.w["index"][f]
            if "--cached" not in a and self.disk(f) is not None: os.remove(os.path.join(self.top, f))
        return ""

    def do_mv(self, a):
        s, d = [x for x in a if x[0] != "-"]; r, q = self.rel(s), self.rel(d)
        if os.path.isdir(os.path.join(self.top, q)): q += "/" + os.path.basename(r)
        self.write(q, self.disk(r)); os.remove(os.path.join(self.top, r)); self.w["index"][q] = self.w["index"].pop(r); return ""

    def do_commit(self, a):
        msg, every, amend, empty, i, only = [], False, False, False, 0, []
        while i < len(a):
            x = a[i]
            if re.fullmatch(r"-[a-zA-Z]+", x):
                every |= "a" in x
                if x[-1] == "m": i += 1; msg.append(a[i])
                if x[-1] == "F": i += 1; msg.append(open(os.path.join(self.cwd, a[i]), encoding="utf-8").read())
            elif x == "--message": i += 1; msg.append(a[i])
            elif x.startswith("--message="): msg.append(x[10:])
            elif x.startswith("--file="): msg.append(open(os.path.join(self.cwd, x[7:]), encoding="utf-8").read())
            elif x.startswith("--date="): self.env = {**self.env, "GIT_AUTHOR_DATE": x[7:]}
            elif x == "--all": every = True
            elif x == "--amend": amend = True
            elif x == "--allow-empty": empty = True
            elif x[0] != "-": only.append(x)
            i += 1
        idx = self.w["index"]
        if every:
            for f in list(idx):
                t = self.disk(f)
                if t is None: del idx[f]
                else: idx[f] = self.blob(t)
        if only: self.do_add(only)
        if self.w.get("conflict") and not every: raise Fail("error: Committing is not possible because you have unmerged files.")
        now = self.sha(); par = self.s["commits"][now]["p"] if amend else [now] if now else []; other = self.w.pop("merging", None)
        if other: par = par + [other]
        if not msg and not amend and not other and "--no-edit" not in a: raise Fail("Aborting commit due to empty commit message.", 1)
        if not empty and not amend and not other and idx == self.tree(now): return "nothing to commit, working tree clean\n", 1
        text = "\n\n".join(msg) or (self.s["commits"][now]["m"] if amend else self.w.pop("mergemsg", "Merge"))
        sha = self.commit(dict(idx), par, text); self.move(sha); self.w["conflict"] = []
        return "" if any(re.fullmatch(r"-[a-z]*q[a-z]*|--quiet", x) for x in a) else f"[{(self.head() or 'HEAD').split('/', 2)[-1]} {sha[:7]}] {text.splitlines()[0]}\n"

    def opts(self, a, take=("n", "S", "G", "U", "L")):
        """Splits git-log style words into options, revisions and paths."""
        o, revs, specs, i, cut = {"grep": []}, [], [], 0, False
        while i < len(a):
            x = a[i]
            if cut: specs.append(x)
            elif x == "--": cut = True
            elif re.fullmatch(r"-\d+", x): o["n"] = int(x[1:])
            elif x == "-n" or x == "--max-count": i += 1; o["n"] = int(a[i])
            elif re.fullmatch(r"-n\d+", x): o["n"] = int(x[2:])
            elif x == "-L": i += 1; o["L"] = a[i]
            elif x.startswith("--"):
                k, eq, v = x[2:].partition("=")
                if not eq and k in ("since", "until", "after", "before", "author", "grep", "format", "date", "pretty"): i += 1; v, eq = a[i], "="
                if k == "grep": o["grep"].append(v)
                elif k == "max-count": o["n"] = int(v)
                elif k == "not": pass
                else: o[k] = v if eq else True
                if k == "all": revs.append("--all")
            elif re.fullmatch(r"-U\d+", x): o["U"] = x[2:]; o["p"] = True
            elif x[0] == "-" and len(x) > 1:
                if x[1] in "SG": o[x[1]] = x[2:] or a[i + 1]; i += not x[2:]
                else:
                    for c in x[1:]: o[c] = True
            else:
                try: self.span([x]); revs.append(x)
                except (Fail, KeyError, ValueError):
                    if os.path.exists(os.path.join(self.cwd, x)) or any(c in x for c in "*?"): specs.append(x)
                    else: raise Fail(f"fatal: ambiguous argument '{x}': unknown revision or path not in the working tree.")
            i += 1
        return o, revs, specs

    def walk(self, o, revs, specs):
        want, drop = self.span(revs); C = self.s["commits"]
        if o.get("first-parent"):
            ids, s = [], want[0]; gone = self.reach(drop)
            while s and s not in gone: ids.append(s); s = (C[s]["p"] or [None])[0]
        else: ids = sorted(self.reach(want) - self.reach(drop), key=lambda s: (-C[s]["c"][0], -C[s]["n"]))
        if o.get("topo-order"):        # no parent before its children, and one branch at a time
            left, inside, ready, ids = {}, set(ids), [], []
            for s in inside: left.update({p: left.get(p, 0) + 1 for p in C[s]["p"]})
            ready = sorted((s for s in inside if not left.get(s)), key=lambda s: (C[s]["c"][0], C[s]["n"]))
            while ready:
                s = ready.pop(); ids.append(s)
                for p in reversed(C[s]["p"]):
                    left[p] -= 1
                    if not left[p] and p in inside: ready.append(p)
        out, follow = [], None
        if o.get("follow") and specs: follow = self.rel(specs[0])
        for s in ids:
            c = C[s]; par = c["p"][0] if c["p"] else None
            if o.get("no-merges") and len(c["p"]) > 1 or o.get("merges") and len(c["p"]) < 2: continue
            if (x := o.get("since") or o.get("after")) and c["c"][0] < ago(x): continue
            if (x := o.get("until") or o.get("before")) and c["c"][0] > ago(x): continue
            if o.get("author") and o["author"].lower() not in " ".join(c["who"]).lower(): continue
            if o["grep"] and not any(re.search(g if not o.get("F") and not o.get("fixed-strings") else re.escape(g), c["m"], re.I if o.get("i") or o.get("regexp-ignore-case") else 0) for g in o["grep"]): continue
            ch = None
            if specs or o.get("S") or o.get("G") or o.get("diff-filter"):
                if len(c["p"]) > 1 and not o.get("first-parent") and not o.get("m"): continue
                ch = self.changes(self.tree(par), c["t"]) 
                if follow:
                    ch = [x for x in ch if x[1] == follow]
                    if ch and ch[0][0] == "A":
                        old = next((p for p, b in self.tree(par).items() if p not in c["t"] and (b == c["t"][follow] or difflib.SequenceMatcher(None, self.text(b), ch[0][3]).ratio() > .5)), None)
                        if old: follow = old
                elif specs: ok = set(self.match([x[1] for x in ch], specs)); ch = [x for x in ch if x[1] in ok]
                if o.get("S"): ch = [x for x in ch if (x[2] or "").count(o["S"]) != (x[3] or "").count(o["S"])]
                if o.get("diff-filter"): ch = [x for x in ch if x[0] in o["diff-filter"]]
                if not ch: continue
            out.append((s, ch))
        if (n := o.get("skip")): out = out[int(n):]
        if o.get("n"): out = out[:o["n"]]
        return out[::-1] if o.get("reverse") else out

    def do_log(self, a, show=False):
        o, revs, specs = self.opts(a)
        if not self.sha() and not revs: raise Fail(f"fatal: your current branch '{(self.head() or '').split('/', 2)[-1]}' does not have any commits yet")
        diffs = any(o.get(k) for k in ("p", "patch", "u", "numstat", "stat", "shortstat", "name-only", "name-status", "raw")) or show and not (o.get("s") or o.get("no-patch"))
        rows = [(self.rev(r), None) for r in (revs or ["HEAD"])] if show else self.walk(o, revs, specs)
        fmt = o.get("format", o.get("pretty", "%h%d %s" if o.get("oneline") else None)); sep = False
        if fmt is True: fmt = ""
        if isinstance(fmt, str) and fmt.startswith("format:"): fmt, sep = fmt[7:], True
        elif isinstance(fmt, str) and fmt.startswith("tformat:"): fmt = fmt[8:]
        elif fmt == "oneline": fmt = "%H %s"
        out = []
        for s, ch in rows:
            c = self.s["commits"][s]; how = o.get("date", "default"); how = "default" if how is True else how
            if fmt is None: t = f"commit {s}\n" + (f"Merge: {' '.join(p[:7] for p in c['p'])}\n" if len(c["p"]) > 1 else "") + f"Author: {c['who'][0]} <{c['who'][1]}>\nDate:   {date(*c['a'], how)}\n\n" + "\n".join("    " + l for l in c["m"].splitlines()) + "\n"
            else: t = self.line(s, fmt, how) + ("\n" if fmt != "" and not (o.get("z") and not diffs) else "")
            if diffs and (len(c["p"]) < 2 or o.get("first-parent") or o.get("m")):
                if ch is None: ch = self.changes(self.tree(c["p"][0] if c["p"] else None), c["t"], specs)
                d = self.shown(ch, o)
                if d: t += ("\n" if t.strip("\n") or fmt is None else "") + ("\0" if o.get("z") else "\n").join(d) + ("\0" if o.get("z") else "\n")
            out.append(t)
        return ("\n" if fmt is None else "\0" if o.get("z") and not diffs else "").join(out)

    def do_show(self, a):
        x = next((x for x in a if x[0] != "-" and ":" in x and not x.startswith(":(")), None)
        if x:
            r, p = x.split(":", 1); t = self.w["index"] if not r else self.tree(self.rev(r)); p = self.rel(p) if p.startswith("./") else p
            if p not in t:
                kids = sorted({k[len(p.rstrip("/")) + 1:].split("/")[0] for k in t if not p or k.startswith(p.rstrip("/") + "/")})
                if kids: return f"tree {x}\n\n" + "\n".join(kids) + "\n"
                raise Fail(f"fatal: path '{p}' does not exist in '{r}'")
            return self.text(t[p])
        return self.do_log(a, True)

    def do_diff(self, a):
        o, revs, specs = self.opts(a); idx = self.w["index"]
        disk = lambda: {f: self.blob(t) for f in idx if (t := self.disk(f)) is not None}
        if o.get("diff-filter") == "U": return "".join(x + "\n" for x in self.w.get("conflict", []))
        if len(revs) == 1 and ".." in revs[0]:
            m = "..." in revs[0]; p, q = (self.rev(x or "HEAD") for x in revs[0].split("..." if m else "..")); A, B = self.tree(self.base(p, q) if m else p), self.tree(q)
        elif len(revs) == 2: A, B = self.tree(self.rev(revs[0])), self.tree(self.rev(revs[1]))
        elif o.get("cached") or o.get("staged"): A, B = self.tree(self.rev(revs[0]) if revs else self.sha()), idx
        elif revs: A, B = self.tree(self.rev(revs[0])), disk()
        else: A, B = idx, disk()
        ch = self.changes(A, B, specs)
        if o.get("diff-filter"): f = o["diff-filter"]; ch = [x for x in ch if (x[0] in f if f.isupper() else x[0].lower() not in f)]
        if o.get("quiet"): return "", int(bool(ch))
        z = o.get("z"); r = self.shown(ch, o); return (("\0" if z else "\n").join(r) + ("\0" if z else "\n") if r else ""), int(bool(ch) and bool(o.get("exit-code")))

    def do_diff_tree(self, a):
        revs = [x for x in a if x[0] != "-"]; q = self.rev(revs[-1]); ps = self.s["commits"][q]["p"]
        A = self.tree(self.rev(revs[0])) if len(revs) == 2 else self.tree(ps[0]) if ps else {}
        end = "\0" if "-z" in a else "\n"
        return "".join(x[1] + end if "--name-only" in a else x[0] + (end if "-z" in a else "\t") + x[1] + end for x in self.changes(A, self.tree(q)))

    def do_archive(self, a):
        import io, tarfile
        t = self.tree(self.rev([x for x in a if x[0] != "-"][0])); out = io.BytesIO()
        with tarfile.open(fileobj=out, mode="w") as tar:
            for p, b in sorted(t.items()):
                d = self.text(b).encode("utf-8", "surrogateescape"); i = tarfile.TarInfo(p); i.size = len(d); i.mode = 0o644; tar.addfile(i, io.BytesIO(d))
        return out.getvalue().decode("utf-8", "surrogateescape")

    def do_status(self, a):
        H, I = self.tree(self.sha()), self.w["index"]; rows = []; short = any(x.startswith(("--porcelain", "--short", "-s", "-z")) for x in a); specs = [x for x in a if x[0] != "-"]
        every = "-uall" in a or "--untracked-files=all" in a; no = "-uno" in a or "--untracked-files=no" in a
        for p in sorted(set(H) | set(I)):
            x = "D" if p not in I else "A" if p not in H else "M" if H[p] != I[p] else " "; t = self.disk(p); y = " " if p not in I else "D" if t is None else "M" if self.blob(t) != I[p] else " "
            if p in self.w.get("conflict", []): x = y = "U"
            if x + y != "  ": rows.append((x + y, p))
        seen = set()
        for f in ([] if no else self.files()):
            if f in I or self.ignored(f): continue
            if not every:
                for d in self.ups(f)[1:]:
                    if not any(k.startswith(d + "/") for k in I): f = d + "/"; break
            if f not in seen: seen.add(f); rows.append(("??", f))
        ok = set(self.match([p for _, p in rows], specs)); rows = [r for r in rows if r[1] in ok]; end = "\0" if "-z" in a else "\n"
        top = f"## {(self.head() or 'HEAD').split('/', 2)[-1]}\n" if "-b" in a or "--branch" in a or "-sb" in a else ""
        if short: return top + "".join(f"{s} {p}{end}" for s, p in rows)
        return f"On branch {(self.head() or 'HEAD').split('/', 2)[-1]}\n" + ("".join(f"\t{s} {p}\n" for s, p in rows) or "nothing to commit, working tree clean\n")

    def do_ls_files(self, a):
        o, specs = [x for x in a if x[0] == "-"], [x for x in a if x[0] != "-"]; I = self.w["index"]; out = []; pre = self.rel(self.cwd); pre = pre + "/" if pre else ""
        fl = "".join(x[1:] for x in o if re.fullmatch(r"-[a-z]+", x)); oth = "--others" in o or "o" in fl
        if "--error-unmatch" in o and any(not self.match(list(I), [s]) for s in specs): raise Fail("error: pathspec did not match any file(s) known to git", 1)
        if not oth or "--cached" in o or "c" in fl: out += list(I)
        if "--modified" in o or "m" in fl: out = [p for p in I if self.disk(p) is None or self.blob(self.disk(p)) != I[p]]
        if "--deleted" in o or "d" in fl: out = [p for p in I if self.disk(p) is None]
        if oth: out += [f for f in self.files() if f not in I and ("--exclude-standard" not in o or ("--ignored" in o or "i" in fl) == self.ignored(f))]
        out = [p for p in self.match(sorted(set(out)), specs) if p.startswith(pre)]; end = "\0" if "z" in fl else "\n"
        s = "--stage" in o or "s" in fl
        return "".join((f"100644 {I[p]} 0\t" if s else "") + ("" if "--full-name" in o else p[len(pre):] or p) * 1 + (p if "--full-name" in o else "") + end for p in out)

    def do_rev_parse(self, a):
        out, i, short, ab, ver, q = [], 0, 0, False, False, "-q" in a or "--quiet" in a
        while i < len(a):
            x = a[i]
            if x == "--show-toplevel":
                if not self.top: raise Fail("fatal: this operation must be run in a work tree")
                out.append(self.top)
            elif x in ("--git-dir", "--absolute-git-dir"): out.append(self.dir if x[2] == "a" or "--path-format=absolute" in a or self.cwd != self.top or self.dir != os.path.join(self.top, ".git") else ".git")
            elif x == "--git-common-dir": out.append(self.common if "--path-format=absolute" in a or self.cwd != self.top or self.common != self.dir else ".git")
            elif x == "--git-path": i += 1; out.append(os.path.join(self.common, a[i]))
            elif x == "--show-prefix": p = self.rel(self.cwd); out.append(p + "/" if p else "")
            elif x == "--show-cdup": p = self.rel(self.cwd); out.append("../" * (p.count("/") + 1) if p else "")
            elif x == "--is-inside-work-tree": out.append("true" if self.top else "false")
            elif x == "--is-bare-repository": out.append("false" if self.top else "true")
            elif x == "--is-shallow-repository": out.append("false")
            elif x.startswith("--short"): short = int(x[8:] or 7) if "=" in x else 7
            elif x == "--abbrev-ref": ab = True
            elif x == "--verify": ver = True
            elif x[0] == "-": pass
            elif ab: out.append((self.head() or "HEAD").split("/", 2)[-1] if x == "HEAD" else x)
            elif ".." in x: a1, b1 = re.split(r"\.{2,3}", x); out += [self.rev(b1 or "HEAD"), "^" + self.rev(a1 or "HEAD")]
            elif ":" in x: r, p = x.split(":", 1); out.append(self.tree(self.rev(r))[p] if p in self.tree(self.rev(r)) else (_ for _ in ()).throw(Fail("fatal: no such path", 128)))
            else: s = self.rev(x.replace("^{tree}", ""), q); out.append(s[:short] if short else s)
            i += 1
        return "".join(x + "\n" for x in out)

    def do_rev_list(self, a):
        o, revs, specs = self.opts(a); rows = self.walk(o, revs, specs)
        if o.get("count"): return f"{len(rows)}\n"
        return "".join(" ".join([s] + (self.s["commits"][s]["p"] if o.get("parents") else [])) + "\n" for s, _ in rows)

    def do_branch(self, a):
        r = self.s["refs"]; n = [x for x in a if x[0] != "-"]; f = [x for x in a if x[0] == "-"]; h = self.head()
        if "--show-current" in f: return (h or "").split("/", 2)[-1] + "\n" if h else ""
        if any(x in ("-d", "-D", "--delete") for x in f):
            for x in n:
                if not r.pop("refs/heads/" + x, None): raise Fail(f"error: branch '{x}' not found.", 1)
            return ""
        if any(x in ("-m", "-M") for x in f):
            old = h if len(n) == 1 else "refs/heads/" + n[0]; new = "refs/heads/" + n[-1]
            if old in r: r[new] = r.pop(old)
            if old == h: self.set_head("ref: " + new)
            return ""
        if n and "--list" not in f and "-l" not in f and not any(x.startswith("--contains") for x in f):
            if "refs/heads/" + n[0] in r and "-f" not in f and "--force" not in f: raise Fail(f"fatal: a branch named '{n[0]}' already exists")
            r["refs/heads/" + n[0]] = self.rev(n[1] if len(n) > 1 else "HEAD"); return ""
        pre = ["refs/remotes/"] if "-r" in f else ["refs/heads/", "refs/remotes/"] if "-a" in f else ["refs/heads/"]
        fm = next((x[9:] for x in f if x.startswith("--format=")), None); rows = sorted(k for k in r if k.startswith(tuple(pre)) and (not n or any(fnmatch.fnmatch(k.split("/", 2)[-1], x) for x in n)))
        return "".join((self.ref(k, fm) if fm else ("* " if k == h else "  ") + k.split("/", 2)[-1]) + "\n" for k in rows)

    def ref(self, k, fm):
        s = self.s["refs"][k]; c = self.s["commits"][s]; d = {"refname": k, "refname:short": k.split("/", 2)[-1], "objectname": s, "objectname:short": s[:7], "subject": c["m"].split("\n")[0], "contents:subject": c["m"].split("\n")[0], "authorname": c["who"][0], "upstream": "", "upstream:short": "", "HEAD": "*" if k == self.head() else " "}
        def one(m):
            n = m.group(1)
            if n.startswith(("committerdate", "creatordate", "authordate")): return date(*c["c" if n[0] == "c" else "a"], n.partition(":")[2] or "default")
            return d.get(n, "")
        return re.sub(r"%\(([^)]*)\)", one, fm).replace("%00", "\0").replace("%09", "\t")

    def do_for_each_ref(self, a):
        fm = next((x[9:] for x in a if x.startswith("--format=")), "%(objectname) commit\t%(refname)"); pre = [x for x in a if x[0] != "-"]; r = self.s["refs"]; srt = next((x[7:] for x in a if x.startswith("--sort=")), "")
        ks = sorted(k for k in r if not pre or any(k == p or k.startswith(p.rstrip("/") + "/") or fnmatch.fnmatch(k, p) for p in pre))
        if "date" in srt: ks.sort(key=lambda k: self.s["commits"][r[k]]["c"][0], reverse=srt[0] == "-")
        n = next((int(x[8:]) for x in a if x.startswith("--count=")), None); return "".join(self.ref(k, fm) + "\n" for k in ks[:n])

    def do_symbolic_ref(self, a):
        n = [x for x in a if x[0] != "-"]
        if n and n[0] != "HEAD": return ("", 1) if len(n) < 2 else ""
        if len(n) == 2: self.set_head("ref: " + n[1]); return ""
        h = self.head()
        if not h: raise Fail("" if "-q" in a else "fatal: ref HEAD is not a symbolic ref", 1 if "-q" in a else 128)
        return (h.split("/", 2)[-1] if "--short" in a else h) + "\n"

    def do_show_ref(self, a):
        ks = [k for k in sorted(self.s["refs"]) if not [x for x in a if x[0] != "-"] or any(k == x or k.endswith("/" + x) for x in a if x[0] != "-")]
        return "" if "-q" in a or "--quiet" in a else "".join(f"{self.s['refs'][k]} {k}\n" for k in ks), 0 if ks else 1

    def do_checkout(self, a):
        r, old = self.s["refs"], self.tree(self.sha()); cut = a.index("--") if "--" in a else None; f = [x for x in a[:cut] if x[0] == "-" and len(x) > 1]; n = [x for x in a[:cut] if x[0] != "-" or x == "-"]; specs = a[cut + 1:] if cut is not None else []
        if "--orphan" in f: self.set_head("ref: refs/heads/" + n[0]); return ""
        new = next((x for x in ("-b", "-B", "-c", "-C") if x in f), None)
        if not new and not specs and n and n[0] != "-":
            try: self.rev(n[0])
            except Fail:
                if "refs/remotes/origin/" + n[0] in r: new, n = "-b", [n[0], "origin/" + n[0]]
                elif self.match(list(self.w["index"]), n): specs, n = n, []
                else: raise Fail(f"error: pathspec '{n[0]}' did not match any file(s) known to git", 1)
        if specs:
            if "--theirs" in f or "--ours" in f: src = self.tree(self.w["merging"] if "--theirs" in f else self.sha())
            else: src = self.tree(self.rev(n[0])) if n else self.w["index"]
            for p in self.match(list(src), specs): self.write(p, self.text(src[p])); self.w["index"][p] = src[p]
            return ""
        was = self.head(); at = self.sha()
        if new:
            k = "refs/heads/" + n[0]
            if k in r and new in ("-b", "-c"): raise Fail(f"fatal: a branch named '{n[0]}' already exists")
            to = self.rev(n[1]) if len(n) > 1 else at
            if to: r[k] = to
            self.set_head("ref: " + k)
        else:
            name = self.w["last"] if n and n[0] == "-" else n[0] if n else "HEAD"; k = "refs/heads/" + name; to = self.rev(name)
            if k in r and "--detach" not in f: self.set_head("ref: " + k)
            else: self.set_head(to)
        self.w["last"] = was.split("/", 2)[-1] if was else at or ""
        if to and to != at or "-f" in f:
            t = self.tree(to); dirty = [p for p in self.w["index"] if self.w["index"][p] != old.get(p) or self.disk(p) is not None and self.blob(self.disk(p)) != self.w["index"][p]]
            hurt = [p for p in dirty if t.get(p) != old.get(p)]
            if hurt and "-f" not in f and "-B" not in f:
                self.set_head("ref: " + was if was else at); raise Fail("error: Your local changes to the following files would be overwritten by checkout:\n\t" + "\n\t".join(hurt), 1)
            keep = {p: self.w["index"].get(p) for p in dirty if p not in hurt} if "-f" not in f else {}
            self.lay({**t, **{p: b for p, b in keep.items() if b and p not in t}} if not keep else {p: b for p, b in t.items() if p not in keep}, {p: b for p, b in (self.w["index"] if "-f" in f else old).items() if p not in keep})
            self.w["index"] = {**t, **{p: b for p, b in keep.items() if b}}
        return ""
    do_switch = do_checkout

    def do_merge(self, a):
        if "--abort" in a:
            if "merging" not in self.w: raise Fail("fatal: There is no merge to abort (MERGE_HEAD missing).")
            t = self.tree(self.sha()); self.lay(t, {p: "" for p in self.w["index"]}); self.w.update(index=dict(t), conflict=[]); self.w.pop("merging"); return ""
        n = [x for i, x in enumerate(a) if x[0] != "-" and (not i or a[i - 1] not in ("-m", "-s"))]; msg = next((a[i + 1] for i, x in enumerate(a) if x == "-m"), None)
        you, me = self.rev(n[0]), self.sha(); b = self.base(me, you); squash = "--squash" in a
        if b == you: return "Already up to date.\n"
        if any(x == "-s" and a[i + 1] == "ours" for i, x in enumerate(a[:-1])): self.move(self.commit(dict(self.tree(me)), [me, you], msg or f"Merge branch '{n[0]}'")); return ""
        T, M, Y = self.tree(b), self.tree(me), self.tree(you)
        if b == me and "--no-ff" not in a and not squash: self.lay(Y, M); self.w["index"] = dict(Y); self.move(you); return "" if "-q" in a else "Fast-forward\n"
        out, bad = {}, []
        for p in sorted(set(T) | set(M) | set(Y)):
            t, m, y = T.get(p), M.get(p), Y.get(p); v = m if y == t or m == y else y if m == t else None
            if v is None and m and y and t:
                g = self.three(self.text(t), self.text(m), self.text(y)); v = self.blob(g[0])
                if g[1]: bad.append(p)
            elif v is None and (m or y) and not (y == t or m == y or m == t): bad.append(p); v = m or y
            if v: out[p] = v
        self.lay(out, M); self.w["index"] = {**out, **{p: M[p] for p in bad if p in M}}; say = msg or f"Merge {'remote-tracking ' if 'origin/' in n[0] else ''}branch '{n[0]}'"
        if bad: self.w.update(conflict=bad, merging=you, mergemsg=say); return "".join(f"CONFLICT (content): Merge conflict in {p}\n" for p in bad) + "Automatic merge failed; fix conflicts and then commit the result.\n", 1
        if squash: return "Squash commit -- not updating HEAD\n"
        self.move(self.commit(dict(out), [me, you], say)); return "" if "-q" in a else "Merge made by the 'ort' strategy.\n"

    def three(self, t, m, y):
        T, M, Y = (x.splitlines(True) for x in (t, m, y)); ed = []
        for who, X in (("m", M), ("y", Y)): ed += [(i, j, who, X[k:l]) for tag, i, j, k, l in difflib.SequenceMatcher(None, T, X, False).get_opcodes() if tag != "equal"]
        ed.sort(key=lambda e: (e[0], e[1])); out, at, bad, q = [], 0, False, 0
        while q < len(ed):
            i, j, who, new = ed[q]; same = [e for e in ed[q + 1:] if e[0] <= j and e[2] != who]; out += T[at:i]
            if same and same[0][3] == new and same[0][:2] == (i, j): out += new; q += 2
            elif same: bad = True; e = same[0]; mine, your = (new, e[3]) if who == "m" else (e[3], new); out += ["<<<<<<< HEAD\n", *mine, "=======\n", *your, ">>>>>>> theirs\n"]; j = max(j, e[1]); q = ed.index(e) + 1
            else: out += new; q += 1
            at = max(at, j)
        return "".join(out + T[at:]), bad

    def do_merge_base(self, a):
        n = [self.rev(x) for x in a if x[0] != "-"]
        if "--is-ancestor" in a: return "", 0 if n[0] in self.reach([n[1]]) else 1
        b = self.base(*n[:2]); return (b + "\n", 0) if b else ("", 1)

    def do_revert(self, a):
        s = self.rev(next(x for i, x in enumerate(a) if x[0] != "-" and a[i - 1] != "-m")); c = self.s["commits"][s]; now = dict(self.tree(self.sha()))
        for st, p, old, new in self.changes(self.tree(c["p"][0] if c["p"] else None), c["t"]):
            if old is None: now.pop(p, None)
            else: now[p] = self.blob(self.three(new or "", self.text(now[p]) if p in now else "", old)[0])
        self.lay(now, self.tree(self.sha())); self.w["index"] = dict(now); self.move(self.commit(now, [self.sha()], f'Revert "{c["m"].splitlines()[0]}"\n\nThis reverts commit {s}.')); return ""

    def do_reset(self, a):
        n = [x for x in a if x[0] != "-"]; hard = "--hard" in a
        try: to = self.rev(n[0]) if n else self.sha(); specs = n[1:]
        except Fail: to, specs = self.sha(), n
        t = self.tree(to)
        if specs:
            for p in self.match(sorted(set(t) | set(self.w["index"])), specs): self.w["index"].pop(p, None); t.get(p) and self.w["index"].update({p: t[p]})
            return ""
        if hard: self.lay(t, {p: "" for p in self.w["index"]})
        if "--soft" not in a: self.w["index"] = dict(t)
        self.s["orig"] = self.sha()
        if to: self.move(to)
        return ""

    def do_blame(self, a):
        o, revs, specs = self.opts(a); p = self.rel(specs[-1]); sha = self.rev(revs[0]) if revs else self.sha(); C = self.s["commits"]
        text = self.text(self.tree(sha)[p]) if revs or self.disk(p) is None else self.disk(p)
        if p not in self.w["index"] and not revs: raise Fail(f"fatal: no such path '{p}' in HEAD")
        lines = text.splitlines(); who = [None] * len(lines); num = list(range(len(lines))); live = dict(enumerate(range(len(lines)))); cur = lines; s = sha
        t0 = self.text(self.tree(s)[p]).splitlines() if p in self.tree(s) else []
        def step(live, new, old): 
            keep = {}
            for m in difflib.SequenceMatcher(None, new, old, False).get_matching_blocks():
                for k in range(m.size): keep[m.a + k] = m.b + k
            return {i: keep[j] for i, j in live.items() if j in keep}, [i for i, j in live.items() if j not in keep]
        live, fresh = step(live, cur, t0)
        for i in fresh: who[i] = ("0" * 40, i)
        cur = t0
        while s and live:
            par = next((q for q in C[s]["p"] if self.tree(q).get(p) == self.tree(s).get(p)), C[s]["p"][0] if C[s]["p"] else None)
            old = self.text(self.tree(par)[p]).splitlines() if par and p in self.tree(par) else []
            nxt, fresh = step(live, cur, old)
            for i in fresh: who[i] = (s, live[i])
            live, cur, s = nxt, old, par
        lo, hi = 1, len(lines)
        if o.get("L"):
            x, y = (str(o["L"]).split(",") + [""])[:2]; lo = int(x or 1); hi = lo + int(y[1:]) - 1 if y[:1] == "+" else int(y or hi)
            if lo > len(lines): raise Fail(f"fatal: file {p} has only {len(lines)} lines")
        out, seen = [], set()
        for i in range(lo - 1, min(hi, len(lines))):
            s, j = who[i]; c = C.get(s) or {"who": ["Not Committed Yet", "not.committed.yet"], "a": [int(time.time()), "+0000"], "c": [int(time.time()), "+0000"], "m": f"Version of {p} from {p}", "p": []}
            if o.get("porcelain") or o.get("line-porcelain") or o.get("p"):
                out.append(f"{s} {j + 1} {i + 1} 1")
                if s not in seen or o.get("line-porcelain"):
                    n, e = c["who"]; out += [f"author {n}", f"author-mail <{e}>", f"author-time {c['a'][0]}", f"author-tz {c['a'][1]}", f"committer {n}", f"committer-mail <{e}>", f"committer-time {c['c'][0]}", f"committer-tz {c['c'][1]}", "summary " + c["m"].splitlines()[0]] + (["boundary"] if not c["p"] else []) + [f"filename {p}"]
                seen.add(s); out.append("\t" + lines[i])
            else: out.append(f"{s[:8]} ({c['who'][0]} {date(*c['a'], 'iso')} {i + 1}) {lines[i]}")
        return "".join(x + "\n" for x in out)

    def do_grep(self, a):
        fl = "".join(x[1:] for x in a if re.fullmatch(r"-[a-zA-Z]+", x)); rest, pats, i, cut = [], [], 0, False
        while i < len(a):
            x = a[i]
            if x == "--": cut = True
            elif not cut and re.fullmatch(r"-[a-zA-Z]*e", x): i += 1; pats.append(a[i])
            elif cut or x[0] != "-": rest.append(x)
            i += 1
        if not pats: pats = [rest.pop(0)]
        fix = lambda q: re.escape(q) if "F" in fl or "--fixed-strings" in a else q.replace("[[:space:]]", r"\s").replace("[[:alnum:]_]", r"\w")
        rx = re.compile("|".join(f"(?:{chr(92)}b(?:{fix(q)}){chr(92)}b)" if "w" in fl else f"(?:{fix(q)})" for q in pats), re.I if "i" in fl else 0); out = []
        for p in self.match(sorted(self.w["index"]), [x for x in rest if x not in self.s["refs"]]):
            t = self.disk(p) or ""; hit = [(n, l) for n, l in enumerate(t.splitlines(), 1) if rx.search(l)]
            if hit: out += [p] if "l" in fl or "--files-with-matches" in a or "--name-only" in a else [f"{p}:{len(hit)}"] if "c" in fl else [f"{p}:{n}:{l}" if "n" in fl else f"{p}:{l}" for n, l in hit]
        return "".join(x + "\n" for x in out), 0 if out else 1

    def do_cat_file(self, a):
        x = a[-1]; t = None
        if ":" in x: r, p = x.split(":", 1); t = self.tree(self.rev(r)).get(p)
        elif x in self.s["blobs"]: t = x
        elif "-e" in a or "-t" in a: self.rev(x); return "" if "-e" in a else "commit\n"
        if t is None: raise Fail(f"fatal: Not a valid object name {x}")
        return "" if "-e" in a else "blob\n" if "-t" in a else f"{len(self.text(t).encode('utf-8', 'surrogateescape'))}\n" if "-s" in a else self.text(t)

    def do_ls_tree(self, a):
        n = [x for x in a if x[0] != "-"]; t = self.tree(self.rev(n[0])); ks = self.match(sorted(t), n[1:]); end = "\0" if "-z" in a else "\n"
        if "-r" not in a: ks = sorted({k.split("/")[0] for k in ks})
        return "".join((k if "--name-only" in a else f"100644 blob {t[k]}{' ' + str(len(self.text(t[k]))).rjust(7) if '-l' in a or '--long' in a else ''}\t{k}" if k in t else f"040000 tree {hashlib.sha1(''.join(x + t[x] for x in sorted(t) if x.startswith(k + '/')).encode()).hexdigest()}\t{k}") + end for k in ks)

    def do_check_ignore(self, a):
        hit = [x for x in a if x[0] != "-" and self.ignored(self.rel(x))]; return "" if "-q" in a else "".join(x + "\n" for x in hit), 0 if hit else 1

    def do_apply(self, a):
        """`git apply` of whole patches: every hunk has to fit, or nothing is written."""
        back, loose = "-R" in a or "--reverse" in a, "--unidiff-zero" in a; names = [x for x in a if x[0] != "-"]; now = {}
        if not names: raise Fail("error: no patch given")
        for name in names:
            try: text = open(os.path.join(self.cwd, name), encoding="utf-8", errors="surrogateescape", newline="").read()
            except OSError: raise Fail(f"error: can't open patch '{name}': No such file or directory")
            rows, i, seen = text.split("\n"), 0, 0
            while i < len(rows):
                if not rows[i].startswith("--- ") or i + 1 >= len(rows) or not rows[i + 1].startswith("+++ "): i += 1; continue
                was, new = (rows[i + k][4:].split("\t")[0].strip().strip('"') for k in (0, 1)); i += 2; seen = 1
                if back: was, new = new, was
                p, q = (None if x == "/dev/null" else x.split("/", 1)[-1] for x in (was, new)); at = p or q; have = now[at] if at in now else self.disk(self.rel(at))
                if p and have is None: raise Fail(f"error: {at}: No such file or directory", 1)
                if not p and have is not None: raise Fail(f"error: {at}: already exists in working directory", 1)
                lines, off = (have or "").splitlines(True), 0
                while i < len(rows) and (h := re.match(r"@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@", rows[i])):
                    n = [int(x) if x else 1 for x in h.groups()]; i += 1; old, fresh, last = [], [], ""
                    left, right = n[1], n[3]
                    while i < len(rows) and (left > 0 or right > 0 or rows[i].startswith("\\")):
                        c, t = rows[i][:1] or " ", rows[i][1:] + "\n"; i += 1
                        if c == "\\":
                            for L, k in ((old, "-"), (fresh, "+")):
                                if L and last in (k, " "): L[-1] = L[-1].rstrip("\n")
                            continue
                        if c in " -": old.append(t); left -= 1
                        if c in " +": fresh.append(t); right -= 1
                        last = c
                    if back: old, fresh = fresh, old
                    start = (n[2] if back else n[0]) - (1 if old else 0) + off
                    spots = [start] if loose and lines[start:start + len(old)] == old else [k for k in sorted(range(len(lines) - len(old) + 1), key=lambda k: abs(k - start)) if lines[k:k + len(old)] == old] if old else [min(start, len(lines))]
                    if not spots: raise Fail(f"error: patch failed: {at}:{n[0]}\nerror: {at}: patch does not apply", 1)
                    lines[spots[0]:spots[0] + len(old)] = fresh; off += len(fresh) - len(old)
                now[at] = "".join(lines) if q else None
            if not seen and "deleted file" not in text and "new file" not in text: raise Fail("error: No valid patches in input" if text.strip() else "error: unrecognized input")
        if "--check" in a: return ""
        for p, t in now.items():
            if t is None: os.remove(os.path.join(self.top, self.rel(p)))
            else: self.write(self.rel(p), t)
        return ""

    def do_read_tree(self, a): self.w["index"] = dict(self.tree(self.rev([x for x in a if x[0] != "-"][-1]))) if "--empty" not in a else {}; return ""

    def do_write_tree(self, a):
        t = dict(self.w["index"]); h = hashlib.sha1(json.dumps(t, sort_keys=True).encode()).hexdigest()
        self.s["commits"].setdefault(h, {"t": t, "p": [], "m": "", "a": [0, "+0000"], "c": [0, "+0000"], "who": ["", "", "", ""], "n": 0}); return h + "\n"

    def do_hash_object(self, a):
        p = a[-1]; return self.blob(open(os.path.join(self.cwd, p), "rb").read().decode("utf-8", "surrogateescape")) + "\n"

    def do_tag(self, a):
        n = [x for i, x in enumerate(a) if x[0] != "-" and a[i - 1] != "-m"]; r = self.s["refs"]
        if "-d" in a: r.pop("refs/tags/" + n[0], None); return ""
        if not n or "-l" in a or "--list" in a: return "".join(k[10:] + "\n" for k in sorted(r) if k.startswith("refs/tags/") and (not n or fnmatch.fnmatch(k[10:], n[0])))
        r["refs/tags/" + n[0]] = self.rev(n[1] if len(n) > 1 else "HEAD"); return ""

    def do_worktree(self, a):
        T, n = self.s["trees"], [x for i, x in enumerate(a[1:]) if x[0] != "-" and a[i] not in ("-b", "-B")]
        if a[0] == "list":
            rows = [self.common] + [d for d in T if d != self.common and os.path.isdir(d)]; out = []
            for d in rows:
                w = os.path.dirname(open(os.path.join(d, "gitdir")).read().strip()) if d != self.common else os.path.dirname(d); h = open(os.path.join(d, "HEAD")).read().strip(); sha = self.s["refs"].get(h[5:], "0" * 40) if h.startswith("ref: ") else h
                out.append(f"worktree {w}\nHEAD {sha}\n" + (f"branch {h[5:]}\n" if h.startswith("ref: ") else "detached\n") if "--porcelain" in a else f"{w}  {sha[:7]} " + (f"[{h[16:]}]" if h.startswith("ref: ") else "(detached HEAD)"))
            return "\n".join(out) + "\n"
        if a[0] == "add":
            p = os.path.join(self.cwd, n[0]); new = next((a[i + 1] for i, x in enumerate(a) if x in ("-b", "-B")), None); at = self.rev(n[1] if len(n) > 1 else "HEAD"); g = os.path.join(self.common, "worktrees", os.path.basename(p)); k = 1
            while os.path.exists(g): g = os.path.join(self.common, "worktrees", os.path.basename(p) + str(k)); k += 1
            os.makedirs(g); os.makedirs(p, exist_ok=True); p = os.path.realpath(p)
            for f, t in (("commondir", self.common), ("gitdir", p + "/.git")): open(os.path.join(g, f), "w").write(t + "\n")
            open(p + "/.git", "w").write(f"gitdir: {g}\n"); name = new or (n[1] if len(n) > 1 else os.path.basename(p))
            if new or len(n) < 2 and "--detach" not in a: self.s["refs"]["refs/heads/" + name] = at
            open(os.path.join(g, "HEAD"), "w").write("ref: refs/heads/" + name if "refs/heads/" + name in self.s["refs"] and "--detach" not in a else at)
            T[g] = {"index": dict(self.tree(at)), "last": ""}; self.save()
            for q, b in self.tree(at).items():
                os.makedirs(os.path.dirname(os.path.join(p, q)), exist_ok=True); open(os.path.join(p, q), "wb").write(self.text(b).encode("utf-8", "surrogateescape"))
            return ""
        for d in list(T):
            if d == self.common: continue
            w = os.path.dirname(open(os.path.join(d, "gitdir")).read().strip()) if os.path.isdir(d) else ""
            if a[0] == "remove" and w and w == os.path.realpath(os.path.join(self.cwd, n[0])) or a[0] == "prune" and not os.path.isdir(w or "/none"): shutil.rmtree(w or "/none", ignore_errors=True); shutil.rmtree(d, ignore_errors=True); del T[d]
        return ""

    def do_remote(self, a):
        c = self.s["config"]; n = [x for x in a if x[0] != "-"]
        if not n: return "".join((f"{k.split('.')[1]}\t{v} (fetch)\n{k.split('.')[1]}\t{v} (push)\n" if "-v" in a else k.split(".")[1] + "\n") for k, v in c.items() if re.fullmatch(r"remote\..+\.url", k))
        k = f"remote.{n[1]}.url"
        if n[0] == "add" or n[0] == "set-url": c[k] = n[2]; return ""
        if n[0] == "get-url":
            if k not in c: raise Fail(f"error: No such remote '{n[1]}'", 2)
            return c[k] + "\n"
        c.pop(k, None); return ""

    def far(self, name):
        u = self.s["config"].get(f"remote.{name}.url", name).removeprefix("file://"); u = os.path.join(self.top or self.cwd, u)
        if not os.path.isdir(u): raise Fail(f"fatal: '{name}' does not appear to be a git repository")
        return Git(u, self.env)

    def take(self, far, shas):
        for s in far.reach(shas):
            if s not in self.s["commits"]:
                self.s["commits"][s] = {**far.s["commits"][s], "n": len(self.s["commits"]) + far.s["commits"][s]["n"]}
                for b in far.s["commits"][s]["t"].values(): self.s["blobs"][b] = far.s["blobs"][b]

    def do_fetch(self, a):
        n = [x for x in a if x[0] != "-"]; name = n[0] if n else "origin"; far = self.far(name); r = self.s["refs"]; F = far.s["refs"]; url = f"remote.{name}.url" in self.s["config"]
        want = n[1:] or [f"+refs/heads/{k[11:]}:refs/remotes/{name}/{k[11:]}" for k in F if k.startswith("refs/heads/")]
        for w in want:
            src, _, dst = w.lstrip("+").partition(":"); k = src if src.startswith("refs/") else "refs/heads/" + src
            if k not in F: raise Fail(f"fatal: couldn't find remote ref {src}")
            self.take(far, [F[k]]); self.s["fetched"] = F[k]
            if dst: r[dst if dst.startswith("refs/") else "refs/heads/" + dst] = F[k]
            elif url: r[f"refs/remotes/{name}/{k[11:]}"] = F[k]
        return ""

    def do_pull(self, a): self.do_fetch([x for x in a if x[0] != "-"]); return self.do_merge(["FETCH_HEAD"])

    def do_push(self, a):
        n = [x for x in a if x[0] != "-"]; name = n[0] if n else "origin"; far = self.far(name); force = any(x in ("-f", "--force", "--force-with-lease") for x in a); specs = n[1:] or [(self.head() or "").split("/", 2)[-1]]
        for w in specs:
            force |= w[0] == "+"; src, _, dst = w.lstrip("+").partition(":"); dst = (dst or (self.head() or "").split("/", 2)[-1] if src == "HEAD" else dst or src).removeprefix("refs/heads/"); k = "refs/heads/" + dst
            if "--delete" in a or not src: far.s["refs"].pop(k, None); self.s["refs"].pop(f"refs/remotes/{name}/{dst}", None); continue
            s = self.rev(src)
            if k in far.s["refs"] and far.s["refs"][k] not in self.reach([s]) and not force: raise Fail(f"To {name}\n ! [rejected]        {src} -> {dst} (fetch first)\nerror: failed to push some refs", 1)
            far.take(self, [s]); far.s["refs"][k] = s
            if f"remote.{name}.url" in self.s["config"]: self.s["refs"][f"refs/remotes/{name}/{dst}"] = s
        far.save(); return ""

    def do_shortlog(self, a):
        c = {}; o, revs, specs = self.opts([x for x in a if x not in ("-s", "-n", "-sn", "-e", "-sne")])
        for s, _ in self.walk(o, revs, specs): w = self.s["commits"][s]["who"]; k = w[0] + (f" <{w[1]}>" if any("e" in x for x in a if x[0] == "-" and x[1] != "-") else ""); c[k] = c.get(k, 0) + 1
        return "".join(f"{v:6}\t{k}\n" for k, v in sorted(c.items(), key=lambda x: -x[1]))

    def do_ls_remote(self, a): 
        f = self.far(next((x for x in a if x[0] != "-"), "origin")); return "".join(f"{s}\t{k}\n" for k, s in sorted(f.s["refs"].items()))

    def nothing(self, a): return ""
    do_gc = do_stash = do_prune = do_update_index = do_reflog = do_maintenance = nothing


def init(a, cwd, env):
    n, bare, b, i = [], False, "master", 0
    while i < len(a):
        if a[i] in ("-b", "--initial-branch"): i += 1; b = a[i]
        elif a[i].startswith("--initial-branch="): b = a[i][17:]
        elif a[i] == "--bare": bare = True
        elif a[i][0] != "-": n.append(a[i])
        i += 1
    top = os.path.join(cwd, n[0]) if n else cwd; g = top if bare else os.path.join(top, ".git")
    if os.path.exists(os.path.join(g, "mini.json")): return ""
    os.makedirs(os.path.join(g, "info"), exist_ok=True); os.makedirs(os.path.join(g, "hooks"), exist_ok=True); g = os.path.realpath(g)
    open(os.path.join(g, "HEAD"), "w").write(f"ref: refs/heads/{b}\n"); open(os.path.join(g, "config"), "w").write("[core]\n\tbare = " + str(bare).lower() + "\n")
    json.dump({"commits": {}, "blobs": {}, "refs": {}, "config": {}, "trees": {}}, open(os.path.join(g, "mini.json"), "w")); return ""


def main(a, cwd, env):
    """(out, err, code) of `git a...` in cwd."""
    a = [str(x) for x in a]; cfg = {}
    try:
        while a and a[0].startswith("-"):
            if a[0] == "-C": cwd = os.path.join(cwd, a[1]); a = a[2:]
            elif a[0] == "-c": k, _, v = a[1].partition("="); cfg[k] = v; a = a[2:]
            elif a[0] == "--version": return "git version 2.43.0\n", "", 0
            else: a = a[1:]
        v = a[0] if a else ""
        if v == "init": return init(a[1:], cwd, env), "", 0
        if v == "version": return "git version 2.43.0\n", "", 0
        if v == "clone":
            n = [x for i, x in enumerate(a[1:]) if x[0] != "-" and a[i] not in ("-b", "--depth", "--branch")]; far = Git(os.path.join(cwd, n[0].removeprefix("file://")), env); to = n[1] if len(n) > 1 else os.path.basename(n[0]).removesuffix(".git"); h = far.head() or "refs/heads/master"
            init([to, "-b", next((a[i + 1] for i, x in enumerate(a) if x in ("-b", "--branch")), h[11:])], cwd, env); g = Git(os.path.join(cwd, to), env); g.s["config"]["remote.origin.url"] = os.path.join(cwd, n[0]); g.do_fetch([])
            b = (g.head() or "")[11:]; s = g.s["refs"].get("refs/remotes/origin/" + b)
            if s: g.s["refs"]["refs/heads/" + b] = s; g.lay(g.tree(s), {}); g.w["index"] = dict(g.tree(s))
            g.save(); return "", "", 0
        g = Git(cwd, env); keep = dict(g.s["config"]); g.s["config"].update(cfg); f = getattr(g, "do_" + v.replace("-", "_"), None)
        if not f: return "", f"git: '{v}' is not in this page's small git", 129
        r = f(a[1:]); r = r if isinstance(r, tuple) else (r, 0)
        if v != "config": g.s["config"] = keep if v not in ("remote",) else {k: x for k, x in g.s["config"].items() if k not in cfg or k in keep}
        g.save(); return r[0], "", r[1]
    except Fail as e: return "", str(e) + "\n" if str(e) else "", e.rc
