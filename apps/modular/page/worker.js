/* Runs Python (Pyodide) away from the page, so knobs and cables never stutter. */
const at = p => new URL(p, self.location.href).href;
const crcT = Array.from({length: 256}, (_, n) => { for (let k = 0; k < 8; k++) n = n & 1 ? 0xEDB88320 ^ (n >>> 1) : n >>> 1; return n >>> 0; });
const crc = b => { let c = ~0; for (const x of b) c = crcT[(c ^ x) & 255] ^ (c >>> 8); return ~c >>> 0; };
/* Python wants its library as one file; pylib.json holds it as plain source, joined here. */
function join(files) {
  const te = new TextEncoder(), parts = [], dir = []; let off = 0, n = 0;
  for (const [name, text] of Object.entries(files)) {
    const nm = te.encode(name), data = te.encode(text), c = crc(data), h = new DataView(new ArrayBuffer(30)), d = new DataView(new ArrayBuffer(46));
    h.setUint32(0, 0x04034b50, true); h.setUint16(4, 20, true); h.setUint16(6, 0x800, true); h.setUint16(12, 0x21, true); h.setUint32(14, c, true); h.setUint32(18, data.length, true); h.setUint32(22, data.length, true); h.setUint16(26, nm.length, true);
    d.setUint32(0, 0x02014b50, true); d.setUint16(4, 20, true); d.setUint16(6, 20, true); d.setUint16(8, 0x800, true); d.setUint16(14, 0x21, true); d.setUint32(16, c, true); d.setUint32(20, data.length, true); d.setUint32(24, data.length, true); d.setUint16(28, nm.length, true); d.setUint32(42, off, true);
    parts.push(h.buffer, nm, data); dir.push(d.buffer, nm); off += 30 + nm.length + data.length; n++;
  }
  const size = dir.reduce((a, x) => a + (x.byteLength ?? x.length), 0), e = new DataView(new ArrayBuffer(22));
  e.setUint32(0, 0x06054b50, true); e.setUint16(8, n, true); e.setUint16(10, n, true); e.setUint32(12, size, true); e.setUint32(16, off, true);
  return new Blob([...parts, ...dir, e.buffer]);
}
let api, py;
const ready = (async () => {
  importScripts(at('py/pyodide.js'));
  const [lib, engine] = await Promise.all([fetch(at('py/pylib.json')).then(r => r.json()), fetch(at(self.ENGINE || 'engine.txt')).then(r => r.text())]);
  postMessage({boot: .4});
  py = await loadPyodide({indexURL: at('py/'), stdLibURL: URL.createObjectURL(join(lib))});
  postMessage({boot: .9});
  py.runPython(engine + '\n' + (self.SHIMS || 'install_shims') + '()');
  api = py.globals.get('api');
  postMessage({boot: 1});
})().catch(e => postMessage({boot: -1, error: String(e && e.message || e)}));
let line = ready;
async function more() {
  const [lib, so] = await Promise.all([fetch(at('py/more.json')).then(r => r.json()), fetch(at('py/sqlite.wasm')).then(r => r.arrayBuffer())]);
  api(JSON.stringify({do: 'more', files: lib}));
  py.FS.writeFile('/more/_sqlite3.cpython-312-wasm32-emscripten.so', new Uint8Array(so));
}
let had;
onmessage = e => { line = line.then(async () => { let r; try { const q = e.data.q; if (q.do === 'tool' || q.do === 'practice' || q.mods?.some(m => m.far || m.lib || m.pre) || [q.step, ...q.pre || []].some(s => s?.k === 'bash' || s?.k === 'git')) await (had ??= more()); r = api ? JSON.parse(api(JSON.stringify(e.data.q))) : {error: 'Python did not start'}; } catch (x) { r = {error: String(x)}; } postMessage({id: e.data.id, r}); }); };
