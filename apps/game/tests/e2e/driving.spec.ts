import { expect, test } from '@playwright/test';
import type { Page } from '@playwright/test';
import { boot, goTo, nextFrames } from './helpers';

const hearse = (page: Page) => page.evaluate(() => window.__undertaken!.hearse());
const onRoad = (page: Page) => page.waitForFunction(() => window.__undertaken!.state() === 'city_roads' && window.__undertaken!.hearse() !== null, undefined, { timeout: 60_000 });

test('take the hearse out, drive it, and get down at a stop', async ({ page }) => {
  test.setTimeout(150_000);
  const errors = await boot(page, 'kovar_house');
  await goTo(page, 2, -15, 1, -15);
  await expect(page.locator('.prompt')).toContainText('Get in the hearse');
  await page.keyboard.press('KeyE');
  await onRoad(page);
  const start = (await hearse(page))!;
  expect(start.speed).toBe(0);

  await page.keyboard.down('KeyW');
  await expect.poll(async () => (await hearse(page))!.speed, { timeout: 20_000 }).toBeGreaterThan(4);
  await page.keyboard.up('KeyW');
  const moved = (await hearse(page))!;
  expect(Math.hypot(moved.x - start.x, moved.z - start.z)).toBeGreaterThan(1);
  expect(moved.charge).toBeLessThan(1);
  await expect(page.locator('.drive-status')).toContainText('charge');

  // Stop at the churchyard after dark.
  await page.evaluate(() => {
    window.__undertaken!.campaign().calendar.phase = 'night';
    window.__undertaken!.placeHearse(0, -50, Math.PI / 2);
  });
  await expect(page.locator('.prompt')).toContainText('St. Ambrose', { timeout: 15_000 });
  await page.keyboard.press('KeyE');
  await page.waitForFunction(() => window.__undertaken!.state() === 'st_ambrose' && window.__undertaken!.fight() !== null, undefined, { timeout: 60_000 });
  const campaign = await page.evaluate(() => window.__undertaken!.campaign());
  expect(campaign.hearse.at).toBe('st_ambrose');
  expect(errors).toEqual([]);
});

test('hidden cargo passes the check, and cargo in plain sight brings the pursuit', async ({ page }) => {
  test.setTimeout(150_000);
  const errors = await boot(page, 'city_roads');
  await page.evaluate(() => {
    const state = window.__undertaken!.campaign();
    state.hearse.cargo = true;
    state.suspicion.old_quarter = 35;
  });
  await page.evaluate(() => window.__undertaken!.travel('city_roads'));
  await onRoad(page);
  const spur = await page.evaluate(() => window.__undertaken!.roadblock());
  expect(spur).not.toBeNull();
  await page.keyboard.press('KeyH');
  await expect(page.locator('.banner')).toContainText('False floor shut', { timeout: 20_000 });
  await page.evaluate((z) => window.__undertaken!.placeHearse(-96, z, -Math.PI / 2), spur === 'north' ? -26 : 26);
  await expect(page.locator('.prompt')).toContainText('Pull up for the constable', { timeout: 15_000 });
  await page.keyboard.press('KeyE');
  await expect(page.locator('.banner')).toContainText('Evening, sir');
  expect((await hearse(page))!.chased).toBe(false);

  await page.evaluate(() => {
    window.__undertaken!.campaign().hearse.hidden = false;
  });
  await page.evaluate(() => window.__undertaken!.travel('city_roads'));
  await onRoad(page);
  await page.evaluate((z) => window.__undertaken!.placeHearse(-96, z, -Math.PI / 2), spur === 'north' ? -26 : 26);
  await expect(page.locator('.prompt')).toContainText('Pull up for the constable', { timeout: 15_000 });
  await page.keyboard.press('KeyE');
  await expect(page.locator('.banner')).toContainText('A whistle behind you');
  expect((await hearse(page))!.chased).toBe(true);

  // Sit still and the rider arrives.
  await expect(page.locator('.game-over')).toBeVisible({ timeout: 30_000 });
  await expect(page.locator('.game-over')).toContainText('Taken');
  await nextFrames(page, 2);
  expect(errors).toEqual([]);
});
