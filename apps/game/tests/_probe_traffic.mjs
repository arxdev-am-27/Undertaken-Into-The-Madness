import { chromium } from '@playwright/test';
const [out, loc, which = 'street_0', offset = '3', ahead = '0'] = process.argv.slice(2);
const browser = await chromium.launch({ args: ['--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
const page = await browser.newPage({ viewport: { width: 960, height: 540 } });
page.on('pageerror', (e) => console.error('page error:', e.message));
page.on('console', (m) => { if (m.type() === 'error') console.error('console:', m.text()); });
await page.goto(`http://127.0.0.1:4173/?test&quality=high&seed=2&location=${loc}`);
await page.waitForFunction(() => window.__undertaken?.state() !== undefined, undefined, { timeout: 90000 });
await page.waitForTimeout(4000);
const v = await page.evaluate((w) => { const n = window.__undertaken.scene().getTransformNodeByName(w); return n && { x: n.position.x, z: n.position.z, r: n.rotation.y }; }, which);
console.log(JSON.stringify(v));
await page.evaluate(([v, off, ah]) => { const u = window.__undertaken; const side = v.x > 0 ? 1 : -1; u.teleport(v.x + side * off, .3, v.z + ah); u.look(side > 0 ? -Math.PI / 2 : Math.PI / 2, 0.1); }, [v, +offset, +ahead]);
for (let i = 0; i < 6; i++) {
  await page.screenshot({ path: `${out}/t${i}.jpg`, type: 'jpeg', quality: 80 });
  await page.waitForTimeout(150);
}
await browser.close();
