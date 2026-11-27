// Photographs each zone from where people arrive in it, for the blurred view of it hung in the fog at the street end that
// leads there. Usage: node tests/vistas.mjs <raw-dir>, against a running preview on :4173; then blur with
// art/tools/blur_vistas.py into apps/game/public/assets/vistas.
import { mkdirSync } from 'node:fs';
import { join } from 'node:path';
import { chromium } from '@playwright/test';

const [out] = process.argv.slice(2);
mkdirSync(out, { recursive: true });
// Zone, and the neighbours people arrive from (the far side of each fog).
// The headings match `ARRIVALS` in src/vehicles/Roads.ts: the way into the zone from that side.
const PI = Math.PI;
const ARRIVALS = {
  old_quarter: { merchants_row: PI, blackwater_hill: PI / 2 },
  merchants_row: { old_quarter: 0, college_hill: PI },
  college_hill: { merchants_row: 0 },
  docks: { blackwater_hill: PI },
  blackwater_hill: { old_quarter: PI, docks: -PI / 2, ashworth_grounds: 0 },
  ashworth_grounds: { blackwater_hill: PI },
};
const browser = await chromium.launch({ args: ['--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
const page = await browser.newPage({ viewport: { width: 960, height: 600 } });
page.on('pageerror', (error) => console.error('page error:', error.message));
for (const [zone, from] of Object.entries(ARRIVALS)) {
  await page.goto(`http://127.0.0.1:4173/?test&quality=high&seed=2&location=${zone}`);
  await page.waitForFunction(() => window.__undertaken?.state() !== undefined, undefined, { timeout: 90000 });
  for (const [neighbour, heading] of Object.entries(from)) {
    await page.evaluate(async ([z, n]) => {
      window.__undertaken.campaign().calendar.phase = 'afternoon';
      await window.__undertaken.travel(z, `walk:${n}`);
    }, [zone, neighbour]);
    await page.waitForFunction(() => window.__undertaken?.player()?.grounded, undefined, { timeout: 60000 });
    await page.evaluate((yaw) => {
      const u = window.__undertaken;
      u.hidePlayer();
      u.look(yaw, 0.02);
      document.getElementById('ui').style.display = 'none';
    }, heading);
    await page.waitForTimeout(2500);
    // Seen from the neighbour's side: the file is named for the fog it hangs in.
    await page.screenshot({ path: join(out, `${neighbour}_${zone}.png`) });
    await page.evaluate(() => { document.getElementById('ui').style.display = ''; });
    console.log(`${neighbour} -> ${zone}`);
  }
}
await browser.close();
