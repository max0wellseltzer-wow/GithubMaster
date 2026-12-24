// Small shared tools. Everything here runs the same in Node and in a phone's browser.
export const esc = v => String(v).replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
export function hash(str) { let h = 2166136261; for (const c of String(str)) { h ^= c.codePointAt(0); h = Math.imul(h, 16777619); } return h >>> 0; }
// A seeded source of luck: the same words always give the same run.
export function luck(seed) {
  let a = hash(seed);
  const r = () => { a = (a + 0x6D2B79F5) | 0; let t = Math.imul(a ^ (a >>> 15), 1 | a); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };
  r.int = n => Math.floor(r() * n);
  r.pick = list => list[r.int(list.length)];
  r.shuffle = list => { const b = [...list]; for (let i = b.length - 1; i > 0; i--) { const j = r.int(i + 1); [b[i], b[j]] = [b[j], b[i]]; } return b; };
  r.bell = () => Math.sqrt(-2 * Math.log(1 - r())) * Math.cos(2 * Math.PI * r());
  return r;
}
// Real randomness, for the two workflows that keep secrets.
export function secretBytes(n) { const b = new Uint8Array(n); globalThis.crypto.getRandomValues(b); return b; }
export const sum = a => a.reduce((x, y) => x + y, 0);
export const mean = a => a.length ? sum(a) / a.length : 0;
export const range = n => Array.from({ length: n }, (_, i) => i);
export const plural = (n, one, many = one + 's') => `${n.toLocaleString('en-US')} ${n === 1 ? one : many}`;
// Letters with marks, brought down to a to z: Søren is soren, Łódź is lodz.
export const az = s => { const M = { ø: 'o', œ: 'oe', æ: 'ae', ł: 'l', ß: 'ss', đ: 'd', ð: 'd', þ: 'th', ı: 'i', ħ: 'h' }; return s.toLowerCase().normalize('NFD').replace(/[øœæłßđðþıħ]/g, c => M[c]).replace(/[^a-z0-9 ]/g, ''); };
export const cap = s => s ? s[0].toUpperCase() + s.slice(1) : s;
export function b64(bytes) { let s = ''; for (let i = 0; i < bytes.length; i += 8192) s += String.fromCharCode(...bytes.subarray(i, i + 8192)); return btoa(s); }
export const unb64 = s => Uint8Array.from(atob(s), c => c.charCodeAt(0));
export const utf8 = s => new TextEncoder().encode(s);
export const text8 = b => new TextDecoder().decode(b);

// A picture without a canvas: write the PNG file by hand (no compression, any browser reads it).
export function png(w, h, rgb) {
  const crcT = range(256).map(n => { let c = n; for (let k = 0; k < 8; k++) c = c & 1 ? 0xEDB88320 ^ (c >>> 1) : c >>> 1; return c >>> 0; });
  const u32 = n => [n >>> 24, (n >>> 16) & 255, (n >>> 8) & 255, n & 255];
  const chunk = (type, data) => { const body = new Uint8Array(4 + data.length); body.set(utf8(type)); body.set(data, 4); let c = 0xFFFFFFFF; for (const b of body) c = crcT[(c ^ b) & 255] ^ (c >>> 8); return [Uint8Array.from(u32(data.length)), body, Uint8Array.from(u32((c ^ 0xFFFFFFFF) >>> 0))]; };
  const raw = new Uint8Array(h * (w * 3 + 1));
  for (let y = 0; y < h; y++) raw.set(rgb.subarray(y * w * 3, (y + 1) * w * 3), y * (w * 3 + 1) + 1);
  const z = [Uint8Array.from([0x78, 1])]; let a = 1, b = 0;
  for (let i = 0; i < raw.length; i += 65535) { const part = raw.subarray(i, i + 65535), last = i + 65535 >= raw.length ? 1 : 0, n = part.length; z.push(Uint8Array.from([last, n & 255, n >> 8, ~n & 255, (~n >> 8) & 255]), part); }
  for (let i = 0; i < raw.length; i++) { a = (a + raw[i]) % 65521; b = (b + a) % 65521; }
  z.push(Uint8Array.from(u32(((b << 16) | a) >>> 0)));
  const join = parts => { const out = new Uint8Array(sum(parts.map(p => p.length))); let o = 0; for (const p of parts) { out.set(p, o); o += p.length; } return out; };
  const file = join([Uint8Array.from([137, 80, 78, 71, 13, 10, 26, 10]), ...chunk('IHDR', Uint8Array.from([...u32(w), ...u32(h), 8, 2, 0, 0, 0])), ...chunk('IDAT', join(z)), ...chunk('IEND', new Uint8Array(0))]);
  return 'data:image/png;base64,' + b64(file);
}
export const hex = c => [1, 3, 5].map(i => parseInt(c.slice(i, i + 2), 16));
export const mix = (a, b, t) => a.map((v, i) => v + (b[i] - v) * t);

// 5 by 7 letters, for the workflows that draw words.
const F = 'A01110100011000111111100011000110001B11110100011000111110100011000111110C01111100001000010000100001000001111D11110100011000110001100011000111110E11111100001000011110100001000011111F11111100001000011110100001000010000G01111100001000010111100011000101111H10001100011000111111100011000110001I11111001000010000100001000010011111J00111000100001000010000101001001100K10001100101010011000101001001010001L10000100001000010000100001000011111M10001110111010110101100011000110001N10001110011010110011100011000110001O01110100011000110001100011000101110P11110100011000111110100001000010000Q01110100011000110001101011001001101R11110100011000111110101001001010001S01111100001000001110000010000111110T11111001000010000100001000010000100U10001100011000110001100011000101110V10001100011000110001100010101000100W10001100011000110101101011101110001X10001100010101000100010101000110001Y10001100010101000100001000010000100Z111110000100010001000100010000111110011101000110011101011100110001011101001000110000100001000010000100011102011101000100001001100100010000111113011101000100001001100000110001011104000100011001010100101111100010000105111111000011110000010000110001011106011101000010000111101000110001011107111110000100010001000010000100001008011101000110001011101000110001011109011101000110001011110000100001 01110'.replace(/\s/g, '');
export const LETTERS = {};
for (let i = 0; i < F.length; i += 36) LETTERS[F[i]] = range(7).map(r => F.slice(i + 1 + r * 5, i + 6 + r * 5));

// SHA-256, written out so the time-lock letter opens anywhere.
export function sha256(msg) {
  const K = [], H = []; let p = 2;
  const frac = x => ((x - Math.floor(x)) * 4294967296) | 0;
  while (K.length < 64) { let prime = true; for (let d = 2; d * d <= p; d++) if (p % d === 0) { prime = false; break; } if (prime) { if (H.length < 8) H.push(frac(Math.sqrt(p))); K.push(frac(Math.cbrt(p))); } p++; }
  const bits = msg.length * 8, size = ((msg.length + 9 + 63) >> 6) << 6, m = new Uint8Array(size); m.set(msg); m[msg.length] = 128;
  const dv = new DataView(m.buffer); dv.setUint32(size - 4, bits >>> 0); dv.setUint32(size - 8, Math.floor(bits / 4294967296));
  const rot = (x, n) => (x >>> n) | (x << (32 - n)), w = new Int32Array(64);
  for (let o = 0; o < size; o += 64) {
    for (let i = 0; i < 16; i++) w[i] = dv.getInt32(o + i * 4);
    for (let i = 16; i < 64; i++) { const a = w[i - 15], b = w[i - 2]; w[i] = (w[i - 16] + (rot(a, 7) ^ rot(a, 18) ^ (a >>> 3)) + w[i - 7] + (rot(b, 17) ^ rot(b, 19) ^ (b >>> 10))) | 0; }
    let [a, b, c, d, e, f, g, h] = H;
    for (let i = 0; i < 64; i++) { const t1 = (h + (rot(e, 6) ^ rot(e, 11) ^ rot(e, 25)) + ((e & f) ^ (~e & g)) + K[i] + w[i]) | 0, t2 = ((rot(a, 2) ^ rot(a, 13) ^ rot(a, 22)) + ((a & b) ^ (a & c) ^ (b & c))) | 0; h = g; g = f; f = e; e = (d + t1) | 0; d = c; c = b; b = a; a = (t1 + t2) | 0; }
    [a, b, c, d, e, f, g, h].forEach((v, i) => H[i] = (H[i] + v) | 0);
  }
  const out = new Uint8Array(32), od = new DataView(out.buffer); H.forEach((v, i) => od.setInt32(i * 4, v)); return out;
}
