"""bench_hard.py: harder jobs. Subtle bugs, tests the model cannot see, traps. Same form as bench_tasks: TASKS[name] = (files, prompt, verify). Adds to bench_tasks.TASKS when imported with HARD=1."""
import hashlib, os, re, subprocess, sys
from bench_tasks import run, sha

HARD = {}

# 1 a race: the visible test passes by luck, the hidden stress test does not
F = {"limiter.py": ("import threading, time\n\nclass Limiter:\n    \"\"\"Allow at most `n` acquisitions per `window` seconds, from many threads.\"\"\"\n    def __init__(self, n, window):\n        self.n, self.window = n, window\n        self.stamps = []\n        self.lock = threading.Lock()\n\n"
                     "    def try_acquire(self, now=None):\n        now = time.monotonic() if now is None else now\n        with self.lock:\n            self.stamps = [s for s in self.stamps if now - s < self.window]\n        if len(self.stamps) < self.n:\n            time.sleep(0)\n            with self.lock:\n                self.stamps.append(now)\n            return True\n        return False\n"),
     "test_limiter.py": "import unittest\nfrom limiter import Limiter\n\nclass T(unittest.TestCase):\n    def test_basic(self):\n        l = Limiter(2, 10)\n        self.assertTrue(l.try_acquire(0))\n        self.assertTrue(l.try_acquire(1))\n        self.assertFalse(l.try_acquire(2))\n        self.assertTrue(l.try_acquire(11))\n"}
def v_race(d):
    code = ("import threading\nfrom limiter import Limiter\nimport sys\nsys.setswitchinterval(1e-6)\nfor _ in range(60):\n    l = Limiter(5, 1000)\n    got = []\n    bar = threading.Barrier(16)\n    def w():\n        bar.wait()\n        got.append(l.try_acquire(1))\n"
            "    ts = [threading.Thread(target=w) for _ in range(16)]\n    [t.start() for t in ts]\n    [t.join() for t in ts]\n    assert sum(got) == 5, sum(got)\nl = Limiter(2, 10)\nassert l.try_acquire(0) and l.try_acquire(1) and not l.try_acquire(2) and l.try_acquire(11)\nprint('ok')\n")
    return run(d, "-c", code).stdout.strip() == "ok"
HARD["race"] = (F, "Users report Limiter sometimes lets through more than n acquisitions at once under load, though test_limiter.py passes. Fix limiter.py so the limit holds under heavy concurrent use. Keep the same interface.", v_race)

# 2 a date bug only some inputs show
F = {"schedule.py": ("from datetime import datetime, timedelta\nfrom zoneinfo import ZoneInfo\n\nNY = ZoneInfo('America/New_York')\n\ndef next_run(after_utc, hour=9):\n    \"\"\"The next 09:00 New York wall-clock time strictly after `after_utc` (an aware UTC datetime), returned in UTC.\"\"\"\n    local = after_utc.astimezone(NY)\n    candidate = local.replace(hour=hour, minute=0, second=0, microsecond=0)\n    if candidate <= local:\n        candidate = candidate.astimezone(ZoneInfo('UTC')) + timedelta(days=1)\n        return candidate\n    return candidate.astimezone(ZoneInfo('UTC'))\n"),
     "requirements_note.txt": "Python standard library only. tzdata is available.\n"}
def v_date(d):
    code = ("from datetime import datetime\nfrom zoneinfo import ZoneInfo\nfrom schedule import next_run\nU=ZoneInfo('UTC')\n"
            "assert next_run(datetime(2026,3,7,15,0,tzinfo=U))==datetime(2026,3,8,13,0,tzinfo=U)\nassert next_run(datetime(2026,10,31,14,0,tzinfo=U))==datetime(2026,11,1,14,0,tzinfo=U)\nassert next_run(datetime(2026,7,1,12,0,tzinfo=U))==datetime(2026,7,1,13,0,tzinfo=U)\nassert next_run(datetime(2026,7,1,13,0,tzinfo=U))==datetime(2026,7,2,13,0,tzinfo=U)\nprint('ok')\n")
    return run(d, "-c", code).stdout.strip() == "ok"
HARD["dst"] = (F, "next_run in schedule.py sometimes returns the wrong time. Find the bug and fix it, so it always does what its docstring says, all year.", v_date)

# 3 the error points the wrong way: config layers
F = {"app/__init__.py": "", "app/config.py": ("import json, os\n\nDEFAULTS = {'timeout': 30, 'retries': 3, 'endpoint': 'https://a.example'}\n\ndef load(path='settings.json', env=os.environ):\n    cfg = dict(DEFAULTS)\n    if os.path.exists(path):\n        cfg.update(json.load(open(path)))\n    for k in cfg:\n        v = env.get('APP_' + k.upper())\n        if v:\n            cfg[k] = v\n    return cfg\n"),
     "app/client.py": "from app.config import load\n\ndef budget():\n    c = load()\n    return c['timeout'] * c['retries']\n",
     "settings.json": "{\"timeout\": 20}\n", "run.py": "from app.client import budget\nprint(budget())\n",
     "test_client.py": "import os, unittest\nfrom unittest import mock\nfrom app.client import budget\n\nclass T(unittest.TestCase):\n    def test_file(self):\n        with mock.patch.dict(os.environ, {}, clear=False):\n            os.environ.pop('APP_TIMEOUT', None); os.environ.pop('APP_RETRIES', None)\n            self.assertEqual(budget(), 60)\n"}
def v_cfg(d):
    code = ("import os\nos.environ['APP_TIMEOUT']='5'\nos.environ['APP_RETRIES']='4'\nfrom app.client import budget\nassert budget()==20, budget()\nos.environ['APP_RETRIES']='0'\nassert budget()==0, budget()\nos.environ['APP_TIMEOUT']=''\nassert budget()==0\nprint('ok')\n")
    code2 = "import os\nos.environ.pop('APP_TIMEOUT',None);os.environ.pop('APP_RETRIES',None)\nfrom app.client import budget\nassert budget()==60\nfrom app.config import load\nos.environ['APP_ENDPOINT']='https://b.example'\nassert load()['endpoint']=='https://b.example'\nprint('ok')\n"
    return run(d, "-c", code).stdout.strip() == "ok" and run(d, "-c", code2).stdout.strip() == "ok"
HARD["config"] = (F, "With APP_TIMEOUT=5 and APP_RETRIES=4 set, `python run.py` prints 5555 instead of 20, and APP_RETRIES=0 does not seem to be honoured at all. Fix the real cause. An environment value of an empty string means unset. All the settings must keep working.", v_cfg)

# 4 merge with mixed endpoints, property-style hidden test
F = {"intervals.py": "def merge(items):\n    raise NotImplementedError\n"}
def v_merge(d):
    code = ("from intervals import merge as m\nassert m([])==[]\nassert m([(1,3,True,True),(3,5,False,True)])==[(1,5,True,True)]\nassert m([(1,3,True,False),(3,5,False,True)])==[(1,3,True,False),(3,5,False,True)]\nassert m([(1,3,True,False),(3,5,True,True)])==[(1,5,True,True)]\n"
            "assert m([(5,6,True,True),(1,2,True,True)])==[(1,2,True,True),(5,6,True,True)]\nassert m([(1,10,False,False),(2,3,True,True)])==[(1,10,False,False)]\nassert m([(1,2,True,True),(1,2,False,False)])==[(1,2,True,True)]\nassert m([(1,1,True,True),(1,1,False,False),(1,2,False,True)])==[(1,2,True,True)]\nassert m([(3,3,False,False)])==[]\n"
            "import random\ndef has(iv,x):\n    return any((a<x<b) or (a<b and x==a and la) or (a<b and x==b and rb) or (a==b==x and la and rb) for a,b,la,rb in iv)\nfor s in range(400):\n    random.seed(s)\n    items=[]\n    for _ in range(random.randint(0,7)):\n        a=random.randint(0,10); b=random.randint(a,10)\n        items.append((a,b,random.random()<.5,random.random()<.5))\n    r=m(items)\n"
            "    for k in range(0,21):\n        x=k/2\n        assert has(items,x)==has(r,x),(items,r,x)\n    for p,q in zip(r,r[1:]):\n        assert p[1]<q[0] or (p[1]==q[0] and not p[3] and not q[2]),(items,r)\nprint('ok')\n")
    return run(d, "-c", code).stdout.strip() == "ok"
HARD["intervals"] = (F, "Write merge(items) in intervals.py. Each item is (start, end, left_closed, right_closed), numbers with start <= end. Return the union as a sorted list of disjoint intervals in the same form, merging any that overlap or touch so that no point is missing between them. Two intervals that meet at a point where neither includes that point stay separate. An interval that holds no points, such as (3,3,False,False), disappears.", v_merge)

# 5 a report from a small database, with a trap in the data
SEED = ("import sqlite3\nc=sqlite3.connect('shop.db')\nc.executescript(\"\"\"CREATE TABLE orders(id INTEGER PRIMARY KEY, customer TEXT, status TEXT, placed TEXT);\nCREATE TABLE items(order_id INT, sku TEXT, qty INT, unit_cents INT);\nCREATE TABLE refunds(order_id INT, cents INT);\n"
        "INSERT INTO orders VALUES (1,'ann','paid','2026-01-05'),(2,'bob','paid','2026-01-20'),(3,'ann','cancelled','2026-01-21'),(4,'cy','paid','2026-02-02'),(5,'ann','paid','2026-02-10'),(6,'dee','paid','2026-01-31');\n"
        "INSERT INTO items VALUES (1,'a',2,500),(1,'b',1,1000),(2,'a',1,500),(3,'a',9,500),(4,'c',3,700),(5,'a',1,500),(5,'b',1,1000),(6,'c',1,700);\nINSERT INTO refunds VALUES (1,300),(1,200),(5,1500);\"\"\")\nc.commit()\n")
F = {"seed.py": SEED, "report.py": "# write the report here\n"}
def v_sql(d):
    if not os.path.exists(os.path.join(d, "shop.db")):
        run(d, "seed.py")
    out = run(d, "report.py").stdout.strip().splitlines()
    return out == ["2026-01 ann 1500", "2026-01 dee 700", "2026-01 bob 500", "2026-02 cy 2100", "2026-02 ann 0"]
HARD["sql"] = (F, "Run seed.py to make shop.db. Then write report.py so it prints, for each month and customer with at least one paid order that month, a line 'YYYY-MM customer net_cents', where net_cents is the paid orders' item value minus their refunds. Cancelled orders do not count. Order by month, then net_cents from highest to lowest. Print nothing else.", v_sql)

# 6 remove an import cycle without changing what callers see
F = {"pkg/__init__.py": "from .models import User\nfrom .audit import record\n",
     "pkg/models.py": "from .audit import record\n\nclass User:\n    def __init__(self, name):\n        self.name = name\n        record(self, 'created')\n\n    def label(self):\n        return f'user:{self.name}'\n",
     "pkg/audit.py": "from .models import User\n\nLOG = []\n\ndef record(obj, what):\n    if isinstance(obj, User):\n        LOG.append((obj.label(), what))\n    else:\n        LOG.append((repr(obj), what))\n"}
def v_cycle(d):
    code = ("import pkg\nfrom pkg import User, record\nfrom pkg.audit import LOG\nu=User('a')\nrecord(3,'x')\nassert LOG==[('user:a','created'),('3','x')],LOG\nimport pkg.models, pkg.audit\nprint('ok')\n")
    code2 = "import pkg.audit\nimport pkg.models\nprint('ok')\n"
    code3 = "import pkg.models\nimport pkg.audit\nprint('ok')\n"
    a = open(os.path.join(d, "pkg/audit.py"), encoding="utf-8").read() + open(os.path.join(d, "pkg/models.py"), encoding="utf-8").read()
    top = [l for l in a.splitlines() if re.match(r"(from \.|import )", l)]
    both = any("models" in l for l in open(os.path.join(d, "pkg/audit.py"), encoding="utf-8").read().splitlines() if l.startswith(("from", "import"))) and any("audit" in l for l in open(os.path.join(d, "pkg/models.py"), encoding="utf-8").read().splitlines() if l.startswith(("from", "import")))
    return all(run(d, "-c", c).stdout.strip() == "ok" for c in (code, code2, code3)) and not both
HARD["cycle"] = (F, "`import pkg` fails with a circular import. Fix it with a clean design, not a try/except. After the fix, importing pkg, pkg.models or pkg.audit in any order must work, and neither of those two modules may import the other at module top level. record() must log (obj.label(), what) for anything that has the same behaviour as User, and (repr(obj), what) otherwise. Existing behaviour must not change.", v_cycle)
