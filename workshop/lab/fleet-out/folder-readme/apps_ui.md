The README at `apps/ui/README.md` already exists and is mostly accurate. Below are the lines that are out of date or missing, as a unified diff against `apps/ui/README.md`.

```diff
--- a/apps/ui/README.md
+++ b/apps/ui/README.md
@@ -12,6 +12,7 @@
 | File | What it is |
 |---|---|
+| `README.md` | This page |
 | `index.html` | The page shell: header, navigation, the main area, and the script tags in load order |
 | `manifest.webmanifest` | The installable web app's name, colours, start address and icons |
 | `sw.js` | The service worker: caches the shell so the app opens without a network; never caches `/api/` |
@@ -19,13 +20,38 @@
 | `icons/` | The app icon as SVG and PNG 192 and 512 (see `icons/README.md`) |
 
+Adding, renaming or removing a file under `css/`, `js/` or `icons/` means three edits: its tag in `index.html`, its
+line in `SHELL` in `sw.js`, and a new `CACHE` name in `sw.js` (`ghm-shell-v1` now) so phones drop the old copy.
+
+## Run it
+
+- In a browser: `ghm serve` (port 8765), or `ghm serve --port <n>`. Open the `http://127.0.0.1:8765/?token=...` link
+  it prints. Ctrl+C stops it.
+- On a phone on the same network: `ghm serve --lan`. It listens on every interface and prints this PC's LAN address.
+  Anyone who has that link can run GithubMaster here, so keep it private.
+- In the desktop app: `cd apps/desktop`, `npm install`, `npm run dev` (see `apps/desktop/README.md`).
+- There is no build step. Edit a file and reload the page.
+
+## What depends on it
+
+- `ghm serve` serves this folder from GithubMaster's home (`<home>/apps/ui`). It refuses to start if the folder is missing.
+- The desktop app: `build.frontendDist` is `../../ui` in `apps/desktop/src-tauri/tauri.conf.json`. Its CSP allows
+  only `script-src 'self'` and `style-src 'self'`, so this folder must not use inline scripts or inline styles.
+- The Python package ships this folder (`pyproject.toml`, wheel `force-include` and sdist `include`). `ghm setup` and
+  `ghm update` copy it into `~/.githubmaster/home` (`CARRIED` in `loadout/ghmGHM.py`).
+
 ## How it talks to the CLI
 
 Pages never call the network themselves. They call `GHM.adapter` (`js/adapter.js`):
 
-- In the desktop app (`window.__TAURI__` exists) it calls the Rust commands `ghm_api`, `ghm_run` and the desktop-only
-  ones (`settings_get`, `secret_get`, ...) through `window.__TAURI__.core.invoke`. `app.withGlobalTauri` is on in
-  `apps/desktop/src-tauri/tauri.conf.json`.
+- In the desktop app (`window.__TAURI__` exists) it calls the Rust commands `ghm_api`, `ghm_run` and the desktop-only
+  ones (`settings_get`, `secret_get`, ...) through `window.__TAURI__.core.invoke`. After `track`, `untrack`, `new`,
+  `apply` or `uninstall` it also calls `monitor_refresh`. `app.withGlobalTauri` is on in
+  `apps/desktop/src-tauri/tauri.conf.json`.
 - In a browser it calls `GET api/<name>?arg=...` for `ghm api <name>` and `POST api/run` with `{"args": [...]}` for an
-  action. Every call sends the header `X-GHM-Token`.
+  action. Every call sends the header `X-GHM-Token`. The API names are `status`, `stacks`, `presets`, `pieces`,
+  `programs`, `plan` and `usage`. `api/run` accepts only `apply`, `plan`, `doctor`, `ready`, `new`, `track`, `untrack`,
+  `usage` and `update`; anything else gets a 400.
@@ -43,9 +69,10 @@
 
-## What `ghm serve` must serve
+## What `ghm serve` does (`serve()` in `loadout/ghmGHM.py`)
 
 - `/` and every file under this folder, at the same relative paths (`index.html` at `/`).
-- `/sw.js` with no long cache, and the service worker must be served from `/` so its scope covers the whole app.
-- `manifest.webmanifest` as `application/manifest+json`, SVG as `image/svg+xml`, JavaScript as `text/javascript`.
-- `/api/<name>` answering the contract JSON, and `POST /api/run`. The token check is the server's job.
+- `Cache-Control: no-cache` on `/`, `/index.html` and `/sw.js`. The service worker is served from `/`, so its scope covers the whole app.
+- `manifest.webmanifest` as `application/manifest+json`, SVG as `image/svg+xml`, JavaScript as `text/javascript`, CSS as `text/css`.
+- `/api/<name>` and `POST /api/run` send JSON with `Cache-Control: no-store`. The token can come from `X-GHM-Token` or `?token=`.
+  A wrong or missing token gets a 401, which the page shows as the no-token message. An API error gets a 400 with `{"error": ...}`.
+- The token is made once and kept in `~/.githubmaster/token`.
```

## What each change rests on
- **The new file-list note:** the script tags in `apps/ui/index.html:34-44` match the `SHELL` list in `apps/ui/sw.js:4-23` line for line, and the cache name is set in `apps/ui/sw.js:3`.
- **Run it:**
  - The command and its options are in `loadout/ghmGHM.py:20` and `:572-573`.
  - What it listens on and the link it prints: `loadout/ghmGHM.py:638-648`.
  - The desktop steps: `apps/README.md:12`.
  - "No build step" was already claimed in the README (`apps/ui/README.md:4`).
- **What depends on it:**
  - `ghm serve` serving the folder, and refusing without it: `loadout/ghmGHM.py:575-577`.
  - The desktop app: `apps/desktop/src-tauri/tauri.conf.json:7` (`frontendDist`) and `:25` (the CSP).
  - The package: `pyproject.toml:41` and `:45`.
  - The copy into `~/.githubmaster/home`: `loadout/ghmGHM.py:64` and `:104-110`.
- **How it talks to the CLI:**
  - `monitor_refresh` and the list of actions that trigger it: `apps/ui/js/adapter.js:103` and `:113-115`.
  - The API names: `loadout/ghmGHM.py:239`.
  - The actions `api/run` accepts, and the 400 for anything else: `loadout/ghmGHM.py:67` and `:630-631`.
- **What `ghm serve` does:**
  - Content types: `loadout/ghmGHM.py:580-581`.
  - `no-cache` on the page and service worker: `:586-588`.
  - `no-store` on API answers: `:599`.
  - Where the token can come from: `:604`.
  - The 401 and 400 answers: `:613` and `:617`.
  - The token file: `:554-562`.
  - The page turning a 401 into the no-token message: `apps/ui/js/adapter.js:60-61` and `apps/ui/js/app.js:78-82`.

## Lines I left alone (checked and accurate)
- Lines 3-8 (what the page is, and the page list): match `js/app.js:8` and `js/pages/README.md`.
- Lines 31-32 (the token): match `js/adapter.js:7` and `:18-28`.
- Lines 38-42 (cloud button, notifications, the 5-minute check): match `index.html:29` and `js/app.js:9` and `:94-123`.

## Not checked
- **Other files in the folder:** I couldn't list `apps/ui` (reading a directory fails), so there may be files that no README or `index.html` mentions.
- **The Testing section (lines 51-56):** the Playwright and Chromium runs and the mocked `window.__TAURI__` bridge. I found no test file to confirm them.
- **The VS Code extension:** `loadout/ghmGHM.py:201` says it reads `ghm api` JSON, but I didn't open `apps/vscode` to see whether it uses anything in `apps/ui`.
- **The Rust commands:** I didn't check that `settings_get`, `secret_get` and `monitor_refresh` exist in `apps/desktop/src-tauri`.
