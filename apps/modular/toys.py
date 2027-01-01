"""The three pages, made from index.html: the workshop as it is, the Soup and the games with only their own rooms and scripts."""
import json
import pathlib
import re
import sys

SKIP = {"index": "pot brew museum liar games", "soup": "liar rewind apart real games shopkinds shop", "games": "pot brew museum rewind apart real shopkinds shop"}
TOP = {
    "soup": ("GHM Soup", "A pot that breeds harnesses", "+ Stranger",
             "A living pot of GithubMaster (GHM) modules. They meet leaked keys, runaway output and other troubles, GHM's real code decides who catches what, and the ones that catch breed. Scoop out the best as a setup. No Claude usage."),
    "games": ("GHM games", "Two puzzles with GHM’s real code", "+ Parts",
              "Two puzzle games played with the real modules of GithubMaster (GHM): find the module that has been tampered with, and solve the puzzle of the day. No Claude usage."),
}


def pages(index, urls=None):
    out = {}
    for name in ("index", "soup", "games"):
        t = index
        for s in SKIP[name].split():
            assert f'<script src="{s}.js"></script>' in t, s
            t = t.replace(f'<script src="{s}.js"></script>', "")
        if name in TOP:
            title, small, parts, say = TOP[name]
            t = t.replace("<body>", f'<body data-toy="{name}" class="{"home" if name == "games" else name}">')
            t = re.sub(r'<button id="flip".*?</button>|<section id="shop".*?</section>\n?|<link rel="stylesheet" href="shop.css">', "", t)  # the workshop is the first page's
            t = t.replace("<title>GHM modular</title>", f"<title>{title}</title>")
            t = re.sub(r"<h1>.*?</h1>", f"<h1>{title}<small>{small}</small></h1>", t)
            t = t.replace("+ Modules</button>", parts + "</button>", 1)
            t = re.sub(r'(<meta name="claude:search" content=")[^"]*', lambda m: m[1] + say, t)
        if urls:
            t = t.replace('<script src="toy.js">', f"<script>window.TOYURL={json.dumps(urls)}</script>" + '<script src="toy.js">')
        out[name + ".html"] = t
    return out


if __name__ == "__main__":
    src, to = map(pathlib.Path, sys.argv[1:3])
    for n, t in pages(src.read_text(encoding="utf-8")).items():
        (to / n).write_text(t, encoding="utf-8")
