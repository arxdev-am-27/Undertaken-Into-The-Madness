// Films the cloth lab on a fixed clock (smooth however slowly this machine draws).
// Usage: node lab-record.mjs <lab-url> <frames-dir> [fps] [seconds]
import { mkdirSync } from 'node:fs';
import { join } from 'node:path';
import { chromium } from '@playwright/test';

const [url, framesDir, fpsArg = '30', secondsArg] = process.argv.slice(2);
const fps = Number(fpsArg);
mkdirSync(framesDir, { recursive: true });
const browser = await chromium.launch({ args: ['--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
const page = await browser.newPage({ viewport: { width: 1280, height: 720 } });
page.on('pageerror', (error) => console.error('page error:', error.message));
page.on('console', (message) => { if (message.type() === 'error') console.error('console:', message.text()); });
await page.addInitScript(() => {
  let now = 0;
  let queue = [];
  let id = 0;
  performance.now = () => now;
  const start = Date.now();
  Date.now = () => start + now;
  window.requestAnimationFrame = (callback) => { queue.push([++id, callback]); return id; };
  window.cancelAnimationFrame = (handle) => { queue = queue.filter(([queued]) => queued !== handle); };
  window.__step = (ms) => { now += ms; const callbacks = queue; queue = []; for (const [, callback] of callbacks) callback(now); };
});
await page.goto(url);
for (let i = 0; i < 600; i++) {
  const ready = await page.evaluate(() => { window.__step(16); return window.__lab?.ready ?? false; });
  if (ready) break;
  await page.waitForTimeout(50);
}
const lab = await page.evaluate(() => window.__lab);
console.log('clips:', lab.clips.join(', '));
const seconds = Number(secondsArg ?? lab.total);
// The first step after loading would be a jump; start the clock clean.
for (let frame = 0; frame < seconds * fps; frame++) {
  await page.evaluate((ms) => window.__step(ms), 1000 / fps);
  await page.screenshot({ path: join(framesDir, `${String(frame).padStart(6, '0')}.jpg`), type: 'jpeg', quality: 92 });
}
await browser.close();
