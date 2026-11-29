"""guide.py: write the study guide: every item, its link, and what was really obtained and read.
usage: python -I guide.py <scratchpad> <out.md>"""
import glob, json, os, sys
sp, out = sys.argv[1], sys.argv[2]
digests = {os.path.basename(p)[:-3]: open(p, encoding="utf-8").read() for p in glob.glob(os.path.join(sp, "digests", "d[0-9]*.md"))}
def where(iid):
    return next((k for k, t in sorted(digests.items()) if iid in t), "")
WRONG = {"10e0c847": "The Goal", "c83dbbd3": "Peak", "696e3191": "Mastery", "3c39b2f9": "Cybernetics"}
inv = [l.rstrip("\n").split("\t") for l in open(os.path.join(sp, "lists", "inventory.tsv"), encoding="utf-8")]
caps = {"talk": 40000, "article": 40000}
def clean(s):
    return s.replace("|", "/").replace("[", "(").replace("]", ")")
L = []
vids, talks, arts = [i for i in inv if i[0] == "video"], [i for i in inv if i[0] == "talk"], [i for i in inv if i[0] == "article"]
seeds = [("42Y6z9KKRKc", "Nate Herk: The Most Valuable AI Skill to Learn In 2027"), ("Uw-SRQbI8HU", "I Cut My Claude Token Usage By 94.6%"),
         ("SFh6MMe-XcM", "Paste This Into Claude, Never Hit a Token Limit Again"), ("1kQ_1_QL5Es", "This Is Microsoft's New Tool Finally Fixed Claude's Usage Limits"),
         ("3TwbE7gv6qo", "Learn 99% Of Claude Code in One Video"), ("pwWBcsxEoLk", "You SUCK at Prompting AI (Here's the secret)")]
got = {i[1] for i in vids}
picked = [json.loads(l) for l in open(os.path.join(sp, "lists", "video_ids.txt.jsonl"), encoding="utf-8")]
blocked = [r for r in picked if r["id"] not in got]
tidx = [l.rstrip("\n").split("\t") for l in open(os.path.join(sp, "corpus", "talks", "_index.tsv"), encoding="utf-8")]
aidx = [l.rstrip("\n").split("\t") for l in open(os.path.join(sp, "corpus", "articles", "_index.tsv"), encoding="utf-8")]
bidx = [l.rstrip("\n").split("\t") for l in open(os.path.join(sp, "corpus", "books", "_index.tsv"), encoding="utf-8")]
tfail, afail = [r for r in tidx if r[3] != "ok"], [r for r in aidx if r[3] != "ok"]
cut = lambda i, cap: int(i[6]) > cap
c = {}
for b in bidx:
    c[b[2]] = c.get(b[2], 0) + 1
L += ["# Lean study: the reading list and what was really read", "",
      "Max, 2026-10-31. Built around six videos and advanced prompting. Findings: `../../ideas/2026-10-31_lean-protocol.md`.", "",
      "**How it was read.** 24 reader agents with only Read and Write worked through 197 bundles (17 batches, 7 of them re-run after their first reads were refused), each writing a digest",
      "of at most 80 words an item into `digests/`; the seed videos had up to 250. The agents read the source text; the session that wrote the protocol read the digests. Raw text is in",
      "`../texts/lean-study/` on this PC and is not in git.", "",
      "**Status words.** `read`: all of it. `first 40k`: only the first 40,000 characters. `passages`: paragraphs picked by keyword density from a free legal text, not the whole book.",
      "`blurb`: only a publisher's description. `wrong blurb`: the description was of some other book. `listed`: nothing read.", "",
      f"**Totals.** Video and talk transcripts: {len(seeds)} seeds + {len(vids)} YouTube + {len(talks)} published = {len(seeds)+len(vids)+len(talks)} read at least in part. YouTube blocked captions after 25, so {len(blocked)} chosen videos are listed only.",
      f"Articles and papers: {len(arts)} read at least in part, {len(afail)} could not be fetched. Books: {len(bidx)} listed, {c.get('TEXT-WHOLE',0)} read whole (short texts), {c.get('TEXT-EXCERPT',0)} passages, {c.get('DESCRIPTION',0)} blurb only, {c.get('NOTHING',0)} listed only.",
      "**No long book was read whole.** Many talks are long podcast episodes with little on this subject, and a few are repeats or show notes only; the digests say which.", ""]
L += ["## Seed videos", ""]
L += [f"- [{clean(t)}](https://www.youtube.com/watch?v={v}) | read | digests/seeds.md" for v, t in seeds]
L += ["", "## YouTube transcripts", ""]
L += [f"- [{clean(i[2])}]({i[5]}) | {clean(i[3])} | read | {where(i[1])}" for i in vids]
L += ["", "## Published talk and podcast transcripts", ""]
L += [f"- [{clean(i[2])}]({i[5]}) | {'first 40k' if cut(i, 40000) else 'read'} | {where(i[1])}" for i in talks]
L += ["", "## Articles and papers", ""]
L += [f"- [{clean(i[2])}]({i[5]}) | {clean(i[4])} | {'first 40k' if cut(i, 40000) else 'read'} | {where(i[1])}" for i in arts]
L += ["", "## Books", ""]
stat = {"TEXT-WHOLE": "read", "TEXT-EXCERPT": "passages", "DESCRIPTION": "blurb", "NOTHING": "listed"}
for b in bidx:
    s = "wrong blurb" if b[0] in WRONG else stat[b[2]]
    link = f"[{clean(b[5])}]({b[8]})" if b[8].startswith("http") else clean(b[5])
    L.append(f"- {link} | {clean(b[6])}, {b[7]} | {b[1]} | {s} | {where(b[0])}")
L += ["", "## Listed, not read", "", "YouTube blocked further captions; the block was left alone.", ""]
L += [f"- [{clean(r.get('title') or r['id'])}](https://www.youtube.com/watch?v={r['id']}) | {clean(r.get('channel') or '')}" for r in blocked]
L += ["", "Could not be fetched:", ""]
L += [f"- {r[4]} | {clean(r[5])}" for r in afail + tfail]
open(out, "w", encoding="utf-8").write("\n".join(L) + "\n")
print("lines", len(L), "seeds", len(seeds), "yt", len(vids), "talks", len(talks), "articles", len(arts), "blocked", len(blocked), "fail", len(afail), len(tfail), "books", c)
