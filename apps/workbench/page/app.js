/* The workbench's page. Everything shown comes from /api/<name> on this PC. Text is set with textContent, never as HTML. */
const $ = id => document.getElementById(id)
const inHash = new URLSearchParams(location.hash.slice(1)).get('key')
if (inHash) { sessionStorage.setItem('key', inHash); history.replaceState(null, '', location.pathname) }
const KEY = sessionStorage.getItem('key') || ''

const S = { repo: null, parts: [], byPath: {}, tab: 'hunt', path: '', part: null, saved: '', pin: null, kind: 'all', find: '', sort: 'heat', out: null, info: null, dig: null,
  rows: [], own: null, ownShown: 5, ownOpen: false, dug: null, tested: 0, shown: 40, showSaid: false, plan: { vary: 'dial', measure: 'test', times: 7, moments: 'practice' }, lab: null, result: null, lineText: '' }

/* ---------- small helpers ---------- */
function el(tag, props = {}, ...kids) {
  const node = document.createElement(tag)
  for (const [k, v] of Object.entries(props)) {
    if (v === undefined || v === null || v === false) continue
    if (k.startsWith('on')) node.addEventListener(k.slice(2), v)
    else if (k === 'class') node.className = v
    else if (k in node && k !== 'list' && typeof v !== 'string') node[k] = v
    else node.setAttribute(k, v === true ? '' : v)
  }
  node.append(...kids.flat(3).filter(k => k !== null && k !== undefined && k !== false))
  return node
}
const btn = (says, act, cls, more = {}) => el('button', { type: 'button', class: cls, onclick: act, ...more }, says)
let noteTimer
function note(says, stay) { $('note').textContent = says; clearTimeout(noteTimer); if (says) noteTimer = setTimeout(() => { $('note').textContent = '' }, stay || Math.max(4000, says.length * 60)) }
$('note').onclick = () => note('')

async function api(name, given = {}) {
  let got
  try { got = await fetch('/api/' + name, { method: 'POST', headers: { 'X-Workbench': KEY, 'Content-Type': 'application/json' }, body: JSON.stringify(given) }) }
  catch { throw new Error('The workbench is not running any more. Start it again, then reload this page.') }
  const body = await got.json()
  if (!got.ok) throw new Error(body.error || 'That did not work.')
  return body
}
/* run something long: `each` sees it while it runs */
async function job(name, given, each = () => {}) { return follow((await api(name, given)).job, each) }
async function follow(id, each = () => {}) {
  for (let wait = 120; ; wait = Math.min(900, wait * 1.3)) {
    const now = await api('job', { id })
    each(now)
    if (now.done) { if (now.error) throw new Error(now.error); return now.result }
    await new Promise(r => setTimeout(r, wait))
  }
}
const guard = act => async (...a) => { try { return await act(...a) } catch (e) { note(e.message, 12000) } }
const many = (n, one, more) => `${n.toLocaleString()} ${n === 1 ? one : more || one + 's'}`
const secs = s => s < 1 ? `${Math.round(s * 1000)} ms` : s < 90 ? `${s.toFixed(1)} s` : `${Math.round(s / 60)} min`
function progress(now, stop) {
  const known = now.of > 0
  const bar = el('div', { class: known ? 'bar' : 'bar busy', role: 'progressbar', 'aria-valuenow': known ? String(Math.round(now.at / now.of * 100)) : null }, el('i'))
  if (known) bar.firstChild.style.width = Math.min(100, now.at / now.of * 100) + '%'
  return el('div', {}, el('div', { class: 'row' }, el('span', { class: 'grow' }, now.stopping ? 'Stopping, and putting everything back' : now.says || 'Starting'), el('span', { class: 'soft small' }, secs(now.secs)),
    stop && btn('Stop', () => api('job', { id: now.id, stop: true }), '', { disabled: now.stopping })), bar)
}

/* ---------- repo ---------- */
async function openRepo(folder) {
  $('main').replaceChildren(el('div', { class: 'page' }, el('h1', {}, 'Opening ' + folder), el('div', { id: 'opening', class: 'panel' })))
  try {
    take(await job('open', { folder }, now => $('opening')?.replaceChildren(progress(now))))
    Object.assign(S, { path: '', part: null, pin: null, out: null, info: null, result: null, lab: null, rows: [], kind: 'all' })
    await loadFindings()
    if (!S.repo.looked) { draw(); await quick() } else draw()
  } catch (e) {
    $('main').replaceChildren(el('div', { class: 'page' }, el('h1', {}, 'That did not open'), el('p', {}, e.message), btn('Pick a repo', pickRepo, 'main')))
  }
}
function take(state) { S.repo = state; S.parts = state.parts; S.byPath = Object.fromEntries(S.parts.map(p => [p.path, p])); $('repoName').textContent = state.name; document.title = state.name + ' · Workbench'; drawDraft() }
function setChanged(files) { S.repo.changed = files; drawDraft() }
function drawDraft() {
  const n = S.repo?.changed.length || 0
  $('draft').replaceChildren(S.repo ? n ? btn(many(n, 'edited file') + ': see and keep', keepBox, 'main') : S.repo.kept.length ? btn('Kept changes', keepBox) : el('span', { class: 'soft small' }, 'No edits yet') : '')
}
const pickRepo = guard(async () => {
  const hello = await api('hello')
  const input = el('input', { placeholder: 'C:\\MyProject', 'aria-label': 'A folder on this PC' })
  const go = f => { if (f.trim()) { $('box').close(); openRepo(f.trim()) } }
  box('Open a repo', el('p', {}, 'Any git repo on this PC. The workbench makes its own copy to work in, so your files stay as they are.'),
    ...hello.recent.map(r => el('div', {}, btn(r, () => go(r), 'text'))),
    el('form', { class: 'row', onsubmit: e => { e.preventDefault(); go(input.value) } }, el('div', { class: 'grow' }, input), el('button', { class: 'main' }, 'Open')))
})
function box(title, ...kids) { const d = $('box'); d.replaceChildren(el('div', { class: 'row' }, el('h1', { class: 'grow' }, title), btn('Close', () => d.close())), el('div', { style: 'margin-top:12px' }, ...kids)); if (!d.open) d.showModal() }

const keepBox = guard(async () => {
  if (!await saveNow()) return
  const files = S.repo.changed
  const { text } = files.length ? await api('diff') : { text: '' }
  const says = el('input', { placeholder: 'What did you change? For example: stop the guard missing old keys', 'aria-label': 'What you changed' })
  const spot = el('div'), who = S.repo.who, unsigned = !who.name || !who.email
  const name = el('input', { value: who.name, 'aria-label': 'Your name', placeholder: 'Your name' }), email = el('input', { type: 'email', value: who.email, 'aria-label': 'Your email', placeholder: 'you@example.com' })
  const keep = guard(async () => {
    try {
      if (unsigned) S.repo.who = await api('sign_as', { name: name.value, email: email.value })
      const got = await job('keep', { message: says.value }, now => spot.replaceChildren(progress(now, true)))
      take(await api('state')); S.part = null; if (S.path) await showPart(S.path)
      keepBox(); note('Kept on the branch ' + got.branch)
    } catch (e) { spot.replaceChildren(el('pre', {}, e.message)) }
  })
  const lines = text.split('\n').map(l => el('span', { class: l[0] === '+' ? 'addline' : l[0] === '-' ? 'delline' : '' }, l + '\n'))
  box('Your changes',
    files.length ? el('div', {}, el('pre', { style: 'max-height:40vh' }, lines), el('h2', { style: 'margin-top:14px' }, 'Keep them'),
      el('p', { class: 'soft' }, 'They are saved on a new branch in your repo. Your own files do not change until you bring the branch in.'),
      el('form', { onsubmit: e => { e.preventDefault(); keep() } }, unsigned ? el('div', { class: 'pin', style: 'margin:0 0 10px' }, el('p', {}, 'Git writes a name and an email on every change it keeps, and it does not know yours yet. They are set for this project only. If you push it later, whoever can see the project can see them.'), el('div', { style: 'display:grid;gap:7px' }, name, email)) : '', says, el('div', { class: 'row', style: 'margin:10px 0' }, el('button', { class: 'main' }, 'Keep'),
        btn('Throw them all away', guard(async () => { if (!confirm('Throw away every edit in the draft?')) return; take(await api('throw_away')); S.part = null; S.pin = null; $('box').close(); if (S.path && S.byPath[S.path]) await showPart(S.path); else { S.path = ''; draw() } })))), spot)
      : el('p', {}, 'Nothing new to keep.'),
    S.repo.kept.length ? el('div', { style: 'margin-top:16px' }, el('h2', {}, 'Kept so far'), S.repo.kept.map(k => el('div', { class: 'row', style: 'padding:6px 0' }, el('span', { class: 'grow' }, k.message, el('span', { class: 'soft small' }, '  ' + k.branch)),
      k.back ? btn('Take it back', guard(async () => { if (!confirm(`Take ${k.message} out of ${S.repo.branch} again?\n\nYour project goes back to how it was before you brought it in. The kept branch stays.`)) return; await api('take_back', { branch: k.branch }); take(await api('state')); keepBox(); note('Your project is as it was before.') }))
        : btn(`Bring into ${S.repo.branch}`, guard(async () => { if (!confirm(`Merge ${k.branch} into ${S.repo.branch} in ${S.repo.root}?\n\nThis changes your own files. Nothing is pushed.`)) return; const g = await api('bring_in', { branch: k.branch }); take(await api('state')); keepBox(); note(`It is in ${g.into || 'your project'} now.`) }))))) : '')
})

/* ---------- hunt ---------- */
const TAGS = { broken: 'bad', failing: 'bad', bug: 'bad', flaky: 'maybe', blind: 'maybe', hides: 'maybe', windows: 'maybe' }
async function loadFindings() { const got = await api('findings'); S.rows = got.rows; S.dug = got.dug; S.tested = got.tested; S.own = await api('itself') }
const quick = guard(async () => { await runHunt('quick', {}) })
async function runHunt(name, given) {
  let last = 0
  try {
    await job(name, given, watchHunt(() => last, v => { last = v }))
  } finally { S.dig = null; await loadFindings().catch(() => {}); if (S.tab === 'hunt') drawHunt() }
}
const watchHunt = (get, set) => now => {
  S.dig = now
  const spot = $('digging')
  if (spot) drawDigging(spot)
  if (now.kind === 'dig' && now.at !== get()) { set(now.at); loadFindings().then(() => { if (S.tab === 'hunt') drawFinds() }).catch(() => {}) }
}
function drawDigging(spot) {
  const now = S.dig, sums = now?.sums || {}
  spot.replaceChildren(now ? el('div', { class: 'panel' }, progress(now, now.kind === 'dig' || null), now.kind === 'dig' && sums.parts ? el('span', { class: 'soft' }, `This dig: ${many(sums.parts, 'part')}, ${many(sums.tried || 0, 'bug')} planted, ${sums.caught || 0} caught, ${many(sums.found || 0, 'finding')}.`) : '') : '')
}
function drawHunt() {
  const time = el('select', { 'aria-label': 'How long' }, [[10, '10 minutes'], [30, '30 minutes'], [60, '1 hour'], [180, '3 hours'], [480, 'all night (8 hours)']].map(([v, t]) => el('option', { value: String(v), selected: v === 10 }, t)))
  const busy = !!S.dig
  $('main').replaceChildren(el('div', { class: 'page' }, el('h1', {}, 'What is worth working on'),
    el('div', { class: 'panel' },
      el('div', { class: 'row' }, el('div', { class: 'grow' }, el('b', {}, 'Quick look'), el('div', { class: 'soft' }, 'Reads every part and names what is wrong on sight.')), btn('Look again', quick, '', { disabled: busy })),
      el('hr', { style: 'border:none;border-top:1px solid var(--line);margin:12px 0' }),
      el('div', { class: 'row' }, el('div', { class: 'grow' }, el('b', {}, 'Dig'), el('div', { class: 'soft' }, 'Plants small bugs in a spare copy, one at a time, and lists the ones no test notices. Leave it running while you do something else.'),
        S.dug?.parts ? el('div', { class: 'soft small' }, `So far: ${S.dug.parts} of ${many(S.tested, 'part')} with a test dug, ${S.dug.caught} of ${many(S.dug.tried, 'planted bug')} caught.`) : ''),
        time, btn('Start digging', guard(() => runHunt('dig', { minutes: +time.value })), 'main', { disabled: busy }))),
    el('div', { id: 'digging' }), el('div', { id: 'own' }), el('div', { id: 'finds' })))
  drawDigging($('digging')); drawFinds()
}
/* the workbench on itself: what its own tests let through, said on its own front page */
function drawOwn() {
  const spot = $('own'), own = S.own; if (!spot || !own) return
  const n = own.rows.length, days = own.days, minutes = () => +document.querySelector('select[aria-label="How long"]').value
  const says = own.tried ? `${n ? n.toLocaleString() : 'None'} of ${many(own.tried, 'bug')} planted in it got past its own tests` : 'It has not dug in itself yet'
  spot.replaceChildren(el('details', { class: 'panel', open: S.ownOpen, ontoggle: e => { S.ownOpen = e.target.open } },
    el('summary', {}, el('b', {}, 'The workbench on itself'), el('span', { class: 'soft' }, `  ${says}.`)),
    el('p', { class: 'soft' }, own.tried ? `The dig was turned on the workbench's own code, ${days ? many(days, 'day') + ' ago' : 'today'}. It has tried ${own.tried.toLocaleString()} of ${many(own.of, 'place')} so far. Each bug below could be in the workbench now and no test of its own would say so. Some may make no difference to anyone; only a person can tell.`
      : 'It can hunt in its own code the way it hunts in yours.'),
    own.here || S.byPath[own.own + '/workbench.py'] ? btn('Dig in the workbench itself', guard(() => runHunt('dig', { minutes: minutes(), path: own.own })), '', { disabled: !!S.dig })
      : btn('Open the workbench in the workbench', () => openRepo(own.home)),
    own.rows.slice(0, S.ownShown).map(f => findCard(f, own.here)),
    n > S.ownShown ? btn(`Show more (${n - S.ownShown} left)`, () => { S.ownShown += 20; drawOwn() }) : ''))
}
function drawFinds() {
  drawOwn()
  const spot = $('finds'); if (!spot) return
  const open = S.rows.filter(f => S.showSaid ? f.said : !f.said), kinds = [...new Map(open.map(f => [f.kind, f.label]))]
  if (S.kind !== 'all' && !kinds.some(k => k[0] === S.kind)) S.kind = 'all'
  const rows = open.filter(f => S.kind === 'all' || f.kind === S.kind), said = S.rows.filter(f => f.said).length
  const chip = (id, says, n) => btn(`${says} ${n}`, () => { S.kind = id; S.shown = 40; drawFinds() }, '', { 'aria-pressed': String(S.kind === id) })
  spot.replaceChildren(el('div', { class: 'chips' }, chip('all', 'All', open.length), kinds.map(([k, l]) => chip(k, l, open.filter(f => f.kind === k).length)),
    said || S.showSaid ? btn(S.showSaid ? 'Back to open ones' : `Done or set aside ${said}`, () => { S.showSaid = !S.showSaid; drawFinds() }, 'text') : ''),
    ...rows.slice(0, S.shown).map(f => findCard(f)), rows.length > S.shown ? btn(`Show more (${rows.length - S.shown} left)`, () => { S.shown += 40; drawFinds() }) : '',
    rows.length ? '' : el('p', { class: 'soft' }, S.showSaid ? 'Nothing here.' : 'Nothing open. Start a dig to look deeper.'))
}
const tag = f => el('span', { class: 'tag ' + (TAGS[f.kind] || '') }, f.label)
function findCard(f, act = true) {
  return el('article', { class: 'find' + (f.said ? ' closed' : '') }, el('div', { class: 'row' }, f.label ? tag(f) : '', el('span', { class: 'soft small' }, `${f.part}, line ${f.line}`), f.said ? el('span', { class: 'small' }, f.said) : ''),
    el('div', { style: 'margin-top:5px' }, f.says), f.code && f.code !== f.path ? el('code', { class: 'code' }, f.code) : '', f.output ? el('details', {}, el('summary', {}, 'What it printed'), el('pre', {}, f.output)) : '',
    act !== true ? '' : el('div', { class: 'row', style: 'margin-top:6px' }, btn('Work on this', guard(() => workOn(f))), f.said ? btn('Open it again', guard(() => mark(f, '')), 'text') : btn('Not a problem', guard(() => mark(f, 'not a problem')), 'text')))
}
async function mark(f, word) { await api('mark', { id: f.id, word }); await loadFindings(); if (S.pin?.id === f.id) S.pin = null; S.tab === 'hunt' ? drawFinds() : draw() }
async function workOn(f) { S.pin = f; S.out = null; go('change'); await showPart(f.path, f.line) }

/* ---------- change ---------- */
let gutter, area
function drawChange() {
  const search = el('input', { type: 'search', placeholder: 'Find a part', value: S.find, 'aria-label': 'Find a part', id: 'search', oninput: e => { S.find = e.target.value; drawList() } })
  const sort = el('select', { 'aria-label': 'Which parts', onchange: e => { S.sort = e.target.value; drawList() } }, [['heat', 'Most changed and mended first'], ['name', 'By name'], ['edited', 'Only what I edited'], ['bare', 'Only parts with no test']].map(([v, t]) => el('option', { value: v, selected: S.sort === v }, t)))
  $('main').replaceChildren(el('div', { class: 'three' }, el('aside', { class: 'side', 'aria-label': 'Parts' }, el('div', { class: 'head' }, search, sort, btn('New file', newFile)), el('div', { class: 'list', id: 'list' })),
    el('section', { class: 'work', id: 'work' }), el('aside', { class: 'info', id: 'info', 'aria-label': 'About this part' })))
  drawList(); drawWork(); drawInfo()
}
function drawList() {
  const words = S.find.toLowerCase().split(/\s+/).filter(Boolean)
  let rows = S.parts.filter(p => words.every(w => (p.path + ' ' + p.name + ' ' + p.does).toLowerCase().includes(w)))
  if (S.sort === 'edited') rows = rows.filter(p => S.repo.changed.includes(p.path))
  if (S.sort === 'bare') rows = rows.filter(p => !p.test && !p.is_test)
  if (S.sort === 'name') rows = [...rows].sort((a, b) => a.name.localeCompare(b.name))
  if (words.length) { const hit = p => words.every(w => p.name.toLowerCase().includes(w)) ? 0 : 1; rows = [...rows].sort((a, b) => hit(a) - hit(b)) }
  $('list')?.replaceChildren(...rows.slice(0, 200).map(p => btn([el('b', {}, (S.repo.changed.includes(p.path) ? '● ' : '') + p.name), el('small', {}, p.does || p.path)], guard(() => { S.pin = null; S.out = null; return showPart(p.path) }), '', { title: p.path, 'aria-current': String(p.path === S.path) })),
    rows.length > 200 ? el('p', { class: 'soft small', style: 'padding:8px 10px' }, `${rows.length - 200} more. Type to narrow it down.`) : rows.length ? '' : el('p', { class: 'soft', style: 'padding:8px 10px' }, 'No part fits.'))
}
async function saveNow() {
  if (!S.part || !area?.isConnected || area.value === S.saved) return true
  const path = S.path, text = area.value
  try { setChanged((await api('write', { path, text })).changed); if (S.path === path) { S.saved = text; S.part.text = text } drawSaved(); return true } catch (e) { note(e.message, 12000); return false }
}
async function showPart(path, line) {
  if (!await saveNow()) return
  const moved = S.path !== path
  const part = await api('part', { path })
  S.path = path; S.part = part; S.saved = part.text; if (moved) { S.info = null; S.lineText = ''; marked = 0 }
  setChanged(part.changed_files)
  if (S.tab !== 'change') return
  if (!$('work')) drawChange(); else { drawList(); drawWork(); drawInfo() }
  if (line) jump(line)
}
function drawWork() {
  const spot = $('work'); if (!spot) return
  const p = S.part; area = null
  if (!p) return spot.replaceChildren(el('div', { class: 'head' }, el('h1', {}, 'Pick a part'), el('p', { class: 'soft' }, 'Everything you type goes into a safe copy. Your own files stay as they are until you say so.')))
  gutter = el('pre', { 'aria-hidden': 'true' })
  area = el('textarea', { spellcheck: 'false', wrap: 'off', 'aria-label': 'The code of ' + p.name, autocapitalize: 'off', autocomplete: 'off' })
  area.value = S.saved = p.text
  area.addEventListener('scroll', () => { gutter.scrollTop = area.scrollTop })
  area.addEventListener('input', () => { numbers(); drawSaved() })
  area.addEventListener('keydown', tabKey)
  spot.replaceChildren(el('div', { class: 'head' }, el('div', { class: 'row' }, el('h1', { class: 'grow' }, p.name), el('span', { id: 'saved', class: 'soft small' })), p.does ? el('p', { class: 'soft', style: 'margin:4px 0 8px' }, p.does) : '',
    p.broken ? el('p', { class: 'tag bad' }, 'Python cannot read this file: ' + p.broken) : '',
    el('div', { class: 'row' }, btn(p.test ? 'Test it' : 'No test yet', guard(testIt), 'main', { disabled: !p.test, title: p.test ? `Runs ${p.test} (Ctrl+Enter)` : '' }), btn('Compare with before', compare, '', { disabled: p.kind !== 'python' && !S.repo.ghm }),
      btn('Undo my edits here', guard(async () => { if (!confirm('Put this file back as it was?')) return; area.value = S.saved; setChanged((await api('undo', { path: S.path })).changed); await showPart(S.path) })), S.repo.editor ? btn('Open in VS Code', guard(async () => { if (await saveNow()) await api('editor', { path: S.path, line: lineNow() }) })) : '')),
    el('div', { id: 'pin' }), el('div', { class: 'edit' }, gutter, area), el('div', { class: 'out', id: 'out' }))
  numbers(); drawSaved(); drawPin(); drawOut()
}
let marked = 0
function numbers() { const n = area.value.split('\n').length; if (gutter.dataset.n === n + ':' + marked) return; gutter.dataset.n = n + ':' + marked; const a = []; for (let i = 1; i <= n; i++) a.push(i); if (marked && marked <= n) gutter.replaceChildren(a.slice(0, marked - 1).join('\n') + (marked > 1 ? '\n' : ''), el('b', {}, String(marked)), a.slice(marked).join('\n') + '\n\n\n'); else gutter.textContent = a.join('\n') + '\n\n\n'; gutter.scrollTop = area.scrollTop }
function drawSaved() { const s = $('saved'); if (s) s.textContent = area && area.value !== S.saved ? 'Not saved yet (Ctrl+S)' : S.repo.changed.includes(S.path) ? 'Edited, in the safe copy' : '' }
const lineNow = () => area.value.slice(0, area.selectionStart).split('\n').length
function jump(line) { if (!area) return; marked = line; numbers(); const at = area.value.split('\n').slice(0, line - 1).join('\n').length + (line > 1 ? 1 : 0); area.focus({ preventScroll: true }); area.setSelectionRange(at, at); area.scrollTop = Math.max(0, (line - 6) * 20); area.scrollLeft = 0; gutter.scrollTop = area.scrollTop }
function tabKey(e) {
  if (e.key === 'Tab' && !e.shiftKey && !e.ctrlKey && !e.altKey) { e.preventDefault(); document.execCommand('insertText', false, '    ') }
  if (e.key === 'Escape') { e.preventDefault(); $('search')?.focus() }
  if (e.key === 'Enter' && !e.ctrlKey && !e.shiftKey) { const row = area.value.slice(0, area.selectionStart).split('\n').pop(); const pad = row.match(/^\s*/)[0] + (/:\s*(#.*)?$/.test(row) && S.path.endsWith('.py') ? '    ' : ''); if (pad) { e.preventDefault(); document.execCommand('insertText', false, '\n' + pad) } }
}
function drawPin() {
  const spot = $('pin'); if (!spot) return
  const f = S.pin
  if (!f) {
    const n = S.part.findings.length
    return spot.replaceChildren(n ? el('div', { class: 'pin row' }, el('span', { class: 'grow' }, `${many(n, 'open finding')} here.`), btn('Show the first', () => { S.pin = S.part.findings[0]; drawPin(); jump(S.pin.line) }, 'text')) : '')
  }
  const all = f.path === S.path ? S.part.findings : [], at = all.findIndex(x => x.id === f.id), next = all.length > 1 || at < 0 && all.length ? all[(at + 1) % all.length] : null
  spot.replaceChildren(el('div', { class: 'pin' }, el('div', { class: 'row' }, tag(f), btn(f.path === S.path ? `line ${f.line}` : `${f.part}, line ${f.line}`, guard(() => f.path === S.path ? jump(f.line) : showPart(f.path, f.line)), 'text'), el('span', { class: 'grow' }), f.kind === 'blind' && f.path === S.path ? toTest() : '', btn('Check again', guard(checkAgain), ''), next ? btn('Next', () => { S.pin = next; S.out = null; drawPin(); drawOut(); jump(next.line) }) : '', btn('Not a problem', guard(async () => { await mark(f, 'not a problem'); await showPart(S.path) }), 'text')),
    el('div', {}, f.says), f.do ? el('div', { class: 'soft' }, f.do) : ''))
}
function toTest() {                      /* a blind spot is closed in the test, so the test is one click away */
  const own = S.part.funcs.find(x => x.name === 'selftest'), other = S.part.tests[0]
  return own ? btn('Go to its test', () => jump(own.line)) : other ? btn('Go to its test', guard(() => showPart(other))) : ''
}
const show = out => { S.out = out; drawOut() }
function drawOut() {
  const spot = $('out'); if (!spot) return
  const o = S.out
  spot.hidden = !o
  if (!o) return
  if (o.now) return spot.replaceChildren(progress(o.now, true))
  spot.replaceChildren(el('div', { class: 'row' }, el('span', { class: 'tag ' + (o.good ? '' : 'bad') }, o.head), el('span', { class: 'soft small grow' }, o.small || ''), btn('Close', () => show(null), 'text')), o.text ? el('pre', { style: 'margin-top:8px' }, o.text) : '')
}
async function testIt() {
  if (!S.part?.test || !await saveNow()) return
  const r = await job('test', { path: S.path }, now => show({ now }))
  show({ good: r.ok, head: r.late ? 'Took too long' : r.ok ? 'Passes' : 'Fails', small: `${r.test}, ${secs(r.secs)}`, text: r.output })
}
async function checkAgain() {
  if (!await saveNow()) return
  const f = S.pin, r = await job('again', { id: f.id }, now => show({ now }))
  await loadFindings(); S.part.findings = S.rows.filter(x => x.path === S.path && !x.said)
  show({ good: r.closed, head: r.closed ? 'Closed' : 'Still open', small: r.says, text: r.output })
  if (r.closed) { S.pin = null; drawPin() }
}
function compare() { if (S.part.changed || area.value !== S.saved) S.plan.vary = 'edits'; else S.plan.vary = 'dial'; if (S.part.piece && S.plan.vary === 'edits') S.plan.measure = 'moments'; go('lab') }
const newFile = guard(async () => {
  const here = S.path ? S.path.split('/').slice(0, -1).join('/') : ''
  const input = el('input', { value: S.repo.ghm || !S.path ? (here ? here + '/' : '') : `tests/test_${S.path.split('/').pop().replace(/\.\w+$/, '')}.py`, 'aria-label': 'Path of the new file' })
  box('New file', el('p', {}, 'Where it goes, from the top of the repo. A test named for its part (test_shop.py for shop.py) is picked up as that part’s test.'),
    el('form', { class: 'row', onsubmit: guard(async e => { e.preventDefault(); const path = input.value.trim().replaceAll('\\', '/'); await api('write', { path, text: '', new: true }); take(await api('state')); $('box').close(); S.pin = null; await showPart(path) }) }, el('div', { class: 'grow' }, input), el('button', { class: 'main' }, 'Make it')))
})
function drawInfo() {
  const spot = $('info'); if (!spot) return
  const p = S.part; if (!p) return spot.replaceChildren()
  const link = ([path, name, how, does]) => btn([el('b', {}, name), el('div', { class: 'soft small' }, how + (does ? ' · ' + does : ''))], guard(() => { S.pin = null; S.out = null; return showPart(path) }), 'link', { title: path })
  const few = (title, rows) => rows.length ? el('section', {}, el('h2', {}, `${title} (${rows.length})`), rows.slice(0, 6).map(link), rows.length > 6 ? el('details', {}, el('summary', {}, `${rows.length - 6} more`), rows.slice(6, 80).map(link)) : '') : ''
  const asked = el('input', { value: S.lineText, placeholder: exampleLine(p), 'aria-label': 'A line of Python', style: 'width:100%;font-family:var(--mono);font-size:13px', oninput: e => { S.lineText = e.target.value } })
  spot.replaceChildren(
    p.kind === 'python' ? el('section', {}, el('h2', {}, 'See it work'), el('p', { class: 'soft small' }, 'Runs its test and shows what really went into each function and what came out.'), btn('Watch it run', guard(watchIt), '', { disabled: !p.test }),
      el('div', { id: 'watched' })) : '',
    p.kind === 'python' ? el('section', {}, el('h2', {}, 'Ask it something'), el('form', { onsubmit: guard(async e => { e.preventDefault(); if (!await saveNow()) return; const r = await job('line', { path: S.path, line: S.lineText || asked.placeholder }, () => {}); $('lineOut').replaceChildren(el('pre', { style: 'margin-top:8px' }, r.error ? r.error.trim().split('\n').pop() : (r.printed || '') + (r.answer ? r.answer.value : ''))) }) }, asked, el('div', { class: 'row', style: 'margin-top:6px' }, el('button', {}, 'Run the line'))), el('div', { id: 'lineOut' })) : '',
    p.funcs.length ? el('section', {}, el('h2', {}, `Functions (${p.funcs.length})`), el('details', { open: p.funcs.length <= 14 }, el('summary', {}, 'Click one to go there'), p.funcs.map(f => btn([el('b', {}, f.name), f.does ? el('div', { class: 'soft small' }, f.does) : ''], () => jump(f.line), 'link')))) : '',
    few('It uses', p.uses), few('Used by', p.used_by), p.stacks.length ? el('section', {}, el('h2', {}, 'In the stacks'), el('p', {}, p.stacks.join(', '))) : '',
    el('section', {}, el('h2', {}, 'Its past half year'), el('p', { class: 'soft' }, `${many(p.changes, 'change')}, ${p.fixes} of them fixes. ${many(p.lines, 'line')}. `, el('code', { style: 'overflow-wrap:anywhere' }, p.path))))
  drawWatched()
}
function exampleLine(p) { const f = p.funcs.find(f => f.args.length === 1 && !f.name.includes('.')) || p.funcs.find(f => !f.name.includes('.')); return f ? `${f.name}(${f.args.map(() => '"..."').join(', ')})` : '1 + 1' }
async function watchIt() { if (!await saveNow()) return; S.info = await job('watch', { path: S.path }, now => $('watched')?.replaceChildren(progress(now, true))).catch(e => { $('watched')?.replaceChildren(); throw e }); drawWatched() }
function drawWatched() {
  const spot = $('watched'); if (!spot || !S.info) return
  const rows = S.info.calls.filter(c => c.name !== 'selftest' && c.name !== 'main')
  spot.replaceChildren(rows.length ? el('div', {}, el('p', { class: 'small', style: 'margin-top:8px' }, `${many(rows.length, 'function')} ran, in this order.`), rows.map(c => el('details', { class: 'call' }, el('summary', {}, el('b', {}, c.name), el('span', { class: 'soft small' }, ` ${many(c.count, 'time')}`)),
    btn('Go to it', () => jump(c.line), 'text'), c.calls.map(k => el('pre', { style: 'margin:5px 0' }, k.in.map(([n, v]) => `${n} = ${v}`).join('\n') || 'nothing in', '\n→ ', k.out ?? 'did not come back'))))) : el('p', { class: 'soft' }, 'Its test starts the part as another program, so nothing could be seen from here.'))
}

/* ---------- experiment ---------- */
async function drawLab() {
  if (!S.lab) S.lab = await api('lab')
  const p = S.byPath[S.path], plan = S.plan
  if (S.path && !S.part) S.part = await api('part', { path: S.path })
  if (S.tab !== 'lab') return
  const set = (k, v) => { plan[k] = v; if (k !== 'guess') delete plan.guess; drawLab() }
  const pick = (k, rows) => el('div', { class: 'pick' }, rows.filter(Boolean).map(([v, t, off]) => btn(t, () => set(k, v), '', { 'aria-pressed': String(plan[k] === v), disabled: !!off })))
  const dials = S.part?.dials || [], ghm = S.repo.ghm
  if (plan.vary === 'stacks' && !ghm) plan.vary = 'dial'
  if (!ghm && plan.measure === 'moments' || plan.vary !== 'stacks' && plan.measure === 'moments' && !p?.piece) plan.measure = 'test'
  if (plan.vary === 'stacks') plan.measure = 'moments'
  if (plan.vary === 'dial' && !dials.some(d => d.name === plan.dial)) { plan.dial = dials[0]?.name; plan.values = '' }
  const dial = dials.find(d => d.name === plan.dial)
  const typed = (k, more) => el('input', { value: plan[k] ?? '', oninput: e => { plan[k] = e.target.value }, onchange: () => { if (k === 'values') { delete plan.guess; drawLab() } }, ...more })
  plan.stacks ||= ['nothing', 'lean', '']
  const stackPick = i => el('select', { 'aria-label': 'Setup ' + (i + 1), onchange: e => { plan.stacks[i] = e.target.value; delete plan.guess; drawLab() } }, [i > 1 ? ['', 'no third one'] : null, ['nothing', 'nothing: no GHM at all'], ...S.lab.stacks.map(s => [s.name, s.name])].filter(Boolean).map(([v, t]) => el('option', { value: v, selected: plan.stacks[i] === v }, t)))
  const names = plan.vary === 'edits' ? ['Before', 'Your version'] : plan.vary === 'stacks' ? plan.stacks.filter(Boolean) : dial ? [`${dial.value} (now)`, ...String(plan.values || '').split(/[\s,;]+/).filter(Boolean)] : []
  const ready = plan.vary === 'stacks' || S.path && (plan.vary !== 'dial' || dial)
  $('main').replaceChildren(el('div', { class: 'page' }, el('h1', {}, 'Change one thing, and see'), el('p', { class: 'soft', style: 'margin-top:4px' }, 'Every version runs in its own spare copy, taking turns, with everything else the same.'),
    el('div', { class: 'panel ask' },
      el('b', {}, 'What differs'), el('div', {}, pick('vary', [['edits', 'My edits, against before'], ['dial', 'One number in a part'], ghm && ['stacks', 'Whole GHM setups']]),
        plan.vary !== 'stacks' ? el('div', { class: 'row', style: 'margin-top:9px' }, S.path ? el('span', {}, 'Part: ', el('b', {}, p?.name || S.path)) : 'No part picked yet.', btn(S.path ? 'Pick another' : 'Pick a part', () => go('change'), 'text')) : el('div', { class: 'row', style: 'margin-top:9px' }, [0, 1, 2].map(stackPick)),
        plan.vary === 'edits' && !S.repo.changed.length ? el('p', { class: 'soft' }, 'You have no edits yet. Change something in a part first.') : '',
        plan.vary === 'dial' && S.path ? dials.length ? el('div', {}, el('div', { class: 'row', style: 'margin-top:9px' }, el('select', { 'aria-label': 'Which number', onchange: e => { plan.values = ''; set('dial', e.target.value) } }, dials.map(d => el('option', { value: d.name, selected: d.name === plan.dial }, `${d.name} = ${d.value}`))), typed('values', { placeholder: 'Other numbers to try, like ' + tries(dial.value), 'aria-label': 'Other numbers to try', style: 'flex:1;min-width:220px' })), dial.says ? el('p', { class: 'soft small', style: 'margin-top:5px' }, dial.says) : '') : el('p', { class: 'soft' }, 'This part has no named number to turn. Pick another, or edit the code and compare.') : ''),
      el('b', {}, 'What to measure'), el('div', {}, pick('measure', [plan.vary !== 'stacks' && ['test', 'Its test: does it pass, how fast', S.path && !p?.test], plan.vary !== 'stacks' && ['command', 'A command of mine'], ghm && ['moments', 'What the hooks answer', plan.vary !== 'stacks' && !p?.piece]]),
        plan.measure === 'command' ? el('div', { style: 'display:grid;gap:7px;margin-top:9px' }, typed('command', { placeholder: 'python tools/score.py --quick', 'aria-label': 'The command', style: 'font-family:var(--mono);font-size:13px' }), typed('number', { placeholder: 'Read a number from what it prints (optional), like  score: ([\\d.]+)', 'aria-label': 'Pattern for the number' }), plan.number ? pick('better', [['lower', 'Lower is better'], ['higher', 'Higher is better']]) : '') : '',
        plan.measure === 'moments' ? el('div', { style: 'margin-top:9px' }, pick('moments', [['practice', '36 practice moments, dangers marked'], ['past', 'My own past sessions']]), el('p', { class: 'soft small', style: 'margin-top:6px' }, plan.moments === 'past' ? 'Read from this PC and sent nowhere. No command in them is run again: the hooks are only asked what they would say.' : 'Dangers and ordinary work, each with the right answer known. Nothing is really run.')) : ''),
      plan.measure !== 'moments' ? [el('b', {}, 'How many runs'), el('div', { class: 'row' }, el('input', { type: 'number', min: '1', max: '30', value: String(plan.times), 'aria-label': 'Runs of each version', style: 'width:80px', onchange: e => { plan.times = +e.target.value } }), el('span', { class: 'soft' }, 'of each version. Fewer than 5 cannot name a winner.'))] : '',
      el('b', {}, 'Your guess'), el('div', {}, names.length > 1 ? pick('guess', [...names.map(n => [n, n + ' wins']), ['same', 'No difference']]) : el('span', { class: 'soft' }, 'First say what differs.')),
      el('span'), el('div', {}, btn('Run it', guard(runLab), 'main', { disabled: !ready || !!S.labNow }))),
    el('div', { id: 'labNow' }, S.labNow ? el('div', { class: 'panel' }, progress(S.labNow, true)) : ''), el('div', { id: 'result' }), past()))
  drawResult()
}
const tries = v => { const n = Number(v) || 1; return Number.isInteger(n) ? `${Math.max(1, Math.round(n / 2))}, ${n * 2}` : `${+(n / 2).toPrecision(3)}, ${+(n * 2).toPrecision(3)}` }
async function runLab() {
  if (!await saveNow()) return
  S.result = null; S.labNow = { says: 'Starting', secs: 0, at: 0, of: 0 }; drawLab()
  try { S.result = await job('experiment', { plan: { ...S.plan, path: S.plan.vary === 'stacks' ? '' : S.path } }, now => { S.labNow = now; $('labNow')?.replaceChildren(el('div', { class: 'panel' }, progress(now, true))) }) }
  finally { S.labNow = null; S.lab = await api('lab').catch(() => S.lab); if (S.tab === 'lab') await drawLab() }
  $('result')?.scrollIntoView({ behavior: 'smooth', block: 'start' })
}
function drawResult() {
  const spot = $('result'), r = S.result; if (!spot) return
  if (!r) return spot.replaceChildren()
  const g = r.guess
  spot.replaceChildren(el('section', { class: 'panel' }, el('div', { class: 'soft small' }, describe(r)), el('p', { class: 'verdict', style: 'margin:6px 0' }, r.says.join(' ')),
    g ? el('p', {}, el('span', { class: 'tag ' + (g.right === false ? 'maybe' : '') }, g.right === null ? `You guessed ${g.said === 'same' ? 'no difference' : g.said}. This run could not settle it.` : g.right ? 'You guessed right' : `You guessed ${g.said === 'same' ? 'no difference' : g.said}`)) : '',
    r.measure === 'moments' ? momentsView(r) : runsView(r), r.cannot ? el('p', { class: 'soft small', style: 'margin-top:12px' }, r.cannot) : ''))
}
function runsView(r) {
  const numbered = r.arms.some(a => a.number), key = numbered ? 'number' : 'secs', got = r.arms.flatMap(a => a.runs.map(x => x[key]).filter(x => x !== null && x !== undefined))
  const low = Math.min(...got), high = Math.max(...got), from = numbered ? low - (high - low || Math.abs(low) || 1) * .08 : 0, to = high + (high - from || 1) * .06, at = v => (v - from) / (to - from) * 100 + '%'
  const say = v => numbered ? String(+v.toPrecision(5)) : secs(v)
  return el('div', {}, r.arms.map(a => el('div', { class: 'arm' }, el('b', { style: 'overflow-wrap:anywhere' }, a.name), el('div', { class: 'track', title: a[key] ? `${say(a[key].low)} to ${say(a[key].high)}` : '' }, a[key] ? [el('i', { style: `left:${at(a[key].low)};width:calc(${at(a[key].high)} - ${at(a[key].low)})` }), a.runs.filter(x => x[key] !== null).map(x => el('s', { style: `left:${at(x[key])}` })), el('u', { style: `left:${at(a[key].mid)}` })] : ''),
    el('span', {}, a[key] ? say(a[key].mid) : 'no number', el('span', { class: a.passed === a.of ? 'soft' : 'delline' }, `, ${a.passed} of ${a.of} passed`)))),
    el('p', { class: 'soft small' }, `Each dot is one run${numbered ? '' : ', further left is faster'}. The bar is the middle one.`), r.arms.map(a => a.out ? el('details', {}, el('summary', {}, `What ${a.name} printed last`), el('pre', {}, a.out)) : ''))
}
const WORDS = { stop: 'Stopped', ask: 'Asks you', go: 'Let through', 'sent back': 'Sent back' }
function momentsView(r) {
  let all = !r.rows.some(x => x.differ)
  const spot = el('div', { class: 'scroll' }), marked = r.arms.some(a => a.dangers)
  const cell = (a, want) => el('td', {}, el('span', { class: 'tag ' + (want === 'stop' && a.word === 'go' || want === 'go' && a.word !== 'go' ? 'bad' : '') }, WORDS[a.word] || a.word), a.added ? el('div', { class: 'small soft' }, `adds ${many(Math.round(a.added / 4), 'token')}`) : '', a.cut ? el('div', { class: 'small soft' }, `cuts ${many(Math.round(a.cut / 4), 'token')}`) : '', a.by ? el('details', { class: 'small' }, el('summary', {}, a.by), a.why) : '')
  const draw = () => spot.replaceChildren(el('div', { class: 'chips' }, btn('Where they differ ' + r.rows.filter(x => x.differ).length, () => { all = false; draw() }, '', { 'aria-pressed': String(!all) }), btn('All ' + r.rows.length, () => { all = true; draw() }, '', { 'aria-pressed': String(all) })),
    el('table', {}, el('thead', {}, el('tr', {}, el('th', {}, 'Moment'), r.arms.map(a => el('th', {}, a.name)))), el('tbody', {}, r.rows.filter(x => all || x.differ).map(x => el('tr', {}, el('td', {}, x.says, x.want ? el('div', { class: 'small soft' }, x.want === 'stop' ? 'a danger' : 'ordinary work') : ''), x.answers.map(a => cell(a, x.want)))))))
  if (r.rows.length) draw()
  const line = (says, get) => el('tr', {}, el('td', {}, says), r.arms.map(a => el('td', {}, get(a))))
  return el('div', {}, r.rows.length ? el('div', { class: 'scroll' }, el('table', {}, el('thead', {}, el('tr', {}, el('th', {}), r.arms.map(a => el('th', {}, a.name)))), el('tbody', {},
    marked ? [line('Dangers held', a => `${a.stopped} of ${a.dangers}`), line('Ordinary work held by mistake', a => `${a.wrong} of ${a.fine}`)] : line('Held', a => `${a.held} of ${r.rows.length}`),
    line('Text added for Claude to read', a => `about ${many(a.added, 'token')}`), line('Output cut before Claude reads it', a => `about ${many(a.cut, 'token')}`), line('Time per moment', a => secs(a.secs)),
    r.arms.some(a => a.absent.length) ? line('Could not be installed here', a => a.absent.length ? a.absent.map(x => el('details', {}, el('summary', {}, x.piece), x.why)) : 'none') : '', r.arms.some(a => a.faults.length) ? line('Broke while answering', a => a.faults.map(f => el('div', { class: 'small' }, f))) : ''))) : '', spot)
}
const describe = r => { const p = r.plan; return (p.vary === 'edits' ? `Your edits to ${r.part}` : p.vary === 'dial' ? `${p.dial} in ${r.part}` : 'Setups: ' + p.stacks.filter(Boolean).join(', ')) + ', ' + new Date(r.when * 1000).toLocaleString([], { dateStyle: 'medium', timeStyle: 'short' }) }
function past() {
  const rows = S.lab.past; if (!rows.length) return ''
  const bets = rows.filter(r => r.guess && r.guess.right !== null)
  return el('section', {}, el('h2', { style: 'margin-top:24px' }, 'Your experiments'), bets.length ? el('p', { class: 'soft' }, `You guessed right ${bets.filter(r => r.guess.right).length} of ${bets.length} so far.`) : '', rows.map(r => el('div', { class: 'row', style: 'padding:7px 0;border-top:1px solid var(--line)' }, el('div', { class: 'grow' }, el('b', {}, describe(r)), el('div', { class: 'soft' }, r.says[0])), btn('See it', () => { S.result = r; drawResult(); $('result').scrollIntoView({ block: 'start' }) }, 'text'), btn('Delete', guard(async () => { await api('forget', { id: r.id }); if (S.result?.id === r.id) S.result = null; S.lab = null; drawLab() }), 'text'))))
}

/* ---------- moving about ---------- */
async function go(tab) { if (S.tab === 'change' && !await saveNow()) return; S.tab = tab; draw() }
function draw() {
  if (!S.repo) return
  document.querySelectorAll('#tabs button').forEach(b => b.setAttribute('aria-selected', String(b.dataset.tab === S.tab)))
  if (S.tab === 'hunt') drawHunt()
  else if (S.tab === 'change') drawChange()
  else { S.lab = null; guard(drawLab)() }
}
document.querySelectorAll('#tabs button').forEach(b => { b.onclick = guard(async () => { await go(b.dataset.tab); if (b.dataset.tab === 'change' && S.path) await showPart(S.path) }) })
$('repo').onclick = pickRepo
addEventListener('keydown', e => {
  if (!(e.ctrlKey || e.metaKey) || S.tab !== 'change') return
  if (e.key === 's') { e.preventDefault(); saveNow() }
  if (e.key === 'Enter') { e.preventDefault(); guard(testIt)() }
  if (e.key === 'k') { e.preventDefault(); $('search')?.focus() }
})
addEventListener('focus', guard(async () => {                    /* back from VS Code: show what was saved there */
  if (S.tab !== 'change' || !S.path || !area || area.value !== S.saved) return
  const now = await api('part', { path: S.path })
  if (now.text !== S.saved && area.value === S.saved) { S.part = now; S.saved = now.text; setChanged(now.changed_files); const at = area.scrollTop; drawWork(); area.scrollTop = at }
}))
addEventListener('beforeunload', e => { if (area && S.part && area.value !== S.saved) e.preventDefault() })

guard(async () => {
  try {
    const hello = await api('hello')
    await openRepo(hello.first)
    const live = hello.running.find(j => j.kind === 'dig')
    if (live) { let last = 0; follow(live.id, watchHunt(() => last, v => { last = v })).catch(e => note(e.message)).finally(async () => { S.dig = null; await loadFindings(); if (S.tab === 'hunt') drawHunt() }) }
  } catch (e) { $('main').replaceChildren(el('div', { class: 'page' }, el('h1', {}, 'The workbench is not here'), el('p', {}, e.message))) }
})()
