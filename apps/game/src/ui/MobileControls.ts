import { Config } from '../core/Config';
import type { EventBus } from '../core/EventBus';
import type { InputManager, PressAction } from '../input/InputManager';
import type { StickView } from '../input/Touch';
import { iconUrl } from './icons';

const COMBAT_BUTTONS: [string, string, string, PressAction][] = [
  ['Strike', 'attack', 'swords', 'attack'],
  ['Heavy', 'heavy', 'axe', 'heavy'],
  ['Lock', 'lock', 'lock', 'lockOn'],
  ['Swap', 'swap', 'slots', 'swapWeapon'],
  ['Crouch', 'crouch', 'crouch', 'crouch'],
  ['Lantern', 'lantern', 'lantern', 'lantern'],
];

export class MobileControls implements StickView {
  private readonly base = document.createElement('div');
  private readonly knob = document.createElement('div');
  private readonly action = document.createElement('button');
  private readonly dodge = document.createElement('button');
  private readonly unsubscribe: () => void;

  constructor(parent: HTMLElement, bus: EventBus, input: InputManager, onInteract: () => void) {
    const size = Config.touch.stickRadius * 2;
    this.base.className = 'stick';
    this.base.style.width = this.base.style.height = `${size}px`;
    this.knob.className = 'stick-knob';
    this.base.append(this.knob);

    this.action.hidden = true;
    this.decorate(this.action, 'action-button', 'hand', 'Use');
    this.action.addEventListener('pointerdown', (event) => {
      event.preventDefault();
      onInteract();
    });

    this.decorate(this.dodge, 'dodge-button', 'sprint', 'Dodge');
    this.dodge.addEventListener('pointerdown', (event) => {
      event.preventDefault();
      input.press('dodge');
    });

    parent.append(this.base, this.action, this.dodge);
    const pressing = (label: string, className: string, icon: string, action: PressAction) => {
      const button = this.addButton(parent, label, className, icon);
      button.addEventListener('pointerdown', (event) => {
        event.preventDefault();
        input.press(action);
      });
    };
    for (const [label, name, icon, action] of COMBAT_BUTTONS) pressing(label, `combat-button ${name}`, icon, action);
    const ledger = this.addButton(parent, 'Ledger', 'ledger-button', 'journal');
    ledger.addEventListener('click', () => bus.emit('screen:open', { id: 'ledger' }));
    pressing('Hood', 'hood-button', 'eye', 'hood');
    pressing('False floor', 'drive-button cargo', 'bag', 'hood');
    this.hold(this.addButton(parent, 'Guard', 'combat-button guard', 'fist'), input);
    this.hold(this.addButton(parent, 'Brake', 'drive-button brake', 'cancel'), input);
    this.hideStick();
    this.unsubscribe = bus.on('interact:focus', ({ prompt }) => {
      this.action.hidden = prompt === null;
      this.action.setAttribute('aria-label', prompt ?? 'Use');
    });
  }

  private decorate(button: HTMLButtonElement, className: string, icon: string, label: string): void {
    button.type = 'button';
    button.className = `ui-icon ${className}`;
    button.style.backgroundImage = iconUrl(icon);
    button.textContent = label;
    button.setAttribute('aria-label', label);
  }

  private addButton(parent: HTMLElement, label: string, className: string, icon: string): HTMLButtonElement {
    const button = document.createElement('button');
    this.decorate(button, className, icon, label);
    parent.append(button);
    return button;
  }

  /** Guarding and braking last as long as the thumb stays down. */
  private hold(button: HTMLButtonElement, input: InputManager): void {
    button.addEventListener('pointerdown', (event) => {
      event.preventDefault();
      input.blockHeld = true;
    });
    for (const release of ['pointerup', 'pointercancel', 'pointerleave']) {
      button.addEventListener(release, () => {
        input.blockHeld = false;
      });
    }
  }

  showStick(x: number, y: number): void {
    this.base.classList.add('active');
    this.base.style.left = `${x}px`;
    this.base.style.top = `${y}px`;
    this.base.style.bottom = 'auto';
    this.moveStick(0, 0, false);
  }

  moveStick(dx: number, dy: number, sprinting: boolean): void {
    const { stickRadius } = Config.touch;
    const distance = Math.hypot(dx, dy);
    const scale = distance > stickRadius ? stickRadius / distance : 1;
    this.knob.style.transform = `translate(calc(-50% + ${dx * scale}px), calc(-50% + ${dy * scale}px))`;
    this.knob.classList.toggle('sprinting', sprinting);
  }

  /** Rests at the lower left so players can see where to put their thumb. */
  hideStick(): void {
    this.base.classList.remove('active');
    this.base.style.left = `calc(max(env(safe-area-inset-left), 20px) + ${Config.touch.stickRadius + 28}px)`;
    this.base.style.top = 'auto';
    this.base.style.bottom = `${Config.touch.stickRadius + 8}px`;
    this.moveStick(0, 0, false);
  }

  dispose(): void {
    this.unsubscribe();
  }
}
