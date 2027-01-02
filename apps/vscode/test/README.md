# test

Unit tests for the extension's logic. Run them from the repo root with `node --test "apps/vscode/test/*.test.js"`, or from
`apps/vscode` with `npm test`. They use only `node:test` and `node:assert`; the `vscode` module is replaced by a
stub, so no VS Code is needed.

- `unit.test.js`: the tests: CLI discovery, JSON normalizing, shell quoting, status bar words, the usage page, and
  a load check of every module with the stub.
- `vscodeStub.js`: the stand-in for the `vscode` module that the tests install before loading the code.
