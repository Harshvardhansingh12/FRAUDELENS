import path from "node:path";
import { fileURLToPath } from "node:url";
import { expect, test } from "@playwright/test";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const SCREENSHOT_DIR = path.resolve(__dirname, "../../docs/screenshots");

test("capture live screenshots of FraudLens AI across desktop and mobile", async ({ page }) => {
  await page.setViewportSize({ width: 1440, height: 900 });

  // 1. Landing Page
  await page.goto("/");
  await expect(page.getByText(/Think Before You Click/i)).toBeVisible();
  await page.waitForTimeout(400);
  await page.screenshot({ path: path.join(SCREENSHOT_DIR, "01-landing.png") });

  // Register a demo session to populate real DB analytics
  const email = `showcase_${Date.now()}@example.com`;
  await page.goto("/register");
  await page.getByLabel(/Full Name/i).fill("Aarav Mehta");
  await page.getByLabel(/^Email$/i).fill(email);
  await page.getByLabel(/^Password$/i).fill("SecurePass123");
  await page.getByLabel(/Confirm Password/i).fill("SecurePass123");
  await page.getByRole("button", { name: /Create Account/i }).click();
  await expect(page).toHaveURL(/\/dashboard/);

  // 2. Scanner Page
  await page.goto("/scanner");
  await page.getByRole("button", { name: /Sample Scam/i }).click();
  await page.getByLabel(/Save scan to my history/i).check();
  await page.screenshot({ path: path.join(SCREENSHOT_DIR, "03-scanner.png") });

  // 3. Analysis Result Page
  await page.getByRole("button", { name: /Run FraudLens Analysis/i }).click();
  await expect(page).toHaveURL(/\/scans\/[0-9a-f-]+/);
  await expect(page.getByText(/Analysis Report/i)).toBeVisible();
  await page.waitForTimeout(500);
  await page.screenshot({ path: path.join(SCREENSHOT_DIR, "04-analysis-result.png"), fullPage: true });

  // 4. Dashboard with Real DB Data
  await page.goto("/dashboard");
  await expect(page.getByText(/Security Overview/i)).toBeVisible();
  await page.waitForTimeout(500);
  await page.screenshot({ path: path.join(SCREENSHOT_DIR, "02-dashboard.png") });

  // 5. Mobile Responsive View (Awareness Center)
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto("/awareness");
  await expect(page.getByText(/Cybersecurity Awareness Center/i)).toBeVisible();
  await page.waitForTimeout(300);
  await page.screenshot({ path: path.join(SCREENSHOT_DIR, "05-awareness-mobile.png") });
});
