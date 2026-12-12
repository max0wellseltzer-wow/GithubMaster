"""discover2.py: a second, wider pass over published transcripts. usage: python -I discover2.py <talks.txt> <out_list.txt>"""
import os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "pylib"))
import requests
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/120 Safari/537.36"}
have = {l.split("|", 1)[1].strip() for l in open(sys.argv[1], encoding="utf-8") if "|" in l}
r = requests.get("https://api.github.com/repos/ChatPRD/lennys-podcast-transcripts/git/trees/main?recursive=1", headers=UA, timeout=40)
eps = sorted({p["path"].split("/")[1] for p in r.json()["tree"] if p["path"].startswith("episodes/") and p["path"].endswith("transcript.md")})
want = re.compile(r"mollick|krieger|benjamin-mann|mann|kevin-weil|nick-turley|logan-kilpatrick|aparna|howie-liu|dhanji|tobi|hinton|annie-duke|jason-fried|ryan-singer|"
                  r"nir-eyal|shreyas|andrew-ng|guillermo|dylan-field|anton|nicole-forsgren|gergely|kent-beck|melissa-perri|elena|inbal|ben-horowitz|tomer|sherwin", re.I)
hits = [e for e in eps if want.search(e)]
print("lenny episodes", len(eps), "wider hits", len(hits), hits[:40])
out = [f"talk|https://raw.githubusercontent.com/ChatPRD/lennys-podcast-transcripts/main/episodes/{e}/transcript.md" for e in hits]
out += """talk|https://calteches.library.caltech.edu/51/2/CargoCult.htm
talk|https://www.cs.utexas.edu/~EWD/transcriptions/EWD03xx/EWD340.html
talk|https://news.stanford.edu/stories/2005/06/youve-got-find-love-jobs-says
talk|https://fs.blog/david-foster-wallace-this-is-water/
talk|https://www.dwarkesh.com/p/gwern-branwen
talk|https://www.dwarkesh.com/p/john-schulman
talk|https://www.latent.space/p/manus
talk|https://www.latent.space/p/mcp
talk|https://www.latent.space/p/openai-harness
talk|https://www.lennysnewsletter.com/p/ai-prompt-engineering-in-2025-sander-schulhoff""".splitlines()
out = [l for l in out if l.split("|", 1)[1] not in have]
open(sys.argv[2], "w", encoding="utf-8").write("\n".join(out[:34]) + "\n")
print("list", len(out[:34]))
