import { chromium } from "playwright";
import { mkdir } from "node:fs/promises";
import path from "node:path";
import { fileURLToPath } from "node:url";

const BASE = process.env.HIRELOOP_SCREENSHOT_BASE ?? "http://127.0.0.1:3010";
const OUT = path.join(path.dirname(fileURLToPath(import.meta.url)), "..", "docs", "screenshots");

async function shot(page, name, { fullPage = false, waitMs = 800 } = {}) {
  await page.waitForTimeout(waitMs);
  await page.screenshot({
    path: path.join(OUT, `${name}.png`),
    fullPage,
  });
  console.log(`saved ${name}.png`);
}

async function login(page) {
  await page.goto(`${BASE}/login`, { waitUntil: "networkidle" });
  await page.getByRole("button", { name: /demo account/i }).click();
  await page.getByRole("button", { name: /^sign in$/i }).click();
  await page.waitForURL("**/pipeline**", { timeout: 15000 });
}

async function main() {
  await mkdir(OUT, { recursive: true });
  const browser = await chromium.launch();
  const context = await browser.newContext({
    viewport: { width: 1440, height: 900 },
    deviceScaleFactor: 2,
  });
  const page = await context.newPage();

  await page.goto(BASE, { waitUntil: "networkidle" });
  await shot(page, "landing-hero", { fullPage: false });

  await page.evaluate(() => window.scrollTo(0, 900));
  await shot(page, "landing-features", { fullPage: false });

  await login(page);
  await shot(page, "pipeline", { fullPage: false });

  await page.goto(`${BASE}/jobs`, { waitUntil: "networkidle" });
  await shot(page, "jobs", { fullPage: false });

  const jobLink = page.locator('a[href^="/jobs/"]').first();
  if (await jobLink.count()) {
    await jobLink.click();
    await page.waitForLoadState("networkidle");
    await shot(page, "job-detail", { fullPage: false });
  }

  await browser.close();
}

main().catch((err) => {
  console.error(err);
  process.exit(1);
});
