import assert from "node:assert/strict";
import { spawn } from "node:child_process";
import { existsSync } from "node:fs";
import { createInterface } from "node:readline";
import { after, before, test } from "node:test";
import { chromium } from "playwright";

let server, browser, url;

before(async () => {
  const python = process.env.PYTHON || (existsSync(".venv/bin/python") ? ".venv/bin/python" : "python3");
  server = spawn(python, ["-u", "-c", [
    "from werkzeug.serving import make_server",
    "from unittest.mock import patch",
    "from server import create_app",
    "with patch('game.random.choice', return_value='tree'):",
    "    server = make_server('127.0.0.1', 0, create_app())",
    "    print(server.server_port)",
    "    server.serve_forever()",
  ].join("\n")], {stdio: ["ignore", "pipe", "inherit"]});
  const lines = createInterface({input: server.stdout});
  for await (const port of lines) {
    url = "http://127.0.0.1:" + Number(port);
    break;
  }
  assert.ok(url, "Flask should start on a local port");
  browser = await chromium.launch({channel: process.env.BROWSER_CHANNEL || "chrome"});
});

after(async () => {
  server?.kill();
  await browser?.close();
});

async function openPage(t, options) {
  const page = await browser.newPage(options);
  t.after(() => page.close());
  await page.goto(url);
  return page;
}

async function start(page) {
  const response = page.waitForResponse(r => r.url().endsWith("/api/games"));
  await page.locator("#new-game").click();
  assert.equal((await response).status(), 201);
  await page.waitForFunction(() => !document.querySelector("#new-game").disabled && document.querySelector("#remaining").textContent === "6");
}

async function guess(page, action) {
  const response = page.waitForResponse(r => r.url().endsWith("/guess"));
  await action();
  assert.equal((await response).status(), 200);
  await page.waitForFunction(() => !document.querySelector("#new-game").disabled);
}

test("desktop win, shortcuts, used letters and difficulty restart", async t => {
  const page = await openPage(t, {viewport: {width: 1280, height: 800}});
  assert.equal(await page.locator("#difficulty").inputValue(), "Easy");
  await start(page);
  const guesses = [];
  page.on("request", r => { if (r.url().endsWith("/guess")) guesses.push(r); });
  await page.keyboard.press("Meta+r");
  await page.keyboard.press("Control+b");
  await guess(page, () => page.getByRole("button", {name: "E", exact: true}).click());
  assert.equal(await page.locator("#pattern").innerText(), "_ _ e e");
  assert.ok(await page.locator('button[value="e"]').isDisabled());
  await page.keyboard.press("E");
  await guess(page, () => page.keyboard.press("t"));
  await guess(page, () => page.keyboard.press("r"));
  assert.match(await page.locator("#status").innerText(), /You won! The word was tree/);
  assert.equal(guesses.length, 3);
  assert.equal(await page.locator("#letters button:disabled").count(), 26);
  await page.locator("#difficulty").selectOption("Hard");
  await start(page);
  assert.match(await page.locator("#status").innerText(), /hard game/);
  assert.equal(await page.locator("#guessed").innerText(), "—");
  assert.equal(await page.locator("#letters button:enabled").count(), 26);
});

function visibleParts(page) {
  return page.locator("[data-part]").evaluateAll(parts =>
    parts.filter(part => getComputedStyle(part).display !== "none").length);
}

test("phone-sized touch play draws all six parts and resets on restart", async t => {
  const page = await openPage(t, {viewport: {width: 360, height: 740}, isMobile: true, hasTouch: true});
  await start(page);
  let misses = 0;
  for (const letter of "abcdgf") {
    await guess(page, () => page.locator('button[value="' + letter + '"]').tap());
    misses++;
    assert.equal(await visibleParts(page), misses);
    assert.equal(await page.locator("#remaining").innerText(), String(6 - misses));
  }
  assert.equal(await page.locator("#incorrect").innerText(), "a, b, c, d, g, f");
  assert.match(await page.locator("#status").innerText(), /Out of guesses. The word was tree/);
  assert.equal(await page.locator("#letters button:disabled").count(), 26);
  assert.ok(await page.evaluate(() => document.documentElement.scrollWidth <= 360));
  await start(page);
  assert.equal(await visibleParts(page), 0);
});

test("pending request blocks extra input and failures allow recovery", async t => {
  const page = await openPage(t);
  await start(page);
  let calls = 0;
  let release;
  const gate = new Promise(resolve => { release = resolve; });
  await page.route("**/guess", async route => {
    calls++;
    await gate;
    await route.continue();
  });
  await page.keyboard.press("a");
  await page.waitForFunction(() => document.querySelector("#new-game").disabled);
  assert.equal(await page.locator("#letters button:disabled").count(), 26);
  await page.keyboard.press("b");
  release();
  await page.waitForFunction(() => document.querySelector("#guessed").textContent === "a");
  assert.equal(calls, 1);
  await page.unroute("**/guess");

  await page.route("**/guess", route => route.abort());
  await page.keyboard.press("b");
  await page.waitForFunction(() => document.querySelector("#error").textContent.includes("Connection failed"));
  await page.waitForFunction(() => !document.querySelector("#new-game").disabled);
  await page.unroute("**/guess");
  await page.route("**/guess", route => route.continue({url: url + "/api/games/missing/guess"}));
  await page.keyboard.press("b");
  await page.waitForFunction(() => document.querySelector("#error").textContent.includes("no longer exists"));
  assert.equal(await page.locator("#letters button:disabled").count(), 26);
  await start(page);
  assert.equal(await page.locator("#error").innerText(), "");
});
