"""bundle.py: pack the whole corpus into wrapped bundle files for reading in one burst, and write the prompts.

usage: python -I bundle.py <scratchpad> [--bundles-per-agent 5]
Each bundle stays under 290 lines of at most 220 characters, so a Read takes it whole. Items never lose text except caption
filler words, and any cut is listed. Writes bundles/b###.txt, lists/p_NN.txt (one per reader), lists/inventory.tsv.
"""
import json, os, re, sys, textwrap

FILLER = re.compile(r"\b(um+|uh+|you know|i mean|sort of|kind of)\b[, ]*", re.I)
MAXL, WID = 285, 220


def items(sp):
    meta = {}
    p = os.path.join(sp, "lists", "video_ids.txt.jsonl")
    if os.path.exists(p):
        for line in open(p, encoding="utf-8"):
            r = json.loads(line)
            meta[r["id"]] = r
    for vid, r in meta.items():
        f = os.path.join(sp, "corpus", "videos", vid + ".txt")
        if os.path.exists(f):
            t = FILLER.sub("", open(f, encoding="utf-8").read())
            yield ("video", vid, r.get("title") or vid, r.get("channel") or "", r.get("q", ""), f"https://www.youtube.com/watch?v={vid}", t)
    for folder, kind, cap in (("talks", "talk", 40000), ("articles", "article", 40000)):
        idx = os.path.join(sp, "corpus", folder, "_index.tsv")
        if os.path.exists(idx):
            for line in open(idx, encoding="utf-8"):
                aid, stance, _chars, status, url, title = line.rstrip("\n").split("\t")
                f = os.path.join(sp, "corpus", folder, aid + ".txt")
                if status == "ok" and os.path.exists(f):
                    t = open(f, encoding="utf-8").read()
                    if title.endswith((".md", ".txt")):
                        parts = url.split("/")
                        title = (parts[-2] if parts[-1] == "transcript.md" else parts[-1]).replace("-", " ") + (" (Lenny's Podcast)" if "lennys" in url else "")
                    if len(t) > cap:
                        t = t[:cap] + f"\n[CUT: first {cap} of {len(t)} characters]"
                    yield (kind, aid, title, "", stance, url, t)
    idx = os.path.join(sp, "corpus", "books", "_index.tsv")
    if os.path.exists(idx):
        for line in open(idx, encoding="utf-8"):
            bid, stance, status, _n, _full, title, author, _year, url = line.rstrip("\n").split("\t")
            f = os.path.join(sp, "corpus", "books", bid + ".txt")
            if status != "NOTHING" and os.path.exists(f):
                yield ("book:" + status, bid, title, author, stance, url, open(f, encoding="utf-8").read())


def main():
    sp = sys.argv[1]
    per = int(sys.argv[sys.argv.index("--bundles-per-agent") + 1]) if "--bundles-per-agent" in sys.argv else 5
    bdir, ldir = os.path.join(sp, "bundles"), os.path.join(sp, "lists")
    os.makedirs(bdir, exist_ok=True)
    cur, files, inv = [], [], []

    def flush():
        nonlocal cur
        if cur:
            path = os.path.join(bdir, f"b{len(files):03d}.txt")
            open(path, "w", encoding="utf-8").write("\n".join(cur) + "\n")
            files.append(path)
            cur = []

    for kind, iid, title, who, tag, url, text in items(sp):
        head = f"===== ITEM {kind} id={iid} title={title[:150]} by={who[:60]} tag={tag[:50]} ====="
        lines = [head]
        for para in re.split(r"\n\s*\n|\n", text):
            lines.extend(textwrap.wrap(para, WID, break_long_words=True, break_on_hyphens=False) or [])
        inv.append("\t".join((kind, iid, title[:150].replace("\t", " "), who[:60], tag[:50], url, str(len(text)))))
        for ln in lines:
            if len(cur) >= MAXL:
                flush()
            cur.append(ln)
    flush()
    open(os.path.join(ldir, "inventory.tsv"), "w", encoding="utf-8").write("\n".join(inv) + "\n")
    wsp = sp.replace("/c/", "C:\\", 1).replace("/", "\\")
    n = 0
    for i in range(0, len(files), per):
        n += 1
        names = "\n".join(f"{wsp}\\bundles\\{os.path.basename(f)}" for f in files[i:i + per])
        prompt = (f"Known-facts file: {wsp}\\lists\\known.md\n\nRead these bundle files in one burst. Each holds items that start with a line "
                  f"`===== ITEM kind id=... title=... by=... tag=... =====`; an item may continue from the previous bundle or into the next, so "
                  f"report what you have of it. Digest every item you see at most 80 words each, using its id. Thinking hard is not needed: "
                  f"extract, do not deliberate.\n{names}\n\nWrite the digest to: {wsp}\\digests\\d{n:02d}.md\n")
        open(os.path.join(ldir, f"p_{n:02d}.txt"), "w", encoding="utf-8").write(prompt)
    print(f"items {len(inv)} bundles {len(files)} readers {n} chars {sum(int(x.split(chr(9))[-1]) for x in inv)}")
    c = {}
    for x in inv:
        k = x.split("\t")[0]
        c[k] = c.get(k, 0) + 1
    print(c)


if __name__ == "__main__":
    main()
