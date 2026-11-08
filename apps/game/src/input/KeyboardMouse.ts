import { Config } from '../core/Config';
import { keyFor } from '../core/Settings';
import type { InputFrame, InputSource, PressAction } from './InputManager';

const PRESSES: readonly PressAction[] = ['dodge', 'attack', 'heavy', 'lockOn', 'swapWeapon', 'crouch', 'lantern', 'hood'];

export class KeyboardMouse implements InputSource {
  private readonly keys = new Set<string>();
  private deltaX = 0;
  private deltaY = 0;
  private readonly abort = new AbortController();

  constructor(private readonly canvas: HTMLCanvasElement, onInteract: () => void, press: (action: PressAction) => void) {
    const { signal } = this.abort;
    window.addEventListener('keydown', (event) => {
      this.keys.add(event.code);
      if (event.code === keyFor('interact') && !event.repeat) onInteract();
      const action = PRESSES.find((item) => keyFor(item) === event.code);
      if (action && !event.repeat) press(action);
      if (event.code === 'Tab') event.preventDefault();
    }, { signal });
    window.addEventListener('keyup', (event) => this.keys.delete(event.code), { signal });
    window.addEventListener('blur', () => this.keys.clear(), { signal });
    canvas.addEventListener('contextmenu', (event) => event.preventDefault(), { signal });
    canvas.addEventListener('pointerdown', (event) => {
      if (event.pointerType !== 'mouse') return;
      if (document.pointerLockElement === canvas) {
        press(event.button === 2 ? 'heavy' : 'attack');
        return;
      }
      // Some browsers return a promise here and reject it when the lock is refused.
      void Promise.resolve(canvas.requestPointerLock()).catch(() => undefined);
    }, { signal });
    document.addEventListener('mousemove', (event) => {
      if (document.pointerLockElement !== canvas) return;
      this.deltaX += event.movementX;
      this.deltaY += event.movementY;
    }, { signal });
  }

  poll(frame: InputFrame): void {
    const axis = (positive: string, negative: string, altPositive: string, altNegative: string) =>
      (this.keys.has(positive) || this.keys.has(altPositive) ? 1 : 0) - (this.keys.has(negative) || this.keys.has(altNegative) ? 1 : 0);
    const moveX = axis(keyFor('right'), keyFor('left'), 'ArrowRight', 'ArrowLeft');
    const moveY = axis(keyFor('forward'), keyFor('back'), 'ArrowUp', 'ArrowDown');

    frame.moveX += moveX;
    frame.moveY += moveY;
    frame.lookX += this.deltaX * Config.input.mouseSensitivity;
    frame.lookY += this.deltaY * Config.input.mouseSensitivity;
    frame.sprint ||= this.keys.has(keyFor('sprint')) || this.keys.has('ShiftRight');
    frame.block ||= this.keys.has(keyFor('guard'));
    this.deltaX = 0;
    this.deltaY = 0;
  }

  dispose(): void {
    this.abort.abort();
    if (document.pointerLockElement === this.canvas) document.exitPointerLock();
  }
}
