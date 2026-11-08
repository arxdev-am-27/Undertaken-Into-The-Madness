import { Config } from '../core/Config';
import type { InputFrame, InputManager, InputSource, PressAction } from './InputManager';

/** Standard-mapping buttons. */
const A = 0;
const B = 1;
const LEFT_TRIGGER = 6;
const RIGHT_TRIGGER = 7;
const BACK = 8;
const START = 9;
const LEFT_STICK = 10;
const UP = 12;
const DOWN = 13;
const LEFT = 14;
const RIGHT = 15;
const PRESSES: readonly (readonly [number, PressAction])[] = [[B, 'dodge'], [2, 'attack'], [3, 'heavy'], [5, 'lockOn'], [11, 'lantern'], [UP, 'lantern'], [DOWN, 'swapWeapon'], [LEFT, 'hood'], [RIGHT, 'crouch']];
const GUARD = 4;
const DEAD_ZONE = 0.18;
const NUDGE_SECONDS = 0.22;

const shaped = (value: number) => (Math.abs(value) < DEAD_ZONE ? 0 : Math.sign(value) * ((Math.abs(value) - DEAD_ZONE) / (1 - DEAD_ZONE)));

export interface MenuNavigator {
  /** A menu or dialogue is up, so the pad moves through it rather than through the world. */
  active(): boolean;
  move(dx: number, dy: number): void;
  accept(): void;
  cancel(): void;
}

/** Any controller the browser sees: Bluetooth or USB, on a phone or on a desktop. */
export class Gamepad implements InputSource {
  private held: boolean[] = [];
  private nudged = 0;

  constructor(private readonly input: InputManager, private readonly interact: () => void, private readonly menu: MenuNavigator, private readonly ledger: () => void, private readonly settings: () => void) {}

  private pad(): globalThis.Gamepad | null {
    return navigator.getGamepads?.().find((pad) => pad?.connected) ?? null;
  }

  poll(frame: InputFrame): void {
    const pad = this.pad();
    if (!pad) return;
    const pressed = pad.buttons.map((button) => button.pressed);
    const down = (index: number) => pressed[index] === true && this.held[index] !== true;
    this.held = pressed;
    const now = performance.now() / 1000;
    const moveX = shaped(pad.axes[0] ?? 0);
    const moveY = shaped(pad.axes[1] ?? 0);
    const lookX = shaped(pad.axes[2] ?? 0);
    const lookY = shaped(pad.axes[3] ?? 0);
    if (pressed.some(Boolean) || moveX || moveY || lookX || lookY) this.input.useDevice('gamepad');

    if (this.menu.active()) {
      const dx = moveX > 0.5 || pressed[RIGHT] ? 1 : moveX < -0.5 || pressed[LEFT] ? -1 : 0;
      const dy = moveY > 0.5 || pressed[DOWN] ? 1 : moveY < -0.5 || pressed[UP] ? -1 : 0;
      if ((dx || dy) && now - this.nudged > NUDGE_SECONDS) {
        this.nudged = now;
        this.menu.move(dx, dy);
      }
      if (down(A)) this.menu.accept();
      if (down(B)) this.menu.cancel();
      return;
    }

    frame.moveX += moveX;
    frame.moveY -= moveY;
    frame.lookX += lookX * Config.input.padLookSpeed;
    frame.lookY += lookY * Config.input.padLookSpeed;
    const leftTrigger = pad.buttons[LEFT_TRIGGER]?.value ?? 0;
    const rightTrigger = pad.buttons[RIGHT_TRIGGER]?.value ?? 0;
    if (this.input.driving) {
      frame.moveY += rightTrigger;
      frame.block ||= leftTrigger > 0.3;
    } else {
      frame.sprint ||= rightTrigger > 0.3 || pressed[LEFT_STICK] === true;
      if (leftTrigger > 0.5 && this.held[LEFT_TRIGGER + 100] !== true) this.input.press('crouch');
      this.held[LEFT_TRIGGER + 100] = leftTrigger > 0.5;
    }
    frame.block ||= pressed[GUARD] === true;
    for (const [button, action] of PRESSES) if (down(button)) this.input.press(action);
    if (down(A)) this.interact();
    if (down(BACK)) this.ledger();
    if (down(START)) this.settings();
  }

  dispose(): void {}
}
