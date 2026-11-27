import { expect, test } from '@playwright/test';
import { boot, nextFrames, place, player } from './helpers';

const clip = (page: import('@playwright/test').Page) => page.evaluate(() => window.__undertaken!.clip());

test('Anselm idles, walks, runs and dodges with his real clips', async ({ page }) => {
  const errors = await boot(page, 'old_quarter');
  await place(page, 0, 0, 20, Math.PI);
  await expect.poll(() => clip(page), { timeout: 15_000 }).toBe('idle');

  await page.keyboard.down('KeyW');
  await expect.poll(() => clip(page), { timeout: 15_000 }).toBe('walk');
  await page.keyboard.down('ShiftLeft');
  await expect.poll(() => clip(page), { timeout: 15_000 }).toBe('run');
  await page.keyboard.up('ShiftLeft');
  await page.keyboard.up('KeyW');
  await expect.poll(() => clip(page), { timeout: 15_000 }).toBe('idle');

  await page.keyboard.down('KeyW');
  await expect.poll(() => clip(page), { timeout: 15_000 }).toBe('walk');
  await page.keyboard.press('Space');
  await expect.poll(() => clip(page), { timeout: 15_000 }).toBe('dodge_forward');
  await page.keyboard.up('KeyW');
  await expect.poll(() => clip(page), { timeout: 15_000 }).toBe('idle');

  expect(errors).toEqual([]);
});

test('a dodge with no direction steps straight back, and a wall stops it', async ({ page }) => {
  const errors = await boot(page, 'old_quarter');
  await place(page, 0, 0, 20, Math.PI);
  const start = await player(page);
  await page.keyboard.press('Space');
  await expect.poll(() => clip(page), { timeout: 15_000 }).toBe('dodge_back');
  await expect.poll(() => page.evaluate(() => window.__undertaken!.dodge()), { timeout: 15_000 }).toBeNull();
  await nextFrames(page, 3);
  const end = await player(page);
  expect(end.z).toBeGreaterThan(start.z + 1);
  expect(Math.abs(end.x - start.x)).toBeLessThan(0.4);

  // Facing the Chronicle's railings and front, a dodge forward can't pass through them.
  await place(page, -4.0, 0, -22, -Math.PI / 2);
  await page.keyboard.down('KeyW');
  await page.keyboard.press('Space');
  await page.waitForTimeout(600);
  await page.keyboard.up('KeyW');
  expect((await player(page)).x).toBeGreaterThan(-5.4);
  expect(errors).toEqual([]);
});
