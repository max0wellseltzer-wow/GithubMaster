The README at `apps/ui/js/pages/README.md` exists, and its table matches the seven page files. What's stale: line 3 lists only `title` and `render(root)`, but each page also registers an `id` and a `desktopOnly` flag. What's missing: how to run the pages, what they need loaded first, and what depends on them.

```diff
--- a/apps/ui/js/pages/README.md
+++ b/apps/ui/js/pages/README.md
@@ -1,7 +1,9 @@
 # apps/ui/js/pages
 
-One file per page. Each registers itself as `GHM.pages.<id>` with a title and a `render(root)` function that draws into
-`root`. `js/app.js` lists the pages in order and hides the desktop-only ones in a browser.
+One file per page. Each registers itself as `GHM.pages.<id> = { id, title, desktopOnly, render }`. `render(root)` is
+async and draws into `root`, a fresh `<div class="page">` that `js/app.js` swaps into `<main>` when it finishes. If it
+throws, the app shows the error in place of the page. `js/app.js` lists the pages in order (`ORDER`), builds the
+navigation from them, and hides the `desktopOnly` ones in a browser.
 
 | File | What it is |
 |---|---|
@@ -13,3 +15,27 @@
 | `settings.js` | Settings: about, and in the desktop app the CLI command, background checks, start at login, the file-manager button and updates; in a browser, notifications and install hints |
 | `keys.js` | Keys (desktop only): store, show, replace and delete API keys in the system keychain; only names are remembered in the browser |
+
+## How to run
+
+There is no build step. These are plain scripts loaded by `apps/ui/index.html`, and the same page serves both modes:
+
+- Browser or phone: run `ghm serve` and open the link it prints once. The link ends in `?token=`, and the page keeps
+  the token.
+- Desktop app: the Tauri shell shows the same `index.html`. Calls to `GHM.adapter.desktopCall(...)` work only there.
+
+## What the pages need
+
+These must load first, in this order: `js/adapter.js` (`GHM.adapter`: `api`, `run`, `desktopCall`, `isDesktop`,
+`messageOf`), `js/dom.js` (`GHM.dom`: `el`, `notice`, `showResult`, `twoStep`, `fmtNumber`, `fmtDate`), and
+`js/charts.js` (`GHM.charts.barChart`, used by `usage.js`).
+
+## What depends on this folder
+
+- `apps/ui/index.html` has one `<script>` tag per page, before `js/app.js`.
+- `apps/ui/js/app.js` uses the `ORDER` list of page ids. It calls `render`, and reads `title` and `desktopOnly`.
+- `apps/ui/sw.js` lists every page file in `SHELL` so it is cached for offline use.
+
+To add a page, change all three places: add a script tag in `index.html`, the id in `ORDER` in `app.js`, and the path
+in `SHELL` in `sw.js`. Then change `CACHE` (`ghm-shell-v1`) so browsers download the new shell.
```

**Evidence:**
- Registration shape: `apps/ui/js/pages/keys.js:128` (`desktopOnly: true`), `apps/ui/js/pages/settings.js:239` and `apps/ui/js/pages/usage.js:135` (`desktopOnly: false`).
- Rendering into a stage div and showing errors: `apps/ui/js/app.js:72-85`.
- Page order and hiding desktop-only pages: `apps/ui/js/app.js:8`, `apps/ui/js/app.js:14-16`.
- `ghm serve` and the `?token=` link: `apps/ui/js/app.js:81`. One page for both modes: `apps/ui/index.html:2`.
- Script load order: `apps/ui/index.html:34-44`.
- Offline cache list and cache name: `apps/ui/sw.js:3-19`. Cached files are served before the network: `apps/ui/sw.js:63-66`.
- Helpers the pages use:
  - `apps/ui/js/pages/usage.js:13,66,94`
  - `apps/ui/js/pages/workspaces.js:21,51`
  - `apps/ui/js/pages/programs.js:36`
  - `apps/ui/js/pages/keys.js:61`
- Table rows checked against the header comments of each file: `workspaces.js:1-2`, `add.js:1-2`, `stacks.js:1-2`, `usage.js:1-2`, `programs.js:1-2`, `settings.js:1-3`, `keys.js:1-2`. Settings details match `settings.js:224-233` and `settings.js:198-199`.

**NOT CHECKED:**
- Whether the folder holds files other than the seven listed. I couldn't list the directory, and only the seven files are referenced in `apps/ui/index.html` and `apps/ui/sw.js`.
- The registration lines and `desktopOnly` values in `workspaces.js`, `add.js`, `stacks.js` and `programs.js`. I only read their first 40–60 lines.
- The functions inside `js/adapter.js`, `js/dom.js` and `js/charts.js`. The names in the diff come from calls I saw in the page files, not from those files.
- The commands that build or launch the Tauri desktop app.
- Whether any tests or other files outside `apps/ui` refer to these pages.
