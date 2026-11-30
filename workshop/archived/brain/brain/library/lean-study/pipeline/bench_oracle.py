"""bench_oracle.py: run a known-good solution through each hard verifier. A verifier that fails its own oracle is broken, and every result through it is void."""
import os, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from bench_hard import HARD, run
O = {
 "race": {"limiter.py": "import threading, time\n\nclass Limiter:\n    def __init__(self, n, window):\n        self.n, self.window = n, window\n        self.stamps = []\n        self.lock = threading.Lock()\n\n    def try_acquire(self, now=None):\n        now = time.monotonic() if now is None else now\n        with self.lock:\n            self.stamps = [s for s in self.stamps if now - s < self.window]\n            if len(self.stamps) < self.n:\n                self.stamps.append(now)\n                return True\n            return False\n"},
 "dst": {"schedule.py": "from datetime import datetime, timedelta\nfrom zoneinfo import ZoneInfo\nNY = ZoneInfo('America/New_York')\nU = ZoneInfo('UTC')\n\ndef next_run(after_utc, hour=9):\n    d = after_utc.astimezone(NY).date()\n    while True:\n        c = datetime(d.year, d.month, d.day, hour, tzinfo=NY)\n        if c.astimezone(U) > after_utc:\n            return c.astimezone(U)\n        d += timedelta(days=1)\n"},
 "config": {"app/config.py": "import json, os\n\nDEFAULTS = {'timeout': 30, 'retries': 3, 'endpoint': 'https://a.example'}\n\ndef load(path='settings.json', env=os.environ):\n    cfg = dict(DEFAULTS)\n    if os.path.exists(path):\n        cfg.update(json.load(open(path)))\n    for k in cfg:\n        v = env.get('APP_' + k.upper())\n        if v not in (None, ''):\n            cfg[k] = type(DEFAULTS[k])(v)\n    return cfg\n"},
 "intervals": {"intervals.py": "def merge(items):\n    iv = sorted((i for i in items if i[0] < i[1] or (i[2] and i[3])), key=lambda i: (i[0], not i[2]))\n    out = []\n    for a, b, l, r in iv:\n        if out:\n            pa, pb, pl, pr = out[-1]\n            if a < pb or (a == pb and (pr or l)):\n                if b > pb or (b == pb and r):\n                    pb, pr = b, r if b > pb else (pr or r)\n                out[-1] = (pa, pb, pl, pr)\n                continue\n        out.append((a, b, l, r))\n    return out\n"},
 "sql": {"report.py": "import sqlite3\nc = sqlite3.connect('shop.db')\nq = \"\"\"SELECT substr(o.placed,1,7) m, o.customer, SUM((SELECT SUM(qty*unit_cents) FROM items i WHERE i.order_id=o.id) - COALESCE((SELECT SUM(cents) FROM refunds r WHERE r.order_id=o.id),0)) n\nFROM orders o WHERE o.status='paid' GROUP BY m, o.customer ORDER BY m, n DESC\"\"\"\nfor m, cu, n in c.execute(q):\n    print(m, cu, n)\n"},
 "cycle": {"pkg/models.py": "from .audit import record\n\nclass User:\n    def __init__(self, name):\n        self.name = name\n        record(self, 'created')\n\n    def label(self):\n        return f'user:{self.name}'\n", "pkg/audit.py": "LOG = []\n\ndef record(obj, what):\n    if hasattr(obj, 'label'):\n        LOG.append((obj.label(), what))\n    else:\n        LOG.append((repr(obj), what))\n"},
}
for name, (files, prompt, verify) in HARD.items():
    d = tempfile.mkdtemp()
    for n, t in {**files, **O[name]}.items():
        p = os.path.join(d, n)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        open(p, "w", encoding="utf-8", newline="\n").write(t)
    if name == "sql":
        run(d, "seed.py")
    print(name, "oracle passes:", verify(d))
