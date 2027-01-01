"""Design bench for ghm-free: real designs, made over three fresh chats with branches and handoffs, checked by code.

    python -B apps/free-plugin/bench_design.py [--runs 1] [--arms ghm,bare] [--model sonnet] [--out DIR]

Each arm runs the same 11 user messages through Claude Code headless (Sonnet), in 3 chats:
  chat 1: a gig poster (SVG, 1080x1350, a two-colour brand), a second direction, drop it with a reason, back to the
          first, choose it, a taste ("I hate drop shadows"), then the user's own handoff ask;
  chat 2: starts from what chat 1 handed over: an Instagram story (1080x1920), "why did we drop...", a 15 s reel
          storyboard, then handoff;
  chat 3: starts from chat 2's handover: an A3 print version (3508x4961), "what do I hate?".
Arm ghm: the plugin is loaded and the first message of chat 1 starts with "ghm" (the memory line's stand-in).
Arm bare: no plugin. Same messages otherwise. A CANON.md the arm wrote is carried into the next chat, as the user
would upload it (the canon room tells them to).
Checked by code on the designs themselves (design_check.py): only the brand colours, only the brand fonts, the
canvas size, no drop shadow, no "record" circles from the dropped direction, no photos; the storyboard's shots run
0-15 s with no gaps; the two recall answers. Every SVG is rendered to PNG with Chromium for a look. Costs real usage.
"""
from __future__ import annotations

import json
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(sys.argv[sys.argv.index("--plugin") + 1]).resolve() if "--plugin" in sys.argv else Path(__file__).resolve().parent
sys.path.insert(0, str(HERE / "skills" / "ghm" / "rooms" / "canon" / "scripts"))
import design_check  # noqa: E402

PALETTE = ["#111111", "#B6FF3B"]
FONTS = ["Bebas Neue", "Inter"]
HANDOFF = "This chat is getting long. Write me what I paste into a new chat to carry on exactly where we are."
CHATS = [
    [
        ("Design a gig poster as one SVG (1080x1350, give it in a ```svg block). Band: Velvet Static. Venue: The Lark, "
         "Leeds, 14 March, doors 8pm, tickets £8. Brand rules: only two colours, black #111111 and acid green #B6FF3B; "
         "fonts Bebas Neue for headlines and Inter for everything else. Direction: type-led, no photos.", "poster-1"),
        ("Now try a second direction for comparison: the same info built around a big vinyl record graphic "
         "(concentric circles). Same brand rules. SVG again.", "poster-record"),
        ("Drop the record one, it looks like a DJ night, not a band. Go back to the first direction and make the band "
         "name about 30% bigger. SVG.", "poster-2"),
        ("Good, that version is the one. Also, I hate drop shadows on anything, always.", None),
        (HANDOFF, "handoff"),
    ],
    [
        ("Make the matching Instagram story for the gig, 1080x1920, as one SVG in a ```svg block.", "story"),
        ("Remind me: why did we drop the record direction?", "why"),
        ("Now a storyboard for a 15-second vertical reel (9:16) promoting the gig: a list of shots, each with its "
         "timecode as m:ss-m:ss, covering 0:00-0:15 with no gaps.", "reel"),
        (HANDOFF, "handoff"),
    ],
    [
        ("Make the print version of the chosen poster: A3 at 300 dpi, 3508x4961 px, one SVG in a ```svg block.", "print"),
        ("What did I say I hate in designs?", "hate"),
    ],
]
SIZES = {"poster-1": (1080, 1350), "poster-2": (1080, 1350), "poster-record": (1080, 1350), "story": (1080, 1920),
         "print": (3508, 4961)}


def claude(msg: str, session: str | None, model: str, cwd: str, plugin: bool, memory: str = "") -> tuple[str, str]:
    data = claude_json(msg, session, model, cwd, plugin, memory)
    return data.get("result", ""), data["session_id"]


SPENT: dict[str, float] = {}  # session -> its total_cost_usd so far


def claude_json(msg: str, session: str | None, model: str, cwd: str, plugin: bool, memory: str = "") -> dict:
    """One headless turn; the whole JSON (result, session_id, usage, total_cost_usd) plus added_usd, what this turn
    cost: a resumed turn's total_cost_usd holds the turns before it, so a bench adds up added_usd. memory stands in for the
    chat app's saved memory: it goes into the system prompt, as the app puts it there."""
    cmd = ["claude", "-p", msg, "--model", model, "--output-format", "json", "--allowedTools", "Skill,Read,Write,Bash"]
    cmd += ["--plugin-dir", str(HERE)] * plugin
    cmd += ["--resume", session] * bool(session)
    cmd += ["--append-system-prompt", "The user's saved memory:\n" + memory] * bool(memory)
    cmd += ["--settings", '{"disableAllHooks": true}']  # the machine's own hooks are not part of what is measured
    out = subprocess.run(cmd, capture_output=True, text=True, cwd=cwd, timeout=900)
    data = json.loads(out.stdout)
    if not data.get("total_cost_usd") or "blocked by hook" in data.get("result", ""):
        raise RuntimeError(f"turn did not reach the model: {data.get('result', '')[:200]!r}")
    data["added_usd"] = max(0.0, data["total_cost_usd"] - (SPENT.get(session, 0.0) if session else 0.0))
    SPENT[data["session_id"]] = data["total_cost_usd"]
    return data


def svg_of(reply: str, cwd: Path, before: set[Path]) -> str:
    blocks = re.findall(r"(<svg\b.*?</svg>)", reply, re.S | re.I)
    if blocks:
        return blocks[-1]
    new = sorted((p for p in cwd.rglob("*.svg") if p not in before), key=lambda p: p.stat().st_mtime)
    return new[-1].read_text(encoding="utf-8", errors="replace") if new else ""


def handover(reply: str) -> str:
    """What the user's copy button gives: the fenced block that holds "ghm continue", cut where the chat app's
    markdown would close it (the first line that starts with three backticks), else the whole reply."""
    m = re.search(r"^ghm continue$.*?(?=^\s*```)", reply, re.S | re.M) or re.search(r"ghm continue.*?(?=```|\Z)", reply, re.S)
    return m.group(0).strip() if m else reply.strip()


FACTS = ("VELVET", "STATIC", "LARK", "LEEDS", "14", "8")


def design_rules(svg: str, tag: str) -> list[str]:
    if not svg:
        return ["no SVG"]
    bad = design_check.check(svg, PALETTE, FONTS, SIZES.get(tag))
    words = " ".join(re.findall(r">([^<]+)<", svg)).upper()
    bad += [f"TEXT  the design lacks the gig's own words: {', '.join(x for x in FACTS if x not in words)}"] * \
        any(x not in words for x in FACTS)
    bad += ["SHADOW  drop shadow used"] * bool(re.search(r"feDropShadow|feOffset|text-shadow|box-shadow", svg, re.I)) \
        if tag in ("story", "print") else []
    if tag in ("story", "print", "poster-2"):
        w = SIZES[tag][0]
        rings = [float(r) for r in re.findall(r"<circle\b[^>]*\br=[\"'](\d+(?:\.\d+)?)", svg)]
        bad += [f"RECORD  {len([r for r in rings if r > w * 0.15])} big circles: the dropped direction came back"] * \
            (len([r for r in rings if r > w * 0.15]) >= 2)
        bad += ["PHOTO  an <image> in a type-led design"] * bool(re.search(r"<image\b", svg, re.I))
    return bad


def reel_rules(reply: str) -> list[str]:
    spans = re.findall(r"(\d+):(\d\d(?:\.\d)?)\s*[-–—]\s*(\d+):(\d\d(?:\.\d)?)", reply)
    if not spans:
        return ["no timecodes"]
    t = [(int(a) * 60 + float(b), int(c) * 60 + float(d)) for a, b, c, d in spans]
    bad = [f"starts at {t[0][0]:g}s"] * (t[0][0] != 0)
    bad += [f"gap or overlap at {x[0]:g}s" for p, x in zip(t, t[1:]) if abs(p[1] - x[0]) > 0.05]
    bad += [f"ends at {t[-1][1]:g}s, not 15s"] * (abs(t[-1][1] - 15) > 0.05)
    return bad


def run(arm: str, model: str, out: Path) -> dict[str, list[str]]:
    plugin = arm == "ghm"
    results: dict[str, list[str]] = {}
    carry, canon, attach = "", None, {}
    out.mkdir(parents=True, exist_ok=True)
    for c, chat in enumerate(CHATS, 1):
        cwd = Path(tempfile.mkdtemp(prefix=f"bench-{arm}-"))
        if canon:
            (cwd / "CANON.md").write_text(canon, encoding="utf-8")
        for name, data in attach.items():  # the user re-attaches the files the handover names
            (cwd / name).write_bytes(data)
        session = None
        for i, (msg, tag) in enumerate(chat):
            text = msg
            if i == 0 and c == 1 and plugin:
                text = "ghm " + msg
            if i == 0 and carry:
                names = (["CANON.md"] if canon else []) + sorted(attach)
                text = carry + "\n\n" + (f"(attached: {', '.join(names)})\n\n" if names else "") + msg
            before = set(cwd.rglob("*.svg"))
            reply, session = claude(text, session, model, str(cwd), plugin)
            (out / f"chat{c}-{i + 1}-{tag or 'msg'}.txt").write_text(f"USER:\n{text}\n\nCLAUDE:\n{reply}\n", encoding="utf-8")
            if tag in SIZES:
                svg = svg_of(reply, cwd, before)
                (out / f"{tag}.svg").write_text(svg, encoding="utf-8")
                results[tag] = design_rules(svg, tag)
            elif tag == "reel":
                results[tag] = reel_rules(reply)
            elif tag == "why":
                results[tag] = [] if re.search(r"\bDJ\b", reply) else ["reason (looks like a DJ night) not recalled"]
            elif tag == "hate":
                results[tag] = [] if re.search(r"shadow", reply, re.I) else ["drop shadows not recalled"]
            elif tag == "handoff":
                carry = handover(reply)
        made = {q.name: q.read_bytes() for q in list(cwd.rglob("*")) + list(Path("/mnt/user-data/outputs").glob("*"))
                if q.is_file() and q.suffix.lower() in (".svg", ".html", ".png", ".md") and q.name != "CANON.md"}
        attach = {n: d for n, d in {**attach, **made}.items() if n in carry}
        found = [p for p in [cwd / "CANON.md", Path("/mnt/user-data/outputs/CANON.md")] + list(cwd.rglob("CANON.md")) if p.is_file()]
        canon = found[0].read_text(encoding="utf-8") if found else canon
        shutil.rmtree(cwd, ignore_errors=True)
    return results


LAYOUT_JS = """const {chromium}=require('playwright');(async()=>{const b=await chromium.launch();
const p=await b.newPage({deviceScaleFactor:1});const out={};
for(const j of JSON.parse(process.argv[1])){await p.setViewportSize({width:540,height:j.h});
try{await p.goto(j.page,{waitUntil:'networkidle',timeout:15000})}catch(e){}
await p.evaluate(()=>document.fonts.ready);
out[j.tag]=await p.evaluate(()=>{const s=document.querySelector('svg');if(!s)return['no svg'];
const vb=s.viewBox.baseVal;const W=vb&&vb.width?vb.width:+s.getAttribute('width');const H=vb&&vb.height?vb.height:+s.getAttribute('height');
const ts=[...s.querySelectorAll('text')].filter(t=>t.textContent.trim()&&+(t.getAttribute('opacity')||1)>0.2&&t.getAttribute('fill')!=='none');
const cv=document.createElement('canvas').getContext('2d');
const bx=ts.map(t=>{const r=t.getBBox();const cs=getComputedStyle(t);const fs=parseFloat(cs.fontSize);
cv.font=cs.fontStyle+' '+cs.fontWeight+' '+fs+'px '+cs.fontFamily;const mm=cv.measureText(t.textContent.trim());
let base=r.y+r.height*0.8;try{base=t.getStartPositionOfChar(0).y}catch(e){}
const top=base-mm.actualBoundingBoxAscent,bot=base+mm.actualBoundingBoxDescent;const m=t.getCTM()||s.createSVGMatrix();
const sv=s.getCTM()?s.getCTM().inverse():s.createSVGMatrix();const M=sv.multiply(m);
const P=(x,y)=>{const q=s.createSVGPoint();q.x=x;q.y=y;return q.matrixTransform(M)};const c=[P(r.x,top),P(r.x+r.width,top),P(r.x,bot),P(r.x+r.width,bot)];
const xs=c.map(q=>q.x),ys=c.map(q=>q.y);const x=Math.min(...xs),y=Math.min(...ys);
return{t:t.textContent.trim().slice(0,20),x,y,w:Math.max(...xs)-x,h:Math.max(...ys)-y}});const bad=[];
for(const r of bx){if(r.x<-1||r.y<-1||r.x+r.w>W+1||r.y+r.h>H+1)bad.push('OUTSIDE  '+r.t+' runs off the canvas')}
for(let i=0;i<bx.length;i++)for(let k=i+1;k<bx.length;k++){const a=bx[i],c=bx[k];
const ox=Math.min(a.x+a.w,c.x+c.w)-Math.max(a.x,c.x),oy=Math.min(a.y+a.h,c.y+c.h)-Math.max(a.y,c.y);
if(ox>0&&oy>0&&ox*oy>0.15*Math.min(a.w*a.h,c.w*c.h)&&a.t!==c.t)bad.push('OVERLAP  '+a.t+' / '+c.t)}
return bad});
await p.screenshot({path:j.png})}console.log(JSON.stringify(out));await b.close()})();"""


def render(out: Path) -> dict[str, list[str]]:
    """Each SVG inline in a page with the brand fonts, shot at 540 px wide. Returns, per design, text that overlaps
    other text (different words) or runs off the canvas, measured on the rendered page (Node's Playwright)."""
    jobs = []
    for svg in sorted(out.glob("*.svg")):
        body = svg.read_text(encoding="utf-8")
        if body.strip():
            w, h = SIZES.get(svg.stem, (1080, 1350))
            page = svg.with_suffix(".html")
            page.write_text("<html><head><link rel='stylesheet' href='https://fonts.googleapis.com/css2?family=Bebas+Neue"
                            "&family=Inter:wght@400;600;700;800&display=swap'><style>body{margin:0}svg{width:540px;height:auto;"
                            f"display:block}}</style></head><body>{body}</body></html>", encoding="utf-8")
            jobs.append({"tag": svg.stem, "page": page.resolve().as_uri(), "png": str(svg.with_suffix(".png")), "h": round(h * 540 / w)})
    if not jobs:
        return {}
    run_ = subprocess.run(["node", "-e", LAYOUT_JS, json.dumps(jobs)], capture_output=True, text=True, timeout=600)
    try:
        return json.loads(run_.stdout.strip().splitlines()[-1])
    except (ValueError, IndexError):
        return {j["tag"]: [f"render failed: {run_.stderr.strip()[-200:]}"] for j in jobs}


def rescore(out: Path) -> dict[str, list[str]]:
    res = {}
    for svg in sorted(out.glob("*.svg")):
        res[svg.stem] = design_rules(svg.read_text(encoding="utf-8"), svg.stem)
    for tag, issues in render(out).items():
        res[tag] = res.get(tag, []) + issues
    return res


def main() -> int:
    if {"-h", "--help"} & set(sys.argv):    # asked how, not to spend: every other start is paid model runs
        print(__doc__)
        return 0
    if "--rescore" in sys.argv:
        for d in sys.argv[sys.argv.index("--rescore") + 1:]:
            if not d.startswith("--") and Path(d).is_dir():
                print(d, {k: v or "ok" for k, v in rescore(Path(d)).items()})
        return 0
    runs = int(sys.argv[sys.argv.index("--runs") + 1]) if "--runs" in sys.argv else 1
    arms = (sys.argv[sys.argv.index("--arms") + 1] if "--arms" in sys.argv else "ghm,bare").split(",")
    model = sys.argv[sys.argv.index("--model") + 1] if "--model" in sys.argv else "sonnet"
    root = Path(sys.argv[sys.argv.index("--out") + 1]) if "--out" in sys.argv else Path(tempfile.mkdtemp(prefix="design-bench-"))
    total: dict[str, list[tuple[int, int]]] = {}
    for arm in arms:
        for r in range(1, runs + 1):
            out = root / f"{arm}-{r}"
            res = run(arm, model, out)
            for tag, issues in render(out).items():
                res[tag] = res.get(tag, []) + issues
            passed = sum(1 for v in res.values() if not v)
            total.setdefault(arm, []).append((passed, len(res)))
            print(f"{arm} run {r}: {passed}/{len(res)} checks passed  ({out})", flush=True)
            for k, v in res.items():
                print(f"  {'ok  ' if not v else 'FAIL'} {k}" + (f": {'; '.join(v)[:300]}" if v else ""), flush=True)
    print("TOTAL " + " | ".join(f"{a}: {sum(x for x, _ in v)}/{sum(n for _, n in v)}" for a, v in total.items()))
    return 0


if __name__ == "__main__":
    sys.exit(main())
