// Scratch: films v0.4.0 on a fixed clock: College Hill and the green, Pike's scene, a lecture, and the traffic.
import { mkdirSync } from 'node:fs';
import { join } from 'node:path';
import { chromium } from '@playwright/test';
const [baseUrl, dir] = process.argv.slice(2);
const fps = 20;
mkdirSync(dir, { recursive: true });
const browser = await chromium.launch({ args: ['--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
const page = await browser.newPage({ viewport: { width: 1280, height: 720 } });
page.on('pageerror', (e) => console.error('page error:', e.message));
await page.addInitScript(() => {
  let now = 0, id = 0, queue = [];
  const start = Date.now();
  performance.now = () => now; Date.now = () => start + now;
  window.requestAnimationFrame = (cb) => { queue.push([++id, cb]); return id; };
  window.cancelAnimationFrame = (h) => { queue = queue.filter(([q]) => q !== h); };
  window.__step = (ms) => { now += ms; const c = queue; queue = []; for (const [, cb] of c) cb(now); };
});
let frame = 0;
const step = () => page.evaluate((m) => window.__step(m), 1000 / fps);
async function film(seconds) { for (let i = 0; i < seconds * fps; i++) { await step(); await page.screenshot({ path: join(dir, `${String(frame++).padStart(6, '0')}.jpg`), type: 'jpeg', quality: 88 }); } }
async function until(test) { for (let i = 0; i < 8000; i++) { await step(); await page.waitForTimeout(8); if (await page.evaluate(test)) return; } throw new Error(test); }
const go = async (location, phase) => {
  await page.evaluate(([l, p]) => { const u = window.__undertaken; const c = u.campaign(); c.calendar.phase = p; c.hour = { morning: 9, afternoon: 14, evening: 19, night: 23 }[p]; void u.travel(l); }, [location, phase]);
  await step();
  await until(`window.__undertaken.state() === '${location}' && window.__undertaken.player()?.grounded !== undefined`);
  for (let i = 0; i < 20; i++) await step();
};
const at = (x, z, yaw, pitch) => page.evaluate(([a, b, c, d]) => { const u = window.__undertaken; u.teleport(a, .2, b); u.look(c, d); }, [x, z, yaw, pitch]);
await page.goto(`${baseUrl}/?test&cutscenes&quality=high&seed=2&location=college_hill`);
await until(`window.__undertaken?.state() === 'college_hill'`);
await page.addStyleTag({ content: '.hint { display: none !important; }' });
for (let i = 0; i < 30; i++) await step();
await go('college_hill', 'afternoon');
// Up the street to the college front.
await at(1.5, 12, Math.PI, .02); await page.keyboard.down('KeyW'); await film(4); await page.keyboard.up('KeyW');
await at(-1.8, 2, -Math.PI / 2, -.18); await film(3.5);
// Through the gates onto the green.
await at(-3.6, -23.3, -Math.PI / 2, .04); await page.keyboard.down('KeyW'); await film(6); await page.keyboard.up('KeyW');
await at(-33, -3.2, -Math.PI / 2, -.05); await page.keyboard.down('KeyW'); await film(4); await page.keyboard.up('KeyW');
// Edmund Pike.
await page.evaluate(() => { const u = window.__undertaken; u.teleport(-44, .2, -2.9); u.face(-44, -3.8); });
for (let i = 0; i < 8; i++) await step();
await page.evaluate(() => window.dispatchEvent(new KeyboardEvent('keydown', { code: 'KeyE', key: 'e' })));
await until('window.__undertaken.cutscene() !== null');
await film(16);
await page.evaluate(() => document.querySelector('.cinematic-skip')?.click());
await until('window.__undertaken.cutscene() === null && window.__undertaken.state() === "college_hill"');
await page.evaluate(() => document.querySelectorAll('.dialogue').forEach((d) => d.remove()));
// A lecture.
await go('ashcombe', 'morning');
await page.evaluate(() => { const u = window.__undertaken; u.campaign().attended = false; u.teleport(7.2, .1, -9); u.face(8.4, -9); });
for (let i = 0; i < 8; i++) await step();
await page.evaluate(() => window.dispatchEvent(new KeyboardEvent('keydown', { code: 'KeyE', key: 'e' })));
await until('window.__undertaken.cutscene() !== null');
await film(14);
await page.evaluate(() => document.querySelector('.cinematic-skip')?.click());
await until('window.__undertaken.cutscene() === null');
// Traffic in the Old Quarter.
await go('old_quarter', 'afternoon');
await at(4.4, -6, Math.PI, .02); await film(6);
console.log('frames', frame);
await browser.close();
