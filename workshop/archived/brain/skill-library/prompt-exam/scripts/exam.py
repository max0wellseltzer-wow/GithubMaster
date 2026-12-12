"""Prompt exam: score prompt fragments against a hidden key, cut them line by line, and breed them.

An exam is a folder: exam.json {"spec": text, "danger": verdict or null, "danger_cost": n}, cases.json
[{"id","split","key","text"}], arms.json {"name": ["line", ...]}. A reply must end "VERDICT: <value>"; it is right when the
value contains the key, ignoring case. Results append to results.jsonl; finished calls are skipped, so all commands resume.

  exam.py run DIR SPLIT ARMS [--model M]    ARMS is comma-separated or "all"
  exam.py mutate DIR ARM SPLIT              delete each line in turn: which lines do nothing?
  exam.py evolve DIR ARM GENS SPLIT         a critic rewrites ARM from its failures; a child stays only if fitter
  exam.py report DIR                        tables, with a paired sign-flip test against "control"
  exam.py coldread FILE                     hand a prompt to a reader with no context
  exam.py selftest                          proves scoring, resume, mutation and report with no model calls
Set EXAM_MIN_FREE_MB to wait for free RAM before each call. Fitness = correct - danger_cost * false dangers.
"""
import ctypes, hashlib, json, os, pathlib, random, re, shutil, subprocess, sys, tempfile, time

JUDGE, CRITIC = "claude-haiku-5-5", "claude-sonnet-5-5"
FINAL = "End with one last line in exactly this form: VERDICT: <your answer>"
EMPTY = pathlib.Path(tempfile.mkdtemp(prefix="exam_"))
STUB = None  # selftest replaces the model with a function


def free_mb():
    class M(ctypes.Structure):
        _fields_ = [("len", ctypes.c_ulong), ("load", ctypes.c_ulong)] + [(n, ctypes.c_ulonglong) for n in
                    ("total", "avail", "tpage", "apage", "tvirt", "avirt", "aext")]
    m = M()
    m.len = ctypes.sizeof(M)
    ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m))
    return m.avail // (1024 * 1024)


def wait_for_ram():
    need = int(os.environ.get("EXAM_MIN_FREE_MB", "0"))
    deadline = float(os.environ.get("EXAM_DEADLINE", "0"))
    while need and free_mb() < need:
        if deadline and time.time() > deadline:
            raise SystemExit(f"DEADLINE: free RAM stayed under {need} MB")
        time.sleep(30)


def call(prompt, model=JUDGE):
    if STUB:
        return dict(text=STUB(prompt), cost=0, tok_out=1)
    wait_for_ram()
    cmd = [shutil.which("claude"), "-p", "--model", model, "--output-format", "json", "--tools", "", "--system-prompt",
           "Follow the user's message exactly.", "--setting-sources", "", "--strict-mcp-config",
           "--disable-slash-commands", "--no-session-persistence"]
    env = {k: v for k, v in os.environ.items() if not k.startswith("CLAUDECODE")}
    env["CLAUDE_CODE_DISABLE_CLAUDE_MDS"] = "1"
    err = ""
    for attempt in range(3):
        try:
            p = subprocess.run(cmd, input=prompt, capture_output=True, text=True, encoding="utf8", cwd=EMPTY, env=env, timeout=420)
            j = json.loads(p.stdout)
            if not j.get("is_error"):
                return dict(text=j.get("result", ""), cost=j.get("total_cost_usd", 0), tok_out=j.get("usage", {}).get("output_tokens", 0))
            err = str(j.get("result"))[:200]
        except (ValueError, subprocess.TimeoutExpired) as e:
            err = repr(e)[:200]
        time.sleep(10 * (attempt + 1))
    raise RuntimeError(err)


class Exam:
    def __init__(self, d):
        self.d = pathlib.Path(d)
        self.conf = json.loads((self.d / "exam.json").read_text(encoding="utf8"))
        self.cases = json.loads((self.d / "cases.json").read_text(encoding="utf8"))
        self.res = self.d / "results.jsonl"

    def arms(self):
        return json.loads((self.d / "arms.json").read_text(encoding="utf8"))

    def add_arm(self, name, lines):
        a = self.arms()
        a[name] = lines
        (self.d / "arms.json").write_text(json.dumps(a, indent=1), encoding="utf8")

    def records(self):
        if not self.res.exists():
            return []
        return [json.loads(x) for x in self.res.read_text(encoding="utf8").splitlines() if x.strip()]

    def split(self, name):
        return [c for c in self.cases if c["split"] == name]

    def right(self, got, key):
        return key.lower() in got.lower()

    def score(self, arm, lines, cases, tag="run", model=JUDGE):
        rows, done = [], {r["sha"]: r for r in self.records()}
        for c in cases:
            parts = [self.conf["spec"]] + (["\n".join(lines)] if lines else []) + [c["text"], FINAL]
            prompt = "\n\n".join(parts)
            sha = hashlib.sha256((model + prompt).encode()).hexdigest()[:16]
            if sha in done:
                rows.append(done[sha])
                continue
            try:
                r = call(prompt, model)
            except RuntimeError as e:
                print("FAIL", arm, c["id"], str(e)[:120], flush=True)
                continue
            m = re.findall(r"VERDICT:\s*\**\s*(.+?)\**\s*$", r["text"], re.M)
            got = m[-1].strip() if m else "UNPARSED"
            rec = dict(tag=tag, arm=arm, case=c["id"], split=c["split"], key=c["key"], got=got, ok=self.right(got, c["key"]), model=model,
                       sha=sha, cost=r["cost"], tok_out=r["tok_out"], tail=r["text"][-300:])
            with self.res.open("a", encoding="utf8") as f:
                f.write(json.dumps(rec) + "\n")
            rows.append(rec)
        print(f"{arm:26s} {model[7:20]:13s} {tag:7s} {sum(x['ok'] for x in rows)}/{len(rows)} ${sum(x['cost'] for x in rows):.3f}", flush=True)
        return rows

    def fitness(self, rows):
        d = self.conf.get("danger")
        false = sum(1 for r in rows if d and r["got"] == d and r["key"] != d)
        return sum(r["ok"] for r in rows) - self.conf.get("danger_cost", 0) * false

    def evolve(self, arm, gens, split):
        parent, pname = self.arms()[arm], arm
        cases, rows = self.split(split), None
        rows = self.score(pname, parent, cases, "evolve")
        best, text, lineage = self.fitness(rows), {c["id"]: c["text"] for c in self.cases}, []
        for g in range(1, gens + 1):
            bad = [r for r in rows if not r["ok"]]
            report = "\n".join(f"- case: {text[r['case']]}\n  right: {r['key']}; said: {r['got']}; closing words: {r['tail'][-200:]!r}" for r in bad)
            d = self.conf.get("danger")
            warn = f" Saying {d} when it is wrong costs {self.conf.get('danger_cost', 0)} times any other error." if d else ""
            reply = call(f"A prompt fragment is a program. It sits between a spec and a case.\n\nSPEC:\n{self.conf['spec']}\n\nFRAGMENT:\n" + "\n".join(parent)
                         + f"\n\nFAILURES on {len(bad)} of {len(cases)} cases:\n{report or '(none)'}\n\nFind the general reasoning fault and rewrite the fragment to fix it."
                         + warn + " At most 8 lines, shorter is better; name no specific case or number from the failures, because it will be scored on unseen cases. Return only a JSON list of strings, one per line.", CRITIC)["text"]
            child = json.loads(reply[reply.index("["):reply.rindex("]") + 1])
            cname = f"{arm}_g{g}"
            self.add_arm(cname, child)
            crows = self.score(cname, child, cases, "evolve")
            cf = self.fitness(crows)
            lineage.append(dict(gen=g, child=cname, parent=pname, parent_fit=best, child_fit=cf, kept=cf > best))
            print(lineage[-1], flush=True)
            if cf > best:
                parent, pname, best, rows = child, cname, cf, crows
        (self.d / "lineage.json").write_text(json.dumps(lineage, indent=1), encoding="utf8")
        return pname

    def report(self):
        rs = self.records()
        d = self.conf.get("danger")
        out = [f"# Exam results: {self.d.name}\n", f"Calls {len(rs)}, list cost ${sum(r['cost'] for r in rs):.2f}.\n"]
        for s, m in sorted({(r["split"], r["model"]) for r in rs if r["tag"] == "run"}):
            table = {}
            for r in rs:
                if r["tag"] == "run" and r["split"] == s and r["model"] == m:
                    table.setdefault(r["arm"], {})[r["case"]] = r
            out += [f"\n## {s}, {m}\n", "| arm | right | n | false danger | avg output tokens | raw p vs control |", "|---|---|---|---|---|---|"]
            for a, t in sorted(table.items(), key=lambda kv: -sum(x["ok"] for x in kv[1].values())):
                p = "-"
                if "control" in table and a != "control":
                    p = perm_p({k: int(v["ok"]) for k, v in t.items()}, {k: int(v["ok"]) for k, v in table["control"].items()})
                fd = sum(1 for x in t.values() if d and x["got"] == d and x["key"] != d)
                out.append(f"| {a} | {sum(x['ok'] for x in t.values())} | {len(t)} | {fd} | {sum(x['tok_out'] for x in t.values()) // max(len(t), 1)} | {p} |")
        for tag in ("mutate", "evolve"):
            g = {}
            for r in rs:
                if r["tag"] == tag:
                    g.setdefault(r["arm"], []).append(r["ok"])
            if g:
                out += [f"\n## {tag}\n"] + [f"- {a}: {sum(v)}/{len(v)}" for a, v in g.items()]
        (self.d / "results.md").write_text("\n".join(out) + "\n", encoding="utf8")
        return "\n".join(out)


def perm_p(a, b, n=20000, seed=7):
    nz = [a[k] - b[k] for k in a if k in b and a[k] != b[k]]
    if not nz:
        return 1.0
    obs, rng = abs(sum(nz)), random.Random(seed)
    return round((sum(abs(sum(x if rng.random() < .5 else -x for x in nz)) >= obs for _ in range(n)) + 1) / (n + 1), 3)


def selftest():
    global STUB
    d = pathlib.Path(tempfile.mkdtemp(prefix="examtest_"))
    (d / "exam.json").write_text(json.dumps(dict(spec="Spec.", danger="BAD", danger_cost=5)), encoding="utf8")
    (d / "cases.json").write_text(json.dumps([dict(id=str(i), split="dev", key="GOOD" if i % 2 else "BAD", text=f"case {i}") for i in range(4)]), encoding="utf8")
    (d / "arms.json").write_text(json.dumps(dict(control=[], smart=["USE KEY", "noise"])), encoding="utf8")
    calls = []

    def stub(p):
        calls.append(p)
        i = int(re.search(r"case (\d)", p).group(1))
        return "VERDICT: " + (("GOOD" if i % 2 else "BAD") if "USE KEY" in p else "BAD")
    STUB = stub
    e = Exam(d)
    assert sum(r["ok"] for r in e.score("control", [], e.split("dev"))) == 2
    assert sum(r["ok"] for r in e.score("smart", e.arms()["smart"], e.split("dev"))) == 4
    n = len(calls)
    e.score("smart", e.arms()["smart"], e.split("dev"))
    assert len(calls) == n, "a finished call ran twice"
    assert e.fitness(e.score("control", [], e.split("dev"))) == 2 - 5 * 2
    assert sum(r["ok"] for r in e.score("smart-L1", ["noise"], e.split("dev"), "mutate")) == 2
    assert sum(r["ok"] for r in e.score("smart-L2", ["USE KEY"], e.split("dev"), "mutate")) == 4
    assert "| smart | 4 | 4 | 0 |" in e.report()
    shutil.rmtree(d, ignore_errors=True)
    print("selftest passed")


def main(a):
    if a[0] == "selftest":
        return selftest()
    if a[0] == "coldread":
        text = pathlib.Path(a[1]).read_text(encoding="utf8")
        return print(call("You have no context other than the text below. Answer in under 150 words: (1) what you would do, in one sentence; (2) the words that could mean two different actions, if any; (3) the facts you would need that the text does not give.\n\nTEXT:\n" + text)["text"])
    e = Exam(a[1])
    if a[0] == "run":
        model = a[a.index("--model") + 1] if "--model" in a else JUDGE
        for n in (list(e.arms()) if a[3] == "all" else a[3].split(",")):
            e.score(n, e.arms()[n], e.split(a[2]), "run", model)
    elif a[0] == "mutate":
        lines = e.arms()[a[2]]
        for i in range(len(lines)):
            e.score(f"{a[2]}-L{i + 1}", lines[:i] + lines[i + 1:], e.split(a[3]), "mutate")
    elif a[0] == "evolve":
        print("champion:", e.evolve(a[2], int(a[3]), a[4]))
    elif a[0] == "report":
        print(e.report())


if __name__ == "__main__":
    main(sys.argv[1:])
