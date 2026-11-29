"""Maestro v4b (argv[1] = maestro.py): the intents reading. Each skill's synthetic user queries (doc2query; written
once by subagents that never saw the probes, filtered Doc2Query-- style by build_intents.py) are scored with BM25 and
fused like any other reading; its weight is dial M10 (weight_intents)."""
import sys
from pathlib import Path

p = Path(sys.argv[1])
t = p.read_text(encoding="utf-8")


def rep(a: str, b: str) -> None:
    global t
    assert t.count(a) == 1, f"{t.count(a)}: {a[:70]}"
    t = t.replace(a, b)


rep('''    quick = False
''', '''    quick = False
    _intents = None

    def intents(self, task: str, top: int) -> list[str]:
        """BM25 over each skill's synthetic queries (intents/intents.json beside the tool). A query matches when its
        words meet the task's; a skill scores by its best-matching queries."""
        import math
        if self._intents is None:
            f = HERE / "intents" / "intents.json"
            data = json.loads(f.read_text(encoding="utf-8")) if f.is_file() else {}
            docs = {n: self.fs._tokens(" ".join(qs)) for n, qs in data.items() if n in self.desc}
            df: dict[str, int] = {}
            for toks in docs.values():
                for w in set(toks):
                    df[w] = df.get(w, 0) + 1
            avg = sum(len(v) for v in docs.values()) / max(1, len(docs))
            tf = {n: {} for n in docs}
            for n, toks in docs.items():
                for w in toks:
                    tf[n][w] = tf[n].get(w, 0) + 1
            self._intents = (tf, {n: len(v) for n, v in docs.items()}, df, avg, len(docs))
        tf, ln, df, avg, N = self._intents
        if not N:
            return []
        q = set(self.fs._tokens(task))
        sc = {}
        for n, d in tf.items():
            s = 0.0
            for w in q & d.keys():
                idf = math.log(1 + (N - df[w] + 0.5) / (df[w] + 0.5))
                f_ = d[w]
                s += idf * f_ * (BM25_K1 + 1) / (f_ + BM25_K1 * (1 - BM25_B + BM25_B * ln[n] / avg))
            if s > 0:
                sc[n] = s
        return [n for n, _ in sorted(sc.items(), key=lambda x: (-x[1], x[0]))[:top]]
''')
rep('''        if WEIGHTS.get("body"):
            add("body", self.body(task, depth))''', '''        if WEIGHTS.get("body"):
            add("body", self.body(task, depth))
        if WEIGHTS.get("intents"):
            add("intents", self.intents(task, depth))''')
rep('''            "readings": [k for k in [*var, "body", "network"] if not k.startswith("_") and WEIGHTS.get(k, 1.0) > 0
                         and (k in var or k in ("body", "network"))],''', '''            "readings": [k for k in [*var, "body", "intents", "network"] if not k.startswith("_") and WEIGHTS.get(k, 1.0) > 0
                         and (k in var or k in ("body", "intents", "network"))],''')
rep('''WEIGHTS = {"raw": 1.0, "lexicon": 0.0, "feedback": 0.0, "network": 0.5, "body": 1.0}''',
    '''WEIGHTS = {"raw": 1.0, "lexicon": 0.0, "feedback": 0.0, "network": 0.5, "body": 1.0, "intents": 0.0}''')
p.write_text(t, encoding="utf-8", newline="\n")
print("v4b patched")
