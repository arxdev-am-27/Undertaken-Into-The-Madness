// Films Act I's places on a fixed clock: the Kovar corner, the attic, Merchants Row, College Hill, the Docks, the people, the hearse, the crew. Silent.
// Usage: node record-act1.mjs <base-url> <frames-dir> [fps]
import { mkdirSync } from 'node:fs';
import { join } from 'node:path';
import { chromium } from '@playwright/test';

const [baseUrl, framesDir, fpsArg = '24'] = process.argv.slice(2);
const fps = Number(fpsArg);
mkdirSync(framesDir, { recursive: true });

const browser = await chromium.launch({ args: ['--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
const page = await browser.newPage({ viewport: { width: 1280, height: 720 } });
page.on('pageerror', (error) => console.error('page error:', error.message));

await page.addInitScript(() => {
  let now = 0;
  let id = 0;
  let queue = [];
  const start = Date.now();
  performance.now = () => now;
  Date.now = () => start + now;
  window.requestAnimationFrame = (callback) => {
    queue.push([++id, callback]);
    return id;
  };
  window.cancelAnimationFrame = (handle) => {
    queue = queue.filter(([queued]) => queued !== handle);
  };
  window.__step = (ms) => {
    now += ms;
    const callbacks = queue;
    queue = [];
    for (const [, callback] of callbacks) callback(now);
  };
});

let frame = 0;
const step = () => page.evaluate((ms) => window.__step(ms), 1000 / fps);
async function film(seconds, each) {
  for (let i = 0; i < seconds * fps; i++) {
    await each?.(i);
    await step();
    await page.screenshot({ path: join(framesDir, `${String(frame).padStart(6, '0')}.jpg`), type: 'jpeg', quality: 90 });
    frame++;
  }
}
async function until(test) {
  for (let i = 0; i < 4000; i++) {
    await step();
    await page.waitForTimeout(10);
    if (await page.evaluate(test)) return;
  }
  throw new Error(`Timed out: ${test}`);
}
async function go(location) {
  void page.evaluate((id) => { void window.__undertaken.travel(id); }, location);
  await until(`window.__undertaken?.state() === '${location}'`);
  await film(0.1);
}

await page.goto(`${baseUrl}/?test&quality=high&seed=2&location=old_quarter`);
await until(`window.__undertaken?.state() === 'old_quarter'`);
await page.addStyleTag({ content: '.hint { display: none !important; }' });

async function walk(x, z, yaw, pitch, seconds, keys = ['KeyW']) {
  await page.evaluate(([a, b, c, d]) => {
    const hook = window.__undertaken;
    hook.teleport(a, 0.2, b);
    hook.look(c, d);
    hook.face(a + Math.sin(c), b + Math.cos(c));
  }, [x, z, yaw, pitch]);
  await until('window.__undertaken.player().grounded');
  for (const key of keys) await page.keyboard.down(key);
  await film(seconds);
  for (const key of keys) await page.keyboard.up(key);
}

await walk(3, -19, -0.42, -0.1, 4.5);
await walk(-3.6, 3, -2.6, -0.16, 3);
await go('kovar_house');
await walk(-18, -1.2, Math.PI, 0.06, 3);
await go('merchants_row');
await walk(1, 30, Math.PI, -0.08, 4);
await go('college_hill');
await walk(1, 16, -2.75, -0.2, 3);
await walk(1.5, -13, 1.3, -0.15, 3);
await go('ashcombe_mansion');
await walk(1.4, -1.6, Math.PI + 0.3, 0.05, 2.6);
await go('docks');
await walk(5, 22, -2.5, -0.1, 4.5);
await go('moll_warehouse');
await walk(0.4, -3, Math.PI, 0.04, 2.8);
await go('city_roads');
await page.evaluate(() => window.__undertaken.placeHearse(70, 28, Math.PI));
await page.keyboard.down('KeyW');
await film(4);
await page.keyboard.up('KeyW');
await page.evaluate(() => {
  const state = window.__undertaken.campaign();
  state.calendar.phase = 'night';
  state.flags.push('moll_defied');
  state.target = null;
});
await go('st_ambrose');
await walk(15, -55.5, 3.1, 0.04, 3);

console.log(`finished: ${frame} frames`);
await browser.close();
