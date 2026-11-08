import type { EventBus } from '../core/EventBus';
import { bindKey, DEFAULT_KEYS, keyFor, saveSettings, settings } from '../core/Settings';
import type { KeyAction } from '../core/Settings';
import type { Quality } from '../render/Quality';
import { Panel } from './Panel';

const LABELS: Record<KeyAction, string> = {
  forward: 'Forward', back: 'Back', left: 'Left', right: 'Right', sprint: 'Sprint', interact: 'Interact', dodge: 'Dodge, brake', attack: 'Strike, fire', heavy: 'Heavy strike',
  guard: 'Guard', lockOn: 'Lock on', swapWeapon: 'Swap weapon', crouch: 'Crouch', lantern: 'Lantern shutter', hood: 'Hood, hide cargo', ledger: 'Ledger',
};

const keyName = (code: string) => code.replace(/^Key|^Digit/, '').replace(/Left$/, '');

export class SettingsScreen extends Panel {
  private capturing: KeyAction | null = null;

  constructor(parent: HTMLElement, bus: EventBus, private readonly quality: Quality, private readonly onChange: () => void) {
    super(parent, bus, 'settings');
    window.addEventListener('keydown', (event) => {
      if (!this.capturing) return;
      event.preventDefault();
      event.stopPropagation();
      bindKey(settings, this.capturing, event.code);
      this.capturing = null;
      saveSettings();
      this.render();
    }, { capture: true });
  }

  open(): void {
    this.render();
    this.show();
  }

  private slider(label: string, value: number, use: (value: number) => void): void {
    const row = document.createElement('label');
    row.className = 'panel-row';
    row.textContent = label;
    const input = document.createElement('input');
    input.type = 'range';
    input.min = '0';
    input.max = '1';
    input.step = '0.05';
    input.value = String(value);
    input.addEventListener('input', () => use(Number(input.value)));
    row.append(input);
    this.sheet.append(row);
  }

  private toggle(label: string, detail: string, on: boolean, use: (on: boolean) => void): void {
    this.row(label, detail, on ? 'On' : 'Off', () => {
      use(!on);
      this.changed();
    });
  }

  private changed(): void {
    saveSettings();
    this.onChange();
    this.render();
  }

  private render(): void {
    this.sheet.replaceChildren();
    this.heading('Settings');
    this.row('How things work', 'Every button, key and gauge, as Tobias wrote it out.', 'Read', () => {
      this.close();
      this.bus.emit('screen:open', { id: 'controls' });
    });
    this.slider('Sound effects', settings.sfx, (value) => {
      settings.sfx = value;
      saveSettings();
      this.onChange();
    });
    this.slider('Ambience', settings.ambience, (value) => {
      settings.ambience = value;
      saveSettings();
      this.onChange();
    });
    this.row('Picture quality', 'Lower runs smoother on older phones.', this.quality.name, () => {
      this.quality.cycle();
      this.render();
    });
    this.row('Text size', 'Dialogue, objectives and menus.', `${Math.round(settings.textScale * 100)}%`, () => {
      settings.textScale = settings.textScale >= 1.4 ? 1 : Math.round((settings.textScale + 0.2) * 10) / 10;
      this.changed();
    });
    this.toggle('Reduce motion', 'No camera shake.', settings.reduceMotion, (on) => {
      settings.reduceMotion = on;
    });
    this.toggle('Reduce flashes', 'No flicker at high Madness, and skips the logo\'s burst.', settings.reduceFlashes, (on) => {
      settings.reduceFlashes = on;
    });
    if (!navigator.maxTouchPoints) {
      const heading = document.createElement('h3');
      heading.textContent = 'Keys';
      this.sheet.append(heading);
      for (const action of Object.keys(DEFAULT_KEYS) as KeyAction[]) {
        this.row(LABELS[action], '', this.capturing === action ? 'Press a key' : keyName(keyFor(action)), () => {
          this.capturing = action;
          this.render();
        });
      }
    }
    this.closeButton();
  }
}
