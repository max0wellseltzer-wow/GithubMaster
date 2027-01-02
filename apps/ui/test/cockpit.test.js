// The Cockpit page in a real browser against the real `ghm serve`, at desktop and phone width.
//   node apps/ui/test/cockpit.test.js        (from the GithubMaster folder; needs Playwright with Chromium, git and python)
// It makes a throwaway repo with a history, where code.py and map.md always change together, and then changes only code.py.
"use strict";
const { chromium } = require("playwright");
const { spawn, execFileSync } = require("child_process");
const fs = require("fs");
const os = require("os");
const path = require("path");

const GHM = path.resolve(__dirname, "..", "..", "..", "loadout", "ghmGHM.py");
const tmp = fs.mkdtempSync(path.join(os.tmpdir(), "ghm-cockpit-"));
const ws = path.join(tmp, "ws");
const env = Object.assign({}, process.env, { GHM_DATA: path.join(tmp, "data"), GHM_HOME: "" });
const python = process.env.PYTHON || "python";
let passed = 0;

function must(what, ok) {
  if (!ok) throw new Error("NOT: " + what);
  passed += 1;
}

function git() {
  execFileSync("git", ["-C", ws, "-c", "user.name=t", "-c", "user.email=t@t", "-c", "core.hooksPath=" + path.join(tmp, "none")].concat(Array.from(arguments)), { stdio: "ignore" });
}

async function main() {
  fs.mkdirSync(ws);
  git("init", "-q", "-b", "master");
  for (let n = 0; n < 12; n += 1) {
    (n % 3 ? ["code.py", "map.md"] : ["lone.py"]).forEach(function (f) { fs.writeFileSync(path.join(ws, f), "v" + n + "\n"); });
    git("add", "-A");
    git("commit", "-q", "-m", n === 11 ? "the last <b>word</b>" : "work " + n);
  }
  fs.writeFileSync(path.join(ws, "code.py"), '"""Counts the price of apples in a basket."""\n');
  execFileSync(python, ["-B", GHM, "track", ws], { env: env });
  const server = spawn(python, ["-B", GHM, "serve", "--port", "8794"], { env: env });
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
    for (const width of [1280, 390]) {
      const context = await browser.newContext({ viewport: { width: width, height: 850 }, serviceWorkers: "block", permissions: ["clipboard-read", "clipboard-write"] });
      const page = await context.newPage();
      page.on("console", function (m) { if (m.type() === "error") errors.push(m.text()); });
      page.on("pageerror", function (e) { errors.push(e.message); });
      await page.goto(link);
      await page.waitForSelector(".dials");
      const text = await page.locator("main").innerText();
      must(width + "px: it is the first page, and no stray text", /^Cockpit/.test(text) && !/\bnull\b|undefined|NaN/.test(text));
      must(width + "px: no sideways scrolling", !(await page.evaluate(function () { return document.documentElement.scrollWidth > window.innerWidth; })));
      const watch = await page.locator('section[aria-label="Watch out"]').innerText();
      must(width + "px: the forgotten file is named", /map\.md/.test(watch));
      must(width + "px: with too little history the guess says it is untested", /untested/.test(watch));
      must(width + "px: the rest is folded away", (await page.locator("details[open]").count()) === 0);
      must(width + "px: a commit's subject is text, not HTML", /<b>word<\/b>/.test(await page.locator(".sky-caption").innerText()));
      must(width + "px: the sky has stars in it", await page.evaluate(function () {
        const c = document.querySelector(".sky"), data = c.getContext("2d").getImageData(0, 0, c.width, c.height).data;
        for (let i = 0; i < data.length; i += 4) if (data[i] === 0xe7 && data[i + 1] === 0x66) return true;      // yours, in orange
        return false;
      }));
      if (width < 600) { await context.close(); continue; }

      await page.getByText("The same as a table").click();
      await page.locator("table.data .btn", { hasText: "map.md" }).click();
      await page.waitForFunction(function () { return /changes with:/.test(document.querySelector("pre.output").textContent); });
      must("a file can be asked about without a mouse on the map", /100%\s+code\.py/.test(await page.locator("pre.output").innerText()));

      // find a star by sweeping the map, as a hand would, and click it
      const sky = page.locator(".sky");
      await sky.scrollIntoViewIfNeeded();
      const box = await sky.boundingBox();
      let found = false;
      for (let y = 12; y < box.height && !found; y += 14) {
        for (let x = 12; x < box.width && !found; x += 20) {
          await sky.dispatchEvent("pointermove", { clientX: box.x + x, clientY: box.y + y });
          if (await page.locator(".sky-tip").isVisible()) {
            await sky.dispatchEvent("click", { clientX: box.x + x, clientY: box.y + y });
            found = true;
          }
        }
      }
      must("a star says its name", found && /commits, mended/.test(await page.locator(".sky-tip").innerText()));
      await page.waitForFunction(function () { return /\d+ commits, mended/.test(document.querySelector("pre.output").textContent); });
      must("... and a click asks about it", true);

      await page.fill("#cockpit-wish", "apples price");
      await page.getByRole("button", { name: "Plan the flight" }).click();
      await page.waitForSelector(".waypoints li");
      must("plain words become waypoints, and a guess is called one", /code\.py/.test(await page.locator(".waypoints").innerText()) && /not sure/.test(await page.locator('section[aria-label="Flight plan"]').innerText()));

      await page.getByText("For the curious").click();
      const lens = page.locator(".cockpit-lens dt"), first = await lens.innerText();
      await page.getByRole("button", { name: "Another question" }).click();
      must("another lens is dealt", (await lens.innerText()) !== first);
      await page.getByRole("button", { name: "Copy the briefing for a Claude" }).click();
      must("the briefing is the text a terminal prints", /^COCKPIT ws[\s\S]*NEXT: /.test(await page.evaluate(function () { return navigator.clipboard.readText(); })));
      await page.getByRole("button", { name: "Replay history" }).click();
      await page.waitForFunction(function () { return document.querySelector(".sky-time .btn").textContent === "Replay history"; });
      must("the replay ends at the newest commit", await page.evaluate(function () { const s = document.querySelector(".sky-time input"); return s.value === s.max; }));
      await context.close();
    }
    must("no page error: " + errors.join(" | "), errors.length === 0);
  } finally {
    await browser.close();
    server.kill();
    fs.rmSync(tmp, { recursive: true, force: true });
  }
}

main().then(function () { console.log("COCKPIT PAGE OK (" + passed + " checks)"); }, function (error) {
  console.error("COCKPIT PAGE FAILED\n" + error.message);
  process.exit(1);
});
