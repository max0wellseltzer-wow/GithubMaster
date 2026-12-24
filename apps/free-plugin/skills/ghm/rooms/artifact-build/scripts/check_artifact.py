"""Static check of a single-file HTML artifact: ids the script uses that the markup lacks, inline handlers that
are never defined, browser storage (unsupported in claude.ai artifacts), network calls, unbalanced tags.
    python3 check_artifact.py app.html      prints one line per problem, then OK or N PROBLEMS; exit 1 on problems
    python3 check_artifact.py --selftest"""
import re
import sys
from html.parser import HTMLParser

VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "source", "track", "wbr"}


class Scan(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.ids, self.handlers, self.stack, self.bad, self.scripts, self.in_script = set(), set(), [], [], [], False

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if a.get("id"):
            self.ids.add(a["id"])
        for k, v in attrs:
            if k.startswith("on") and v:
                m = re.match(r"\s*([A-Za-z_$][\w$]*)\s*\(", v)
                if m:
                    self.handlers.add(m.group(1))
        if tag == "script":
            self.in_script = True
            if a.get("src") and "cdnjs.cloudflare.com" not in a["src"]:
                self.bad.append(f"script from outside cdnjs: {a['src']}")
        if tag not in VOID:
            self.stack.append(tag)

    def handle_endtag(self, tag):
        if tag == "script":
            self.in_script = False
        if tag in VOID:
            return
        if tag in self.stack:
            while self.stack and self.stack[-1] != tag:
                self.bad.append(f"<{self.stack.pop()}> not closed before </{tag}>")
            self.stack.pop()
        else:
            self.bad.append(f"</{tag}> with no opening tag")

    def handle_data(self, data):
        if self.in_script:
            self.scripts.append(data)


def check(html):
    s = Scan(); s.feed(html); s.close()
    js = "\n".join(s.scripts)
    out = list(s.bad)
    out += [f"<{t}> never closed" for t in s.stack if t not in ("html", "body", "head", "p", "li")]
    for pat in (r"getElementById\(\s*['\"]([\w-]+)['\"]", r"querySelector(?:All)?\(\s*['\"]#([\w-]+)['\"]"):
        for i in sorted(set(re.findall(pat, js))):
            if i not in s.ids and not re.search(rf"\.id\s*=\s*['\"]{re.escape(i)}['\"]|id=\\?['\"]{re.escape(i)}", js):
                out.append(f"script uses #{i}, which no element has")
    defined = set(re.findall(r"function\s+([A-Za-z_$][\w$]*)", js)) | set(
        re.findall(r"(?:const|let|var|window\.)\s*([A-Za-z_$][\w$]*)\s*=", js))
    out += [f"handler {h}() is never defined" for h in sorted(s.handlers - defined)]
    if re.search(r"\b(localStorage|sessionStorage)\b", js):
        out.append("uses localStorage/sessionStorage: claude.ai artifacts have no storage")
    if re.search(r"\bfetch\s*\(|XMLHttpRequest|new\s+WebSocket", js):
        out.append("makes network calls: artifacts cannot rely on them")
    return out


def selftest():
    good = "<html><body><input id='a'><button onclick='go()'>x</button><p id='o'></p><script>function go(){document.getElementById('o').textContent=document.getElementById('a').value}</script></body></html>"
    bad = "<html><body><div><button onclick='run()'>x</button><script>localStorage.x=1;document.getElementById('nope')</script></body></html>"
    assert check(good) == [], check(good)
    b = check(bad)
    assert any("#nope" in x for x in b) and any("run()" in x for x in b) and any("localStorage" in x for x in b) and any("<div>" in x for x in b), b
    print("selftest: ok")


if __name__ == "__main__":
    if sys.argv[1:] == ["--selftest"]:
        selftest(); sys.exit(0)
    if len(sys.argv) != 2 or sys.argv[1] in ("-h", "--help"):
        sys.exit(print(__doc__) if sys.argv[1:] in (["-h"], ["--help"]) else __doc__)
    try:
        probs = check(open(sys.argv[1], encoding="utf-8").read())
    except (OSError, UnicodeDecodeError) as e:
        sys.exit(f"check_artifact: cannot read {sys.argv[1]}: {e}")
    print("\n".join(probs) or "OK")
    if probs:
        print(f"{len(probs)} PROBLEMS")
    sys.exit(1 if probs else 0)
