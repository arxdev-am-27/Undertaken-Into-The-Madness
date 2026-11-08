import { expect, test } from '@playwright/test';
import { boot, nextFrames, place } from './helpers';

type Spot = [string, number, number, number];

// Spots where a third-person camera normally fails: walls behind, corners, tight rooms, low cover.
const locations: Record<string, Spot[]> = {
  test_street: [
    ['open road', 0, 0, 0],
    ['against a facade', 6.1, 0.15, 10],
    ['dead-end alley', -11.8, 0.15, 5],
    ['alley mouth', -6.8, 0.15, 5],
    ['in the room corner', 10.5, 0.6, -9.5],
    ['in the room, by the door', 7.5, 0.6, -6.5],
    ['under the arch', 0, 0, -18.2],
    ['beside the arch pier', 3.5, 0, -17.2],
    ['on the steps', 5.95, 0.45, -8],
    ['by a lamp post', 4.5, 0.15, 8.4],
    ['on the dock edge', 6.1, 1.2, 27.5],
    ['end of the street', 0, 0, 31.4],
  ],
  old_quarter: [
    ['open road', 0, 0, 0],
    ['against the west shops', 5, 0.15, 20],
    ['against the east terrace', -5, 0.15, -10],
    ['Kovar doorway', -4.9, 0.15, -1.5],
    ['alley mouth', 5.7, 0.15, 11.2],
    ['alley dead end', 12.6, 0.15, 11.2],
    ['by the barrels', 4.3, 0.15, 18.6],
    ['by a lamp post', -3.5, 0, 28],
    ['warehouse corner', 5, 0.15, 37.4],
    ['warehouse doors', 0, 0, 37.4],
    ['church fence', 0, 0, -37],
  ],
  st_ambrose: [
    ['just inside the gate', 0, 0, -40],
    ['against the tower', -2, 0, -49.7],
    ['along the nave', 4.3, 0, -68],
    ['by the watch-house', -22, 0, -49],
    ['by the bell post', -19.6, 0, -49],
    ['against the east wall', -30, 0, -70],
    ['against the west wall', 26, 0, -60],
    ['among the stones', 15, 0, -66],
    ['mausoleum door', 18, 0, -85.6],
    ['north wall corner', 26, 0, -95],
  ],
  kovar_parlor: [
    ['by the street door', 0, 0, -0.8],
    ['room centre', 0, 0, -5],
    ['corner by the door, coffin side', 5.8, 0, -0.5],
    ['corner by the door, hearth side', -5.8, 0, -0.9],
    ['far corner, desk side', -5.8, 0, -9.5],
    ['beside the hearth', -5.3, 0, -3.8],
    ['beside the coffins', 4, 0, -3.9],
    ['by the cellar door', 0.7, 0, -8.8],
  ],
};

for (const [location, spots] of Object.entries(locations)) {
  test(`camera stays out of colliders from every angle in ${location}`, async ({ page }) => {
    test.setTimeout(240_000);
    const errors = await boot(page, location);
    const failures: string[] = [];

    for (const [name, x, y, z] of spots) {
      await place(page, x, y, z, 0);
      for (let yaw = 0; yaw < Math.PI * 2; yaw += Math.PI / 4) {
        for (const pitch of [-0.6, 0, 1.0]) {
          await page.evaluate(([cy, cp]) => window.__undertaken!.look(cy!, cp!), [yaw, pitch]);
          await nextFrames(page, 2);
          const clipping = await page.evaluate(() => window.__undertaken!.cameraClipping());
          if (clipping) failures.push(`${name} yaw ${yaw.toFixed(2)} pitch ${pitch}`);
        }
      }
    }
    expect(failures).toEqual([]);
    expect(errors).toEqual([]);
  });
}
