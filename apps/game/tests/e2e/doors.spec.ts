import { expect, test } from '@playwright/test';
import type { Page } from '@playwright/test';
import { boot, nextFrames, place, player, goOn } from './helpers';

/** Walks in a straight line with the real controls, then says where he ended up. */
async function walk(page: Page, x: number, z: number, yaw: number, seconds: number) {
  await place(page, x, 0.05, z, yaw, 0.2);
  await page.keyboard.down('KeyW');
  await page.waitForTimeout(seconds * 1000);
  await page.keyboard.up('KeyW');
  await nextFrames(page, 2);
  return player(page);
}

test.describe('every way between rooms can be walked, not just teleported', () => {
  test.setTimeout(150_000);

  test('the back of the house', async ({ page }) => {
    const errors = await boot(page, 'kovar_house');
    expect((await walk(page, 0, -3.2, Math.PI / 2, 2.5)).x).toBeGreaterThan(1.6);     // Hall to the embalming room.
    expect((await walk(page, 0, -3.2, -Math.PI / 2, 2.5)).x).toBeLessThan(-1.6);      // Hall to the study.
    expect((await walk(page, 0, -8, Math.PI, 3)).z).toBeLessThan(-10.6);              // Hall to the garage.
    expect((await walk(page, 0, -8.3, -Math.PI / 2, 2)).x).toBeLessThan(-20);         // Up the stairs, with no prompt.
    expect(errors).toEqual([]);
  });

  test('Ashcombe', async ({ page }) => {
    const errors = await boot(page, 'ashcombe');
    expect((await walk(page, 0, -9, Math.PI / 2, 3.5)).x).toBeGreaterThan(5);         // Corridor to the theatre floor.
    expect((await walk(page, 0, -12, -Math.PI / 2, 2.5)).x).toBeLessThan(-2.5);       // Corridor to Wren's office.
    expect(errors).toEqual([]);
  });

  test('up the college steps to the doors', async ({ page }) => {
    const errors = await boot(page, 'college_hill');
    // From the foot of the north flight of the double stair, in front of the college.
    await place(page, -14.9, 0.2, -6.4, 0, 0.2);
    await page.keyboard.down('KeyW');
    await expect(page.locator('.prompt')).toContainText('college doors', { timeout: 15_000 });
    await page.keyboard.up('KeyW');
    expect((await player(page)).y).toBeGreaterThan(0.9);
    expect(errors).toEqual([]);
  });

  test('there is ground wherever he can get to, and a fall comes back', async ({ page }) => {
    const errors = await boot(page, 'college_hill');
    await place(page, 30, 0.5, 0, 0);
    await expect.poll(async () => (await player(page)).grounded, { timeout: 15_000 }).toBe(true);
    expect((await player(page)).y).toBeGreaterThan(-0.5);
    await page.evaluate(() => window.__undertaken!.travel('old_quarter'));
    await page.waitForFunction(() => window.__undertaken!.state() === 'old_quarter', undefined, { timeout: 60_000 });
    await place(page, 0, 0.5, 44, 0);
    await expect.poll(async () => (await player(page)).grounded, { timeout: 15_000 }).toBe(true);
    expect((await player(page)).y).toBeGreaterThan(-0.5);
    expect(errors).toEqual([]);
  });

  test('the parlor\'s doors and the far end of the street', async ({ page }) => {
    const errors = await boot(page, 'kovar_parlor');
    await place(page, -3.5, 0.05, -8.6, Math.PI, 0.2);
    await page.keyboard.down('KeyW');
    await page.waitForFunction(() => window.__undertaken!.state() === 'kovar_house', undefined, { timeout: 30_000 });
    await page.keyboard.up('KeyW');
    await page.evaluate(() => window.__undertaken!.travel('old_quarter'));
    await page.waitForFunction(() => window.__undertaken!.state() === 'old_quarter', undefined, { timeout: 60_000 });
    // High Street runs on south into Merchants Row: walk off the end and it loads.
    await place(page, -3.3, 0.05, 40, 0, 0.2);
    await page.keyboard.down('KeyW');
    await goOn(page, 'merchants_row');
    await page.keyboard.up('KeyW');
    expect(errors).toEqual([]);
  });
});
