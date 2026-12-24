import { esc } from '../lib.mjs';
export const RESULT_CSS = `
.res{--ink:light-dark(#241629,#f7eef2);--soft:light-dark(#6b5a70,#c0aebf);--card:light-dark(#fff,#2b1d33);--rule:light-dark(#e4d9e4,#4a3853);--hot:light-dark(#c9361d,#ff8d72);--cool:light-dark(#0f6b69,#6fd0c8);--gold:#f3b33d;--pink:light-dark(#fbe3de,#4a2a35)}
.res svg,.res img{display:block;max-width:100%;height:auto}.res svg text{font-family:Figtree,system-ui,sans-serif}
.res h3{font-size:20px;line-height:1.2;margin:28px 0 8px}.res p{margin:8px 0;max-width:66ch}.res table{border-collapse:collapse;width:100%}
.res td,.res th{text-align:left;padding:8px 10px 8px 0;border-bottom:1px solid var(--rule);vertical-align:top}.res th{font-weight:600;color:var(--soft);font-size:14px}
.res .big{font-size:28px;line-height:1.15;font-weight:700;margin:0 0 12px}.res .soft{color:var(--soft)}.res .wide{overflow-x:auto}.res pre{white-space:pre-wrap;overflow-wrap:anywhere;background:var(--pink);padding:14px;border-radius:10px;font-size:14px}
.res button{font:inherit;min-height:44px;padding:8px 16px;border-radius:22px;border:2px solid var(--ink);background:none;color:var(--ink);cursor:pointer;margin:4px 6px 4px 0}.res button.on{background:var(--ink);color:var(--card)}
.res ul,.res ol{padding-left:22px}.res li{margin:6px 0}`;
export function page(flow, s, record) {
  return `<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>${esc(flow.name)}</title><style>:root{color-scheme:light dark}body{margin:0;font:16px/1.55 Figtree,system-ui,sans-serif;background:light-dark(#fff,#1d1322);color:light-dark(#241629,#f7eef2)}header{background:${flow.color};color:#fff;padding:28px max(5vw,16px)}header h1{margin:0;font-size:36px;line-height:1.05}main{padding:24px max(5vw,16px);max-width:820px}${RESULT_CSS}</style></head><body><header><h1>${esc(flow.name)}</h1><p>${esc(flow.line)}</p></header><main class="res">${flow.view(s)}<h3>How it got there</h3><ol>${record.steps.map(x => `<li><b>${esc(x.name)}.</b> ${esc(x.found)}</li>`).join('')}</ol><h3>Checked again afterwards</h3><ul>${record.checks.map(c => `<li>${c.ok ? 'True' : '<b>False</b>'}: ${esc(c.claim)}</li>`).join('')}</ul></main></body></html>`;
}
// The same result as text, for a Claude that has to say it. Drawings are named, answers are marked as spoilers.
export const words = (flow, s) => flow.view(s)
  .replace(/<svg[\s\S]*?<\/svg>/g, v => `\n[drawing: ${v.match(/aria-label="([^"]*)"/)?.[1] || 'see result.html'}]\n`)
  .replace(/<summary[^>]*>([\s\S]*?)<\/summary>/g, '\n[SPOILER, do not give away unasked: $1]\n')
  .replace(/<\/details>/g, '\n[end of spoiler]\n\n').replace(/<(script|style|button)[\s\S]*?<\/\1>/g, '')
  .replace(/<\/b><p/g, '</b>\n<p').replace(/<li[^>]*>/g, '\n- ').replace(/<\/t[dh]>/g, '  ').replace(/<br[^>]*>|<\/(p|h\d|tr|ul|ol|pre|div)>/g, '\n')
  .replace(/<[^>]+>/g, '').replace(/&lt;/g, '<').replace(/&gt;/g, '>').replace(/&quot;/g, '"').replace(/&#39;/g, "'").replace(/&nbsp;/g, ' ').replace(/&amp;/g, '&')
  .replace(/[ \t]+\n/g, '\n').replace(/\n{3,}/g, '\n\n').trim() + '\n' + (flow.text ? `\n${flow.text(s)}\n` : '');
