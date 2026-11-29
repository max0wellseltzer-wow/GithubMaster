// Entry point of the GithubMaster extension. On startup it creates the status bar item and the tree, registers
// the commands, starts the file watchers, and runs the first check. Deactivation stops the dashboard, if running.
// It runs the GithubMaster CLI (ghm, or loadout/ghmGHM.py) through src/vscCli.js; nothing here is a copy of it.
const vscode = require('vscode');
const { vscCreateBar } = require('./src/vscBar');
const { vscCreateTree } = require('./src/vscTree');
const { vscRegisterCommands, vscStopDashboard } = require('./src/vscActions');
const { vscWatchStart } = require('./src/vscWatch');
const { vscCheckNow, vscOnState, vscNoticeMissing, vscState } = require('./src/vscStatus');
const { TERMINAL_PREFIX } = require('./src/vscTerminal');

function activate(context) {
  vscCreateBar(context);
  vscCreateTree(context);
  vscRegisterCommands(context);

  // A check that finds a workspace with GithubMaster but no command to run says so, once in a while.
  context.subscriptions.push(
    vscOnState(() => {
      if (vscState().folders.some((f) => f.notFound)) vscNoticeMissing();
    }),
  );
  // When a GithubMaster terminal closes (a set-up, an install), the workspace is checked again.
  context.subscriptions.push(
    vscode.window.onDidCloseTerminal((terminal) => {
      if (typeof terminal.name === 'string' && terminal.name.startsWith(TERMINAL_PREFIX)) vscCheckNow();
    }),
  );

  vscWatchStart(context, (reason) => vscCheckNow(reason));
  vscCheckNow();
}

function deactivate() {
  vscStopDashboard();
}

module.exports = { activate, deactivate };
