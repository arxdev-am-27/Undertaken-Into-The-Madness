import { expect, test } from '@playwright/test';
import type { Page } from '@playwright/test';
import { boot, goTo, nextFrames, pick, place, goOn } from './helpers';

const hearse = (page: Page) => page.evaluate(() => window.__undertaken!.hearse());
const parked = (page: Page) => page.evaluate(() => window.__undertaken!.parkedHearse());
const campaign = (page: Page) => page.evaluate(() => window.__undertaken!.campaign());
const atReins = (page: Page, location: string) => page.waitForFunction((id) => window.__undertaken!.state() === id && window.__undertaken!.hearse() !== null, location, { timeout: 60_000 });

test('out of the garage into the same street, down from the box, back up, and home', async ({ page }) => {
  test.setTimeout(180_000);
  const errors = await boot(page, 'kovar_house');
  await goTo(page, 2, -15, 1, -15);
  await expect(page.locator('.prompt')).toContainText('Get in the hearse');
  await page.keyboard.press('KeyE');
  await pick(page, 'Get in the hearse');
  // The Old Quarter itself, not a separate map for driving.
  await atReins(page, 'old_quarter');
  const start = (await hearse(page))!;
  expect(start.speed).toBe(0);

  await page.keyboard.down('KeyW');
  await expect.poll(async () => (await hearse(page))!.speed, { timeout: 20_000 }).toBeGreaterThan(3);
  await page.keyboard.up('KeyW');
  const moved = (await hearse(page))!;
  expect(Math.hypot(moved.x - start.x, moved.z - start.z)).toBeGreaterThan(1);
  expect(moved.charge).toBeLessThan(1);
  await expect(page.locator('.drive-status')).toContainText('Charge');

  // Stopped anywhere, Anselm can climb down; the hearse stays in the street.
  await page.keyboard.down('Space');
  await expect.poll(async () => Math.abs((await hearse(page))!.speed), { timeout: 20_000 }).toBeLessThan(0.3);
  await page.keyboard.up('Space');
  await expect(page.locator('.prompt')).toContainText('Get down', { timeout: 15_000 });
  await page.keyboard.press('KeyE');
  await pick(page, 'Get down');
  await expect.poll(() => hearse(page)).toBeNull();
  const left = (await parked(page))!;
  expect(left).not.toBeNull();
  expect((await campaign(page)).hearse).toMatchObject({ at: 'street', spot: { location: 'old_quarter' } });
  await expect(page.locator('body')).not.toHaveClass(/driving/);

  // And back up from beside it.
  const side = { x: left.x + Math.cos(left.heading) * 2.4, z: left.z - Math.sin(left.heading) * 2.4 };
  await goTo(page, side.x, side.z, left.x, left.z);
  await expect(page.locator('.prompt')).toContainText('Take the reins', { timeout: 15_000 });
  await page.keyboard.press('KeyE');
  await pick(page, 'Take the reins');
  await atReins(page, 'old_quarter');

  // Home: back into the garage beside the shop.
  await page.evaluate(() => window.__undertaken!.placeHearse(-1.9, 9, Math.PI));
  await expect(page.locator('.prompt')).toContainText('Back into the garage', { timeout: 15_000 });
  await page.keyboard.press('KeyE');
  await pick(page, 'Back into the garage');
  await page.waitForFunction(() => window.__undertaken!.state() === 'kovar_house', undefined, { timeout: 60_000 });
  expect((await campaign(page)).hearse.at).toBe('home');
  expect(errors).toEqual([]);
});

test('through the zones to the Docks at the reins, asked at each fog, and back on foot', async ({ page }) => {
  test.setTimeout(240_000);
  const errors = await boot(page, 'kovar_house');
  await page.evaluate(() => {
    window.__undertaken!.campaign().missions.fresh_material = 'done';
  });
  await page.evaluate(() => window.__undertaken!.travel('old_quarter', 'garage_drive'));
  await atReins(page, 'old_quarter');
  // Up Wharf Lane past Kovar's corner into the fog: asked, and on to Blackwater Hill with the hearse.
  await page.evaluate(() => window.__undertaken!.placeHearse(-60, -13.4, -Math.PI / 2));
  await page.keyboard.down('KeyW');
  await goOn(page, 'blackwater_hill');
  await page.keyboard.up('KeyW');
  await atReins(page, 'blackwater_hill');
  // Down Harbour Road to the water.
  await page.evaluate(() => window.__undertaken!.placeHearse(62, 29, Math.PI / 2));
  await page.keyboard.down('KeyW');
  await goOn(page, 'docks');
  await page.keyboard.up('KeyW');
  await atReins(page, 'docks');
  expect((await campaign(page)).hearse.spot?.location).toBe('docks');

  // On the quay: stop, climb down, and walk back up the lane without it.
  await page.keyboard.down('Space');
  await expect.poll(async () => Math.abs((await hearse(page))!.speed), { timeout: 20_000 }).toBeLessThan(0.3);
  await page.keyboard.up('Space');
  await page.keyboard.press('KeyE');
  await pick(page, 'Get down');
  await expect.poll(() => hearse(page)).toBeNull();
  const quay = (await parked(page))!;
  await place(page, quay.x + 3.2, 0.3, 56, 0, 0.1);
  await page.keyboard.down('KeyW');
  await goOn(page, 'blackwater_hill');
  await page.keyboard.up('KeyW');
  // On foot on Blackwater Hill; the hearse is still on the quay.
  expect(await hearse(page)).toBeNull();
  expect((await campaign(page)).hearse.spot?.location).toBe('docks');
  await nextFrames(page, 2);
  expect(errors).toEqual([]);
});

test('Harbour Road stays shut until there is business at the quays, and turning back from the fog stays put', async ({ page }) => {
  test.setTimeout(120_000);
  const errors = await boot(page, 'blackwater_hill');
  await page.evaluate(() => {
    window.__undertaken!.campaign().missions.fresh_material = 'active';
  });
  await place(page, 60, 0.3, 33, Math.PI / 2, 0.1);
  await page.keyboard.down('KeyW');
  await expect(page.locator('.banner')).toContainText('Harbour Road', { timeout: 20_000 });
  await page.keyboard.up('KeyW');
  expect(await page.evaluate(() => window.__undertaken!.state())).toBe('blackwater_hill');
  // The avenue's south end asks; turning back keeps him on the Hill, stepped back from the fog.
  await place(page, -5.9, 0.3, 58, 0, 0.1);
  await page.keyboard.down('KeyW');
  const never = page.locator('.dialogue-choices button', { hasText: 'Never mind' });
  await expect(never).toBeVisible({ timeout: 20_000 });
  await page.keyboard.up('KeyW');
  await never.click();
  await nextFrames(page, 4);
  expect(await page.evaluate(() => window.__undertaken!.state())).toBe('blackwater_hill');
  expect((await page.evaluate(() => window.__undertaken!.player())).z).toBeLessThan(62);
  expect(errors).toEqual([]);
});

test('leaving a churchyard with the bell ringing brings a rider after the hearse', async ({ page }) => {
  test.setTimeout(150_000);
  const errors = await boot(page, 'kovar_house');
  await page.evaluate(() => {
    const state = window.__undertaken!.campaign();
    state.hearse.cargo = true;
    state.hearse.at = 'st_ambrose';
    state.flags.push('alarm_raised');
  });
  await page.evaluate(() => window.__undertaken!.travel('old_quarter', 'ambrose_drive'));
  await atReins(page, 'old_quarter');
  await expect(page.locator('.banner')).toContainText('A whistle behind you', { timeout: 15_000 });
  expect((await hearse(page))!.chased).toBe(true);
  // Sit still and the rider arrives.
  await expect(page.locator('.game-over')).toBeVisible({ timeout: 40_000 });
  await expect(page.locator('.game-over')).toContainText('Taken');
  await nextFrames(page, 2);
  expect(errors).toEqual([]);
});
