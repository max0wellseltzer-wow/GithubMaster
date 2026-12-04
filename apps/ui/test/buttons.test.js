// The Buttons page in a real browser against the real `ghm serve`, at desktop and phone width.
//   node apps/ui/test/buttons.test.js        (from the GithubMaster folder; needs Playwright with Chromium, and python)
// It makes a throwaway data folder and workspace, starts ghm serve on them, and stops it at the end. Nothing of
// yours is read or changed. Each `must` line is one thing the page has to do; the run exits 1 on the first that fails.
"use strict";
const { chromium } = require("playwright");
const { spawn, spawnSync } = require("child_process");
const fs = require("fs");
const os = require("os");
const path = require("path");

const ROOT = path.resolve(__dirname, "..", "..", "..");
const GHM = path.join(ROOT, "loadout", "ghmGHM.py");
const tmp = fs.mkdtempSync(path.join(os.tmpdir(), "ghm-buttons-"));
const env = Object.assign({}, process.env, { GHM_DATA: path.join(tmp, "data"), GHM_HOME: "" });
const ws = path.join(tmp, "ws");
const python = process.env.PYTHON || "python";
let passed = 0;

function ghm() {
  const done = spawnSync(python, ["-B", GHM].concat(Array.from(arguments)), { env: env, encoding: "utf-8" });
  if (done.status !== 0) throw new Error("ghm " + Array.from(arguments).join(" ") + " failed:\n" + done.stdout + done.stderr);
  return done.stdout;
}

function must(what, ok) {
  if (!ok) throw new Error("NOT: " + what);
  passed += 1;
}

async function main() {
  const server = spawn(python, ["-B", GHM, "serve", "--port", "8793"], { env: env });
  const link = await new Promise(function (resolve, reject) {
    let said = "";
    server.stdout.on("data", function (chunk) {
      said += chunk;
      const found = said.match(/http:\/\/\S+/);
      if (found) resolve(found[0]);
    });
    server.on("exit", function () { reject(new Error("ghm serve stopped: " + said)); });
  });
  const browser = await chromium.launch();
  const errors = [];
  try {
    for (const size of [{ width: 1280, height: 900 }, { width: 390, height: 800 }]) {
      const context = await browser.newContext({ viewport: size, serviceWorkers: "block" });
      const page = await context.newPage();
      page.on("console", function (m) { if (m.type() === "error") errors.push(m.text()); });
      page.on("pageerror", function (e) { errors.push(e.message); });
      const card = function (label) { return page.locator('section[aria-label="' + label + '"]'); };
      await page.goto(link + "#buttons");
      await page.waitForSelector(".button-card");
      const wide = size.width > 600;
      must(size.width + "px: no sideways scrolling", !(await page.evaluate(function () { return document.documentElement.scrollWidth > window.innerWidth; })));
      must(size.width + "px: no stray text such as null", !/\bnull\b|undefined/.test(await page.locator("main").innerText()));
      if (!wide) { await context.close(); continue; }

      // no workspace tracked yet: a button that needs one says so and runs nothing
      must("the three starters are there, starters first", (await page.locator(".button-card .btn.big").allInnerTexts()).join("|") === "Morning check|Fix what is missing|Update everything");
      await card("Morning check").locator(".btn.big").click();
      must("with no workspace, a button asks for one", /Choose a workspace first/.test(await card("Morning check").locator(".notice.bad").innerText()));

      ghm("new", "seed", ws, "--purpose", "the buttons test");
      ghm("apply", ws, "lean");
      await page.reload();
      await page.waitForSelector(".button-card");

      // simple: make a button from phrases, run it
      await page.fill("#button-label", "Friday check");
      await page.click("text=Add a step");
      await page.locator(".maker-steps select").nth(1).selectOption("what did I spend");
      await page.click("text=Save button");
      await card("Friday check").waitFor();
      must("a made button shows no command in the simple view", (await card("Friday check").locator(".cmd").count()) === 0);
      await card("Friday check").locator(".btn.big").click();
      await card("Friday check").locator(".result").waitFor({ timeout: 180000 });
      must("a button that only looks runs on one click, both steps", (await card("Friday check").locator(".result .steps li").count()) === 2);
      must("its file holds the steps as typed", /\[friday-check\] Friday check\ndoctor \{ws\}\nusage \{ws\} --week\n/.test(fs.readFileSync(path.join(env.GHM_DATA, "chains.txt"), "utf-8")));

      // the three verdicts, drawn from canned answers
      for (const [state, look, words] of [["findings", "amber", "found things"], ["stopped", "bad", "stopped before the end"]]) {
        await page.route("**/api/run", function (route) {
          route.fulfill({ contentType: "application/json", body: JSON.stringify({ code: state === "findings" ? 1 : 2, output: JSON.stringify({
            name: "friday-check", label: "Friday check", state: state, of: 2,
            steps: [{ words: ["doctor", ws], phrase: "check health", code: 1, output: "<b>fault</b>: a hook is missing", state: state }] }) }) });
        }, { times: 1 });
        await card("Friday check").locator(".btn.big").click();
        await card("Friday check").locator(".result." + look).waitFor();
        must(state + " is drawn as " + look + " and says so", (await card("Friday check").locator(".result-title").innerText()).indexOf(words) !== -1);
        must(state + ": what a step printed is shown as text, never as markup", (await card("Friday check").locator(".result b").count()) === 0);
      }
      must("a stopped run says how many steps did not run", /1 step\(s\) after it did not run/.test(await card("Friday check").locator(".result-title").innerText()));

      // a button that changes things asks for a second click
      const fix = card("Fix what is missing").locator(".btn.big");
      await fix.click();
      must("a button that changes things arms on the first click", (await fix.innerText()) === "Click again to confirm");
      must("... and has run nothing", (await card("Fix what is missing").locator(".result").count()) === 0);
      await page.waitForTimeout(5200);

      // advanced
      await page.check("#advanced");
      await page.waitForSelector("#command");
      must("advanced shows the command behind a step", (await card("Friday check").locator(".cmd").first().innerText()) === "ghm doctor {ws}");
      await page.locator(".maker-steps select").first().selectOption("");
      must("a phrase switched to a typed command keeps its words, ready to edit", (await page.locator(".maker-steps input").first().inputValue()) === "doctor {ws}");
      await page.fill("#sentence", "Spend only: what did I spnd");
      await page.click("text=Show what it would be");
      await page.waitForSelector("#sentence-title ~ .out .result");
      must("a sentence with a wrong phrase is refused with the nearest one", /Did you mean 'what did I spend'/.test(await page.locator("#sentence-title ~ .out .output").innerText()));
      await page.fill("#sentence", "Spend only: what did I spend");
      await page.click("text=Save it");
      await card("Spend only").waitFor();
      passed += 1;

      // the command box
      const run = page.locator("#command-title ~ button");
      const box = page.locator("#command-title ~ .out");
      await page.fill("#command", "clinic {ws} --only coroner");
      await run.click();
      await box.locator(".result").waitFor({ timeout: 180000 });
      must("the command box runs a looking command on one click", /CLINIC/.test(await box.locator(".output").innerText()));
      await page.fill("#command", "uninstall {ws} --yes");
      await run.click();
      must("the command box refuses what ghm serve would not run", /This box runs only/.test(await box.locator(".notice.bad").innerText()));
      await page.fill("#command", "untrack /nowhere/at/all");
      await run.click();
      must("the command box asks twice before a command that changes things", /Click again to confirm/.test(await run.innerText()));
      await page.fill("#command", "");

      // run at session start: on, then off
      await card("Friday check").locator("text=Run it at every session start here").click();
      await card("Friday check").locator("text=Stop running it at session start").waitFor({ timeout: 180000 });
      must("start on: the workspace's record names the piece", /with checks\/chain\/chain\.start/.test(fs.readFileSync(path.join(ws, "config", "stack.txt"), "utf-8")));
      must("start on: one trigger line", fs.readFileSync(path.join(env.GHM_DATA, "triggers.txt"), "utf-8").split("\n").filter(function (l) { return l.indexOf("friday-check\t") === 0; }).length === 1);
      must("a button that changes things is offered no start", (await card("Fix what is missing").locator("text=Run it at every session start here").count()) === 0);
      await card("Friday check").locator("text=Stop running it at session start").click();
      await card("Friday check").locator("text=Run it at every session start here").waitFor();
      passed += 1;

      // copy a starter, delete one of your own
      await card("Morning check").locator("text=Copy and change").click();
      must("copying a starter fills the maker under a new name", (await page.inputValue("#button-label")) === "Morning check (mine)" && (await page.locator(".maker-steps li").count()) === 3);
      must("a starter has no Delete", (await card("Morning check").locator("text=Delete").count()) === 0);
      await card("Spend only").locator("text=Delete").click();
      await card("Spend only").locator("text=Click again to confirm").click();
      await card("Spend only").waitFor({ state: "detached" });
      passed += 1;
      if (process.env.SHOTS) await page.screenshot({ path: path.join(process.env.SHOTS, "buttons-advanced.png"), fullPage: true });
      await context.close();
    }
    must("no error in the browser's console: " + errors.join(" | "), errors.length === 0);
  } finally {
    await browser.close();
    server.kill();
    fs.rmSync(tmp, { recursive: true, force: true });
  }
}

main().then(function () { console.log("BUTTONS PAGE OK (" + passed + " checks)"); }, function (error) {
  console.error("BUTTONS PAGE FAILED\n" + error.message);
  process.exit(1);
});
