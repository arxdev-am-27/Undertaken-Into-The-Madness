import { expect, test } from '@playwright/test';
import type { Page } from '@playwright/test';
import { boot, goTo, place, pick } from './helpers';

const state = (page: Page) => page.evaluate(() => window.__undertaken!.campaign());
const go = async (page: Page, location: string) => {
  await page.evaluate((id) => { void window.__undertaken!.travel(id); }, location);
  await page.waitForFunction((id) => window.__undertaken!.state() === id, location, { timeout: 60_000 });
};

async function talkThrough(page: Page) {
  const box = page.locator('.dialogue');
  await expect(box).toBeVisible({ timeout: 10_000 });
  for (let guard = 0; guard < 30 && (await box.isVisible()); guard++) {
    const choices = page.locator('.dialogue-choices button');
    if ((await choices.count()) > 0) await choices.first().click();
    else await box.click();
    await page.waitForTimeout(20);
  }
  await expect(box).toBeHidden();
}

test('Edmund Pike on the green: his pawned case from Marsh\'s, and the bone saw for it', async ({ page }) => {
  test.setTimeout(180_000);
  const errors = await boot(page, 'college_hill');
  // Debug entry hands Anselm a saw for the fights; this errand is the real way to get one.
  await page.evaluate(() => {
    const game = window.__undertaken!.campaign();
    game.inventory = game.inventory.filter((item) => item !== 'saw');
    game.money = 5;
  });
  await goTo(page, -44, -1.8, -44, -2.9);
  await expect(page.locator('.prompt')).toContainText('student on the bench', { timeout: 15_000 });
  await page.keyboard.press('KeyE');
  await pick(page, 'student on the bench');
  await talkThrough(page);
  expect((await state(page)).flags).toEqual(expect.arrayContaining(['pike_met', 'pike_asked']));

  await go(page, 'merchants_row');
  await goTo(page, 4.0, -3.4, 5.1, -3.4);
  await expect(page.locator('.prompt')).toContainText('Pike\'s ticket', { timeout: 15_000 });
  await page.keyboard.press('KeyE');
  await pick(page, 'Pike\'s ticket');
  await expect.poll(async () => (await state(page)).flags, { timeout: 10_000 }).toContain('pike_case');
  expect((await state(page)).money).toBe(3);

  await go(page, 'college_hill');
  await goTo(page, -44, -1.8, -44, -2.9);
  await expect(page.locator('.prompt')).toContainText('father\'s case', { timeout: 15_000 });
  await page.keyboard.press('KeyE');
  await pick(page, 'father\'s case');
  await expect.poll(async () => (await state(page)).inventory, { timeout: 10_000 }).toContain('saw');
  await expect(page.locator('.banner')).toContainText('Amputation saw', { timeout: 10_000 });
  expect(errors).toEqual([]);
});

test('the green is reached through the gates off the street, and has students on it by day', async ({ page }) => {
  test.setTimeout(120_000);
  const errors = await boot(page, 'college_hill');
  // From the pavement, through the gates and along the passage, onto the green, on foot.
  await place(page, -4.4, 0.2, -23.3, -Math.PI / 2, 0.1);
  await page.keyboard.down('KeyW');
  await expect.poll(async () => (await page.evaluate(() => window.__undertaken!.player())).x, { timeout: 30_000 }).toBeLessThan(-26);
  await page.keyboard.up('KeyW');
  const extras = await page.evaluate(() => window.__undertaken!.scene()!.transformNodes.filter((node) => node.name.startsWith('extra_')).length);
  expect(extras).toBeGreaterThanOrEqual(6);
  expect(errors).toEqual([]);
});

test('Tobias\'s card lists every control, and Settings opens it again', async ({ page }) => {
  test.setTimeout(60_000);
  const errors = await boot(page, 'kovar_parlor');
  await page.evaluate(() => window.__undertaken!.openScreen('controls'));
  const card = page.locator('.panel.controls');
  await expect(card).toBeVisible();
  for (const name of ['Dodge', 'Ledger', 'Lantern', 'Suspicion', 'False floor']) await expect(card).toContainText(name);
  await expect(card.locator('kbd').first()).toBeVisible();
  await card.locator('.panel-close').click();
  await expect(card).toBeHidden();
  expect(errors).toEqual([]);
});

test('a lecture plays in the theatre, full of students, then the morning is spent', async ({ page }) => {
  test.setTimeout(150_000);
  const errors: string[] = [];
  page.on('pageerror', (error) => errors.push(error.message));
  page.on('console', (message) => { if (message.type() === 'error') errors.push(message.text()); });
  await page.goto('/?test&cutscenes&quality=low&seed=2&location=ashcombe');
  await page.waitForFunction(() => window.__undertaken?.state() === 'ashcombe', undefined, { timeout: 60_000 });
  const before = (await state(page)).calendar.phase;
  await goTo(page, 7.2, -9, 8.4, -9);
  await expect(page.locator('.prompt')).toContainText('Attend the lecture', { timeout: 15_000 });
  await page.keyboard.press('KeyE');
  await pick(page, 'Attend the lecture');
  await expect(page.locator('.cinematic-card')).toContainText('Anatomy', { timeout: 30_000 });
  await expect(page.locator('.cinematic-caption')).toBeVisible({ timeout: 15_000 });
  const crowd = await page.evaluate(() => window.__undertaken!.scene()!.transformNodes.filter((node) => node.name.startsWith('extra_')).length);
  expect(crowd).toBeGreaterThanOrEqual(10);
  await page.locator('.cinematic-skip').click();
  await page.waitForFunction(() => window.__undertaken!.state() === 'ashcombe' && window.__undertaken!.cutscene() === null, undefined, { timeout: 60_000 });
  await expect.poll(async () => (await state(page)).calendar.phase, { timeout: 15_000 }).not.toBe(before);
  expect((await state(page)).attended).toBe(true);
  expect(errors).toEqual([]);
});
