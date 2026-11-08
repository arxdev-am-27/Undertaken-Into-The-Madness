import { defineConfig } from '@playwright/test';

const port = 4173;

export default defineConfig({
  testDir: 'tests/e2e',
  timeout: 90_000,
  workers: 1,
  reporter: 'list',
  use: {
    baseURL: `http://127.0.0.1:${port}/`,
    viewport: { width: 1280, height: 720 },
  },
  webServer: [
    {
      command: `vite preview --host 127.0.0.1 --port ${port} --strictPort`,
      port,
      reuseExistingServer: true,
    },
    {
      // The website, which `pnpm site` builds. site.spec.ts skips itself if it hasn't been built.
      command: 'mkdir -p ../website/dist && python3 -m http.server 4174 --bind 127.0.0.1 --directory ../website/dist',
      port: 4174,
      reuseExistingServer: true,
    },
  ],
  projects: [
    {
      name: 'chromium',
      use: { browserName: 'chromium', launchOptions: { args: ['--enable-unsafe-swiftshader', '--ignore-gpu-blocklist', '--js-flags=--expose-gc'] } },
    },
    {
      name: 'firefox',
      use: { browserName: 'firefox', launchOptions: { firefoxUserPrefs: { 'webgl.force-enabled': true, 'webgl.disabled': false } } },
    },
  ],
});
