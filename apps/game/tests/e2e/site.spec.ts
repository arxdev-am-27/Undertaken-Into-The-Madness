import { createHash } from 'node:crypto';
import { existsSync, readFileSync } from 'node:fs';
import { expect, test } from '@playwright/test';

const site = 'http://127.0.0.1:4174';
const built = new URL('../../../website/dist/version.json', import.meta.url);

test.describe('website', () => {
  test.skip(!existsSync(built), 'Run pnpm site first');

  test('the landing page offers both ways to play, at desktop and phone widths', async ({ page }) => {
    for (const width of [1280, 360]) {
      await page.setViewportSize({ width, height: 700 });
      await page.goto(`${site}/`);
      await expect(page.getByRole('link', { name: 'Play in Browser' })).toBeVisible();
      await expect(page.getByRole('link', { name: 'Download APK' })).toBeVisible();
      const overflow = await page.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth);
      expect(overflow).toBeLessThanOrEqual(0);
    }
  });

  test('every page answers, with the Poe credit and no dead links', async ({ page, request }) => {
    for (const path of ['/', '/play/', '/download/', '/updates/', '/about/', '/version.json']) expect((await request.get(`${site}${path}`)).ok()).toBe(true);
    await page.goto(`${site}/about/`);
    await expect(page.locator('main')).toContainText('Edgar Allan Poe');
    await expect(page.locator('main')).toContainText('Made with');
    await expect(page.locator('main')).toContainText('Anderson C. Marcano');
  });

  test('the download page tells the truth about the file', async ({ page, request }) => {
    const version = JSON.parse(readFileSync(built, 'utf8')) as { file: string; sha256: string; size: number };
    await page.goto(`${site}/download/`);
    await expect(page.locator('main')).toContainText(version.sha256);
    await expect(page.locator('main')).toContainText('unknown apps');
    const file = await (await request.get(`${site}${version.file}`)).body();
    expect(file.length).toBe(version.size);
    expect(createHash('sha256').update(file).digest('hex')).toBe(version.sha256);
  });

  test('/play boots the game from the site, and keeps working offline after one visit', async ({ page, context, browserName }) => {
    test.skip(browserName !== 'chromium', 'Offline behaviour is the same code in every browser');
    test.setTimeout(150_000);
    await page.goto(`${site}/play/?test&quality=low&location=kovar_parlor`);
    await page.waitForFunction(() => window.__undertaken?.state() === 'kovar_parlor', undefined, { timeout: 90_000 });
    await page.evaluate(() => navigator.serviceWorker.ready);
    await page.reload();
    await page.waitForFunction(() => window.__undertaken?.state() === 'kovar_parlor', undefined, { timeout: 90_000 });
    await context.setOffline(true);
    await page.reload();
    await page.waitForFunction(() => window.__undertaken?.state() === 'kovar_parlor', undefined, { timeout: 90_000 });
    await context.setOffline(false);
  });
});
