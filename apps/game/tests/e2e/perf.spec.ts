import { expect, test } from '@playwright/test';
import { boot, nextFrames, place } from './helpers';

// Technical Architecture §7 mobile budgets. CI fails above budget + 10%.
const budget = { drawCalls: 150 * 1.1, triangles: 150_000 * 1.1 };

const path: [number, number, number, number][] = [
  [0, 0, 0, 0],
  [0, 0, 0, Math.PI],
  [0, 0, -28, 0],
  [0, 0, 28, Math.PI],
  [5, 0.15, 0, -Math.PI / 2],
  [-5, 0.15, 5, -Math.PI / 2],
  [9, 0.6, -8, -Math.PI / 2],
];

test('stays inside the mobile budgets along a camera path', async ({ page }, info) => {
  const errors = await boot(page);
  let peakDraws = 0;
  let peakTriangles = 0;
  for (const [x, y, z, yaw] of path) {
    await place(page, x, y, z, yaw);
    await page.evaluate(() => window.__undertaken!.stats());
    await nextFrames(page, 2);
    const stats = await page.evaluate(() => window.__undertaken!.stats());
    peakDraws = Math.max(peakDraws, stats.drawCalls);
    peakTriangles = Math.max(peakTriangles, stats.activeTriangles);
  }
  await info.attach('peaks', { body: JSON.stringify({ peakDraws, peakTriangles }) });
  console.log(`peak draw calls ${peakDraws}, peak triangles ${peakTriangles}`);
  expect(peakDraws).toBeGreaterThan(0);
  expect(peakDraws).toBeLessThanOrEqual(budget.drawCalls);
  expect(peakTriangles).toBeLessThanOrEqual(budget.triangles);
  expect(errors).toEqual([]);
});

for (const [location, spots] of Object.entries({
  old_quarter: [[0, 0.2, 30, Math.PI], [0, 0.2, 0, 0], [0, 0.2, -30, Math.PI]],
  kovar_parlor: [[0, 0, -2, Math.PI], [0, 0, -5, 0], [3, 0, -8, 0]],
  kovar_house: [[0, 0, -3, Math.PI], [3, 0, -14, 0], [-26, 0, -3, Math.PI], [32, 0, -5, Math.PI]],
  ashcombe: [[0, 0, -4, Math.PI], [7, 0, -9, Math.PI / 2], [-4, 0, -12, -Math.PI / 2]],
  st_ambrose: [[0, 0, -42, Math.PI], [12, 0, -62, 0]],
  // The college front, across the green to the cupola, back at the college, and down the street.
  college_hill: [[1, 0.2, 0, -Math.PI / 2], [-34, 0.3, -3, -Math.PI / 2], [-64, 0.3, -2, Math.PI / 2], [2, 0.2, 20, 0]],
  merchants_row: [[0, 0.2, -30, Math.PI], [0, 0.2, 0, 0]],
} as Record<string, [number, number, number, number][]>)) {
  test(`${location} stays inside the mobile budgets`, async ({ page }) => {
    const errors = await boot(page, location);
    let peakDraws = 0;
    let peakTriangles = 0;
    for (const [x, y, z, yaw] of spots) {
      await place(page, x, y, z, yaw);
      await page.evaluate(() => window.__undertaken!.stats());
      await nextFrames(page, 2);
      const stats = await page.evaluate(() => window.__undertaken!.stats());
      peakDraws = Math.max(peakDraws, stats.drawCalls);
      peakTriangles = Math.max(peakTriangles, stats.activeTriangles);
    }
    console.log(`${location}: peak draw calls ${peakDraws}, peak triangles ${peakTriangles}`);
    expect(peakDraws).toBeLessThanOrEqual(budget.drawCalls);
    expect(peakTriangles).toBeLessThanOrEqual(budget.triangles);
    expect(errors).toEqual([]);
  });
}

test('driving the Old Quarter stays inside the mobile budgets', async ({ page }) => {
  const errors = await boot(page, 'kovar_house');
  await page.evaluate(() => window.__undertaken!.travel('old_quarter', 'garage_drive'));
  await page.waitForFunction(() => window.__undertaken!.hearse() !== null, undefined, { timeout: 60_000 });
  let peakDraws = 0;
  let peakTriangles = 0;
  // Down High Street, along Wharf Lane, and up Hill Road.
  for (const [x, z, heading] of [[-1.9, 40, Math.PI], [-1.9, -20, 0], [-30, -13.4, -Math.PI / 2], [30, 9.6, Math.PI / 2]] as const) {
    await page.evaluate(([a, b, c]) => window.__undertaken!.placeHearse(a, b, c), [x, z, heading]);
    await page.evaluate(() => window.__undertaken!.stats());
    await nextFrames(page, 2);
    const stats = await page.evaluate(() => window.__undertaken!.stats());
    peakDraws = Math.max(peakDraws, stats.drawCalls);
    peakTriangles = Math.max(peakTriangles, stats.activeTriangles);
  }
  console.log(`old_quarter driving: peak draw calls ${peakDraws}, peak triangles ${peakTriangles}`);
  expect(peakDraws).toBeLessThanOrEqual(budget.drawCalls);
  expect(peakTriangles).toBeLessThanOrEqual(budget.triangles);
  expect(errors).toEqual([]);
});

test('re-entering the location returns to its baseline', async ({ page, browserName }) => {
  const errors = await boot(page);
  const sample = () =>
    page.evaluate(async () => {
      (window as Window & { gc?: () => void }).gc?.();
      await new Promise(requestAnimationFrame);
      const { meshes, materials, textures, heapBytes } = window.__undertaken!.stats();
      return { meshes, materials, textures, heapBytes };
    });

  const reenter = () => page.evaluate(() => window.__undertaken!.reenter());
  await reenter();
  await nextFrames(page, 5);
  const baseline = await sample();

  for (let i = 0; i < 6; i++) {
    await reenter();
    await nextFrames(page, 3);
  }
  const after = await sample();

  expect({ ...after, heapBytes: 0 }).toEqual({ ...baseline, heapBytes: 0 });
  if (browserName === 'chromium') expect(after.heapBytes).toBeLessThan(baseline.heapBytes + 8_000_000);
  expect(errors).toEqual([]);
});
