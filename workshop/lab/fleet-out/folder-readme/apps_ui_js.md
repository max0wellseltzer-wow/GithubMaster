The README at `apps/ui/js/README.md` already exists, so the changes are below as a unified diff.

The file table is correct: each row matches the header comment of its file (`adapter.js:1-3`, `dom.js:1-2`, `charts.js:1-2`, `app.js:1-3`), and the load order matches `apps/ui/index.html:34-44`. Nothing in it is wrong. What's missing is how to run the scripts, what depends on them, and two things `app.js` and `adapter.js` do that the table leaves out.

```diff
--- a/apps/ui/js/README.md
+++ b/apps/ui/js/README.md
@@ -1,13 +1,44 @@
 # apps/ui/js
 
 Scripts for the page. They are plain browser scripts that share one global object, `window.GHM`. Load order is set in
 `index.html`: the adapter and helpers first, then the pages, then the app shell last.
 
 | File | What it is |
 |---|---|
-| `adapter.js` | The one module that talks to the CLI: Tauri invoke in the desktop app, HTTP with the token in a browser; reads the token from the address once |
+| `adapter.js` | The one module that talks to the CLI (`GHM.adapter`): Tauri invoke in the desktop app, HTTP with the token in a browser; reads the token from the address once; in the desktop app, asks for a workspace re-check after track, untrack, new, apply or uninstall |
-| `dom.js` | Helpers the pages share: build elements, notices, number and date formats, the result block of an action, and the two-click button |
+| `dom.js` | Helpers the pages share (`GHM.dom`): build elements, notices, number and date formats, the result block of an action, and the two-click button |
-| `charts.js` | The bar chart, drawn on a canvas with plain 2D calls; reads its colours from the page's CSS variables |
+| `charts.js` | The bar chart (`GHM.charts`), drawn on a canvas with plain 2D calls; reads its colours from the page's CSS variables |
-| `app.js` | The app shell: navigation, drawing the page for the address hash, the mode label, the cloud button, the service worker, and the browser fault notifications |
+| `app.js` | The app shell (`GHM.app`): navigation with a count of faulty workspaces, drawing the page for the address hash, the mode label, the cloud button, the service worker, and the browser fault notifications |
 | `pages/` | One file per page (see `pages/README.md`) |
+
+## How to run
+
+There is no build step and no npm. The scripts run as they are, loaded by `../index.html`.
+
+- Desktop app: Tauri shows `apps/ui` as the frontend, and `window.__TAURI__` is available to the scripts.
+- Browser or phone: run `ghm serve` and open the link it prints, the one ending in `?token=`. The page keeps the token
+  in `localStorage` under `ghm.token`.
+
+## What depends on this folder
+
+- `../index.html` loads each script with a `<script>` tag in a fixed order. `app.js` must come last because it reads
+  `GHM.pages`, `GHM.dom` and `GHM.adapter` the moment it loads.
+- `../sw.js` lists every script in `SHELL` so the app opens offline. If you add, rename or remove a script, update
+  both `index.html` and `SHELL`, and bump `CACHE` (now `ghm-shell-v1`) so browsers drop the old copy.
+- `apps/desktop/src-tauri/tauri.conf.json` serves `../../ui` and turns on `withGlobalTauri`, which `adapter.js`
+  needs. Its CSP is `script-src 'self'`, so inline scripts and scripts from other sites will not run.
+- `ghm serve` must serve `GET api/<name>?arg=...` and `POST api/run`, and check the `X-GHM-Token` header (see
+  `../README.md`).
+- The pages in `pages/` use `GHM.adapter` and `GHM.dom`. `app.js` shows each `GHM.pages.<id>` and hides the ones
+  marked `desktopOnly` when running in a browser.
```

## Evidence for the new lines
- Workspace re-check after changing actions: `apps/ui/js/adapter.js:103`, `:113-115`
- The `GHM.adapter`, `GHM.dom`, `GHM.charts` and `GHM.app` objects: `adapter.js:139`, `dom.js:92`, `charts.js:90`, `app.js:143`
- Faulty-workspace count in the navigation: `app.js:47-58`
- `app.js` runs last and reads the other globals as soon as it loads: `app.js:3`, `:6-8`, `:14`, `:149`; the tag order is at `index.html:34-44`
- No build step: `apps/ui/README.md:4`
- Token taken from the address and stored under `ghm.token`: `adapter.js:7`, `:18-28`
- Desktop vs. browser detection: `adapter.js:10-16`
- The service worker's script list and cache name: `apps/ui/sw.js:3-19`
- Tauri serves `../../ui` with `withGlobalTauri` on and `script-src 'self'`: `apps/desktop/src-tauri/tauri.conf.json:7`, `:12`, `:25`
- The HTTP endpoints and `X-GHM-Token` header: `adapter.js:73`, `:98`, `:118-122`
- Pages hidden in a browser when `desktopOnly`: `app.js:12-16`

## Not checked
- **`ghm serve` itself:** I didn't find or read its source, so its exact command, flags and printed link are NOT CHECKED. The diff relies only on what `apps/ui/README.md:44-49` and `adapter.js` say about it.
- **What the page files use:** I didn't open `pages/*.js`. The claim that they use `GHM.adapter` and `GHM.dom` comes from `adapter.js:2-3` and `pages/README.md:3`, not from the page files.
- **Folder contents:** I couldn't list the folder, so I don't know if it holds files beyond the ones `index.html` and `sw.js` load. NOT CHECKED.

## Not in the diff
`adapter.js:101-102` has two doc comments in a row. The first one ("Runs an action...") belongs to `run()` at line 105, but the `CHANGING` constant now sits between the comment and the function. That's a code comment, not a README line.
