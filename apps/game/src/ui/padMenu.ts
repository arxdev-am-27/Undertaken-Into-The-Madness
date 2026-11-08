import type { InputManager } from '../input/InputManager';
import type { MenuNavigator } from '../input/Gamepad';

const TARGETS = 'button:not([disabled]), input, select, a[href]';
const OPEN = '.start-screen, .credits-roll, .settings-screen:not([hidden]), .game-over';

const visible = (element: HTMLElement) => {
  const box = element.getBoundingClientRect();
  return box.width > 0 && box.height > 0 && getComputedStyle(element).visibility !== 'hidden' && !element.closest('[hidden]');
};

function targets(): HTMLElement[] {
  const dialogue = document.querySelector<HTMLElement>('.dialogue:not([hidden]) .dialogue-choices');
  const scope = dialogue?.childElementCount ? dialogue : document;
  // A menu's own controls, never the on-screen buttons left behind it.
  return [...scope.querySelectorAll<HTMLElement>(TARGETS)].filter((element) => visible(element) && !element.closest('#ui > button, .ledger-button') && !/\b(action|dodge|combat|hood|ledger)-button\b/.test(element.className));
}

function press(key: string): void {
  window.dispatchEvent(new KeyboardEvent('keydown', { code: key, key, bubbles: true }));
}

/** Moves focus between whatever buttons a screen shows, nearest in the direction pushed. */
export function padMenu(input: InputManager): MenuNavigator {
  return {
    // Some of these stay in the page, hidden, between uses.
    active: () => input.locked || document.body.classList.contains('in-cutscene') || [...document.querySelectorAll<HTMLElement>(OPEN)].some(visible),
    move(dx, dy) {
      const items = targets();
      const current = document.activeElement as HTMLElement | null;
      if (!current || !items.includes(current)) {
        items[0]?.focus();
        return;
      }
      const from = current.getBoundingClientRect();
      let best: HTMLElement | null = null;
      let bestScore = Infinity;
      for (const item of items) {
        if (item === current) continue;
        const to = item.getBoundingClientRect();
        const x = to.left + to.width / 2 - (from.left + from.width / 2);
        const y = to.top + to.height / 2 - (from.top + from.height / 2);
        if (x * dx + y * dy <= 0) continue;
        const score = Math.hypot(x, y) + (dx ? Math.abs(y) : Math.abs(x)) * 2;
        if (score < bestScore) {
          best = item;
          bestScore = score;
        }
      }
      best?.focus();
      best?.scrollIntoView({ block: 'nearest' });
    },
    accept() {
      const current = document.activeElement as HTMLElement | null;
      if (current && targets().includes(current)) current.click();
      else if (targets().length && !document.querySelector('.dialogue:not([hidden])')) targets()[0]!.focus();
      else press('Space');
    },
    cancel: () => press('Escape'),
  };
}
