"""yt.py: search YouTube without an API key and pull captions to plain text.

usage: python -I yt.py search <out.jsonl> <n> "<query>" ["<query>" ...]
       python -I yt.py caps <out_dir> <id> [<id> ...]     (or @file.txt with one id a line)
Writes <out_dir>/<id>.txt, one line of metadata then the caption text. Skips what is already there.
"""
import json, os, re, sys, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "pylib"))


def search(out, n, queries):
    import yt_dlp
    seen = {}
    if os.path.exists(out):
        for line in open(out, encoding="utf-8"):
            r = json.loads(line)
            seen[r["id"]] = r
    opts = {"quiet": True, "no_warnings": True, "extract_flat": True, "skip_download": True}
    with yt_dlp.YoutubeDL(opts) as y:
        for q in queries:
            try:
                info = y.extract_info(f"ytsearch{n}:{q}", download=False)
            except Exception as e:
                print("SEARCH-FAIL", q, str(e)[:120])
                continue
            added = 0
            for e in info.get("entries") or []:
                if not e or not e.get("id") or e["id"] in seen:
                    continue
                seen[e["id"]] = {"id": e["id"], "title": e.get("title"), "channel": e.get("channel") or e.get("uploader"),
                                 "views": e.get("view_count"), "dur": e.get("duration"), "q": q}
                added += 1
            print(f"{added:3d} new  {q}")
            time.sleep(1)
    with open(out, "w", encoding="utf-8") as f:
        for r in seen.values():
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    print("total", len(seen))


def caps(out_dir, ids):
    from youtube_transcript_api import YouTubeTranscriptApi
    os.makedirs(out_dir, exist_ok=True)
    api = YouTubeTranscriptApi()
    ok = bad = 0
    for vid in ids:
        path = os.path.join(out_dir, vid + ".txt")
        if os.path.exists(path):
            ok += 1
            continue
        try:
            got = api.fetch(vid, languages=["en", "en-US", "en-GB"])
            text = " ".join(s.text.replace("\n", " ") for s in got)
            text = re.sub(r"\s+", " ", re.sub(r"\[(music|applause|laughter)\]", " ", text, flags=re.I)).strip()
            with open(path, "w", encoding="utf-8") as f:
                f.write(text + "\n")
            ok += 1
            print(f"OK   {vid} {len(text)//4} tok")
        except Exception as e:
            bad += 1
            print(f"FAIL {vid} {type(e).__name__}")
            if type(e).__name__ in ("IpBlocked", "RequestBlocked"):
                print("BLOCKED: stopping")
                break
        time.sleep(2.5)
    print("ok", ok, "fail", bad)


if __name__ == "__main__":
    if sys.argv[1] == "search":
        search(sys.argv[2], int(sys.argv[3]), sys.argv[4:])
    else:
        ids = sys.argv[3:]
        if ids and ids[0].startswith("@"):
            ids = [l.strip() for l in open(ids[0][1:], encoding="utf-8") if l.strip()]
        caps(sys.argv[2], ids)
