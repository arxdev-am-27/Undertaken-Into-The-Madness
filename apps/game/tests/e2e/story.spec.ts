import { expect, test } from '@playwright/test';
import type { Page } from '@playwright/test';
import { goTo, pick, goOn } from './helpers';

const state = (page: Page) => page.evaluate(() => window.__undertaken!.campaign());
const go = async (page: Page, id: string) => {
  await page.evaluate((where) => window.__undertaken!.travel(where), id);
  await page.waitForFunction((where) => window.__undertaken!.state() === where, id, { timeout: 60_000 });
};
const objective = (page: Page) => page.locator('.objective');

/** Reads to the end of a conversation, always taking the first response. */
async function talkThrough(page: Page) {
  const box = page.locator('.dialogue');
  await expect(box).toBeVisible({ timeout: 10_000 });
  for (let guard = 0; guard < 60 && (await box.isVisible()); guard++) {
    const choices = page.locator('.dialogue-choices button');
    if ((await choices.count()) > 0) await choices.first().click();
    else await box.click();
    await page.waitForTimeout(20);
  }
  await expect(box).toBeHidden();
}

async function use(page: Page, prompt: string, x: number, z: number, faceX: number, faceZ: number) {
  await goTo(page, x, z, faceX, faceZ);
  await expect(page.locator('.prompt')).toContainText(prompt, { timeout: 15_000 });
  await page.keyboard.press('KeyE');
  // Several offers in one place open a box to pick from.
  const offer = page.locator('.dialogue-choices button', { hasText: prompt });
  if (await offer.count()) await offer.first().click();
}

test('Missions 01 to 05: from the arrival to the first tuition paid', async ({ page }) => {
  test.setTimeout(300_000);
  const errors: string[] = [];
  page.on('pageerror', (error) => errors.push(error.message));
  page.on('console', (message) => {
    if (message.type() === 'error') errors.push(message.text());
  });
  await page.goto('/?test&quality=low&seed=2&story');
  await page.waitForFunction(() => window.__undertaken?.state() === 'kovar_parlor', undefined, { timeout: 60_000 });
  expect((await state(page)).calendar).toMatchObject({ day: 1, phase: 'evening' });
  await expect(objective(page)).toContainText('Find your bed');

  // The cellar is bolted, and St. Ambrose has no pull yet.
  await goTo(page, 0.7, -7.8, 0.7, -9.6);
  await page.keyboard.down('KeyW');
  await expect(page.locator('.banner')).toContainText('Bolted', { timeout: 10_000 });
  await page.keyboard.up('KeyW');

  // 01: the first night.
  await go(page, 'kovar_house');
  await use(page, 'Sleep until morning', -27.6, -5.9, -28.7, -5.9);
  await expect(objective(page)).toContainText('College Hill');
  expect((await state(page)).calendar).toMatchObject({ day: 2, phase: 'morning' });

  // 02: the demonstration and the bill.
  await go(page, 'ashcombe');
  await expect(objective(page)).toContainText('anatomy theatre');
  await use(page, 'Take your place in the theatre', 7.2, -9, 8.4, -9);
  await talkThrough(page);
  expect((await state(page)).attended).toBe(true);
  await expect(objective(page)).toContainText('bursar');
  await use(page, 'bursar\'s clerk', -0.2, -3.9, -0.9, -3.9);
  await talkThrough(page);
  expect((await state(page)).tuitionPaid).toBe(false);

  // 03: the offer, and Tobias knowing too much.
  await expect(objective(page)).toContainText('Dr. Wren');
  await use(page, 'Speak to Dr. Wren', -2.8, -12.2, -3.9, -12.2);
  await talkThrough(page);
  await go(page, 'kovar_parlor');
  await use(page, 'Talk', -2.2, -6, -2.2, -7);
  await talkThrough(page);
  expect((await state(page)).flags).toEqual(expect.arrayContaining(['wren_offer', 'cellar_key']));
  await use(page, 'death notices', -4.6, -8.2, -5.8, -8.2);
  await page.locator('.notice').first().dispatchEvent('pointerup');
  await expect(objective(page)).toContainText('Wait for dark');

  // 04: St. Ambrose. A rival is always there the first time.
  for (const action of ['study', 'study']) await page.evaluate((id) => window.__undertaken!.emit('time:spend', id), action);
  expect((await state(page)).calendar.phase).toBe('night');
  const notice = await page.evaluate(() => window.__undertaken!.campaign().target);
  await go(page, 'st_ambrose');
  await page.waitForFunction(() => window.__undertaken!.fight() !== null);
  expect((await page.evaluate(() => window.__undertaken!.fight()))!.enemies.map(({ id }) => id)).toContain('rival');
  await page.evaluate(() => window.__undertaken!.sleepEnemies());
  await page.evaluate((id) => {
    window.__undertaken!.takeBody(id!);
    window.__undertaken!.signal('body:taken');
  }, notice);
  await use(page, 'Carry the sack out', 0, -39.5, 0, -38.4);
  await talkThrough(page);
  await expect(page.locator('.banner')).toBeVisible();
  const home = await state(page);
  expect(home.flags).toContain('first_night_done');
  expect(home.calendar).toMatchObject({ day: 3, phase: 'morning' });
  expect(home.madness.value).toBeGreaterThan(0);

  // 05: Hale, the sale, the bill, and the Imp.
  await expect(objective(page)).toContainText('front parlor');
  await go(page, 'kovar_parlor');
  await use(page, 'Speak to the Inspector', -0.6, -4.6, -0.6, -5.6);
  await talkThrough(page);
  await go(page, 'kovar_house');
  await use(page, 'Load the coffin bay', 2, -16.4, 1, -16.4);
  await use(page, 'Get in the hearse', 2, -15, 1, -15);
  await page.waitForFunction(() => window.__undertaken!.hearse() !== null, undefined, { timeout: 60_000 });
  // South down High Street, through Merchants Row, to College Hill, then round to the college.
  await page.evaluate(() => window.__undertaken!.placeHearse(-1.9, 54, 0));
  await page.keyboard.down('KeyW');
  await goOn(page, 'merchants_row');
  await page.keyboard.up('KeyW');
  await page.waitForFunction(() => window.__undertaken!.hearse() !== null, undefined, { timeout: 60_000 });
  await page.evaluate(() => window.__undertaken!.placeHearse(-1.9, 54, 0));
  await page.keyboard.down('KeyW');
  await goOn(page, 'college_hill');
  await page.keyboard.up('KeyW');
  await page.waitForFunction(() => window.__undertaken!.hearse() !== null, undefined, { timeout: 60_000 });
  await page.evaluate(() => window.__undertaken!.placeHearse(-1.9, 1, Math.PI));
  await expect(page.locator('.prompt')).toContainText('back door', { timeout: 15_000 });
  await page.keyboard.press('KeyE');
  await pick(page, 'back door');
  await page.waitForFunction(() => window.__undertaken!.state() === 'ashcombe', undefined, { timeout: 60_000 });
  await use(page, 'Speak to Dr. Wren', -2.8, -12.2, -3.9, -12.2);
  await page.locator('.trade .panel-row button').click();
  await page.locator('.trade .panel-close').click();
  await talkThrough(page);
  await page.evaluate(() => { window.__undertaken!.campaign().money = 50; });
  await use(page, 'Pay the bursar', -0.2, -3.9, -0.9, -3.9);
  await talkThrough(page);
  expect((await state(page)).tuitionPaid).toBe(true);
  await go(page, 'kovar_house');
  await use(page, 'Sleep', -27.6, -5.9, -28.7, -5.9);
  await talkThrough(page);
  await expect(objective(page)).toContainText('Tobias wants a word');
  expect((await state(page)).story).toEqual({ mission: 'the_premature_burial', step: 0 });
  expect(errors).toEqual([]);
});

test('keys that work a conversation don\'t reach through it to the world', async ({ page }) => {
  await page.goto('/?test&quality=low&seed=2&story');
  await page.waitForFunction(() => window.__undertaken?.state() === 'kovar_parlor', undefined, { timeout: 60_000 });
  await page.evaluate(() => {
    const state = window.__undertaken!.campaign();
    state.story = { mission: 'three_days_grace', step: 1 };
  });
  await use(page, 'Talk', -2.2, -6, -2.2, -7);
  await expect(page.locator('.dialogue')).toBeVisible();
  await page.keyboard.press('KeyE');
  await page.keyboard.press('KeyE');
  await expect(page.locator('.banner')).toBeHidden();
  await expect(page.locator('.dialogue')).toBeVisible();
});
