import { expect, test } from '@playwright/test';
import { boot, goTo, nextFrames, place, player, pick } from './helpers';

const job = (page: import('@playwright/test').Page) => page.evaluate(() => window.__undertaken!.job());

test('choosing a notice at the parlor sets the night\'s grave', async ({ page }) => {
  const errors = await boot(page, 'kovar_parlor');
  await place(page, -4.6, 0, -8.2, -Math.PI / 2);
  await expect(page.locator('.prompt')).toContainText('death notices', { timeout: 15_000 });
  await page.keyboard.press('KeyE');
  await pick(page, 'death notices');
  await expect(page.locator('.notice')).toHaveCount(3, { timeout: 10_000 });
  await page.locator('.notice').first().dispatchEvent('pointerup');
  await expect(page.locator('.paper')).toBeHidden();
  const first = await page.evaluate(() => window.__undertaken!.night().notices[0]!);
  expect((await job(page)).target).toBe(first.id);
  await expect(page.locator('.objective')).toContainText(first.name);
  expect(errors).toEqual([]);
});

test('the full job: dig the grave, take the body, and carry it out of the gate', async ({ page }) => {
  test.setTimeout(240_000);
  const errors = await boot(page, 'kovar_parlor');
  await page.evaluate(() => window.__undertaken!.setTarget('rusk'));
  await page.evaluate(() => window.__undertaken!.travel('st_ambrose'));
  await page.waitForFunction(() => window.__undertaken!.state() === 'st_ambrose' && window.__undertaken!.fight() !== null, undefined, { timeout: 60_000 });
  await expect.poll(async () => (await player(page)).grounded, { timeout: 15_000 }).toBe(true);
  await page.evaluate(() => window.__undertaken!.sleepEnemies());

  // Ada Rusk's plot, seen from the side.
  await place(page, 19.2, 0, -52, Math.PI / 2 + Math.PI);
  await expect(page.locator('.prompt')).toContainText('Dig for Ada Rusk', { timeout: 15_000 });
  await page.keyboard.press('KeyE');
  await pick(page, 'Dig for Ada Rusk');
  await expect(page.locator('.work-bar')).toBeVisible({ timeout: 10_000 });
  await expect(page.locator('.prompt')).toContainText('Take the body', { timeout: 90_000 });
  await page.keyboard.press('KeyE');
  await pick(page, 'Take the body');
  await expect.poll(async () => (await job(page)).carrying, { timeout: 10_000 }).toBe('Ada Rusk');
  expect((await job(page)).openGraves).toEqual([1]);

  const stealth = await page.evaluate(() => window.__undertaken!.stealth());
  expect(stealth!.carrying).toBe(true);

  await expect(page.locator('.prompt')).toContainText('Fill in', { timeout: 10_000 });
  await place(page, 0, 0, -39.2, 0);
  await expect(page.locator('.prompt')).toContainText('Carry the sack out', { timeout: 15_000 });
  await page.keyboard.press('KeyE');
  await pick(page, 'Carry the sack out');
  await page.waitForFunction(() => window.__undertaken!.state() === 'old_quarter', undefined, { timeout: 60_000 });
  const done = await job(page);
  expect(done).toMatchObject({ target: null, carrying: null, specimens: 1 });
  expect(errors).toEqual([]);
});

test('a sack left on the ground stays behind when he goes through the gate', async ({ page }) => {
  const errors = await boot(page, 'st_ambrose');
  await page.evaluate(() => window.__undertaken!.sleepEnemies());
  await page.evaluate(() => {
    window.__undertaken!.takeBody('rusk');
    window.__undertaken!.emitDrop();
  });
  await expect.poll(async () => (await job(page)).carrying).toBeNull();
  await goTo(page, 0, -39.5, 0, -38.4);
  await page.keyboard.press('KeyE');
  await page.waitForFunction(() => window.__undertaken!.state() === 'old_quarter', undefined, { timeout: 60_000 });
  expect((await job(page)).specimens).toBe(0);
  expect(errors).toEqual([]);
});

test('crouch and the lantern shutter work, and noise draws the watchman', async ({ page }) => {
  const errors = await boot(page, 'st_ambrose');
  await nextFrames(page, 5);
  await page.keyboard.press('KeyC');
  await page.keyboard.press('KeyL');
  await expect.poll(() => page.evaluate(() => window.__undertaken!.stealth()), { timeout: 10_000 }).toMatchObject({ crouched: true, lantern: false });

  const watchman = (await page.evaluate(() => window.__undertaken!.awareness()))[0]!;
  expect(watchman.brain).toBe('patrolling');
  await page.evaluate(() => window.__undertaken!.makeNoise(40));
  await expect.poll(async () => (await page.evaluate(() => window.__undertaken!.awareness()))[0]!.brain, { timeout: 10_000 }).toBe('investigating');
  expect(errors).toEqual([]);
});

test('the hood goes on and off, shows the cloak, and carries across locations', async ({ page }) => {
  const errors = await boot(page, 'st_ambrose');
  expect(await page.evaluate(() => window.__undertaken!.cloakShown())).toBe(false);
  await page.keyboard.press('KeyH');
  await expect.poll(async () => (await page.evaluate(() => window.__undertaken!.stealth()))!.hood, { timeout: 10_000 }).toBe(true);
  expect(await page.evaluate(() => window.__undertaken!.cloakShown())).toBe(true);
  await page.evaluate(() => window.__undertaken!.travel('old_quarter'));
  await page.waitForFunction(() => window.__undertaken!.state() === 'old_quarter' && window.__undertaken!.stealth() !== null, undefined, { timeout: 60_000 });
  expect((await page.evaluate(() => window.__undertaken!.stealth()))!.hood).toBe(true);
  expect(await page.evaluate(() => window.__undertaken!.cloakShown())).toBe(true);
  await page.keyboard.press('KeyH');
  await expect.poll(async () => (await page.evaluate(() => window.__undertaken!.stealth()))!.hood, { timeout: 10_000 }).toBe(false);
  expect(errors).toEqual([]);
});

test('coat, cloak and hair swing, and the wind keeps them moving when he stands still', async ({ page }) => {
  const errors = await boot(page, 'st_ambrose');
  await page.keyboard.press('KeyH');
  await nextFrames(page, 30);
  const samples = [];
  for (let i = 0; i < 12; i++) {
    await nextFrames(page, 3);
    samples.push(await page.evaluate(() => window.__undertaken!.clothSwing()));
  }
  expect(Math.max(...samples.map(Number))).toBeGreaterThan(0.002);
  await page.keyboard.down('KeyW');
  await page.keyboard.down('ShiftLeft');
  let running = 0;
  for (let i = 0; i < 12; i++) {
    await nextFrames(page, 3);
    running = Math.max(running, Number(await page.evaluate(() => window.__undertaken!.clothSwing())));
  }
  await page.keyboard.up('ShiftLeft');
  await page.keyboard.up('KeyW');
  expect(running).toBeGreaterThan(0.04);
  expect(errors).toEqual([]);
});

test('Anselm shows the shovel only where he carries it', async ({ page }) => {
  const errors = await boot(page, 'old_quarter');
  expect(await page.evaluate(() => window.__undertaken!.shovelShown())).toBe(false);
  await page.evaluate(() => window.__undertaken!.travel('st_ambrose'));
  await page.waitForFunction(() => window.__undertaken!.state() === 'st_ambrose' && window.__undertaken!.fight() !== null, undefined, { timeout: 60_000 });
  expect(await page.evaluate(() => window.__undertaken!.shovelShown())).toBe(true);
  await expect.poll(() => page.evaluate(() => window.__undertaken!.clip()), { timeout: 15_000 }).toBe('armed_idle');
  expect(errors).toEqual([]);
});

test('the stones can be read', async ({ page }) => {
  const errors = await boot(page, 'st_ambrose');
  await page.evaluate(() => window.__undertaken!.sleepEnemies());
  await place(page, 8.4, 0, -50, Math.PI / 2);
  await expect(page.locator('.prompt')).toContainText('Read the stone', { timeout: 15_000 });
  await page.keyboard.press('KeyE');
  await pick(page, 'Read the stone');
  await expect(page.locator('.banner')).toContainText('LENORE', { timeout: 10_000 });
  expect(errors).toEqual([]);
});
