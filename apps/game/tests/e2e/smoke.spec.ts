import { expect, test } from '@playwright/test';
import { boot, nextFrames, place, player } from './helpers';

test('boots into the street with no console errors', async ({ page }) => {
  const errors = await boot(page);
  await nextFrames(page, 10);
  expect((await player(page)).grounded).toBe(true);
  expect(errors).toEqual([]);
});

test('moves relative to the camera, and sprinting is faster', async ({ page }) => {
  const errors = await boot(page);
  await place(page, 0, 0, 0, 0);

  await page.keyboard.down('KeyW');
  await expect.poll(async () => (await player(page)).z, { timeout: 20_000 }).toBeGreaterThan(1);
  await page.keyboard.up('KeyW');
  expect(Math.abs((await player(page)).x)).toBeLessThan(0.05);

  await place(page, 0, 0, 0, Math.PI / 2);
  await page.keyboard.down('KeyW');
  await expect.poll(async () => (await player(page)).x, { timeout: 20_000 }).toBeGreaterThan(1);
  await page.keyboard.up('KeyW');

  const speedOver = async (hold: string[]) => {
    await place(page, -3, 0, -14, 0);
    for (const key of hold) await page.keyboard.down(key);
    await page.waitForFunction(() => {
      const hook = window.__undertaken!;
      return hook.player().z > -13.2;
    });
    const before = await page.evaluate(() => ({ z: window.__undertaken!.player().z, t: performance.now() }));
    await page.waitForTimeout(600);
    const after = await page.evaluate(() => ({ z: window.__undertaken!.player().z, t: performance.now() }));
    for (const key of hold) await page.keyboard.up(key);
    return (after.z - before.z) / (after.t - before.t);
  };
  const walk = await speedOver(['KeyW']);
  const sprint = await speedOver(['KeyW', 'ShiftLeft']);
  expect(sprint).toBeGreaterThan(walk * 1.3);
  expect(errors).toEqual([]);
});

test('the door blocks the way until it is opened, and closes again', async ({ page }) => {
  const errors = await boot(page);
  await place(page, 4.9, 0.15, -8, Math.PI / 2);

  await page.keyboard.down('KeyW');
  await expect.poll(async () => (await player(page)).y, { timeout: 20_000 }).toBeGreaterThan(0.55);
  await page.waitForTimeout(500);
  await page.keyboard.up('KeyW');
  expect((await player(page)).x).toBeLessThan(6.72);

  await expect(page.locator('.prompt')).toHaveText('[E] Open door');
  await page.keyboard.press('KeyE');
  await expect.poll(() => page.evaluate(() => window.__undertaken!.door()), { timeout: 15_000 }).toBeGreaterThan(1.5);
  await expect(page.locator('.prompt')).toHaveText('[E] Close door');

  await page.keyboard.down('KeyW');
  await expect.poll(async () => (await player(page)).x, { timeout: 20_000 }).toBeGreaterThan(8);
  await page.keyboard.up('KeyW');
  expect(errors).toEqual([]);
});

test('touch stick walks with one thumb, sprints at the rim, and the camera follows', async ({ browser, browserName }) => {
  test.skip(browserName !== 'chromium', 'Needs the Chrome DevTools touch protocol');
  const context = await browser.newContext({ hasTouch: true, viewport: { width: 915, height: 412 }, baseURL: 'http://127.0.0.1:4173/' });
  const page = await context.newPage();
  const errors = await boot(page);
  const cdp = await context.newCDPSession(page);
  await place(page, 0, 0, 0, 0);

  const touch = (type: 'touchStart' | 'touchMove' | 'touchEnd', x?: number, y?: number) =>
    cdp.send('Input.dispatchTouchEvent', { type, touchPoints: x === undefined ? [] : [{ x, y: y!, id: 1 }] });

  await expect(page.locator('.stick')).toBeAttached();
  await touch('touchStart', 150, 300);
  await touch('touchMove', 150, 270);
  await expect.poll(async () => (await player(page)).z, { timeout: 20_000 }).toBeGreaterThan(0.5);
  await expect(page.locator('.stick-knob')).not.toHaveClass(/sprinting/);

  await touch('touchMove', 150, 200);
  await expect(page.locator('.stick-knob')).toHaveClass(/sprinting/);

  const yawBefore = await page.evaluate(() => window.__undertaken!.camera().yaw);
  await touch('touchMove', 210, 300);
  await expect.poll(() => page.evaluate(() => window.__undertaken!.camera().yaw), { timeout: 20_000 }).toBeGreaterThan(yawBefore + 0.1);

  await touch('touchEnd');
  await page.waitForTimeout(400);
  const stopped = await player(page);
  await page.waitForTimeout(300);
  expect((await player(page)).x).toBeCloseTo(stopped.x, 1);
  expect(errors).toEqual([]);
  await context.close();
});
