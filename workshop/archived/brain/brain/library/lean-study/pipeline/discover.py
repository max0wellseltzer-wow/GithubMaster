"""discover.py: find published talk and podcast transcripts at hosts that publish them, and append them to a stance|url list.
usage: python -I discover.py <out_list.txt>"""
import os, re, sys, json, subprocess
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "pylib"))
import requests
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/120 Safari/537.36"}
KEY = re.compile(r"context|prompt|token|claude|agent|cost|eval|mcp|cach|memory|coding|vibe|harness|skill|spec|tool|compress|harden|efficien", re.I)
out = []

# AI Engineer talks
try:
    html = requests.get("https://www.ai.engineer/talks", headers=UA, timeout=40).text
    links = sorted(set(re.findall(r'href="(/talks/[^"#?]+)"', html)))
    hits = [l for l in links if KEY.search(l)]
    print("ai.engineer links", len(links), "matching", len(hits), hits[:4])
    t = requests.get("https://www.ai.engineer/talks/_BRhRh7mOX0-prompt-engineering-ai-red-teaming", headers=UA, timeout=40).text
    print("ai.engineer sample page chars", len(t), "has transcript word", t.lower().count("transcript"))
    out += ["talk|https://www.ai.engineer" + l for l in hits[:45]]
except Exception as e:
    print("ai.engineer FAIL", e)

# Lenny's published transcripts
for repo in ("ChatPRD/lennys-podcast-transcripts",):
    try:
        for branch in ("main", "master"):
            r = requests.get(f"https://api.github.com/repos/{repo}/git/trees/{branch}?recursive=1", headers=UA, timeout=40)
            if r.status_code == 200:
                paths = [x["path"] for x in r.json().get("tree", []) if x["path"].endswith((".md", ".txt"))]
                print(repo, "files", len(paths), paths[:2])
                k2 = re.compile(r"boris|cherny|schulhoff|karpathy|amodei|mollick|krieger|cat-wu|simon-willison|swyx|ai-|prompt|claude|agent|hamel|shreya|chip|huyen|cursor|truell|replit|masad|lovable", re.I)
                hits = [p for p in paths if k2.search(p)]
                print("matching", len(hits), hits[:6])
                out += [f"talk|https://raw.githubusercontent.com/{repo}/{branch}/{p}" for p in hits[:22]]
                break
    except Exception as e:
        print(repo, "FAIL", e)

# Rich Hickey's and others' talks, as transcribed by the community
try:
    r = requests.get("https://api.github.com/repos/matthiasn/talk-transcripts/git/trees/master?recursive=1", headers=UA, timeout=40)
    paths = [x["path"] for x in r.json().get("tree", []) if x["path"].endswith(".md")]
    k3 = re.compile(r"SimpleMadeEasy|Hammock|ValueOfValues|AreWeThereYet|EffectivePrograms|DesignCompositionPerformance|LanguageSystem", re.I)
    hits = [p for p in paths if k3.search(p)]
    print("talk-transcripts", len(paths), hits[:7])
    out += ["talk|https://raw.githubusercontent.com/matthiasn/talk-transcripts/master/" + p for p in hits[:7]]
except Exception as e:
    print("talk-transcripts FAIL", e)

known = """talk|https://cdn.billmill.org/static/yt-transcribe/karpathy/httpswwwyoutubecomwatchvLCEmiRjPEtQ.html
talk|https://www.latent.space/p/s3
talk|https://newsletter.pragmaticengineer.com/p/building-claude-code-with-boris-cherny
talk|https://raw.githubusercontent.com/shanraisshan/claude-code-best-practice/main/videos/claude-boris-pragmatic-engineer-04-mar-26.md
talk|https://podscan.fm/podcasts/the-pragmatic-engineer/episodes/context-engineering-with-dex-horthy
talk|https://gauntletai.com/night-school/transcripts/planning-specs-and-decision-logs.txt
talk|https://www.cognitiverevolution.ai/ignore-previous-instructions-listen-to-this-interview-sander-schulhoff-ceo-learnprompting-org/
talk|https://httta.substack.com/p/ep03-an-interview-with-sander-schulhoff-a6f
talk|https://claude.com/code-with-claude/session/sf-live-coding-session-with-boris-cherny-and-jarred-sumner
talk|https://www.dwarkesh.com/p/andrej-karpathy
talk|https://www.dwarkesh.com/p/richard-sutton
talk|https://www.dwarkesh.com/p/sholto-trenton-2
talk|https://www.dwarkesh.com/p/dario-amodei
talk|https://www.dwarkesh.com/p/ilya-sutskever-2
talk|https://www.dwarkesh.com/p/satya-nadella
talk|https://lexfridman.com/dario-amodei-transcript/
talk|https://lexfridman.com/cursor-team-transcript/
talk|https://lexfridman.com/andrej-karpathy-transcript/
talk|https://www.latent.space/p/claude-code
talk|https://www.latent.space/p/cursor
talk|https://www.latent.space/p/cognition
talk|https://jamesclear.com/great-speeches/you-and-your-research-by-richard-w-hamming
talk|https://jamesclear.com/great-speeches/cargo-cult-science-by-richard-feynman
talk|https://jamesclear.com/great-speeches/inventing-on-principle-by-bret-victor
talk|https://singjupost.com/?p=54818""".splitlines()
out += known
seen, final = set(), []
for l in out:
    u = l.split("|", 1)[1]
    if u not in seen:
        seen.add(u)
        final.append(l)
open(sys.argv[1], "w", encoding="utf-8").write("\n".join(final) + "\n")
print("list", len(final))
