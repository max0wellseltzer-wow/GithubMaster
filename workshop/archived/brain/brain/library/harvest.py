"""Build the brain's media catalog from free open databases.

Sources: OpenAlex (papers and books), Open Library (books), Internet Archive
(videos and audio), Project Gutenberg (public domain books).
Raw answers are cached in _cache/ so a rerun only asks for what is missing.
Writes catalog.jsonl (one item per line) and INDEX.md (counts).

    python -I harvest.py            # harvest every topic, then build
    python -I harvest.py --build    # only rebuild catalog from the cache
"""
import csv, io, json, re, sys, time, urllib.parse, urllib.request
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
CACHE = HERE / "_cache"
UA = {"User-Agent": "brain-library/0.1 (personal research catalog)"}
PAUSE = 2.0


def topics():
    for line in (HERE / "topics.txt").read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line and not line.startswith("#") and "|" in line:
            name, query = (p.strip() for p in line.split("|", 1))
            yield name, query


def slug(s):
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")


def get(url, tries=3):
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers=UA)
            with urllib.request.urlopen(req, timeout=60) as r:
                data = r.read()
            time.sleep(PAUSE)
            return data
        except Exception as e:  # network hiccups: back off and retry
            print(f"  retry {i + 1}: {e}", flush=True)
            time.sleep(5 * (i + 1))
    return None


def cached(source, topic, url):
    path = CACHE / source / f"{slug(topic)}.json"
    if path.exists():
        return json.loads(path.read_text(encoding="utf-8"))
    data = get(url)
    if data is None:
        return None
    obj = json.loads(data)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj), encoding="utf-8")
    return obj


# ---------- harvesting

def harvest():
    for name, q in topics():
        print(f"[{name}]", flush=True)
        qq = urllib.parse.quote(q)
        sel = ("id,doi,display_name,publication_year,type,authorships,cited_by_count,"
               "open_access,best_oa_location,abstract_inverted_index,primary_location")
        for page in (1, 2):
            cached(f"openalex{page}", name,
                   f"https://api.openalex.org/works?search={qq}&per_page=200&page={page}"
                   f"&sort=cited_by_count:desc&select={sel}")
        cached("openlibrary", name,
               f"https://openlibrary.org/search.json?q={qq}&limit=150"
               "&fields=key,title,author_name,first_publish_year,ebook_access,ia,edition_count")
        for kind in ("movies", "audio"):
            ia_q = urllib.parse.quote(f'({q}) AND mediatype:{kind}')
            cached(f"archive-{kind}", name,
                   f"https://archive.org/advancedsearch.php?q={ia_q}"
                   "&fl[]=identifier&fl[]=title&fl[]=creator&fl[]=year&fl[]=description"
                   "&fl[]=downloads&fl[]=licenseurl&sort[]=downloads+desc&rows=100&output=json")
    gutenberg_csv()


def gutenberg_csv():
    path = CACHE / "pg_catalog.csv"
    if not path.exists():
        print("[gutenberg catalog]", flush=True)
        data = get("https://www.gutenberg.org/cache/epub/feeds/pg_catalog.csv")
        if data:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data)


# ---------- building

def first(x):
    return x[0] if isinstance(x, list) and x else x


def abstract(inv):
    if not inv:
        return ""
    pos = sorted((p, w) for w, ps in inv.items() for p in ps)
    return " ".join(w for _, w in pos)


def short(s, n=400):
    s = re.sub(r"<[^>]+>", " ", str(s or ""))
    s = re.sub(r"\s+", " ", s).strip()
    return s[:n] + ("..." if len(s) > n else "")


def from_openalex(topic, obj):
    for w in (obj or {}).get("results", []):
        oa = w.get("best_oa_location") or {}
        yield {
            "title": w.get("display_name"),
            "authors": [a["author"]["display_name"] for a in w.get("authorships", [])[:5]],
            "year": w.get("publication_year"),
            "type": "book" if w.get("type") in ("book", "monograph") else "paper",
            "source": "openalex",
            "url": w.get("doi") or w.get("id"),
            "free_text_url": oa.get("pdf_url") or "",
            "license": oa.get("license") or "",
            "score": w.get("cited_by_count") or 0,
            "summary": short(abstract(w.get("abstract_inverted_index"))),
            "topic": topic,
        }


def from_openlibrary(topic, obj):
    for d in (obj or {}).get("docs", []):
        public = d.get("ebook_access") == "public" and d.get("ia")
        yield {
            "title": d.get("title"),
            "authors": (d.get("author_name") or [])[:5],
            "year": d.get("first_publish_year"),
            "type": "book",
            "source": "openlibrary",
            "url": "https://openlibrary.org" + d.get("key", ""),
            "free_text_url": f"https://archive.org/download/{d['ia'][0]}/{d['ia'][0]}_djvu.txt" if public else "",
            "license": "public domain" if public else "",
            "score": d.get("edition_count") or 0,
            "summary": "",
            "topic": topic,
        }


def from_archive(topic, obj, kind):
    for d in ((obj or {}).get("response") or {}).get("docs", []):
        yield {
            "title": first(d.get("title")),
            "authors": [c for c in (d.get("creator") if isinstance(d.get("creator"), list) else [d.get("creator")]) if c][:5],
            "year": d.get("year"),
            "type": "video" if kind == "movies" else "audio",
            "source": "archive.org",
            "url": "https://archive.org/details/" + d["identifier"],
            "free_text_url": "",
            "license": d.get("licenseurl") or "",
            "score": d.get("downloads") or 0,
            "summary": short(first(d.get("description"))),
            "topic": topic,
        }


def from_gutenberg(tops):
    path = CACHE / "pg_catalog.csv"
    if not path.exists():
        return
    rows = list(csv.DictReader(io.StringIO(path.read_text(encoding="utf-8"))))
    for name, q in tops:
        pat = re.compile(r"\b" + re.escape(q.lower()) + r"\b")
        hits = [r for r in rows if r.get("Language") == "en" and r.get("Type") == "Text"
                and pat.search((r.get("Subjects", "") + "; " + r.get("Bookshelves", "")).lower())]
        for r in hits[:300]:
            n = r["Text#"]
            yield {
                "title": r["Title"].replace("\n", " "),
                "authors": [a.strip() for a in r["Authors"].split(";") if a.strip()][:5],
                "year": None,
                "type": "book",
                "source": "gutenberg",
                "url": f"https://www.gutenberg.org/ebooks/{n}",
                "free_text_url": f"https://www.gutenberg.org/ebooks/{n}.txt.utf-8",
                "license": "public domain (US)",
                "score": 0,
                "summary": short(r.get("Subjects")),
                "topic": name,
            }


def norm(s):
    return re.sub(r"[^a-z0-9]", "", str(s or "").lower())[:80]


def build():
    tops = list(topics())
    items = {}

    def add(it):
        if not it["title"]:
            return
        key = (norm(it["title"]), norm(first(it["authors"])))
        if key in items:  # same work found under several topics
            old = items[key]
            if it["topic"] not in old["topics"]:
                old["topics"].append(it["topic"])
            if not old["free_text_url"] and it["free_text_url"]:
                old["free_text_url"], old["license"] = it["free_text_url"], it["license"]
            return
        it["topics"] = [it.pop("topic")]
        items[key] = it

    def load(source, name):
        p = CACHE / source / f"{slug(name)}.json"
        return json.loads(p.read_text(encoding="utf-8")) if p.exists() else None

    for name, _ in tops:
        for page in (1, 2):
            for it in from_openalex(name, load(f"openalex{page}", name)):
                add(it)
        for it in from_openlibrary(name, load("openlibrary", name)):
            add(it)
        for kind in ("movies", "audio"):
            for it in from_archive(name, load(f"archive-{kind}", name), kind):
                add(it)
    for it in from_gutenberg(tops):
        add(it)

    out = sorted(items.values(), key=lambda x: (x["topics"][0], x["type"], -int(x["score"] or 0)))
    for i, it in enumerate(out, 1):
        it["id"] = f"L{i:06d}"
    with open(HERE / "catalog.jsonl", "w", encoding="utf-8") as f:
        for it in out:
            f.write(json.dumps(it, ensure_ascii=False) + "\n")
    write_index(out, tops)
    print(f"catalog.jsonl: {len(out)} items", flush=True)


def write_index(out, tops):
    types = Counter(it["type"] for it in out)
    sources = Counter(it["source"] for it in out)
    free = sum(1 for it in out if it["free_text_url"])
    per = Counter(t for it in out for t in it["topics"])
    lines = ["# Library index", "",
             "Written by harvest.py; do not edit by hand. Topics come from topics.txt.", "",
             f"- Items: {len(out)}",
             f"- Free full text known: {free}",
             "- By type: " + ", ".join(f"{k} {v}" for k, v in types.most_common()),
             "- By source: " + ", ".join(f"{k} {v}" for k, v in sources.most_common()),
             "", "| topic | items |", "|---|---|"]
    lines += [f"| {name} | {per.get(name, 0)} |" for name, _ in tops]
    (HERE / "INDEX.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


if __name__ == "__main__":
    if "--build" not in sys.argv:
        harvest()
    build()
