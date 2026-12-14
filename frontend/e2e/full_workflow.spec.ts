import { expect, test } from "@playwright/test";

test("complete FraudLens AI end-to-end user journey", async ({ page }) => {
  const uniqueEmail = `e2e_${Date.now()}@example.com`;
  const password = "SecurePass123";

  // 1. Register test user
  await page.goto("/register");
  await page.getByLabel(/Full Name/i).fill("E2E Tester");
  await page.getByLabel(/^Email$/i).fill(uniqueEmail);
  await page.getByLabel(/^Password$/i).fill(password);
  await page.getByLabel(/Confirm Password/i).fill(password);
  await page.getByRole("button", { name: /Create Account/i }).click();

  await expect(page).toHaveURL(/\/dashboard/);

  // 2. Log out and log back in
  await page.getByRole("button", { name: /Sign Out/i }).click();
  await expect(page).toHaveURL(/\/login/);

  await page.getByLabel(/^Email$/i).fill(uniqueEmail);
  await page.getByLabel(/^Password$/i).fill(password);
  await page.getByRole("button", { name: /Sign In/i }).click();
  await expect(page).toHaveURL(/\/dashboard/);

  // 3. Submit a sample suspicious message with Save Scan History checked
  await page.goto("/scanner");
  await page.getByRole("button", { name: /Sample Scam/i }).click();
  await page.getByLabel(/Save scan to my history/i).check();
  await page.getByRole("button", { name: /Run FraudLens Analysis/i }).click();

  // 4-5. Receive real local analysis & view result
  await expect(page).toHaveURL(/\/scans\/[0-9a-f-]+/);
  await expect(page.getByText(/Analysis Report/i)).toBeVisible();
  await expect(page.getByText(/High Risk/i)).toBeVisible();

  // 6-8. Download PDF report
  const downloadPromise = page.waitForEvent("download");
  await page.getByRole("button", { name: /Download PDF Report/i }).click();
  const download = await downloadPromise;
  expect(download.suggestedFilename()).toContain(".pdf");

  // 9. Open scan history and delete the scan
  await page.goto("/history");
  await expect(page.getByText(/Saved Scans \(1\)/i)).toBeVisible();
  await page.getByRole("button", { name: /Delete scan/i }).click();
  await expect(page.getByText(/Saved Scans \(0\)/i)).toBeVisible();

  // 10. Log out
  await page.getByRole("button", { name: /Sign Out/i }).click();
  await expect(page).toHaveURL(/\/login/);
});
