The README in `apps/vscode/test` is mostly accurate. These lines need changing or adding:

1. **Possibly stale:** the repo-root command `node --test apps/vscode/test` (`apps/vscode/test/README.md:3`) passes a folder. The npm script passes a glob instead, `node --test "test/*.test.js"` (`apps/vscode/package.json:214`). CI runs Node 22 (`.github/workflows/ci.yml:145`). NOT CHECKED: whether Node 22 accepts a bare folder for `--test`. The diff switches to the glob form, which matches the npm script.
2. **Incomplete:** the README says only "CLI discovery". The tests also run the CLI by starting real child processes with `process.execPath` (`unit.test.js:105-130`), and the file's own header says "CLI discovery and running" (`unit.test.js:1`). The README also doesn't say which modules are tested (`unit.test.js:10-30`, `:299`).
3. **Missing:** how the stub works (`vscodeStub.js:103-116`).
4. **Missing:** what depends on this folder:
   - the `test` script (`package.json:214`)
   - the CI `apps` job (`ci.yml:146-151`)
   - `.vscodeignore`, which keeps it out of the `.vsix` (`.vscodeignore:2`)
   - the link in the parent README (`apps/vscode/README.md:69`)

```diff
--- a/apps/vscode/test/README.md
+++ b/apps/vscode/test/README.md
@@ -1,9 +1,24 @@
 # test
 
-Unit tests for the extension's logic. Run them from the repo root with `node --test apps/vscode/test`, or from
-`apps/vscode` with `npm test`. They use only `node:test` and `node:assert`; the `vscode` module is replaced by a
-stub, so no VS Code is needed.
+Unit tests for the extension's logic. They use only `node:test` and `node:assert`; the `vscode` module is replaced
+by a stub, so no VS Code is needed. The CLI-running tests start child processes with the current `node`, so no
+`ghm` is needed either.
 
-- `unit.test.js`: the tests: CLI discovery, JSON normalizing, shell quoting, status bar words, the usage page, and
-  a load check of every module with the stub.
-- `vscodeStub.js`: the stand-in for the `vscode` module that the tests install before loading the code.
+## How to run
+
+- From `apps/vscode`: `npm test` (runs `node --test "test/*.test.js"`).
+- From the repo root: `node --test "apps/vscode/test/*.test.js"`.
+
+CI runs `npm ci` then `npm test` in `apps/vscode` on Node 22 before it packages the extension.
+
+## Files
+
+- `unit.test.js`: the tests for `src/vscCli`, `src/vscData`, `src/vscText` and `src/vscUsageView`: CLI discovery
+  and running, JSON normalizing, shell quoting, status bar words, the usage page, and a check that `extension.js`
+  loads and that `activate` and `deactivate` run with the stub.
+- `vscodeStub.js`: the stand-in for the `vscode` module. `install()` hooks `Module._load` so `require('vscode')`
+  returns the stub (safe to call more than once); `makeStub()` builds a fresh one.
+
+## What depends on this folder
+
+- `apps/vscode/package.json`: the `test` script.
+- `.github/workflows/ci.yml`: the `apps` job runs `npm test`; a failure stops the `.vsix` build.
+- `apps/vscode/.vscodeignore`: `test/**` keeps these files out of the packaged extension.
+- `apps/vscode/README.md`: links here from its "Files here" list.
```

What each new line is based on:
- **Stub, no VS Code needed:** `vscodeStub.js:1`, `:103-116`
- **CLI tests use the current `node`:** `unit.test.js:106`, `:112`, `:117`, `:126`
- **npm script:** `package.json:214`
- **CI steps:** `ci.yml:143-151`. That a failing `npm test` stops the `vsix` step depends on `run:` stopping at the first failing command. NOT CHECKED: that the default shell does this.
- **Modules tested:** `unit.test.js:10-30`, `:298-307`
- **Packaging exclusion:** `.vscodeignore:2`
- **Parent README link:** `apps/vscode/README.md:69`

NOT CHECKED: whether `apps/vscode/test` holds any files besides `README.md`, `unit.test.js` and `vscodeStub.js`, because I had no way to list the folder. I also didn't check other workflow files beyond `ci.yml`.
