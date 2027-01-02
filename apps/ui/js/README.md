# apps/ui/js

Scripts for the page. They are plain browser scripts that share one global object, `window.GHM`. Load order is set in
`index.html`: the adapter and helpers first, then the pages, then the app shell last.

| File | What it is |
|---|---|
| `adapter.js` | The one module that talks to the CLI: Tauri invoke in the desktop app, HTTP with the token in a browser; reads the token from the address once |
| `dom.js` | Helpers the pages share: build elements, notices, number and date formats, the result block of an action, and the two-click button |
| `starMap.js` | The Cockpit's star map: the layout, the drawing on a canvas, the replay of history |
| `charts.js` | The bar chart, drawn on a canvas with plain 2D calls; reads its colours from the page's CSS variables |
| `app.js` | The app shell: navigation, drawing the page for the address hash, the mode label, the cloud button, the service worker, and the browser fault notifications |
| `pages/` | One file per page (see `pages/README.md`) |
