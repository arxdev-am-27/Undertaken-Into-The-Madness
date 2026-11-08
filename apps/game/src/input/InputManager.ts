import type { EventBus } from '../core/EventBus';

export type InputSourceKind = 'keyboardMouse' | 'touch' | 'gamepad';

/** Actions for this frame, with no knowledge of which device produced them. */
export interface InputFrame {
  moveX: number;
  moveY: number;
  /** Camera deltas in radians. */
  lookX: number;
  lookY: number;
  sprint: boolean;
  /** True for the one frame a dodge was pressed. So too for the attacks, lock-on and weapon swap. */
  dodge: boolean;
  attack: boolean;
  heavy: boolean;
  lockOn: boolean;
  swapWeapon: boolean;
  crouch: boolean;
  lantern: boolean;
  hood: boolean;
  /** Held, unlike the rest. */
  block: boolean;
  source: InputSourceKind;
}

export type PressAction = 'dodge' | 'attack' | 'heavy' | 'lockOn' | 'swapWeapon' | 'crouch' | 'lantern' | 'hood';

export interface InputSource {
  poll(frame: InputFrame): void;
  dispose(): void;
}

export class InputManager {
  readonly frame: InputFrame = { moveX: 0, moveY: 0, lookX: 0, lookY: 0, sprint: false, dodge: false, attack: false, heavy: false, lockOn: false, swapWeapon: false, crouch: false, lantern: false, hood: false, block: false, source: 'keyboardMouse' };
  private readonly sources: InputSource[] = [];
  private readonly pressed = new Set<PressAction>();
  /** Held by an on-screen button. */
  blockHeld = false;
  /** A screen is open, so keys belong to it and not to the world. */
  locked = false;
  /** At the reins: triggers mean go and stop. */
  driving = false;

  constructor(private readonly bus: EventBus) {}

  add(source: InputSource): void {
    this.sources.push(source);
  }

  interact(): void {
    if (!this.locked) this.bus.emit('input:interact', {});
  }

  /** On-screen controls show only while touch is what's being used. */
  useDevice(source: InputSourceKind): void {
    if (source === this.frame.source) return;
    this.frame.source = source;
    this.bus.emit('input:device', { source });
  }

  press(action: PressAction): void {
    this.pressed.add(action);
  }

  update(): void {
    const { frame } = this;
    frame.moveX = 0;
    frame.moveY = 0;
    frame.lookX = 0;
    frame.lookY = 0;
    frame.sprint = false;
    for (const action of ['dodge', 'attack', 'heavy', 'lockOn', 'swapWeapon', 'crouch', 'lantern', 'hood'] as const) frame[action] = this.pressed.has(action);
    this.pressed.clear();
    frame.block = this.blockHeld;
    for (const source of this.sources) source.poll(frame);

    const length = Math.hypot(frame.moveX, frame.moveY);
    if (length > 1) {
      frame.moveX /= length;
      frame.moveY /= length;
    }
  }

  dispose(): void {
    this.sources.forEach((source) => source.dispose());
    this.sources.length = 0;
  }
}
