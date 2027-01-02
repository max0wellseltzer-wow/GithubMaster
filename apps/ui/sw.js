// Service worker for the GithubMaster web app. It caches the app shell (the page, styles, scripts and icons) so the app
// opens without a network. API calls under /api/ are never cached: they carry the token and must show live data.
const CACHE = "ghm-shell-v3";
const SHELL = [
  "./",
  "./index.html",
  "./manifest.webmanifest",
  "./css/styles.css",
  "./js/adapter.js",
  "./js/dom.js",
  "./js/charts.js",
  "./js/starMap.js",
  "./js/pages/cockpit.js",
  "./js/pages/workspaces.js",
  "./js/pages/buttons.js",
  "./js/pages/add.js",
  "./js/pages/stacks.js",
  "./js/pages/usage.js",
  "./js/pages/programs.js",
  "./js/pages/settings.js",
  "./js/pages/keys.js",
  "./js/app.js",
  "./icons/icon.svg",
  "./icons/icon-192.png",
  "./icons/icon-512.png",
];

self.addEventListener("install", (event) => {
  event.waitUntil(
    caches.open(CACHE).then((cache) => cache.addAll(SHELL)).then(() => self.skipWaiting())
  );
});

self.addEventListener("activate", (event) => {
  event.waitUntil(
    caches
      .keys()
      .then((keys) => Promise.all(keys.filter((k) => k !== CACHE).map((k) => caches.delete(k))))
      .then(() => self.clients.claim())
  );
});

self.addEventListener("fetch", (event) => {
  const request = event.request;
  if (request.method !== "GET") return;
  const url = new URL(request.url);
  if (url.origin !== self.location.origin) return;
  if (url.pathname.includes("/api/")) return;

  if (request.mode === "navigate") {
    // Pages: try the network first and keep the newest copy of the page; offline, use the cached page.
    event.respondWith(
      fetch(request)
        .then((response) => {
          if (response.ok) {
            const copy = response.clone();
            caches.open(CACHE).then((cache) => cache.put("./index.html", copy));
          }
          return response;
        })
        .catch(() => caches.match("./index.html", { ignoreSearch: true }))
    );
    return;
  }

  // Styles, scripts, icons: the cached copy first, the network when there is none.
  event.respondWith(
    caches.match(request, { ignoreSearch: true }).then((hit) => hit || fetch(request))
  );
});
