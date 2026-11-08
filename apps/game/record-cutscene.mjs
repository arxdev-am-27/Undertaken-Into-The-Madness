// Renders the opening to a video on a fixed clock, so it comes out smooth however slowly this machine draws.
// Usage: node record-cutscene.mjs <base-url> <frames-dir> [fps] [max-frames]
import { mkdirSync } from 'node:fs';
import { join } from 'node:path';
import { chromium } from '@playwright/test';

const [baseUrl, framesDir, fpsArg = '30', maxArg = 'Infinity'] = process.argv.slice(2);
const fps = Number(fpsArg);
const maxFrames = Number(maxArg);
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

await page.goto(`${baseUrl}/?test&quality=high`);
await page.addStyleTag({ content: '.cinematic-skip { display: none !important; }' });

const step = 1000 / fps;
let frame = 0;
let started = false;
const began = Date.now();
for (;;) {
  const { shooting, playing } = await page.evaluate((ms) => {
    window.__step(ms);
    const player = window.__undertaken?.cutscene?.();
    return { shooting: Boolean(player?.shot), playing: Boolean(player) };
  }, step);
  started ||= playing;
  if ((started && !playing) || frame >= maxFrames) break;
  // Shots load behind black, so those steps are not filmed.
  if (!shooting) {
    await page.waitForTimeout(30);
    continue;
  }
  await page.screenshot({ path: join(framesDir, `${String(frame).padStart(6, '0')}.jpg`), type: 'jpeg', quality: 92 });
  frame++;
  if (frame % 150 === 0) console.log(`${frame} frames, ${Math.round((Date.now() - began) / 1000)} s`);
}
console.log(`finished: ${frame} frames in ${Math.round((Date.now() - began) / 1000)} s`);
await browser.close();
