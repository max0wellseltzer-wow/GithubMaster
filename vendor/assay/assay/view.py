"""Assay's picture: one self-contained HTML page, the whole net over time.

Each row is a probe, each column a day. A green cell is an edit the answer survived; a red cell is the day the answer
moved; grey is a day its files did not change; white is a day its file was not in git. A long green run that ends in
red is a law that broke. Hover for the command and its answer; filter by class or by words; click a broken law in the
side list to jump to its row. No network, no libraries: open the file.

Reads timeline.json and run.json beside it (written by `assay.py run`); writes ASSAY.html.
Run: python -I -B view.py [--out DIR]        selftest: python -I -B view.py selftest
"""
import html
import json
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
ORDER = ["EVENT", "INVARIANT", "ODOMETER", "STILL", "VANISHED", "BROKEN", "ABSENT"]

PAGE = """<!doctype html>
<html lang="en"><head><meta charset="utf-8"><title>Assay: __TITLE__</title>
<style>
 body{font:13px/1.4 system-ui,Segoe UI,sans-serif;margin:0;color:#1b1f23;background:#fafafa}
 header{padding:10px 16px;background:#fff;border-bottom:1px solid #ddd;position:sticky;top:0;z-index:3}
 h1{font-size:16px;margin:0 0 4px} .sub{color:#555}
 .bar{margin-top:6px;display:flex;gap:8px;flex-wrap:wrap;align-items:center}
 .chip{border:1px solid #bbb;border-radius:12px;padding:1px 9px;cursor:pointer;background:#fff;user-select:none}
 .chip.on{background:#1b1f23;color:#fff;border-color:#1b1f23}
 input{padding:3px 8px;border:1px solid #bbb;border-radius:4px;width:240px}
 main{display:flex;align-items:flex-start}
 #wrap{flex:1;overflow:auto;padding:8px 0 40px 16px} canvas{display:block}
 aside{width:390px;padding:8px 14px;border-left:1px solid #ddd;background:#fff;height:calc(100vh - 96px);overflow:auto;position:sticky;top:96px}
 aside h2{font-size:13px;margin:10px 0 4px} .ev{padding:4px 0;border-bottom:1px solid #eee;cursor:pointer} .ev:hover{background:#f3f6ff}
 .ev b{color:#b42318} code{font:12px ui-monospace,Consolas,monospace;word-break:break-all} .dim{color:#777}
 #tip{position:fixed;display:none;max-width:520px;background:#1b1f23;color:#fff;padding:7px 9px;border-radius:5px;z-index:9;pointer-events:none}
 #tip code{color:#d7e3ff} .key span{display:inline-block;width:11px;height:11px;vertical-align:-1px;margin:0 3px 0 10px;border:1px solid #ccc}
</style></head><body>
<header><h1>Assay: __TITLE__</h1>
<div class="sub">__SUB__</div>
<div class="bar"><span id="chips"></span><input id="q" placeholder="filter by words in the probe or command">
<span class="key"><span style="background:#2e9d57"></span>edit, answer held<span style="background:#d92d20"></span>answer moved<span style="background:#dfe3e8"></span>no edit<span style="background:#fff"></span>not in git<span style="background:#6b4a16"></span>error<span style="background:#8fb8ff"></span>first seen</span>
<span id="count" class="dim"></span></div></header>
<main><div id="wrap"><canvas id="c"></canvas></div>
<aside><h2>Long-held answers that changed</h2><div id="events"></div><h2>Selected probe</h2><div id="sel" class="dim">hover or click a row</div></aside></main>
<div id="tip"></div>
<script>
const D = __DATA__;
const COL = {'.':'#ffffff','o':'#8fb8ff','-':'#dfe3e8','h':'#2e9d57','M':'#d92d20','x':'#6b4a16'};
const ORDER = __ORDER__;
const CW = 13, RH = 7, LEFT = 4, TOP = 46;
let on = new Set(ORDER.filter(c => c !== 'ABSENT' && c !== 'STILL')), rows = [], q = '';
const c = document.getElementById('c'), ctx = c.getContext('2d'), tip = document.getElementById('tip');
function esc(s){return String(s).replace(/[&<>]/g, m => ({'&':'&amp;','<':'&lt;','>':'&gt;'}[m]));}
function firstMove(r){const i = r.s.lastIndexOf('M'); return i < 0 ? 999 : i;}
function pick(){
  const words = q.toLowerCase().split(/\\s+/).filter(Boolean);
  rows = D.rows.filter(r => on.has(r.cls) && words.every(w => (r.id + ' ' + r.cmd).toLowerCase().includes(w)));
  rows.sort((a, b) => ORDER.indexOf(a.cls) - ORDER.indexOf(b.cls) || firstMove(a) - firstMove(b) || b.edits - a.edits || (a.id < b.id ? -1 : 1));
  document.getElementById('count').textContent = rows.length + ' of ' + D.rows.length + ' probes';
  draw();
}
function draw(){
  const W = LEFT + D.days.length * CW + 4, H = TOP + rows.length * RH + 4, k = window.devicePixelRatio || 1;
  c.width = W * k; c.height = H * k; c.style.width = W + 'px'; c.style.height = H + 'px'; ctx.setTransform(k, 0, 0, k, 0, 0);
  ctx.fillStyle = '#fafafa'; ctx.fillRect(0, 0, W, H); ctx.fillStyle = '#555'; ctx.font = '10px system-ui';
  D.days.forEach((d, i) => { ctx.save(); ctx.translate(LEFT + i * CW + 9, TOP - 4); ctx.rotate(-Math.PI / 2); ctx.fillText(d.slice(5), 0, 0); ctx.restore(); });
  rows.forEach((r, y) => { for (let i = 0; i < r.s.length; i++) { ctx.fillStyle = COL[r.s[i]]; ctx.fillRect(LEFT + i * CW, TOP + y * RH, CW - 1, RH - 1); } });
}
function at(e){const b = c.getBoundingClientRect(); const y = Math.floor((e.clientY - b.top - TOP) / RH), x = Math.floor((e.clientX - b.left - LEFT) / CW); return [rows[y], x];}
function show(r){document.getElementById('sel').innerHTML = '<b>' + esc(r.id) + '</b><br>' + r.cls + ': ' + r.edits + ' edits, ' + r.moves + ' moves, held ' + r.held + ' since the last move<br><code>' + esc(r.cmd) + '</code><br><span class="dim">answer now:</span> <code>' + esc(r.now) + '</code>';}
c.addEventListener('mousemove', e => { const [r, x] = at(e); if (!r) { tip.style.display = 'none'; return; }
  tip.innerHTML = '<b>' + esc(r.id) + '</b> ' + r.cls + (D.days[x] ? ' &middot; ' + D.days[x] : '') + '<br><code>' + esc(r.cmd.slice(0, 220)) + '</code>';
  tip.style.display = 'block'; tip.style.left = Math.min(e.clientX + 14, innerWidth - 540) + 'px'; tip.style.top = (e.clientY + 14) + 'px'; });
c.addEventListener('mouseleave', () => tip.style.display = 'none');
c.addEventListener('click', e => { const [r] = at(e); if (r) show(r); });
const chips = document.getElementById('chips');
ORDER.forEach(cls => { const n = D.rows.filter(r => r.cls === cls).length; if (!n) return; const s = document.createElement('span');
  s.className = 'chip' + (on.has(cls) ? ' on' : ''); s.textContent = cls.toLowerCase() + ' ' + n;
  s.onclick = () => { on.has(cls) ? on.delete(cls) : on.add(cls); s.classList.toggle('on'); pick(); }; chips.appendChild(s); chips.appendChild(document.createTextNode(' ')); });
document.getElementById('q').addEventListener('input', e => { q = e.target.value; pick(); });
document.getElementById('events').innerHTML = D.events.map((e, i) => '<div class="ev" data-i="' + i + '"><b>held ' + e.held + '</b> &middot; ' + esc(e.day || '') + ' &middot; <code>' + esc(e.commit || '') + '</code><br>' + esc(e.probe) + '<br><span class="dim">' + esc(e.before) + ' &rarr; ' + esc(e.after) + '</span><br><span class="dim">' + esc(e.subject || '') + '</span></div>').join('') || '<span class="dim">none</span>';
document.getElementById('events').addEventListener('click', e => { const d = e.target.closest('.ev'); if (!d) return; const ev = D.events[+d.dataset.i];
  const r = D.rows.find(r => r.id === ev.probe); if (!r) return; if (!on.has(r.cls)) { on.add(r.cls); } q = ''; document.getElementById('q').value = ''; pick(); show(r);
  const y = rows.indexOf(r); document.getElementById('wrap').scrollIntoView(); window.scrollTo(0, TOP + y * RH - 200); ctx.strokeStyle = '#000'; ctx.lineWidth = 2; ctx.strokeRect(LEFT - 2, TOP + y * RH - 2, D.days.length * CW + 3, RH + 3); });
pick();
</script></body></html>
"""


def build(out):
    out = pathlib.Path(out)
    for name in ("timeline.json", "run.json"):
        if not (out / name).exists():
            print(f"MISSING {out / name}: run `assay.py run` first")
            return 2
    tl = json.loads((out / "timeline.json").read_text(encoding="utf8"))
    run = json.loads((out / "run.json").read_text(encoding="utf8"))
    data = dict(days=tl["days"], rows=tl["rows"], events=[{k: e.get(k) for k in ("probe", "held", "commit", "day", "before", "after", "subject")} for e in run.get("pinned", [])])
    blob = json.dumps(data, separators=(",", ":")).replace("</", "<\\/")
    sub = (f"{run['replayed']} probes replayed at {len(tl['days'])} daily snapshots, {tl['days'][0]} to {tl['days'][-1]} (HEAD {run['head'][:8]}). "
           f"{run['total_edits']} edits, {run['total_moves']} moves. Rows are sorted by class, then by the day of the last move.")
    page = (PAGE.replace("__TITLE__", html.escape(pathlib.Path(run["repo"]).name)).replace("__SUB__", html.escape(sub))
            .replace("__ORDER__", json.dumps(ORDER)).replace("__DATA__", blob))
    (out / "ASSAY.html").write_text(page, encoding="utf8", newline="\n")
    print(f"wrote {out / 'ASSAY.html'} ({len(page)} chars, {len(tl['rows'])} rows)")
    return 0


def selftest():
    import tempfile
    fails = []
    with tempfile.TemporaryDirectory() as d:
        d = pathlib.Path(d)
        if build(d) != 2:
            fails.append("a folder with no run must be MISSING, exit 2")
        rows = [dict(id="a</script><b>", cls="EVENT", edits=3, moves=1, held=0, where="doc", cmd="grep -c '<x>' f", s="ohhM", now="1"),
                dict(id="b", cls="INVARIANT", edits=3, moves=0, held=3, where="bred", cmd="head -1 f", s="ohhh", now="x")]
        (d / "timeline.json").write_text(json.dumps(dict(days=["2026-01-01", "2026-01-02", "2026-01-03", "2026-01-04"], rows=rows)), encoding="utf8")
        (d / "run.json").write_text(json.dumps(dict(replayed=2, head="abcdef1234", total_edits=6, total_moves=1, repo="C:/x/demo",
                                                    pinned=[dict(probe="a</script><b>", held=2, commit="abc1234", day="2026-01-04", before="OK: 0", after="OK: 1", subject="s")])), encoding="utf8")
        if build(d) != 0:
            fails.append("build failed on a valid run")
        else:
            page = (d / "ASSAY.html").read_text(encoding="utf8")
            if page.count("</script>") != 1:
                fails.append("a probe id containing </script> must not end the script block")
            if "__DATA__" in page or "__TITLE__" in page or "__SUB__" in page or "__ORDER__" in page:
                fails.append("a placeholder was left in the page")
            if "http://" in page or "https://" in page:
                fails.append("the page must not reference the network")
            if '"s":"ohhM"' not in page or "Assay: demo" not in page:
                fails.append("the rows or the title did not reach the page")
    for f in fails:
        print("FAIL", f)
    print("SELFTEST " + ("PASS" if not fails else f"FAIL ({len(fails)})"))
    return 1 if fails else 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["selftest"]:
        sys.exit(selftest())
    sys.exit(build(sys.argv[sys.argv.index("--out") + 1] if "--out" in sys.argv else HERE))
