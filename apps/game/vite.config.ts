import { readFileSync } from 'node:fs';
import { defineConfig } from 'vite';

const { version } = JSON.parse(readFileSync(new URL('./package.json', import.meta.url), 'utf8')) as { version: string };

export default defineConfig({
  // Relative paths so the same build serves from /play and from the APK.
  base: './',
  define: { __APP_VERSION__: JSON.stringify(version) },
  build: {
    // Havok's WASM uses SIMD, so Chrome 91 is the oldest browser or Android WebView that can run the game.
    target: 'chrome91',
    chunkSizeWarningLimit: 4000,
  },
  // Havok locates its .wasm relative to its own module, which pre-bundling breaks.
  optimizeDeps: { exclude: ['@babylonjs/havok'] },
});
