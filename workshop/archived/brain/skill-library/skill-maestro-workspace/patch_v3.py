"""Maestro v3 retrieval (argv[1] = maestro.py): the network reading (personalized PageRank over skill-graph), a
full-text reading (BM25 over each SKILL.md body), and weighted reciprocal rank fusion. Weights are module constants
so the tuning script can set them; defaults are chosen on the DEV split only."""
import sys
from pathlib import Path

p = Path(sys.argv[1])
t = p.read_text(encoding="utf-8")


def rep(a: str, b: str) -> None:
    global t
    assert t.count(a) == 1, f"{t.count(a)}: {a[:60]}"
    t = t.replace(a, b)


rep("FAMILY_CAP = 2 ", "NET_ALPHA, NET_SEEDS = 0.5, 8   # network reading: walk-on probability and how many top hits seed it\n"
    "BM25_K1, BM25_B = 1.2, 0.75    # full-text reading (Robertson and Zaragoza 2009)\n"
    "WEIGHTS = {\"raw\": 1.0, \"lexicon\": 1.0, \"feedback\": 1.0, \"network\": 0.0, \"body\": 0.0}   # fusion weights\n"
    "FAMILY_CAP = 2 ")
rep("        gl = self.root / \"max-lexicon\" / \"glossary.json\"",
    "        self._body = None\n        gl = self.root / \"max-lexicon\" / \"glossary.json\"")
rep("    def fused(self, task: str, depth: int = 120) -> list[dict]:",
    '''    def graph(self) -> dict[str, set[str]]:
        """The library as a network: skills joined by their own "Pairs with" lines and imports (skill-graph)."""
        if not hasattr(self, "_adj"):
            g = self.root / "skill-graph" / "skill_graph.py"
            built = _load(g, "skill_graph").build(self.root).get("adj", {}) if g.is_file() else {}
            self._adj = {k: set(v) for k, v in built.items()}
        return self._adj

    def network(self, seeds: list[tuple[str, float]], steps: int = 20) -> list[str]:
        """Personalized PageRank: activation starts on the top hits (weighted by score) and flows along the
        network, so a skill the leaders all pair with rises even when the task's words never name it."""
        adj = self.graph()
        tot = sum(s for _, s in seeds) or 1.0
        p0 = {n: s / tot for n, s in seeds if n in adj}
        if not p0:
            return []
        p = dict(p0)
        for _ in range(steps):
            nxt = {k: (1 - NET_ALPHA) * v for k, v in p0.items()}
            for n, v in p.items():
                nb = adj.get(n, ())
                for m in nb:
                    nxt[m] = nxt.get(m, 0.0) + NET_ALPHA * v / len(nb)
            p = nxt
        return [n for n, _ in sorted(p.items(), key=lambda x: (-x[1], x[0]))]

    def body(self, task: str, top: int) -> list[str]:
        """BM25 over each skill's whole SKILL.md (the finder reads only name and description)."""
        import math
        if self._body is None:
            docs = {}
            for s in self.skills:
                md = self.skill_md(s["name"])
                txt = md.read_text(encoding="utf-8", errors="replace")[:20000] if md.is_file() else s["desc"]
                docs[s["name"]] = self.fs._tokens(s["name"] + " " + s["desc"] + " " + txt)
            df: dict[str, int] = {}
            for toks in docs.values():
                for w in set(toks):
                    df[w] = df.get(w, 0) + 1
            avg = sum(len(v) for v in docs.values()) / max(1, len(docs))
            tf = {n: {} for n in docs}
            for n, toks in docs.items():
                for w in toks:
                    tf[n][w] = tf[n].get(w, 0) + 1
            self._body = (tf, {n: len(v) for n, v in docs.items()}, df, avg, len(docs))
        tf, ln, df, avg, N = self._body
        q = set(self.fs._tokens(task))
        sc = {}
        for n, d in tf.items():
            s = 0.0
            for w in q & d.keys():
                idf = math.log(1 + (N - df[w] + 0.5) / (df[w] + 0.5))
                f = d[w]
                s += idf * f * (BM25_K1 + 1) / (f + BM25_K1 * (1 - BM25_B + BM25_B * ln[n] / avg))
            if s > 0:
                sc[n] = s
        return [n for n, _ in sorted(sc.items(), key=lambda x: (-x[1], x[0]))[:top]]

    def fused(self, task: str, depth: int = 120) -> list[dict]:''')
rep('''        for vname, q in self.variants(task).items():
            if vname.startswith("_"):
                continue
            for rank, r in enumerate(self.search(q, depth), 1):
                scores[r["name"]] = scores.get(r["name"], 0.0) + 1.0 / (RRF_K + rank)
                rows.setdefault(r["name"], {**r, "via_q": []})["via_q"].append(vname)''',
    '''        byname = {s["name"]: s for s in self.skills}

        def add(vname: str, names: list[str]) -> None:
            w = WEIGHTS.get(vname, 1.0)
            if not w:
                return
            for rank, n in enumerate(names, 1):
                if n not in byname:
                    continue
                scores[n] = scores.get(n, 0.0) + w / (RRF_K + rank)
                rows.setdefault(n, {"name": n, "score": 0.0, "tool": byname[n]["tool"],
                                    "when": byname[n]["desc"].split(". ")[0][:160], "via_q": []})["via_q"].append(vname)

        for vname, q in self.variants(task).items():
            if vname.startswith("_"):
                continue
            hits = self.search(q, depth)
            for r in hits:
                if r.get("pin"):
                    rows.setdefault(r["name"], {**r, "via_q": []})["pin"] = r["pin"]
            add(vname, [r["name"] for r in hits])
        if WEIGHTS.get("body"):
            add("body", self.body(task, depth))
        if WEIGHTS.get("network") and scores:
            seeds = sorted(scores.items(), key=lambda x: (-x[1], x[0]))[:NET_SEEDS]
            add("network", self.network(seeds)[:depth])''')
p.write_text(t, encoding="utf-8", newline="\n")
print("v3 patched")
