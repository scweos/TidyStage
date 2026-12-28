// Offline regression checks. Only the generated pages and synthetic samples are used.
const assert = require("node:assert/strict");
const { readFile } = require("node:fs/promises");
const path = require("node:path");
const { pathToFileURL } = require("node:url");
const { chromium } = require("playwright");
const { createHash } = require("node:crypto");

const base = pathToFileURL(path.resolve(__dirname, "../docs/index.html")).href;
const launch = process.env.CHROMIUM_PATH
  ? { executablePath: process.env.CHROMIUM_PATH }
  : {};

async function test(browser, width, language) {
  const page = await browser.newPage({
    offline: true,
    viewport: { width, height: width < 500 ? 780 : 820 },
  });
  page.setDefaultTimeout(5000);
  const errors = [];
  page.on("request", (request) => {
    if (/^https?:/.test(request.url())) errors.push("Network request");
  });
  page.on("pageerror", (error) => errors.push(error.message));
  const trial = page.frameLocator("#trialFrame");
  const go = (id) =>
    trial
      .locator('[data-go="' + id + '"]')
      .first()
      .click();
  const fits = async (area, stage) => {
    const overflow = await area
      .locator("html")
      .evaluate((e) => e.scrollWidth - e.clientWidth);
    assert.ok(overflow <= 1, stage + " overflows by " + overflow + "px");
  };
  const download = async (locator) => {
    const [download] = await Promise.all([
      page.waitForEvent("download"),
      locator.click(),
    ]);
    return JSON.parse(await readFile(await download.path(), "utf8"));
  };
  try {
    await page.goto(base + "?lang=" + language);
    await fits(page, "overview");
    assert.equal(
      await page.locator("#repoLink").getAttribute("href"),
      "https://github.com/scweos/TidyStage",
    );
    await page.locator("#tryNow").press("Enter");
    await trial.locator('[data-go="review"]').waitFor();
    assert.equal(await trial.locator("html").getAttribute("lang"), language);
    await fits(trial, "sample");
    await go("keep");
    await go("review");
    const moves = await trial.locator("dialog[open]").innerText();
    assert.ok(moves.includes(".tidystage/held/agenda.txt"));
    await go("apply");
    await go("undo");
    await go("review");
    await go("apply");
    await go("proof");
    const report = await download(trial.locator("#proofFile"));
    assert.equal(report.verified, 8);
    assert.equal(report.checks.length, 8);
    assert.equal(new Set(report.checks.map((x) => x.path)).size, 8);
    for (const row of report.checks) {
      assert.ok(row.ok && row.match);
      assert.match(row.sha256, /^[0-9a-f]{64}$/);
      assert.equal(row.sha256, row.expected);
    }
    await go("close");
    await page.locator("#leaveTrial").click();
    await page.locator("#trace").click();
    await trial.locator('[data-mode="none"][aria-pressed="true"]').waitFor();
    await fits(trial, "Word history");
    assert.equal(await trial.locator("html").getAttribute("lang"), language);
    const route = trial.locator("#route");
    assert.equal(await route.locator("b").count(), 0);
    for (const [mode, ids] of [
      ["A", ["#00", "#01", "#02"]],
      ["B", ["#00", "#02"]],
    ]) {
      await trial.locator('[data-mode="' + mode + '"]').click();
      await route.locator("b").first().waitFor();
      assert.deepEqual(await route.locator("b").allTextContents(), ids);
    }
    await page.locator("#leaveTrial").click();
    await page.locator("#verify").click();
    const record = await download(page.locator("#json"));
    assert.equal(record.matches, 22);
    assert.equal(record.total, 22);
    for (const row of report.checks)
      assert.equal(
        createHash("sha256").update(record.fixtures[row.path]).digest("hex"),
        row.sha256,
      );
    await page.locator("#close").click();
    await page.goto(base + "?lang=" + language + "#history");
    await trial.locator("#route").waitFor();
    await page.locator("#leaveTrial").click();
    await page.goto(base + "?lang=" + language + "#try");
    await trial.locator('[data-go="review"]').waitFor();
    assert.deepEqual(errors, []);
    console.log(
      "PASS",
      width,
      language,
      "8 restored, two histories, 22 checks, deep links, offline",
    );
  } finally {
    await page.close();
  }
}
(async () => {
  const browser = await chromium.launch(launch);
  try {
    for (const width of [1280, 390, 320])
      for (const language of ["en", "zh-TW"])
        await test(browser, width, language);
  } finally {
    await browser.close();
  }
})().catch((error) => {
  console.error(error);
  process.exitCode = 1;
});
