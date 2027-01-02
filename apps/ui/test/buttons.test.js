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
const other = path.join(tmp, "other");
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
  process.on("exit", function () { server.kill(); });   // a crash outside `try` left it holding the port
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
      const context = await browser.newContext({ viewport: size, serviceWorkers: "block", permissions: ["clipboard-read", "clipboard-write"] });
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
      must("the three first starters lead the page", (await page.locator(".button-card .btn.big").allInnerTexts()).slice(0, 3).join("|") === "Morning check|Fix what is missing|Update everything");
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
      await page.reload();
      await card("Friday check").waitFor();
      must("a button shows its last run on this workspace", /Last run here: ok/.test(await card("Friday check").locator(".last-run").innerText()));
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
      must("start on: the workspace has the start hook", fs.readFileSync(path.join(ws, ".claude", "settings.json"), "utf-8").indexOf("chainGHM") !== -1);
      must("start on: the workspace's record names the piece", /with checks\/chain\/chain\.start/.test(fs.readFileSync(path.join(ws, "config", "stack.txt"), "utf-8")));
      must("start on: one trigger line", fs.readFileSync(path.join(env.GHM_DATA, "triggers.txt"), "utf-8").split("\n").filter(function (l) { return l.indexOf("friday-check\t") === 0; }).length === 1);
      must("a button that changes things is offered no start", (await card("Fix what is missing").locator("text=Run it at every session start here").count()) === 0);
      await card("Friday check").locator("text=Stop running it at session start").click();
      await card("Friday check").locator("text=Run it at every session start here").waitFor();
      must("start off: the last trigger gone, the hook and the record's line are gone too",
        fs.readFileSync(path.join(ws, ".claude", "settings.json"), "utf-8").indexOf("chainGHM") === -1 &&
        fs.readFileSync(path.join(ws, "config", "stack.txt"), "utf-8").indexOf("chain.start") === -1);

      // as a sentence, and on every workspace
      await card("Friday check").locator("text=Copy as a sentence").click();
      must("a button is copied as the sentence that makes it", (await page.evaluate(function () { return navigator.clipboard.readText(); })) === "Friday check: check health, then what did I spend");
      ghm("new", "seed", other, "--purpose", "a second workspace");
      await page.reload();
      await page.waitForSelector(".button-card");
      await page.selectOption("#button-ws", "*");
      await page.waitForFunction(function () { return /Every workspace/.test(document.querySelector("#button-ws").selectedOptions[0].textContent) && document.querySelector(".last-run") === null; });
      await card("Friday check").locator(".btn.big").click();
      await card("Friday check").locator(".per-workspace").nth(1).waitFor({ timeout: 240000 });
      must("every workspace: one result per workspace, each under its folder", (await card("Friday check").locator(".per-workspace .path").allInnerTexts()).join("|") === [ws, other].map(function (p) { return p.split(path.sep).join("/"); }).join("|"));
      must("every workspace: no start switch is offered", (await page.locator("text=Run it at every session start here").count()) === 0);
      await page.selectOption("#button-ws", ws.split(path.sep).join("/"));
      await page.waitForSelector(".last-run");

      // the Workspaces page runs the Morning check from a workspace's card
      await page.goto(link.split("?")[0] + "#workspaces");
      await page.locator("article.card").first().locator("text=Morning check").click();
      await page.locator("article.card").first().locator(".result .steps li").nth(2).waitFor({ timeout: 240000 });
      passed += 1;
      // what the clinic found, which `ghm api status` counts for each workspace, is on its card
      await page.route("**/api/status**", function (route) {
        const one = { path: ws.split(path.sep).join("/"), name: "ws", exists: true, alive: true, faults: [], missing: {}, stacks: ["lean"], clinic_findings: 2 };
        return route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify({ workspaces: [one] }) });
      });
      await page.goto(link.split("?")[0] + "#usage");
      await page.goto(link.split("?")[0] + "#workspaces");
      await page.locator("article.card").first().locator(".clinic").waitFor({ timeout: 60000 });
      must("a card says how many things the clinic found", /2 things/.test(await page.locator("article.card").first().locator(".clinic").innerText()));
      await page.locator("article.card").first().locator("text=Show them").click();
      await page.locator("article.card").first().locator(".out .result").waitFor({ timeout: 180000 });
      must("and shows them on one click", /CLINIC/.test(await page.locator("article.card").first().locator(".out .output").innerText()));
      await page.unroute("**/api/status**");
      await page.goto(link.split("?")[0] + "#buttons");
      await page.waitForSelector("#command");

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

    // desktop mode: the app's bridge (window.__TAURI__) stood in for. The real app puts no limit on ghm_run, so the
    // stand-in has none either: what stops `uninstall` here is the page.
    const desk = await browser.newContext({ viewport: { width: 1280, height: 900 }, serviceWorkers: "block" });
    const app = await desk.newPage();
    const token = new URL(link).searchParams.get("token");
    await app.addInitScript(function (key) {
      window.invoked = [];
      window.__TAURI__ = { core: { invoke: async function (command, payload) {
        window.invoked.push([command, payload && payload.args]);
        if (command === "ghm_api") {
          const qs = (payload.args || []).map(function (a) { return "arg=" + encodeURIComponent(a); }).join("&");
          return (await fetch("api/" + payload.name + "?" + qs, { headers: { "X-GHM-Token": key } })).json();
        }
        if (command === "ghm_run") {
          if (payload.args[0] === "uninstall") return { code: 0, output: "UNINSTALLED" };
          return (await fetch("api/run", { method: "POST", headers: { "X-GHM-Token": key, "Content-Type": "application/json" }, body: JSON.stringify({ args: payload.args }) })).json();
        }
        return null;
      } } };
    }, token);
    app.on("pageerror", function (e) { errors.push("desktop: " + e.message); });
    await app.goto(link.split("?")[0] + "#buttons");
    await app.waitForSelector(".button-card");
    must("desktop mode: the page says Desktop and draws the buttons through the bridge", /desktop/i.test(await app.locator("#mode").innerText()) && (await app.locator(".button-card").count()) >= 4);
    await app.locator('section[aria-label="Friday check"] .btn.big').click();
    await app.locator('section[aria-label="Friday check"] .result .steps li').nth(1).waitFor({ timeout: 180000 });
    must("desktop mode: a button runs through ghm_run", await app.evaluate(function () { return window.invoked.some(function (c) { return c[0] === "ghm_run" && c[1][0] === "chain" && c[1][1] === "run"; }); }));
    await app.check("#advanced");
    await app.waitForSelector("#command");
    await app.fill("#command", "uninstall {ws} --yes");
    await app.locator("#command-title ~ button").click();
    must("desktop mode: the command box refuses uninstall itself", /This box runs only/.test(await app.locator("#command-title ~ .out .notice.bad").innerText()));
    must("desktop mode: ... and the bridge was never asked", await app.evaluate(function () { return !window.invoked.some(function (c) { return c[0] === "ghm_run" && c[1][0] === "uninstall"; }); }));
    must("desktop mode: no page error: " + errors.join(" | "), errors.length === 0);
    await desk.close();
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
