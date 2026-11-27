import { expect } from '@playwright/test';
import type { Page } from '@playwright/test';

/** A campaign seed whose first night has a rival in the churchyard, which the fights expect. */
const SEED = 2;

/** Loads the game and fails the calling test later if anything reaches the console as an error. */
export async function boot(page: Page, location = 'test_street'): Promise<string[]> {
  const errors: string[] = [];
  page.on('console', (message) => {
    if (message.type() === 'error') errors.push(message.text());
  });
  page.on('pageerror', (error) => errors.push(error.message));
  await page.goto(`/?test&quality=low&seed=${SEED}&location=${location}`);
  await page.waitForFunction(() => window.__undertaken?.state() !== undefined, undefined, { timeout: 60_000 });
  return errors;
}

export const nextFrames = (page: Page, count: number) =>
  page.evaluate(async (frames) => {
    for (let i = 0; i < frames; i++) await new Promise(requestAnimationFrame);
  }, count);

export const player = (page: Page) => page.evaluate(() => window.__undertaken!.player());

/** Stands somewhere and turns to face a point, for interactions. */
export async function goTo(page: Page, x: number, z: number, faceX: number, faceZ: number) {
  await page.evaluate(([px, pz, fx, fz]) => {
    window.__undertaken!.teleport(px!, 0.05, pz!);
    window.__undertaken!.face(fx!, fz!);
  }, [x, z, faceX, faceZ]);
  await expect.poll(async () => (await player(page)).grounded, { timeout: 15_000 }).toBe(true);
  await nextFrames(page, 3);
}

export async function place(page: Page, x: number, y: number, z: number, yaw: number, pitch = 0.2) {
  await page.evaluate(([px, py, pz, cy, cp]) => {
    window.__undertaken!.teleport(px!, py!, pz!);
    window.__undertaken!.look(cy!, cp!);
  }, [x, y, z, yaw, pitch]);
  await expect.poll(async () => (await player(page)).grounded, { timeout: 15_000 }).toBe(true);
  await nextFrames(page, 2);
}

/** After Use: if several offers share the place, a box lists them, and this picks the one wanted. */
export async function pick(page: Page, offer: string): Promise<void> {
  const button = page.locator('.dialogue-choices button', { hasText: offer });
  if (await button.count()) await button.first().click();
}

/** At a street end the fog asks whether to go on: say yes, and wait for the next zone. */
export async function goOn(page: Page, to: string): Promise<void> {
  const yes = page.locator('.dialogue-choices button', { hasText: 'Go on to' });
  await expect(yes).toBeVisible({ timeout: 30_000 });
  await yes.click();
  await page.waitForFunction((id) => window.__undertaken!.state() === id, to, { timeout: 60_000 });
}
