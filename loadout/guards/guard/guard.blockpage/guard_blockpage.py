"""guard.blockpage: notes in one line when a fetched result is not the page: a bot wall, a block page or an empty script
shell. "Got bytes" is not "got the page".

    PostToolUse hook:  python -S -B .claude/hooks/guard_blockpage.py --hook
    python guard_blockpage.py --scan <file or folder>...     which files would be taken for a block page
    python guard_blockpage.py --selftest

Read after WebFetch, a browser or crawl tool (an mcp__ tool named for it) and a shell command that runs curl, wget or
Invoke-WebRequest on a URL. Never on Read or Grep: a saved fixture or an article about walls is not a fetch. It never
blocks; it adds one line, so the session does not report a wall's words as the page's.

What counts: status 429; status 403 or 503 on an HTML page; and, only on a page with under SHORT characters of visible
text, a wall's own words or script (WALLS), or HTML that is scripts with under BARE characters to read. A real article
is longer than SHORT, and a JSON answer is data, never a wall.

The idea of judging the page after the fetch, and the vendors to look for, are from crawl4ai's antibot_detector.py
(Apache-2.0, unclecode/crawl4ai). That one errs on the side of detection because it has a second fetcher to fall back
to; a note in a session does not, so this one says nothing when unsure: it takes no short page or plain text for a wall
without one of the signs. Standard library only.
Cost every session: 0 bytes at start; one python -S run per WebFetch, browser or shell call; one line when it speaks.
"""

from __future__ import annotations

import html
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)] + [str(p / "kits") for p in HERE.parents if p.name == "loadout"][:1]
import hookkit as kit  # noqa: E402

CAP, SHORT, BARE = 400_000, 1500, 50        # characters read; visible text a wall stays under; and a bare shell
I = re.I | re.S
WALLS = [   # (what is said, pattern): looked for in a short page's raw text and in its visible text
    ("Cloudflare browser check", r"<title>\s*just a moment|\bjust a moment\b.{0,300}(?:checking|verif|enable javascript)"
                                 r"|checking your browser before|enable javascript and cookies to continue"
                                 r"|/cdn-cgi/challenge-platform/\S{0,120}orchestrate|__cf_chl_"),
    ("Cloudflare block", r"attention required!\s*\|\s*cloudflare|sorry, you have been blocked|class=[\"']cf-error-code"),
    ("Akamai block", r"pardon our interruption|access denied.{0,400}(?:reference\s*#\s*\d+\.|you don't have permission to access)"),
    ("DataDome captcha", r"captcha-delivery\.com"),
    ("PerimeterX block", r"window\._pxAppId\s*=|captcha\.px-cdn\.net|press (?:&|and) hold to confirm you are"),
    ("Imperva block", r"_Incapsula_Resource|incapsula incident id"),
    ("human check", r"(?:verify(?:ing)?|confirm|prove) (?:that )?(?:you are|you're) (?:a )?(?:human|not a (?:ro)?bot)"
                    r"|are you a robot\?|unusual traffic from your computer network|complete the (?:security check|captcha) to"),
    ("network block", r"blocked by network security|the requested url was rejected\. please consult"),
    ("needs JavaScript", r"(?:you need to|please) enable javascript to (?:run|view|use) th|javascript is (?:disabled|required)"
                         r" (?:in your browser|to view)"),
]
WALLS = [(name, re.compile(pattern, I)) for name, pattern in WALLS]
MARKUP = re.compile(r"<(?:!doctype html|html|head|body|script|meta|title|div)\b", re.I)
UNSEEN = re.compile(r"<(script|style|template|svg)\b.*?(?:</\1\s*>|$)|<!--.*?(?:-->|$)|<title\b[^<>]*>[^<]*</title\s*>", I)
FETCHERS = re.compile(r"^mcp__.*(?:fetch|browser|navigate|crawl|scrape|snapshot|page)", re.I)
SHELL = re.compile(r"\b(?:curl|wget|Invoke-WebRequest|iwr)\b.*https?://|https?://.*\b(?:curl|wget)\b", I)
STATUS = re.compile(r"^HTTP/[\d.]+ (\d{3})\b", re.M)      # curl -i, -I or -v: the last one is the page's own


def visible(text: str) -> str:
    """What a reader would see: markup, scripts, styles, comments and the title taken out of HTML; other text as it is."""
    if MARKUP.search(text[:4000]):
        text = html.unescape(re.sub(r"<[^<>]*>", " ", UNSEEN.sub(" ", text)))
    return " ".join(text.split())


def block_reason(text: str, status: int | None = None) -> str:
    """Why this is not the page that was asked for, or "" when it may be."""
    text = text[:CAP].strip()
    heads = STATUS.findall(text)
    status = int(heads[-1]) if status is None and heads else status
    if status == 429:
        return "HTTP 429, rate limited"
    if text[:1] in ("{", "["):
        return ""
    is_html = bool(MARKUP.search(text[:4000]))
    if status in (403, 503) and is_html:
        return f"HTTP {status}"
    seen = visible(text)
    if len(seen) >= SHORT:
        return ""
    head = text[:20000]
    for name, wall in WALLS:
        if wall.search(head) or wall.search(seen):
            return name
    if is_html and len(seen) < BARE and "<script" in text.lower():
        return "an empty script shell"
    return ""


def fetched(ev: dict) -> tuple:
    """(text, status or None) of a result that came from the web; ("", None) for any other tool."""
    tool, given, got = str(ev.get("tool_name") or ""), ev.get("tool_input"), ev.get("tool_response")
    shell = tool in ("Bash", "PowerShell") and SHELL.search(str((given or {}).get("command") or ""))
    if not (shell or tool == "WebFetch" or FETCHERS.search(tool)):
        return "", None
    if isinstance(got, dict):
        code = got.get("code")
        text = next((got[k] for k in ("result", "stdout", "text", "content") if got.get(k)), "")
    else:
        code, text = None, got
    if isinstance(text, list):
        text = "\n".join(str(part.get("text", "")) for part in text if isinstance(part, dict))
    return (text if isinstance(text, str) else ""), (code if isinstance(code, int) else None)


def reply(ev: dict) -> dict | None:
    if ev.get("hook_event_name") != "PostToolUse":
        return None
    text, status = fetched(ev)
    why = block_reason(text, status) if text else ""
    if not why:
        return None
    return kit.context("PostToolUse", f"[guard.blockpage] the result of {ev.get('tool_name')} is not the page ({why}): take "
                                      "no facts from it; say the page could not be read, or ask the person for its text.")


def scan(paths: list) -> list:
    """Each text file under paths that would be taken for a block page had a fetch returned it: 'path: why'."""
    out = []
    for top in map(Path, paths):
        for f in sorted([top] if top.is_file() else top.rglob("*")):
            if not f.is_file() or any(p in (".git", "archived", "__pycache__", "node_modules") for p in f.parts):
                continue
            try:
                with f.open("rb") as handle:
                    data = handle.read(CAP)
            except OSError:
                continue
            why = "" if b"\0" in data or not data.strip() else block_reason(data.decode("utf-8", "replace"))
            out += [f"{f}: {why}"] if why else []
    return out


def selftest() -> int:
    def said(tool, response, command="curl -s https://x.example/", event="PostToolUse"):
        ev = {"hook_event_name": event, "tool_name": tool, "tool_input": {"command": command}, "tool_response": response}
        return ((reply(ev) or {}).get("hookSpecificOutput") or {}).get("additionalContext", "")

    page = "<!doctype html><html><head><title>{}</title></head><body>{}</body></html>".format
    walls = {
        "cloudflare": page("Just a moment...", "<noscript>Enable JavaScript and cookies to continue</noscript>"),
        "akamai": page("Access Denied", "<h1>Access Denied</h1>You don't have permission to access this server."),
        "human": "Verify you are human\n\nComplete the action below.",
        "shell": page("App", '<div id="root"></div><script src="/m.js"></script>'),
        "429 head": "HTTP/2 429\ncontent-type: text/plain\n\nslow down",
        "403 page": "HTTP/1.1 403 Forbidden\n\n" + page("403", "<h1>Forbidden</h1>"),
    }
    real = {
        "short page": page("Hello", "<p>Hello world.</p>"),
        "article": page("Bots", "<p>Sites ask you to verify you are human.</p>" + "<p>More text. </p>" * 200),
        "markdown": "# Release notes\n\n- fixed a crash\n",
        "json 403": 'HTTP/2 403\n\n{"message": "Resource not accessible"}',
        "json body": '{"error": "verify you are human"}',
        "cf on a real page": page("Shop", "<p>Tea, 4 kinds.</p>" * 20 + '<script src="/cdn-cgi/challenge-platform/scripts/jsd/main.js"></script>'),
    }
    bad = [f"missed {name}" for name, text in walls.items() if "not the page" not in said("Bash", {"stdout": text})]
    bad += [f"spoke on {name}" for name, text in real.items() if said("Bash", {"stdout": text})]
    bad += ["missed a WebFetch 429"] * ("429" not in said("WebFetch", {"code": 429, "result": "Too many requests"}))
    bad += ["missed a browser tool"] * (not said("mcp__web__browser_snapshot", [{"type": "text", "text": walls["human"]}]))
    bad += ["spoke on a Read"] * bool(said("Read", {"file": {"content": walls["cloudflare"]}}, "cat x"))
    bad += ["spoke on a shell command that fetched nothing"] * bool(said("Bash", {"stdout": walls["cloudflare"]}, "cat wall.html"))
    bad += ["spoke on a PreToolUse"] * bool(said("WebFetch", {"result": walls["human"]}, event="PreToolUse"))
    bad += ["note is not one line"] * ("\n" in said("WebFetch", {"result": walls["human"]}))
    top = kit.sandbox()
    (top / "wall.html").write_text(walls["cloudflare"], encoding="utf-8")
    got = scan([str(top)])
    bad += [f"scan wrong: {got}"] * (len(got) != 1 or "wall.html: Cloudflare" not in got[0])
    return kit.report("guard.blockpage", bad)


if __name__ == "__main__":
    if sys.argv[1:2] == ["--scan"]:
        found = scan(sys.argv[2:] or ["."])
        print("\n".join(found + [f"guard.blockpage scan: {len(found)} file(s) would be taken for a block page"]))
        sys.exit(0)
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else kit.run(reply)
