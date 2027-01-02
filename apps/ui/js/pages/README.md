# apps/ui/js/pages

One file per page. Each registers itself as `GHM.pages.<id>` with a title and a `render(root)` function that draws into
`root`. `js/app.js` lists the pages in order and hides the desktop-only ones in a browser.

| File | What it is |
|---|---|
| `workspaces.js` | Workspaces: a card per workspace with health, faults, missing programs and their install command, doctor, the Morning check button, install tools, untrack |
| `cockpit.js` | The Cockpit: the one move, the forgotten files, the sky, the instruments and the lenses |
| `buttons.js` | Buttons: a card per button (a chain of steps), run with the result drawn step by step, the maker that picks steps from plain phrases, and the Advanced switch (commands, a sentence into a button, run at session start, a command box) |
| `add.js` | Add workspace: track a folder that exists, or make a new one (prototype, seed or project) and optionally apply a stack |
| `stacks.js` | Stacks: the stack builder. Pieces switched off become `--without`, pieces added become `--with`; the plan, then apply |
| `usage.js` | Usage: tokens per week as a bar chart and table, and the sessions table with the over-limit sessions marked |
| `programs.js` | Programs: each program the pieces run, installed or not, its install command with a copy button, and who needs it |
| `settings.js` | Settings: about, and in the desktop app the CLI command, background checks, start at login, the file-manager button and updates; in a browser, notifications and install hints |
| `keys.js` | Keys (desktop only): store, show, replace and delete API keys in the system keychain; only names are remembered in the browser |
