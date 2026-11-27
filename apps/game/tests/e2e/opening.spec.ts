import { expect, test } from '@playwright/test';
import { nextFrames, player, pick } from './helpers';

const budget = { drawCalls: 150 * 1.1, triangles: 150_000 * 1.1 };

async function collectErrors(page: import('@playwright/test').Page): Promise<string[]> {
  const errors: string[] = [];
  page.on('console', (message) => {
    if (message.type() === 'error') errors.push(message.text());
  });
  page.on('pageerror', (error) => errors.push(error.message));
  return errors;
}

test('the opening plays, skips into the parlor, and the door leads to the street and back', async ({ page }) => {
  test.setTimeout(150_000);
  const errors = await collectErrors(page);
  await page.goto('/?test&quality=low');
  await expect(page.locator('.cinematic-card')).toContainText('New Providence', { timeout: 60_000 });

  await expect(page.locator('.cinematic-caption')).toContainText('Aurelia', { timeout: 30_000 });
  await page.keyboard.press('Enter');
  await expect(page.locator('.cinematic')).toBeHidden({ timeout: 60_000 });

  await page.waitForFunction(() => window.__undertaken?.player !== undefined && window.__undertaken.state() === 'kovar_parlor', undefined, { timeout: 60_000 });
  await expect.poll(async () => (await player(page)).grounded, { timeout: 15_000 }).toBe(true);

  await page.evaluate(() => {
    window.__undertaken!.teleport(0, 0, -1.2);
    window.__undertaken!.look(0, 0.2);
  });
  await page.keyboard.down('KeyW');
  await page.waitForTimeout(300);
  await page.keyboard.up('KeyW');
  await expect(page.locator('.prompt')).toContainText('Step outside', { timeout: 15_000 });
  await page.keyboard.press('KeyE');
  await pick(page, 'Step outside');
  await page.waitForFunction(() => window.__undertaken!.state() === 'old_quarter', undefined, { timeout: 60_000 });

  await expect.poll(async () => (await player(page)).grounded, { timeout: 15_000 }).toBe(true);
  await nextFrames(page, 5);
  // You come out facing the street, so turn back to the door to see its prompt.
  await page.evaluate(() => window.__undertaken!.look(-Math.PI / 2, 0.2));
  await page.keyboard.down('KeyW');
  await page.waitForTimeout(250);
  await page.keyboard.up('KeyW');
  await expect(page.locator('.prompt')).toContainText('Enter Kovar', { timeout: 15_000 });
  expect(errors).toEqual([]);
});

for (const [location, spots] of [
  ['old_quarter', [[0, 0, 28, Math.PI], [0, 0, 0, Math.PI], [0, 0, -30, 0], [-3, 0.15, -1.5, -Math.PI / 2]]],
  ['kovar_parlor', [[0, 0, -1.5, Math.PI], [0, 0, -6, 0], [1.5, 0, -3.5, -Math.PI / 2]]],
  ['st_ambrose', [[0, 0, -40, Math.PI], [-12, 0, -60, 0], [14, 0, -70, Math.PI / 2], [-6, 0, -90, 0]]],
] as const) {
  test(`${location} stays inside the mobile budgets and returns to baseline`, async ({ page }) => {
    test.setTimeout(120_000);
    const errors = await collectErrors(page);
    await page.goto(`/?test&quality=low&location=${location}`);
    await page.waitForFunction(() => window.__undertaken?.state() !== undefined, undefined, { timeout: 60_000 });
    await expect.poll(async () => (await player(page)).grounded, { timeout: 15_000 }).toBe(true);

    let peakDraws = 0;
    let peakTriangles = 0;
    for (const [x, y, z, yaw] of spots) {
      await page.evaluate(([px, py, pz, cy]) => {
        window.__undertaken!.teleport(px!, py!, pz!);
        window.__undertaken!.look(cy!, 0.1);
      }, [x, y, z, yaw]);
      await page.evaluate(() => window.__undertaken!.stats());
      await nextFrames(page, 4);
      const stats = await page.evaluate(() => window.__undertaken!.stats());
      peakDraws = Math.max(peakDraws, stats.drawCalls);
      peakTriangles = Math.max(peakTriangles, stats.activeTriangles);
    }
    console.log(`${location}: peak draw calls ${peakDraws}, peak triangles ${peakTriangles}`);
    expect(peakDraws).toBeGreaterThan(0);
    expect(peakDraws).toBeLessThanOrEqual(budget.drawCalls);
    expect(peakTriangles).toBeLessThanOrEqual(budget.triangles);

    const count = () => page.evaluate(() => {
      const { meshes, materials, textures } = window.__undertaken!.stats();
      return { meshes, materials, textures };
    });
    await page.evaluate(() => window.__undertaken!.reenter());
    await nextFrames(page, 4);
    const baseline = await count();
    await page.evaluate(() => window.__undertaken!.reenter());
    await page.evaluate(() => window.__undertaken!.reenter());
    await nextFrames(page, 4);
    expect(await count()).toEqual(baseline);
    expect(errors).toEqual([]);
  });
}

test('the main menu offers settings and a credits roll with Poe in it', async ({ page }) => {
  const errors = await collectErrors(page);
  await page.goto('/?test&quality=low&sting');
  await page.getByRole('button', { name: 'Credits' }).click({ timeout: 60_000 });
  await expect(page.locator('.credits-roll')).toContainText('Edgar Allan Poe');
  await expect(page.locator('.credits-roll')).toContainText('Made with');
  await expect(page.locator('.credits-roll')).toContainText('Claude Code');
  await page.locator('.credits-roll').dispatchEvent('pointerdown');
  await expect(page.locator('.credits-roll')).toHaveCount(0);

  await page.getByRole('button', { name: 'Settings' }).click();
  await page.locator('.settings .panel-row', { hasText: 'Reduce motion' }).getByRole('button').click();
  await page.locator('.settings .panel-row', { hasText: 'Text size' }).getByRole('button').click();
  await page.locator('.settings .panel-row', { hasText: 'Lantern shutter' }).getByRole('button').click();
  await page.keyboard.press('KeyP');
  await expect(page.locator('.settings .panel-row', { hasText: 'Lantern shutter' }).getByRole('button')).toHaveText('P');
  await page.locator('.settings .panel-close').click();
  const stored = await page.evaluate(() => JSON.parse(localStorage.getItem('undertaken.settings') ?? '{}') as { reduceMotion: boolean; textScale: number; keys: { lantern: string } });
  expect(stored).toMatchObject({ reduceMotion: true, textScale: 1.2, keys: { lantern: 'KeyP' } });
  expect(errors).toEqual([]);
});
