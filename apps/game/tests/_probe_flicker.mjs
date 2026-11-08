import { chromium } from '@playwright/test';
const [out, loc, x, z, yaw, pitch, quality = 'high'] = process.argv.slice(2);
const browser = await chromium.launch({ args: ['--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
const page = await browser.newPage({ viewport: { width: 1280, height: 720 } });
await page.goto(`http://127.0.0.1:4173/?test&quality=${quality}&seed=2&location=${loc}`);
await page.waitForFunction(() => window.__undertaken?.state() !== undefined, undefined, { timeout: 90000 });
for (let i = 0; i < 5; i++) {
  await page.evaluate(([px, pz, y, p]) => { const u = window.__undertaken; u.teleport(px, .3, pz); u.look(y, p); }, [+x + i * 0.04, +z + i * 0.03, +yaw, +pitch]);
  await page.waitForTimeout(900);
  await page.screenshot({ path: `${out}/f${i}.png` });
}
await browser.close();
