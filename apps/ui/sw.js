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

  // Everything else: the network first, keeping the newest copy; the cached copy when there is no network. Scripts
  // were cache-first until 2027-01-01, so an updated ghm served new pages with old scripts until CACHE was renamed by hand.
  const page = request.mode === "navigate";
  const kept = () => caches.match(page ? "./index.html" : request, { ignoreSearch: true });
  event.respondWith(
    fetch(request)
      .then((response) => {
        if (response.ok) {
          const copy = response.clone();
          caches.open(CACHE).then((cache) => cache.put(page ? "./index.html" : request, copy));
        }
        return response;
      })
      .catch(() => kept())
  );
});
