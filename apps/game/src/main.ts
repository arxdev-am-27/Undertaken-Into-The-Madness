import { Game } from './core/Game';
import { installTestHook } from './core/testHook';

/** On the site, the game keeps working offline. The APK bundles everything and needs none of this. */
function cacheForOffline(): void {
  if (!import.meta.env.PROD || !('serviceWorker' in navigator) || location.protocol !== 'https:' && location.hostname !== '127.0.0.1') return;
  if (!location.pathname.startsWith('/play')) return;
  navigator.serviceWorker.register(`./sw.js?v=${__APP_VERSION__}`).catch((error: unknown) => console.warn('Offline cache unavailable', error));
}

async function boot(): Promise<void> {
  const canvas = document.querySelector<HTMLCanvasElement>('#game');
  const ui = document.querySelector<HTMLElement>('#ui');
  if (!canvas || !ui) throw new Error('Page is missing #game or #ui');

  cacheForOffline();
  const game = new Game(canvas, ui);
  installTestHook(game);
  await game.start();
}

boot().catch((error: unknown) => {
  console.error(error);
  const message = document.createElement('p');
  message.className = 'boot-error';
  const detail = error instanceof Error ? error.message : String(error);
  message.textContent = detail.includes('CompileError')
    ? 'This device can\'t run the game yet. Update "Android System WebView" in the Play Store, then reopen it.'
    : `The game could not start: ${detail}`;
  document.body.append(message);
});
