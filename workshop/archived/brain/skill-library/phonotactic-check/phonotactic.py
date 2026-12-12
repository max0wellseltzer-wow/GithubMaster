"""phonotactic-check: does a new name "sound like" the vocabulary it joins?

Languages have sound rules (English words do not start with "ng"), so a foreign or mistyped word stands out
before anyone looks it up. Here the language is a vocabulary of names: column names, tickers, config keys,
skill names, test ids. A character bigram model with word boundaries (counts smoothed toward a character unigram, weight --k) is trained on the
vocabulary; each token's surprisal is its mean bits per transition. The norm is the LEAVE-ONE-OUT surprisal of
every vocabulary word (each scored by a model trained without it), so it is not flattered by in-sample fit.
A token is FOREIGN when its robust z = (bits - median) / (1.4826 * MAD) > --z (default 3); its nearest vocabulary
word by edit distance is shown, and a hint "possible typo of X" when that distance is 1-2 (X of 5+ letters).

python phonotactic.py VOCAB.txt TOKEN ... [--z 3] [--k 2]
python phonotactic.py VOCAB.txt --tokens-file NEW.txt
python phonotactic.py --header-of known.csv --tokens-of new.csv      (column names of two CSVs)
python phonotactic.py --selftest
"""
import argparse, csv, math, statistics, sys, tempfile
from pathlib import Path


class Model:
    def __init__(self, words, k=2.0):
        self.k = k
        self.big, self.uni, self.tgt, self.n = {}, {}, {}, 0
        for w in words:
            self.add(w, 1)

    def pairs(self, w):
        s = "^" + w.lower() + "$"
        return list(zip(s, s[1:]))

    ALPHABET = 40          # assumed symbol inventory, so a never-seen character is improbable, not uniform

    def add(self, w, sgn):
        for a, b in self.pairs(w):
            self.big[(a, b)] = self.big.get((a, b), 0) + sgn
            self.uni[a] = self.uni.get(a, 0) + sgn
            self.tgt[b] = self.tgt.get(b, 0) + sgn
            self.n += sgn

    def bits(self, w):
        """mean -log2 P(b|a); P(b|a) = (c(a,b) + k * P1(b)) / (c(a) + k), P1 = add-0.5 unigram of next symbols"""
        ps = self.pairs(w)
        tot = 0.0
        for a, b in ps:
            p1 = (self.tgt.get(b, 0) + 0.5) / (self.n + 0.5 * self.ALPHABET)
            tot -= math.log2((self.big.get((a, b), 0) + self.k * p1) / (self.uni.get(a, 0) + self.k))
        return tot / len(ps)


def edit(a, b):
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        cur = [i]
        for j, cb in enumerate(b, 1):
            cur.append(min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (ca != cb)))
        prev = cur
    return prev[-1]


def check(vocab, tokens, z=3.0, k=2.0):
    vocab = [w for w in dict.fromkeys(v.strip() for v in vocab) if w]
    m = Model(vocab, k)
    loo = []
    for w in vocab:
        m.add(w, -1)
        loo.append(m.bits(w))
        m.add(w, 1)
    med = statistics.median(loo)
    mad = 1.4826 * statistics.median(abs(x - med) for x in loo) or 1e-9
    out = []
    for t in tokens:
        b = m.bits(t)
        zz = (b - med) / mad
        near = min(vocab, key=lambda w: (edit(t.lower(), w.lower()), w))
        d = edit(t.lower(), near.lower())
        label = "KNOWN" if t in vocab else "FOREIGN" if zz > z else "NATIVE"
        out.append({"token": t, "bits": round(b, 3), "z": round(zz, 2), "label": label, "nearest": near, "edit": d,
                    "hint": "possible typo of " + near if label != "KNOWN" and 0 < d <= 2 and len(near) >= 5 else ""})
    return {"vocab": len(vocab), "median_bits": round(med, 3), "mad": round(mad, 3), "tokens": out}


def header(p):
    with open(p, encoding="utf-8", newline="") as f:
        return next(csv.reader(f))


def _selftest():
    ok = True

    def ck(name, cond):
        nonlocal ok
        ok &= bool(cond)
        print(("PASS " if cond else "FAIL ") + name)

    vocab = ["open", "high", "low", "close", "volume", "vwap", "open_interest", "close_adj", "high_adj", "low_adj",
             "volume_usd", "trade_count", "bid", "ask", "bid_size", "ask_size", "spread", "mid", "mid_price", "last_price",
             "timestamp", "date", "symbol", "exchange", "currency", "returns", "log_returns", "turnover", "close_time", "open_time"]
    r = check(vocab, ["close_price", "xqzjkw", "volmue", "close"], z=3)
    by = {x["token"]: x for x in r["tokens"]}
    ck("a plausible new column is NATIVE", by["close_price"]["label"] == "NATIVE")
    ck("keyboard mash is FOREIGN", by["xqzjkw"]["label"] == "FOREIGN")
    ck("existing word is KNOWN", by["close"]["label"] == "KNOWN")
    ck("transposition typo gets a hint even when it sounds native", by["volmue"]["hint"] == "possible typo of volume")
    ck("mash scores more bits than native", by["xqzjkw"]["bits"] > by["close_price"]["bits"] + 1)
    ck("edit distance basics", edit("kitten", "sitting") == 3 and edit("", "abc") == 3)
    m = Model(["ab"])
    m.add("ab", -1)
    ck("leave-one-out removes counts exactly", all(v == 0 for v in m.big.values()))
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "k.csv"
        p.write_text("date,close,volume\r\n1,2,3\r\n", encoding="utf-8")
        ck("csv header read", header(p) == ["date", "close", "volume"])
    return ok


def main(argv=None):
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("vocab", nargs="?")
    ap.add_argument("tokens", nargs="*")
    ap.add_argument("--tokens-file")
    ap.add_argument("--header-of")
    ap.add_argument("--tokens-of")
    ap.add_argument("--z", type=float, default=3.0)
    ap.add_argument("--k", type=float, default=2.0)
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args(argv)
    if a.selftest:
        return 0 if _selftest() else 1
    if a.header_of:
        vocab = header(a.header_of)
    elif a.vocab:
        vocab = Path(a.vocab).read_text(encoding="utf-8", errors="replace").split()
    else:
        ap.error("give VOCAB.txt or --header-of CSV")
    toks = list(a.tokens)
    if a.tokens_file:
        toks += Path(a.tokens_file).read_text(encoding="utf-8", errors="replace").split()
    if a.tokens_of:
        toks += header(a.tokens_of)
    if not toks:
        ap.error("no tokens to check")
    r = check(vocab, toks, a.z, a.k)
    print(f"vocabulary {r['vocab']} words; leave-one-out norm {r['median_bits']} bits/transition (MAD {r['mad']})")
    for x in sorted(r["tokens"], key=lambda x: -x["z"]):
        print(f"  {x['label']:<8} {x['token']:<28} {x['bits']:>6} bits z {x['z']:>6}  nearest {x['nearest']} (edit {x['edit']}) {x['hint']}")
    return 1 if any(x["label"] == "FOREIGN" for x in r["tokens"]) else 0


if __name__ == "__main__":
    sys.exit(main())
