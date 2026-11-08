// Takes review screenshots in the real renderer. Usage: node tests/shoot.mjs <out-dir> <location> "x,z,yaw,pitch[,name[,phase]]" ...
import { mkdirSync } from 'node:fs';
import { join } from 'node:path';
import { chromium } from '@playwright/test';

const [out, location, ...views] = process.argv.slice(2);
mkdirSync(out, { recursive: true });
const browser = await chromium.launch({ args: ['--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
const page = await browser.newPage({ viewport: { width: 1280, height: 720 } });
page.on('pageerror', (error) => console.error('page error:', error.message));
page.on('console', (message) => { if (message.type() === 'error') console.error('console:', message.text()); });
await page.goto(`http://127.0.0.1:4173/?test&quality=high&seed=2&location=${location}`);
await page.waitForFunction(() => window.__undertaken?.state() !== undefined, undefined, { timeout: 90000 });
for (const view of views) {
  const [x, z, yaw, pitch, name = `${location}_${x}_${z}`, phase] = view.split(',');
  if (phase) {
    await page.evaluate(async (p) => { window.__undertaken.campaign().calendar.phase = p; await window.__undertaken.reenter(); }, phase);
    await page.waitForFunction(() => window.__undertaken?.state() !== undefined);
  }
  await page.evaluate(([px, pz, y, p]) => { const u = window.__undertaken; u.teleport(px, .3, pz); u.look(y, p); }, [Number(x), Number(z), Number(yaw), Number(pitch)]);
  await page.waitForTimeout(1500);
  await page.screenshot({ path: join(out, `${name}.jpg`), type: 'jpeg', quality: 88 });
  console.log(name, JSON.stringify(await page.evaluate(() => window.__undertaken.player())));
}
await browser.close();
