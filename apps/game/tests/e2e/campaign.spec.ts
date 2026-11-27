import { expect, test } from '@playwright/test';
import { boot, goTo, nextFrames, player, pick } from './helpers';

const state = (page: import('@playwright/test').Page) => page.evaluate(() => window.__undertaken!.campaign());
const spend = (page: import('@playwright/test').Page, action: string) => page.evaluate((id) => window.__undertaken!.emit('time:spend', id), action);
const arrive = (page: import('@playwright/test').Page, id: string) => page.waitForFunction((where) => window.__undertaken!.state() === where, id, { timeout: 60_000 });

test('a full cycle: read a notice, rob the grave by night, sell by day, pay tuition, save', async ({ page }) => {
  test.setTimeout(240_000);
  const errors = await boot(page, 'kovar_parlor');

  // Morning. The gate won't have him by daylight.
  await page.evaluate(() => window.__undertaken!.travel('old_quarter'));
  await arrive(page, 'old_quarter');
  await goTo(page, 0, -35.2, 0, -36.6);
  await expect(page.locator('.prompt')).toContainText('Enter St. Ambrose');
  await page.keyboard.press('KeyE');
  await pick(page, 'Enter St. Ambrose');
  await expect(page.locator('.banner')).toContainText('Not by daylight');
  expect((await state(page)).location).toBe('old_quarter');

  // Read the notices, then let the day go by.
  await page.evaluate(() => window.__undertaken!.travel('kovar_parlor'));
  await arrive(page, 'kovar_parlor');
  await goTo(page, -4.6, -8.2, -5.8, -8.2);
  await page.keyboard.press('KeyE');
  await page.locator('.notice').first().dispatchEvent('pointerup');
  const notice = await page.evaluate(() => window.__undertaken!.night().notices[0]!);
  for (const action of ['lecture', 'study', 'study']) await spend(page, action);
  expect((await state(page)).calendar).toMatchObject({ day: 1, phase: 'night' });
  await expect.poll(async () => (await page.evaluate(() => window.__undertaken!.saves())).length).toBeGreaterThan(0);

  // By night the gate opens. Time doesn't move while he digs.
  await page.evaluate(() => window.__undertaken!.travel('old_quarter'));
  await arrive(page, 'old_quarter');
  await goTo(page, 0, -35.2, 0, -36.6);
  await page.keyboard.press('KeyE');
  await arrive(page, 'st_ambrose');
  await expect.poll(async () => (await player(page)).grounded, { timeout: 15_000 }).toBe(true);
  await page.evaluate(() => window.__undertaken!.sleepEnemies());
  await page.evaluate((id) => window.__undertaken!.takeBody(id), notice.id);
  await goTo(page, 0, -39.5, 0, -38.4);
  await expect(page.locator('.prompt')).toContainText('Carry the sack out');
  await page.keyboard.press('KeyE');
  await pick(page, 'Carry the sack out');
  await arrive(page, 'old_quarter');

  const after = await state(page);
  expect(after.calendar).toMatchObject({ day: 2, phase: 'morning' });
  expect(after.tired).toBe(true);
  expect(after.insight).toBe(1);
  expect(after.specimens.map(({ id }) => id)).toEqual([notice.id]);

  // Day: up the Hill to sell, then the bursar. Wren only deals at his back door, so the hearse brings it.
  await page.evaluate(() => {
    const { hearse } = window.__undertaken!.campaign();
    Object.assign(hearse, { cargo: true, at: 'college' });
  });
  await page.evaluate(() => window.__undertaken!.travel('ashcombe'));
  await arrive(page, 'ashcombe');
  await goTo(page, -2.6, -12.2, -3.9, -12.2);
  await expect(page.locator('.prompt')).toContainText('Speak to Dr. Wren');
  await page.keyboard.press('KeyE');
  await pick(page, 'Speak to Dr. Wren');
  await page.locator('.trade .panel-row button').click();
  await expect(page.locator('.trade')).toContainText('nothing to offer');
  await page.locator('.trade .panel-close').click();
  const sold = await state(page);
  expect(sold.money).toBeGreaterThan(7);
  await page.evaluate(() => { window.__undertaken!.campaign().money = 50; });

  await goTo(page, -0.3, -3.9, -0.9, -3.9);
  await expect(page.locator('.prompt')).toContainText('Pay the bursar');
  await page.keyboard.press('KeyE');
  await pick(page, 'Pay the bursar');
  // Notices take turns now: this one waits behind whatever was showing.
  await expect(page.locator('.banner')).toContainText('Paid in full', { timeout: 20_000 });
  expect((await state(page)).tuitionPaid).toBe(true);
  expect(errors).toEqual([]);
});

test('an unpaid bill expels him, and reloading brings the save back', async ({ page }) => {
  const errors = await boot(page, 'kovar_house');
  await page.evaluate(() => window.__undertaken!.emit('time:spend', 'study'));
  await page.keyboard.press('KeyM');
  await page.locator('.ledger').waitFor();
  await page.keyboard.press('KeyM');
  await goTo(page, -24.6, -3, -23.4, -3);
  await expect(page.locator('.prompt')).toContainText('Sit at the desk');
  await page.keyboard.press('KeyE');
  await pick(page, 'Sit at the desk');
  await page.locator('.ledger .panel-row', { hasText: 'Slot 1' }).first().getByRole('button', { name: 'Save here' }).click();
  await expect(page.locator('.ledger .panel-row', { hasText: 'Slot 1' }).getByRole('button', { name: 'Load' })).toBeVisible();
  await page.locator('.ledger .panel-close').click();

  await page.evaluate(() => { window.__undertaken!.campaign().money = 999; });
  for (let i = 0; i < 6; i++) await page.evaluate(() => window.__undertaken!.emit('time:spend', 'sleep'));
  await expect(page.locator('.game-over')).toContainText('Expelled');
  await page.locator('.game-over button').dispatchEvent('click');
  await expect(page.locator('.game-over')).toBeHidden();
  await page.waitForFunction(() => window.__undertaken!.campaign().calendar.day === 1, undefined, { timeout: 30_000 });
  expect((await state(page)).money).toBe(7);
  await nextFrames(page, 3);
  expect(errors).toEqual([]);
});

test('a saved game comes back on Continue', async ({ page }) => {
  await boot(page, 'kovar_parlor');
  await page.evaluate(() => window.__undertaken!.emit('time:spend', 'lecture'));
  await page.waitForFunction(() => window.__undertaken!.campaign().calendar.phase === 'afternoon');
  await page.evaluate(async () => {
    await window.__undertaken!.saveNow();
  });
  await page.goto('/?test&quality=low&sting');
  await page.getByRole('button', { name: 'Continue' }).dispatchEvent('click');
  await page.waitForFunction(() => window.__undertaken?.state() === 'kovar_parlor', undefined, { timeout: 60_000 });
  expect((await state(page)).calendar.phase).toBe('afternoon');
});
