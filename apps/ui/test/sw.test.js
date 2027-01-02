// The service worker alone, with a stand-in for the browser: a script is taken from the network while there is one,
// and from the cache when there is none.   node --test apps/ui/test/sw.test.js
"use strict";
const { test } = require("node:test");
const assert = require("node:assert/strict");
const fs = require("fs");
const path = require("path");

test("an updated script is served at once; offline the kept copy answers", async () => {
  const on = {};
  const kept = new Map([["js/app.js", "old"]]);
  let network = "new";
  const key = (r) => (typeof r === "string" ? r : r.url.split("/").slice(-2).join("/"));
  const caches = {
    open: async () => ({ put: async (r, v) => kept.set(key(r), v.body), addAll: async () => {} }),
    match: async (r) => (kept.has(key(r)) ? { body: kept.get(key(r)) } : undefined),
    keys: async () => [],
  };
  const fetch = async () => {
    if (network === null) throw new Error("offline");
    return { ok: true, body: network, clone() { return this; } };
  };
  const self = { addEventListener: (name, fn) => { on[name] = fn; }, location: { origin: "http://x" } };
  new Function("self", "caches", "fetch", fs.readFileSync(path.join(__dirname, "..", "sw.js"), "utf-8"))(self, caches, fetch);
  const ask = () => {
    let answer;
    on.fetch({ request: { method: "GET", url: "http://x/js/app.js", mode: "no-cors" }, respondWith: (p) => { answer = p; } });
    return answer;
  };
  assert.equal((await ask()).body, "new");
  await new Promise((r) => setImmediate(r));
  network = null;
  assert.equal((await ask()).body, "new");
});
