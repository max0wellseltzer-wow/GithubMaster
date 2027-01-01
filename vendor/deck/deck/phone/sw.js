// Deck phone: installable, and the page itself opens offline (the inbox still needs a connection).
self.addEventListener("install", e => e.waitUntil(caches.open("deck").then(c => c.addAll(["index.html", "manifest.json", "icon.svg"]))));
self.addEventListener("fetch", e => {
  const u = new URL(e.request.url);
  if (e.request.method !== "GET" || u.pathname.includes("/api/") || u.pathname.endsWith("/events") || u.hostname === "api.github.com") return;
  e.respondWith(fetch(e.request).catch(() => caches.match(e.request)));
});
