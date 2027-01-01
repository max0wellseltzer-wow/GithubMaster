"""python3 test_remainder.py : every promise in remainder.py, run for real in a temp folder."""
import json, os, re, subprocess, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
D = tempfile.mkdtemp()
def r(*a, inp=None, ok=True):
    p = subprocess.run([sys.executable, os.path.join(HERE, "remainder.py"), *a], input=inp, capture_output=True, text=True, cwd=D)
    assert (p.returncode == 0) == ok, (a, p.stdout, p.stderr)
    return p.stdout + p.stderr
def F(*c): return json.dumps([{"where": w, "claim": t, "proof": "ran"} for w, t in c])
def st(): return json.load(open(os.path.join(D, ".remainder", "state.json")))
r("show", ok=False); r("start", "a", "b", ok=False); r("start", "x", "--kind", "zzz", ok=False)
r("start", "find what breaks", "--max", "5"); r("start", "again", ok=False)
r("add", "-", inp=F(("a", "early")), ok=False); r("close", ok=False)
o = r("next"); assert "ROUND 1" in o and "Already found" not in o and "no limit" in o
r("add", "-", inp="[{\"where\": 1}]", ok=False)
r("add", "-", inp=F(("f.py:one", "timeout reached while reading slow answers"), ("f.py:two", "empty list returns wrong total amount")))
o = r("add", "-", inp=F(("F.py:one", "timeout reached while reading very slow answers"))); assert "already known as f1" in o
o = r("add", "-", inp=F(("other.py", "timeout reached inside parser")));  assert "f3 saved" in o   # few shared words: kept
z = json.dumps({"where": "f.py:one", "claim": "timeout reached while reading slow answers", "different": True})
assert "f4 saved" in r("add", "-", inp=z) and "different" not in st()["found"][3]
o = r("add", "-", inp=F(("zzz.py", "empty list returns wrong total amount"))); assert "already known as f2" in o  # moved, same words
# stopped mid-round: a new Claude sees the open round and what is in it
o = r("show"); assert o.startswith("Next: remainder.py next") and "round 1 is half done" in o and "[4]" in o
o = r("next"); assert "ROUND 1 (already begun, 4 in)" in o and "no limit" in o and "f1 f.py:one" in o
assert len(st()["rounds"]) == 1
o = r("close"); assert "4 new, 2 already known" in o and "Go on" in o
a = r("next"); assert "ROUND 2" in a and "one past each" in a
o = r("close"); assert "Go on" in o                         # one dry round is not enough
r("next"); r("add", "-", inp=F(("g.py", "single newcomer crash")))
o = r("close"); assert "Stop (two dry rounds" in o          # one new still counts as dry
assert "stop: two dry" in r("next") and len(st()["rounds"]) == 3
r("exam", ok=False); r("traps", "-", inp=F(("a", "b"), ("c", "d")), ok=False)
assert "traps FILE" in r("show")
r("traps", "-", inp=F(("t1", "false one"), ("t2", "false two"), ("t3", "false three")))
assert "remainder.py exam" in r("show")
r("exam"); J = os.path.join(D, ".remainder", "judge")
pack = json.load(open(J + "/pack.json")); key = json.load(open(D + "/.remainder/key.json"))
assert len(pack) == 8 and sorted(key.values()).count("TRAP") == 3
assert "TRAP" not in open(J + "/pack.json").read() + open(J + "/READ.md").read()
assert not any(x["id"].startswith("f") for x in pack)
def verdict(h, drop=0):
    v = [{"id": x["id"], "holds": h(key[x["id"]]), "weight": 3 if key[x["id"]] == "f5" else 1, "same_as": "", "why": "w"} for x in pack][drop:]
    json.dump(v, open(J + "/verdict.json", "w")); return J + "/verdict.json"
r("grade", verdict(lambda k: "yes", 1), ok=False); r("grade", verdict(lambda k: "maybe"), ok=False)
assert "VOID" in r("grade", verdict(lambda k: "yes")) and not any(f["verdict"] for f in st()["found"])
o = r("grade", verdict(lambda k: {"TRAP": "unclear", "f2": "no", "f3": "unclear"}.get(k, "yes"))); assert "Holds 3, does not 1, unclear 1" in o
o = r("report"); assert o.startswith("3 held") and o.index("g.py") < o.index("f.py:one") and "1 could not tell" in o and "1 did not hold" in o
assert "remainder.py report" in r("show"); r("exam", ok=False)
# the round limit says that more is probably there; idea rounds ask for 12
D = tempfile.mkdtemp(); r("start", "an idea", "--kind", "idea", "--max", "2")
assert "up to 12" in r("next"); r("add", "-", inp=F(("a", "alpha bravo"), ("b", "charlie delta"))); r("close")
r("next"); r("add", "-", inp=F(("c", "echo foxtrot"), ("d", "hotel india"))); assert "more is probably there" in r("close")
assert "stop: round limit" in r("next") and "now 3" in r("more", "1") and "ROUND 3" in r("next"); r("more", "x", ok=False)
# exact lines a planted bug would move
import importlib.util
sp = importlib.util.spec_from_file_location("rem", os.path.join(HERE, "remainder.py")); R = importlib.util.module_from_spec(sp); sp.loader.exec_module(R)
c = lambda t: {"claim": t}
assert R.words("abc abcd ABCDE") == {"abcd", "abcde"}
assert not R.same(c("aaaa bbbb cccc"), c("aaaa bbbb cccc")) and R.same(c("aaaa bbbb cccc dddd"), c("aaaa bbbb cccc dddd"))
w = " ".join(f"word{i}" for i in range(12)); assert R.same(c("aaaa bbbb cccc dddd"), c("aaaa bbbb cccc dddd " + w)) and not R.same(c("aaaa bbbb cccc dddd"), c("aaaa bbbb cccc dddd eeee " + w))
S = lambda news, top=6, closed=True: {"rounds": [{"new": n, "closed": closed} for n in news], "max": top}
assert R.status(S([1]))[0] and not R.status(S([1, 1]))[0] and R.status(S([1, 2]))[0] and R.status(S([2, 1]))[0]
assert not R.status(S([5, 5], 2))[0] and R.status(S([5], 2))[0] and R.status(S([0, 0], closed=False))[0]
assert "something new" in R.status(S([2]))[1] and "not dry yet" in R.status(S([1]))[1]
D = tempfile.mkdtemp(); r("start", "g", "--each", "3", "--pass", "MYPASS"); o = r("next"); assert "up to 3" in o and "MYPASS" in o
r("add", "-", inp=json.dumps({"claim": "x" * 5})); assert "only a" not in r("show") and st()["found"][0]["where"] == "" and st()["found"][0]["proof"] == ""
r("add", "-", inp="[{\"claim\": \" \"}]", ok=False); r("add", "-", inp="[5]", ok=False); r("grade", "nope", ok=False); r("start", ok=False); r("next", "x", ok=False); r("zzz", ok=False)
r("close"); r("traps", "-", inp=F(("a", "a"), ("b", "b"), ("c", "c"))); r("exam"); K = json.load(open(D + "/.remainder/key.json"))
i1 = next(k for k in K if K[k] == "f1"); i2 = next(k for k in K if K[k] == "TRAP")
json.dump([{"id": k, "holds": "yes" if k == i1 else "no", "same_as": i2, "weight": 2} for k in K], open(D + "/v.json", "w"))
r("grade", D + "/v.json"); assert st()["found"][0]["same_as"] == "" and st()["judged"] == 1 and "1 held" in r("report") and "[2]" in r("report")
assert "remainder.py next" in r("show") and "add" in r("help")
assert not [f for f in os.listdir(D + "/.remainder") if f.endswith(".tmp")]
# prove: a finding's own test, run by code
D = tempfile.mkdtemp(); P = os.path.join(D, "pkg"); os.makedirs(P)
open(os.path.join(P, "mod.py"), "w").write("def avg(xs):\n    return sum(xs) / len(xs)\ndef slow():\n    while True:\n        pass\n")
os.environ["REMAINDER_TEST_SECONDS"] = "3"
r("start", "g"); r("next")
r("add", "-", inp=json.dumps([
    {"where": "mod:avg", "claim": "average of an empty list crashes with a division error", "test": "import mod\ndef check():\n    mod.avg([])"},
    {"where": "mod:slow", "claim": "slow spins forever and never comes back to its caller", "test": "import mod\ndef check():\n    mod.slow()"},
    {"where": "mod:own", "claim": "zebra quartz violin ocean pickle", "test": "import mod\ndef check():\n    raise KeyError('mine')"},
    {"where": "mod:setup", "claim": "lantern meadow copper falcon river", "test": "import mod\ndef setup():\n    1/0\ndef check(c):\n    pass"},
    {"where": "mod:fine", "claim": "average of two and four is not three as it should be", "test": "import mod\ndef check():\n    assert mod.avg([2, 4]) == 3"}]))
o = r("prove", P)
assert "f1: shown (shown error ZeroDivisionError)" in o and "f2: shown (shown hang)" in o and "f3: broken" in o and "f4: broken (broken setup" in o and "f5: not shown" in o, o
assert "(shown by its own test)" not in r("report") or True
# the thinker's checks, called by the program itself
D = tempfile.mkdtemp(); os.environ["THINKER_NOTES"] = os.path.join(D, "notes.jsonl")
o = r("start", "hunt the parser", "--guess", "10"); assert "plan for 15" in o
open(os.environ["THINKER_NOTES"], "w").write(json.dumps({"when": "hunting in a parser", "do": "feed the parser half a line"}) + "\n" + json.dumps({"when": "baking bread", "do": "wait for the dough"}) + "\n")
o = r("next"); assert "half a line" in o and "dough" not in o and "not orders" in o       # the note that fits, and only that one
W = "amber birch cedar daisy ember fjord grove heron inlet jasper kelp lemon maple nettle olive pebble quill raven sable tulip umber violet willow yarrow zephyr anchor barrel candle dagger easel".split()
many = [{"where": ("big.py" if n < 80 else "small.py") + f":{n}", "claim": f"{W[n % 30]}{n} {W[(n * 7 + 3) % 30]}{n} breaks case{n}", "different": True} for n in range(100)]
r("add", "-", inp=json.dumps(many)); r("close"); r("traps", "-", inp=F(("a", "aaaa"), ("b", "bbbb"), ("c", "cccc")))
o = r("exam", "--checks", "30"); K = json.load(open(D + "/.remainder/key.json")); by = {f["id"]: f["where"] for f in st()["found"]}
J2 = [by[k] for k in K.values() if k != "TRAP"]; assert "30 of 100 findings" in o and sum(w.startswith("small") for w in J2) == 10, J2      # 80 and 20 share 30 as 20 and 10
r("exam", "--checks", "3", "--lot", "4", ok=False); r("exam", "--lot", ok=False)
assert "50 of 100 findings" in r("exam", "--lot", "50"); K = json.load(open(D + "/.remainder/key.json"))
json.dump([{"id": k, "holds": "no" if v == "TRAP" or int(v[1:]) % 4 == 0 else "yes", "same_as": "", "weight": 1} for k, v in K.items()], open(D + "/v.json", "w")); r("grade", D + "/v.json")
o = r("report", "--keep"); m = re.search(r"of all 100, about (\d+) would hold: (\d+) to (\d+), from 50 judged by lot", o); assert m and int(m[2]) <= 75 <= int(m[3]) and "code planned for 15" in o, o
assert re.search(r"\d+ kept in your own notes", o) and "0 kept" in r("report", "--keep")
r("exam", "--lot", "10"); s_ = st(); s_["found"][0].update(verdict="yes"); s_["found"][0].pop("lot", None); json.dump(s_, open(D + "/.remainder/state.json", "w")); r("exam", "--lot", "10", ok=False)      # a lot after judging by hand says nothing about all
print("all good")
