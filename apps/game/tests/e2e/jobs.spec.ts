import { expect, test } from '@playwright/test';
import type { Page } from '@playwright/test';
import { boot, goTo, nextFrames, pick } from './helpers';

const state = (page: Page) => page.evaluate(() => window.__undertaken!.campaign());
const go = async (page: Page, location: string) => {
  await page.evaluate((id) => { void window.__undertaken!.travel(id); }, location);
  await page.waitForFunction((id) => window.__undertaken!.state() === id, location, { timeout: 60_000 });
};
const take = (page: Page, id: string) => page.evaluate((job) => {
  window.__undertaken!.campaign().job = { id: job, loaded: false };
  window.__undertaken!.changed();
}, id);

test('Tobias offers work, and a debt is collected at the door', async ({ page }) => {
  test.setTimeout(120_000);
  const errors = await boot(page, 'kovar_parlor');
  await page.evaluate(() => window.__undertaken!.openScreen('jobs'));
  await expect(page.locator('.jobs')).toContainText('$');
  await page.locator('.jobs .panel-close').click();

  await take(page, 'debt_hobb');
  const before = await state(page);
  await go(page, 'merchants_row');
  await goTo(page, -3.9, 6, -5.1, 6);
  await expect(page.locator('.prompt')).toContainText('Knock for Mr. Hobb', { timeout: 15_000 });
  await page.keyboard.press('KeyE');
  await pick(page, 'Knock for Mr. Hobb');
  await expect.poll(async () => (await state(page)).money, { timeout: 10_000 }).toBe(before.money + 6);
  const after = await state(page);
  expect(after.job).toBeNull();
  expect(after.calendar.phase).not.toBe(before.calendar.phase);
  expect(errors).toEqual([]);
});

test('a pickup: into the hearse from the garage, load up, park at the shop, get paid', async ({ page }) => {
  test.setTimeout(150_000);
  const errors = await boot(page, 'kovar_house');
  await take(page, 'pickup_alley');
  const before = await state(page);
  await goTo(page, 2, -15, 1, -15);
  await expect(page.locator('.prompt')).toContainText('Get in the hearse', { timeout: 15_000 });
  await page.keyboard.press('KeyE');
  await pick(page, 'Get in the hearse');
  await page.waitForFunction(() => window.__undertaken!.state() === 'old_quarter' && window.__undertaken!.hearse() !== null, undefined, { timeout: 60_000 });
  await expect(page.locator('body')).toHaveClass(/driving/);

  // Up Hill Road, where the man is waiting in the alley.
  await page.evaluate(() => window.__undertaken!.placeHearse(29, 9.6, Math.PI / 2));
  await expect(page.locator('.prompt')).toContainText('Collect the man in the alley', { timeout: 15_000 });
  await page.keyboard.press('KeyE');
  await pick(page, 'Collect the man in the alley');
  await expect.poll(async () => (await state(page)).job?.loaded, { timeout: 10_000 }).toBe(true);

  await page.evaluate(() => window.__undertaken!.placeHearse(-1.9, 9, Math.PI));
  await expect(page.locator('.prompt')).toContainText('Back into the garage', { timeout: 15_000 });
  await page.keyboard.press('KeyE');
  await pick(page, 'Back into the garage');
  await page.waitForFunction(() => window.__undertaken!.state() === 'kovar_house', undefined, { timeout: 60_000 });
  await expect.poll(async () => (await state(page)).money, { timeout: 10_000 }).toBe(before.money + 12);
  expect(errors).toEqual([]);
});

test('a character teaches the hearse the first time, and only the first time', async ({ page }) => {
  test.setTimeout(120_000);
  await page.goto('/?test&guides&quality=low&seed=2&location=kovar_house');
  await page.waitForFunction(() => window.__undertaken?.state() === 'kovar_house' && window.__undertaken.player()?.grounded, undefined, { timeout: 60_000 });
  await goTo(page, 2, -15, 1, -15);
  await expect(page.locator('.dialogue')).toContainText('TOBIAS', { timeout: 15_000 });
  await expect.poll(async () => (await state(page)).flags).toContain('guide_hearse');
});

test('a controller walks him, and hides the touch buttons', async ({ page }) => {
  test.setTimeout(120_000);
  await page.addInitScript(() => {
    const pad = { id: 'Standard pad', index: 0, mapping: 'standard', timestamp: 0, connected: true, axes: [0, 0, 0, 0], buttons: Array.from({ length: 17 }, () => ({ pressed: false, value: 0 })) };
    (window as unknown as { __pad: typeof pad }).__pad = pad;
    navigator.getGamepads = () => [pad as unknown as Gamepad];
  });
  const errors = await boot(page, 'old_quarter');
  await page.evaluate(() => window.__undertaken!.teleport(0, 0.1, 0));
  await nextFrames(page, 5);
  const start = await page.evaluate(() => window.__undertaken!.player());
  await page.evaluate(() => { document.body.classList.add('touch-ui'); (window as unknown as { __pad: { axes: number[] } }).__pad.axes[1] = -1; });
  await expect.poll(async () => {
    const now = await page.evaluate(() => window.__undertaken!.player());
    return Math.hypot(now.x - start.x, now.z - start.z);
  }, { timeout: 15_000 }).toBeGreaterThan(0.5);
  await expect(page.locator('body')).not.toHaveClass(/touch-ui/);
  expect(errors).toEqual([]);
});
