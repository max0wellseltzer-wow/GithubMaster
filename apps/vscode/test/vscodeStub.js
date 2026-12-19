// Stands in for the vscode module in the unit tests, so the extension's files load with plain Node and no VS Code.
// Every method does nothing and returns a disposable, an empty list or undefined, which is all the load check needs.
const Module = require('node:module');

function disposable() {
  return { dispose() {} };
}

class EventEmitter {
  constructor() {
    this.listeners = [];
    this.event = (listener) => {
      this.listeners.push(listener);
      return disposable();
    };
  }

  fire(value) {
    for (const listener of this.listeners) listener(value);
  }

  dispose() {}
}

class TreeItem {
  constructor(label, collapsibleState) {
    this.label = label;
    this.collapsibleState = collapsibleState;
  }
}

class ThemeIcon {
  constructor(id) {
    this.id = id;
  }
}

class RelativePattern {
  constructor(base, pattern) {
    this.base = base;
    this.pattern = pattern;
  }
}

function makeStub() {
  const watcher = () => ({
    onDidChange: () => disposable(),
    onDidCreate: () => disposable(),
    onDidDelete: () => disposable(),
    dispose() {},
  });
  return {
    EventEmitter,
    TreeItem,
    ThemeIcon,
    RelativePattern,
    TreeItemCollapsibleState: { None: 0, Collapsed: 1, Expanded: 2 },
    StatusBarAlignment: { Left: 1, Right: 2 },
    ViewColumn: { Active: -1 },
    window: {
      activeTextEditor: undefined,
      createOutputChannel: () => ({ appendLine() {}, append() {}, show() {}, clear() {} }),
      createStatusBarItem: () => ({ show() {}, hide() {}, dispose() {}, text: '', tooltip: '' }),
      createTreeView: () => ({ dispose() {} }),
      createTerminal: () => ({ show() {}, sendText() {} }),
      createWebviewPanel: () => ({ webview: { html: '' } }),
      onDidCloseTerminal: () => disposable(),
      onDidChangeActiveTextEditor: () => disposable(),
      showWarningMessage: async () => undefined,
      showInformationMessage: async () => undefined,
      showErrorMessage: async () => undefined,
      showQuickPick: async () => undefined,
      showInputBox: async () => undefined,
      showOpenDialog: async () => undefined,
      showTextDocument: async () => undefined,
    },
    workspace: {
      workspaceFolders: [],
      isTrusted: true,
      getConfiguration: () => ({ get: (key, fallback) => fallback }),
      createFileSystemWatcher: watcher,
      onDidChangeWorkspaceFolders: () => disposable(),
      onDidSaveTextDocument: () => disposable(),
      onDidChangeConfiguration: () => disposable(),
      getWorkspaceFolder: () => undefined,
      openTextDocument: async () => ({}),
    },
    commands: {
      registerCommand: () => disposable(),
      executeCommand: async () => undefined,
    },
    env: {
      openExternal: async () => true,
      clipboard: { writeText: async () => undefined },
    },
    Uri: {
      parse: (s) => ({ fsPath: s, toString: () => s }),
      file: (p) => ({ fsPath: p, toString: () => p }),
    },
  };
}

// Makes require('vscode') return the stub. Safe to call more than once.
function install() {
  if (Module.__vscStubInstalled) return Module.__vscStubInstalled;
  const stub = makeStub();
  const original = Module._load;
  Module._load = function (request, parent, isMain) {
    if (request === 'vscode') return stub;
    return original.apply(this, arguments);
  };
  Module.__vscStubInstalled = stub;
  return stub;
}

module.exports = { install, makeStub };
