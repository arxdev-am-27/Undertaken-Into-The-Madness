import { expect, test } from '@playwright/test';
import { boot, nextFrames } from './helpers';

const quality = (page: import('@playwright/test').Page) => page.evaluate(() => window.__undertaken!.quality());

test('every preset renders inside its line limit and the player can switch between them', async ({ page }) => {
  const errors = await boot(page, 'old_quarter');
  expect(await quality(page)).toEqual({ name: 'low', lines: 432 });
  await page.evaluate(() => window.__undertaken!.cycleQuality());
  await nextFrames(page, 3);
  expect(await quality(page)).toEqual({ name: 'medium', lines: 612 });
  await page.evaluate(() => window.__undertaken!.cycleQuality());
  await nextFrames(page, 3);
  expect(await quality(page)).toEqual({ name: 'high', lines: 720 });
  expect(errors).toEqual([]);
});

test('a chosen preset is remembered across launches', async ({ page }) => {
  await boot(page, 'old_quarter');
  await page.evaluate(() => window.__undertaken!.cycleQuality());
  await page.goto('/?test&location=old_quarter');
  await page.waitForFunction(() => window.__undertaken?.state() !== undefined, undefined, { timeout: 60_000 });
  expect((await quality(page)).name).toBe('medium');
});

test('the debug panel shows the preset, and tapping it changes the preset', async ({ page }) => {
  await boot(page, 'old_quarter');
  await page.keyboard.press('Backquote');
  await expect(page.locator('.debug')).toContainText('low preset', { timeout: 15_000 });
  await page.locator('.debug').click({ position: { x: 150, y: 30 } });
  await expect(page.locator('.debug')).toContainText('medium preset', { timeout: 15_000 });
});
