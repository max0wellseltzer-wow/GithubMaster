The README at `apps/ui/icons/README.md` is already there and what it says is correct. It is missing two things you asked for: how to run or rebuild the icons, and what depends on them. The diff below adds both.

**What I checked:**
- **Line 3 is correct.** `icon.svg` draws a dark rounded square (`fill="#15263a"`, `rx="113"`), a green ring (`stroke="#34d399"`) and a light dot (`fill="#e6f1ff"`) (apps/ui/icons/icon.svg:4-6). The desktop `128x128.png` I opened shows the same design (apps/desktop/src-tauri/icons/128x128.png).
- **Line 7 is correct.** `icon.svg` is the favicon (apps/ui/index.html:13), the header mark (apps/ui/index.html:22) and the `"sizes": "any"` icon in the manifest (apps/ui/manifest.webmanifest:13).
- **Line 8 is correct.** `icon-192.png` is a PNG favicon (apps/ui/index.html:14), the Apple touch icon (apps/ui/index.html:15) and a manifest icon (apps/ui/manifest.webmanifest:11). The image renders at 192 by 192. The README doesn't mention the PNG favicon use, so the diff adds it.
- **Line 9 is correct.** `icon-512.png` is a manifest icon (apps/ui/manifest.webmanifest:12) and renders at 512 by 512.

**What's missing:**
- **Not referenced:** The service worker caches all three files (apps/ui/sw.js:20-22). Its cache name is `ghm-shell-v1` (apps/ui/sw.js:3), and the icons are served from that cache before the network is tried (apps/ui/sw.js:63-66).
- **Desktop app:** It shows this folder through `"frontendDist": "../../ui"` (apps/desktop/src-tauri/tauri.conf.json:7). Its own bundle icons are a separate set in `src-tauri/icons/` (tauri.conf.json:32-38), made from `apps/desktop/app-icon.png` (apps/desktop/README.md:14, 82).
- **Rebuilding:** The folder has no build step (apps/ui/README.md:4).
- **NOT CHECKED:**
  - How `icon-192.png` and `icon-512.png` were made from `icon.svg`. I found no script for it.
  - Whether `apps/ui/icons` holds any files besides these three. I can't list the folder.

```diff
--- a/apps/ui/icons/README.md
+++ b/apps/ui/icons/README.md
@@ -1,9 +1,34 @@
 # apps/ui/icons
 
 The GithubMaster icon: a green ring with a dot on a dark rounded square. The same design as the desktop app's icon.
+Colours: background `#15263a`, ring `#34d399`, dot `#e6f1ff` (from `icon.svg`).
 
 | File | What it is |
 |---|---|
 | `icon.svg` | The icon as a vector; used as the favicon, the header mark and the "any" size in the manifest |
-| `icon-192.png` | The icon at 192 by 192 pixels, for the manifest and the Apple touch icon |
+| `icon-192.png` | The icon at 192 by 192 pixels, for the manifest, the PNG favicon and the Apple touch icon |
 | `icon-512.png` | The icon at 512 by 512 pixels, for the manifest |
+
+## How to use it
+
+There is nothing to run: the files are served as they are, like the rest of `apps/ui` (no build step).
+To see them, open the page through `ghm serve` or the desktop app (`npm run dev` in `apps/desktop`).
+
+After you change an icon:
+
+- Keep the three files the same design, and keep the PNGs at exactly 192x192 and 512x512 (the manifest gives these sizes).
+- Raise `CACHE` in `../sw.js` (for example `ghm-shell-v1` to `ghm-shell-v2`). The service worker serves icons from its
+  cache first, so without this, browsers that already installed the app keep the old icon.
+- If the desktop app should match, update `apps/desktop/app-icon.png` too, and rebuild its icons
+  (see "Icons" in `apps/desktop/README.md`). The desktop app's own icons are not taken from this folder.
+
+## What depends on it
+
+| Where | What it uses |
+|---|---|
+| `../index.html` | `icon.svg` as the favicon and the header mark; `icon-192.png` as the PNG favicon and the Apple touch icon |
+| `../manifest.webmanifest` | All three, as the installed web app's icons |
+| `../sw.js` | All three, in the app shell it caches for offline use |
+| `apps/desktop` | Shows `apps/ui` (`frontendDist: "../../ui"`), so the header mark appears in the desktop window too |
+
+Rename or move a file and these references break; they use the paths `icons/icon.svg`, `icons/icon-192.png` and
+`icons/icon-512.png`.
```

The two-colour line, the "Keep the three files the same design" rule and the advice to raise `CACHE` are my recommendations based on the lines cited above. The repo doesn't state them as rules anywhere.
