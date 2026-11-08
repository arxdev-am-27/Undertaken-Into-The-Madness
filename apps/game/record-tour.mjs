// Films a short tour of play on a fixed clock: conversation, parlor, churchyard, the road. Silent.
// Usage: node record-tour.mjs <base-url> <frames-dir> [fps]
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

await page.goto(`${baseUrl}/?test&quality=high&seed=2&story`);
await until(`window.__undertaken?.state() === 'kovar_parlor'`);
await page.addStyleTag({ content: '.hint { display: none !important; }' });

// Tobias, the raven's door, and the bolt.
await page.evaluate(() => {
  const hook = window.__undertaken;
  hook.teleport(0, 0.05, -1.8);
  hook.look(Math.PI, 0.14);
  hook.campaign().story = { mission: 'three_days_grace', step: 1 };
  hook.campaign().flags.push('wren_offer');
});
await until('window.__undertaken.player().grounded');
await page.keyboard.down('KeyW');
await film(1.2);
await page.keyboard.up('KeyW');
await film(0.4);
await page.evaluate(() => {
  const hook = window.__undertaken;
  hook.teleport(0.4, 0.05, -2.6);
  hook.face(0.4, -3.6);
  hook.look(Math.PI, 0.1);
});
await film(0.8);
await page.keyboard.press('KeyE');
for (let line = 0; line < 8; line++) {
  await film(1.9);
  await page.keyboard.press('Space');
}
await film(0.5);

// The churchyard by night.
await page.evaluate(() => {
  const state = window.__undertaken.campaign();
  state.calendar.phase = 'night';
  state.target = 'rusk';
  state.story = { mission: 'st_ambrose', step: 1 };
});
await go('st_ambrose');
await page.evaluate(() => {
  const hook = window.__undertaken;
  hook.teleport(16.4, 0.05, -52);
  hook.face(19.2, -52);
  hook.look(Math.PI / 2 + 0.3, 0.2);
});
await until('window.__undertaken.player().grounded');
await page.keyboard.press('KeyC');
await page.keyboard.down('KeyD');
await film(2.5);
await page.keyboard.up('KeyD');
await page.evaluate(() => window.__undertaken.face(19.6, -52));
await film(0.3);
await page.keyboard.press('KeyE');
await film(6);

// The hearse, and the rider.
await page.evaluate(() => {
  const state = window.__undertaken.campaign();
  state.hearse.cargo = true;
  state.hearse.at = 'home';
});
await go('city_roads');
await page.evaluate(() => window.__undertaken.placeHearse(70, 28, Math.PI));
await page.keyboard.down('KeyW');
await film(5);
await page.keyboard.down('KeyD');
await film(1.4);
await page.keyboard.up('KeyD');
await film(4);
await page.keyboard.up('KeyW');

console.log(`finished: ${frame} frames`);
await browser.close();
