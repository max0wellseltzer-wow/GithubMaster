# apps/ui

The one web page of GithubMaster. It is both the frontend of the desktop app (Tauri shows it) and a web app that
`ghm serve` shows in a browser, on a phone or on a laptop. It is plain HTML, CSS and JavaScript: no build step, no npm.

Pages: Cockpit (one screen for a session new to a repo: what it is, the next move, where work lies, what to watch out
for, the repo as a star map that replays its history; the other instruments are folded; it only reads), Workspaces (health, faults, missing programs, doctor, untrack), Buttons (press a button and its steps run in
order; make one from plain phrases; an Advanced switch shows the commands, a step's options to edit, a sentence
box and a button copied as its sentence, run at session start and a command box that asks twice before a command
that changes things; each card shows its last run, and the workspace list ends in "Every workspace"), Add workspace (track a folder, or make a new one),
Stacks (the stack builder: pieces on and off, the plan, apply), Usage (tokens per week and per session), Programs
(what the pieces run, installed or not), Settings, and Keys (desktop app only: API keys in the system keychain).

## Files

| File | What it is |
|---|---|
| `index.html` | The page shell: header, navigation, the main area, and the script tags in load order |
| `manifest.webmanifest` | The installable web app's name, colours, start address and icons |
| `sw.js` | The service worker: caches the shell so the app opens without a network; never caches `/api/` |
| `css/` | The stylesheet, with light and dark colours (see `css/README.md`) |
| `js/` | The scripts: the adapter, shared helpers, the chart, the app shell, and the pages (see `js/README.md`) |
| `test/` | `buttons.test.js`: the Buttons page driven in Chromium against the real `ghm serve`, on a throwaway data folder and workspace |
| `test/cockpit.test.js` | the Cockpit page driven the same way, on a small repo it makes |
| `icons/` | The app icon as SVG and PNG 192 and 512 (see `icons/README.md`) |

## How it talks to the CLI

Pages never call the network themselves. They call `GHM.adapter` (`js/adapter.js`):

- In the desktop app (`window.__TAURI__` exists) it calls the Rust commands `ghm_api`, `ghm_run` and the desktop-only
  ones (`settings_get`, `secret_get`, ...) through `window.__TAURI__.core.invoke`. `app.withGlobalTauri` is on in
  `apps/desktop/src-tauri/tauri.conf.json`.
- In a browser it calls `GET api/<name>?arg=...` for `ghm api <name>` and `POST api/run` with `{"args": [...]}` for an
  action. Every call sends the header `X-GHM-Token`.

The token: the page reads `?token=` from the address once, keeps it in `localStorage` under `ghm.token`, and removes it
from the address bar. Open the link that `ghm serve` prints; a missing or wrong token shows a plain message.

## What the browser version can and cannot do

- Works in a browser and on a phone home screen (Add to Home Screen / Install app): health, usage, doctor, apply,
  install tools, track and make workspaces.
- "Start a cloud session" opens https://claude.ai/code. No parameters are passed.
- Notifications: while the page is open and notifications are allowed, a workspace that goes from healthy to faulty
  sends a notification. The page checks every 5 minutes and when it becomes visible.
- Limit: notifications when the page is closed need a push server. GithubMaster does not run one, so none is built.
  The desktop app keeps checking in the background and does not have this limit.

## What `ghm serve` must serve

- `/` and every file under this folder, at the same relative paths (`index.html` at `/`).
- `/sw.js` with no long cache, and the service worker must be served from `/` so its scope covers the whole app.
- `manifest.webmanifest` as `application/manifest+json`, SVG as `image/svg+xml`, JavaScript as `text/javascript`.
- `/api/<name>` answering the contract JSON, and `POST /api/run`. The token check is the server's job.
- A process card runs `ghm press NAME`; the server adds `--fenced`, so a page can hand a process no words of its own.
- `POST /api/run` runs only the words in `SERVED` (`loadout/ghmGHM.py`). The Buttons page uses `chain`, `clinic` and
  `compile` from that list; what a button's step may be is held on the computer by `chainGHM.check()`, not by the page.

## Testing

Tested with Playwright and Chromium against a stand-in server that returns the contract JSON: every page renders at
1280px and 390px wide with no console errors and no horizontal scrolling on phones; the stack builder, track, make,
doctor, untrack, copy and the no-token message work. The desktop mode was tested with a mocked `window.__TAURI__`
bridge (keys, settings, checks). The Buttons page has its own test, `node apps/ui/test/buttons.test.js` (needs Playwright with Chromium): 47 checks
against the real `ghm serve` at 1280px and 390px, among them no workspace chosen, make and run, a button's last run,
the three verdicts (green, amber, red), the two-click button, the Advanced switch, a sentence in and a sentence out,
the command box and its two refusals, start on and off (the hook put in and taken out), every workspace at once, the
Morning check on a workspace's card, copy and delete. Its last part is desktop mode with the app's bridge
(`window.__TAURI__`) stood in for: the buttons are drawn and run through `ghm_api` and `ghm_run`, and the command box
refuses `uninstall` without asking the bridge. The app itself puts no limit on what `ghm_run` runs, so that limit is
the page's own. The built desktop app (Tauri) is still not run by any test. See `apps/desktop/README.md` for the desktop build.
