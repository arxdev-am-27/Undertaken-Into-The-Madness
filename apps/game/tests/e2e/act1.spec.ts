import { expect, test } from '@playwright/test';
import type { Page } from '@playwright/test';
import { boot, goTo, nextFrames, place, pick, goOn } from './helpers';

const state = (page: Page) => page.evaluate(() => window.__undertaken!.campaign());
const go = async (page: Page, id: string) => {
  await page.evaluate((where) => window.__undertaken!.travel(where), id);
  await page.waitForFunction((where) => window.__undertaken!.state() === where, id, { timeout: 60_000 });
};
const objective = (page: Page) => page.locator('.objective');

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

test('Mission 06, Moll\'s terms and Mission 07, to the end of Act I', async ({ page }) => {
  test.setTimeout(420_000);
  const errors: string[] = [];
  page.on('pageerror', (error) => errors.push(error.message));
  page.on('console', (message) => {
    if (message.type() === 'error') errors.push(message.text());
  });
  await page.goto('/?test&quality=low&seed=2&story');
  await page.waitForFunction(() => window.__undertaken?.state() === 'kovar_parlor', undefined, { timeout: 60_000 });
  await page.evaluate(() => {
    const now = window.__undertaken!.campaign();
    Object.assign(now, { story: { mission: 'the_premature_burial', step: 0 }, money: 30 });
    now.missions.fresh_material = 'done';
    now.flags.push('wren_offer', 'cellar_key', 'first_night_done', 'hale_met');
    Object.assign(now.calendar, { day: 8, phase: 'morning', term: 2 });
  });
  await go(page, 'kovar_parlor');
  await expect(objective(page)).toContainText('Tobias wants a word');

  // 06: a notice, a grave, and someone in it.
  await use(page, 'Talk', -2.2, -6, -2.2, -7);
  await talkThrough(page);
  await expect(objective(page)).toContainText('death notices');
  await page.evaluate(() => {
    window.__undertaken!.setTarget('rusk');
    window.__undertaken!.signal('target:chosen');
    window.__undertaken!.campaign().calendar.phase = 'night';
  });
  await go(page, 'st_ambrose');
  await page.waitForFunction(() => window.__undertaken!.fight() !== null);
  await page.evaluate(() => window.__undertaken!.sleepEnemies());
  await place(page, 19.2, 0, -52, Math.PI / 2 + Math.PI);
  await expect(page.locator('.prompt')).toContainText('Dig for Ada Rusk', { timeout: 15_000 });
  await page.keyboard.press('KeyE');
  await pick(page, 'Dig for Ada Rusk');
  await expect(page.locator('.prompt')).toContainText('Lift the lid', { timeout: 90_000 });
  expect((await state(page)).soiled).toBe(1);
  await page.keyboard.press('KeyE');
  await talkThrough(page);
  expect((await state(page)).flags).toContain('premature_rescued');
  await expect(page.locator('.prompt')).toContainText('Carry him out', { timeout: 15_000 });
  await page.keyboard.press('KeyE');
  await pick(page, 'Carry him out');
  await expect(page.locator('.prompt')).toContainText('Fill in', { timeout: 15_000 });
  expect((await state(page)).carrying).toBeNull();
  await page.evaluate(() => window.__undertaken!.signal('night:ended'));
  await talkThrough(page);

  // Moll: down Wharf Lane, and a price.
  await expect(objective(page)).toContainText('unsigned note');
  await page.evaluate(() => { window.__undertaken!.campaign().calendar.phase = 'morning'; });
  await go(page, 'old_quarter');
  await place(page, -61, 0.3, -17.9, -Math.PI / 2, 0.1);
  await page.keyboard.down('KeyW');
  await goOn(page, 'blackwater_hill');
  await page.keyboard.up('KeyW');
  // Across the Hill and down Harbour Road.
  await place(page, 60, 0.3, 33, Math.PI / 2, 0.1);
  await page.keyboard.down('KeyW');
  await goOn(page, 'docks');
  await page.keyboard.up('KeyW');
  await use(page, 'chalk mark', 7.6, -1.4, 8.7, -1.4);
  await page.waitForFunction(() => window.__undertaken!.state() === 'moll_warehouse', undefined, { timeout: 60_000 });
  await use(page, 'woman at the table', 1.6, -9.6, 1.6, -10.6);
  await talkThrough(page);
  expect((await state(page)).flags).toContain('moll_cut');

  // 07: Mr. Prosper, who knows the house.
  await expect(objective(page)).toContainText('visitor');
  await go(page, 'kovar_parlor');
  await use(page, 'Speak to the visitor', -0.6, -4.6, -0.6, -5.6);
  await talkThrough(page);
  await expect(objective(page)).toContainText('unmarked');
  await page.evaluate(() => {
    const now = window.__undertaken!.campaign();
    now.calendar.phase = 'evening';
    now.specimens = [{ id: 'x', name: 'A subject', type: 'whole', freshness: 0.9, condition: 0.9, age: 30, cause: 'Fall', traits: ['unmarked'], preserved: true }];
  });
  await page.evaluate(() => window.__undertaken!.reenter());
  await page.waitForFunction(() => window.__undertaken!.state() === 'kovar_parlor');
  const before = (await state(page)).money;
  await use(page, 'Speak to Mr. Prosper', -0.6, -4.6, -0.6, -5.6);
  await page.locator('.trade .panel-row button').click();
  await page.locator('.trade .panel-close').click();
  await talkThrough(page);
  await expect(page.locator('.end-card')).toContainText('END OF ACT I');
  await page.locator('.end-card button').click();
  const end = await state(page);
  expect(end.story).toBeNull();
  expect(end.money).toBeGreaterThan(before + 40);
  expect(end.relations.masque).toBeGreaterThan(0);
  expect(errors).toEqual([]);
});

test('the shops, the wardrobe, the garage and the exam', async ({ page }) => {
  const errors = await boot(page, 'merchants_row');
  await page.evaluate(() => { window.__undertaken!.campaign().money = 200; });
  await use(page, 'E. Vance', -4.4, 14.8, -5.3, 14.8);
  await expect(page.locator('.shop')).toContainText('A proper suit');
  await page.locator('.shop .panel-row button').click();
  await page.locator('.shop .panel-close').click();
  const dressed = await state(page);
  expect(dressed.inventory).toContain('good_suit');
  expect(dressed.calendar.phase).toBe('afternoon');

  // A soiled collar on the Hill, then a change of clothes.
  await page.evaluate(() => { window.__undertaken!.campaign().soiled = 2; });
  const standing = dressed.standing;
  await go(page, 'college_hill');
  await expect(page.locator('.banner')).toContainText('Blood', { timeout: 15_000 });
  expect((await state(page)).standing).toBeLessThan(standing);
  await go(page, 'kovar_house');
  await use(page, 'clean clothes', -27.7, -2.6, -27.7, -1.5);
  expect((await state(page)).soiled).toBe(0);

  await use(page, 'Work at the bench', 5.9, -14.2, 6.9, -14.2);
  await page.locator('.garage .panel-row button').first().click();
  await page.locator('.garage .panel-close').click();
  expect((await state(page)).garage).toHaveLength(1);

  await page.evaluate(() => Object.assign(window.__undertaken!.campaign().calendar, { day: 31, phase: 'morning', term: 2 }));
  // The exam is put to him in the theatre: no paper to click through, the answers are his.
  await go(page, 'ashcombe');
  await use(page, 'Sit the exam', 10.9, -9, 9.7, -9);
  await expect(page.locator('.banner')).toContainText('Papers in', { timeout: 20_000 });
  const sat = await state(page);
  expect(sat.examsSat).toContain(2);
  expect(sat.calendar.phase).toBe('afternoon');
  expect(errors).toEqual([]);
});

test('Moll\'s crew hold the quay after dark if she was defied', async ({ page }) => {
  const errors = await boot(page, 'kovar_parlor');
  await page.evaluate(() => {
    const now = window.__undertaken!.campaign();
    now.flags.push('moll_defied');
    now.calendar.phase = 'night';
  });
  await go(page, 'docks');
  await page.waitForFunction(() => window.__undertaken!.fight() !== null, undefined, { timeout: 60_000 });
  expect((await page.evaluate(() => window.__undertaken!.fight()))!.enemies.map(({ id }) => id).sort()).toEqual(['bruiser', 'rival']);
  expect(errors).toEqual([]);
});

test('the runabout goes out instead of the hearse, and the Docks are on the road', async ({ page }) => {
  const errors = await boot(page, 'kovar_parlor');
  await page.evaluate(() => {
    const now = window.__undertaken!.campaign();
    now.vehicle = 'runabout';
    now.inventory.push('runabout');
    now.missions.fresh_material = 'done';
  });
  await page.evaluate(() => window.__undertaken!.travel('old_quarter', 'garage_drive'));
  await page.waitForFunction(() => window.__undertaken!.state() === 'old_quarter' && window.__undertaken!.hearse() !== null, undefined, { timeout: 60_000 });
  await page.evaluate(() => window.__undertaken!.placeHearse(-63, -13.4, -Math.PI / 2));
  await page.keyboard.down('KeyW');
  await goOn(page, 'blackwater_hill');
  await page.keyboard.up('KeyW');
  await page.waitForFunction(() => window.__undertaken!.hearse() !== null, undefined, { timeout: 60_000 });
  await page.evaluate(() => window.__undertaken!.placeHearse(63, 29, Math.PI / 2));
  await page.keyboard.down('KeyW');
  await goOn(page, 'docks');
  await page.keyboard.up('KeyW');
  await page.waitForFunction(() => window.__undertaken!.hearse() !== null, undefined, { timeout: 60_000 });
  await page.evaluate(() => window.__undertaken!.placeHearse(-3, 37, Math.PI));
  await expect(page.locator('.prompt')).toContainText('quay', { timeout: 15_000 });
  await page.keyboard.press('KeyE');
  await pick(page, 'quay');
  expect((await state(page)).hearse.at).toBe('docks');
  expect(errors).toEqual([]);
});

for (const location of ['college_hill', 'ashcombe_mansion', 'merchants_row', 'docks', 'moll_warehouse', 'blackwater_hill', 'ashworth_grounds']) {
  test(`${location} loads clean and stays inside the mobile budgets`, async ({ page }) => {
    const errors = await boot(page, location);
    await nextFrames(page, 4);
    await page.evaluate(() => window.__undertaken!.stats());
    await nextFrames(page, 3);
    const stats = await page.evaluate(() => window.__undertaken!.stats());
    console.log(location, stats.drawCalls, 'draws', Math.round(stats.activeTriangles), 'tris');
    expect(stats.drawCalls).toBeLessThanOrEqual(150 * 1.1);
    expect(stats.activeTriangles).toBeLessThanOrEqual(150_000 * 1.1);
    expect(errors).toEqual([]);
  });
}
