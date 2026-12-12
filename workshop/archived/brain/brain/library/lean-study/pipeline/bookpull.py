"""bookpull.py: for each book, its free legal text if it has one (passages chosen by keyword density, capped), else its
publisher description from Google Books or Open Library. Every book is marked with what was really obtained.

usage: python -I bookpull.py <books.txt> <out_dir> [--cap-chars 14000]
Writes <out_dir>/<id>.txt and <out_dir>/_index.tsv: id, stance, status (TEXT-EXCERPT, TEXT-WHOLE, DESCRIPTION, NOTHING), chars, full_chars, title, author, year, url.
"""
import hashlib, io, json, os, re, sys, time, urllib.parse
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "pylib"))
import requests, trafilatura

UA = {"User-Agent": "Mozilla/5.0 research-reader"}
WORDS = re.compile(r"\b(simpl\w*|less|few\w*|waste\w*|econom\w*|attention|memory|cache\w*|locality|working set|compress\w*|redundan\w*|"
                   r"omit\w*|needless|concise\w*|brief\w*|prompt\w*|context|token\w*|agent\w*|tool\w*|effort|cost\w*|bottleneck|"
                   r"essential\w*|superfluous|enough|empt\w*|unnecessary|efficien\w*|consum\w*|replac\w*|eviction|LRU|entropy|"
                   r"forget\w*|recollect\w*|method|rule\w*|measure\w*)\b", re.I)


def pdf_text(data):
    from pypdf import PdfReader
    out = []
    for p in PdfReader(io.BytesIO(data)).pages[:400]:
        try:
            out.append(p.extract_text() or "")
        except Exception:
            pass
    return "\n\n".join(out)


def text_of(url):
    if "arxiv.org/abs/" in url:
        url = url.replace("/abs/", "/pdf/")
    r = requests.get(url, headers=UA, timeout=90)
    r.raise_for_status()
    if url.endswith(".pdf") or "application/pdf" in r.headers.get("content-type", "") or "/pdf/" in url:
        return pdf_text(r.content)
    if url.endswith(".txt"):
        t = r.content.decode("utf-8", "replace")
        m = re.search(r"\*\*\* START OF.*?\*\*\*", t)
        e = re.search(r"\*\*\* END OF", t)
        return t[m.end() if m else 0: e.start() if e else len(t)]
    return trafilatura.extract(r.text, include_tables=True, favor_recall=True) or ""


def passages(text, cap):
    """The densest paragraphs for the words this study is about, back in book order, up to cap characters."""
    paras = [p.strip() for p in re.split(r"\n\s*\n", text) if len(p.strip()) > 80]
    if sum(len(p) for p in paras) <= cap:
        return "\n\n".join(paras), True
    scored = sorted(range(len(paras)), key=lambda i: -(len(WORDS.findall(paras[i])) / (len(paras[i]) ** 0.7)))
    keep, n = set(), 0
    for i in scored:
        if n + len(paras[i]) > cap:
            continue
        keep.add(i)
        n += len(paras[i])
    return "\n\n".join(paras[i] for i in sorted(keep)), False


def description(title, author):
    q = urllib.parse.quote(f'intitle:"{title}" inauthor:{author.split(",")[0].split()[-1]}')
    try:
        j = requests.get(f"https://www.googleapis.com/books/v1/volumes?q={q}&maxResults=3&printType=books", headers=UA, timeout=30).json()
        best = ""
        for it in j.get("items") or []:
            d = (it.get("volumeInfo") or {}).get("description") or ""
            if len(d) > len(best):
                best = d
        if len(best) > 80:
            return re.sub(r"<[^>]+>", " ", best), "google books"
    except Exception:
        pass
    try:
        q2 = urllib.parse.quote(title)
        j = requests.get(f"https://openlibrary.org/search.json?title={q2}&limit=1&fields=key", headers=UA, timeout=30).json()
        docs = j.get("docs") or []
        if docs:
            w = requests.get(f"https://openlibrary.org{docs[0]['key']}.json", headers=UA, timeout=30).json()
            d = w.get("description")
            d = d.get("value") if isinstance(d, dict) else d
            if d and len(d) > 80:
                return d, "open library"
    except Exception:
        pass
    return "", ""


def main():
    lst, out = sys.argv[1], sys.argv[2]
    cap = int(sys.argv[sys.argv.index("--cap-chars") + 1]) if "--cap-chars" in sys.argv else 14000
    os.makedirs(out, exist_ok=True)
    rows = []
    for line in open(lst, encoding="utf-8"):
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        stance, title, author, year, url = line.split("|", 4)
        bid = hashlib.sha1(title.encode()).hexdigest()[:8]
        body, status, full = "", "NOTHING", 0
        if url != "-":
            try:
                t = text_of(url)
                full = len(t)
                if full > 500:
                    body, whole = passages(t, cap)
                    status = "TEXT-WHOLE" if whole else "TEXT-EXCERPT"
            except Exception as e:
                print("TEXT-FAIL", title[:50], type(e).__name__, str(e)[:60])
        if not body:
            body, src = description(title, author)
            if body:
                status = "DESCRIPTION"
                url = url if url != "-" else src
        with open(os.path.join(out, bid + ".txt"), "w", encoding="utf-8") as f:
            f.write(body)
        rows.append([bid, stance, status, str(len(body)), str(full), title, author, year, url])
        time.sleep(0.8)
    with open(os.path.join(out, "_index.tsv"), "w", encoding="utf-8") as f:
        for r in rows:
            f.write("\t".join(r) + "\n")
    c = {}
    for r in rows:
        c[r[2]] = c.get(r[2], 0) + 1
    print("books", len(rows), c, "chars", sum(int(r[3]) for r in rows))


if __name__ == "__main__":
    main()
