A README already exists at `apps/desktop/src-tauri/icons/README.md`, so below is a diff against it. It fixes three things: the tray row, the `icon.png` row and the regenerate command. It also adds the missing "how to run" and "what depends on it" sections.

```diff
--- a/apps/desktop/src-tauri/icons/README.md
+++ b/apps/desktop/src-tauri/icons/README.md
@@ -1,12 +1,36 @@
 # apps/desktop/src-tauri/icons
 
-Made by `npx tauri icon ../app-icon.png -o src-tauri/icons` from `apps/desktop/app-icon.png`, with the mobile folders removed.
+The app icons that the Tauri bundler puts into the GithubMaster desktop installers. They are all made from one source image, `apps/desktop/app-icon.png`. Do not edit them by hand.
 
 | File | What it is |
 |---|---|
-| `32x32.png` | The small icon for Linux and the tray |
-| `128x128.png` | The icon for Linux and the window |
+| `32x32.png` | The 32 by 32 app icon, listed in `bundle.icon` |
+| `128x128.png` | The 128 by 128 app icon, listed in `bundle.icon` |
 | `128x128@2x.png` | The 256 by 256 version of the 128 icon for high-density screens |
-| `icon.png` | The 512 by 512 icon for Linux packages |
+| `icon.png` | The 512 by 512 icon made by `tauri icon`. It is not listed in `bundle.icon` |
 | `icon.icns` | The macOS icon bundle |
 | `icon.ico` | The Windows icon |
+
+The tray icon does not come from this folder. `src-tauri/src/tray.rs` draws it in code as a coloured disc: green, red or grey.
+
+## Regenerate
+
+Replace `apps/desktop/app-icon.png` with a square PNG (it is currently 1024 by 1024). Then run this from `apps/desktop`:
+
+    npm run tauri icon app-icon.png -- -o src-tauri/icons
+
+If the command makes mobile folders (`android/`, `ios/`), delete them. Commit the regenerated files.
+
+## What depends on it
+
+- `src-tauri/tauri.conf.json` → `bundle.icon` lists `32x32.png`, `128x128.png`, `128x128@2x.png`, `icon.icns` and `icon.ico`. If you rename or delete any of them, `tauri build` breaks.
+- `npm run build` (`tauri build`) and `npm run dev` (`tauri dev`) in `apps/desktop` read them through `tauri::generate_context!()` in `src-tauri/src/lib.rs`.
```

## What each change is based on

- **Old line 3 (command):** The command doesn't work from either folder. Run from `apps/desktop`, `../app-icon.png` points to `apps/app-icon.png` instead of the source image. Run from `apps/desktop/src-tauri`, `-o src-tauri/icons` writes to `src-tauri/src-tauri/icons`. The source image exists at `apps/desktop/app-icon.png` (opened, 1024×1024). `apps/desktop/package.json:7` defines the `tauri` script, and `@tauri-apps/cli` is listed at `apps/desktop/package.json:12`.
- **Old line 7 (tray):** This is wrong. The tray icon is drawn in code by `status_icon`, with green, red and grey at `apps/desktop/src-tauri/src/tray.rs:15-35`. It is set at `tray.rs:62` and redrawn at `tray.rs:100`. No file from this folder is used.
- **Old line 8 ("the window"):** The window settings at `apps/desktop/src-tauri/tauri.conf.json:13-22` set no icon. Which bundled file Tauri uses as the window icon on each OS: NOT CHECKED.
- **Old line 10 (`icon.png` for Linux packages):** `bundle.icon` at `tauri.conf.json:32-38` doesn't list `icon.png`. Whether Tauri picks it up anyway: NOT CHECKED. It is 512×512 (opened).
- **Bundle settings and sizes:** `bundle.icon` is at `tauri.conf.json:32-38` and `"targets": "all"` is at `tauri.conf.json:30`. When opened, `32x32.png`, `128x128.png` and `128x128@2x.png` show the same image as `app-icon.png` at 32, 128 and 256 px.
- **Runtime:** `generate_context!()` is called at `apps/desktop/src-tauri/src/lib.rs:69`.

## What I couldn't check

- **Folder contents:** I can't list the folder. All six files in the table exist. `icon.icns` starts with an `icns` header and `icon.ico` reads as a binary .ico. Whether other files are in the folder, or whether mobile folders were really removed: NOT CHECKED.
- **`--` before `-o`:** I wrote `--` so npm passes `-o` through to the Tauri CLI. Whether `tauri icon` already writes to `src-tauri/icons` without `-o`: NOT CHECKED.
