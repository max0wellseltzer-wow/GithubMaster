"""arts.py: fetch a list of web pages to plain text, one file each, politely.

usage: python -I arts.py <list.txt> <out_dir> [--cap-chars N]
List lines are `stance|url`. arXiv abstract links are fetched as their HTML full text. Prints one line per failure and
writes <out_dir>/_index.tsv (id, stance, chars, status, url, title).
"""
import hashlib, os, re, sys, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "pylib"))
import requests, trafilatura

UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120 Safari/537.36"}


def get(url):
    r = requests.get(url, headers=UA, timeout=40)
    r.raise_for_status()
    return r.text, r.headers.get("content-type", "")


def fetch(url):
    alts = [url]
    m = re.match(r"https://arxiv\.org/abs/(\S+)", url)
    if m:
        alts = [f"https://arxiv.org/html/{m.group(1)}", f"https://ar5iv.labs.arxiv.org/html/{m.group(1)}", url]
    if url.endswith(".md") or "raw.githubusercontent" in url:
        html, _ = get(url)
        return html, url.split("/")[-1]
    err = None
    for u in alts:
        try:
            html, _ = get(u)
            text = trafilatura.extract(html, include_comments=False, include_tables=True, favor_recall=True)
            if text and len(text) > 800:
                meta = trafilatura.extract_metadata(html)
                return text, (meta.title if meta and meta.title else u)
            err = f"thin {len(text or '')}"
        except Exception as e:
            err = f"{type(e).__name__} {str(e)[:60]}"
    raise RuntimeError(err)


def main():
    lst, out = sys.argv[1], sys.argv[2]
    cap = int(sys.argv[sys.argv.index("--cap-chars") + 1]) if "--cap-chars" in sys.argv else 0
    os.makedirs(out, exist_ok=True)
    rows, done = [], {}
    idx = os.path.join(out, "_index.tsv")
    if os.path.exists(idx):
        for l in open(idx, encoding="utf-8"):
            p = l.rstrip("\n").split("\t")
            if p[3] == "ok":
                done[p[4]] = p
    for line in open(lst, encoding="utf-8"):
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        stance, url = line.split("|", 1)
        if url in done:
            rows.append(done[url])
            continue
        aid = hashlib.sha1(url.encode()).hexdigest()[:8]
        try:
            text, title = fetch(url)
            full = len(text)
            if cap and full > cap:
                text = text[:cap]
            with open(os.path.join(out, aid + ".txt"), "w", encoding="utf-8") as f:
                f.write(text)
            rows.append([aid, stance, str(full), "ok", url, re.sub(r"\s+", " ", title or "")[:120]])
        except Exception as e:
            rows.append([aid, stance, "0", "fail", url, str(e)[:80]])
            print("FAIL", url[:90], str(e)[:60])
        time.sleep(1.2)
    with open(idx, "w", encoding="utf-8") as f:
        for r in rows:
            f.write("\t".join(r) + "\n")
    ok = [r for r in rows if r[3] == "ok"]
    print(f"ok {len(ok)} of {len(rows)}; chars {sum(int(r[2]) for r in ok)}")


if __name__ == "__main__":
    main()
