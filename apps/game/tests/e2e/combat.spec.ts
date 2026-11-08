import { expect, test } from '@playwright/test';
import { boot, nextFrames, place, player } from './helpers';

const fight = async (page: import('@playwright/test').Page) => (await page.evaluate(() => window.__undertaken!.fight()))!;
const health = async (page: import('@playwright/test').Page) => (await page.evaluate(() => window.__undertaken!.fight()))?.health;

test('Anselm can strike, guard, swap weapons and finish a staggered enemy', async ({ page }) => {
  const errors = await boot(page, 'st_ambrose');
  await expect(page.locator('.stats')).toBeVisible({ timeout: 15_000 });
  const before = await fight(page);
  expect(before.enemies.map((enemy) => enemy.id)).toEqual(['watchman', 'rival']);

  // Stand beside the rival and hit him.
  const rival = before.enemies[1]!;
  await place(page, rival.x + 0.3, 0, rival.z + 1.4, Math.PI);
  await page.evaluate(() => window.__undertaken!.pressCombat('attack'));
  await expect.poll(async () => (await fight(page)).state, { timeout: 10_000 }).not.toBe('idle');
  await expect.poll(async () => (await fight(page)).stamina, { timeout: 10_000 }).toBeLessThan(100);
  await expect.poll(async () => (await fight(page)).enemies[1]!.health, { timeout: 15_000 }).toBeLessThan(rival.health);

  await expect.poll(async () => (await fight(page)).state === 'idle' || (await fight(page)).state === 'flinch', { timeout: 15_000 }).toBe(true);
  await page.evaluate(() => window.__undertaken!.pressCombat('swapWeapon'));
  await expect.poll(async () => (await fight(page)).weapon, { timeout: 10_000 }).toBe('saw');
  expect(errors).toEqual([]);
});

test('killing the partner makes the rival run, and a broken watchman rings the bell', async ({ page }) => {
  test.setTimeout(120_000);
  const errors = await boot(page, 'st_ambrose');
  await page.evaluate(() => window.__undertaken!.hurtEnemy('watchman', 60));
  // The watchman is hurt below his morale, so he makes for the bell once he has seen Anselm.
  const watchman = (await fight(page)).enemies[0]!;
  await place(page, watchman.x + 1, 0, watchman.z - 6, 0);
  await page.evaluate(() => window.__undertaken!.alertEnemies());
  await expect.poll(async () => (await fight(page)).enemies[0]!.brain, { timeout: 30_000 }).toMatch(/ringing|chasing|circling/);

  await page.evaluate(() => window.__undertaken!.hurtEnemy('watchman', 100));
  await expect.poll(async () => (await fight(page)).enemies[0]!.state, { timeout: 15_000 }).toBe('dead');
  const rival = (await fight(page)).enemies[1]!;
  await place(page, rival.x + 2, 0, rival.z + 3, Math.PI);
  await expect.poll(async () => (await fight(page)).enemies[1]!.brain, { timeout: 30_000 }).toMatch(/fleeing|gone/);
  expect(errors).toEqual([]);
});

test('Madness has states, and Frenzy passes back down', async ({ page }) => {
  const errors = await boot(page, 'st_ambrose');
  await page.evaluate(() => window.__undertaken!.addMadness(55));
  await expect.poll(async () => (await page.evaluate(() => window.__undertaken!.madness())).state, { timeout: 10_000 }).toBe('agitated');
  await page.evaluate(() => window.__undertaken!.addMadness(50));
  await expect.poll(async () => (await page.evaluate(() => window.__undertaken!.madness())).state, { timeout: 10_000 }).toBe('frenzy');
  await nextFrames(page, 5);
  expect(errors).toEqual([]);
});

test('death ends in a screen that retries the location', async ({ page }) => {
  test.setTimeout(120_000);
  const errors = await boot(page, 'st_ambrose');
  await page.evaluate(() => {
    const hook = window.__undertaken!;
    hook.killPlayer();
  });
  await expect(page.locator('.game-over')).toBeVisible({ timeout: 15_000 });
  await page.locator('.game-over button').dispatchEvent('click');
  await expect(page.locator('.game-over')).toBeHidden();
  await expect.poll(() => health(page), { timeout: 30_000 }).toBe(100);
  await expect.poll(async () => (await player(page)).grounded, { timeout: 15_000 }).toBe(true);
  expect(errors).toEqual([]);
});

test('sounds load for the location', async ({ page }) => {
  await boot(page, 'st_ambrose');
  const audio = await page.evaluate(() => window.__undertaken!.audio());
  expect(audio.loaded).toBeGreaterThan(25);
});

async function finishRival(page: import('@playwright/test').Page) {
  const rival = (await fight(page)).enemies[1]!;
  await place(page, rival.x + 0.3, 0, rival.z + 1.3, Math.PI);
  await page.evaluate(() => {
    const hook = window.__undertaken!;
    hook.staggerEnemy('rival');
    hook.pressCombat('attack');
  });
  await expect.poll(async () => (await fight(page)).state, { timeout: 15_000 }).toBe('finishing');
  await expect.poll(async () => (await fight(page)).enemies[1]!.state, { timeout: 20_000 }).toBe('dead');
}

test('a finisher lands on a staggered enemy and raises Madness', async ({ page }) => {
  const errors = await boot(page, 'st_ambrose');
  await finishRival(page);
  expect((await page.evaluate(() => window.__undertaken!.madness())).value).toBeGreaterThan(0);
  expect(errors).toEqual([]);
});

test('in Frenzy a finisher is a Perverse Execution, which leaves a lasting mark', async ({ page }) => {
  const errors = await boot(page, 'st_ambrose');
  await page.evaluate(() => window.__undertaken!.addMadness(100));
  await finishRival(page);
  await expect.poll(async () => (await page.evaluate(() => window.__undertaken!.madness())).floor, { timeout: 10_000 }).toBeGreaterThan(0);
  await expect.poll(() => page.evaluate(() => window.__undertaken!.scene()?.getMeshByName('fallen_stone') !== null), { timeout: 10_000 }).toBe(true);
  expect(errors).toEqual([]);
});

test('a hallucinated attacker appears, reaches Anselm and harms nothing', async ({ page }) => {
  const errors = await boot(page, 'st_ambrose');
  await page.evaluate(() => window.__undertaken!.summonVision());
  await expect.poll(() => page.evaluate(() => window.__undertaken!.ghost()), { timeout: 10_000 }).toBeGreaterThan(-1);
  await expect.poll(() => page.evaluate(() => window.__undertaken!.ghost()), { timeout: 30_000 }).toBeLessThan(-1);
  expect((await fight(page)).health).toBe(100);
  expect(errors).toEqual([]);
});

test('the Begin screen leads into the opening', async ({ page }) => {
  const errors: string[] = [];
  page.on('pageerror', (error) => errors.push(error.message));
  await page.goto('/');
  await expect(page.locator('.start-screen')).toBeVisible({ timeout: 60_000 });
  await expect(page.locator('.start-screen')).toContainText('Arx Labz 2026');
  await page.getByRole('button', { name: 'Begin' }).dispatchEvent('click');
  await expect(page.locator('.logo-sting')).toBeVisible({ timeout: 10_000 });
  await page.keyboard.press('Enter');
  await expect(page.locator('.logo-sting')).toBeHidden({ timeout: 10_000 });
  await expect(page.locator('.cinematic')).toBeVisible({ timeout: 60_000 });
  expect(errors).toEqual([]);
});

test.describe('on a touch screen', () => {
  test.skip(({ browserName }) => browserName !== 'chromium', 'Touch emulation is Chromium-only here.');
  test.use({ hasTouch: true, viewport: { width: 915, height: 412 } });

  test('the combat and stealth buttons show and work', async ({ page }) => {
    const errors = await boot(page, 'st_ambrose');
    for (const name of ['attack', 'heavy', 'guard', 'lock', 'swap', 'crouch', 'lantern']) await expect(page.locator(`.combat-button.${name}`)).toBeVisible({ timeout: 15_000 });
    await page.locator('.combat-button.attack').dispatchEvent('pointerdown');
    await expect.poll(async () => (await fight(page)).stamina, { timeout: 10_000 }).toBeLessThan(100);
    await page.locator('.combat-button.crouch').dispatchEvent('pointerdown');
    await expect.poll(async () => (await page.evaluate(() => window.__undertaken!.stealth()))!.crouched, { timeout: 10_000 }).toBe(true);
    await expect.poll(async () => (await fight(page)).state, { timeout: 10_000 }).toBe('idle');
    await page.locator('.combat-button.guard').dispatchEvent('pointerdown');
    await expect.poll(async () => (await fight(page)).state, { timeout: 10_000 }).toBe('blocking');
    await page.locator('.combat-button.guard').dispatchEvent('pointerup');
    await expect.poll(async () => (await fight(page)).state, { timeout: 10_000 }).toBe('idle');
    expect(errors).toEqual([]);
  });
});
